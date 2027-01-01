"""Replay selected frozen end-to-end predictions. No model, new inference or API."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("att | S", "att | CF", "pipeline | CF", "haiku zero-shot | -")


def verified(filename, manifest, field):
    raw = (ROOT / "data/processed/test1" / filename).read_bytes()
    expected = json.loads((ROOT / "results/run2" / manifest).read_text(encoding="utf-8"))[field]
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fingerprint mismatch for {filename}")
    return json.loads(raw)


def answer(row):
    if row.get("invalid"):
        return "invalid reply"
    return ", ".join(sorted(f"{x['label']} = {x['state']}" for x in row["intents"])) or "(no in-scope intent)"


def replay(record_id: str) -> str:
    gold = verified("messages_and_answers.json", "test_answers_manifest.json", "sha256_gold")
    examples = [r for part in ("standard", "pairs", "human") for r in gold[part]]
    found = next((r for r in examples if r["record_id"] == record_id), None)
    if found is None:
        raise ValueError("Choose a scored record ID, e.g. own-liza-12, own-liza-04, own-shai-03 or r2-test-c0001.")
    rows = [r for r in examples if r["group_id"] == found["group_id"]] if found["group_id"] else [found]
    pred = verified("predictions.json", "test_results.json", "sha256_predictions")["end_to_end"]
    lines = ["Replay of saved end-to-end predictions. No new inference.",
             "Joint = att. S uses rewordings. CF uses state edits. Haiku ran once."]
    for r in rows:
        lines.extend(["", r["record_id"], r["message"], "Reference    " + answer(r)])
    for model in MODELS:
        runs = [{r["record_id"]: answer(r) for r in seed} for seed in pred[model]]
        correct = sum(all(seed[r["record_id"]] == answer(r) for r in rows) for seed in runs)
        unit = "both messages" if len(rows) == 2 else "whole message"
        lines.append(f"\n{model}    {correct}/{len(runs)} correct ({unit})")
        for r in rows:
            counts = Counter(seed[r["record_id"]] for seed in runs)
            lines.extend(f"  {r['record_id']}  {n}/{len(runs)}  {ans}" for ans, n in counts.most_common())
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record_id", nargs="?", default="r2-test-c0001")
    args = parser.parse_args()
    try:
        result = replay(args.record_id)
    except ValueError as error:
        parser.error(str(error))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
