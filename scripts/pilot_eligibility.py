"""Generator eligibility pilot (task 3; protocol: reports/task3/final_generation_protocol_proposal.md + the team's final
review of 2026-12-06). Llama 3.3 70B (DeepInfra fp8) vs GPT-4.1-mini (OpenAI), prompt v2, identical everything else.

Stages (run from the repo root, in order):
  .venv/Scripts/python scripts/pilot_eligibility.py freeze    # draw + freeze 8 assignments, targets, cues, config (no API)
  .venv/Scripts/python scripts/pilot_eligibility.py run       # paid: <= $0.08 ENFORCED ceiling, then verifier diagnostics
  .venv/Scripts/python scripts/pilot_eligibility.py package   # blind annotation sheets (no labels, no generator)

Design rules implemented here:
- 8 fixed assignments (k = 0,0,1,1,2,2,3,3; one generic + one banking hard negative; all four states among the base
  intents), drawn with the label-first sampler from TRAIN-pool sources only; not conditioned on any generator result.
- Per k >= 1 assignment: one target intent with a contrast transition (valid for its label; DECLINED only for action
  labels), a frozen ordered list of probe cues (never reserved), and REWORD/CONTRAST/PROBE on the same target.
- Up to 3 attempts per message, deterministic checks only, NO verifier filter, NO replacements. A failed base is
  recorded under its assignment ID and its edits are not attempted (they count as failed units/groups).
- Generators alternate who goes first per assignment; duplicate detection is per generator only.
- Enforced spending ceiling: before every call, spent + worst-case cost of that call must stay <= CEILING_USD;
  otherwise the run stops and reports. Verifier diagnostics run after generation and count toward the ceiling.
- Labels stay out of git until annotation is frozen: frozen.json lives in data/generated/pilot/ (git-ignored),
  its SHA-256 is committed in reports/task3/pilot/FROZEN.md before any output exists.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import generation as g1  # noqa: E402
from scripts.qs import gen_v2 as g2  # noqa: E402
from scripts.qs.openrouter import BudgetError, chat  # noqa: E402
from scripts.qs.verifier import Verifier, VERIFIER_PRICE  # noqa: E402

OUT = ROOT / "data" / "generated" / "pilot"
REP = ROOT / "reports" / "task3" / "pilot"
CEILING_USD = 0.08
MAX_ATTEMPTS = 3
FIRST_SEED = 4001
K_LIST = [0, 0, 1, 1, 2, 2, 3, 3]
CONTROLLED_CUES = [("NOW", "last week"), ("DONE", "this morning")]   # temporal cues used against their stereotype / as usual
GENERATORS = {
    "llama33_70b": {"model": "meta-llama/llama-3.3-70b-instruct",
                    "provider": {"order": ["deepinfra"], "only": ["deepinfra"], "quantizations": ["fp8"],
                                 "allow_fallbacks": False, "require_parameters": True, "data_collection": "deny"},
                    "price": {"prompt": 0.10e-6, "completion": 0.32e-6}, "provider_substr": "deepinfra"},
    "gpt41mini": {"model": "openai/gpt-4.1-mini",
                  "provider": {"order": ["openai"], "only": ["openai"], "allow_fallbacks": False,
                               "require_parameters": True, "data_collection": "deny"},
                  "price": {"prompt": 0.40e-6, "completion": 1.60e-6}, "provider_substr": "openai"},
}
DECODING = {"temperature": 0.8, "top_p": 0.95, "max_tokens": 400}
ELIGIBILITY = {
    "base_valid_min": "7 of 8 (both zero-intent results reported separately)",
    "topic_errors_max": "1 across all 26 messages (missing, extra, wrong or unsupported intent; a message never "
                        "produced is a generation failure, counted separately, not a topic error)",
    "complete_SCF_triples_min": "5 of 6",
    "probe_groups_min": "5 of 6",
    "all_groups_min": "16 of 18",
    "selection": "both eligible -> lower projected cost per complete valid S/CF group within the $10 cap at existing "
                 "sizes; one eligible -> it if within cap; neither -> diagnose, then one targeted revision proposal. "
                 "No significance tests; no selection before human adjudication.",
}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------- freeze
def draw(seed: int):
    names, compat = g1.load_label_types()
    by_label = g1.load_sources("pilot_main")            # TRAIN-pool sources only
    rng = np.random.default_rng(seed)
    S = g1.Sampler(by_label, compat, rng)
    ks = [int(k) for k in rng.permutation(K_LIST)]
    flags = g1.action_flags(sum(ks), rng)
    styles, tones = g1.balanced_cycle(8, g1.STYLES, rng), g1.balanced_cycle(8, g1.TONES, rng)
    out, pos, zero_i = [], 0, 0
    for i, k in enumerate(ks):
        aid = f"pa-{i + 1:02d}"
        intents = S.intents_label_first(flags[pos:pos + k]) if k else []
        pos += k
        for x in intents:                                   # second topic reference: least-used other source
            others = [s for s in by_label[x["label"]] if s["source_id"] != x["source_id"]]
            m = min(S.source_use[s["source_id"]] for s in others)
            cands = [s for s in others if S.source_use[s["source_id"]] == m]
            s2 = cands[int(rng.integers(len(cands)))]
            S.source_use[s2["source_id"]] += 1
            x["refs"] = [{"source_id": x.pop("source_id"), "source_text": x.pop("source_text")}, dict(s2)]
            x["now_implicit"] = x["state"] == "NOW" and g1._unit(f"{aid}:{x['label']}:now") < g2.P_NOW_IMPLICIT
            x["paraphrase"] = g1._unit(f"{aid}:{x['label']}:para") < g2.P_PARAPHRASE
            x["controlled_cue"] = None
        a = {"id": aid, "k": k, "intents": intents, "style": styles[i], "tone": tones[i],
             "zero_kind": (["generic", "hard_negative"][zero_i] if k == 0 else None)}
        zero_i += k == 0
        out.append(a)
    states = {x["state"] for a in out for x in a["intents"]}
    return out, states == set(g2.STATES)


def choose_targets(assigns: list[dict]) -> None:
    """Per k >= 1 assignment: target intent + contrast new state, maximising (1) all four states appearing as NEW
    states, (2) every state as old or new, (3) distinct transitions; deterministic."""
    opts = []
    for a in [a for a in assigns if a["k"]]:
        o = [(x["label"], x["state"], new) for x in a["intents"] for new in g2.STATES
             if g2.valid_transition(x["label"], x["state"], new)]
        opts.append((a, o))
    best, best_key = None, None
    for combo in itertools.product(*[o for _, o in opts]):
        news = {c[2] for c in combo}
        cover = {c[1] for c in combo} | news
        key = (len(news), len(cover), len(set((c[1], c[2]) for c in combo)))
        if best_key is None or key > best_key:
            best, best_key = combo, key
    cues = g1.load_cues()
    for (a, _), (lab, old, new) in zip(opts, best):
        probe_opts = g1.probe_cue_options(old, cues)
        r = int(g1._unit(f"{a['id']}:probe") * len(probe_opts))
        a["target"] = {"label": lab, "base_state": old, "contrast_new_state": new,
                       "contrast_now_implicit": new == "NOW" and g2.contrast_now_flag(a["id"], lab),
                       "probe_cue_options": (probe_opts[r:] + probe_opts[:r])[:3]}
    return best_key


def assign_controlled_cues(assigns: list[dict]) -> list[str]:
    done = []
    for state, cue in CONTROLLED_CUES:
        for a in assigns:
            x = next((x for x in a["intents"] if x["state"] == state and not x["controlled_cue"]
                      and not any(y["controlled_cue"] for y in a["intents"])), None)
            if x:
                x["controlled_cue"] = cue
                done.append(f"{a['id']}:{state}:{cue}")
                break
    return done


def freeze() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    REP.mkdir(parents=True, exist_ok=True)
    if (OUT / "frozen.json").exists():
        sys.exit("frozen.json already exists: the pilot is frozen. Delete it only if no output was generated.")
    seed, redraws = FIRST_SEED, 0
    while True:
        assigns, ok = draw(seed)
        if ok:
            break
        seed, redraws = seed + 1, redraws + 1
    cover_key = choose_targets(assigns)
    cues_done = assign_controlled_cues(assigns)
    for a in assigns:                                       # feasibility-audit flags (review only, never exclusion)
        a["audit_flags"] = audit_flags(a)
    frozen = {"frozen_utc": now(), "sampler_seed": seed, "redraws_for_state_coverage": redraws,
              "assignments": assigns, "target_coverage_key(new_states,all_states,distinct_transitions)": cover_key,
              "controlled_cues": cues_done, "prompt_id": g2.PROMPT_ID, "prompt_sha256": g2.prompt_sha256(),
              "generators": GENERATORS, "decoding": DECODING, "max_attempts": MAX_ATTEMPTS,
              "ceiling_usd": CEILING_USD, "eligibility": ELIGIBILITY,
              "verifier": {"role": "diagnostic only", "model": "meta-llama/llama-3.3-70b-instruct", "prompt": "verify_v1"},
              "order_rule": "assignment i: llama33_70b first if i is even, gpt41mini first if odd",
              "duplicates": "checked within each generator only; a matched group is exempt from itself"}
    (OUT / "frozen.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    flags_n = sum(bool(a["audit_flags"]) for a in assigns)
    (REP / "FROZEN.md").write_text(f"""# Eligibility pilot — frozen before any output (task 3)

Frozen (UTC): {frozen['frozen_utc']}. The assignments themselves (labels, states, targets, transitions, probe cues)
stay in the git-ignored `data/generated/pilot/frozen.json` until both blind annotations are frozen; this file commits
their fingerprint so they cannot change unnoticed.

| Item | Value |
| --- | --- |
| `frozen.json` SHA-256 | `{sha(OUT / 'frozen.json')}` |
| Prompt | `prompts/generate_v2.txt`, SHA-256 `{frozen['prompt_sha256']}` |
| Sampler | label-first (action labels 40%), TRAIN-pool sources, seed {seed} ({redraws} redraw(s) for all-four-states coverage) |
| Assignments | 8: k = 0,0,1,1,2,2,3,3 (one generic, one banking hard negative); feasibility-audit flags on {flags_n} (review only) |
| Edits | per k >= 1 assignment: REWORD_EDIT, CONTRAST_EDIT, PROBE_EDIT on the same target intent |
| Controlled cues | {len(cues_done)} intent(s) with a required temporal cue (mechanism test) |
| Generators | Llama 3.3 70B (OpenRouter, DeepInfra fp8) · GPT-4.1-mini (OpenRouter, OpenAI) |
| Decoding | temperature 0.8, top-p 0.95, max_tokens 400, seed = SHA-256(record_id:attempt) rule |
| Attempts | ≤ {MAX_ATTEMPTS} per message, deterministic checks only, no verifier filter, no replacements |
| Spending ceiling | ${CEILING_USD:.2f}, enforced before every call (worst-case cost of the call) |
| Verifier | Llama 3.3 70B, `verify_v1`, diagnostic only |

**Eligibility criteria (fixed now):**
{chr(10).join(f'- {k}: {v}' for k, v in ELIGIBILITY.items())}
""", encoding="utf-8", newline="\n")
    print(json.dumps({"seed": seed, "redraws": redraws, "coverage": cover_key, "controlled_cues": cues_done,
                      "audit_flags": {a["id"]: a["audit_flags"] for a in assigns if a["audit_flags"]}}, indent=1))


def audit_flags(a: dict) -> list[str]:
    import yaml
    from scripts.qs.verifier import FAMILIES
    types = yaml.safe_load((ROOT / "configs" / "label_types.yaml").read_text(encoding="utf-8"))["labels"]
    gen = {"card", "my", "account", "money", "payment", "transfer", "cash"}
    f, L = [], [x["label"] for x in a["intents"]]
    for p, q in itertools.combinations(L, 2):
        if q in FAMILIES.get(p, ()):
            f.append(f"same-family {p}/{q}")
        elif (set(g1.label_words(p)) - gen) & (set(g1.label_words(q)) - gen):
            f.append(f"shared-topic-word {p}/{q}")
    f += [f"info-DONE {x['label']}" for x in a["intents"] if types[x["label"]] == "info" and x["state"] == "DONE"]
    if sum(x["state"] == "DECLINED" for x in a["intents"]) >= 2:
        f.append("multi-refusal")
    if any(x["label"] == "terminate_account" and x["state"] == "DONE" for x in a["intents"]) and len(L) > 1:
        f.append("terminal-action-DONE with other requests")
    return f


# ---------------------------------------------------------------- run
class Ceiling:
    def __init__(self, limit: float):
        self.limit, self.spent = limit, 0.0

    def check(self, messages: list[dict], price: dict, max_tokens: int) -> None:
        worst = sum(len(m["content"]) for m in messages) / 3 * price["prompt"] + max_tokens * price["completion"]
        if self.spent + worst > self.limit:
            raise BudgetError(f"pilot ceiling: spent ${self.spent:.4f} + worst-case ${worst:.4f} > ${self.limit:.2f}")


def run() -> None:
    frozen_p = OUT / "frozen.json"
    frozen = json.loads(frozen_p.read_text(encoding="utf-8"))
    rec = (REP / "FROZEN.md").read_text(encoding="utf-8")
    assert sha(frozen_p) in rec, "frozen.json does not match the committed fingerprint"
    assert frozen["prompt_sha256"] == g2.prompt_sha256(), "prompt changed since freezing"
    if (OUT / "attempts.jsonl").exists():
        sys.exit("attempts.jsonl exists: the pilot has already run (no re-runs without the team's approval).")
    names, _ = g1.load_label_types()
    nameset = set(names)
    prompts, cues = g2.load_prompts_v2(), g1.load_cues()
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                  "schema": g1.build_schema(names)}}
    ceil = Ceiling(CEILING_USD)
    grams = {gname: {} for gname in GENERATORS}
    base_ok: dict[tuple, dict] = {}
    records, failures, stopped = [], [], None
    att_f = open(OUT / "attempts.jsonl", "w", encoding="utf-8", newline="\n")

    def attempt_unit(gname: str, a: dict, mode: str, messages: list[dict], ctx: dict, rid: str):
        gen = GENERATORS[gname]
        for attempt in range(1, MAX_ATTEMPTS + 1):
            ceil.check(messages, gen["price"], DECODING["max_tokens"])
            res = chat(messages, record_id=rid, attempt=attempt, purpose=f"pilot_{gname}", response_format=fmt,
                       model=gen["model"], provider=gen["provider"], price=gen["price"], **DECODING)
            ceil.spent += res.cost_usd
            obj = g2.parse_output(res.content, nameset) if res.ok else None
            checks = g2.run_checks_v2(res, obj, {**ctx, "provider_substr": gen["provider_substr"],
                                                  "grams": grams[gname]})
            reason = g2.first_failure(checks)
            att_f.write(json.dumps({"record_id": rid, "generator": gname, "assignment": a["id"], "mode": mode,
                                    "attempt": attempt, "seed": res.seed, "model": gen["model"],
                                    "provider": res.provider, "generation_id": res.generation_id,
                                    "prompt_id": g2.PROMPT_ID, "messages": messages, "content": res.content,
                                    "finish_reason": res.finish_reason, "input_tokens": res.input_tokens,
                                    "output_tokens": res.output_tokens, "cost_usd": res.cost_usd, "checks": checks,
                                    "decision": "reject" if reason else "accept", "rejection_reason": reason,
                                    "error": res.error, "timestamp": now()}, ensure_ascii=False) + "\n")
            att_f.flush()
            print(f"{rid} attempt {attempt}: {'reject ' + reason if reason else 'accept'} "
                  f"(pilot ${ceil.spent:.4f})", flush=True)
            if not reason:
                grams[gname][rid] = g1.ngrams(obj["message"])
                return obj, attempt
        return None, MAX_ATTEMPTS

    def expected_of(intents):
        return [{"label": x["label"], "state": x["state"], "now_implicit": bool(x.get("now_implicit")),
                 "paraphrase": bool(x.get("paraphrase")), "controlled_cue": x.get("controlled_cue")} for x in intents]

    assigns = frozen["assignments"]
    order = lambda i: list(GENERATORS) if i % 2 == 0 else list(reversed(list(GENERATORS)))  # noqa: E731
    try:
        for i, a in enumerate(assigns):                                    # base messages
            lo, hi = g1.LENGTH_BY_K[a["k"]]
            mode = "GENERATE" if a["k"] else ("GENERATE_ZERO_GENERIC" if a["zero_kind"] == "generic"
                                              else "GENERATE_ZERO_HARD")
            for gname in order(i):
                rid = f"pilot:{gname}:{a['id']}:base"
                ctx = {"mode": mode, "expected": expected_of(a["intents"]), "min_words": lo, "max_words": hi,
                       "reserved": cues["reserved"], "allow_reserved": None, "zero_kind": a["zero_kind"],
                       "exempt": set()}
                obj, n = attempt_unit(gname, a, mode, g2.render_base(a, prompts, cues), ctx, rid)
                if obj:
                    base_ok[(gname, a["id"])] = obj
                    records.append({"record_id": rid, "generator": gname, "assignment": a["id"], "mode": mode,
                                    "role": "base", "message": obj["message"], "intents": obj["intents"],
                                    "expected": expected_of(a["intents"]), "attempts": n,
                                    "source_ids": [r["source_id"] for x in a["intents"] for r in x["refs"]]})
                else:
                    failures.append({"generator": gname, "assignment": a["id"], "mode": mode})
        for i, a in enumerate(assigns):                                    # edits
            if not a["k"]:
                continue
            lo, hi = g1.LENGTH_BY_K[a["k"]]
            t = a["target"]
            for gname in order(i):
                base = base_ok.get((gname, a["id"]))
                for mode in ("REWORD_EDIT", "CONTRAST_EDIT", "PROBE_EDIT"):
                    if base is None:
                        failures.append({"generator": gname, "assignment": a["id"], "mode": mode,
                                         "reason": "base failed; not attempted"})
                        continue
                    base_flags = {x["label"]: x for x in a["intents"]}
                    base_int = [{**y, "now_implicit": base_flags[y["label"]].get("now_implicit", False)}
                                for y in base["intents"]]
                    exp = g2.propagate_flags(base_int, mode, t, a["id"])
                    cue = None
                    if mode == "PROBE_EDIT":
                        cue = next((c for c in t["probe_cue_options"] if not g2.cue_in(base["message"], c)), None)
                        if cue is None:
                            failures.append({"generator": gname, "assignment": a["id"], "mode": mode,
                                             "reason": "every frozen probe cue already in the base message"})
                            continue
                    a_t = {**a, "target": {**t, "probe_cue_used": cue}}
                    rid = f"pilot:{gname}:{a['id']}:{mode.split('_')[0].lower()}"
                    ctx = {"mode": mode, "expected": exp, "min_words": lo, "max_words": hi,
                           "reserved": cues["reserved"], "allow_reserved": None, "exempt": {f"pilot:{gname}:{a['id']}:base"},
                           "original": base["message"], "original_intents": base["intents"],
                           "target_label": t["label"], "probe_cue": cue}
                    msgs = g2.render_edit(mode, a_t, base["message"], base["intents"], prompts, cues)
                    obj, n = attempt_unit(gname, a, mode, msgs, ctx, rid)
                    if obj:
                        records.append({"record_id": rid, "generator": gname, "assignment": a["id"], "mode": mode,
                                        "role": mode, "message": obj["message"], "intents": obj["intents"],
                                        "expected": exp, "attempts": n, "probe_cue": cue,
                                        "group_base": f"pilot:{gname}:{a['id']}:base"})
                    else:
                        failures.append({"generator": gname, "assignment": a["id"], "mode": mode})
        V = Verifier(names)                                                 # diagnostics only, within the ceiling
        for r in records:
            ceil.check([{"content": r["message"] + "x" * 4000}], VERIFIER_PRICE, 400)
            v = V(r["message"], record_id=r["record_id"], attempt=1, purpose="pilot")
            ceil.spent += v["cost_usd"]
            r["verifier_diagnostic"] = {"intents": v["intents"], "ok": v["ok"], "cost_usd": v["cost_usd"]}
    except BudgetError as e:
        stopped = str(e)
        print("STOPPED:", stopped)
    finally:
        att_f.close()
    with open(OUT / "records.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = summarize(records, failures, stopped, ceil.spent)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))


def summarize(records, failures, stopped, spent) -> dict:
    atts = [json.loads(l) for l in open(OUT / "attempts.jsonl", encoding="utf-8")]
    out = {"stopped": stopped, "pilot_spend_usd": round(spent, 5), "per_generator": {}}
    for gname in GENERATORS:
        A = [a for a in atts if a["generator"] == gname]
        R = [r for r in records if r["generator"] == gname]
        F = [f for f in failures if f["generator"] == gname]
        by_mode = {}
        for mode in ("GENERATE", "GENERATE_ZERO_GENERIC", "GENERATE_ZERO_HARD", "REWORD_EDIT", "CONTRAST_EDIT", "PROBE_EDIT"):
            planned = {"GENERATE": 6, "GENERATE_ZERO_GENERIC": 1, "GENERATE_ZERO_HARD": 1}.get(mode, 6)
            am = [a for a in A if a["mode"] == mode]
            by_mode[mode] = {"planned_units": planned, "attempted_units": len({a["record_id"] for a in am}),
                             "produced_messages": sum(r["mode"] == mode for r in R), "api_calls": len(am),
                             "calls_passing_deterministic_checks": sum(a["decision"] == "accept" for a in am),
                             "gen_cost_usd": round(sum(a["cost_usd"] for a in am), 5),
                             "rejection_reasons": dict(sorted({a["rejection_reason"]: sum(
                                 b["rejection_reason"] == a["rejection_reason"] for b in am)
                                 for a in am if a["rejection_reason"]}.items()))}
        out["per_generator"][gname] = {
            "planned_units": 26, "produced_messages": len(R), "api_calls": len(A),
            "deterministic_acceptance_per_call": round(sum(a["decision"] == "accept" for a in A) / max(len(A), 1), 3),
            "gen_cost_usd": round(sum(a["cost_usd"] for a in A), 5),
            "verifier_cost_usd": round(sum((r.get("verifier_diagnostic") or {}).get("cost_usd", 0) for r in R), 5),
            "failures": F, "by_mode": by_mode}
    return out


# ---------------------------------------------------------------- package
README = """# Eligibility pilot — blind annotation (Shai and Liza)

You each annotate ALL messages in your sheet, independently, seeing only the message. Messages are shuffled, in a
different order for each of you. Annotate each message on its own.

1. Fill every field as in the earlier annotation rounds (`docs/annotation_guide.md`): number of intents (0-3 or
   unclear); per intent: description, BANKING77 label (or unclear), status, polarity, timing, evidence span;
   naturalness (ok / not ok); `minutes_spent` per message (reading to finished annotation only); notes.
2. Do not discuss messages, and do not open `data/generated/pilot/` (it contains the intended labels).
3. When done, commit your sheet. Your annotations are then FROZEN: Claude computes agreement before anything is
   revealed. Only after both sheets are frozen do the intended labels and pair relations get revealed for step 2
   (pair validation) and adjudication; their time is recorded separately.
"""


def annotation_columns() -> list[str]:
    cols = ["item_no", "message", "n_intents"]
    for n in (1, 2, 3):
        cols += [f"i{n}_{f}" for f in ("description", "label", "status", "polarity", "timing", "evidence_span")]
    return cols + ["naturalness", "minutes_spent", "notes"]


def package() -> None:
    src = OUT / "records_final.jsonl" if (OUT / "records_final.jsonl").exists() else OUT / "records.jsonl"
    records = [json.loads(l) for l in open(src, encoding="utf-8")]     # final = after the approved recovery
    cols = annotation_columns()
    key = []
    for who, seed in (("shai", 11), ("liza", 12)):
        order = np.random.default_rng(seed).permutation(len(records))
        with open(REP / f"annotation_{who}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for item, idx in enumerate(order, 1):
                w.writerow({"item_no": item, "message": records[idx]["message"]})
                key.append({"annotator": who, "item_no": item, "record_id": records[idx]["record_id"]})
    with open(OUT / "annotation_key.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["annotator", "item_no", "record_id"], lineterminator="\n")
        w.writeheader()
        w.writerows(key)
    (REP / "README.md").write_text(README, encoding="utf-8", newline="\n")
    print(f"{len(records)} messages packaged for blind annotation")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["freeze", "run", "package"])
    {"freeze": freeze, "run": run, "package": package}[ap.parse_args().stage]()
