"""Score the published test again, from the saved predictions (data/processed/test1/). No model or internet is needed.

    python -m scripts.run2_test

Checks that the answers and predictions are the locked files, computes the main results of notebook 20 with the same scoring code, and
stops if a number differs from results/run2/test_results.json. It writes nothing.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.qs import score_v2 as S

ROOT = Path(__file__).resolve().parents[1]
PUBLIC, RESULTS = ROOT / "data" / "processed" / "test1", ROOT / "results" / "run2"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def of(gold: list[dict], rows: list[dict]) -> list[dict]:
    ids = {r["record_id"] for r in gold}
    return [r for r in rows if r["record_id"] in ids]


def load() -> tuple[dict, dict]:
    """The answers and the predictions, after checking their fingerprints."""
    files = PUBLIC / "messages_and_answers.json", PUBLIC / "predictions.json"
    locked = read(RESULTS / "test_answers_manifest.json")["sha256_gold"], read(RESULTS / "test_results.json")["sha256_predictions"]
    for path, sha in zip(files, locked):
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise SystemExit(f"{path.name} is not the locked file")
    return read(files[0]), read(files[1])


def score(gold: dict, predictions: dict) -> dict:
    """The tables, the two primary comparisons and the messages written by us, in the shape of test_results.json."""
    measures = {"tuple F1": (gold["standard"], S.f1_units), "whole message": (gold["standard"], S.message_units),
                "changed matter right": (gold["pairs"], S.changed_units),
                "both messages right": (gold["pairs"], lambda g, r: S.pair_units(g, r)[:2])}
    end = predictions["end_to_end"]

    def units(preds, system, measure):
        rows, f = measures[measure]
        return [f(rows, of(rows, seed)) for seed in preds[system]]

    def table(preds):
        out = []
        for name in preds:
            row = dict(zip(("system", "arm"), name.split(" | ")))
            for m in measures:
                v = [S.ratio(u) for u in units(preds, name, m)]
                row[m], row[m + " sd"] = float(np.mean(v)), float(np.std(v, ddof=1)) if len(v) > 1 else None
            out.append(row)
        return out

    def difference(a, b, measure):
        return S.difference([units(end, s, measure) for s in a], [units(end, s, measure) for s in b])

    human, own = gold["human"], []
    for name, seeds in end.items():
        own.append({**dict(zip(("system", "arm"), name.split(" | "))),
                    "tuple F1": float(np.mean([S.ratio(S.f1_units(human, of(human, r))) for r in seeds])),
                    "whole message": float(np.mean([S.ratio(S.message_units(human, of(human, r))) for r in seeds]))})
    return {"primary": {
                "RQ1: att - pipeline, tuple F1, standard messages": difference(["att | S", "att | CF"], ["pipeline | S", "pipeline | CF"], "tuple F1"),
                "RQ2: CF - S, both messages right, pairs": difference(["att | CF", "pipeline | CF"], ["att | S", "pipeline | S"], "both messages right")},
            "tables": {"end to end": table(end), "true topics given": table(predictions["topics_given"])}, "human_written": own}


def differences(new, old, where: str = "") -> list[str]:
    """Where two results differ. The saved file has four decimals."""
    if isinstance(new, dict) and isinstance(old, dict) and new.keys() == old.keys():
        return [d for k in new for d in differences(new[k], old[k], f"{where}/{k}")]
    if isinstance(new, list) and isinstance(old, list) and len(new) == len(old):
        return [d for n, (a, b) in enumerate(zip(new, old)) for d in differences(a, b, f"{where}/{n}")]
    if isinstance(new, float) and isinstance(old, (int, float)):
        return [] if round(new, 4) == old else [f"{where}: {new} instead of {old}"]
    return [] if new == old else [f"{where}: {new} instead of {old}"]


def main() -> None:
    result, saved = score(*load()), read(RESULTS / "test_results.json")
    print(f"{'system':<18}{'arm':<5}{'tuple F1':>9}{'message':>9}{'pair':>7}{'written by us':>15}")
    for r, own in zip(result["tables"]["end to end"], result["human_written"]):
        print(f"{r['system']:<18}{r['arm']:<5}{r['tuple F1']:>9.3f}{r['whole message']:>9.3f}{r['both messages right']:>7.3f}{own['tuple F1']:>15.3f}")
    for name, d in result["primary"].items():
        print(f"{name} | {d['difference']:+.3f} [{d['low']:+.3f}, {d['high']:+.3f}]")
    wrong = [d for k in result for d in differences(result[k], saved[k], k)]
    if wrong:
        raise SystemExit("different from results/run2/test_results.json:\n" + "\n".join(wrong))
    print("same as results/run2/test_results.json")


if __name__ == "__main__":
    main()
