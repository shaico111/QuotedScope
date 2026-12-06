"""Eligibility pilot recovery after two pipeline defects (team approval 2026-12-06; see RUN_REPORT.md).

Stages (repo root):
  .venv/Scripts/python scripts/pilot_recovery.py replay    # OFFLINE: corrected checks on the stored attempts
  .venv/Scripts/python scripts/pilot_recovery.py recover   # PAID: only units that cannot be recovered from stored outputs
  .venv/Scripts/python scripts/pilot_recovery.py finalize  # corrected records + summary; then pilot_eligibility.py package

Rules (from the team's review):
- Corrected checks (scripts/qs/gen_v2.py): matched-group duplicate exemption; controlled cue and probe cue at sentence
  level. They are re-applied to EVERY stored attempt of BOTH generators, symmetrically.
- Original attempt order is preserved; per unit, the FIRST attempt that passes the corrected checks is selected.
  Attempts after it are kept in the log but treated as never having happened (they do not enter duplicate history).
- Duplicate history is rebuilt in the original unit order, per generator.
- An edit is usable only if it was generated from the exact base message selected by the replay; edits are never
  combined with a different base version.
- Missing units (never attempted, or whose usable attempts are exhausted only because of a changed base) are
  generated with the normal budget of 3 attempts, same frozen assignment, targets, cues, seed policy, generator
  configuration and prompt fingerprint. No extra attempts are granted for genuine check failures.
- Spending: the ORIGINAL pilot spend counts toward the same cumulative $0.08 ceiling.
- Original files (attempts.jsonl, records.jsonl, summary.json) are never modified.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import generation as g1  # noqa: E402
from scripts.qs import gen_v2 as g2  # noqa: E402
from scripts.qs.openrouter import BudgetError, chat  # noqa: E402
from scripts.qs.verifier import Verifier, VERIFIER_PRICE  # noqa: E402
import scripts.pilot_eligibility as pe  # noqa: E402

OUT = pe.OUT
MODES_EDIT = ("REWORD_EDIT", "CONTRAST_EDIT", "PROBE_EDIT")


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def unit_mode(rid: str, a: dict) -> str:
    part = rid.split(":")[3]
    if part == "base":
        return "GENERATE" if a["k"] else ("GENERATE_ZERO_GENERIC" if a["zero_kind"] == "generic" else "GENERATE_ZERO_HARD")
    return {"reword": "REWORD_EDIT", "contrast": "CONTRAST_EDIT", "probe": "PROBE_EDIT"}[part]


def expected_base(a):
    return [{"label": x["label"], "state": x["state"], "now_implicit": bool(x.get("now_implicit")),
             "paraphrase": bool(x.get("paraphrase")), "controlled_cue": x.get("controlled_cue")} for x in a["intents"]]


def edit_ctx(a, gname, mode, base, cues, cue=None):
    lo, hi = g1.LENGTH_BY_K[a["k"]]
    flags = {x["label"]: x for x in a["intents"]}
    base_int = [{**y, "now_implicit": flags[y["label"]].get("now_implicit", False)} for y in base["intents"]]
    exp = g2.propagate_flags(base_int, mode, a["target"], a["id"])
    return {"mode": mode, "expected": exp, "min_words": lo, "max_words": hi, "reserved": cues["reserved"],
            "allow_reserved": None, "exempt": set(), "group_prefix": f"pilot:{gname}:{a['id']}:",
            "original": base["message"], "original_intents": base["intents"], "target_label": a["target"]["label"],
            "probe_cue": cue}


def base_ctx(a, gname, cues):
    lo, hi = g1.LENGTH_BY_K[a["k"]]
    return {"mode": unit_mode(f"pilot:{gname}:{a['id']}:base", a), "expected": expected_base(a), "min_words": lo,
            "max_words": hi, "reserved": cues["reserved"], "allow_reserved": None, "zero_kind": a["zero_kind"],
            "exempt": set(), "group_prefix": f"pilot:{gname}:{a['id']}:"}


def probe_cue_for(a, base_msg):
    return next((c for c in a["target"]["probe_cue_options"] if not g2.cue_in(base_msg, c)), None)


# ---------------------------------------------------------------- replay (offline)
def replay() -> None:
    frozen = json.loads((OUT / "frozen.json").read_text(encoding="utf-8"))
    A = {a["id"]: a for a in frozen["assignments"]}
    names, _ = g1.load_label_types()
    nameset, cues = set(names), g1.load_cues()
    atts = load(OUT / "attempts.jsonl")
    orig_recs = {r["record_id"]: r for r in load(OUT / "records.jsonl")}
    units = list(dict.fromkeys(a["record_id"] for a in atts))           # original unit order
    grams = {g: {} for g in pe.GENERATORS}
    selected, report = {}, []
    for rid in units:
        _, gname, aid, part = rid.split(":")
        a, mode = A[aid], unit_mode(rid, A[aid])
        ua = [x for x in atts if x["record_id"] == rid]                  # original attempt order
        orig_sel = orig_recs.get(rid)
        if part == "base":
            ctx = base_ctx(a, gname, cues)
        else:
            base = selected.get(f"pilot:{gname}:{aid}:base")
            if base is None:
                report.append({"record_id": rid, "original": "accepted" if orig_sel else "failed",
                               "replay": "unusable: no replay-selected base"})
                continue
            cue = probe_cue_for(a, base["message"]) if mode == "PROBE_EDIT" else None
            ctx = edit_ctx(a, gname, mode, base, cues, cue)
        pick, per_attempt = None, []
        for x in ua:
            if part != "base" and base["message"] not in x["messages"][1]["content"]:
                per_attempt.append({"attempt": x["attempt"], "replay": "generated from a different base version"})
                continue
            res = SimpleNamespace(ok=bool(x["content"]) and not x.get("error"), content=x["content"],
                                  finish_reason=x["finish_reason"], provider=x["provider"])
            obj = g2.parse_output(x["content"], nameset) if res.ok else None
            checks = g2.run_checks_v2(res, obj, {**ctx, "provider_substr": pe.GENERATORS[gname]["provider_substr"],
                                                  "grams": grams[gname]})
            reason = g2.first_failure(checks)
            per_attempt.append({"attempt": x["attempt"], "original": x["rejection_reason"] or "accept",
                                "replay": reason or "accept"})
            if not reason:
                pick = {"record_id": rid, "generator": gname, "assignment": aid, "mode": mode,
                        "role": "base" if part == "base" else mode, "message": obj["message"],
                        "intents": obj["intents"], "expected": ctx["expected"], "attempts": x["attempt"],
                        "source": "original attempt, replayed"}
                if part == "base":
                    pick["source_ids"] = [r["source_id"] for y in a["intents"] for r in y["refs"]]
                else:
                    pick["group_base"] = f"pilot:{gname}:{aid}:base"
                    pick["probe_cue"] = ctx.get("probe_cue")
                grams[gname][rid] = g1.ngrams(obj["message"])
                selected[rid] = pick
                break
        changed = (orig_sel is None) != (pick is None) or (pick and orig_sel and pick["message"] != orig_sel["message"])
        report.append({"record_id": rid, "original": f"accepted (attempt {orig_sel['attempts']})" if orig_sel else "failed",
                       "replay": f"accepted (attempt {pick['attempts']})" if pick else "failed",
                       "changed": bool(changed), "attempts": per_attempt})
    # units never attempted in the original run, now needed (edits of a base recovered by the replay)
    missing = []
    for a in frozen["assignments"]:
        for gname in pe.GENERATORS:
            if a["k"] and f"pilot:{gname}:{a['id']}:base" in selected:
                for mode in MODES_EDIT:
                    rid = f"pilot:{gname}:{a['id']}:{mode.split('_')[0].lower()}"
                    if rid not in selected and rid not in units:
                        missing.append(rid)
                    elif rid not in selected and all(p.get("replay") == "generated from a different base version"
                                                     for p in next(r for r in report if r["record_id"] == rid).get("attempts", [])):
                        missing.append(rid)
    (OUT / "replay.json").write_text(json.dumps({"units": report, "missing_to_generate": missing,
                                                 "selected_ids": list(selected)}, indent=1) + "\n", encoding="utf-8")
    with open(OUT / "records_replay.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in selected.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for r in report:
        if r.get("changed") or r["replay"].startswith("unusable"):
            print(r["record_id"], "|", r["original"], "->", r["replay"],
                  [p for p in r.get("attempts", []) if p.get("original") != p.get("replay")])
    print("missing units to generate:", missing)
    print("replay-selected records:", len(selected))


# ---------------------------------------------------------------- recover (paid, minimal)
def recover() -> None:
    frozen = json.loads((OUT / "frozen.json").read_text(encoding="utf-8"))
    assert frozen["prompt_sha256"] == g2.prompt_sha256(), "prompt changed since freezing"
    A = {a["id"]: a for a in frozen["assignments"]}
    rp = json.loads((OUT / "replay.json").read_text(encoding="utf-8"))
    if (OUT / "attempts_recovery.jsonl").exists():
        sys.exit("attempts_recovery.jsonl exists: recovery already ran.")
    prior = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))["pilot_spend_usd"]
    ceil = pe.Ceiling(pe.CEILING_USD)
    ceil.spent = prior                                   # cumulative ceiling: the original spend counts
    names, _ = g1.load_label_types()
    nameset, cues, prompts = set(names), g1.load_cues(), g2.load_prompts_v2()
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                  "schema": g1.build_schema(names)}}
    recs = {r["record_id"]: r for r in load(OUT / "records_replay.jsonl")}
    grams = {g: {} for g in pe.GENERATORS}
    for r in recs.values():
        grams[r["generator"]][r["record_id"]] = g1.ngrams(r["message"])
    new, failures, stopped = [], [], None
    f = open(OUT / "attempts_recovery.jsonl", "w", encoding="utf-8", newline="\n")
    try:
        for rid in rp["missing_to_generate"]:
            _, gname, aid, part = rid.split(":")
            a, gen = A[aid], pe.GENERATORS[gname]
            mode = unit_mode(rid, a)
            base = recs[f"pilot:{gname}:{aid}:base"]
            cue = probe_cue_for(a, base["message"]) if mode == "PROBE_EDIT" else None
            if mode == "PROBE_EDIT" and cue is None:
                failures.append({"record_id": rid, "reason": "every frozen probe cue already in the base"})
                continue
            ctx = edit_ctx(a, gname, mode, base, cues, cue)
            msgs = g2.render_edit(mode, {**a, "target": {**a["target"], "probe_cue_used": cue}}, base["message"],
                                  base["intents"], prompts, cues)
            got = None
            for attempt in range(1, pe.MAX_ATTEMPTS + 1):
                ceil.check(msgs, gen["price"], pe.DECODING["max_tokens"])
                res = chat(msgs, record_id=rid, attempt=attempt, purpose=f"pilot_recovery_{gname}", response_format=fmt,
                           model=gen["model"], provider=gen["provider"], price=gen["price"], **pe.DECODING)
                ceil.spent += res.cost_usd
                obj = g2.parse_output(res.content, nameset) if res.ok else None
                checks = g2.run_checks_v2(res, obj, {**ctx, "provider_substr": gen["provider_substr"],
                                                      "grams": grams[gname]})
                reason = g2.first_failure(checks)
                f.write(json.dumps({"record_id": rid, "generator": gname, "assignment": aid, "mode": mode,
                                    "attempt": attempt, "seed": res.seed, "model": gen["model"],
                                    "provider": res.provider, "generation_id": res.generation_id,
                                    "prompt_id": g2.PROMPT_ID, "messages": msgs, "content": res.content,
                                    "finish_reason": res.finish_reason, "input_tokens": res.input_tokens,
                                    "output_tokens": res.output_tokens, "cost_usd": res.cost_usd, "checks": checks,
                                    "decision": "reject" if reason else "accept", "rejection_reason": reason,
                                    "error": res.error, "recovery_reason": "edit of a base recovered by the replay",
                                    "timestamp": pe.now()}, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{rid} attempt {attempt}: {'reject ' + reason if reason else 'accept'} (cumulative ${ceil.spent:.4f})")
                if not reason:
                    got = {"record_id": rid, "generator": gname, "assignment": aid, "mode": mode, "role": mode,
                           "message": obj["message"], "intents": obj["intents"], "expected": ctx["expected"],
                           "attempts": attempt, "group_base": base["record_id"], "probe_cue": cue,
                           "source": "recovery generation"}
                    grams[gname][rid] = g1.ngrams(obj["message"])
                    break
            if got:
                new.append(got)
            else:
                failures.append({"record_id": rid, "reason": "3 attempts failed"})
    except BudgetError as e:
        stopped = str(e)
        print("STOPPED:", stopped)
    finally:
        f.close()
    json.dump({"new": new, "failures": failures, "stopped": stopped, "cumulative_before_verifier": round(ceil.spent, 5)},
              open(OUT / "recovery.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({"new": len(new), "failures": failures, "stopped": stopped, "cumulative": round(ceil.spent, 5)}))


# ---------------------------------------------------------------- finalize (verifier diagnostics for changed/new)
def finalize() -> None:
    names, _ = g1.load_label_types()
    orig = {r["record_id"]: r for r in load(OUT / "records.jsonl")}
    recs = load(OUT / "records_replay.jsonl") + json.loads((OUT / "recovery.json").read_text(encoding="utf-8"))["new"]
    rec_info = json.loads((OUT / "recovery.json").read_text(encoding="utf-8"))
    ceil = pe.Ceiling(pe.CEILING_USD)
    ceil.spent = rec_info["cumulative_before_verifier"]
    V, extra = Verifier(names), 0.0
    for r in recs:
        o = orig.get(r["record_id"])
        if o and o["message"] == r["message"] and o.get("verifier_diagnostic"):
            r["verifier_diagnostic"] = o["verifier_diagnostic"]          # unchanged record: reuse
            continue
        ceil.check([{"content": r["message"] + "x" * 4000}], VERIFIER_PRICE, 400)
        v = V(r["message"], record_id=r["record_id"], attempt=1, purpose="pilot_recovery")
        ceil.spent += v["cost_usd"]
        extra += v["cost_usd"]
        r["verifier_diagnostic"] = {"intents": v["intents"], "ok": v["ok"], "cost_usd": v["cost_usd"]}
    with open(OUT / "records_final.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"final_records": len(recs), "extra_verifier_usd": round(extra, 5),
                      "cumulative_pilot_usd": round(ceil.spent, 5)}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["replay", "recover", "finalize"])
    {"replay": replay, "recover": recover, "finalize": finalize}[ap.parse_args().stage]()
