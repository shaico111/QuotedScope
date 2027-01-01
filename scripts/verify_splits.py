"""Check the published QuotedScope PR #5 data and post-hoc RQ2 sensitivities.

From the repository root run:
    python -m scripts.verify_splits
    python -m scripts.verify_splits --sources

The default path needs only NumPy. Optional --sources loads the repository's
assignment builder (requires the project packages), recreating its random
draws with source IDs in place of raw texts. It never calls a model. Source
assignments are inferred, not independently authenticated historical logs.
No writes, downloads, model training, relabeling, or new inference.
"""
import argparse
import hashlib
import itertools
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results" / "run2"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(name):
    path = DATA / "run2" / (name + ".jsonl")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def group(r):
    return r.get("group_id") or r["record_id"]


def labels(r):
    return {x["label"]: x["state"] for x in r["intents"]}


def pairs(rs):
    idx = {r["record_id"]: r for r in rs}
    return [(idx[group(r)], r) for r in rs if r["record_id"].endswith((":S", ":CF"))]


def grams(r):
    s = re.sub(r"\s+", " ", r["message"].lower())
    return {s[i:i+5] for i in range(max(len(s)-4, 1))}


def overlap(a, b):
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def checked(name, manifest, key):
    path = DATA / "test1" / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == load(RESULTS / manifest)[key]
    return load(path)


def sensitivity(gold, saved):
    systems = ("att", "pipeline")
    pair_rows = pairs(gold["pairs"])
    assert len(pair_rows) == 47
    predicted = {k: [{r["record_id"]: None if r.get("invalid") else labels(r) for r in seed}
                     for seed in seeds] for k, seeds in saved["end_to_end"].items()}

    def accuracy(pair, arm):
        return np.mean([all(seed[r["record_id"]] == labels(r) for r in pair)
                        for m in systems for seed in predicted[m + " | " + arm]])

    cf = np.array([accuracy(p, "CF") for p in pair_rows])
    s = np.array([accuracy(p, "S") for p in pair_rows])
    k = np.array([len(labels(a)) for a, _ in pair_rows])
    heterogeneous = np.array([all(len(set(labels(r).values())) >= 2 for r in pair)
                              for pair in pair_rows])
    print("RQ2. All = prespecified. Remaining rows are post hoc (no multiplicity correction).")
    for name, keep in [("All", k > 0), ("Single intent", k == 1),
                       ("Two intents", k == 2), ("Three intents", k == 3),
                       ("At least two intents", k >= 2),
                       ("Different states in each half", heterogeneous)]:
        d = (cf-s)[keep]
        indices = np.random.default_rng(13).integers(0, len(d), (10000, len(d)))
        lo, hi = np.percentile(d[indices].mean(axis=1), [2.5, 97.5])
        print(f"{name:31} n={len(d):2} CF={cf[keep].mean():.4f} S={s[keep].mean():.4f} "
              f"delta={d.mean():+.4f} 95% [{lo:+.4f}, {hi:+.4f}]")
    print("Single-intent share of pooled gain", (cf-s)[k == 1].sum() / (cf-s).sum())


def reconstruct(base, used, test_rows):
    import pandas as pd
    from sklearn.model_selection import KFold
    sys.path.insert(0, str(ROOT))
    from scripts.qs import pipeline_v2 as v2
    from scripts.qs.labels_v2 import TYPE_OF

    def sources(split):
        df = pd.read_csv(ROOT / "data/manifests/sources.csv")
        df = df[df.generation_eligible & (df.official_split == split) & df.label.isin(TYPE_OF)].copy()
        if split == "test":
            df["pool"] = df.test_family
        df["text"] = df.source_id
        return df.reset_index(drop=True)

    train = sources("train")
    specs = [s for i, (pool, n, npair, nfam) in enumerate(
             [("train", 305, 0, 207), ("dev_tune", 48, 0, 0), ("dev_eval", 36, 14, 0)])
             for s in v2.build_specs(pool, n, 31 + i, train, n_pairs=npair, families=nfam)]
    test = sources("test")
    reserve = test[test.pool == "reserve"].index
    for i, kind in enumerate(("standard", "contrast")):
        pool = test[(test.pool == kind) | (test.index.isin(reserve[i::2]))].assign(pool="test")
        specs += v2.build_specs("test", 120 if not i else 0, 77+i, pool, n_pairs=65*i, spread=True)
    spec = {s["spec_id"]: s for s in specs}
    for r in rows("families"):
        s = spec[r["spec"]["spec_id"]]
        assert labels(s) == {x["label"]: x["state"] for x in r["base"]["expected"]}
        if "CF" in r:
            assert s["target"]["label"] == r["spec"]["target"]["label"]
    print("Reconstructed base labels match all 368 assignments in families.jsonl")
    for r in test_rows:
        s = spec[group(r)]
        expected = labels(s)
        if r["role"] == "contrast_b":
            expected[s["target"]["label"]] = s["target"]["new"]
        if labels(r) != expected:
            print("Assigned and final labels differ", r["record_id"], expected, labels(r))
    source_ids, by_source = defaultdict(set), defaultdict(set)
    for r in used + test_rows:
        s = spec[group(r)]
        for x in s["intents"]:
            source_ids[s["pool"]].add(x["source_id"])
            by_source[x["source_id"]].add(group(r))
    assert all(a.isdisjoint(b) for a, b in itertools.combinations(source_ids.values(), 2))
    print("No reconstructed source ID shared across train, tune, dev_eval, test")
    folds = {}
    for k, (_, val) in enumerate(KFold(5, shuffle=True, random_state=13).split(base)):
        folds.update({base[i]["record_id"]: k for i in val})
    shared = {sid: groups for sid, groups in by_source.items()
              if len({folds[g] for g in groups if g in folds}) > 1}
    print("Source IDs in multiple training CV folds", len(shared),
          "affected families", len(set().union(*shared.values())))
    print("Shared test sources", {s: sorted(gs) for s, gs in by_source.items()
                                  if s.startswith("te-") and len(gs) > 1})


def main():
    if not __debug__:
        raise SystemExit("Run without -O so every assertion is checked.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", action="store_true")
    options = parser.parse_args()
    gold = checked("messages_and_answers.json", "test_answers_manifest.json", "sha256_gold")
    saved = checked("predictions.json", "test_results.json", "sha256_predictions")
    base = rows("train_main")
    arms = {name: pairs(rows("arm_" + name)) for name in ("S", "CF")}
    assert all(len(ps) == 173 for ps in arms.values())
    assert {group(a) for a, b in arms["S"]} == {group(a) for a, b in arms["CF"]}
    for name, pair_list in [*arms.items(), ("dev", pairs(rows("dev_eval"))),
                            ("test", pairs(gold["pairs"]))]:
        for a, b in pair_list:
            x, y = labels(a), labels(b)
            assert x.keys() == y.keys()
            changes = [k for k in x if x[k] != y[k]]
            assert len(changes) == int(name != "S")
            if name in ("dev", "test"):
                assert changes == [a["changed_label"]] == [b["changed_label"]]
        print(name, len(pair_list), "pairs. Median within-family char 5-gram Jaccard",
              round(statistics.median(overlap(grams(a), grams(b)) for a, b in pair_list), 4))
    train = base + [b for ps in arms.values() for a, b in ps]
    splits = [train, rows("dev_tune"), rows("dev_eval"), gold["standard"], gold["pairs"], gold["human"]]
    all_rows = list(itertools.chain.from_iterable(splits))
    assert len({r["record_id"] for r in all_rows}) == len(all_rows) == 944
    assert len({" ".join(re.findall(r"\w+", r["message"].lower())) for r in all_rows}) == len(all_rows)
    assert all({group(r) for r in a}.isdisjoint(group(r) for r in b)
               for a, b in itertools.combinations(splits, 2))
    print("All 944 normalized messages unique. Disjoint families", len({group(r) for r in all_rows}))
    for name, rs in [("base", base), ("all training", train),
                     *((arm, base+[b for a,b in ps]) for arm, ps in arms.items())]:
        solo = [r for r in rs if len(labels(r)) == 1]
        assert not any(set(labels(r).values()) & {"FULFILLED", "REFUSED_CLOSED"} for r in solo)
        print(name, len(rs), "single-intent messages", len(solo),
              Counter(s for r in rs for s in labels(r).values()))
    used = train + rows("dev_tune") + rows("dev_eval")
    test_rows = gold["standard"] + gold["pairs"]
    old = [(r["record_id"], grams(r)) for r in used]
    new = [(r["record_id"], grams(r)) for r in test_rows + gold["human"]]
    print("Maximum train/dev to scored-test Jaccard", max((overlap(x,y),i,j) for i,x in old for j,y in new))
    cue = re.compile("further|accept|leave (it|that|this)|worth arguing|live with|made my peace|stopped asking|look at it again", re.I)
    for name, rs in [("train CF", base+[b for a,b in arms["CF"]]), ("standard", gold["standard"]), ("authors", gold["human"])]:
        negatives = [r for r in rs if "REFUSED_CLOSED" not in labels(r).values()]
        print(name, "GIVE_UP matches without REFUSED_CLOSED",
              sum(bool(cue.search(r["message"])) for r in negatives), "/", len(negatives))
    sensitivity(gold, saved)
    if options.sources:
        reconstruct(base, used, test_rows)


if __name__ == "__main__":
    main()
