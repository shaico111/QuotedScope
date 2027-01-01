"""Independently check frozen Run 2 scores offline, with Python 3.10+ and NumPy.

Run python -m scripts.verify_release from the repository root.
Add --supplement to emit the reproducible Markdown appendix on stdout.
Only public predictions, answers, thresholds and scores are read. No training,
model calls, writes, or imports of the original scoring implementation.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GOLD_HASH = "1c61d2b7de3eb3826e779747135a0dce8ad79f57f6098944ca4396728d85ef8a"
PRED_HASH = "63125b39e8e4b4ed01071b3797eece3dc5768069302dfea9029ccf8db47c79f5"
# Reference from PR 5, with LF line endings, for every recorded threshold and weight ID.
MODELS_HASH = "5e8329f3314ffd1e5cdfb6df2587d8f6fe77069fa44d43a1b5b6d57a9098e382"
# Post-hoc fingerprint of the ordered gold IDs and every anonymous topic array in PR 5.
ORDERED_TOPICS_HASH = "ad42f4e7ba5046de31a99bdd4df374c9773276fef379b6171fd71f15c90e7ef1"
SEEDS = (13, 21, 42, 87, 100)
LABELS = ("activate_my_card change_pin cancel_transfer request_refund terminate_account "
          "edit_personal_details declined_card_payment transaction_charged_twice "
          "wrong_amount_of_cash_received exchange_rate top_up_limits country_support").split()
ATT = ["att | S", "att | CF"]
PIPE = ["pipeline | S", "pipeline | CF"]
CF = [ATT[1], PIPE[1]]
S = [ATT[0], PIPE[0]]


dimensions = {"ACTIVE": (1, 0, 0), "DEFERRED": (1, 1, 0), "FULFILLED": (1, -1, 1),
              "CONTESTED": (1, 0, -1), "REFUSED_CLOSED": (1, -1, -1),
              "UNWANTED": (-1, 0, 0), "REVERSAL": (-1, 0, 1)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path, fingerprint=None):
    data = path.read_bytes()
    if fingerprint:
        require(hashlib.sha256(data).hexdigest() == fingerprint, f"Hash mismatch in {path}")
    return json.loads(data)


def ratios(values):
    totals = np.asarray(values, float).sum(axis=-2)
    return totals[..., 0] / totals[..., 1]


def delta(units, left, right, keep=None, seed=13, count=10000):
    """Paired percentile bootstrap. Input arrays are runs by records by 2."""
    if keep is None:
        keep = np.arange(units[left[0]].shape[1])
    draw = np.random.default_rng(seed).choice(keep, (count, len(keep)), replace=True)

    def estimate(systems):
        vectors = []
        for name in systems:
            unit = units[name].mean(axis=0)
            point = ratios(unit[keep])
            draws = [ratios(unit[draw[i:i + 2000]]) for i in range(0, count, 2000)]
            vectors.append(np.concatenate(([point], *draws)))
        return np.mean(vectors, axis=0)

    x = estimate(left) - estimate(right)
    return (float(x[0]), *np.percentile(x[1:], [2.5, 97.5]).tolist())


def difference(units, left, right):
    point, lo, hi = delta(units, left, right)
    return {"difference": point, "low": lo, "high": hi, "units": len(units[left[0]][0]),
            "conclusive": bool(lo > 0 or hi < 0)}


def identity(name):
    system, arm = name.split(" | ")
    return {"system": system, "arm": arm}


def two_arms(model):
    return [model + " | " + arm for arm in ("S", "CF")]


comparisons = {
    "att - pipeline": (ATT, PIPE),
    "CF - S (att, pipeline)": (CF, S),
    "CF - S (att)": (ATT[1:], ATT[:1]),
    "CF - S (pipeline)": (PIPE[1:], PIPE[:1]),
    "att - reg": (ATT, two_arms("reg")),
    "att - words x topic": (ATT, two_arms("words x topic")),
}
measures = ("tuple F1", "whole message", "changed matter right", "both messages right")


@dataclass
class Release:
    std: list
    pairs: list
    own: list
    truth: dict
    preds: dict
    topics: dict
    thresholds: dict


def labels(row):
    intents = row["intents"]
    if row.get("invalid"):
        require(not intents, "Invalid reply with nonempty intents")
        return None
    d = {v["label"]: v["state"] for v in intents}
    require(len(d) == len(intents), "Duplicate intent")
    require(all(k in LABELS and v in dimensions for k, v in d.items()), "Unknown label or state")
    return d


def index_gold(gold):
    std, pair_rows, own = [[r["record_id"] for r in gold[k]] for k in ("standard", "pairs", "human")]
    truth = {r["record_id"]: labels(r) for k in ("standard", "pairs", "human") for r in gold[k]}
    require((len(std), len(pair_rows), len(own)) == (101, 94, 24), "Unexpected split counts")
    require(len(truth) == 219 and None not in truth.values(), "Incomplete or duplicate test ID")
    groups = defaultdict(dict)
    for row in gold["pairs"]:
        group = groups[row["group_id"]]
        role = row["role"]
        require(role in ("contrast_a", "contrast_b") and role not in group, "Invalid pair role")
        group[role] = row["record_id"], row["changed_label"]
    pairs = []
    for group in groups.values():
        require(len(group) == 2, "Incomplete pair")
        (a, label), (b, other) = group["contrast_a"], group["contrast_b"]
        require(label == other and truth[a].keys() == truth[b].keys() and
                [k for k in truth[a] if truth[a][k] != truth[b][k]] == [label], "Invalid pair")
        pairs.append((a, b, label))
    return std, pairs, own, truth


def check_run(rows, truth, view, name):
    """Require a one-to-one, order-preserving match, including invalid responses."""
    context = f"{view} / {name}"
    ids = [r["record_id"] for r in rows]
    require(len(set(ids)) == len(ids), f"Duplicate ID in {context}")
    require(set(ids) == truth.keys(), f"Missing or unexpected ID in {context}")
    require(ids == list(truth), f"Wrong ID order in {context}")
    require(all(type(r["invalid"]) is bool for r in rows), f"Bad invalid flag in {context}")
    pred = {r["record_id"]: labels(r) for r in rows}
    if view == "topics_given":
        require(all(p is not None and p.keys() == truth[i].keys() for i, p in pred.items()),
                f"Gold topics do not match in {context}")
    return pred


def select(scores, threshold):
    top = sorted(zip(LABELS, scores, strict=True), key=lambda kv: -kv[1])[:3]
    return [label for label, score in top if score >= threshold]


def probability(x):
    return type(x) in (float, int) and 0 <= x <= 1


def check_topics(topics, thresholds, truth, end):
    for name, runs in topics.items():
        for j, ((scores, tau), tuple_tau) in enumerate(zip(runs, thresholds[name], strict=True)):
            context = f"{name} / seed {SEEDS[j]}"
            require(probability(tau) and probability(tuple_tau), f"Bad threshold in {context}")
            require(len(scores) == len(truth), f"Topic row count in {context}")
            for i, row in zip(truth, scores, strict=True):
                require(len(row) == len(LABELS) and all(map(probability, row)),
                        f"Bad topic vector in {context} / {i}")
                if name in end:
                    require(tau == tuple_tau, f"Inconsistent threshold in {context}")
                    require(select(row, tuple_tau) == list(end[name][j][i]),
                            f"Topic selection mismatch in {context} / {i}")
    # No keyed end-to-end predictions exist for att0. Check for drift in all
    # arrays, including rows that are outside the 101-message E3 calculation.
    blob = json.dumps([list(truth), topics], sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(blob).hexdigest() == ORDERED_TOPICS_HASH,
            "Ordered topic arrays differ from PR 5")


def prepare(gold, saved, models):
    std, pairs, own, truth = index_gold(gold)
    learned = {n: len(SEEDS) for m in ("att", "pipeline", "reg") for n in two_arms(m)}
    given = {**learned, **{n: 1 for m in ("words", "words x topic") for n in two_arms(m)}}
    llm = {f"{m} {p}-shot | -": 1 for m in ("haiku", "qwen") for p in ("zero", "few")}
    expected = {
        "end_to_end": {**given, **llm},
        "topics_given": given,
        "topics": {n: len(SEEDS) for m in ("att", "pipeline", "att0") for n in two_arms(m)},
    }
    require(saved.keys() == expected.keys(), "Missing or unexpected view")
    for view, counts in expected.items():
        require({n: len(r) for n, r in saved[view].items()} == counts,
                f"Unexpected systems or run counts in {view}")
    preds = {v: {n: [check_run(r, truth, v, n) for r in runs] for n, runs in saved[v].items()}
             for v in ("end_to_end", "topics_given")}
    thresholds = {n: [models[n.replace(" | ", "_") + "_" + str(seed)]["thresholds"]["tau"]
                      for seed in SEEDS] for n in saved["topics"]}
    check_topics(saved["topics"], thresholds, truth, preds["end_to_end"])
    return Release(std, pairs, own, truth, preds, saved["topics"], thresholds)


def read_model_manifest(path):
    """Check the recorded settings and identifiers, including those unused in scoring."""
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == MODELS_HASH,
            f"Model manifest differs from PR 5 in {path}")
    return json.loads(raw)["models"]


def read_release(root=ROOT):
    data, out = root / "data/processed/test1", root / "results/run2"
    results = load(out / "test_results.json")
    manifest = load(out / "test_answers_manifest.json")
    require(manifest["sha256_gold"] == GOLD_HASH, "Unexpected gold fingerprint")
    require(results["sha256_predictions"] == PRED_HASH, "Unexpected predictions fingerprint")
    gold = load(data / "messages_and_answers.json", GOLD_HASH)
    saved = load(data / "predictions.json", PRED_HASH)
    models = read_model_manifest(out / "final_models.json")
    return prepare(gold, saved, models), results


def f1_items(pred, records, truth):
    units = []
    for i in records:
        p, t = pred[i] or {}, truth[i]
        units.append([2 * len(p.items() & t.items()), len(p) + len(t)])
    return units


def topic_units(data, tuple_thresholds=False):
    """E3 uses the topic thresholds saved with the scores, even for lambda zero."""
    units = {}
    for name, runs in data.topics.items():
        arr = []
        for j, (scores, tau) in enumerate(runs):
            if tuple_thresholds:
                tau = data.thresholds[name][j]
            row = []
            for i, scores_i in zip(data.std, scores):
                selected = set(select(scores_i, tau))
                gold = data.truth[i].keys()
                row.append([2 * len(selected & gold), len(selected) + len(gold)])
            arr.append(row)
        units[name] = np.array(arr)
    return units


def recompute(data):
    std, pairs, own, truth, preds = data.std, data.pairs, data.own, data.truth, data.preds

    def metrics(t):
        return {
            "tuple F1": f1_items(t, std, truth),
            "whole message": [[t[i] == truth[i], 1] for i in std],
            "changed matter right": [[all((t[i] or {}).get(l) == truth[i][l] for i in (a, b)), 1]
                                     for a, b, l in pairs],
            "both messages right": [[t[a] == truth[a] and t[b] == truth[b], 1] for a, b, _ in pairs],
            "own F1": f1_items(t, own, truth),
            "own whole": [[t[i] == truth[i], 1] for i in own],
        }

    tables, secondary, human, values = {}, {}, [], {}
    for title, key in (("end to end", "end_to_end"), ("true topics given", "topics_given")):
        tables[title] = []
        values[key] = {measure: {} for measure in measures}
        for name, runs in preds[key].items():
            scores = [metrics(t) for t in runs]
            row = identity(name)
            for m in measures:
                items = np.asarray([s[m] for s in scores])
                values[key][m][name] = items
                v = ratios(items)
                row[m] = float(v.mean())
                row[m + " sd"] = float(v.std(ddof=1)) if len(v) > 1 else None
            tables[title].append(row)
            if key == "end_to_end":
                human.append({**identity(name),
                              "tuple F1": float(ratios([s["own F1"] for s in scores]).mean()),
                              "whole message": float(ratios([s["own whole"] for s in scores]).mean())})
        secondary[title] = {title2: {m: difference(values[key][m], a, b) for m in measures}
                            for title2, (a, b) in comparisons.items()}

    primary = {
        "RQ1: att - pipeline, tuple F1, standard messages":
            secondary["end to end"]["att - pipeline"]["tuple F1"],
        "RQ2: CF - S, both messages right, pairs":
            secondary["end to end"]["CF - S (att, pipeline)"]["both messages right"],
    }

    e3_units = topic_units(data)
    e3_table = []
    for name, arr in e3_units.items():
        row = identity(name)
        row["system"] = {"att0": "att, lambda 0", "pipeline": "detector of the pipeline"}.get(
            row["system"], row["system"])
        row["topic F1"] = float(ratios(arr).mean())
        e3_table.append(row)
    e3 = {"table": e3_table, "att - att with lambda 0": difference(e3_units, ATT, two_arms("att0"))}

    # The six-intent secondary view keeps pairs whose changed intent is an action.
    actions = set(LABELS[:6])

    def cut(t):
        return {(k, v) for k, v in t.items() if k in actions}

    ap, af = {}, {}
    end = preds["end_to_end"]
    for name in CF + S:
        af[name] = np.array([[[2 * len(cut(t[i]) & cut(truth[i])), len(cut(t[i])) + len(cut(truth[i]))]
                              for i in std] for t in end[name]])
        ap[name] = np.array([[[all(cut(t[i]) == cut(truth[i]) for i in (a, b)), 1]
                              for a, b, label in pairs if label in actions] for t in end[name]])
    six = {"att - pipeline, tuple F1": difference(af, ATT, PIPE),
           "CF - S, both messages right": difference(ap, CF, S)}

    def breakdown(t):
        tp, actual, predicted, correct, total = (Counter() for _ in range(5))
        errors = dict.fromkeys(("missed intent", "extra intent", "wrong polarity",
                                "wrong time", "wrong completion"), 0)
        for i in std:
            gt, pt = truth[i], t[i] or {}
            actual.update(gt.values())
            predicted.update(pt.values())
            tp.update(v for l, v in gt.items() & pt.items())
            total[len(gt)] += 1
            correct[len(gt)] += t[i] == gt
            errors["missed intent"] += len(gt.keys() - pt.keys())
            errors["extra intent"] += len(pt.keys() - gt.keys())
            for l in gt.keys() & pt.keys():
                for k, x, y in zip(("wrong polarity", "wrong time", "wrong completion"),
                                   dimensions[gt[l]], dimensions[pt[l]]):
                    errors[k] += int(x != y)
        total_count = sum(actual.values()) + sum(predicted.values())
        f1 = {s: 2 * tp[s] / (actual[s] + predicted[s]) for s in dimensions}
        return {"topic F1": 1 - (errors["missed intent"] + errors["extra intent"]) / total_count,
                "macro over states": sum(f1.values()) / len(f1),
                **{f"k={k}": correct[k] / total[k] for k in total},
                **{s: round(v, 4) for s, v in f1.items()}, **errors}

    details = []
    for name, runs in end.items():
        rows = [breakdown(t) for t in runs]
        details.append({**identity(name), **{k: float(np.mean([r[k] for r in rows])) for k in rows[0]}})

    transitions = [" / ".join(sorted((truth[a][l], truth[b][l]))) for a, b, l in pairs]
    transition_rows = []
    for label, count in Counter(transitions).most_common():
        subset = [idx for idx, transition in enumerate(transitions) if label == transition]
        row = {"changed from / to": label, "pairs": count}
        for name in ATT + PIPE + ["haiku zero-shot | -"]:
            system = name.replace(" | -", "").replace(" | ", " ")
            x = values["end_to_end"]["both messages right"][name][:, subset, :]
            row[system] = float(ratios(x).mean())
        transition_rows.append(row)
    invalid = {name.split(" | ")[0]: sum(v is None for v in runs[0].values())
               for name, runs in end.items() if name.endswith(" | -")}

    recomputed = {
        "note": "the one-time test, by results/run2/LOCK.md",
        "messages": {"standard": len(std), "pairs": len(pairs), "human_written": len(own)},
        "sha256_predictions": PRED_HASH,
        "primary": primary, "tables": tables, "secondary": secondary,
        "six_action_intents": six, "detail": details, "pairs_by_change": transition_rows,
        "E3": e3, "human_written": human, "invalid_llm_answers": invalid,
    }
    return recomputed, values["end_to_end"]["both messages right"], ap


def compare(recomputed, results):
    """Check types, nulls and schema, allowing four-decimal rounding for real scores."""
    checks = 0
    errors = []

    def inspect(new, old, path=""):
        nonlocal checks
        if isinstance(new, dict):
            require(isinstance(old, dict) and new.keys() == old.keys(), f"Different fields at {path}")
            for k in new:
                inspect(new[k], old[k], path + "/" + k)
        elif isinstance(new, list):
            require(isinstance(old, list) and len(old) == len(new), f"Different lengths at {path}")
            for i, (a, b) in enumerate(zip(new, old)):
                inspect(a, b, f"{path}/{i}")
        else:
            if isinstance(new, float):
                match = type(old) in (int, float) and round(float(new), 4) == old
            else:
                match = type(new) is type(old) and new == old
            checks += 1
            if not match:
                errors.append((path, new, old))

    inspect(recomputed, results)
    require(not errors, f"{len(errors)} mismatches in test_results.json. First errors {errors[:3]}")
    return checks


NEXT_STEP = {"ACTIVE": "act", "DEFERRED": "schedule", "FULFILLED": None, "CONTESTED": "review again",
             "REFUSED_CLOSED": None, "UNWANTED": "do not do", "REVERSAL": "undo"}


def next_steps(labels):
    return {(k, NEXT_STEP[v]) for k, v in labels.items() if NEXT_STEP[v]}


def supplementary(data, pair_units, action_units):
    """Render post-hoc checks separately from the frozen score file."""
    end, given = data.preds["end_to_end"], data.preds["topics_given"]
    truth, pairs = data.truth, data.pairs
    lines = []
    add = lines.append

    def table(*headings):
        add("")
        add("| " + " | ".join(headings) + " |")
        add("|" + "---|" * len(headings))

    def system(name):
        return name.replace(" | -", "").replace(" | ", " ")

    add("# Run 2 supplementary checks\n")
    add("Reproduce with `python -m scripts.verify_release --supplement`. All calculations use the frozen predictions. "
        "The extra analyses were made after scoring. They leave the two primary tests unchanged.\n")
    add("Intervals use 10,000 paired percentile bootstrap draws with seed 13, resampling messages "
        "or intact pairs. They hold training runs and authors fixed. The exploratory comparisons "
        "have no adjustment for multiple testing.\n")
    add("## Both messages correct\n")
    add("Each arm averages five runs per architecture and gives att and pipeline equal weight. "
        "The planned six-action view keeps action edits and scores only the six action labels. "
        "All other rows score the complete messages. Mixed means each message in the pair "
        "contains at least two distinct states. UNWANTED can occur in either message.")
    table("View", "Pairs", "S", "CF", "CF − S", "95% interval")
    mixed = {j for j, (a, b, _) in enumerate(pairs)
             if all(len(set(truth[i].values())) > 1 for i in (a, b))}
    actions = {j for j, (_, _, k) in enumerate(pairs) if k in LABELS[:6]}
    unwanted = {j for j, (a, b, _) in enumerate(pairs)
                if any("UNWANTED" in truth[i].values() for i in (a, b))}
    single = {j for j, (a, _, _) in enumerate(pairs) if len(truth[a]) == 1}
    all_pairs = set(range(len(pairs)))
    for label, units, subset in [
        ("Primary", pair_units, all_pairs),
        ("Planned six actions", action_units, range(len(actions))),
        ("Exploratory single topic", pair_units, single),
        ("Exploratory multiple topics", pair_units, all_pairs - single),
        ("Exploratory mixed states", pair_units, mixed),
        ("Exploratory with UNWANTED", pair_units, unwanted),
        ("Exploratory without UNWANTED", pair_units, all_pairs - unwanted),
    ]:
        keep = sorted(subset)
        s, cf = [np.mean([units[n][:, keep, 0] for n in arm]) for arm in (S, CF)]
        d, lo, hi = delta(units, CF, S, keep)
        if abs(lo) < 1e-12:
            lo = 0.
        add(f"| {label} | {len(keep)} | {s:.6f} | {cf:.6f} | {d:+.6f} | [{lo:.6f}, {hi:.6f}] |")
    sizes = Counter(len(truth[a]) for a, _, _ in pairs)
    add(f"\nThere are {sizes[1]} one-topic, {sizes[2]} two-topic and {sizes[3]} three-topic pairs. "
        f"Only {len(actions & mixed)} pairs occur in both the action and mixed subsets. "
        "The action interval reaches zero. The subgroup intervals alone cannot establish "
        "a difference between subgroups.\n")
    # Count correct pair decisions once per architecture and seed. Divide only
    # after summing the paired differences to weight each message pair equally.
    s_counts, cf_counts = [sum(pair_units[n][:, :, 0] for n in arm) for arm in (S, CF)]
    gains = cf_counts - s_counts
    single_gain = gains[:, sorted(single)].sum()
    total_gain = gains.sum()
    add(f"The {len(single)} single-topic pairs account for {single_gain} of {total_gain} net extra "
        f"correct pair decisions ({single_gain/total_gain:.1%}) across both architectures and five seeds. "
        "This is an arithmetic breakdown of the observed gain. Each pair is counted ten times. "
        "The interval for the multiple-topic subset includes zero.\n")
    add("### RQ2 by matched training seed\n")
    add("Each row averages att and pipeline on the same 47 pairs. These point estimates share test "
        "examples. They cannot be treated as five independent test sets.")
    table("Seed", "S", "CF", "CF − S")
    seed_effects = []
    for seed, s_row, cf_row in zip(SEEDS, s_counts, cf_counts, strict=True):
        s, cf = s_row.mean() / len(S), cf_row.mean() / len(CF)
        seed_effects.append(cf - s)
        add(f"| {seed} | {s:.6f} | {cf:.6f} | {cf-s:+.6f} |")
    require(np.isclose(np.mean(seed_effects), total_gain / (len(SEEDS) * len(CF) * len(pairs))),
            "Per-seed and pooled effects disagree")
    add(f"\nThe mean of the five differences is {np.mean(seed_effects):+.6f}.\n")
    add("## E3 and the decision threshold\n")
    different = sum(tau != other for name in two_arms("att0")
                    for (_, tau), other in zip(data.topics[name], data.thresholds[name]))
    add(f"The lambda-zero topic and tuple thresholds differ in {different} of 10 runs. "
        "The first row uses saved E3 thresholds. The second uses the tuple thresholds "
        "from final_models.json on the same 101 standard messages.")
    table("Topic F1, att minus lambda zero", "Difference", "95% interval")
    for label, use_tuple in [("Recorded E3", False), ("Sensitivity", True)]:
        d, lo, hi = delta(topic_units(data, use_tuple), ATT, two_arms("att0"))
        add(f"| {label} | {d:+.9f} | [{lo:.9f}, {hi:.9f}] |")
    add("\nThe recorded upper bound rounds to zero at four decimals. The sensitivity interval "
        "includes zero. These data give little support for a stable advantage.\n")
    add("## Qwen and the three-topic limit\n")
    add("Counts cover all 219 messages. F1 uses the 101 standard messages. The hypothetical "
        "strict rule treats a decoded list longer than three as an invalid, empty prediction. "
        "It cannot reconstruct the original raw replies.")
    table("Prompt", "Over three", "Recorded invalid", "Strict invalid", "Recorded tuple F1", "Strict tuple F1")
    for name in ("qwen zero-shot | -", "qwen few-shot | -"):
        pred = end[name][0]
        excess = {i for i, p in pred.items() if len(p or {}) > 3}
        strict = {i: None if i in excess else p for i, p in pred.items()}
        invalid = sum(p is None for p in pred.values())
        a, b = [ratios(f1_items(p, data.std, truth)) for p in (pred, strict)]
        add(f"| {system(name)} | {len(excess)} | {invalid} | {invalid+len(excess)} | {a:.6f} | {b:.6f} |")

    add("\n## E5 topic omissions\n")
    targets = [(i, k) for i in data.std for k, state in truth[i].items() if state in ("UNWANTED", "REVERSAL")]
    add(f"The {len(targets)} standard UNWANTED or REVERSAL mentions each contribute five predictions. "
        "Only an absent topic counts as a miss here. A wrong state on a detected topic is a separate error.")
    table("System", "Missed / predictions")
    for name in two_arms("reg") + ATT + PIPE:
        missed = sum(k not in run[i] for run in end[name] for i, k in targets)
        add(f"| {system(name)} | {missed}/{len(targets)*len(end[name])} |")

    add("\n## Next steps and false activations\n")
    add("Exact accuracy compares sets of topic and next-step pairs. FULFILLED and REFUSED_CLOSED "
        "require no step. An invalid answer is wrong. False activation counts nonempty outputs "
        "on empty gold messages. Each of the five standard and two author-written empty messages "
        "appears once per run, so the repeated predictions are dependent.")
    table("System", "Standard accuracy", "Standard false", "Author accuracy", "Author false")
    for name, runs in end.items():
        cells = []
        for ids in (data.std, data.own):
            correct = [r[i] is not None and next_steps(r[i]) == next_steps(truth[i]) for r in runs for i in ids]
            false = [bool(r[i]) for r in runs for i in ids if not truth[i]]
            cells.extend([f"{np.mean(correct):.4f}", f"{sum(false)}/{len(false)}"])
        add(f"| {system(name)} | " + " | ".join(cells) + " |")

    add("\n## State errors with gold topics supplied\n")
    add("The denominator includes every true topic once per run. A single wrong state "
        "can affect more than one dimension.")
    table("Split", "System", "Polarity accuracy", "Time accuracy", "Completion accuracy")
    for label, ids in [("Standard", data.std), ("Authors", data.own)]:
        for name in CF + ["reg | CF"]:
            correct = [[x == y for x, y in zip(dimensions[v], dimensions[t[i][k]])]
                       for t in given[name] for i in ids for k, v in truth[i].items()]
            a, b, c = np.mean(correct, axis=0)
            add(f"| {label} | {system(name)} | {a:.4f} | {b:.4f} | {c:.4f} |")
    add("")
    for label, view in [("With gold topics", given), ("With matching end-to-end topics", end)]:
        errors = [r[i][k] for r in view["att | CF"] for i in data.own
                  for k, v in truth[i].items() if k in r[i] and r[i][k] != v]
        add(f"{label}, att CF predicts ACTIVE in {errors.count('ACTIVE')}/{len(errors)} "
            "wrong state decisions on the 24 author messages across five runs.\n")

    add("## Exploratory comparison on 24 author-written messages\n")
    add("The same message indices are sampled for both systems. F1 is computed per run and then averaged. "
        "These messages come from the project authors. The intervals describe this small sample "
        "and do not measure performance on customer traffic.")
    ix = np.random.default_rng(13).integers(0, len(data.own), (10000, len(data.own)))

    def author_scores(name):
        v = np.asarray([f1_items(t, data.own, truth) for t in end[name]])
        return float(ratios(v).mean()), np.mean([ratios(run[ix]) for run in v], axis=0)

    haiku, h = author_scores("haiku zero-shot | -")
    att, a = author_scores("att | CF")
    table("System or comparison", "Tuple F1 or difference", "95% interval")
    for label, point, draws in (("Haiku zero-shot", haiku, h), ("att CF", att, a),
                                ("Haiku zero-shot minus att CF", haiku - att, h - a)):
        lo, hi = np.percentile(draws, [2.5, 97.5])
        add(f"| {label} | {point:.6f} | [{lo:.6f}, {hi:.6f}] |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplement", action="store_true", help="write the Markdown appendix to stdout")
    args = parser.parse_args()
    try:
        data, published = read_release()
        computed, pair_units, action_units = recompute(data)
        count = compare(computed, published)
        require(count == 924, f"Unexpected scalar count {count}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Verification failed. {exc}\n")
    print(f"Verified the recorded model manifest and {count} scalar fields including flags, metadata and nulls at published precision.\n"
          "Checked 219 IDs in every run, all 30 topic arrays and 4,380 keyed topic selections.\n"
          "The archive cannot establish how many private test runs occurred or independently "
          "identify anonymous rows in the original inference process.",
          file=sys.stderr if args.supplement else sys.stdout)
    if args.supplement:
        sys.stdout.buffer.write(supplementary(data, pair_units, action_units).encode("utf-8"))


if __name__ == "__main__":
    main()
