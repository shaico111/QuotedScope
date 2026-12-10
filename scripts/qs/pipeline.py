r"""QuotedScope generation pipeline (bounded, resumable, blind-checked).

One assignment ("spec") goes through a fixed graph:

    spec -> WRITE -> local checks -> BLIND READ -> compare --ok--> accepted
                                                  \--mismatch (first version only)--> REPAIR -> checks -> BLIND READ -> compare
                                                                                                   \--> accepted | rejected

Accepted training bases with k >= 1 can then get two children (the S/CF family):
    S  = reworded base, every state kept             (same loop: write -> checks -> blind read -> compare -> 1 repair)
    CF = base with exactly one matter's state flipped (same loop)

Rules that keep it honest and cheap:
- The blind reader is a different model (Gemini 3 Flash) from the writer (GPT-5.4 Mini) and sees only the message and
  the 12 topic definitions: never k, the intended states or the writer's evidence.
- At most one repair per message. Format failures and semantic failures share that single repair.
- Every LLM call goes through scripts/qs/openrouter.chat (project $10 cap, stop at 80%, global ledger) and is cached in
  data/pipeline/<run>/calls.jsonl under a stable id (spec, node, attempt). Re-running a notebook never pays twice.
- A per-run cap (run_cap_usd) stops new calls once the run's own spend would pass it. A stop is a recorded outcome.
- Gold for every exported record = the spec's intended (label, state) pairs, which the blind reader independently
  recovered. Dev/eval records still need human review before they count as accepted evaluation data.
"""
from __future__ import annotations

import json
import random
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from scripts.qs.openrouter import BudgetError, chat

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "pipeline"
STATES = ["DONE", "DECLINED", "NOW", "LATER"]

# --------------------------------------------------------------------------------------------------
# Scope: 12 BANKING77 topics (6 action, 3 problem, 3 info), none from the same confusable family
# --------------------------------------------------------------------------------------------------
TOPICS = {
    "activate_my_card": ("action", "activating a newly received card"),
    "change_pin": ("action", "changing the card PIN"),
    "cancel_transfer": ("action", "cancelling a bank transfer that was sent"),
    "request_refund": ("action", "asking for a refund of a purchase or payment"),
    "terminate_account": ("action", "closing the bank account"),
    "edit_personal_details": ("action", "changing personal details such as name or address"),
    "declined_card_payment": ("problem", "a card payment was declined by the bank or merchant"),
    "transaction_charged_twice": ("problem", "the same transaction was charged twice"),
    "wrong_amount_of_cash_received": ("problem", "an ATM gave out a different amount of cash than requested"),
    "exchange_rate": ("info", "questions about the exchange rate the bank uses"),
    "top_up_limits": ("info", "questions about how much or how often the account can be topped up"),
    "country_support": ("info", "questions about which countries the bank or card supports"),
}
ALLOWED = {"action": ["DONE", "DECLINED", "NOW", "LATER"], "problem": ["DONE", "NOW", "LATER"],
           "info": ["DONE", "NOW", "LATER"]}
STATE_WEIGHT = {"NOW": 0.4, "LATER": 0.2, "DONE": 0.2, "DECLINED": 0.35}  # DECLINED only exists for action topics
K_SHARES = {0: 0.10, 1: 0.30, 2: 0.35, 3: 0.25}
STYLES = ["in-app chat message", "short email", "phone-call turn (transcribed)", "web chat message"]
TONES = ["neutral", "polite", "frustrated", "hurried", "chatty"]
ZERO_KINDS = ["a greeting or check that the line/chat works", "a thank-you or acknowledgment with no new request",
              "small talk or a remark unrelated to any banking request"]

STATE_DEF = {
    "NOW": "the customer wants an answer, action or investigation now (a current question or an unresolved problem "
           "counts as NOW even without an explicit request; a question asked now about a future event is NOW)",
    "LATER": "the customer raises a wanted action or help but explicitly postpones it to a later time, step or "
             "condition (a date that only describes when something happened is not LATER)",
    "DONE": "the matter is already resolved or completed and the customer needs nothing more about it",
    "DECLINED": "the customer explicitly refuses a specific action the bank could take (a payment declined BY the "
                "bank is an event, not this state)",
}

WRITER = {"model": "openai/gpt-5.4-mini",
          "provider": {"order": ["openai/flex"], "only": ["openai/flex"], "allow_fallbacks": False,
                       "require_parameters": True, "data_collection": "deny"},
          "price": {"prompt": 3.75e-07, "completion": 2.25e-06},
          "params": {"temperature": None, "top_p": None, "max_tokens": 1500, "reasoning": {"effort": "low"}}}
READER = {"model": "google/gemini-3-flash-preview",
          "provider": {"order": ["google-vertex/global"], "only": ["google-vertex/global"], "allow_fallbacks": False,
                       "require_parameters": True, "data_collection": "deny"},
          "price": {"prompt": 0.50e-6, "completion": 3e-6},
          "params": {"temperature": 0, "top_p": 1, "max_tokens": 2500, "reasoning": {"effort": "low"}}}


def refusable_actions() -> dict:
    return yaml.safe_load((ROOT / "configs" / "refusable_actions.yaml").read_text(encoding="utf-8"))["actions"]


# --------------------------------------------------------------------------------------------------
# Specs
# --------------------------------------------------------------------------------------------------
def load_sources() -> pd.DataFrame:
    src = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    src = src[src["generation_eligible"] & (src["official_split"] == "train") & src["label"].isin(TOPICS)].copy()
    train = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")
    src["text"] = train.loc[src["official_index"].to_numpy(), "text"].to_numpy()
    return src[["source_id", "pool", "label", "text"]].reset_index(drop=True)


def _draw_states(labels: list[str], rng: random.Random) -> list[str]:
    for _ in range(100):
        states = []
        for lab in labels:
            allowed = ALLOWED[TOPICS[lab][0]]
            states.append(rng.choices(allowed, weights=[STATE_WEIGHT[s] for s in allowed])[0])
        if not labels or any(s in ("NOW", "LATER") for s in states):   # every non-zero turn needs a live request
            return states
    return states


def _flip(label: str, state: str, others: list[str], rng: random.Random) -> str:
    """CF target state: another allowed state, keeping at least one NOW/LATER matter in the turn."""
    options = [s for s in ALLOWED[TOPICS[label][0]] if s != state]
    if not any(s in ("NOW", "LATER") for s in others):
        options = [s for s in options if s in ("NOW", "LATER")]
    return rng.choice(options)


def build_specs(pool: str, n: int, seed: int, sources: pd.DataFrame, n_pairs: int = 0,
                families: bool = False) -> list[dict]:
    """n standard specs (k = 0..3 by K_SHARES) for `pool` ('train', 'dev_tune' or 'dev_eval'), anchored on that pool's
    BANKING77 sources (one source example per matter). families=True adds an S/CF target to every k >= 1 spec;
    n_pairs adds separate contrast-pair specs (base + CF) for evaluation pools."""
    rng = random.Random(seed)
    by_label = {lab: g["source_id"].tolist() for lab, g in sources[sources["pool"] == pool].groupby("label")}
    text = dict(zip(sources["source_id"], sources["text"]))
    ks = [k for k, share in K_SHARES.items() for _ in range(round(share * n))]
    ks = (ks + [2] * n)[:n]
    rng.shuffle(ks)
    specs = []

    def one(sid: str, k: int, kind: str) -> dict:
        labels = rng.sample(sorted(TOPICS), k)
        states = _draw_states(labels, rng)
        intents = []
        for lab, st in zip(labels, states):
            ref = rng.choice(by_label[lab])
            intents.append({"label": lab, "state": st, "source_id": ref, "source_text": text[ref]})
        spec = {"spec_id": sid, "pool": pool, "kind": kind, "k": k, "intents": intents,
                "style": rng.choice(STYLES), "tone": rng.choice(TONES),
                "zero_kind": rng.choice(ZERO_KINDS) if k == 0 else None}
        if k >= 1 and (families or kind == "pair"):
            i = rng.randrange(k)
            others = [x["state"] for j, x in enumerate(intents) if j != i]
            spec["target"] = {"label": intents[i]["label"], "old": intents[i]["state"],
                              "new": _flip(intents[i]["label"], intents[i]["state"], others, rng)}
        return spec

    for i, k in enumerate(ks):
        specs.append(one(f"{pool}-s{i:04d}", k, "standard"))
    for i in range(n_pairs):
        specs.append(one(f"{pool}-c{i:04d}", rng.choice([1, 2, 2, 3]), "pair"))
    return specs


# --------------------------------------------------------------------------------------------------
# Prompts
# --------------------------------------------------------------------------------------------------
def _matter_lines(intents: list[dict], actions: dict, with_source: bool = True) -> str:
    lines = []
    for n, x in enumerate(intents, 1):
        lab, st = x["label"], x["state"]
        line = f"{n}. topic `{lab}` ({TOPICS[lab][1]}); state {st}: {STATE_DEF[st]}."
        if st == "DECLINED":
            line += f" The action the customer refuses: {actions.get(lab, 'the action of this topic')}."
        if with_source and x.get("source_text"):
            line += f' Example of this topic from a real customer (meaning only, do not copy): "{x["source_text"]}"'
        lines.append(line)
    return "\n".join(lines)


WRITER_SYSTEM = ("You write realistic customer messages to a bank's support team for a research dataset. "
                 "You return only valid JSON.")
OUTPUT_FORMAT = ('Return JSON: {"outcome": "ok" or "infeasible", "message": "...", "intents": [{"label": "...", '
                 '"state": "...", "evidence": "exact contiguous quote from the message"}], "reason": "..."}. '
                 'List exactly the assigned matters in "intents" (an empty list for no matters). If the assignment '
                 'is contradictory or no real customer would write it, return outcome "infeasible" with a short reason.')
STYLE_RULES = ("Write fresh, natural wording in the customer's own voice. Do not use the topic names or state names "
               "as words. Do not add urgency words (asap, right now, urgent) unless they are needed. A resolved or "
               "refused matter needs a plausible reason to be mentioned. Each matter must be clearly a separate "
               "matter. 8 to 80 words.")


def writer_prompt(spec: dict, actions: dict) -> list[dict]:
    if spec["k"] == 0:
        task = (f"Write one {spec['style']} in a {spec['tone']} tone that contains NO banking request, question or "
                f"problem at all: {spec['zero_kind']}. It must still sound like something a customer would say to "
                "bank support.")
    else:
        task = (f"Write one {spec['style']} in a {spec['tone']} tone. The customer raises exactly these "
                f"{spec['k']} banking matters, in any natural order, each with the given state:\n"
                f"{_matter_lines(spec['intents'], actions)}")
    return [{"role": "system", "content": WRITER_SYSTEM},
            {"role": "user", "content": f"{task}\n\n{STYLE_RULES}\n\n{OUTPUT_FORMAT}"}]


def edit_prompt(base_msg: str, spec: dict, mode: str, child_intents: list[dict], actions: dict) -> list[dict]:
    if mode == "S":
        task = ("Rewrite this customer message with clearly different wording and sentence structure. Keep the same "
                "facts, the same matters and the same state of every matter. Do not add or remove anything.")
    else:
        t = spec["target"]
        task = (f"Edit this customer message so that ONLY the matter `{t['label']}` changes its state from {t['old']} "
                f"to {t['new']} ({STATE_DEF[t['new']]}). Change as few words as possible, only in the part about that "
                "matter. Every other matter, fact and state stays exactly as it is.")
    return [{"role": "system", "content": WRITER_SYSTEM},
            {"role": "user", "content": f'{task}\n\nOriginal message: "{base_msg}"\n\nThe edited message must contain '
             f"exactly these matters:\n{_matter_lines(child_intents, actions, with_source=False)}\n\n"
             f"{STYLE_RULES}\n\n{OUTPUT_FORMAT}"}]


def repair_prompt(message: str, intents: list[dict], issues: list[str], actions: dict) -> list[dict]:
    return [{"role": "system", "content": WRITER_SYSTEM},
            {"role": "user", "content": f'Customer message: "{message}"\n\nIt should contain exactly these matters:\n'
             f"{_matter_lines(intents, actions, with_source=False)}\n\nAn independent reader found these problems:\n"
             + "\n".join(f"- {i}" for i in issues)
             + "\n\nFix only the parts of the message that cause these problems; keep everything else. Do not add an "
               "explicit state word or extra urgency just to make the reading obvious; make the customer's intent "
               f"clear the way a real customer would.\n\n{STYLE_RULES}\n\n{OUTPUT_FORMAT}"}]


def reader_prompt(message: str) -> list[dict]:
    topics = "\n".join(f"- {lab}: {d}" for lab, (_, d) in TOPICS.items())
    states = "\n".join(f"- {s}: {d}" for s, d in STATE_DEF.items())
    return [{"role": "system", "content": "You analyse messages from bank customers. You return only valid JSON."},
            {"role": "user", "content":
                "Read this customer message to bank support. Find every banking matter the customer independently "
                "raises (0 to 3; a background event or a consequence alone is not a separate matter). For each, give "
                "the topic from the list (or \"other\" if it is a real banking matter not in the list), its state, "
                "and the exact quote that shows it.\n\n"
                f"Topics:\n{topics}\n\nStates:\n{states}\n\n"
                "Then judge naturalness: would a real customer plausibly send this, is the purpose clear and the "
                "facts consistent? Answer pass, questionable or implausible, with a short reason.\n\n"
                f'Message: "{message}"\n\n'
                'Return JSON: {"matters": [{"label": "...", "state": "NOW|LATER|DONE|DECLINED|unclear", '
                '"evidence": "..."}], "naturalness": "pass|questionable|implausible", "naturalness_reason": "..."}'}]


# --------------------------------------------------------------------------------------------------
# Local checks and comparison
# --------------------------------------------------------------------------------------------------
def parse_json(content: str | None) -> dict | None:
    if not content:
        return None
    m = re.search(r"\{.*\}", content, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def _ngrams(s: str, n: int = 5) -> set:
    s = re.sub(r"\s+", " ", s.lower())
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def jaccard(a: str, b: str) -> float:
    x, y = _ngrams(a), _ngrams(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def local_checks(obj: dict | None, expected: list[dict], anchors: list[str]) -> list[str]:
    """Deterministic checks of a writer output. Returns a list of issues (empty = pass)."""
    if obj is None:
        return ["output was not valid JSON"]
    if obj.get("outcome") == "infeasible":
        return [f"INFEASIBLE: {obj.get('reason', '')}"]
    msg = obj.get("message")
    if not isinstance(msg, str) or not msg.strip():
        return ["no message text"]
    issues = []
    got = Counter((x.get("label"), str(x.get("state", "")).upper()) for x in obj.get("intents") or []
                  if isinstance(x, dict))
    want = Counter((x["label"], x["state"]) for x in expected)
    if got != want:
        issues.append(f"the listed matters {sorted(got)} differ from the assignment {sorted(want)}")
    for x in obj.get("intents") or []:
        ev = x.get("evidence") if isinstance(x, dict) else None
        if not ev or ev not in msg:
            issues.append(f"evidence for {x.get('label') if isinstance(x, dict) else x} is not an exact quote")
    words = len(msg.split())
    if not 6 <= words <= 90:
        issues.append(f"length {words} words (allowed 6-90)")
    for a in anchors:
        if jaccard(msg, a) >= 0.6:
            issues.append("too close to a source example")
    return issues


def label_copy_flags(msg: str, expected: list[dict]) -> list[str]:
    """Recorded, not rejected: topic names written out verbatim (a lexical shortcut a detector could learn)."""
    low = msg.lower()
    return [x["label"] for x in expected if x["label"].replace("_", " ") in low]


def compare(reading: dict | None, expected: list[dict]) -> list[str]:
    """Blind reading vs the intended matters. Returns issues phrased for a repair (empty = match)."""
    if reading is None:
        return ["READER_FAILED"]
    issues = []
    want = {x["label"]: x["state"] for x in expected}
    got: dict[str, str] = {}
    for m in reading.get("matters") or []:
        if not isinstance(m, dict):
            continue
        lab, st = m.get("label"), m.get("state")
        st = str(st or "").upper()
        if lab == "other" or lab not in TOPICS:
            issues.append(f"the reader found an extra banking matter outside the assignment: \"{m.get('evidence', '')}\"")
        elif lab in got:
            issues.append(f"the reader counted `{lab}` twice")
        else:
            got[lab] = st
    for lab, st in want.items():
        if lab not in got:
            issues.append(f"the reader did not find the matter `{lab}` ({TOPICS[lab][1]})")
        elif got[lab] != st:
            issues.append(f"the matter `{lab}` should be {st} but was read as {got[lab]}")
    for lab in got:
        if lab not in want:
            issues.append(f"the reader found an unintended matter `{lab}` ({TOPICS[lab][1]})")
    if reading.get("naturalness") == "implausible":
        issues.append(f"the message reads as implausible: {reading.get('naturalness_reason', '')}")
    return issues


# --------------------------------------------------------------------------------------------------
# Run state: cached calls, run budget
# --------------------------------------------------------------------------------------------------
class RunStopped(RuntimeError):
    pass


@dataclass
class Run:
    name: str
    run_cap_usd: float = 1.0
    workers: int = 8
    dir: Path = field(init=False)
    cache: dict = field(init=False, default_factory=dict)
    spent: float = field(init=False, default=0.0)
    lock: threading.Lock = field(init=False, default_factory=threading.Lock)

    def __post_init__(self):
        self.dir = OUT / self.name
        self.dir.mkdir(parents=True, exist_ok=True)
        p = self.dir / "calls.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    c = json.loads(line)
                    self.spent += c.get("cost_usd") or 0.0
                    if c.get("ok"):
                        self.cache[c["op_id"]] = c
        self.actions = refusable_actions()

    def call(self, op_id: str, role: str, messages: list[dict]) -> dict | None:
        """One cached LLM call. Returns the parsed JSON object or None."""
        if op_id in self.cache:
            return parse_json(self.cache[op_id]["content"])
        cfg = WRITER if role == "writer" else READER
        est = sum(len(m["content"]) for m in messages) / 3 * cfg["price"]["prompt"] + \
            cfg["params"]["max_tokens"] * cfg["price"]["completion"]
        with self.lock:
            if self.spent + est > self.run_cap_usd:
                raise RunStopped(f"run cap ${self.run_cap_usd} reached (spent ${self.spent:.4f})")
            self.spent += est                                   # reserve; settled below
        try:
            res = chat(messages, record_id=op_id, attempt=1, purpose=f"pipeline:{self.name}:{role}",
                       response_format={"type": "json_object"}, model=cfg["model"], provider=cfg["provider"],
                       price=cfg["price"], **cfg["params"])
        except BudgetError:
            with self.lock:
                self.spent -= est
            raise
        rec = {"op_id": op_id, "role": role, "model": cfg["model"], "ok": res.ok and res.finish_reason != "length",
               "content": res.content, "finish_reason": res.finish_reason, "cost_usd": res.cost_usd,
               "error": res.error}
        with self.lock:
            self.spent += res.cost_usd - est
            with open(self.dir / "calls.jsonl", "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if rec["ok"]:
                self.cache[op_id] = rec
        return parse_json(res.content) if rec["ok"] else None

    # ----------------------------------------------------------------------------------------------
    def make_message(self, item_id: str, first_prompt: list[dict], expected: list[dict], anchors: list[str]) -> dict:
        """write -> checks -> blind read -> compare, with at most one repair. Returns a trace record."""
        trace = {"item_id": item_id, "expected": expected, "versions": []}
        obj = self.call(f"{item_id}:write", "writer", first_prompt)
        for version in range(2):
            issues = local_checks(obj, expected, anchors)
            reading = None
            if not issues:
                reading = self.call(f"{item_id}:read:v{version}", "reader", reader_prompt(obj["message"]))
                issues = compare(reading, expected)
            trace["versions"].append({"message": (obj or {}).get("message"), "writer_intents": (obj or {}).get("intents"),
                                      "reading": reading, "issues": issues})
            if not issues:
                trace.update(status="accepted", message=obj["message"], repaired=version == 1,
                             flags=label_copy_flags(obj["message"], expected))
                return trace
            terminal = any(i.startswith(("INFEASIBLE", "READER_FAILED")) for i in issues) or \
                not (obj or {}).get("message")
            if version == 1 or terminal:
                break
            obj = self.call(f"{item_id}:repair", "writer", repair_prompt(obj["message"], expected, issues, self.actions))
        trace.update(status="rejected", message=None, repaired=len(trace["versions"]) > 1)
        return trace

    def process_spec(self, spec: dict) -> dict:
        out = {"spec": spec, "base": None, "S": None, "CF": None}
        expected = [{"label": x["label"], "state": x["state"]} for x in spec["intents"]]
        anchors = [x["source_text"] for x in spec["intents"]]
        out["base"] = base = self.make_message(spec["spec_id"], writer_prompt(spec, self.actions), expected, anchors)
        if base["status"] != "accepted" or "target" not in spec:
            return out
        t = spec["target"]
        cf_expected = [{"label": x["label"], "state": t["new"] if x["label"] == t["label"] else x["state"]}
                       for x in expected]
        modes = ["CF"] if spec["kind"] == "pair" else ["S", "CF"]
        for mode in modes:
            exp = expected if mode == "S" else cf_expected
            out[mode] = self.make_message(f"{spec['spec_id']}:{mode}",
                                          edit_prompt(base["message"], spec, mode, exp, self.actions), exp, anchors)
        return out

    def run(self, specs: list[dict], progress: bool = True) -> list[dict]:
        """Process specs in parallel. Results are also written to <run>/results.jsonl (rewritten each call)."""
        results, stopped = {}, None
        with ThreadPoolExecutor(self.workers) as ex:
            futs = {ex.submit(self.process_spec, s): s["spec_id"] for s in specs}
            for i, f in enumerate(as_completed(futs), 1):
                sid = futs[f]
                try:
                    results[sid] = f.result()
                except (RunStopped, BudgetError) as e:
                    stopped = str(e)
                    results[sid] = {"spec": next(s for s in specs if s["spec_id"] == sid), "stopped": stopped}
                if progress and (i % 20 == 0 or i == len(futs)):
                    print(f"  {i}/{len(futs)} done, run spend ${self.spent:.4f}", flush=True)
        ordered = [results[s["spec_id"]] for s in specs]
        with open(self.dir / "results.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in ordered:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        if stopped:
            print("STOPPED:", stopped)
        return ordered


# --------------------------------------------------------------------------------------------------
# Summaries and export (schema of scripts/qs/schema.py)
# --------------------------------------------------------------------------------------------------
def funnel(results: list[dict]) -> pd.DataFrame:
    rows = []
    for r in results:
        for part in ("base", "S", "CF"):
            t = r.get(part)
            if not t:
                continue
            v0 = t["versions"][0] if t["versions"] else {}
            rows.append({"spec_id": r["spec"]["spec_id"], "pool": r["spec"]["pool"], "part": part, "k": r["spec"]["k"],
                         "status": t["status"], "repaired": t["repaired"],
                         "first_pass": t["status"] == "accepted" and not t["repaired"],
                         "first_issue": (v0.get("issues") or [""])[0][:90],
                         "label_copy": bool(t.get("flags")),
                         "naturalness": ((t["versions"][-1].get("reading") or {}).get("naturalness"))})
    return pd.DataFrame(rows)


def _rec(rid: str, msg: str, intents: list[dict], group=None, role="standard", changed=None) -> dict:
    return {"record_id": rid, "message": msg, "intents": [{"label": x["label"], "state": x["state"]} for x in intents],
            "group_id": group, "role": role, "changed_label": changed}


def export(results: list[dict], out_dir: Path) -> dict:
    """train pool -> train_main / arm_S / arm_CF; dev pools -> <pool>.jsonl with standard + contrast pairs.
    A family enters the arms only if base, S and CF were all accepted (same base in both arms)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, list] = {"train_main": [], "arm_S": [], "arm_CF": [], "dev_tune": [], "dev_eval": []}
    for r in results:
        if "stopped" in r or not r.get("base") or r["base"]["status"] != "accepted":
            continue
        s, b = r["spec"], r["base"]
        sid, pool = s["spec_id"], s["pool"]
        if pool == "train":
            files["train_main"].append(_rec(sid, b["message"], b["expected"]))
            if s["k"] == 0:
                continue
            if all(r.get(m) and r[m]["status"] == "accepted" for m in ("S", "CF")):
                files["arm_S"] += [_rec(sid, b["message"], b["expected"], sid),
                                   _rec(f"{sid}:S", r["S"]["message"], r["S"]["expected"], sid)]
                files["arm_CF"] += [_rec(sid, b["message"], b["expected"], sid),
                                    _rec(f"{sid}:CF", r["CF"]["message"], r["CF"]["expected"], sid)]
        elif s["kind"] == "standard":
            files[pool].append(_rec(sid, b["message"], b["expected"]))
        elif r.get("CF") and r["CF"]["status"] == "accepted":              # contrast pair: base = a, CF = b
            ch = s["target"]["label"]
            files[pool] += [_rec(sid, b["message"], b["expected"], sid, "contrast_a", ch),
                            _rec(f"{sid}:CF", r["CF"]["message"], r["CF"]["expected"], sid, "contrast_b", ch)]
    manifest = {}
    for name, recs in files.items():
        with open(out_dir / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for x in recs:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        manifest[name] = {"records": len(recs), "roles": dict(Counter(x["role"] for x in recs)),
                          "k": dict(sorted(Counter(len(x["intents"]) for x in recs).items()))}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return manifest


# ------------------------------------------------------------------------------------------------
# Blind review sheets for the human annotators

SHEET_COLS = ["item_no", "message", "n_intents"] + [
    f"i{i}_{c}" for i in (1, 2, 3)
    for c in ("description", "label", "status", "polarity", "timing", "evidence_span")
] + ["naturalness", "minutes_spent", "notes"]
SHEET_CHOICES = {
    "n_intents": ["0", "1", "2", "3", "unclear"],
    "label": sorted(TOPICS) + ["other", "unclear"],
    "status": ["done", "open", "unclear"],
    "polarity": ["want", "not_want", "N/A", "unclear"],
    "timing": ["now", "later", "N/A", "unclear"],
    "naturalness": ["ok", "not ok"],
}


def review_order(items: list[dict], seed: int = 7, jitter: int = 10, tries: int = 1000) -> list[dict]:
    """Shuffle so the two halves of each contrast pair sit about half the sheet apart.

    Near-identical messages next to each other reveal the flipped state to the annotator. One half of each
    pair goes into the first half of the sheet; its partner goes about len/2 rows later (+/- jitter). The
    remaining slots get the standard items in random order.
    """
    rng = random.Random(seed)
    groups: dict[str, list[dict]] = {}
    for r in items:
        if r.get("group_id"):
            groups.setdefault(r["group_id"], []).append(r)
    pairs = [g for g in groups.values() if len(g) == 2]
    paired = {id(r) for g in pairs for r in g}
    rest = [r for r in items if id(r) not in paired]
    n, half = len(items), len(items) // 2
    for _ in range(tries):
        slots: list[dict | None] = [None] * n
        ok = True
        for a, b in rng.sample(pairs, len(pairs)):
            if rng.random() < 0.5:
                a, b = b, a
            free = [i for i in range(half) if slots[i] is None
                    and any(slots[k] is None for k in range(max(0, i + half - jitter), min(n, i + half + jitter + 1)))]
            if not free:
                ok = False
                break
            i = rng.choice(free)
            k = rng.choice([k for k in range(max(0, i + half - jitter), min(n, i + half + jitter + 1)) if slots[k] is None])
            slots[i], slots[k] = a, b
        if ok:
            fill = rest[:]
            rng.shuffle(fill)
            it = iter(fill)
            return [s if s is not None else next(it) for s in slots]
    raise ValueError("could not place contrast pairs")


def write_review_sheets(items: list[dict], run_dir: Path, reviewers=("shai", "liza"), seed: int = 7) -> Path:
    """Write one blind .xlsx per reviewer (dropdowns on coded columns) and the key outside review/."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    order = review_order(items, seed=seed)
    review = run_dir / "review"
    review.mkdir(exist_ok=True)
    for old in review.glob("dev_eval_annotation_*.csv"):
        old.unlink()
    old_key = review / "PRIVATE_key.csv"
    if old_key.exists():
        old_key.unlink()

    for who in reviewers:
        wb = Workbook()
        ws = wb.active
        ws.title = "annotate"
        ws.append(SHEET_COLS)
        for i, r in enumerate(order):
            ws.append([i + 1, r["message"]] + [None] * (len(SHEET_COLS) - 2))
        n = len(order) + 1
        lists = wb.create_sheet("lists")
        for j, (name, vals) in enumerate(SHEET_CHOICES.items()):
            col = chr(ord("A") + j)
            lists[f"{col}1"] = name
            for k, v in enumerate(vals):
                lists[f"{col}{k + 2}"] = v
            dv = DataValidation(type="list", formula1=f"=lists!${col}$2:${col}${len(vals) + 1}",
                                allow_blank=True, showErrorMessage=True,
                                errorTitle="Use the list", error=f"Pick one of: {', '.join(vals)}")
            ws.add_data_validation(dv)
            for c, h in enumerate(SHEET_COLS):
                if h == name or h.endswith("_" + name):
                    letter = ws.cell(row=1, column=c + 1).column_letter
                    dv.add(f"{letter}2:{letter}{n}")
        lists.sheet_state = "hidden"
        for c in ws[1]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="DDEBF7")
        ws.freeze_panes = "C2"
        ws.column_dimensions["B"].width = 70
        for row in ws.iter_rows(min_row=2, max_col=2):
            row[1].alignment = Alignment(wrap_text=True, vertical="top")
        wb.save(review / f"dev_eval_annotation_{who}.xlsx")

    pd.DataFrame([{"item_no": i + 1, "record_id": r["record_id"], "role": r["role"], "group_id": r["group_id"],
                   "intents": json.dumps(r["intents"])} for i, r in enumerate(order)]
                 ).to_csv(run_dir / "PRIVATE_key.csv", index=False)
    return review


def apply_curation(dev_all: list[dict], curation: dict | None) -> tuple[list[dict], list[str]]:
    """Keep only dev items someone has read and not rejected.

    `curation` = {"reviewed": [record_id, ...], "rejected": {id: reason}}. An item not in `reviewed` (for example
    one accepted on a later re-run) is held out and returned in `unread`; a contrast pair is dropped whole if
    either half is rejected or unread.
    """
    curation = curation or {}
    reviewed, rejected = set(curation.get("reviewed", [])), curation.get("rejected", {})
    bad = {r["record_id"] for r in dev_all if r["record_id"] in rejected or r["record_id"] not in reviewed}
    bad_groups = {r["group_id"] for r in dev_all if r.get("group_id") and (r["record_id"] in bad or r["group_id"] in rejected)}
    kept = [r for r in dev_all if r["record_id"] not in bad and r.get("group_id") not in bad_groups]
    unread = sorted(r["record_id"] for r in dev_all if r["record_id"] not in reviewed)
    return kept, unread
