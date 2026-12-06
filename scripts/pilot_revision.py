"""Run the bounded v2.1 pilot revision. All generation artifacts stay in the private pilot directory."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import pilot_eligibility as pe, pilot_evaluate as evaluation, pilot_recovery as recovery  # noqa: E402
from scripts.qs import gen_v2 as g2, generation as g1  # noqa: E402
from scripts.qs.openrouter import chat  # noqa: E402
from scripts.qs.probe_timing import has_time_anchor  # noqa: E402

OUT = pe.OUT.with_name("pilot_v2_1")
REVIEW = ROOT / "outputs" / "quoted_scope_pilot_v2_1"
SCREEN_RATINGS = {"ok": "natural", "borderline / ok": "borderline",
                  "borderline / not ok": "borderline", "not ok": "unnatural"}
MODES = {"base": "GENERATE", "reword": "REWORD_EDIT", "contrast": "CONTRAST_EDIT", "probe": "PROBE_EDIT"}
TERMINAL_FLAG = "terminal-action-DONE with other requests"
PLACEMENTS = {
    "inline": "Keep it in the original sentence about that matter, making only the small wording changes needed.",
    "adjacent": "Add exactly one short sentence immediately before or after the original sentence about that matter. "
                "The added sentence describes context for that same matter. Copy every original sentence verbatim.",
}


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def redraw(assignments, affected, seed):
    """Replace only the incompatible label slot, holding its state and eligible contrast transition fixed."""
    sources = g1.load_sources("pilot_main")
    rng = np.random.default_rng(seed)
    sampler = g1.Sampler(sources, g2.COMPAT, rng)
    sampler.label_use.update(x["label"] for a in assignments for x in a["intents"])
    sampler.source_use.update(r["source_id"] for a in assignments for x in a["intents"] for r in x["refs"])
    intents = [dict(x) for x in affected["intents"]]
    slot = next(x for x in intents if x["label"] == "terminate_account" and x["state"] == "DONE")
    target = dict(affected["target"])
    occupied = {x["label"] for x in intents}
    replaces_target = target["label"] == slot["label"]
    candidates = [label for label in sampler.names if label not in occupied and "DECLINED" in g2.COMPAT[label]
                  and "DONE" in g2.COMPAT[label] and (not replaces_target or
                      g2.valid_transition(label, "DONE", target["contrast_new_state"]))]
    least_use = min(sampler.label_use[label] for label in candidates)
    label = str(rng.choice([label for label in candidates if sampler.label_use[label] == least_use]))
    first = sampler._source(label)
    others = [r for r in sources[label] if r["source_id"] != first["source_id"]]
    least_use = min(sampler.source_use[r["source_id"]] for r in others)
    choices = [r for r in others if sampler.source_use[r["source_id"]] == least_use]
    slot.update(label=label, refs=[first, choices[int(rng.integers(len(choices)))]])
    if replaces_target:
        target["label"] = label
    replacement = {**affected, "intents": intents, "target": target}
    replacement["audit_flags"] = pe.audit_flags(replacement)
    assert TERMINAL_FLAG not in replacement["audit_flags"]
    return replacement


def prepare():
    frozen_path = pe.OUT / "frozen.json"
    records_path = pe.OUT / "records_final.jsonl"
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
    assignments = frozen["assignments"]
    records = recovery.load(records_path)
    affected, = (a for a in assignments if TERMINAL_FLAG in pe.audit_flags(a))
    seed = frozen["sampler_seed"] + 1
    replacement = redraw(assignments, affected, seed)
    revised = [replacement if a["id"] == affected["id"] else a for a in assignments]
    plan = {"original_spec_sha256": pe.sha(frozen_path), "original_records_sha256": pe.sha(records_path),
            "prompt_sha256": g2.prompt_sha256(g2.SCREENING_PROMPT_PATH), "redraw_seed": seed,
            "affected": affected["id"], "assignments": revised}
    by_id = {a["id"]: a for a in assignments}
    counts = Counter()
    for row in records:
        if row["mode"] != "GENERATE":
            continue
        target = by_id[row["assignment"]]["target"]
        span = next(x["evidence_span"] for x in row["intents"] if x["label"] == target["label"])
        state = target["base_state"]
        counts[state, "total"] += 1
        counts[state, "eligible"] += not has_time_anchor(g2.sentence_of(row["message"], span))
    stats = {s: {key: counts[s, key] for key in ("eligible", "total")} for s in g2.STATES}
    return records, plan, stats


def verify_revision(original, revised, plan):
    old = {r["record_id"]: r for r in original}
    new = {r["record_id"]: r for r in revised}
    assert len(new) == len(revised) == len(old) == 52
    retained = [r for r in revised if r["record_id"] in old]
    assert len(retained) == 24 and all(r == old[r["record_id"]] for r in retained)
    assert all(r["assignment"] != plan["affected"] for r in retained)
    old_slots = {(r["generator"], r["assignment"], r["mode"]): r for r in original}
    assert len({(r["generator"], r["assignment"], r["mode"]) for r in revised}) == 52
    for r in revised:
        slot = r["generator"], r["assignment"], r["mode"]
        assert [x["state"] for x in r["expected"]] == [x["state"] for x in old_slots[slot]["expected"]]
        if r["assignment"] != plan["affected"]:
            assert [x["label"] for x in r["expected"]] == [x["label"] for x in old_slots[slot]["expected"]]
        if r["record_id"] not in old:
            if r["assignment"] == plan["affected"]:
                assert r["message"] != old_slots[slot]["message"]
            if r["mode"] in recovery.MODES_EDIT:
                base = new[r["group_base"]]
                assert base["assignment"] == r["assignment"] and base["generator"] == r["generator"]
                assert r["base_sha256"] == hashlib.sha256(base["message"].encode()).hexdigest()


def run(records, plan, resume=False, repair_failed=False):
    OUT.mkdir(exist_ok=True)
    frozen_path = OUT / "frozen.json"
    if frozen_path.exists() and json.loads(frozen_path.read_text(encoding="utf-8")) != plan:
        raise SystemExit("Revision inputs changed since freezing.")
    if not frozen_path.exists():
        write_json(frozen_path, plan)
    log_path = OUT / "attempts.jsonl"
    if (OUT / "records_final.jsonl").exists() or log_path.exists() and not resume:
        raise SystemExit("This revision already ran. Inspect the private attempt log before any retry.")
    prior = recovery.load(log_path) if log_path.exists() else []
    history = {}
    for attempt in prior:
        history.setdefault(attempt["record_id"], []).append(attempt)
    private = [r for r in records if r["assignment"] != plan["affected"] and
               r["mode"] not in ("PROBE_EDIT", "CONTRAST_EDIT")]
    names, _ = g1.load_label_types()
    nameset, cues = set(names), g1.load_cues()
    prompts = g2.load_prompts_v2(g2.SCREENING_PROMPT_PATH)
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                 "schema": g1.build_schema(names)}}
    ceiling = pe.Ceiling(pe.CEILING_USD)
    ceiling.spent = sum(r.get("cost_usd") or 0 for r in recovery.load(ROOT / "data" / "api_ledger.jsonl")
                        if (r.get("purpose") or "").startswith(("pilot_", "verify_pilot")))
    original_spend = ceiling.spent
    failures = Counter()

    def generate(a, gname, part, base, log):
        rid = f"pilot-v2.1:{gname}:{a['id']}:{part}"
        mode, gen = MODES[part], pe.GENERATORS[gname]
        cue, placement, target_span = None, None, None
        if part == "base":
            ctx = recovery.base_ctx(a, gname, cues)
            messages = g2.render_base(a, prompts, cues)
        else:
            rendered = a
            if part == "probe":
                cue = recovery.probe_cue_for(a, base["message"])
                if cue is None:
                    failures["no frozen cue absent"] += 1
                    return None
                target = next(x for x in base["intents"] if x["label"] == a["target"]["label"])
                target_span = target["evidence_span"]
                placement = "adjacent" if has_time_anchor(g2.sentence_of(base["message"], target_span)) else "inline"
                rendered = {**a, "target": {**a["target"], "probe_cue_used": cue,
                                           "probe_placement": PLACEMENTS[placement]}}
            ctx = {**recovery.edit_ctx(a, gname, mode, base, cues, cue), "probe_placement": placement,
                   "allow_contrast_repair": True}
            messages = g2.render_edit(mode, rendered, base["message"], base["intents"], prompts, cues)
            if placement == "adjacent":
                messages[-1]["content"] = (
                    f"Write one short banking-customer sentence containing the exact phrase {cue!r}. "
                    "Return only that new sentence as the JSON message and use an empty intents list. "
                    "It will be inserted immediately after the target sentence below. Describe relevant background "
                    "about the same matter, without adding a request, changing any state, or using any other time expression. "
                    "Use the phrase to time past context or express urgency felt before an already resolved matter was fixed. "
                    "Keep the chronology coherent and end the sentence with a period.\n"
                    f"Target matter: {a['target']['label']} ({a['target']['base_state']})\n"
                    f"Target sentence: {g2.sentence_of(base['message'], target_span).strip()}\n"
                    f"Full message for context: {base['message']}\n"
                    f"The one new sentence must contain {cue!r} verbatim."
                )
        ctx.update(provider_substr=gen["provider_substr"], group_prefix=None,
                   grams={r["record_id"]: g1.ngrams(r["message"]) for r in private
                          if r["generator"] == gname and r["assignment"] != a["id"]})
        def record(obj, attempt):
            return {**obj, "record_id": rid, "generator": gname, "assignment": a["id"], "mode": mode,
                    "role": mode, "expected": ctx["expected"], "attempts": attempt, "probe_cue": cue,
                    "probe_placement": placement, "group_base": base["record_id"] if base else None,
                    "base_sha256": hashlib.sha256(base["message"].encode()).hexdigest() if base else None,
                    "prompt_sha256": plan["prompt_sha256"], "source": g2.SCREENING_PROMPT_ID}

        previous = history.get(rid, [])
        for row in previous:
            if row["failure"] is None:
                return record(row.get("assembled") or g2.parse_output(row["content"], nameset), row["attempt"])
        # An interrupted first pass asked the model to copy the entire message. Retry that placement-only
        # failure with programmatic insertion while preserving the original records and the old attempt log.
        method = "sentence_only" if placement == "adjacent" else "full"
        attempts_used = sum(row.get("method", "full") == method for row in previous)
        last_attempt = max((row["attempt"] for row in previous), default=0)
        reason = previous[-1]["failure"] if previous else None
        if repair_failed and attempts_used == pe.MAX_ATTEMPTS:
            correction = None
            if placement == "adjacent" and reason == "no_temporal_collision":
                correction = ("Use one short clause only. Give a piece of relevant background using the required phrase. "
                              "Do not describe a subsequent outcome or add words such as 'already', 'now', or 'later'.")
            if part == "contrast" and reason == "declined_final":
                correction = ("The target refusal must be final. Exclude future qualifiers, including 'at this time', "
                              "'for now', and 'yet'. If another stated refusal relied on an inconsistent reason, "
                              "keep that firm refusal and repair only its reason as needed.")
            if correction:
                messages[-1]["content"] += "\n" + correction
                method += "_correction"
                attempts_used = sum(row.get("method") == method for row in previous)
        for attempt in range(last_attempt + 1, last_attempt + 1 + pe.MAX_ATTEMPTS - attempts_used):
            ceiling.check(messages, gen["price"], pe.DECODING["max_tokens"])
            res = chat(messages, record_id=rid, attempt=attempt, purpose=f"pilot_v2_1_{gname}", response_format=fmt,
                       model=gen["model"], provider=gen["provider"], price=gen["price"], **pe.DECODING)
            ceiling.spent += res.cost_usd
            obj = g2.parse_output(res.content, nameset) if res.ok else None
            if placement == "adjacent" and obj:
                original = base["message"]
                sentence = g2.sentence_of(original, target_span)
                cut = original.index(sentence) + len(sentence)
                insertion = obj["message"].strip()
                if insertion and insertion[-1] not in ".!?":
                    insertion += "."
                before, after = original[:cut].rstrip(), original[cut:].lstrip()
                obj = ({"message": " ".join(part for part in (before, insertion, after) if part),
                        "intents": base["intents"]} if not obj["intents"] else None)
            checks = g2.run_checks_v2(res, obj, ctx)
            reason = g2.first_failure(checks)
            log.write(json.dumps({"record_id": rid, "generator": gname, "mode": mode, "attempt": attempt,
                                  "messages": messages, "content": res.content, "checks": checks, "failure": reason,
                                  "method": method, "assembled": obj if placement == "adjacent" else None,
                                  "seed": res.seed, "provider": res.provider, "generation_id": res.generation_id,
                                  "error": res.error, "cost_usd": res.cost_usd, "timestamp": pe.now()}, ensure_ascii=False) + "\n")
            log.flush()
            if reason is None:
                return record(obj, attempt)
        failures[f"{mode}: {reason}"] += 1
        return None

    with log_path.open("a", encoding="utf-8") as log:
        for i, a in enumerate(plan["assignments"]):
            if not a["k"]:
                continue
            for gname in list(pe.GENERATORS)[::(-1 if i % 2 else 1)]:
                replaced = a["id"] == plan["affected"]
                base = (generate(a, gname, "base", None, log) if replaced else
                        next(r for r in private if r["assignment"] == a["id"] and r["generator"] == gname
                             and r["mode"] == "GENERATE"))
                if base is None:
                    continue
                if replaced:
                    private.append(base)
                for part in (("reword", "contrast", "probe") if replaced else ("contrast", "probe")):
                    r = generate(a, gname, part, base, log)
                    if r:
                        private.append(r)
        print(f"Produced {len(private) - 24}/28 revised rows; additional generation cost ${ceiling.spent-original_spend:.5f}",
              flush=True)
    write_json(OUT / "run_summary.json", {"rows": len(private), "failures": dict(failures),
               "generation_cost_usd": sum(row["cost_usd"] for row in recovery.load(log_path)),
               "cumulative_pilot_usd": ceiling.spent})
    write_json(OUT / "selected.json", private)
    if failures:
        raise SystemExit(f"Revision incomplete: {dict(failures)}")
    verify_revision(records, private, plan)
    with (OUT / "records_final.jsonl").open("x", encoding="utf-8") as f:
        for r in private:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def package(original, plan):
    records = recovery.load(OUT / "records_final.jsonl")
    verify_revision(original, records, plan)
    package_rows(records, OUT)


def package_rows(records, directory, seeds=(3421, 8563)):
    review_records = [r for r in records if r["mode"] in ("CONTRAST_EDIT", "PROBE_EDIT")]
    assert Counter(r["mode"] for r in review_records) == {"CONTRAST_EDIT": 12, "PROBE_EDIT": 12}
    key, sheets = [], {}
    columns = pe.annotation_columns()
    for who, seed in zip(("shai", "liza"), seeds):
        order = np.random.default_rng(seed).permutation(len(records))
        visible = []
        for item, idx in enumerate(order, 1):
            r = records[idx]
            key.append({"annotator": who, "item_no": item, "record_id": r["record_id"]})
            visible.append([item, r["message"]] + [None] * (len(columns) - 2))
        sheets[who] = [columns, *visible]
    evaluation.write_csv(directory / "annotation_key.csv", ["annotator", "item_no", "record_id"], key)
    write_json(directory / "blind_workbook_inputs.json", sheets)
    print("Prepared two independently shuffled 52-message annotation sheets.")


def score_screening(path, directory=OUT):
    key = {str(row["item_no"]): row["record_id"] for row in evaluation.read_csv(directory / "annotation_key.csv")
           if row["annotator"] == "shai"}
    rows = evaluation.read_annotation_sheet(path)
    ratings = {row["item_no"].strip(): row["naturalness"].strip().lower() for row in rows}
    if (len(rows) != len(key) or ratings.keys() != key.keys() or
            not set(ratings.values()) <= SCREEN_RATINGS.keys()):
        raise SystemExit("Complete the naturalness column for every row in Shai's annotation sheet.")
    records = {r["record_id"]: r for r in recovery.load(directory / "records_final.jsonl")}
    if any(row["message"] != records[key[row["item_no"].strip()]]["message"] for row in rows):
        raise SystemExit("Message text or workbook assignment does not match the blind screening key.")
    results = {m: Counter() for m in ("CONTRAST_EDIT", "PROBE_EDIT")}
    for item, rating in ratings.items():
        mode = records[key[item]]["mode"]
        if mode in results:
            results[mode][SCREEN_RATINGS[rating]] += 1
    result = {"engineering_gate_passed": all(counts["natural"] >= 10 for counts in results.values()),
              "counts": results}
    write_json(directory / "screening_result.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["audit", "run", "package", "score-screening"])
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--repair-failed", action="store_true", help="Retry only exhausted F1/F2 correction failures")
    parser.add_argument("--sheet", type=Path, default=REVIEW / "annotation_shai.xlsx")
    args = parser.parse_args()
    if args.stage == "score-screening":
        score_screening(args.sheet)
    else:
        records, plan, stats = prepare()
        if args.stage == "audit":
            print(f"Strict placement audit by target state: {stats}", flush=True)
        elif args.stage == "run":
            run(records, plan, resume=args.resume, repair_failed=args.repair_failed)
        else:
            package(records, plan)
