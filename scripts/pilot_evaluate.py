"""Task-3 closure: agreement (blind), validation sheet (labels revealed), generator eligibility.

Run from the repo root (no API calls, no torch):
  .venv/Scripts/python scripts/pilot_evaluate.py agreement         # BEFORE any reveal; never touches gold labels
  .venv/Scripts/python scripts/pilot_evaluate.py validation-sheet  # step 2 of the protocol (reveals labels)
  .venv/Scripts/python scripts/pilot_evaluate.py eligibility       # after the validation sheet is adjudicated

Formats: docs/v2_data_formats.md. The helpers below (sheet parsing, validation rows, kappa) are also used by
scripts/audit_v2.py. Eligibility thresholds mirror ELIGIBILITY in scripts/pilot_eligibility.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import STATE_TO_ATTRS  # noqa: E402

OUT = ROOT / "data" / "generated" / "pilot"
REP = ROOT / "reports" / "task3" / "pilot"
ANNOTATION_DIR = REP
LEDGER = ROOT / "data" / "api_ledger.jsonl"
CAP_USD = 10.0
FULL_UNITS = 6580
GENERATORS = ["llama33_70b", "gpt41mini"]
VERIFIER_GENERATOR = "llama33_70b"          # the verifier model is Llama 3.3 70B -> self-verification cell
THRESHOLDS = {"base_valid_min": 7, "topic_errors_max": 1, "triples_min": 5, "probes_min": 5, "all_groups_min": 16}
TOPIC_ERRORS = ["none", "missing", "extra", "wrong", "unsupported"]
VAL_COLS = ["row_id", "kind", "message", "base_message", "second_message", "intended", "intended_relation",
            "shai_annotation", "liza_annotation", "annotators_agree_with_intended", "final_valid", "topic_error",
            "state_error", "natural", "relation_holds", "notes"]


# ---------------------------------------------------------------- generic helpers
def read_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def read_csv(p: Path, enc: str = "utf-8-sig") -> list[dict]:
    with open(p, encoding=enc, newline="") as f:
        return list(csv.DictReader(f))


def read_annotation_sheet(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        return read_csv(path)
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = book["Annotation"].values
        columns = next(rows)
        return [{name: str(value) if value is not None else "" for name, value in zip(columns, row)}
                for row in rows if any(value is not None for value in row)]
    finally:
        book.close()


def write_csv(p: Path, cols: list[str], rows: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cohen_kappa(a: list, b: list) -> float:
    """Cohen's kappa for two raters on the same items; nan if empty; 1.0 if both use one identical category."""
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n ** 2
    return 1.0 if pe >= 1 else (po - pe) / (1 - pe)


def raw_agreement(a: list, b: list) -> float:
    return sum(x == y for x, y in zip(a, b)) / len(a) if a else float("nan")


def wilson_lb(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    return ((p + z * z / (2 * n)) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def yn(s) -> bool | None:
    s = (s or "").strip().lower()
    return True if s in ("yes", "y") else False if s in ("no", "n") else None


# ---------------------------------------------------------------- annotation sheets
def norm_attr(v: str | None) -> str:
    v = (v or "").strip().lower()
    return "N/A" if v in ("", "n/a", "na") else v


def read_state(status: str, polarity: str, timing: str) -> str:
    """Decode a reviewer's actual answers using the four valid attribute combinations."""
    return next((state for state, attrs in STATE_TO_ATTRS.items()
                 if (attrs["status"], attrs["polarity"] or "N/A", attrs["timing"] or "N/A")
                 == (status, polarity, timing)), "?")


def parse_row(row: dict) -> dict:
    """Sheet row -> {n, intents:[{label,status,polarity,timing,state}], naturalness, minutes}."""
    intents = []
    for i in (1, 2, 3):
        label = (row.get(f"i{i}_label") or "").strip()
        if not label:
            continue
        st, po, ti = (norm_attr(row.get(f"i{i}_{f}")) for f in ("status", "polarity", "timing"))
        state = read_state(st, po, ti)
        intents.append({"label": label, "status": st, "polarity": po, "timing": ti, "state": state})
    try:
        minutes = float((row.get("minutes_spent") or "").replace(",", "."))
    except ValueError:
        minutes = None
    naturalness = (row.get("naturalness") or "").strip().lower().removeprefix("borderline / ")
    return {"n": (row.get("n_intents") or "").strip().lower(), "intents": intents,
            "naturalness": naturalness, "minutes": minutes}


def missing_rows(rows: list[dict]) -> list[str]:
    return [f"item {r.get('item_no')}: missing " + "+".join(f for f in ("n_intents", "naturalness")
                                                            if not (r.get(f) or "").strip())
            for r in rows if not (r.get("n_intents") or "").strip() or not (r.get("naturalness") or "").strip()]


def load_annotations(sheets: dict[str, Path], key_path: Path) -> dict[str, dict[str, dict]]:
    """{annotator: {record_id: parsed}}; refuses incomplete sheets."""
    key = {(k["annotator"], str(k["item_no"])): k["record_id"] for k in read_csv(key_path)}
    final_records = key_path.with_name("records_final.jsonl")
    expected_text = {r["record_id"]: r["message"] for r in read_jsonl(final_records)} if final_records.exists() else {}
    out, bad = {}, []
    for who, p in sheets.items():
        rows = read_annotation_sheet(p)
        ids = [str(r["item_no"]).strip() for r in rows]
        if len(ids) != len(set(ids)) or set(ids) != {item for annotator, item in key if annotator == who}:
            raise SystemExit(f"{who}: sheet row numbers do not match the blind key.")
        if expected_text and any(row["message"] != expected_text[key[who, item]] for item, row in zip(ids, rows)):
            raise SystemExit(f"{who}: message text or workbook assignment does not match the blind key.")
        miss = missing_rows(rows)
        bad += [f"{who} {m}" for m in miss]
        out[who] = {key[(who, str(r["item_no"]).strip())]: parse_row(r) for r in rows}
    if bad:
        raise SystemExit("Annotation sheets incomplete (n_intents and naturalness required):\n  " + "\n  ".join(bad))
    return out


# ---------------------------------------------------------------- intended-label text
def pairs(rec: dict) -> list[tuple[str, str]]:
    return [(x["label"], x["state"]) for x in rec["expected"]]


def intended_text(rec: dict) -> str:
    if not rec["expected"]:
        return "none (banking hard negative)" if rec.get("mode") == "GENERATE_ZERO_HARD" or rec.get("zero_kind") == "hard" \
            else "none (generic negative)"
    return "; ".join(f"{l}: {s}" for l, s in pairs(rec))


def annotation_text(a: dict) -> str:
    if a["n"] == "unclear":
        return "unclear"
    return "; ".join(f"{i['label']}: {i['state']}" for i in a["intents"]) or "none"


def agrees(a: dict, rec: dict) -> bool:
    expected = pairs(rec)
    return a["n"] == str(len(expected)) and sorted((i["label"], i["state"]) for i in a["intents"]) == sorted(expected)


def changes(base: dict, second: dict) -> list[tuple[str, str, str]]:
    """(label, old_state, new_state) for intents whose state differs between two versions."""
    old = dict(pairs(base))
    return [(l, old.get(l, "?"), s) for l, s in pairs(second) if old.get(l) != s]


def relation_text(kind: str, base: dict, second: dict, target: str | None = None) -> str:
    if kind == "S":
        return "all states unchanged"
    if kind == "CF":
        if second.get("target_label"):
            ch = [(second["target_label"], second.get("old_state"), second.get("new_state"))]
        else:
            ch = changes(base, second)
        return "; ".join(f"{l}: {o} -> {n}" for l, o, n in ch) + ", all other intents unchanged"
    return f"cue '{second.get('probe_cue')}' added to {target or second.get('target_label') or '?'}; " \
           "all labels and states unchanged; cue remains misleading about the target state"


def build_validation(msgs: list[dict], groups: list[tuple[str, dict, dict]], ann: dict, seed: int = 21,
                     msg_prefix: str = "M", grp_prefix: str = "G") -> tuple[list[dict], dict]:
    """Validation rows (messages then groups, each shuffled with `seed`) + opaque-id key. groups = (kind, base, second);
    kind in S / CF / probe."""
    rng = random.Random(seed)
    msgs, groups = list(msgs), list(groups)
    rng.shuffle(msgs)
    rng.shuffle(groups)
    w = max(2, len(str(len(msgs))))
    rows, key = [], {"messages": {}, "groups": {}}
    for i, r in enumerate(msgs, 1):
        rid = f"{msg_prefix}{i:0{w}d}"
        a = {who: ann[who][r["record_id"]] for who in ann}
        rows.append({"row_id": rid, "kind": "message", "message": r["message"], "intended": intended_text(r),
                     **{f"{who}_annotation": annotation_text(a[who]) for who in a},
                     "annotators_agree_with_intended": "; ".join(f"{who}={'yes' if agrees(a[who], r) else 'no'}"
                                                                 for who in a)})
        key["messages"][rid] = r["record_id"]
    cf_target = {b["record_id"]: s for k, b, s in groups if k == "CF"}
    w = max(2, len(str(len(groups))))
    for i, (kind, b, s) in enumerate(groups, 1):
        gid = f"{grp_prefix}{i:0{w}d}"
        target = None
        if kind == "probe" and b["record_id"] in cf_target:
            c = cf_target[b["record_id"]]
            target = c.get("target_label") or (changes(b, c)[0][0] if changes(b, c) else None)
        rows.append({"row_id": gid, "kind": f"group_{kind}", "base_message": b["message"],
                     "second_message": s["message"], "intended_relation": relation_text(kind, b, s, target)})
        key["groups"][gid] = {"kind": kind, "base": b["record_id"], "second": s["record_id"]}
    return rows, key


# ---------------------------------------------------------------- agreement
def agreement(ann: dict) -> dict:
    sh, li = ann["shai"], ann["liza"]
    ids = sorted(set(sh) & set(li))
    A = lambda f: ([f(sh[i]) for i in ids], [f(li[i]) for i in ids])  # noqa: E731
    res = {"n_items": len(ids)}
    a, b = A(lambda x: x["n"])
    res["n_intents"] = {"exact_agreement": raw_agreement(a, b), "kappa": cohen_kappa(a, b)}
    a, b = A(lambda x: frozenset(i["label"] for i in x["intents"]))
    res["intent_set_exact_agreement"] = raw_agreement(a, b)
    res["intent_set_exact_agreement_n"] = len(ids)
    dims = {}
    for d in ("status", "polarity", "timing"):
        va, vb = [], []
        for i in ids:
            ma = {x["label"]: x for x in sh[i]["intents"] if x["label"] != "unclear"}
            mb = {x["label"]: x for x in li[i]["intents"] if x["label"] != "unclear"}
            for lab in sorted(set(ma) & set(mb)):
                va.append(ma[lab][d])
                vb.append(mb[lab][d])
        dims[d] = {"n": len(va), "raw_agreement": raw_agreement(va, vb), "kappa": cohen_kappa(va, vb)}
    res["matched_intent_attributes"] = dims
    a, b = A(lambda x: x["naturalness"])
    res["naturalness"] = {"raw_agreement": raw_agreement(a, b), "kappa": cohen_kappa(a, b)}
    res["minutes_spent"] = {}
    for who, d in ann.items():
        m = [x["minutes"] for x in d.values() if x["minutes"] is not None]
        res["minutes_spent"][who] = {"n_rated": len(m), "total": sum(m), "mean": statistics.mean(m) if m else None,
                                     "median": statistics.median(m) if m else None}
    return _clean(res)


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, float):
        return None if math.isnan(o) else round(o, 4)
    return o


def agreement_md(r: dict) -> str:
    f = lambda x: "n/a" if x is None else f"{x:.3f}"  # noqa: E731
    L = ["# Pilot annotation agreement (blind; computed before any reveal)", "",
         f"Items annotated by both: {r['n_items']}. No gold labels, record ids or generator names are used here.", "",
         "| Quantity | N | Raw agreement | Cohen's kappa |", "| --- | --- | --- | --- |",
         f"| number of intents (0-3, unclear) | {r['n_items']} | {f(r['n_intents']['exact_agreement'])} | {f(r['n_intents']['kappa'])} |",
         f"| intent set (exact, 'unclear' as a value) | {r['n_items']} | {f(r['intent_set_exact_agreement'])} | - |"]
    for d, v in r["matched_intent_attributes"].items():
        L.append(f"| {d} (intents both found, matched by label) | {v['n']} | {f(v['raw_agreement'])} | {f(v['kappa'])} |")
    L += [f"| naturalness | {r['n_items']} | {f(r['naturalness']['raw_agreement'])} | {f(r['naturalness']['kappa'])} |",
          "", "N/A is treated as a category for polarity and timing.", "",
          "## Annotation time (minutes_spent, annotation only)", "", "| Annotator | Rated | Total | Mean | Median |",
          "| --- | --- | --- | --- | --- |"]
    for who, m in r["minutes_spent"].items():
        L.append(f"| {who} | {m['n_rated']} | {f(m['total'])} | {f(m['mean'])} | {f(m['median'])} |")
    return "\n".join(L) + "\n"


def current_annotations() -> dict:
    extension = ".csv" if ANNOTATION_DIR == REP or OUT.name == "pilot_final" else ".xlsx"
    return load_annotations({who: ANNOTATION_DIR / f"annotation_{who}{extension}" for who in ("shai", "liza")},
                            OUT / "annotation_key.csv")


def cmd_agreement() -> None:
    ann = current_annotations()
    r = agreement(ann)
    write_json(OUT / "agreement.json", r)
    (REP / "agreement.md").write_text(agreement_md(r), encoding="utf-8", newline="\n")
    print(json.dumps(r, indent=1))


# ---------------------------------------------------------------- validation sheet (pilot)
README = """# Pilot validation and adjudication (step 2; labels revealed)

Only after both blind sheets were committed (frozen) and `agreement` was computed. Open `validation_sheet.csv`:
52 message rows (M..) followed by 36 group rows (G..). Row ids are opaque; the generator is not shown.

For each row you see the intended labels and both annotators' labels. Discuss together, then fill the adjudication
columns JOINTLY (one answer per row):

| Column | Values | Rows |
| --- | --- | --- |
| `final_valid` | yes / no: the message passes the message-level rules and carries the intended labels and states | message |
| `topic_error` | none / missing / extra / wrong / unsupported | message |
| `state_error` | yes / no: some intended intent has the wrong state | message |
| `natural` | yes / no | message |
| `relation_holds` | yes / no: the intended relation between the two messages holds | group |
| `notes` | free text | both |

`topic_error` definitions: **missing** = an intended intent is absent from the message; **extra** = an intent is present
that was not intended; **wrong** = a wrong label is expressed instead of the intended one; **unsupported** = the text
does not clearly support the intended label. Group relations: S = all states unchanged; CF = exactly the stated intent
changes to the stated state and all others are unchanged; probe = the cue was added to the target, the cue remains
misleading about that target's state, and all labels and states are unchanged.

Timing: record total elapsed minutes AND the number of people present for the pair validation and for the adjudication
in `validation_timing.csv` (two pre-filled step rows).

When done, run `.venv/Scripts/python scripts/pilot_evaluate.py eligibility`.
"""


def cmd_validation_sheet() -> None:
    if not (OUT / "agreement.json").exists():
        raise SystemExit("Run `agreement` first (agreement.json missing): labels may be revealed only after it.")
    ann = current_annotations()
    recs = read_jsonl(OUT / "records_final.jsonl")
    by = {r["record_id"]: r for r in recs}
    kmap = {"REWORD_EDIT": "S", "CONTRAST_EDIT": "CF", "PROBE_EDIT": "probe"}
    groups = [(kmap[r["mode"]], by[r["group_base"]], r) for r in recs if r["mode"] in kmap and by[r["group_base"]]["expected"]]
    rows, key = build_validation(recs, groups, ann, seed=21)
    write_csv(REP / "validation_sheet.csv", VAL_COLS, rows)
    write_json(OUT / "validation_key.json", key)
    write_csv(REP / "validation_timing.csv", ["step", "elapsed_minutes", "people"],
              [{"step": "pair_validation"}, {"step": "adjudication"}])
    (REP / "VALIDATION_README.md").write_text(README, encoding="utf-8", newline="\n")
    print(f"{len(key['messages'])} message rows, {len(key['groups'])} group rows")


# ---------------------------------------------------------------- eligibility
def generator_metrics(recs: list[dict], msg: dict[str, dict], groups: list[dict]) -> dict:
    """recs: one generator's records; msg: record_id -> {valid, topic, state_error}; groups: [{kind, base, second, holds}]."""
    by = {r["record_id"]: r for r in recs}
    valid = lambda rid: msg[rid]["valid"]  # noqa: E731
    bases = [r for r in recs if r["role"] == "base"]
    base_ok = [r for r in bases if valid(r["record_id"])]
    gv = lambda g: valid(g["base"]) and valid(g["second"]) and g["holds"]  # noqa: E731
    s_cf = defaultdict(dict)
    for g in groups:
        if g["kind"] in ("S", "CF"):
            s_cf[g["base"]][g["kind"]] = g
    triples = sum(1 for b, d in s_cf.items() if len(d) == 2 and valid(b) and all(gv(x) for x in d.values()))
    probes = sum(gv(g) for g in groups if g["kind"] == "probe")
    topic = sum(1 for r in recs if msg[r["record_id"]]["topic"] != "none")
    m = {"n_produced": len(recs), "generation_failures": 26 - len(recs),
         "base_valid": len(base_ok), "base_total": len(bases),
         "base_generic_valid": sum(valid(r["record_id"]) for r in bases if r["mode"] == "GENERATE_ZERO_GENERIC"),
         "base_hard_valid": sum(valid(r["record_id"]) for r in bases if r["mode"] == "GENERATE_ZERO_HARD"),
         "topic_errors": topic, "topic_error_types": dict(Counter(msg[r["record_id"]]["topic"] for r in recs
                                                                 if msg[r["record_id"]]["topic"] != "none")),
         "triples_valid": triples, "triples_total": len(s_cf), "probes_valid": probes,
         "probes_total": sum(g["kind"] == "probe" for g in groups),
         "groups_valid": sum(gv(g) for g in groups), "groups_total": len(groups)}
    m["triple_rate"] = triples / 6
    # descriptive breakdowns (counts shown, no tests)
    bd = {"by_mode": defaultdict(lambda: [0, 0]), "by_k": defaultdict(lambda: [0, 0]),
          "by_state_messages": defaultdict(lambda: [0, 0]), "state_errors_by_state": defaultdict(int),
          "base_state": defaultdict(lambda: [0, 0]), "cf_transition": defaultdict(lambda: [0, 0]),
          "group_by_kind": defaultdict(lambda: [0, 0]), "group_by_k": defaultdict(lambda: [0, 0])}
    for r in recs:
        v = valid(r["record_id"])
        for name, k in (("by_mode", r["mode"]), ("by_k", len(r["expected"]))):
            bd[name][k][1] += 1
            bd[name][k][0] += v
        for s in {x["state"] for x in r["expected"]}:
            bd["by_state_messages"][s][1] += 1
            bd["by_state_messages"][s][0] += v
            bd["state_errors_by_state"][s] += bool(msg[r["record_id"]]["state_error"])
        if r["role"] == "base":
            for s in {x["state"] for x in r["expected"]}:
                bd["base_state"][s][1] += 1
                bd["base_state"][s][0] += v
    for g in groups:
        ok = gv(g)
        bd["group_by_kind"][g["kind"]][1] += 1
        bd["group_by_kind"][g["kind"]][0] += ok
        bd["group_by_k"][len(by[g["base"]]["expected"])][1] += 1
        bd["group_by_k"][len(by[g["base"]]["expected"])][0] += ok
        if g["kind"] == "CF":
            ch = changes(by[g["base"]], by[g["second"]])
            for _, o, n in ch:
                bd["cf_transition"][f"{o}->{n}"][1] += 1
                bd["cf_transition"][f"{o}->{n}"][0] += ok
    m["breakdowns"] = {k: {str(a): {"valid": v[0], "n": v[1]} if isinstance(v, list) else v for a, v in d.items()}
                       for k, d in bd.items()}
    m["relation_failures_by_kind"] = {k: sum(1 for g in groups if g["kind"] == k and not g["holds"]) for k in ("S", "CF", "probe")}
    return m


def check_eligibility(m: dict) -> dict:
    c = {"base": m["base_valid"] >= THRESHOLDS["base_valid_min"],
         "topic_errors": m["topic_errors"] <= THRESHOLDS["topic_errors_max"],
         "triples": m["triples_valid"] >= THRESHOLDS["triples_min"],
         "probes": m["probes_valid"] >= THRESHOLDS["probes_min"],
         "all_groups": m["groups_valid"] >= THRESHOLDS["all_groups_min"]}
    c["eligible"] = all(c.values())
    return c


def projected_cost(gen_cost: float, triple_rate: float, n_produced: int = 26) -> float:
    return gen_cost / 26 * FULL_UNITS / max(triple_rate, 0.5)


def ledger_spend() -> float:
    return sum(json.loads(l).get("cost_usd") or 0 for l in open(LEDGER, encoding="utf-8") if l.strip())


def gen_costs() -> dict[str, float]:
    c = defaultdict(float)
    original = OUT.with_name("pilot")
    paths = [original / "attempts.jsonl", original / "attempts_recovery.jsonl"]
    if OUT != original:
        paths.append(OUT.with_name("pilot_v2_1") / "attempts.jsonl")
    if OUT.name == "pilot_final":
        paths.append(OUT / "repair_attempts.jsonl")
    for p in paths:
        if p.exists():
            for a in read_jsonl(p):
                c[a.get("generator") or a["record_id"].split(":")[1]] += a.get("cost_usd") or 0
    return dict(c)


def verifier_diag(recs: list[dict], msg: dict) -> dict:
    out = defaultdict(lambda: {"valid_n": 0, "false_rejection": 0, "topic_invalid_n": 0, "false_acceptance": 0})
    for r in recs:
        vd = r.get("verifier_diagnostic")
        if not vd:
            continue
        match = {i["label"] for i in vd["intents"]} == {x["label"] for x in r["expected"]}
        m = msg[r["record_id"]]
        for s in ({x["state"] for x in r["expected"]} or {"(none)"}):
            if m["valid"]:
                out[s]["valid_n"] += 1
                out[s]["false_rejection"] += not match
            elif m["topic"] != "none":
                out[s]["topic_invalid_n"] += 1
                out[s]["false_acceptance"] += match
    return dict(out)


def parse_validation(rows: list[dict], key: dict) -> tuple[dict, list[dict]]:
    msg, grp, bad = {}, [], []
    for r in rows:
        if r["kind"] == "message":
            v = yn(r.get("final_valid"))
            if v is None:
                bad.append(f"{r['row_id']}: final_valid blank")
                continue
            t = (r.get("topic_error") or "none").strip().lower() or "none"
            if t not in TOPIC_ERRORS:
                bad.append(f"{r['row_id']}: topic_error '{t}'")
            msg[key["messages"][r["row_id"]]] = {"valid": v, "topic": t, "state_error": bool(yn(r.get("state_error"))),
                                                 "natural": yn(r.get("natural"))}
        else:
            h = yn(r.get("relation_holds"))
            if h is None:
                bad.append(f"{r['row_id']}: relation_holds blank")
                continue
            grp.append({**key["groups"][r["row_id"]], "holds": h})
    if bad:
        raise SystemExit("Validation sheet incomplete/invalid:\n  " + "\n  ".join(bad))
    return msg, grp


def cmd_eligibility() -> None:
    key = json.loads((OUT / "validation_key.json").read_text(encoding="utf-8"))
    msg, grp = parse_validation(read_csv(REP / "validation_sheet.csv"), key)
    recs = read_jsonl(OUT / "records_final.jsonl")
    summary = json.loads((OUT.with_name("pilot") / "summary.json").read_text(encoding="utf-8"))
    costs, spent = gen_costs(), ledger_spend()
    remaining = CAP_USD - spent
    res = {"thresholds": THRESHOLDS, "ledger_spend_usd": round(spent, 4), "remaining_to_cap_usd": round(remaining, 4),
           "generators": {}}
    semantic_edits = {r["record_id"] for r in recs if r.get("final_editorial_edit")}
    for g in GENERATORS:
        R = [r for r in recs if r["generator"] == g]
        ids = {r["record_id"] for r in R}
        messages = {k: v for k, v in msg.items() if k in ids}
        groups = [x for x in grp if x["base"] in ids]
        m = generator_metrics(R, messages, groups)
        m["checks"] = check_eligibility(m)
        m["eligible"] = m["checks"]["eligible"]
        if OUT.name == "pilot_final":
            unassisted = {rid: ({**verdict, "valid": False} if rid in semantic_edits else verdict)
                          for rid, verdict in messages.items()}
            sensitivity = generator_metrics(R, unassisted, groups)
            m["without_editorial_credit"] = check_eligibility(sensitivity)
            m["eligible"] = m["eligible"] and m["without_editorial_credit"]["eligible"]
        m["generation_cost_usd"] = round(costs.get(g, 0), 5)
        m["summary_reported_gen_cost_usd_original_run"] = summary["per_generator"][g]["gen_cost_usd"]
        m["cost_per_valid_triple_usd"] = round(m["generation_cost_usd"] / m["triples_valid"], 5) if m["triples_valid"] else "inf"
        m["projected_full_generation_cost_usd"] = round(projected_cost(costs.get(g, 0), m["triple_rate"]), 2)
        m["projection_fits_cap"] = m["projected_full_generation_cost_usd"] <= remaining
        m["verifier_diagnostics"] = verifier_diag(R, msg)
        m["self_verification"] = g == VERIFIER_GENERATOR
        res["generators"][g] = m
    el = [g for g in GENERATORS if res["generators"][g]["eligible"]]
    if len(el) == 2:
        sel = min(el, key=lambda g: res["generators"][g]["projected_full_generation_cost_usd"])
        res["selection"] = f"both eligible -> {sel} (lower projected cost, must fit ${remaining:.2f} = $10 cap minus ledger spend)"
    elif el:
        res["selection"] = f"only {el[0]} eligible -> {el[0]} (must fit ${remaining:.2f} = $10 cap minus ledger spend)"
    else:
        res["selection"] = "neither eligible: diagnose; one targeted correction"
    res["selected"] = sel if len(el) == 2 else (el[0] if el else None)
    write_json(OUT / "eligibility.json", res)
    (REP / "ELIGIBILITY.md").write_text(eligibility_md(res), encoding="utf-8", newline="\n")
    print(res["selection"])


def eligibility_md(res: dict) -> str:
    T, G = res["thresholds"], res["generators"]
    L = ["# Generator eligibility (task 3 pilot)", "",
         "Descriptive counts only; no significance tests. Thresholds: base >= 7/8, topic errors <= 1 (26 messages), "
         "S/CF triples >= 5/6, probe groups >= 5/6, all groups >= 16/18.", "",
         "| Criterion | " + " | ".join(G) + " |", "| --- | " + " | ".join("---" for _ in G) + " |"]
    row = lambda name, f: L.append(f"| {name} | " + " | ".join(f(m) for m in G.values()) + " |")  # noqa: E731
    mark = lambda ok: "ok" if ok else "FAIL"  # noqa: E731
    row("Base messages valid (of 8)", lambda m: f"{m['base_valid']}/{m['base_total']} {mark(m['checks']['base'])}")
    row("  generic / hard negative valid", lambda m: f"{m['base_generic_valid']}/1, {m['base_hard_valid']}/1")
    row("Topic errors (26 messages)", lambda m: f"{m['topic_errors']} {mark(m['checks']['topic_errors'])} {m['topic_error_types']}")
    row("Generation failures", lambda m: str(m["generation_failures"]))
    row("Complete valid S/CF triples (of 6)", lambda m: f"{m['triples_valid']}/6 {mark(m['checks']['triples'])}")
    row("Valid probe groups (of 6)", lambda m: f"{m['probes_valid']}/6 {mark(m['checks']['probes'])}")
    row("All groups valid (of 18)", lambda m: f"{m['groups_valid']}/{m['groups_total']} {mark(m['checks']['all_groups'])}")
    row("**Eligible**", lambda m: "**yes**" if m["eligible"] else "**no**")
    if any("without_editorial_credit" in m for m in G.values()):
        row("Meets the same criteria without credit for manual semantic repairs",
            lambda m: mark(m["without_editorial_credit"]["eligible"]))
    row("Generation cost incl. rejected + recovery, excl. verifier (USD)", lambda m: f"{m['generation_cost_usd']:.4f}")
    row("Cost per valid triple (USD)", lambda m: str(m["cost_per_valid_triple_usd"]))
    row("Projected full generation cost (USD, rough)", lambda m: f"{m['projected_full_generation_cost_usd']} "
        f"({'fits' if m['projection_fits_cap'] else 'exceeds'} cap)")
    L += ["", f"Projection = cost per accepted record (cost/26) x {FULL_UNITS} units / (triple validity rate, floor 0.5). "
          "ROUGH projection only. Cap check: $10 minus the ledger spend so far "
          f"(${res['ledger_spend_usd']}) = ${res['remaining_to_cap_usd']}.", "", f"**Selection:** {res['selection']}", ""]
    for g, m in G.items():
        L += [f"## Breakdowns: {g} (valid / n)", ""]
        for name, d in m["breakdowns"].items():
            L.append(f"- {name}: " + ", ".join(f"{k}: {v['valid']}/{v['n']}" if isinstance(v, dict) else f"{k}: {v}"
                                               for k, v in sorted(d.items())))
        L += [f"- relation failures by kind: {m['relation_failures_by_kind']}", ""]
    if not any(m["eligible"] for m in G.values()):
        L += ["## Failure mechanisms (neither eligible: diagnose; one targeted correction)", ""]
        for g, m in G.items():
            L.append(f"- {g}: topic error types {m['topic_error_types']}; state errors by state "
                     f"{m['breakdowns']['state_errors_by_state']}; relation failures by kind {m['relation_failures_by_kind']}")
        L.append("")
    L += ["## Verifier diagnostics vs adjudicated gold", "",
          "False rejection = message valid but verifier label set differs from intended; false acceptance = message invalid "
          "by topic error but verifier label set equals intended. Messages are counted once per intended state they contain.", ""]
    for g, m in G.items():
        note = " (SELF-VERIFICATION: the verifier is Llama 3.3 70B)" if m["self_verification"] else ""
        L += [f"**{g}**{note}", "", "| State | valid n | false rejections | topic-invalid n | false acceptances |",
              "| --- | --- | --- | --- | --- |"]
        for s, d in sorted(m["verifier_diagnostics"].items()):
            L.append(f"| {s} | {d['valid_n']} | {d['false_rejection']} | {d['topic_invalid_n']} | {d['false_acceptance']} |")
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["agreement", "validation-sheet", "eligibility"])
    variants = ap.add_mutually_exclusive_group()
    variants.add_argument("--revision", action="store_true", help="Evaluate the archived v2.1 pilot")
    variants.add_argument("--final-pilot", action="store_true", help="Evaluate the frozen final blind pilot")
    args = ap.parse_args()
    if args.revision or args.final_pilot:
        revision_name = "pilot_final" if args.final_pilot else "pilot_v2_1"
        OUT = OUT.with_name(revision_name)
        if args.final_pilot:
            from scripts.pilot_final import verify_frozen_protocol
            if (ROOT / "outputs" / "quoted_scope_pilot_final" / "STOPPED.md").exists():
                raise SystemExit("The curated pilot is stopped for generator selection.")
            verify_frozen_protocol()
        screening = OUT / "screening_result.json"
        if not screening.exists() or not json.loads(screening.read_text(encoding="utf-8"))["engineering_gate_passed"]:
            raise SystemExit("The selected pilot’s engineering screen is pending or below its threshold.")
        ANNOTATION_DIR = ROOT / "outputs" / f"quoted_scope_{revision_name}"
        REP = OUT
    {"agreement": cmd_agreement, "validation-sheet": cmd_validation_sheet,
     "eligibility": cmd_eligibility}[args.cmd]()
