"""Generate and audit a fresh, unedited pilot from the frozen v2.1 assignments."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import pilot_eligibility as pe, pilot_evaluate as ev  # noqa: E402
from scripts import pilot_recovery as recovery, pilot_revision as rev  # noqa: E402
from scripts.qs import gen_v2 as v, generation as g  # noqa: E402
from scripts.qs.openrouter import BUDGET_CAP_USD, chat, ledger_spent  # noqa: E402
from scripts.qs.probe_timing import has_time_anchor  # noqa: E402

LARGER_ENVELOPE = "--larger-envelope" in sys.argv
OUT = rev.OUT.with_name("pilot_stronger_complete" if LARGER_ENVELOPE else "pilot_stronger")
PRIVATE_PROVIDER = rev.OUT.with_name("pilot_stronger") / "provider.json"
DECODING = {"temperature": None, "top_p": None, "max_tokens": 1100 if LARGER_ENVELOPE else 550,
            "reasoning": {"effort": "low"}}
PARTS = {"reword": "REWORD_EDIT", "contrast": "CONTRAST_EDIT", "probe": "PROBE_EDIT"}
GUIDANCE = (
    "Name the detail that distinguishes the assigned banking topic from similar topics. "
    "For example, distinguish a single-use digital card from a general virtual card, an existing card's "
    "malfunction from obtaining a card, and reporting exposed card details from disputing a specific charge. "
    "For LATER, the requested help itself waits. Do not ask for instructions now about doing the action later. "
    "For DONE, do not ask for confirmation or further action on that matter. For DECLINED, explicitly refuse "
    "the offered action, rather than describing regret about a completed action. For a hard negative keep any "
    "banking words incidental, without a complaint. For chat, lead with the customer's point and skip greetings. "
    "For a phone turn or email, use a greeting only if it adds something, and avoid stock introductions or transitions."
)


def audit_partition(specs):
    sources = g.load_sources("pilot_main")
    eligible = {r["source_id"]: r["source_text"] for rows in sources.values() for r in rows}
    refs = {r["source_id"]: r["source_text"] for a in specs for i in a["intents"] for r in i["refs"]}
    assert all(eligible.get(sid) == text for sid, text in refs.items())
    return len(refs)


def generate():
    OUT.mkdir(exist_ok=True)
    provider_config = json.loads(PRIVATE_PROVIDER.read_text(encoding="utf-8"))
    model, provider, price = (provider_config[k] for k in ("model", "provider", "price"))
    source = rev.OUT / "frozen.json"
    frozen = json.loads(source.read_text(encoding="utf-8"))
    specs = frozen["assignments"]
    manifest = {"assignment_sha256": pe.sha(source), "prompt_sha256": v.prompt_sha256(v.SCREENING_PROMPT_PATH),
                "guidance": GUIDANCE, "model": model, "provider": provider, "decoding": DECODING,
                "rate_usd_per_token": price, "max_attempts": pe.MAX_ATTEMPTS, "candidate_cap_usd": pe.CEILING_USD,
                "eligibility": ev.THRESHOLDS, "eligible_train_references": audit_partition(specs)}
    meta = OUT / "frozen.json"
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != manifest:
        raise SystemExit("Candidate configuration differs from its frozen manifest.")
    if not meta.exists():
        rev.write_json(meta, manifest)
    names, _ = g.load_label_types()
    cues, prompts = g.load_cues(), v.load_prompts_v2(v.SCREENING_PROMPT_PATH)
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                  "schema": g.build_schema(names)}}
    attempt_path = OUT / "attempts.jsonl"
    earlier = recovery.load(attempt_path) if attempt_path.exists() else []
    history = {}
    for row in earlier:
        history.setdefault(row["record_id"], []).append(row)
    cap = pe.Ceiling(pe.CEILING_USD)
    cap.spent = sum(row["cost_usd"] for row in earlier)
    records, missing = [], Counter()

    def unit(a, part, base, log):
        namespace = "strong-full" if LARGER_ENVELOPE else "strong"
        rid = f"{namespace}:{a['id']}:{part}"
        mode = (recovery.unit_mode(f"pilot:strong:{a['id']}:base", a) if not base else PARTS[part])
        cue = placement = None
        if base and part == "probe":
            cue = recovery.probe_cue_for(a, base["message"])
            if cue is None:
                missing["no frozen probe cue absent from base"] += 1
                return None
            target = next(i for i in base["intents"] if i["label"] == a["target"]["label"])
            placement = "adjacent" if has_time_anchor(v.sentence_of(base["message"], target["evidence_span"])) else "inline"
        if base:
            rendered = {**a, "target": {**a["target"], "probe_cue_used": cue,
                                       "probe_placement": rev.PLACEMENTS.get(placement)}}
            msgs = v.render_edit(mode, rendered, base["message"], base["intents"], prompts, cues)
            ctx = {**recovery.edit_ctx(a, "strong", mode, base, cues, cue), "probe_placement": placement,
                   "allow_contrast_repair": True}
        else:
            msgs = v.render_base(a, prompts, cues)
            ctx = recovery.base_ctx(a, "strong", cues)
        msgs[0]["content"] += "\n\n" + GUIDANCE
        ctx.update(provider_substr="openai", group_prefix=None,
                   grams={r["record_id"]: g.ngrams(r["message"]) for r in records if r["assignment"] != a["id"]})
        prior = history.get(rid, [])
        for attempt in prior:
            if attempt["accepted"]:
                return attempt["accepted"]
        for i in range(len(prior) + 1, pe.MAX_ATTEMPTS + 1):
            cap.check(msgs, price, DECODING["max_tokens"])
            res = chat(msgs, record_id=rid, attempt=i, purpose="stronger_candidate_generation", response_format=fmt,
                       model=model, provider=provider, price=price, **DECODING)
            cap.spent += res.cost_usd
            obj = v.parse_output(res.content, set(names)) if res.ok else None
            checks = v.run_checks_v2(res, obj, ctx)
            reason = v.first_failure(checks)
            accepted = None if reason else {**obj, "record_id": rid, "generator": "strong", "assignment": a["id"],
                        "mode": mode, "role": "base" if not base else mode, "expected": ctx["expected"],
                        "group_base": base["record_id"] if base else None,
                        "target_label": a["target"]["label"] if base else None, "probe_cue": cue,
                        "probe_placement": placement, "old_state": a["target"]["base_state"] if base else None,
                        "new_state": a["target"]["contrast_new_state"] if part == "contrast" else None,
                        "base_sha256": hashlib.sha256(base["message"].encode()).hexdigest() if base else None}
            log.write(json.dumps({"record_id": rid, "attempt": i, "mode": mode, "request": msgs, "checks": checks,
                                  "failure": reason, "accepted": accepted, "api_response": res.raw, "error": res.error,
                                  "generation_id": res.generation_id, "seed_sent": res.seed, "provider": res.provider,
                                  "cost_usd": res.cost_usd}, ensure_ascii=False) + "\n")
            log.flush()
            if accepted:
                return accepted
        missing[mode] += 1
        return None

    with attempt_path.open("a", encoding="utf-8") as log:
        for a in specs:
            base = unit(a, "base", None, log)
            if base is None:
                missing["edits skipped without base"] += len(PARTS) if a["k"] else 0
                continue
            records.append(base)
            for part in PARTS if a["k"] else ():
                row = unit(a, part, base, log)
                if row:
                    records.append(row)
    (OUT / "records_final.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
                                              encoding="utf-8")
    attempts = recovery.load(attempt_path)
    summary = {"produced": len(records), "attempts": len(attempts), "failed_attempts": Counter(
        r["failure"] for r in attempts if r["failure"]), "missing_units": missing, "cost_usd": cap.spent}
    rev.write_json(OUT / "generation_summary.json", summary)
    print(json.dumps(summary), flush=True)


def eligibility(records, status=None):
    status = status or {}
    msg = {r["record_id"]: {"valid": not status.get(r["record_id"], {}).get("message_failure"),
                             "state_error": False, "topic": status.get(r["record_id"], {}).get("topic_error", "none")}
           for r in records}
    modes = {"REWORD_EDIT": "S", "CONTRAST_EDIT": "CF", "PROBE_EDIT": "probe"}
    groups = [{"kind": modes[r["mode"]], "base": r["group_base"], "second": r["record_id"],
               "holds": not status.get(r["record_id"], {}).get("pair_failure")} for r in records if r.get("group_base")]
    m = ev.generator_metrics(records, msg, groups)
    checks = ev.check_eligibility(m)
    cost = json.loads((OUT / "generation_summary.json").read_text(encoding="utf-8"))["cost_usd"]
    best_cost = ev.projected_cost(cost, m["triple_rate"])
    checks["estimated_production_within_cap"] = best_cost <= BUDGET_CAP_USD - ledger_spent()
    return {"counts": {k: m[k] for k in ("base_valid", "topic_errors", "triples_valid", "probes_valid", "groups_valid")},
            "checks": checks, "projected_generation_cost_usd": round(best_cost, 2),
            "remaining_project_budget_usd": round(BUDGET_CAP_USD - ledger_spent(), 2)}


if __name__ == "__main__":
    if sys.argv[-1] == "bounds":
        records = recovery.load(OUT / "records_final.jsonl")
        reviewed = OUT / "manual_qa_flags.json"
        bounds = {"unreviewed_upper_bound": eligibility(records)}
        if reviewed.exists():
            bounds["upper_bound_after_manual_preflight"] = eligibility(
                records, json.loads(reviewed.read_text(encoding="utf-8")))
        print(json.dumps(bounds))
    else:
        generate()
