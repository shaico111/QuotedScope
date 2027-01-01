"""LLM baselines on the new labels: prompts, answers, and the two ways to ask (Haiku 5.5 over the API, Qwen on this computer).

Used by notebook 18 (prompts are chosen on dev_tune) and later by the one-time test notebook. No model is trained here.
Two prompts: "states" names the seven states in one line each; "guide" asks the three questions and gives the rules of the
labelling guide. The matters come back as JSON; "other" is allowed and dropped, as in the human labels. An answer that is
invalid under the selected policy counts as wrong for the whole message. The original row() parser is kept for the
frozen results. For new evaluations, use row_v2(), Qwen.ask_rows() and ask_haiku_rows(). Do not mix policies in a table.
"""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path

from scripts.qs import openrouter
from scripts.qs.labels_v2 import ACTION, ALLOWED, STATE_OF, STATES, TYPE_OF, state_of
from scripts.qs.pipeline import parse_json
from scripts.qs.pipeline_v2 import READER_RULES

ROOT = Path(__file__).resolve().parents[2]
CALLS = ROOT / "data" / "pipeline" / "llm" / "calls.jsonl"          # git-ignored; a rerun replays it and pays nothing
HAIKU = {"model": "anthropic/claude-haiku-5.5",
         # No require_parameters: this model takes no seed or temperature, so its answers may differ between two paid runs.
         "provider": {"order": ["anthropic"], "only": ["anthropic"], "allow_fallbacks": False, "data_collection": "deny"},
         "price": {"prompt": 0.10e-6, "completion": 0.50e-6}}
REASONING = {"off": {"max_tokens": 600, "reasoning": {"enabled": False}},
             "medium": {"max_tokens": 6000, "reasoning": {"effort": "medium"}}}
QWEN = "Qwen/Qwen2.5-1.5B-Instruct"
QWEN_MAX_NEW_TOKENS = 250

SYSTEM = "You analyse messages from bank customers. You return only valid JSON."
TASK = ("Read a customer message to a bank. A matter is an action or answer the customer wants, wanted, or explicitly does not want from "
        "the bank. Find every matter (0 to 3) and name it with the action from this list, or \"other\" for a real matter that is not in "
        "the list. Use each name at most once.\n" + "\n".join(f"- {label}: {what}" for label, what in ACTION.items()))
STATE_LINES = {
    "ACTIVE": "the customer wants it now, and it is not done or not answered yet",
    "DEFERRED": "the customer wants it at a later time, after a step or under a condition",
    "FULFILLED": "it is done and nothing more is needed",
    "CONTESTED": "the bank said no, and the customer still wants it",
    "REFUSED_CLOSED": "the bank said no, and the customer accepts it or gives up",
    "UNWANTED": "the customer does not want it, and it was not done",
    "REVERSAL": "it was already done, and the customer wants it undone",
}
MONEY_BACK = "10. Getting the money back for a double charge or a wrong cash payout is part of that problem, not a separate request_refund."
PROMPTS = {
    "states": TASK + "\n\nGive each matter one state:\n" + "\n".join(f"- {s}: {what}" for s, what in STATE_LINES.items())
              + '\n\nReturn JSON: {"matters": [{"label": "...", "state": "..."}]}. No matter: {"matters": []}.',
    "guide": TASK + "\n\n" + READER_RULES.replace('Use "unclear" for a value the text does not settle.\n', "") + "\n" + MONEY_BACK
             + '\n\nReturn JSON: {"matters": [{"label": "...", "polarity": "want|not_want", "time": "past|now|later", '
               '"completion": "refused|open|done"}]}. No matter: {"matters": []}.',
}


def answer(record: dict, prompt: str) -> str:
    """The right answer to a training example, in the format of the prompt."""
    names = ("polarity", "time", "completion")
    return json.dumps({"matters": [{"label": x["label"], **({"state": x["state"]} if prompt == "states" else dict(zip(names, STATES[x["state"]])))}
                                   for x in record["intents"]]})


def messages(text: str, prompt: str, examples: list[dict] = ()) -> list[dict]:
    """The chat for one message. Examples come before it as finished turns."""
    out = [{"role": "system", "content": SYSTEM + "\n\n" + PROMPTS[prompt]}]
    for e in examples:
        out += [{"role": "user", "content": f'Message: "{e["message"]}"'}, {"role": "assistant", "content": answer(e, prompt)}]
    return out + [{"role": "user", "content": f'Message: "{text}"'}]


def row(record_id: str, content: str | None) -> dict:
    """Historical parser for notebooks 18/20 only. It accepts wrapped JSON and imposes no matter cap."""
    wrong = {"record_id": record_id, "intents": [], "invalid": True}
    if not isinstance(content, str):
        return wrong
    obj = parse_json(content)
    if not isinstance(obj, dict) or not isinstance(obj.get("matters"), list):
        return wrong
    found = {}
    for m in obj["matters"]:
        label = m.get("label") if isinstance(m, dict) else None
        if label == "other":
            continue
        if not isinstance(label, str) or label not in TYPE_OF or label in found:
            return wrong
        state = m["state"] if "state" in m else state_of(label, *(str(m.get(d)) for d in ("polarity", "time", "completion")))
        if state not in ALLOWED[TYPE_OF[label]]:
            return wrong
        found[label] = state
    return {"record_id": record_id, "intents": [{"label": l, "state": s} for l, s in found.items()], "invalid": False}


def _unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def row_v2(record_id: str, content: str | None, *, finish_reason: str | None = "stop", prompt: str | None = None) -> dict:
    """Strict policy for new evaluations. Pass the actual finish reason for generated responses.
    A valid empty list means no matter. Missing, blank, truncated or malformed replies are invalid even on empty gold.
    Set prompt to 'states' or 'guide' to enforce that schema. Without it, accept either consistent schema.
    """
    if prompt is not None and prompt not in PROMPTS:
        raise ValueError(f"unknown prompt {prompt!r}")

    def wrong(reason):
        return {"record_id": record_id, "intents": [], "invalid": True, "invalid_reason": reason}

    if finish_reason != "stop":
        return wrong("incomplete")
    if content is None:
        return wrong("missing")
    if not isinstance(content, str):
        return wrong("type")
    if not content.strip():
        return wrong("blank")
    try:
        obj = json.loads(content, object_pairs_hook=_unique_keys)
    except (ValueError, RecursionError):
        return wrong("json")
    if not isinstance(obj, dict) or obj.keys() != {"matters"} or not isinstance(obj["matters"], list):
        return wrong("schema")
    if len(obj["matters"]) > 3:
        return wrong("over_cap")

    seen, intents = set(), []
    dimensions = ("polarity", "time", "completion")
    for m in obj["matters"]:
        if not isinstance(m, dict) or not all(isinstance(v, str) for v in m.values()):
            return wrong("type")
        if prompt is None:
            prompt = "states" if "state" in m else "guide"
        fields = ("state",) if prompt == "states" else dimensions
        if m.keys() != {"label", *fields}:
            return wrong("schema")
        label = m["label"]
        if label != "other" and label not in TYPE_OF:
            return wrong("unknown_label")
        if label in seen:
            return wrong("duplicate")
        seen.add(label)
        state = m["state"] if prompt == "states" else STATE_OF.get(tuple(m[d] for d in dimensions))
        if state not in (STATES if label == "other" else ALLOWED[TYPE_OF[label]]):
            return wrong("state")
        if label != "other":
            intents.append({"label": label, "state": state})
    return {"record_id": record_id, "intents": intents, "invalid": False}


def _require_complete(calls):
    for c in calls:
        if not c["ok"] or c.get("finish_reason") != "stop" or c.get("content") is None:
            reason = c.get("error") or f"finish_reason={c.get('finish_reason')!r}, missing={c.get('content') is None}"
            raise RuntimeError(f"Haiku call {c['record_id']} incomplete ({reason}). Inspect {CALLS} before any paid retry.")


def ask_haiku(chats: dict[str, list[dict]], reasoning: str, purpose: str, workers: int = 8) -> dict[str, dict]:
    """Replay completed calls. A failed or cut-off call blocks scoring and automatic paid retries."""
    CALLS.parent.mkdir(parents=True, exist_ok=True)
    known = {}
    if CALLS.exists():
        known = {c["key"]: c for c in map(json.loads, CALLS.read_text(encoding="utf-8").splitlines())}
    key = {i: hashlib.sha256(json.dumps([HAIKU["model"], REASONING[reasoning], chat], sort_keys=True).encode()).hexdigest()
           for i, chat in chats.items()}

    _require_complete(known[k] for k in key.values() if k in known)

    def call(i):
        r = openrouter.chat(chats[i], record_id=i, attempt=0, purpose=purpose, model=HAIKU["model"], provider=HAIKU["provider"],
                            price=HAIKU["price"], retry_transient=False, temperature=None, top_p=None, **REASONING[reasoning])
        return {"key": key[i], "record_id": i, "ok": r.ok, "content": r.content, "finish_reason": r.finish_reason, "in": r.input_tokens,
                "out": r.output_tokens, "cost_usd": r.cost_usd, "error": r.error}
    todo = [i for i in chats if key[i] not in known]
    with ThreadPoolExecutor(workers) as pool:
        for c in pool.map(call, todo):
            with open(CALLS, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
            known[c["key"]] = c
    _require_complete(known[k] for k in key.values())
    return {i: known[key[i]] for i in chats}


def ask_haiku_rows(chats: dict[str, list[dict]], reasoning: str, purpose: str, workers: int = 8,
                   *, prompt: str | None = None) -> dict[str, dict]:
    """Strict rows by record ID. Transport failures and truncations stop the run before scoring."""
    if prompt is not None and prompt not in PROMPTS:
        raise ValueError(f"unknown prompt {prompt!r}")
    calls = ask_haiku(chats, reasoning, purpose, workers)
    return {i: row_v2(i, c["content"], finish_reason=c["finish_reason"], prompt=prompt) for i, c in calls.items()}


class Qwen:
    """Greedy decoding. Exact replay requires the original outputs, weights and runtime."""
    def __init__(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(QWEN, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(QWEN, torch_dtype=torch.bfloat16).to("cuda" if torch.cuda.is_available() else "cpu").eval()

    def _responses(self, chats: dict[str, list[dict]], batch: int):
        ids = list(chats)
        eos = self.model.generation_config.eos_token_id
        if eos is None:
            eos = self.tok.eos_token_id
        stops = set(eos if isinstance(eos, (list, tuple)) else [eos])
        for a in range(0, len(ids), batch):
            part = ids[a:a + batch]
            text = [self.tok.apply_chat_template(chats[i], tokenize=False, add_generation_prompt=True) for i in part]
            enc = self.tok(text, return_tensors="pt", padding=True).to(self.model.device)
            with self.torch.no_grad():
                gen = self.model.generate(**enc, max_new_tokens=QWEN_MAX_NEW_TOKENS, do_sample=False, temperature=None, top_p=None, top_k=None)
            suffix = gen[:, enc["input_ids"].shape[1]:]
            answers = self.tok.batch_decode(suffix, skip_special_tokens=True)
            for i, content, tokens in zip(part, answers, suffix.tolist(), strict=True):
                # Decode removes special tokens. Inspect generated IDs only, never EOS in left-padded prompts.
                yield i, content, "stop" if stops.intersection(tokens) else "length"

    def ask(self, chats: dict[str, list[dict]], batch: int = 8) -> dict[str, str]:
        """Historical raw-text interface for notebooks 18/20, without finish information."""
        return {i: text for i, text, _ in self._responses(chats, batch)}

    def ask_rows(self, chats: dict[str, list[dict]], batch: int = 8, *, prompt: str | None = None,
                 log: Path | None = None) -> dict[str, dict]:
        """Strict rows by ID. Optionally save raw answers in a new private JSONL file for later audits."""
        if prompt is not None and prompt not in PROMPTS:
            raise ValueError(f"unknown prompt {prompt!r}")
        if log is not None:
            log.parent.mkdir(parents=True, exist_ok=True)
        rows = {}
        with (log.open("x", encoding="utf-8") if log is not None else nullcontext()) as stream:
            for i, content, finish in self._responses(chats, batch):
                rows[i] = row_v2(i, content, finish_reason=finish, prompt=prompt)
                if stream is not None:
                    item = {"record_id": i, "model": QWEN, "revision": getattr(self.model.config, "_commit_hash", None),
                            "batch": batch, "prompt": prompt, "max_new_tokens": QWEN_MAX_NEW_TOKENS, "do_sample": False,
                            "content": content, "finish_reason": finish, "invalid_reason": rows[i].get("invalid_reason")}
                    stream.write(json.dumps(item, ensure_ascii=False) + "\n")
        return rows


assert set(STATE_LINES) == set(STATES) == set(STATE_OF.values())
