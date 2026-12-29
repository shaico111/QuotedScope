"""Compare normal and diagnostic pipeline outputs on dev_eval, never the scored test."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compare(detector, tagger, tokenizer, meta, records):
    from scripts.qs import joint, staged

    texts = [r["message"] for r in records]
    inputs = detector, tagger, tokenizer, texts
    settings = {"max_length": meta["max_length"]}
    ordinary = staged.predict(*inputs, **settings)
    diagnostic = staged.predict(*inputs, gold=[r["intents"] for r in records], **settings)
    changes = []
    for tau in sorted(set(joint.TAUS + [meta["thresholds"]["tau"]])):
        normal = joint.decode("att", ordinary, {"tau": tau})
        expanded = joint.decode("att", diagnostic, {"tau": tau})
        for record, a, b in zip(records, normal, expanded, strict=True):
            if a != b:
                changes.append({"record_id": record["record_id"], "tau": tau,
                                "normal": a, "with_diagnostic": b})
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="One pipeline checkpoint or its parent with all ten")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    opt = parser.parse_args()
    paths = ([opt.path] if (opt.path / "pipeline.json").is_file() else
             [opt.path / f"pipeline_{a}_{s}" for a in ("S", "CF") for s in (13, 21, 42, 87, 100)])
    for path in paths:
        if not (path / "pipeline.json").is_file():
            parser.error(f"Missing pipeline checkpoint in {path}. Supply a local folder from notebook 19.")
    dev = ROOT / "data/processed/run2/dev_eval.jsonl"
    rows = [json.loads(line) for line in dev.read_text(encoding="utf-8").splitlines()]
    if len(rows) != 53 or len({r["record_id"] for r in rows}) != len(rows):
        parser.error("Expected all 53 development records.")
    from scripts.qs import staged

    total = 0
    for path in paths:
        changes = compare(*staged.load(path, device=opt.device), rows)
        total += len(changes)
        print(f"{path.name} | {len(rows)} development messages | {len(changes)} different decoded outputs")
        for row in changes:
            print(json.dumps(row, ensure_ascii=True))
    if total:
        raise SystemExit("Outputs differ. Inspect candidate selection, batching and numerical precision.")


if __name__ == "__main__":
    main()
