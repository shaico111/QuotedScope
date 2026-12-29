r"""Score the blind dev_eval review sheets: validity, inter-annotator agreement, agreement with the key.

Three steps, matching docs/annotation_guide.md §6:

    check  one sheet, no key: format errors to fix before freezing (safe to run while annotating)
    score  both sheets + key: agreement (intent sets, Cohen's kappa per dimension) and each annotator vs
           the key; writes <run>/adjudication/report.md, metrics.json and adjudication.xlsx
    apply  after the joint adjudication: items marked "reject" are added to <run>/curation.json

    .venv\Scripts\python.exe -m scripts.qs.review check data/pipeline/run1/review/dev_eval_annotation_shai.xlsx
    .venv\Scripts\python.exe -m scripts.qs.review score --run run1
    .venv\Scripts\python.exe -m scripts.qs.review apply --run run1

`score` reads the key, so its outputs reveal the intended labels: run it only once both sheets are frozen.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PIPELINE_DIR = ROOT / "data" / "pipeline"
UNCLEAR = "unclear"


# ------------------------------------------------------------------------------------------------
# Reading a sheet

def _norm(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    low = s.lower()
    if low in ("n/a", "na", "n.a."):
        return "N/A"
    if low in ("not ok", "not_ok", "notok"):
        return "not ok"
    return low if low in ("ok", "done", "open", "want", "not_want", "now", "later", UNCLEAR) else s


def state_of(status: str, polarity: str, timing: str) -> tuple[str, list[str]]:
    """Guide §2: map (status, polarity, timing) to a state; return (state, problems)."""
    probs = []
    if UNCLEAR in (status, polarity, timing):
        return UNCLEAR, probs
    if status == "done":
        if polarity not in ("", "N/A") or timing not in ("", "N/A"):
            probs.append("status=done needs polarity and timing N/A")
        return "DONE", probs
    if status != "open":
        return "", ["status missing"] if not status else [f"bad status {status!r}"]
    if polarity == "not_want":
        if timing not in ("", "N/A"):
            probs.append("polarity=not_want needs timing N/A")
        return "DECLINED", probs
    if polarity != "want":
        return "", ["polarity missing"] if not polarity else [f"bad polarity {polarity!r}"]
    if timing in ("now", "later"):
        return timing.upper(), probs
    return "", ["timing missing"] if not timing else [f"bad timing {timing!r}"]


@dataclass
class Item:
    item_no: int
    message: str
    n_intents: str = ""
    intents: list[dict] = field(default_factory=list)   # {"label", "state", "evidence"}
    naturalness: str = ""
    minutes: float | None = None
    notes: str = ""
    problems: list[str] = field(default_factory=list)

    @property
    def done(self) -> bool:
        return self.n_intents != ""

    @property
    def flagged_unclear(self) -> bool:
        return self.n_intents == UNCLEAR or any(UNCLEAR in (i["label"], i["state"]) for i in self.intents)

    def tuples(self) -> Counter:
        return Counter((i["label"], i["state"]) for i in self.intents)

    def labels(self) -> Counter:
        return Counter(i["label"] for i in self.intents)

    def describe(self) -> str:
        if not self.done:
            return "(not annotated)"
        if not self.intents:
            return "0 intents" if self.n_intents == "0" else f"n_intents={self.n_intents}"
        return "; ".join(f"{i['label']} {i['state'] or '?'}" for i in self.intents)


def read_sheet(path: Path) -> list[Item]:
    from openpyxl import load_workbook
    ws = load_workbook(path, data_only=True)["annotate"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    items = []
    for raw in rows[1:]:
        if raw[0] is None:
            continue
        r = dict(zip(head, raw))
        it = Item(int(r["item_no"]), str(r["message"] or ""), _norm(r["n_intents"]),
                  naturalness=_norm(r["naturalness"]), notes=str(r.get("notes") or ""))
        try:
            it.minutes = float(r["minutes_spent"]) if r["minutes_spent"] not in (None, "") else None
        except (TypeError, ValueError):
            it.problems.append("minutes_spent is not a number")
        for k in (1, 2, 3):
            f = {c: _norm(r[f"i{k}_{c}"]) for c in ("label", "status", "polarity", "timing")}
            ev = str(r[f"i{k}_evidence_span"] or "").strip()
            if not any(f.values()) and not ev:
                continue
            state, probs = state_of(f["status"], f["polarity"], f["timing"])
            if not f["label"]:
                probs.append("label missing")
            if f["label"] and f["label"] != UNCLEAR and not ev:
                probs.append("evidence_span missing")
            if ev and ev.lower() not in it.message.lower():
                probs.append("evidence_span is not copied from the message")
            it.problems += [f"intent {k}: {p}" for p in probs]
            it.intents.append({"label": f["label"], "state": state, "evidence": ev})
        if it.done:
            if it.n_intents not in ("0", "1", "2", "3", UNCLEAR):
                it.problems.append(f"bad n_intents {it.n_intents!r}")
            elif it.n_intents != UNCLEAR and int(it.n_intents) != len(it.intents):
                it.problems.append(f"n_intents={it.n_intents} but {len(it.intents)} intents filled")
            dup = [lab for lab, c in it.labels().items() if c > 1 and lab not in ("other", UNCLEAR)]
            if dup:
                it.problems.append(f"same label twice: {dup}")
            if not it.naturalness:
                it.problems.append("naturalness missing")
        elif it.intents:
            it.problems.append("intents filled but n_intents empty")
        items.append(it)
    return items


def check(path: Path) -> pd.DataFrame:
    items = read_sheet(path)
    done = sum(i.done for i in items)
    probs = [{"item_no": i.item_no, "problem": p} for i in items for p in i.problems]
    print(f"{path.name}: {done}/{len(items)} annotated, {len(probs)} problems")
    return pd.DataFrame(probs, columns=["item_no", "problem"])


# ------------------------------------------------------------------------------------------------
# Agreement

def cohen_kappa(a: list, b: list) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if pe == 1:
        return 1.0 if po == 1 else 0.0
    return (po - pe) / (1 - pe)


def _f1(tp: int, fp: int, fn: int) -> float | None:
    return None if tp + fp + fn == 0 else 2 * tp / (2 * tp + fp + fn)


def _matched(a: Item, b: Item) -> list[tuple[dict, dict]]:
    """Intents with the same label in both items (labels occur once per message; 'other' matched in order)."""
    out, rest = [], list(b.intents)
    for x in a.intents:
        for y in rest:
            if y["label"] == x["label"]:
                out.append((x, y))
                rest.remove(y)
                break
    return out


def _dims(intent: dict) -> dict:
    s = intent["state"]
    return {"status": {"DONE": "done", UNCLEAR: UNCLEAR, "": ""}.get(s, "open"),
            "polarity": {"DECLINED": "not_want", "NOW": "want", "LATER": "want"}.get(s),
            "timing": {"NOW": "now", "LATER": "later"}.get(s),
            "state": s}


def agreement(A: dict[int, Item], B: dict[int, Item]) -> dict:
    both = sorted(k for k in A if k in B and A[k].done and B[k].done)
    if not both:
        return {"items": 0}
    tp = fp = fn = 0
    dims: dict[str, tuple[list, list]] = {d: ([], []) for d in ("status", "polarity", "timing", "state")}
    for k in both:
        la, lb = A[k].labels(), B[k].labels()
        tp += sum((la & lb).values()); fp += sum((la - lb).values()); fn += sum((lb - la).values())
        for x, y in _matched(A[k], B[k]):
            dx, dy = _dims(x), _dims(y)
            for d in dims:
                if dx[d] is not None and dy[d] is not None:   # polarity/timing only where both apply
                    dims[d][0].append(dx[d]); dims[d][1].append(dy[d])
    return {
        "items": len(both),
        "n_intents_agree": sum(A[k].n_intents == B[k].n_intents for k in both) / len(both),
        "n_intents_kappa": cohen_kappa([A[k].n_intents for k in both], [B[k].n_intents for k in both]),
        "label_set_exact": sum(A[k].labels() == B[k].labels() for k in both) / len(both),
        "label_f1": _f1(tp, fp, fn),
        "full_match": sum(A[k].tuples() == B[k].tuples() for k in both) / len(both),
        **{f"{d}_kappa": cohen_kappa(*dims[d]) for d in dims},
        **{f"{d}_n": len(dims[d][0]) for d in dims},
    }


# ------------------------------------------------------------------------------------------------
# Against the key

def load_key(run_dir: Path) -> dict[int, dict]:
    key = pd.read_csv(run_dir / "PRIVATE_key.csv")
    out = {}
    for r in key.itertuples():
        gid = r.group_id if isinstance(r.group_id, str) and r.group_id else None
        out[int(r.item_no)] = {"record_id": r.record_id, "role": r.role, "group_id": gid,
                               "intents": json.loads(r.intents)}
    return out


def key_item(k: int, entry: dict) -> Item:
    it = Item(k, "", str(len(entry["intents"])))
    it.intents = [{"label": i["label"], "state": i["state"], "evidence": ""} for i in entry["intents"]]
    return it


def vs_key(X: dict[int, Item], key: dict[int, dict]) -> dict:
    done = sorted(k for k in X if X[k].done and k in key)
    if not done:
        return {"items": 0}
    tp = fp = fn = ttp = tfp = tfn = 0
    st_ok = st_n = 0
    for k in done:
        g = key_item(k, key[k])
        la, lg = X[k].labels(), g.labels()
        tp += sum((la & lg).values()); fp += sum((la - lg).values()); fn += sum((lg - la).values())
        ta, tg = X[k].tuples(), g.tuples()
        ttp += sum((ta & tg).values()); tfp += sum((ta - tg).values()); tfn += sum((tg - ta).values())
        for x, y in _matched(X[k], g):
            st_n += 1; st_ok += x["state"] == y["state"]
    pairs = pair_results(X, key)
    nat = [X[k].naturalness for k in done if X[k].naturalness]
    mins = [X[k].minutes for k in done if X[k].minutes is not None]
    return {
        "items": len(done),
        "label_set_exact": sum(X[k].labels() == key_item(k, key[k]).labels() for k in done) / len(done),
        "label_f1": _f1(tp, fp, fn),
        "state_accuracy_on_matched": st_ok / st_n if st_n else None,
        "tuple_f1": _f1(ttp, tfp, tfn),
        "full_match": sum(X[k].tuples() == key_item(k, key[k]).tuples() for k in done) / len(done),
        "flagged_unclear": sum(X[k].flagged_unclear for k in done),
        "pairs_scored": len(pairs),
        "pairs_flip_confirmed": sum(p["flip_confirmed"] for p in pairs),
        "pairs_full_match": sum(p["full_match"] for p in pairs),
        "naturalness_ok": (nat.count("ok") / len(nat)) if nat else None,
        "minutes_total": sum(mins) if mins else None,
        "minutes_per_item": (sum(mins) / len(mins)) if mins else None,
    }


def pair_results(X: dict[int, Item], key: dict[int, dict]) -> list[dict]:
    """For each contrast pair annotated on both halves: does the annotator see the intended one-state flip?"""
    groups: dict[str, list[int]] = {}
    for k, e in key.items():
        if e["group_id"]:
            groups.setdefault(e["group_id"], []).append(k)
    out = []
    for gid, ks in groups.items():
        if len(ks) != 2 or not all(k in X and X[k].done for k in ks):
            continue
        a, b = sorted(ks, key=lambda k: key[k]["role"])           # contrast_a, contrast_b
        ga = {i["label"]: i["state"] for i in key[a]["intents"]}
        gb = {i["label"]: i["state"] for i in key[b]["intents"]}
        changed = [lab for lab in ga if gb.get(lab) != ga[lab]]
        xa = {i["label"]: i["state"] for i in X[a].intents}
        xb = {i["label"]: i["state"] for i in X[b].intents}
        flip = bool(changed) and all(xa.get(c) == ga[c] and xb.get(c) == gb.get(c) for c in changed)
        full = X[a].tuples() == key_item(a, key[a]).tuples() and X[b].tuples() == key_item(b, key[b]).tuples()
        out.append({"group_id": gid, "items": (a, b), "changed": changed, "flip_confirmed": flip, "full_match": full})
    return out


# ------------------------------------------------------------------------------------------------
# Score both sheets

def _fmt(v) -> str:
    if v is None:
        return "–"
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def score(run_dir: Path, a_name: str = "shai", b_name: str = "liza") -> dict:
    review = run_dir / "review"
    A = {i.item_no: i for i in read_sheet(review / f"dev_eval_annotation_{a_name}.xlsx")}
    B = {i.item_no: i for i in read_sheet(review / f"dev_eval_annotation_{b_name}.xlsx")}
    key = load_key(run_dir)
    for X in (A, B):
        for k, it in X.items():
            if k not in key:
                raise ValueError(f"item {k} is not in the key: sheet and key are out of sync")
    probs = {n: sum(len(i.problems) for i in X.values()) for n, X in ((a_name, A), (b_name, B))}

    metrics = {"agreement": agreement(A, B), a_name: vs_key(A, key), b_name: vs_key(B, key),
               "format_problems": probs}

    # adjudication list: every item where the two annotators, or either annotator and the key, differ
    rows = []
    for k in sorted(key):
        a, b = A.get(k), B.get(k)
        if not (a and b and a.done and b.done):
            continue
        g = key_item(k, key[k])
        issues = []
        if a.tuples() != b.tuples():
            issues.append("annotators differ")
        if a.tuples() != g.tuples():
            issues.append(f"{a_name} ≠ key")
        if b.tuples() != g.tuples():
            issues.append(f"{b_name} ≠ key")
        if a.flagged_unclear or b.flagged_unclear:
            issues.append("marked unclear")
        if "not ok" in (a.naturalness, b.naturalness):
            issues.append("not natural")
        if not issues:
            continue
        rows.append({"item_no": k, "record_id": key[k]["record_id"], "role": key[k]["role"],
                     "group_id": key[k]["group_id"] or "", "message": a.message,
                     a_name: a.describe(), b_name: b.describe(), "key": g.describe(),
                     "issues": ", ".join(issues),
                     "notes": " | ".join(n for n in (a.notes, b.notes) if n),
                     "decision": "", "reason": ""})
    out = run_dir / "adjudication"
    out.mkdir(exist_ok=True)
    adj = pd.DataFrame(rows, columns=["item_no", "record_id", "role", "group_id", "message", a_name, b_name, "key",
                                      "issues", "notes", "decision", "reason"])
    _write_adjudication(adj, out / "adjudication.xlsx")
    metrics["adjudication_items"] = len(adj)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    (out / "report.md").write_text(_report(metrics, a_name, b_name), encoding="utf-8")
    return metrics


def _write_adjudication(df: pd.DataFrame, path: Path) -> None:
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation
    if path.exists():
        old = pd.read_excel(path).fillna("")
        if (old["decision"].astype(str).str.strip() != "").any():
            done = old.set_index("item_no")[["decision", "reason"]]
            for c in ("decision", "reason"):
                df[c] = df["item_no"].map(done[c]).fillna("")
            print("kept the decisions already written in", path.name)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="adjudicate")
        ws = xw.sheets["adjudicate"]
        dv = DataValidation(type="list", formula1='"keep,reject"', allow_blank=True)
        ws.add_data_validation(dv)
        col = ws.cell(row=1, column=df.columns.get_loc("decision") + 1).column_letter
        dv.add(f"{col}2:{col}{max(2, len(df) + 1)}")
        for c in ws[1]:
            c.font = Font(bold=True)
        ws.column_dimensions[ws.cell(row=1, column=df.columns.get_loc("message") + 1).column_letter].width = 70
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"


def _report(m: dict, a: str, b: str) -> str:
    g = m["agreement"]
    lines = ["# dev_eval blind review: agreement and validity", "",
             f"Format problems left in the sheets: {a} {m['format_problems'][a]}, {b} {m['format_problems'][b]}"
             " (fix with `check` before trusting these numbers).", "",
             f"## Inter-annotator agreement ({g.get('items', 0)} items annotated by both)", "",
             "| Measure | Value |", "|---|---|"]
    if g.get("items"):
        for k, label in [("n_intents_agree", "Same number of intents"), ("n_intents_kappa", "κ number of intents"),
                         ("label_set_exact", "Same label set"), ("label_f1", "Label F1 (one vs the other)"),
                         ("full_match", "Same labels and states"), ("status_kappa", "κ status"),
                         ("polarity_kappa", "κ polarity"), ("timing_kappa", "κ timing"), ("state_kappa", "κ state")]:
            n = g.get(k.replace("_kappa", "_n")) if k.endswith("_kappa") and k != "n_intents_kappa" else None
            lines.append(f"| {label} | {_fmt(g[k])}" + (f" (n={n})" if n is not None else "") + " |")
    lines += ["", "κ for status/polarity/timing/state is computed on intents both annotators gave the same label, "
              "polarity only where both said open, timing only where both said open+want.", "",
              "## Each annotator against the key (intended labels)", "",
              f"| Measure | {a} | {b} |", "|---|---|---|"]
    for k, label in [("items", "Items annotated"), ("label_set_exact", "Same label set as key"),
                     ("label_f1", "Label F1"), ("state_accuracy_on_matched", "State accuracy (matched labels)"),
                     ("tuple_f1", "Label+state F1"), ("full_match", "Exact match with key"),
                     ("flagged_unclear", "Marked unclear"), ("pairs_scored", "Contrast pairs annotated"),
                     ("pairs_flip_confirmed", "Pairs: intended flip seen"),
                     ("pairs_full_match", "Pairs: both halves exact"), ("naturalness_ok", "Naturalness ok"),
                     ("minutes_total", "Minutes, total"), ("minutes_per_item", "Minutes per item")]:
        lines.append(f"| {label} | {_fmt(m[a].get(k))} | {_fmt(m[b].get(k))} |")
    lines += ["", f"## Adjudication", "",
              f"{m['adjudication_items']} items need a joint decision: `adjudication/adjudication.xlsx`. "
              "Look at each together, set `decision` to keep or reject and write a reason, then set "
              "`APPLY_DECISIONS = True` in notebook 05 and run stage 3. Rejected items are added to `curation.json`; "
              "re-run notebooks 03, 04 and 06 to re-score on the adjudicated set.", ""]
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------
# Apply adjudication decisions

def apply(run_dir: Path) -> list[str]:
    adj = pd.read_excel(run_dir / "adjudication" / "adjudication.xlsx", keep_default_na=False)
    dec = adj["decision"].astype(str).str.strip().str.lower()
    missing = adj.loc[dec == "", "item_no"].tolist()
    if missing:
        raise ValueError(f"{len(missing)} adjudication rows have no decision yet: items {missing}")
    bad = sorted(set(dec) - {"keep", "reject"})
    if bad:
        raise ValueError(f"decision must be keep or reject, found {bad}")
    cur_path = run_dir / "curation.json"
    cur = json.loads(cur_path.read_text(encoding="utf-8"))
    added = []
    for r, d in zip(adj.itertuples(), dec):
        if d == "reject" and r.record_id not in cur["rejected"]:
            cur["rejected"][r.record_id] = f"human adjudication: {r.reason or 'no reason given'}"
            added.append(r.record_id)
    cur.setdefault("adjudicated", {})["n_items"] = len(adj)
    cur["adjudicated"]["rejected"] = int((dec == "reject").sum())
    cur_path.write_text(json.dumps(cur, indent=1, ensure_ascii=False), encoding="utf-8")
    return added


def main(argv=None):
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # the report uses κ; Windows consoles default to cp1252
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("sheet", type=Path)
    s = sub.add_parser("score"); s.add_argument("--run", default="run1")
    s.add_argument("--a", default="shai"); s.add_argument("--b", default="liza")
    p = sub.add_parser("apply"); p.add_argument("--run", default="run1")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        df = check(args.sheet)
        if len(df):
            print(df.to_string(index=False))
    elif args.cmd == "score":
        score(PIPELINE_DIR / args.run, args.a, args.b)
        print((PIPELINE_DIR / args.run / "adjudication" / "report.md").read_text(encoding="utf-8"))
    else:
        added = apply(PIPELINE_DIR / args.run)
        print(f"added {len(added)} rejected items to curation.json: {added}")


if __name__ == "__main__":
    main()
