"""LLM baselines on the new labels: prompts, answers, and the two ways to ask (Haiku 5.5 over the API, Qwen on this computer).

Used by notebook 18 (prompts are chosen on dev_tune) and later by the one-time test notebook. No model is trained here.
Two prompts: "states" names the seven states in one line each; "guide" asks the three questions and gives the rules of the
labelling guide. The matters come back as JSON; "other" is allowed and dropped, as in the human labels. An answer that is
not valid JSON, names an unknown label, repeats one or gives an impossible combination counts as wrong for the whole message.
"""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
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
    """The model's text as a prediction for score_v2."""
    wrong = {"record_id": record_id, "intents": [], "invalid": True}
    obj = parse_json(content)
    if not isinstance(obj, dict) or not isinstance(obj.get("matters"), list):
        return wrong
    found = {}
    for m in obj["matters"]:
        label = m.get("label") if isinstance(m, dict) else None
        if label == "other":
            continue
        if label not in TYPE_OF or label in found:
            return wrong
        state = m["state"] if "state" in m else state_of(label, *(str(m.get(d)) for d in ("polarity", "time", "completion")))
        if state not in ALLOWED[TYPE_OF[label]]:
            return wrong
        found[label] = state
    return {"record_id": record_id, "intents": [{"label": l, "state": s} for l, s in found.items()], "invalid": False}


def ask_haiku(chats: dict[str, list[dict]], reasoning: str, purpose: str, workers: int = 8) -> dict[str, dict]:
    """{record_id: recorded call}. Answered calls are replayed. A failed call raises, so it is never scored as a wrong answer."""
    CALLS.parent.mkdir(parents=True, exist_ok=True)
    known = {}
    if CALLS.exists():
        known = {c["key"]: c for c in map(json.loads, CALLS.read_text(encoding="utf-8").splitlines()) if c["ok"]}
    key = {i: hashlib.sha256(json.dumps([HAIKU["model"], REASONING[reasoning], chat], sort_keys=True).encode()).hexdigest()
           for i, chat in chats.items()}

    def call(i):
        r = openrouter.chat(chats[i], record_id=i, attempt=0, purpose=purpose, model=HAIKU["model"], provider=HAIKU["provider"],
                            price=HAIKU["price"], temperature=None, top_p=None, **REASONING[reasoning])
        return {"key": key[i], "record_id": i, "ok": r.ok, "content": r.content, "finish_reason": r.finish_reason, "in": r.input_tokens,
                "out": r.output_tokens, "cost_usd": r.cost_usd, "error": r.error}
    todo = [i for i in chats if key[i] not in known]
    failed = []
    with ThreadPoolExecutor(workers) as pool:
        for c in pool.map(call, todo):
            with open(CALLS, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
            known[c["key"]] = c
            failed += [c] if not c["ok"] else []
    if failed:
        raise RuntimeError(f"{len(failed)} calls failed, first: {failed[0]['error']}")
    return {i: known[key[i]] for i in chats}


class Qwen:
    """Greedy answers, so a rerun gives the same text on the same computer."""
    def __init__(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(QWEN, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(QWEN, torch_dtype=torch.bfloat16).to("cuda" if torch.cuda.is_available() else "cpu").eval()

    def ask(self, chats: dict[str, list[dict]], batch: int = 8) -> dict[str, str]:
        out, ids = {}, list(chats)
        for a in range(0, len(ids), batch):
            part = ids[a:a + batch]
            text = [self.tok.apply_chat_template(chats[i], tokenize=False, add_generation_prompt=True) for i in part]
            enc = self.tok(text, return_tensors="pt", padding=True).to(self.model.device)
            with self.torch.no_grad():
                gen = self.model.generate(**enc, max_new_tokens=250, do_sample=False, temperature=None, top_p=None, top_k=None)
            out.update(zip(part, self.tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)))
        return out


assert set(STATE_LINES) == set(STATES) == set(STATE_OF.values())
