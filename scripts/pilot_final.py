"""Repair flagged pilot edits, validate both versions of every pair, and stage the final blind package."""
from collections import Counter
import csv
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import pilot_eligibility as pe, pilot_final_audit as qa, pilot_recovery as recovery, pilot_revision as rev  # noqa: E402
from scripts.qs import gen_v2 as v, generation as g  # noqa: E402
from scripts.qs.openrouter import chat  # noqa: E402
from scripts.qs.probe_timing import has_time_anchor  # noqa: E402

OUT = rev.OUT.with_name("pilot_final")
REVIEW = ROOT / "outputs" / "quoted_scope_pilot_final"
GREETING = re.compile(r"^(?:hi|hello)[,!]\s+", re.I)


def pilot_spend():
    ledger = recovery.load(ROOT / "data" / "api_ledger.jsonl")
    return sum(r.get("cost_usd") or 0 for r in ledger if r["purpose"].startswith(("pilot_", "verify_pilot")))


def strip_greeting(text):
    match = GREETING.match(text)
    if match and match.end() < len(text):
        start = match.end()
        return text[start].upper() + text[start + 1:]
    return text


def remove_chat_greeting(row):
    old = row["message"]
    new = strip_greeting(old)
    if old == new:
        return False
    for intent in row["intents"]:
        span = intent["evidence_span"]
        if span in new:
            continue
        match = GREETING.match(old)
        start = old.find(span)
        if match.end() > start:
            span = span[match.end() - start:]
        span = span[:1].upper() + span[1:]
        assert span and span in new
        intent["evidence_span"] = span
    row["message"] = new
    return True


def notes_by_record():
    out = {}
    for item in recovery.load(qa.OUT / "audit.jsonl"):
        if not item["verdicts"]:
            raise RuntimeError("Complete the diagnostic before deciding which defects to repair.")
        for slot, judgement in item["verdicts"].items():
            if any(judgement[key] != "pass" for key in qa.DIMENSIONS):
                out[item["record_ids"][int(slot)]] = judgement["note"]
    return out


def probe_parts(a, row, base, cues):
    cue = row["probe_cue"]
    target = next(x for x in base["intents"] if x["label"] == a["target"]["label"])
    sentence = v.sentence_of(base["message"], target["evidence_span"])
    adjacent = has_time_anchor(sentence)
    return cue, sentence, adjacent


def verify_record(row, all_rows, assignment, cues):
    mode, generator, rid = row["mode"], row["generator"], row["record_id"]
    if mode in recovery.MODES_EDIT:
        base = all_rows[row["group_base"]]
        cue = row.get("probe_cue")
        ctx = recovery.edit_ctx(assignment, generator, mode, base, cues, cue)
        if mode == "PROBE_EDIT":
            _, _, adjacent = probe_parts(assignment, row, base, cues)
            ctx["probe_placement"] = "adjacent" if adjacent else "inline"
        ctx["allow_contrast_repair"] = True
    else:
        ctx = recovery.base_ctx(assignment, generator, cues)
    ctx.update(provider_substr="offline", group_prefix=None, grams={
        r["record_id"]: g.ngrams(r["message"]) for r in all_rows.values()
        if r["generator"] == generator and r["assignment"] != row["assignment"]})
    ok = SimpleNamespace(ok=True, content="offline", provider="offline", finish_reason="stop")
    checks = v.run_checks_v2(ok, {"message": row["message"], "intents": row["intents"]}, ctx)
    return {k: x for k, x in checks.items() if k not in ("api_ok", "not_truncated", "provider_pinned")}


def repair(row, all_rows, a, note, log, prompts, names, cues, ceiling):
    mode, group = row["mode"], row["assignment"]
    base = all_rows[row["group_base"]]
    gen = pe.GENERATORS[row["generator"]]
    cue, sentence, adjacent = probe_parts(a, row, base, cues) if mode == "PROBE_EDIT" else (None, None, False)
    rendered = {**a, "target": {**a["target"], "probe_cue_used": cue, "probe_placement": rev.PLACEMENTS["inline"]}}
    messages = v.render_edit(mode, rendered, base["message"], base["intents"], prompts, cues)
    correction = f"The rejected edit had this defect: {note}. Fix that issue while preserving the requested relation."
    if adjacent:
        state = a["target"]["base_state"]
        cue_goal = ("Refer to urgency about the already resolved target matter in past context. In isolation the cue "
                    "should sound like a request for action now." if state == "DONE" else
                    "Refer to a past event or earlier contact about the same target while leaving it clearly open.")
        messages[-1]["content"] = (
            f"Write ONLY one new sentence, at most twelve words, using {cue!r} verbatim once. "
            "Do not copy or rewrite any of the original text. Put only the new sentence in the JSON sentence field. "
            f"Target matter: {a['target']['label']} ({state}). {cue_goal}\n"
            f"Original target sentence: {sentence.strip()}\n"
            f"Use no additional time expression and add no distinct topic. {correction}")
    else:
        messages[-1]["content"] += "\n" + correction
    fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                 "schema": g.build_schema(names)}}
    if adjacent:
        fmt["json_schema"]["name"] = "quotedscope_probe_sentence"
        fmt["json_schema"]["schema"] = {"type": "object", "properties": {"sentence": {"type": "string"}},
                                         "required": ["sentence"], "additionalProperties": False}
    for attempt in range(1, pe.MAX_ATTEMPTS + 1):
        ceiling.check(messages, gen["price"], pe.DECODING["max_tokens"])
        res = chat(messages, record_id=f"final:{row['record_id']}", attempt=attempt, purpose="pilot_final_repair",
                   response_format=fmt, model=gen["model"], provider=gen["provider"], price=gen["price"], **pe.DECODING)
        ceiling.spent += res.cost_usd
        obj = v.parse_output(res.content, set(names)) if res.ok else None
        assembled = obj
        if adjacent and res.ok:
            try:
                added = json.loads(res.content)["sentence"].strip()
            except (TypeError, ValueError, KeyError, AttributeError):
                added = ""
            if added and added[-1] not in ".!?":
                added += "."
            cut = base["message"].index(sentence) + len(sentence)
            assembled = ({"message": " ".join(s for s in (base["message"][:cut].rstrip(), added,
                                                           base["message"][cut:].lstrip()) if s),
                          "intents": base["intents"]} if added else None)
        candidate = {**row, **assembled, "target_label": a["target"]["label"]} if assembled else None
        provider_ok = gen["provider_substr"] in (res.provider or "").lower()
        checks = verify_record(candidate, all_rows, a, cues) if candidate else {}
        reason = ("missing_or_truncated_output" if candidate is None or res.finish_reason == "length" else
                  "provider" if not provider_ok else v.first_failure(checks))
        log.write(json.dumps({"record_id": row["record_id"], "attempt": attempt, "note": note, "messages": messages,
                              "raw_output": res.content, "candidate": candidate, "checks": checks, "failure": reason,
                              "generation_id": res.generation_id, "provider": res.provider, "cost_usd": res.cost_usd},
                             ensure_ascii=False) + "\n")
        log.flush()
        if not reason:
            return deepcopy(candidate)
    raise RuntimeError(f"A {mode} edit exhausted its bounded repair attempts.")


def run():
    OUT.mkdir(exist_ok=True)
    plan = json.loads((rev.OUT / "frozen.json").read_text(encoding="utf-8"))
    assignments = {a["id"]: a for a in plan["assignments"]}
    old = recovery.load(rev.OUT / "records_final.jsonl")
    rows = {r["record_id"]: deepcopy(r) for r in old}
    notes = notes_by_record()
    names, _ = g.load_label_types()
    cues = g.load_cues()
    prompts = v.load_prompts_v2(v.SCREENING_PROMPT_PATH)
    ceiling = pe.Ceiling(pe.CEILING_USD)
    ceiling.spent = pilot_spend()
    attempts = OUT / "repair_attempts.jsonl"
    prior = recovery.load(attempts) if attempts.exists() else []
    finished = {item["record_id"]: item["candidate"] for item in prior if not item["failure"]}
    with attempts.open("a", encoding="utf-8") as log:
        for rid, note in notes.items():
            row = rows[rid]
            if row["mode"] not in ("PROBE_EDIT", "CONTRAST_EDIT"):
                raise RuntimeError("A flagged base or reword requires a whole-group review.")
            rows[rid] = finished.get(rid) or repair(row, rows, assignments[row["assignment"]], note, log,
                                                   prompts, names, cues, ceiling)
    greeting_edits = 0
    for row in rows.values():
        a = assignments[row["assignment"]]
        if row["mode"] in recovery.MODES_EDIT:
            row["target_label"] = a["target"]["label"]
            if row["mode"] == "CONTRAST_EDIT":
                row.update(old_state=a["target"]["base_state"], new_state=a["target"]["contrast_new_state"])
        if a["style"] == "chat message":
            greeting_edits += remove_chat_greeting(row)
    editorial = []
    for filename in ("editorial_changes.json", "manual_read_changes.json", "manual_topic_changes.json",
                     "manual_fluency_changes.json"):
        editorial_path = OUT / filename
        if editorial_path.exists():
            editorial.extend(json.loads(editorial_path.read_text(encoding="utf-8")))
    for change in editorial:
        row = rows[change["record_id"]]
        assert row["message"] == change["before"]
        row.update(message=change["after"], intents=change["intents"], final_editorial_edit=True)
    for row in rows.values():
        if row.get("group_base"):
            origin = rows[row["group_base"]]["message"]
            row["base_sha256"] = hashlib.sha256(origin.encode()).hexdigest()
        checks = verify_record(row, rows, assignments[row["assignment"]], cues)
        fail = v.first_failure(checks)
        if fail:
            raise RuntimeError(f"Final {row['mode']} offline check failed: {fail}")
        row["final_offline_checks"] = checks
    source = {r["record_id"]: r for r in old}
    assert all([(i["label"], i["state"]) for i in r["expected"]] ==
               [(i["label"], i["state"]) for i in source[rid]["expected"]] for rid, r in rows.items())
    report = {"records": len(rows), "repair_slots": len(notes), "greeting_edits": greeting_edits,
              "editorial_edits": len(editorial),
              "greeting_openings": sum(bool(GREETING.match(r["message"])) for r in rows.values()),
              "changed_texts": sum(r["message"] != source[rid]["message"] for rid, r in rows.items()),
              "cumulative_pilot_usd": ceiling.spent}
    (OUT / "records_final.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()),
                                            encoding="utf-8")
    rev.write_json(OUT / "summary.json", report)
    print(json.dumps(report), flush=True)


def partition_check():
    with (ROOT / "data" / "manifests" / "sources.csv").open(encoding="utf-8-sig", newline="") as file:
        sources = {r["source_id"]: r for r in csv.DictReader(file)}
    specs = json.loads((rev.OUT / "frozen.json").read_text(encoding="utf-8"))["assignments"]
    ids = {ref["source_id"] for a in specs for i in a["intents"] for ref in i["refs"]}
    assert all(sources[sid]["pool"] == g.POOL_SOURCE["pilot_main"] and
               sources[sid]["official_split"] == "train" and
               sources[sid]["generation_eligible"].lower() == "true" for sid in ids)
    rows = recovery.load(OUT / "records_final.jsonl")
    by_id = {r["record_id"]: r for r in rows}
    assert all(r["assignment"] == by_id[r["group_base"]]["assignment"] and
               r["generator"] == by_id[r["group_base"]]["generator"] for r in rows if r.get("group_base"))
    return {"train_source_refs": len(ids), "cross_partition_sources": 0, "cross_group_links": 0}


def package():
    rows = recovery.load(OUT / "records_final.jsonl")
    checks = partition_check()
    rev.package_rows(rows, OUT, seeds=(18101, 18253))
    rev.write_json(OUT / "partition_check.json", checks)
    print(json.dumps(checks))


def verify_frozen_protocol():
    manifest = json.loads((OUT / "release_manifest.json").read_text(encoding="utf-8"))
    for relative, fingerprint in manifest["locked_inputs_sha256"].items():
        if pe.sha(ROOT / relative) != fingerprint:
            raise SystemExit(f"The final pilot frozen input changed: {relative}")


if __name__ == "__main__":
    if "--package" in sys.argv:
        package()
    elif "--score-screening" in sys.argv:
        verify_frozen_protocol()
        rev.score_screening(REVIEW / "annotation_shai.csv", OUT)
    else:
        run()
