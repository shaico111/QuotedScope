"""Plan §3.4 training-data audits and evaluation review sheets for generation v2 (no API calls, no torch).

  .venv/Scripts/python scripts/audit_v2.py sample --pool pilot_main --n 60 --seed 7
  .venv/Scripts/python scripts/audit_v2.py sample --pool arms --arm S --groups 60 --seed 7
  .venv/Scripts/python scripts/audit_v2.py sample --pool modelA_zero --n 30 --seed 7
  .venv/Scripts/python scripts/audit_v2.py score --name arms_S
  .venv/Scripts/python scripts/audit_v2.py review-sheets --pool dev_eval          # (dev_tune: one sheet)
  .venv/Scripts/python scripts/audit_v2.py review-validation --pool dev_eval      # after both sheets are complete

Training audits: one reviewer, labels VISIBLE, validating the intended labels. Rule: observed validity >= 0.95 AND
Wilson 95% lower bound >= 0.88. Formats: docs/v2_data_formats.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.pilot_evaluate import (build_validation, intended_text, load_annotations, read_jsonl,  # noqa: E402
                                    relation_text, wilson_lb, write_csv, write_json, yn, VAL_COLS)

V2 = ROOT / "data" / "generated" / "v2"
AUD = ROOT / "reports" / "audits"
REV = ROOT / "reports" / "reviews"
MIN_OBSERVED, MIN_WILSON = 0.95, 0.88
ARM_ROLE = {"S": "S", "CF": "CF"}
SHEET_COLS = (["item_no", "message", "n_intents"]
              + [f"i{n}_{f}" for n in (1, 2, 3) for f in ("description", "label", "status", "polarity", "timing", "evidence_span")]
              + ["naturalness", "minutes_spent", "notes"])


def pool_records(pool: str) -> list[dict]:
    return read_jsonl(V2 / pool / "records.jsonl")


def allocate(sizes: dict, n: int) -> dict:
    """Proportional allocation by largest remainder; never exceeds a stratum's size."""
    total = sum(sizes.values())
    if n > total:
        raise SystemExit(f"Refusing: only {total} available, {n} requested.")
    q = {k: n * v / total for k, v in sizes.items()}
    out = {k: int(x) for k, x in q.items()}
    for k in sorted(q, key=lambda k: (-(q[k] - out[k]), str(k)))[: n - sum(out.values())]:
        out[k] += 1
    return out


def stratified_sample(units: list, kof, n: int, seed: int) -> list:
    strata = defaultdict(list)
    for u in units:
        strata[kof(u)].append(u)
    counts = allocate({k: len(v) for k, v in strata.items()}, n)
    rng = random.Random(seed)
    picked = [u for k in sorted(strata) for u in rng.sample(strata[k], counts[k])]
    rng.shuffle(picked)
    return picked


def audit_name(pool: str, arm: str | None) -> str:
    return f"{pool}_{arm}" if arm else pool


def prior_ids(pool: str, name: str) -> set:
    ids = set()
    for p in (V2 / "audits").glob("*_sample.json") if (V2 / "audits").exists() else []:
        s = json.loads(p.read_text(encoding="utf-8"))
        if s["pool"] == pool and s["name"] != name:
            ids |= {r for it in s["items"] for r in it["record_ids"]}
    return ids


def cmd_sample(pool: str, n: int | None, groups: int | None, arm: str | None, seed: int, force: bool = False) -> None:
    name = audit_name(pool, arm)
    sample_p = V2 / "audits" / f"{name}_sample.json"
    if sample_p.exists() and not force:
        raise SystemExit(f"{sample_p} exists (already sampled; pass --force to resample).")
    recs = [r for r in pool_records(pool) if r["record_id"] not in prior_ids(pool, name)]
    if arm:
        by = defaultdict(dict)
        for r in recs:
            if r.get("group_id"):
                by[r["group_id"]][r["role"]] = r
        units = [(g, [d["base"], d[ARM_ROLE[arm]]]) for g, d in sorted(by.items()) if "base" in d and ARM_ROLE[arm] in d]
        picked = stratified_sample(units, lambda u: len(u[1][0]["expected"]), groups, seed)
        rows = [{"audit_id": f"A{i:03d}", "base_message": u[1][0]["message"], "second_message": u[1][1]["message"],
                 "intended": f"{intended_text(u[1][0])} | relation ({arm}): {relation_text(arm, *u[1])}",
                 "valid": "", "reason": "", "minutes": ""} for i, u in enumerate(picked, 1)]
        cols = ["audit_id", "base_message", "second_message", "intended", "valid", "reason", "minutes"]
        items = [{"audit_id": r["audit_id"], "group_id": u[0], "record_ids": [x["record_id"] for x in u[1]]}
                 for r, u in zip(rows, picked)]
    else:
        picked = stratified_sample([[r] for r in recs if r["role"] in ("standard", "zero")], lambda u: len(u[0]["expected"]), n, seed)
        rows = [{"audit_id": f"A{i:03d}", "message": u[0]["message"], "intended": intended_text(u[0]),
                 "valid": "", "reason": "", "minutes": ""} for i, u in enumerate(picked, 1)]
        cols = ["audit_id", "message", "intended", "valid", "reason", "minutes"]
        items = [{"audit_id": r["audit_id"], "group_id": u[0].get("group_id"), "record_ids": [u[0]["record_id"]]}
                 for r, u in zip(rows, picked)]
    write_csv(AUD / f"{name}_audit.csv", cols, rows)
    write_json(sample_p, {"name": name, "pool": pool, "arm": arm, "seed": seed, "items": items})
    print(f"{name}: {len(rows)} audit units -> {AUD / (name + '_audit.csv')}")


def decide(k: int, n: int) -> dict:
    obs, lb = (k / n if n else 0.0), wilson_lb(k, n)
    return {"valid": k, "n": n, "observed": obs, "wilson_lb": lb, "pass": obs >= MIN_OBSERVED and lb >= MIN_WILSON}


def cmd_score(name: str) -> None:
    rows = list(csv.DictReader(open(AUD / f"{name}_audit.csv", encoding="utf-8-sig", newline="")))
    vals = [yn(r["valid"]) for r in rows]
    if None in vals:
        raise SystemExit("Audit incomplete: rows without valid=yes/no: "
                         + ", ".join(r["audit_id"] for r, v in zip(rows, vals) if v is None))
    sample = json.loads((V2 / "audits" / f"{name}_sample.json").read_text(encoding="utf-8"))
    items = {it["audit_id"]: it for it in sample["items"]}
    bad = [items[r["audit_id"]] for r, v in zip(rows, vals) if not v]
    d = decide(sum(vals), len(vals))
    write_json(V2 / "audits" / f"{name}_invalid.json",
               {"name": name, "invalid_group_ids": sorted({b["group_id"] for b in bad if b["group_id"]}),
                "invalid_record_ids": sorted(r for b in bad for r in b["record_ids"])})
    mins = [float(r["minutes"].replace(",", ".")) for r in rows if (r.get("minutes") or "").strip()]
    md = f"""# Audit result: {name}

| Valid | N | Observed | Wilson 95% lower bound | Rule | Result |
| --- | --- | --- | --- | --- | --- |
| {d['valid']} | {d['n']} | {d['observed']:.3f} | {d['wilson_lb']:.3f} | observed >= {MIN_OBSERVED} and lower bound >= {MIN_WILSON} | **{'PASS' if d['pass'] else 'FAIL'}** |

Invalid units: {len(bad)}. Review minutes: {sum(mins):.1f} total over {len(mins)} rated units.
{'' if d['pass'] else chr(10) + 'Fix the failing style, regenerate the invalid groups/records listed in data/generated/v2/audits/' + name + '_invalid.json, and re-audit.' + chr(10)}"""
    (AUD / f"{name}_result.md").write_text(md, encoding="utf-8", newline="\n")
    print(f"{name}: {d['valid']}/{d['n']} observed {d['observed']:.3f} LB {d['wilson_lb']:.3f} -> {'PASS' if d['pass'] else 'FAIL'}")


def cmd_review_sheets(pool: str) -> None:
    recs = pool_records(pool)
    whos = {"dev_eval": ["shai", "liza"], "dev_tune": ["shai"]}[pool]
    key = []
    for who in whos:
        order = list(recs)
        random.Random(f"review:{pool}:{who}").shuffle(order)
        rows = [{"item_no": i, "message": r["message"]} for i, r in enumerate(order, 1)]
        write_csv(REV / pool / f"annotation_{who}.csv", SHEET_COLS, rows)
        key += [{"annotator": who, "item_no": i, "record_id": r["record_id"]} for i, r in enumerate(order, 1)]
    p = V2 / pool / "review_key.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["annotator", "item_no", "record_id"], lineterminator="\n")
        w.writeheader()
        w.writerows(key)
    print(f"{pool}: {len(recs)} messages, sheets for {whos}")


def cmd_review_validation(pool: str) -> None:
    recs = pool_records(pool)
    ann = load_annotations({w: REV / pool / f"annotation_{w}.csv" for w in ("shai", "liza")}, V2 / pool / "review_key.csv")
    by_group = defaultdict(list)
    for r in recs:
        if r.get("group_id"):
            by_group[r["group_id"]].append(r)
    groups = []
    for g in by_group.values():
        for r in g:
            kind = {"CF": "CF", "probe": "probe"}.get(r["role"])
            first = next((x for x in g if x is not r and x["role"] not in ("CF", "probe")), None)
            if kind and first:
                groups.append((kind, first, r))
    rows, key = build_validation(recs, groups, ann, seed=21)
    write_csv(REV / pool / "validation_sheet.csv", VAL_COLS, rows)
    write_json(V2 / pool / "validation_key.json", key)
    print(f"{pool}: {len(key['messages'])} message rows, {len(key['groups'])} pair/probe rows")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--pool", required=True)
    s.add_argument("--n", type=int)
    s.add_argument("--groups", type=int)
    s.add_argument("--arm", choices=["S", "CF"])
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--force", action="store_true")
    sub.add_parser("score").add_argument("--name", required=True)
    for c in ("review-sheets", "review-validation"):
        sub.add_parser(c).add_argument("--pool", required=True, choices=["dev_eval", "dev_tune"])
    a = ap.parse_args()
    if a.cmd == "sample":
        if (a.arm is None) == (a.n is None) or (a.arm and a.groups is None):
            ap.error("use --n for standalone pools, or --pool arms --arm S|CF --groups N")
        cmd_sample(a.pool, a.n, a.groups, a.arm, a.seed, a.force)
    elif a.cmd == "score":
        cmd_score(a.name)
    elif a.cmd == "review-sheets":
        cmd_review_sheets(a.pool)
    else:
        cmd_review_validation(a.pool)
