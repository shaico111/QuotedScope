"""QuotedScope task 3 -- the 20-message "timing batch".

Generates 20 realistic multi-intent customer messages (record ids t3-001..t3-020) that both team members
annotate blind, to measure annotation time and disagreement (plan task 3).

Pipeline: eligible sources -> deterministic specs (rng 3013) -> prompt rendering (prompts/generate_v1.txt,
GENERATE mode) -> OpenRouter call with strict JSON schema -> model-free checks -> accept / retry / replace
-> outputs (specs, attempts, accepted, summary) and the blind annotation package.

Run (repo root):
  .venv/Scripts/python scripts/task3_timing_batch.py --dry-run   # specs + first prompt only, no API call
  .venv/Scripts/python scripts/task3_timing_batch.py             # full run (costs money)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.openrouter import BudgetError, chat  # noqa: E402
from scripts.task2_partition import label_names  # noqa: E402
from scripts.qs.verifier import Verifier, label_supported, state_flags  # noqa: E402
from scripts.qs.generation import (IMMEDIACY_RE, no_filler, add_style_flags, declined_final,  # noqa: E402
                                   intent_line, label_named, pick_examples, zero_situation, LENGTH_BY_K)

# round 1: the original batch (t3-*). Round 2 (after annotation round 1): implicit NOW and label paraphrase
# (scripts/qs/generation.py add_style_flags), new specs, new ids (t3b-*), separate folders.
ROUNDS = {1: ("task3_timing_batch", "annotation", 3013, "t3"), 2: ("task3_timing_batch_r2", "annotation_r2", 3014, "t3b"),
          # round 3: generator comparison after Claude's review of round 2 (prompt fixes for every generator;
          # one set of 20 specs per generator; no automatic annotation package - Claude reviews, then builds one
          # blind rating sheet across generators)
          3: ("task3_compare", "compare", 3015, "t3c")}
OUT = ROOT / "data" / "generated" / "task3_timing_batch"
ANNOT = ROOT / "reports" / "task3" / "annotation"
SPEC_SEED, PREFIX, ROUND = 3013, "t3", 1
# --generator 70b: EXPERIMENT (task 3, round 2) - same specs and prompt, generator Llama 3.3 70B on DeepInfra fp8.
GENERATORS = {"8b": {"kw": {}, "provider_substr": "coreweave", "suffix": ""},
              "70b": {"kw": {"model": "meta-llama/llama-3.3-70b-instruct",
                             "provider": {"order": ["deepinfra"], "only": ["deepinfra"], "quantizations": ["fp8"],
                                          "allow_fallbacks": False, "require_parameters": True,
                                          "data_collection": "deny"},
                             "price": {"prompt": 0.10e-6, "completion": 0.32e-6}},
                      "provider_substr": "deepinfra", "suffix": "_70b"},
              "gpt41mini": {"kw": {"model": "openai/gpt-4.1-mini",
                                   "provider": {"order": ["openai"], "only": ["openai"], "allow_fallbacks": False,
                                                "require_parameters": True, "data_collection": "deny"},
                                   "price": {"prompt": 0.40e-6, "completion": 1.60e-6}},
                            "provider_substr": "openai", "suffix": "_gpt41mini"}}
GEN = GENERATORS["8b"]
STATES = ["DONE", "DECLINED", "NOW", "LATER"]
K_COMPOSITION = [0, 0] + [1] * 6 + [2] * 7 + [3] * 5
STYLES = ["phone-call turn", "chat message", "short email"]   # training styles only
TONES = ["neutral", "polite", "frustrated"]
LENGTH_BY_K_R1 = {0: (15, 50), 1: (20, 60), 2: (35, 90), 3: (50, 120)}   # round 1 (kept for the record); rounds >= 2 use
                                                                      # the shared, lowered LENGTH_BY_K (scripts/qs/generation.py)
BANK_DECLINED = ["declined_card_payment", "declined_transfer", "declined_cash_withdrawal"]
ZERO_KINDS = {"generic": "generic — greetings, thanks, small talk, or a remark unrelated to banking",
              "hard_negative": "hard_negative — mention a banking product or service only in passing, as a neutral fact, with no request"}
EXTRA_LINES = {
    "sequential": "Express the LATER request as something to do after the earlier request (e.g. 'first ..., then ...')",
    "last_week": "Mention 'last week' for the NOW request, but make clear it is still unresolved.",
}
MAX_ATTEMPTS, MAX_REPLACEMENTS = 3, 10          # round 2 uses 4 attempts (see main)
MIN_FOR_ANNOTATION = 18                # timing batch: enough messages to time annotation and measure disagreement
MIN_FOR_ANNOTATION_R2 = 15            # round 2: stricter checks; 16/20 accepted in run 3 (failures mostly k = 3)
MAX_REPLACEMENTS_PER_SPEC = 1          # after that, the spec is recorded as failed and the run moves on
MAX_REPLACEMENTS_PER_SPEC_R2 = 2       # round 2: replacements redraw labels (hard labels such as verify_top_up failed
                                       # on every attempt when the replacement kept them)
ANNOTATE_MAX_R2 = 20                   # round 2: annotation package size cap
BY_LABEL: dict = {}                    # set in main(); used by redraw_labels
STATE_MEANING = {"DONE": "already resolved — say so",
                 "DECLINED": "the customer explicitly does NOT want this",
                 "NOW": "the customer wants this handled now",
                 "LATER": "the customer wants this later, after something else or once a condition is met"}
# cue pools (configs/cue_pools.yaml) that fit each state; temporal cues are shared on purpose
STATE_POOLS = {"DONE": ["completion", "temporal_shared"], "DECLINED": ["negation"],
               "NOW": ["immediacy", "temporal_shared"], "LATER": ["deferral"]}


def cue_suggestions(state: str, record_id: str, n: int, allowed: list[str], force_last_week: bool = False) -> list[str]:
    """2-3 allowed cue phrases fitting the state, chosen deterministically per (record, intent)."""
    cfg = yaml.safe_load((ROOT / "configs" / "cue_pools.yaml").read_text(encoding="utf-8"))
    cands = sorted({p for pool in STATE_POOLS[state] for p in cfg[pool] if p in allowed})
    rng = np.random.default_rng(int.from_bytes(f"{record_id}:{n}".encode(), "big") % (2**32))
    pick = [str(x) for x in rng.choice(cands, size=min(3, len(cands)), replace=False)]
    if force_last_week:
        pick = ["last week"] + [p for p in pick if p != "last week"][:2]
    return pick
CHECK_NAMES = ["api_ok", "not_truncated", "provider_pinned", "json_schema", "spec_match", "word_count",
               "spans_verbatim", "reserved_cue_absent", "not_duplicate", "now_implicit", "label_paraphrased",
               "declined_final", "no_filler", "label_supported"]   # label_supported: round >= 2, run last


# ---------------------------------------------------------------- inputs
def load_sources(names: list[str]) -> dict[str, list[dict]]:
    """label -> list of eligible source rows (train / dev_tune pools only) with their text."""
    man = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    man = man[(man["generation_eligible"].astype(str) == "True") & man["pool"].isin(["train", "dev_tune"])
              & (man["official_split"] == "train")]
    texts = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")["text"].tolist()
    by_label: dict[str, list[dict]] = {}
    for r in man.sort_values("official_index").itertuples():
        by_label.setdefault(r.label, []).append(
            {"source_id": r.source_id, "source_text": " ".join(texts[r.official_index].split())})
    assert set(by_label) <= set(names)
    return by_label


def load_cues() -> tuple[list[str], list[str]]:
    """(allowed, reserved): all pool phrases except the reserved test-only ones."""
    cfg = yaml.safe_load((ROOT / "configs" / "cue_pools.yaml").read_text(encoding="utf-8"))
    reserved = list(cfg.get("reserved_test_only") or [])
    allowed = [p for key, pool in cfg.items() if key != "reserved_test_only" for p in pool if p not in reserved]
    return allowed, reserved


# ---------------------------------------------------------------- specs
def balanced_states(total: int, forced: list[str], rng) -> list[str]:
    """Balanced multiset of `total` states minus the forced ones, shuffled (3 extra states picked at random)."""
    pool = [s for s in STATES for _ in range(total // 4)]
    pool += [STATES[i] for i in rng.choice(4, size=total % 4, replace=False)]
    for s in forced:
        if s in pool:
            pool.remove(s)
    pool = list(rng.permutation(pool))
    return pool


def build_specs(by_label: dict[str, list[dict]], rng, offset: int = 0) -> list[dict]:
    """20 deterministic specs with the required coverage forced by construction."""
    k_list = [int(k) for k in rng.permutation(K_COMPOSITION)]
    specs = [{"record_id": f"{PREFIX}-{offset + i + 1:03d}", "k": k, "slots": [None] * k, "flags": {}} for i, k in enumerate(k_list)]
    multi = [s for s in specs if s["k"] >= 2]
    c_spec = multi[int(rng.integers(len(multi)))]                       # c: NOW then LATER
    rest = [s for s in specs if s["k"] >= 1 and s is not c_spec]
    a_spec, d_spec, b1, b2 = [rest[i] for i in rng.permutation(len(rest))[:4]]  # distinct specs

    def put(spec, state, pos=None, label=None):
        free = [i for i, s in enumerate(spec["slots"]) if s is None]
        i = pos if pos is not None else int(rng.choice(free))
        spec["slots"][i] = {"state": state, "label": label}
        return i

    i = int(rng.integers(c_spec["k"] - 1))                              # NOW at i, LATER at some j > i
    j = int(rng.integers(i + 1, c_spec["k"]))
    put(c_spec, "NOW", i); put(c_spec, "LATER", j); c_spec["flags"]["sequential"] = True
    put(a_spec, "NOW", label=str(rng.choice(BANK_DECLINED))); a_spec["flags"]["bank_declined_now"] = True
    put(d_spec, "NOW"); d_spec["flags"]["last_week"] = True
    put(b1, "DECLINED"); put(b2, "DECLINED")
    b1["flags"]["customer_declined"] = b2["flags"]["customer_declined"] = True

    total = sum(s["k"] for s in specs)
    forced = ["NOW", "LATER", "NOW", "NOW", "DECLINED", "DECLINED"]
    fill = balanced_states(total, forced, rng)
    labels = sorted(by_label)
    types = yaml.safe_load((ROOT / "configs" / "label_types.yaml").read_text(encoding="utf-8"))
    compat = {l: set(types["allowed_states"][t]) for l, t in types["labels"].items()}   # label -> allowed states
    for s in specs:
        for slot_i, slot in enumerate(s["slots"]):
            if slot is None:
                s["slots"][slot_i] = {"state": fill.pop(0), "label": None}
        used = {x["label"] for x in s["slots"] if x["label"]}
        for slot in s["slots"]:                                          # distinct labels inside a message
            if slot["label"] is None:
                slot["label"] = str(rng.choice([l for l in labels if l not in used and slot["state"] in compat[l]]))
                used.add(slot["label"])
        s["intents"] = []
        for slot in s.pop("slots"):
            src = by_label[slot["label"]][int(rng.integers(len(by_label[slot["label"]])))]
            s["intents"].append({"label": slot["label"], "state": slot["state"], **src})
        s["style"], s["tone"] = str(rng.choice(STYLES)), str(rng.choice(TONES))
        s["length_bin"] = f"k{s['k']}"
        s["min_words"], s["max_words"] = LENGTH_BY_K[s["k"]]
    zero = [s for s in specs if s["k"] == 0]
    zero[0]["zero_kind"], zero[1]["zero_kind"] = "generic", "hard_negative"
    for s in specs:
        if ROUND >= 2:
            add_style_flags(s)
        else:
            s["now_implicit"] = False
    return specs


# ---------------------------------------------------------------- prompt
def load_prompt() -> tuple[str, str, str]:
    """(system text, GENERATE template, GENERATE_ZERO template) from prompts/generate_v1.txt, comments stripped."""
    raw = (ROOT / "prompts" / "generate_v1.txt").read_text(encoding="utf-8")
    sections = re.split(r"^={5,}\s*$", raw, flags=re.M)

    def clean(block: str) -> str:
        lines = [re.sub(r"\s+#.*$", "", l).rstrip() for l in block.splitlines() if not l.lstrip().startswith("#")]
        return "\n".join(lines).strip()

    system = clean(sections[0].split("SYSTEM:", 1)[1])
    user = next(s for s in sections if re.search(r"USER — MODE: GENERATE\s*\n", s))
    zero = next(s for s in sections if "USER — MODE: GENERATE_ZERO" in s)
    return (system, clean(user.replace("USER — MODE: GENERATE", "", 1)),
            clean(zero.replace("USER — MODE: GENERATE_ZERO", "", 1)))


def render_messages(spec: dict, system: str, template: str, allowed: list[str], reserved: list[str]) -> list[dict]:
    allowed = list(allowed)
    if spec["flags"].get("last_week") and "last week" not in allowed:
        allowed.append("last week")                                      # this spec must be allowed to use it
    forbidden = [p for p in reserved if not (spec["flags"].get("last_week") and p == "last week")]
    if spec["k"]:
        lines = []
        for n, x in enumerate(spec["intents"], 1):
            force = bool(spec["flags"].get("last_week")) and x["state"] == "NOW"
            if ROUND >= 2 and not (force and not spec["now_implicit"]):
                lines.append(intent_line(n, x, spec["record_id"], spec["now_implicit"],
                                         {"allowed": allowed, "pools": yaml.safe_load(
                                             (ROOT / "configs" / "cue_pools.yaml").read_text(encoding="utf-8"))}))
                continue
            sugg = cue_suggestions(x["state"], spec["record_id"], n, allowed, force_last_week=force)
            lines.append(f'{n}. {x["label"]} — topic example: "{x["source_text"]}" — state: {x["state"]} '
                         f'({STATE_MEANING[x["state"]]}) — cue suggestions: {" / ".join(sugg)}')
    else:
        lines = ["(none)"]
    fills = {"{style}": spec["style"], "{tone}": spec["tone"], "{min_words}": str(spec["min_words"]),
             "{max_words}": str(spec["max_words"]), "{intent_list}": "\n".join(lines),
             "{k_words}": {0: "ZERO", 1: "ONE", 2: "TWO", 3: "THREE"}[spec["k"]],
             "{allowed_cues}": ", ".join(allowed), "{forbidden_cues}": ", ".join(forbidden) or "none",
             "{zero_intent_kind}": (zero_situation(spec["record_id"], spec["zero_kind"]) if ROUND >= 2 else
                                    ZERO_KINDS[spec["zero_kind"]]) if spec["k"] == 0 else "not applicable",
             "{examples}": pick_examples(spec["record_id"], spec["k"] == 0)}
    gen_template, zero_template = template                              # GENERATE / GENERATE_ZERO (k = 0)
    user = gen_template if spec["k"] else zero_template
    for key, val in fills.items():
        user = user.replace(key, val)
    extras = [EXTRA_LINES[f] for f in ("sequential", "last_week") if spec["flags"].get(f)]
    user = "\n".join([user] + extras)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def redraw_labels(spec: dict, rng) -> dict:
    """Round-2 replacement: keep k, states, flags, style, tone and length; draw new compatible, distinct labels and
    sources (a label forced by the bank_declined_now flag is kept)."""
    types = yaml.safe_load((ROOT / "configs" / "label_types.yaml").read_text(encoding="utf-8"))
    compat = {l: set(types["allowed_states"][t]) for l, t in types["labels"].items()}
    keep = {x["label"] for x in spec["intents"]
            if spec["flags"].get("bank_declined_now") and x["label"] in BANK_DECLINED}
    old = {x["label"] for x in spec["intents"]}
    used, intents = set(keep), []
    for x in spec["intents"]:
        lab = x["label"]
        if lab not in keep:
            cands = [l for l in sorted(BY_LABEL) if l not in used and l not in old and x["state"] in compat.get(l, set())]
            lab = str(rng.choice(cands))
        used.add(lab)
        src = BY_LABEL[lab][int(rng.integers(len(BY_LABEL[lab])))]
        intents.append({"label": lab, "state": x["state"], **src})
    return add_style_flags({**spec, "intents": intents})


def build_schema(names: list[str]) -> dict:
    item = {"type": "object", "additionalProperties": False, "required": ["label", "state", "evidence_span"],
            "properties": {"label": {"type": "string", "enum": names},
                           "state": {"type": "string", "enum": STATES},
                           "evidence_span": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": ["message", "intents"],
            "properties": {"message": {"type": "string"},
                           "intents": {"type": "array", "maxItems": 3, "items": item}}}


# ---------------------------------------------------------------- checks
def ngrams(text: str, n: int = 5) -> set[str]:
    t = " ".join(text.lower().split())
    return {t[i:i + n] for i in range(max(len(t) - n + 1, 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def parse_output(content: str | None, names: set[str]) -> dict | None:
    """The parsed object if it satisfies the output schema, else None."""
    try:
        obj = json.loads(content or "")
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"message", "intents"} or not isinstance(obj["message"], str):
        return None
    if not isinstance(obj["intents"], list) or len(obj["intents"]) > 3:
        return None
    for it in obj["intents"]:
        if not (isinstance(it, dict) and set(it) == {"label", "state", "evidence_span"}
                and it["label"] in names and it["state"] in STATES and isinstance(it["evidence_span"], str)):
            return None
    return obj


def spans_ok(msg: str, intents: list[dict]) -> bool:
    """Every span is a non-empty exact substring (first occurrence) and spans do not overlap."""
    spans = []
    for it in intents:
        s = it["evidence_span"]
        pos = msg.find(s) if s else -1
        if pos < 0:
            return False
        spans.append((pos, pos + len(s)))
    spans.sort()
    return all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))


def run_checks(res, spec: dict, names: set[str], reserved: list[str], accepted_msgs: list[str]) -> tuple[dict, dict | None]:
    checks = dict.fromkeys(CHECK_NAMES, False)
    checks["api_ok"] = bool(res.ok and res.content)
    checks["not_truncated"] = checks["api_ok"] and res.finish_reason != "length"
    checks["provider_pinned"] = GEN["provider_substr"] in (res.provider or "").lower()
    obj = parse_output(res.content, names) if checks["api_ok"] else None
    checks["json_schema"] = obj is not None
    if obj:
        msg = obj["message"]
        want = Counter((x["label"], x["state"]) for x in spec["intents"])
        checks["spec_match"] = Counter((x["label"], x["state"]) for x in obj["intents"]) == want
        checks["word_count"] = spec["min_words"] <= len(msg.split()) <= spec["max_words"]
        checks["spans_verbatim"] = spans_ok(msg, obj["intents"])
        banned = [p for p in reserved if not (spec["flags"].get("last_week") and p == "last week")]
        checks["reserved_cue_absent"] = not any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", msg, re.I) for p in banned)
        grams = ngrams(msg)
        checks["not_duplicate"] = all(jaccard(grams, ngrams(m)) < 0.8 for m in accepted_msgs)
        checks["now_implicit"] = not spec.get("now_implicit") or IMMEDIACY_RE.search(msg) is None
        checks["label_paraphrased"] = not any(label_named(x["label"], msg) for x in spec["intents"] if x.get("paraphrase"))
        checks["declined_final"] = ROUND < 2 or declined_final(obj["intents"])
        checks["no_filler"] = ROUND < 2 or no_filler(msg, spec["k"])
    return checks, obj


# ---------------------------------------------------------------- generation loop
def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def generate(specs, system, template, allowed, reserved, schema, names) -> dict:
    """Run all specs with retries and replacements; returns state for the outputs."""
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True, "schema": schema}}
    all_specs, attempts, accepted, replacements, stopped, failed = list(specs), [], [], 0, None, []
    nameset = set(names)
    verifier = Verifier(names) if ROUND >= 2 else None
    att_file = open(OUT / "attempts.jsonl", "w", encoding="utf-8", newline="\n")
    try:
        for base in specs:
            spec, done = base, False
            while not done:
                messages = render_messages(spec, system, template, allowed, reserved)
                for attempt in range(1, MAX_ATTEMPTS + 1):
                    try:
                        res = chat(messages, record_id=spec["record_id"], attempt=attempt, **GEN["kw"],
                                   purpose=f"task3_timing_batch_r{ROUND}", response_format=fmt)
                    except BudgetError as e:
                        stopped = str(e)
                        raise
                    checks, obj = run_checks(res, spec, nameset, reserved, [a["message"] for a in accepted])
                    checks["label_supported"] = True
                    reason = next((c for c in CHECK_NAMES if not checks[c]), None)
                    verdict = None
                    if reason is None and verifier is not None:
                        verdict = verifier(obj["message"], record_id=spec["record_id"], attempt=attempt,
                                           purpose=f"task3_r{ROUND}")
                        checks["label_supported"] = label_supported([x["label"] for x in spec["intents"]], verdict)
                        reason = None if checks["label_supported"] else "label_supported"
                    row = {"verifier": verdict, "record_id": spec["record_id"], "attempt": attempt, "seed": res.seed,
                           "prompt_id": "generate_v1", "mode": "GENERATE" if spec["k"] else "GENERATE_ZERO", "messages": messages,
                           "content": res.content, "finish_reason": res.finish_reason, "provider": res.provider,
                           "generation_id": res.generation_id, "input_tokens": res.input_tokens,
                           "output_tokens": res.output_tokens, "cost_usd": res.cost_usd, "checks": checks,
                           "decision": "reject" if reason else "accept", "rejection_reason": reason,
                           "error": res.error, "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
                    attempts.append(row)
                    att_file.write(json.dumps(row, ensure_ascii=False) + "\n"); att_file.flush()
                    print(f"{spec['record_id']} attempt {attempt}: {row['decision']} {reason or ''} (${res.cost_usd:.5f})")
                    if not reason:
                        accepted.append({"record_id": spec["record_id"], "spec": spec,
                                         "message": obj["message"], "intents": obj["intents"],
                                         "verifier_intents": verdict["intents"] if verdict else None,
                                         "state_flags": state_flags([(x["label"], x["state"]) for x in spec["intents"]],
                                                                    verdict) if verdict else []})
                        done = True
                        break
                if done:
                    break
                used = sum(1 for x in all_specs if x.get("replaces") == base["record_id"])
                per_spec = MAX_REPLACEMENTS_PER_SPEC if ROUND < 2 else MAX_REPLACEMENTS_PER_SPEC_R2
                if used >= per_spec or replacements >= MAX_REPLACEMENTS:   # replacements per spec used up: move on
                    failed.append(base["record_id"])
                    print(f"{base['record_id']}: FAILED after replacement; moving on")
                    break
                replacements += 1
                spec = {**base, "record_id": f"{PREFIX}-{100 + replacements}", "replaces": base["record_id"]}
                if ROUND >= 2:                       # round 2: same states, style and tone; new labels and sources
                    spec = redraw_labels(spec, np.random.default_rng(SPEC_SEED + replacements))
                all_specs.append(spec)
    except (BudgetError, RuntimeError) as e:
        stopped = stopped or str(e)
        print(f"STOPPED: {stopped}")
    finally:
        att_file.close()
    return {"specs": all_specs, "attempts": attempts, "accepted": accepted,
            "replacements": replacements, "stopped": stopped, "failed_specs": failed}


# ---------------------------------------------------------------- outputs
def spec_match_detail(att: list[dict]) -> dict:
    """Why spec_match failed: extra intents added, intents missing, or wrong state on a requested label."""
    out = Counter()
    for a in att:
        if a["rejection_reason"] != "spec_match":
            continue
        try:
            got = Counter((i["label"], i["state"]) for i in json.loads(a["content"])["intents"])
        except Exception:
            continue
        want = Counter()
        for m in a["messages"][1]["content"].splitlines():
            mm = re.match(r"\d+\. (\S+) — .* — state: (\w+)", m)
            if mm:
                want[(mm.group(1), mm.group(2))] += 1
        got_labels, want_labels = {l for l, _ in got}, {l for l, _ in want}
        if got_labels - want_labels:
            out["extra_intent_added"] += 1
        if want_labels - got_labels:
            out["requested_intent_missing"] += 1
        if any(l in want_labels and (l, s) not in want for l, s in got):
            out["wrong_state_on_requested_label"] += 1
    return dict(out)


def summarize(state: dict) -> dict:
    att, acc = state["attempts"], state["accepted"]
    out_tok = [a["output_tokens"] for a in att]
    cost = sum(a["cost_usd"] for a in att)
    flags = [a["spec"]["flags"] for a in acc]
    declined = sum(1 for a in acc for i in a["intents"] if i["state"] == "DECLINED")
    by_attempt = {n: {"attempts": sum(a["attempt"] == n for a in att),
                      "accepted": sum(a["attempt"] == n and a["decision"] == "accept" for a in att)}
                  for n in range(1, MAX_ATTEMPTS + 1)}
    for v in by_attempt.values():
        v["acceptance_rate"] = round(v["accepted"] / v["attempts"], 3) if v["attempts"] else None
    return {"attempts": len(att), "accepted": len(acc), "acceptance_by_attempt_number": by_attempt,
            "rejections_by_reason": dict(Counter(a["rejection_reason"] for a in att if a["rejection_reason"])),
            "truncations": sum(a["finish_reason"] == "length" for a in att),
            "output_tokens_mean": round(float(np.mean(out_tok)), 1) if att else None,
            "output_tokens_max": max(out_tok) if att else None,
            "input_tokens_mean": round(float(np.mean([a["input_tokens"] for a in att])), 1) if att else None,
            "cost_usd_total": round(cost, 6), "cost_usd_mean_per_attempt": round(cost / len(att), 6) if att else None,
            "replacements_used": state["replacements"], "stopped_reason": state["stopped"],
            "failed_specs": state["failed_specs"],
            "spec_match_failures_detail": spec_match_detail(att),
            "required_coverage_accepted": {
                "a_bank_declined_now": any(f.get("bank_declined_now") for f in flags),
                "b_two_customer_declined": declined >= 2,
                "c_sequential_now_then_later": any(f.get("sequential") for f in flags),
                "d_last_week_now": any(f.get("last_week") for f in flags)}}


def write_annotation_package(accepted: list[dict]) -> None:
    """Two blind CSVs (different shuffles) + the key; no gold labels in the CSVs."""
    ANNOT.mkdir(parents=True, exist_ok=True)
    cols = ["item_no", "message", "n_intents"]
    for n in (1, 2, 3):
        cols += [f"i{n}_{f}" for f in ("description", "label", "status", "polarity", "timing", "evidence_span")]
    cols += ["naturalness", "minutes_spent", "notes"]
    key_rows = []
    for who, seed in (("shai", 1), ("liza", 2)):
        order = np.random.default_rng(seed).permutation(len(accepted))
        with open(ANNOT / f"annotation_{who}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for item_no, idx in enumerate(order, 1):
                w.writerow({"item_no": item_no, "message": accepted[idx]["message"]})
                key_rows.append({"annotator": who, "item_no": item_no, "record_id": accepted[idx]["record_id"]})
    with open(OUT / "annotation_key.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["annotator", "item_no", "record_id"], lineterminator="\n")
        w.writeheader(); w.writerows(key_rows)
    (ANNOT / "README.md").write_text(README, encoding="utf-8", newline="\n")


README = """# Task 3 - blind annotation of the timing batch

You each annotate the same customer messages, in a different order, **independently and blind**.

- Annotate on your own. Do **not** discuss the messages and do **not** open `data/generated/` until both of you are done
  (it contains the intended labels).
- Follow `docs/annotation_guide.md` (draft).
- Fill in your file: `annotation_shai.csv` (Shai) or `annotation_liza.csv` (Liza). Leave `item_no` and `message` unchanged.
- Allowed values:
  - `n_intents`: 0, 1, 2, 3 or unclear
  - `iN_label`: one of the 77 BANKING77 labels, or unclear
  - `iN_status`: done / open
  - `iN_polarity`: want / not_want / N/A
  - `iN_timing`: now / later / N/A
  - `naturalness`: ok / not ok
- `iN_description` and `iN_evidence_span` are free text (shortest supporting span).
- Write `minutes_spent` for every message (time from first reading to finished annotation).
- When done, save the CSV and tell Claude.
"""


# ---------------------------------------------------------------- main
def print_table(specs: list[dict]) -> None:
    print(f"{'id':7} {'k':1} {'style':16} {'tone':10} {'len':5} flags / intents")
    for s in specs:
        intents = "; ".join(f"{x['label']}:{x['state']}" for x in s["intents"]) or f"({s['zero_kind']})"
        print(f"{s['record_id']:7} {s['k']:1} {s['style']:16} {s['tone']:10} {s['length_bin']:5} "
              f"{','.join(s['flags']) or '-':20} {intents}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="build specs and print the first prompt; no API calls")
    ap.add_argument("--round", type=int, default=1, choices=sorted(ROUNDS),
                    help="1 = original batch; 2 = implicit-NOW / paraphrase batch after annotation round 1")
    ap.add_argument("--generator", default="8b", choices=sorted(GENERATORS),
                    help="8b = plan generator; 70b = experiment (outputs get a _70b suffix)")
    args = ap.parse_args()
    global OUT, ANNOT, SPEC_SEED, PREFIX, ROUND, GEN
    out_name, annot_name, SPEC_SEED, PREFIX = ROUNDS[args.round]
    GEN = GENERATORS[args.generator]
    out_name, annot_name = out_name + GEN["suffix"], annot_name + GEN["suffix"]
    OUT, ANNOT, ROUND = ROOT / "data" / "generated" / out_name, ROOT / "reports" / "task3" / annot_name, args.round
    global MAX_ATTEMPTS
    if ROUND >= 2:
        MAX_ATTEMPTS = 8      # round 2: stricter checks + verifier; ~15-25% per attempt before the verifier (runs 1-4)

    names = label_names(ROOT / "data" / "raw" / "README.md")
    by_label = load_sources(names)
    BY_LABEL.update(by_label)
    allowed, reserved = load_cues()
    specs = build_specs(by_label, np.random.default_rng(SPEC_SEED))
    if ROUND == 2:     # round 2: ~55% of specs survive the stricter checks + verifier, so draw a second set of 20
        specs += build_specs(by_label, np.random.default_rng(SPEC_SEED + 1000), offset=200)
        global MAX_REPLACEMENTS
        MAX_REPLACEMENTS = 40
    system, gen_t, zero_t = load_prompt()
    template = (gen_t, zero_t)
    schema = build_schema(names)
    OUT.mkdir(parents=True, exist_ok=True)
    write_jsonl(OUT / "specs.jsonl", specs)

    if args.dry_run:
        print_table(specs)
        msgs = render_messages(specs[0], system, template, allowed, reserved)
        print(f"\n--- first rendered prompt ({specs[0]['record_id']}) ---\n[SYSTEM]\n{msgs[0]['content']}\n\n[USER]\n{msgs[1]['content']}")
        print(f"\nJSON schema size: {len(json.dumps(schema))} chars; reserved cues: {reserved or 'none'}")
        return

    state = generate(specs, system, template, allowed, reserved, schema, names)
    write_jsonl(OUT / "specs.jsonl", state["specs"])
    write_jsonl(OUT / "accepted.jsonl", state["accepted"])
    summary = summarize(state)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if ROUND == 3:
        print("round 3 (generator comparison): no annotation package; Claude reviews the outputs first")
    elif len(state["accepted"]) >= (MIN_FOR_ANNOTATION_R2 if ROUND >= 2 else MIN_FOR_ANNOTATION):
        # round 2: annotate at most ANNOTATE_MAX_R2 messages, first set first (spec order, as generated)
        write_annotation_package(state["accepted"][:ANNOTATE_MAX_R2] if ROUND >= 2 else state["accepted"])
    else:
        print(f"WARNING: fewer than {MIN_FOR_ANNOTATION} accepted messages; annotation package not written")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
