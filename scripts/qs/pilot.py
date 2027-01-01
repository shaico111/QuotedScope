r"""Labelling pilot for guide v2 (docs/annotation_guide_v2.md): blind sheets, format check, agreement.

    build  items.json -> review/label_pilot_<name>.xlsx (blind) and PRIVATE_key.json
    check  one sheet, no key: format errors to fix before finishing
    score  both finished sheets + key: agreement per dimension; writes report.md and disagreements.xlsx

    .venv\Scripts\python.exe -m scripts.qs.pilot check data/pipeline/label_pilot/review/label_pilot_shai.xlsx
    .venv\Scripts\python.exe -m scripts.qs.pilot score

Everything lives in data/pipeline/label_pilot/ (git-ignored). `score` reveals the intended labels.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from scripts.qs.labels_v2 import (COMPLETION, OUTSIDE, POLARITY, STATES, TIME, TYPE_OF, UNCLEAR, state_of)
from scripts.qs.review import cohen_kappa

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "data" / "pipeline" / "label_pilot"
DIMS = ("polarity", "time", "completion")
CHOICES = {
    "n_intents": ["0", "1", "2", "3", UNCLEAR],
    "label": [*TYPE_OF, "other", UNCLEAR],
    "polarity": [*POLARITY, UNCLEAR],
    "time": [*TIME, UNCLEAR],
    "completion": [*COMPLETION, UNCLEAR],
    "naturalness": ["ok", "not ok"],
}
COLS = (["item_no", "message", "n_intents"]
        + [f"i{k}_{c}" for k in (1, 2, 3) for c in ("label", *DIMS, "evidence")]
        + ["naturalness", "minutes", "notes"])
HELP = [
    ["Labelling pilot: short version. Full rules: docs/annotation_guide_v2.md"],
    ["Work alone. Do not open PRIVATE_key.json or items.json, and do not discuss items until both sheets are finished."],
    [],
    ["An intent is an action or answer the customer wants, wanted, or explicitly does not want from the bank."],
    [],
    ["polarity", "Does the customer want the action?", "want = wants or wanted it; not_want = does not want it, or wants it undone"],
    ["time", "When should the bank act?", "past = nothing is wanted any more; now; later = later or after a condition"],
    ["completion", "What has happened to the action?", "refused = the bank said no; open = not done or no answer yet; done"],
    [],
    ["If your answers give an unusual combination, keep them and add a note. Use 'unclear' only if you cannot decide."],
    ["A past date is not past time: 'I asked on Monday and am still waiting' is now."],
    ["Silence, delay or a technical error is open, not refused."],
    ["'Declined' in declined_card_payment is the event, not a refusal by the bank."],
    ["Not needed and never done: not_want / now / open."],
    ["Asked to go back on a change already made: not_want / now / done. Gave up after a refusal: want / past / refused."],
    ["'Not yet', 'for now' or 'at the moment', with no request for a later time, step or condition: not_want / now / open."],
    ["The bank said it is impossible, or investigated and rejected the claim: refused."],
    ["The first 20 messages are the core; you may both stop there."],
    ["Label 'other': fill label and evidence only."],
    ["evidence: copy the shortest words from the message. minutes: real minutes, decimals are fine."],
]


# ---------------------------------------------------------------- build

def write_sheet(path: Path, items: list[dict], help_rows: list[list]) -> None:
    """One blind sheet: numbered messages, empty label columns with value lists, and the short rules."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "annotate"
    ws.append(COLS)
    for no, it in enumerate(items, 1):
        ws.append([no, it["message"]])
    lists = wb.create_sheet("lists")
    lists.sheet_state = "hidden"
    for j, (name, values) in enumerate(CHOICES.items(), 1):
        letter = lists.cell(row=1, column=j, value=name).column_letter
        for r, v in enumerate(values, 2):
            lists.cell(row=r, column=j, value=v)
        dv = DataValidation(type="list", formula1=f"=lists!${letter}$2:${letter}${len(values) + 1}",
                            allow_blank=True, showErrorMessage=True, errorTitle="Use the list",
                            error=f"Pick a value from the list for {name}")
        ws.add_data_validation(dv)
        for c, head in enumerate(COLS, 1):
            if head == name or (head[0] == "i" and head.split("_", 1)[1] == name):
                col = ws.cell(row=1, column=c).column_letter
                dv.add(f"{col}2:{col}{len(items) + 1}")
    fills = {"i1": "DDEBF7", "i2": "E2EFDA", "i3": "FFF2CC"}
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor=fills.get(cell.value[:2], "EDEDED"))
        width = {"message": 70, "notes": 40, "item_no": 8, "n_intents": 10}.get(
            cell.value, 28 if cell.value.endswith(("label", "evidence")) else 13)
        ws.column_dimensions[cell.column_letter].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    info = wb.create_sheet("instructions")
    for line in help_rows:
        info.append(line)
    for letter, width in (("A", 14), ("B", 36), ("C", 80)):
        info.column_dimensions[letter].width = width
    wb.save(path)


def build(pilot_dir: Path = PILOT, reviewers=("shai", "liza"), seed: int = 24) -> list[Path]:
    review = pilot_dir / "review"
    paths = [review / f"label_pilot_{who}.xlsx" for who in reviewers]
    if any(p.exists() for p in paths):
        raise FileExistsError(f"sheets already exist in {review}; they may hold annotations")
    items = json.loads((pilot_dir / "items.json").read_text(encoding="utf-8"))
    random.Random(seed).shuffle(items)
    items.sort(key=lambda it: not it.get("core"))      # core messages first, so a short pilot can stop after them
    review.mkdir(parents=True, exist_ok=True)

    for path in paths:
        write_sheet(path, items, HELP)

    key = {str(no): {k: it[k] for k in ("id", "intents")} for no, it in enumerate(items, 1)}
    (pilot_dir / "PRIVATE_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    return paths


# ---------------------------------------------------------------- read and check

def _text(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return "" if v is None else str(v).strip()


def read_sheet(path: Path) -> dict[int, dict]:
    """item_no -> {message, n, intents: {label: {polarity, time, completion, state}}, problems, ...}."""
    from openpyxl import load_workbook
    rows = list(load_workbook(path, data_only=True)["annotate"].iter_rows(values_only=True))
    out = {}
    for raw in rows[1:]:
        r = dict(zip(rows[0], raw))
        if r["item_no"] is None:
            continue
        it = {"message": _text(r["message"]), "n": _text(r["n_intents"]), "naturalness": _text(r["naturalness"]),
              "notes": _text(r["notes"]), "minutes": None, "intents": {}, "problems": []}
        bad = it["problems"].append
        filled = 0
        for k in (1, 2, 3):
            f = {c: _text(r[f"i{k}_{c}"]) for c in ("label", *DIMS, "evidence")}
            if not any(f.values()):
                continue
            filled += 1
            label = f["label"]
            if label not in CHOICES["label"]:
                bad(f"intent {k}: label missing or not in the list")
                continue
            if not f["evidence"]:
                bad(f"intent {k}: evidence missing")
            elif f["evidence"].lower() not in it["message"].lower():
                bad(f"intent {k}: evidence is not copied from the message")
            if label == "other":
                state = "other"
            else:
                wrong = [d for d in DIMS if f[d] not in CHOICES[d]]
                for d in wrong:
                    bad(f"intent {k}: {d} missing or not in the list")
                state = "" if wrong else state_of(label, *(f[d] for d in DIMS))
            if label in it["intents"] and label not in ("other", UNCLEAR):
                bad(f"intent {k}: {label} entered twice")
            name = label
            while name in it["intents"]:      # keep repeated 'other' / 'unclear' rows apart
                name += "+"
            it["intents"][name] = {**{d: f[d] for d in DIMS}, "state": state}
        if it["n"] not in CHOICES["n_intents"]:
            bad("n_intents missing" if not it["n"] else f"n_intents {it['n']!r} not in the list")
        elif it["n"] != UNCLEAR and int(it["n"]) != filled:
            bad(f"n_intents is {it['n']} but {filled} intents are filled")
        if it["naturalness"] not in CHOICES["naturalness"]:
            bad("naturalness missing")
        try:
            it["minutes"] = float(r["minutes"])
        except (TypeError, ValueError):
            bad("minutes missing or not a number")
        out[int(r["item_no"])] = it
    return out


def check(path: Path) -> list[str]:
    items = read_sheet(path)
    started = {no: it for no, it in items.items() if it["n"] or it["intents"]}
    lines = [f"item {no}: {p}" for no, it in started.items() for p in it["problems"]]
    print(f"{path.name}: {len(started)}/{len(items)} items filled, {len(lines)} problems")
    print("\n".join(lines))
    odd = [f"item {no}, {lab}" for no, it in started.items() for lab, x in it["intents"].items()
           if x["state"] == OUTSIDE]
    if odd:
        print("Combinations outside the expected ones (allowed; please add a note):", "; ".join(odd))
    return lines


# ---------------------------------------------------------------- score

def _describe(intents: dict) -> str:
    return "; ".join(f"{lab}: " + (x["state"] if x["state"] != OUTSIDE else "/".join(x[d] for d in DIMS))
                     for lab, x in intents.items()) or "no intents"


def _states(intents: dict) -> dict:
    """Comparable view: outside combinations stay distinct from each other."""
    return {lab: tuple(x[d] for d in DIMS) for lab, x in intents.items()}


def compare(A: dict, B: dict, key: dict) -> dict:
    """Agreement between two annotators, and each one against the intended states."""
    pairs, sets_equal, full = [], 0, 0
    for no in A:
        a, b = A[no]["intents"], B[no]["intents"]
        sets_equal += set(a) == set(b)
        full += _states(a) == _states(b)
        pairs += [(a[lab], b[lab]) for lab in a if lab in b and lab in TYPE_OF]
    res = {"items": len(A), "same_intents": sets_equal, "full_match": full, "matched_intents": len(pairs)}
    for d in (*DIMS, "state"):
        x, y = [p[0][d] for p in pairs], [p[1][d] for p in pairs]
        res[d] = {"agree": sum(i == j for i, j in zip(x, y)), "kappa": cohen_kappa(x, y)}
    per_state = {s: Counter() for s in STATES}
    for no, k in key.items():
        for it in k["intents"]:
            if it["state"] not in STATES:      # deliberately unclear cases have no intended answer
                continue
            c = per_state[it["state"]]
            c["n"] += 1
            for name, X in (("a", A), ("b", B)):
                c[name] += X[int(no)]["intents"].get(it["label"], {}).get("state") == it["state"]
    res["per_state"] = per_state
    res["outside"] = Counter("/".join(x[d] for d in DIMS) for X in (A, B) for it in X.values()
                             for x in it["intents"].values() if x["state"] == OUTSIDE)
    return res


def score(pilot_dir: Path = PILOT, a: str = "shai", b: str = "liza") -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    A, B = (read_sheet(pilot_dir / "review" / f"label_pilot_{n}.xlsx") for n in (a, b))
    for name, X in ((a, A), (b, B)):
        n_bad = sum(bool(it["problems"]) for it in X.values() if it["n"] or it["intents"])
        if n_bad:
            raise SystemExit(f"{name}'s sheet has {n_bad} filled items with problems. Run `check` first.")
    both = [no for no in A if A[no]["n"] and B[no]["n"]]
    if not both:
        raise SystemExit("no message is filled in both sheets yet")
    A, B = {no: A[no] for no in both}, {no: B[no] for no in both}
    key = json.loads((pilot_dir / "PRIVATE_key.json").read_text(encoding="utf-8"))
    key = {no: k for no, k in key.items() if int(no) in A}
    r = compare(A, B, key)

    def kap(v):
        return "–" if v is None else f"{v:.2f}"
    n, m = r["items"], r["matched_intents"]
    lines = ["# Labelling pilot: agreement", "", "| Measure | Result |", "| --- | --- |",
             f"| Same intents found | {r['same_intents']}/{n} messages |",
             f"| Same intents and same values | {r['full_match']}/{n} messages |"]
    lines += [f"| {d.capitalize()} | {r[d]['agree']}/{m} intents, κ = {kap(r[d]['kappa'])} |" for d in (*DIMS, "state")]
    lines += ["", "Dimension rows use intents that both annotators found. κ is unstable at this size: read the "
              "disagreements before using it.", "", f"| Intended state | n | {a} | {b} |", "| --- | --- | --- | --- |"]
    lines += [f"| {s} | {c['n']} | {c['a']} | {c['b']} |" for s, c in r["per_state"].items()]
    lines += ["", "Combinations outside the expected ones: "
              + (", ".join(f"{k} ×{v}" for k, v in r["outside"].items()) or "none") + "."]
    for name, X in ((a, A), (b, B)):
        mins = sum(it["minutes"] for it in X.values())
        unnatural = sum(it["naturalness"] == "not ok" for it in X.values())
        lines += ["", f"{name}: {mins:.0f} minutes, {mins / n:.1f} per message; {unnatural} marked not natural."]
    (pilot_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    wb = Workbook()
    ws = wb.active
    ws.append(["item_no", "message", a, b, "intended", "notes", "cause (message / rule)", "decision"])
    for no in A:
        want = {i["label"]: i["state"] for i in key[str(no)]["intents"]}
        agree = _states(A[no]["intents"]) == _states(B[no]["intents"])
        got = {lab: x["state"] for lab, x in A[no]["intents"].items()}
        if agree and got == want:
            continue
        ws.append([no, A[no]["message"], _describe(A[no]["intents"]), _describe(B[no]["intents"]),
                   "; ".join(f"{k}: {v}" for k, v in want.items()) or "no intents",
                   " | ".join(x for x in (A[no]["notes"], B[no]["notes"]) if x)])
    for letter, width in zip("ABCDEFGH", (8, 65, 38, 38, 38, 30, 22, 30)):
        ws.column_dimensions[letter].width = width
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for cell in ws[1]:
        cell.font = Font(bold=True)
    out = pilot_dir / "disagreements.xlsx"
    if out.exists():
        out = pilot_dir / "disagreements_rescored.xlsx"      # never overwrite discussion notes
    wb.save(out)
    print("\n".join(lines))
    print("\nDiscuss:", out)
    return r


def main(argv=None):
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("check").add_argument("sheet", type=Path)
    s = sub.add_parser("score")
    s.add_argument("--a", default="shai")
    s.add_argument("--b", default="liza")
    args = ap.parse_args(argv)
    if args.cmd == "build":
        for p in build():
            print("wrote", p)
    elif args.cmd == "check":
        check(args.sheet)
    else:
        score(a=args.a, b=args.b)


if __name__ == "__main__":
    main()
