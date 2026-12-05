"""Baselines for QuotedScope (plan §4.3). Every subcommand writes a prediction file in a schema.py format.

  single-intent  detection   top-1 label of the single-intent DistilBERT for the whole message
  clause-split   detection   split into clauses, classify each, keep labels with prob >= tau, de-dup, cap 3
  cue-rules      tagging     align each intent to a clause, then completion > negation > deferral > NOW cues
  majority       tagging     intent-specific majority state from --train-records (global fallback)
  qwen-joint     end-to-end  Qwen2.5-1.5B-Instruct zero-shot, one prompt -> JSON intents + states
  qwen-tag       tagging     Qwen2.5-1.5B-Instruct zero-shot, state of one given (gold) intent

Examples (repo root):
  python scripts/baselines.py single-intent --records R.jsonl --out P.jsonl
  python scripts/baselines.py clause-split  --records R.jsonl --out P.jsonl --tune-records TUNE.jsonl
  python scripts/baselines.py cue-rules     --records R.jsonl --out P.jsonl            # oracle (gold intents)
  python scripts/baselines.py cue-rules     --records R.jsonl --out P.jsonl --pairs DET.jsonl   # end-to-end
  python scripts/baselines.py majority      --records R.jsonl --out P.jsonl --train-records TRAIN.jsonl
  python scripts/baselines.py qwen-joint    --records R.jsonl --out P.jsonl
  python scripts/baselines.py qwen-tag      --records R.jsonl --out P.jsonl

Each output also gets a sidecar "<out>.meta.json" (settings, prompt version, tau, counts).
Gold evidence spans are never read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import torch  # must be imported before pandas/pyarrow on Windows (otherwise c10.dll fails to initialise)
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import STATES, intent_to_text, label_names, read_jsonl, write_jsonl  # noqa: E402

SINGLE_INTENT_DIR = ROOT / "models" / "single_intent"
QWEN_NAME = "Qwen/Qwen2.5-1.5B-Instruct"
MAX_INTENTS = 3

# --------------------------------------------------------------------------------------------------
# Qwen prompts (module-level, versioned; the chosen version is logged in the sidecar meta file)
# --------------------------------------------------------------------------------------------------
STATE_DEFINITIONS = """State meanings:
- DONE: the customer says this is already completed or resolved.
- DECLINED: the CUSTOMER explicitly does not want this action. (A bank declining a payment, transfer or withdrawal is NOT this state; it is part of the request itself, e.g. "My card payment was declined, can you help?" is declined_card_payment with state NOW.)
- NOW: the customer wants this now (or does not say when).
- LATER: the customer wants this later, after something else, or once a condition is met."""

QWEN_JOINT_V1 = {
    "system": "You analyse messages from bank customers to a bank's support team. You return only valid JSON.",
    "user": """Below is a customer message. Find every banking request in it (0 to 3 requests; 0 if the message contains none) and give each request a label from the list and a state.

Labels (label = the label in words):
<<LABELS>>

<<STATES>>

Customer message:
\"\"\"<<MESSAGE>>\"\"\"

Answer with JSON only, in exactly this format (use the label names exactly as written in the list, and one of DONE, DECLINED, NOW, LATER as state):
{"intents": [{"label": "<label>", "state": "<state>"}]}
If there is no banking request, answer {"intents": []}.""",
}

QWEN_TAG_V1 = {
    "system": "You analyse messages from bank customers to a bank's support team. You return only valid JSON.",
    "user": """Below is a customer message and one banking request (intent) that it contains. Decide the state of that request.

Request: <<LABEL>> (<<WORDS>>)

<<STATES>>

Customer message:
\"\"\"<<MESSAGE>>\"\"\"

Answer with JSON only, in exactly this format, with one of DONE, DECLINED, NOW, LATER:
{"state": "<state>"}""",
}
QWEN_PROMPTS = {"joint": {"v1": QWEN_JOINT_V1}, "tag": {"v1": QWEN_TAG_V1}}

# --------------------------------------------------------------------------------------------------
# Clause splitting and cue matching
# --------------------------------------------------------------------------------------------------
_SENT = re.compile(r"[.?!;]+(?=\s|$)")
_CONJ = re.compile(r",\s*and\s+then\b|,\s*and\b|\s+and\s+then\b|\s+but\s+|\s+then\s+|,\s*also\b", re.I)


def split_clauses(message: str) -> list[str]:
    """Sentence boundaries (.?!;) and conjunctions (', and', ' and then', ' but ', ' then ', ', also')."""
    text = _CONJ.sub("\n", _SENT.sub("\n", message))
    clauses = [c.strip(" ,\t\r") for c in text.split("\n")]
    clauses = [c for c in clauses if len(re.sub(r"\W", "", c)) >= 2]
    return clauses or [message.strip()]


def _norm_apos(s: str) -> str:
    return s.replace("’", "'").replace("‘", "'")


EXTRA_CUES = {"completion": ["already"], "negation": ["don't want", "do not want", "no need"], "deferral": []}


def load_cues(include_reserved: bool = False) -> dict[str, list[re.Pattern]]:
    import yaml
    cfg = yaml.safe_load((ROOT / "configs" / "cue_pools.yaml").read_text(encoding="utf-8"))
    out = {}
    for pool in ("completion", "negation", "deferral"):
        phrases = list(cfg.get(pool, [])) + EXTRA_CUES[pool]
        if include_reserved:
            phrases += [p for p in cfg.get("reserved_test_only", []) if p in cfg.get(pool, [])]
        out[pool] = [re.compile(r"(?<!\w)" + re.escape(_norm_apos(p.lower())) + r"(?!\w)") for p in dict.fromkeys(phrases)]
    return out


def cue_state(clause: str, cues: dict[str, list[re.Pattern]]) -> str:
    c = _norm_apos(clause.lower())
    if any(p.search(c) for p in cues["completion"]):
        return "DONE"
    if any(p.search(c) for p in cues["negation"]):
        return "DECLINED"
    if any(p.search(c) for p in cues["deferral"]):
        return "LATER"
    return "NOW"


# --------------------------------------------------------------------------------------------------
# Single-intent classifier wrapper
# --------------------------------------------------------------------------------------------------
class SingleIntent:
    def __init__(self, model_dir: Path = SINGLE_INTENT_DIR, device: str | None = None):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        cfg = self.model.config
        self.names = [cfg.id2label[i] for i in range(cfg.num_labels)]
        self.label2id = {n: i for i, n in enumerate(self.names)}
        self._cache: dict[str, np.ndarray] = {}

    @torch.no_grad()
    def probs(self, texts: list[str], bs: int = 64) -> np.ndarray:
        todo = [t for t in dict.fromkeys(texts) if t not in self._cache]
        for i in range(0, len(todo), bs):
            part = todo[i:i + bs]
            enc = self.tok(part, truncation=True, max_length=128, padding=True, return_tensors="pt").to(self.device)
            p = torch.softmax(self.model(**enc).logits.float(), -1).cpu().numpy()
            for t, row in zip(part, p):
                self._cache[t] = row
        return np.stack([self._cache[t] for t in texts]) if texts else np.zeros((0, len(self.names)))


# --------------------------------------------------------------------------------------------------
# Detection baselines
# --------------------------------------------------------------------------------------------------
def run_single_intent(records, clf: SingleIntent):
    P = clf.probs([r["message"] for r in records])
    return [{"record_id": r["record_id"], "labels": [clf.names[int(p.argmax())]], "invalid": False}
            for r, p in zip(records, P)]


def clause_scores(records, clf: SingleIntent):
    """Per record: (label score vector = max over clauses of the clause probabilities, clauses, clause prob matrix)."""
    out = []
    for r in records:
        cl = split_clauses(r["message"])
        P = clf.probs(cl)
        out.append((P.max(0), cl, P))
    return out


def detect_from_scores(score: np.ndarray, names: list[str], tau: float) -> list[str]:
    idx = [i for i in np.argsort(-score) if score[i] >= tau][:MAX_INTENTS]
    return [names[i] for i in idx]


def micro_f1_sets(gold: list[set], pred: list[set]) -> float:
    tp = sum(len(g & p) for g, p in zip(gold, pred))
    fp = sum(len(p - g) for g, p in zip(gold, pred))
    fn = sum(len(g - p) for g, p in zip(gold, pred))
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0


def tune_tau(tune_records, clf: SingleIntent) -> tuple[float, dict]:
    sc = clause_scores(tune_records, clf)
    gold = [{i["label"] for i in r["intents"]} for r in tune_records]
    table = {}
    for tau in [round(0.1 * k, 1) for k in range(1, 10)]:
        pred = [set(detect_from_scores(s, clf.names, tau)) for s, _, _ in sc]
        table[tau] = micro_f1_sets(gold, pred)
    best = max(table.items(), key=lambda kv: (round(kv[1], 12), kv[0]))   # ties -> larger tau
    return best[0], table


def run_clause_split(records, clf: SingleIntent, tau: float):
    return [{"record_id": r["record_id"], "labels": detect_from_scores(s, clf.names, tau), "invalid": False}
            for r, (s, _, _) in zip(records, clause_scores(records, clf))]


# --------------------------------------------------------------------------------------------------
# Tagging baselines
# --------------------------------------------------------------------------------------------------
def instances_from(records, pairs_path: str | None):
    """(record, label) instances: gold intents (oracle) or the labels of a detection prediction file."""
    if not pairs_path:
        return [(r, i["label"]) for r in records for i in r["intents"]]
    pred = {p["record_id"]: p for p in read_jsonl(pairs_path)}
    out = []
    for r in records:
        p = pred.get(r["record_id"])
        if p and not p.get("invalid"):
            out += [(r, lab) for lab in dict.fromkeys(p["labels"])]
    return out


def run_cue_rules(records, clf: SingleIntent, pairs_path, include_reserved):
    cues = load_cues(include_reserved)
    rows = []
    for r, label in instances_from(records, pairs_path):
        clauses = split_clauses(r["message"])
        if label in clf.label2id and len(clauses) > 1:
            P = clf.probs(clauses)
            clause = clauses[int(P[:, clf.label2id[label]].argmax())]
        else:
            clause = clauses[0] if len(clauses) == 1 else r["message"]
        rows.append({"record_id": r["record_id"], "label": label, "state": cue_state(clause, cues), "invalid": False})
    return rows


def run_majority(records, train_records, pairs_path):
    per, glob = defaultdict(Counter), Counter()
    for r in train_records:
        for i in r["intents"]:
            if i.get("state") in STATES:          # BANKING77 records (state None) carry no state information
                per[i["label"]][i["state"]] += 1
                glob[i["state"]] += 1
    top = lambda c: max(STATES, key=lambda s: (c[s], -STATES.index(s)))   # ties -> earlier state in STATES
    gmaj = top(glob) if glob else "NOW"
    return [{"record_id": r["record_id"], "label": lab, "state": top(per[lab]) if lab in per else gmaj, "invalid": False}
            for r, lab in instances_from(records, pairs_path)], gmaj


# --------------------------------------------------------------------------------------------------
# Qwen
# --------------------------------------------------------------------------------------------------
def load_qwen(name: str = QWEN_NAME):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.bfloat16).to("cuda").eval()
    return tok, model


@torch.no_grad()
def generate(tok, model, system: str, users: list[str], bs: int = 8, max_new_tokens: int = 256) -> list[str]:
    texts = [tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": u}],
                                     tokenize=False, add_generation_prompt=True) for u in users]
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    out = [""] * len(texts)
    for s in range(0, len(order), bs):
        ids = order[s:s + bs]
        enc = tok([texts[i] for i in ids], return_tensors="pt", padding=True).to(model.device)
        gen = model.generate(**enc, do_sample=False, temperature=None, top_p=None, top_k=None,
                             max_new_tokens=max_new_tokens, pad_token_id=tok.pad_token_id)
        for i, g in zip(ids, gen[:, enc["input_ids"].shape[1]:]):
            out[i] = tok.decode(g, skip_special_tokens=True)
    return out


def extract_json(raw: str):
    s = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    try:
        return json.loads(s)
    except Exception:
        pass
    i = s.find("{")
    if i >= 0:
        try:
            return json.JSONDecoder().raw_decode(s[i:])[0]
        except Exception:
            return None
    return None


def _norm(s: str) -> str:
    return re.sub(r"[\s\-]+", "_", s.strip().lower().replace("?", "")).strip("_")


def make_label_resolver(labels: list[str]):
    norm = {}
    for lab in labels:
        norm.setdefault(_norm(lab), lab)
        norm.setdefault(_norm(intent_to_text(lab)), lab)
    exact = set(labels)

    def resolve(x):
        if not isinstance(x, str):
            return None
        if x in exact:                      # exact match first
            return x
        return norm.get(_norm(x))           # then case/space-normalised match
    return resolve


def resolve_state(x):
    if not isinstance(x, str):
        return None
    if x in STATES:
        return x
    y = x.strip().upper()
    return y if y in STATES else None


def parse_joint(raw: str, resolve):
    """-> (intents, invalid). Anything unparsable / unknown label / bad state / >3 intents => invalid, empty."""
    obj = extract_json(raw)
    if not isinstance(obj, dict) or not isinstance(obj.get("intents"), list):
        return [], True
    out = []
    for it in obj["intents"]:
        if not isinstance(it, dict):
            return [], True
        lab, st = resolve(it.get("label")), resolve_state(it.get("state"))
        if lab is None or st is None:
            return [], True
        if {"label": lab, "state": st} not in out:
            out.append({"label": lab, "state": st})
    if len(out) > MAX_INTENTS:
        return [], True
    return out, False


def parse_tag(raw: str):
    obj = extract_json(raw)
    st = resolve_state(obj.get("state")) if isinstance(obj, dict) else resolve_state(raw)
    return st, st is None


def run_qwen_joint(records, version: str, bs: int):
    prompt = QWEN_PROMPTS["joint"][version]
    labels = label_names()
    label_block = "\n".join(f"- {l} = {intent_to_text(l)}" for l in labels)
    users = [prompt["user"].replace("<<LABELS>>", label_block).replace("<<STATES>>", STATE_DEFINITIONS)
             .replace("<<MESSAGE>>", r["message"]) for r in records]
    tok, model = load_qwen()
    raws = generate(tok, model, prompt["system"], users, bs)
    resolve = make_label_resolver(labels)
    rows = []
    for r, raw in zip(records, raws):
        intents, bad = parse_joint(raw, resolve)
        rows.append({"record_id": r["record_id"], "intents": intents, "invalid": bad, "raw": raw})
    return rows


def run_qwen_tag(records, version: str, bs: int):
    prompt = QWEN_PROMPTS["tag"][version]
    inst = [(r, i["label"]) for r in records for i in r["intents"]]
    users = [prompt["user"].replace("<<LABEL>>", lab).replace("<<WORDS>>", intent_to_text(lab))
             .replace("<<STATES>>", STATE_DEFINITIONS).replace("<<MESSAGE>>", r["message"]) for r, lab in inst]
    tok, model = load_qwen()
    raws = generate(tok, model, prompt["system"], users, bs, max_new_tokens=32)
    rows = []
    for (r, lab), raw in zip(inst, raws):
        st, bad = parse_tag(raw)
        rows.append({"record_id": r["record_id"], "label": lab, "state": st, "invalid": bad, "raw": raw})
    return rows


# --------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, qwen=False, clf=True):
        p.add_argument("--records", required=True, help="dataset records JSONL (gold is read only where the method needs gold intents)")
        p.add_argument("--out", required=True)
        p.add_argument("--limit", type=int, default=None, help="use only the first N records (testing)")
        if clf:
            p.add_argument("--model-dir", default=str(SINGLE_INTENT_DIR))
        if qwen:
            p.add_argument("--prompt-version", default="v1")
            p.add_argument("--batch-size", type=int, default=8)

    common(sub.add_parser("single-intent"))
    p = sub.add_parser("clause-split"); common(p)
    p.add_argument("--tau", type=float, default=0.5)
    p.add_argument("--tune-records", default=None, help="pick tau in 0.1..0.9 by micro-F1 on these records")
    p = sub.add_parser("cue-rules"); common(p)
    p.add_argument("--pairs", default=None, help="detection prediction file (end-to-end); default: gold intents (oracle)")
    p.add_argument("--include-reserved", action="store_true", help="also use cue phrases listed under reserved_test_only")
    p = sub.add_parser("majority"); common(p, clf=False)
    p.add_argument("--train-records", required=True)
    p.add_argument("--pairs", default=None)
    p = sub.add_parser("qwen-joint"); common(p, qwen=True, clf=False)
    p = sub.add_parser("qwen-tag"); common(p, qwen=True, clf=False)

    a = ap.parse_args(argv)
    records = read_jsonl(a.records)
    if a.limit:
        records = records[:a.limit]
    meta = {"command": a.cmd, "records": a.records, "n_records": len(records)}

    if a.cmd == "single-intent":
        rows = run_single_intent(records, SingleIntent(Path(a.model_dir)))
    elif a.cmd == "clause-split":
        clf = SingleIntent(Path(a.model_dir))
        tau = a.tau
        if a.tune_records:
            tune = read_jsonl(a.tune_records)
            tau, table = tune_tau(tune, clf)
            meta["tau_grid_micro_f1"] = {str(k): round(v, 4) for k, v in table.items()}
            print(f"tuned tau = {tau} on {len(tune)} records (micro-F1 {table[tau]:.4f}); grid: "
                  + ", ".join(f"{k}:{v:.3f}" for k, v in table.items()))
        meta["tau"] = tau
        rows = run_clause_split(records, clf, tau)
    elif a.cmd == "cue-rules":
        rows = run_cue_rules(records, SingleIntent(Path(a.model_dir)), a.pairs, a.include_reserved)
        meta.update(pairs=a.pairs, include_reserved=a.include_reserved)
    elif a.cmd == "majority":
        rows, gmaj = run_majority(records, read_jsonl(a.train_records), a.pairs)
        meta.update(train_records=a.train_records, global_majority=gmaj, pairs=a.pairs)
    elif a.cmd == "qwen-joint":
        rows = run_qwen_joint(records, a.prompt_version, a.batch_size)
        meta.update(model=QWEN_NAME, prompt=f"QWEN_JOINT_{a.prompt_version.upper()}")
    else:
        rows = run_qwen_tag(records, a.prompt_version, a.batch_size)
        meta.update(model=QWEN_NAME, prompt=f"QWEN_TAG_{a.prompt_version.upper()}")

    write_jsonl(a.out, rows)
    if rows and "invalid" in rows[0]:
        meta["n_invalid"] = sum(bool(r["invalid"]) for r in rows)
    meta["n_rows"] = len(rows)
    Path(str(a.out) + ".meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
