"""Export generation-v2 records into the training/evaluation record format of scripts/qs/schema.py.

Run (repo root, after generation + the mandatory quality gates):
  .venv/Scripts/python scripts/export_v2.py

Writes data/datasets/*.jsonl (git-ignored data dir) and data/datasets/export_manifest.json:
  pilot_main.jsonl      standard messages (k 0-3)                       -> interim Model A / Model B main
  arm_S.jsonl           base + S version of every complete arms group   -> Model B S   (3,000 messages)
  arm_CF.jsonl          base + CF version of every complete arms group  -> Model B CF  (3,000 messages)
  modelA_final.jsonl    2,700 k>=1 messages from the S arm (base + S, k shares kept) + 300 zero-intent
  dev_tune.jsonl        dev tuning set (after its single review; only accepted records if a review file is given)
  dev_eval.jsonl        dev evaluation set: standard + CF pairs + probes (only records accepted in human review)
Gold = the spec's (label, state) pairs (`expected`), equal to the generator's self-labels by `spec_match`.
Matched-group integrity: an arms group is exported only if base, S and CF are all present (no partial groups); S and
CF share the identical base record, so instance counts are identical by construction.
Human-review filters: pass --accepted <pool>=<json list of record ids> for pools whose records need human acceptance
(dev_eval, dev_tune; the review scripts produce these lists). Without it a dev pool is NOT exported.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import write_jsonl  # noqa: E402

V2 = ROOT / "data" / "generated" / "v2"
OUT = ROOT / "data" / "datasets"
ROLE_MAP = {"standard": "standard", "zero": "standard", "base": "standard", "S": "standard",
            "CF": "contrast_b", "probe": "probe_edit"}


def load(pool: str) -> list[dict]:
    p = V2 / pool / "records.jsonl"
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if p.exists() else []


def to_schema(r: dict, role: str | None = None, group: str | None = None) -> dict:
    return {"record_id": r["record_id"], "message": r["message"],
            "intents": [{"label": x["label"], "state": x["state"]} for x in r["expected"]],
            "group_id": group if group is not None else r.get("group_id"),
            "role": role or ROLE_MAP[r["role"]], "changed_label": r.get("target_label") if r["role"] == "CF" else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--accepted", nargs="*", default=[], help="pool=path.json lists of human-accepted record ids")
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args()
    accepted = {k: set(json.loads(Path(v).read_text(encoding="utf-8"))) for k, v in (s.split("=", 1) for s in a.accepted)}
    OUT.mkdir(parents=True, exist_ok=True)
    man = {}

    pm = load("pilot_main")
    if pm:
        write_jsonl(OUT / "pilot_main.jsonl", [to_schema(r) for r in pm])
        man["pilot_main"] = len(pm)

    groups = defaultdict(dict)
    for r in load("arms"):
        groups[r["group_id"]][r["role"]] = r
    complete = {g: v for g, v in groups.items() if {"base", "S", "CF"} <= set(v)}
    S, CF = [], []
    for g, v in sorted(complete.items()):
        S += [to_schema(v["base"], role="standard", group=g), to_schema(v["S"], role="standard", group=g)]
        CF += [to_schema(v["base"], role="contrast_a", group=g), to_schema(v["CF"], role="contrast_b", group=g)]
    if complete:
        write_jsonl(OUT / "arm_S.jsonl", S)
        write_jsonl(OUT / "arm_CF.jsonl", CF)
        man.update({"arms_complete_groups": len(complete), "arms_partial_groups_skipped": len(groups) - len(complete),
                    "arm_S": len(S), "arm_CF": len(CF)})
        # Model A final: 2,700 k>=1 from the S arm keeping the k shares of the generation targets + 300 zero-intent
        rng = np.random.default_rng(a.seed)
        pool = [r for r in S if r["intents"]]
        by_k = defaultdict(list)
        for r in pool:
            by_k[len(r["intents"])].append(r)
        target = {1: 900, 2: 1050, 3: 750}                 # 2,700 at 30/35/25 of 90% (k shares 10/30/35/25)
        pick = []
        for k, n in target.items():
            idx = rng.permutation(len(by_k[k]))[:n]
            pick += [by_k[k][i] for i in idx]
        zero = [to_schema(r) for r in load("modelA_zero")]
        write_jsonl(OUT / "modelA_final.jsonl", pick + zero)
        man["modelA_final"] = {"k>=1": len(pick), "by_k": {k: len([r for r in pick if len(r["intents"]) == k]) for k in target},
                               "zero": len(zero)}

    for pool in ("dev_tune", "dev_eval"):
        recs = load(pool)
        if not recs:
            continue
        if pool not in accepted:
            man[pool] = "NOT exported: needs --accepted list from the human review"
            continue
        keep = [r for r in recs if r["record_id"] in accepted[pool]]
        write_jsonl(OUT / f"{pool}.jsonl", [to_schema(r) for r in keep])
        man[pool] = {"exported": len(keep), "generated": len(recs), "roles": dict(Counter(r["role"] for r in keep))}
    (OUT / "export_manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
