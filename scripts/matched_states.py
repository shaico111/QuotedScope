"""Recompute the matched-label follow-up from its saved predictions (CPU, no model files).

    python -m scripts.matched_states

Does the gain from state edits (CF) over rewordings (S) remain when both training sets have the same number of
examples of every intent and state? Development data only: 12 pairs, looked at after the test.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA, ARCHIVE = ROOT / "data/processed/run2", ROOT / "results/supplementary/matched_states.json"
KINDS, ARMS, SEEDS = ("att", "pipeline"), ("S", "CF"), (13, 21, 42, 87, 100)


def read(name):
    return [json.loads(line) for line in (DATA / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]


def states(row):
    return {x["label"]: x["state"] for x in row["intents"]}


def training_counts(families):
    """(intent, state) counts of each arm: the base messages plus one variant for every kept family."""
    base, keep = read("train_main"), set(families)
    out = {}
    for arm in ARMS:
        extra = [r for r in read(f"arm_{arm}") if r["record_id"].endswith(":" + arm) and r["group_id"] in keep]
        assert len(extra) == len(keep), arm
        out[arm] = Counter(item for r in base + extra for item in states(r).items())
    return out


def pair_scores(predictions, dev):
    """For every pair, 1 when both messages are completely right."""
    pairs = defaultdict(list)
    for r in dev:
        if r["role"] != "standard":
            pairs[r["group_id"]].append(r)
    return np.array([all(predictions[r["record_id"]] == states(r) for r in pairs[g]) for g in sorted(pairs)], float)


def compare(runs, dev, draws=20000):
    """Pair accuracy per system, and CF minus S with a paired bootstrap over the pairs."""
    score = {(k, a): np.mean([pair_scores(runs[f"{k}_{a}_{s}"]["predictions"], dev) for s in SEEDS], 0) for k in KINDS for a in ARMS}
    gain = {k: score[k, "CF"] - score[k, "S"] for k in KINDS}
    gain["average"] = (gain["att"] + gain["pipeline"]) / 2
    n = len(gain["average"])
    pick = np.random.default_rng(0).integers(0, n, (draws, n))
    interval = {k: tuple(np.quantile(d[pick].mean(1), (.025, .975))) for k, d in gain.items()}
    return score, gain, interval


def main():
    saved, dev = json.loads(ARCHIVE.read_text(encoding="utf-8")), read("dev_eval")
    counts = training_counts(saved["families"])
    print("same intent and state counts in both arms:", counts["S"] == counts["CF"])
    for name in ("original", "matched"):
        score, gain, interval = compare(saved[name], dev)
        print(f"\n{name}: both messages of a pair right, {len(gain['average'])} development pairs, mean of {len(SEEDS)} seeds")
        for k in KINDS:
            print(f"  {k:9} S {100 * score[k, 'S'].mean():.1f}%   CF {100 * score[k, 'CF'].mean():.1f}%")
        for k, d in gain.items():
            low, high = interval[k]
            print(f"  CF - S {k:9} {100 * d.mean():+.1f} points [{100 * low:.1f}, {100 * high:.1f}]   "
                  f"pairs up {(d > 0).sum()}, down {(d < 0).sum()}, same {(d == 0).sum()}")


if __name__ == "__main__":
    main()
