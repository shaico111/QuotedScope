"""Scoring for the new labels (docs/post_midterm/04_models_and_experiments.md, "Metrics" and "Statistics").

Gold records: {"record_id", "message", "intents": [{"label", "state"}], "group_id", "role", "changed_label"}; a contrast
pair has one "contrast_a" and one "contrast_b" record with the same group_id. Predictions: {"record_id", "intents":
[{"label", "state"}], "invalid"}, one row per record. A missing or invalid row counts as finding nothing and as a wrong
message. The midterm scorer, scripts/evaluate.py, is kept unchanged for run1.
"""
from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np

from scripts.qs.labels_v2 import STATES, TYPE_OF

DIMENSIONS = ("polarity", "time", "completion")
# What the bank does next: a fixed lookup, not a model output.
NEXT_STEP = {"ACTIVE": "act", "DEFERRED": "schedule", "FULFILLED": None, "CONTESTED": "review again",
             "REFUSED_CLOSED": None, "UNWANTED": "do not do", "REVERSAL": "undo"}
ACTIONS = tuple(l for l, kind in TYPE_OF.items() if kind == "action")


def to_legacy(rows: list[dict]) -> list[dict]:
    """New states as the midterm's four, to compare with its 0.905: not wanted -> DECLINED, else by time. This merges
    CONTESTED into NOW, REFUSED_CLOSED into DONE and REVERSAL into DECLINED; the midterm had no such states."""
    def old(state: str) -> str:
        polarity, time, _ = STATES[state]
        return "DECLINED" if polarity == "not_want" else {"past": "DONE", "now": "NOW", "later": "LATER"}[time]
    return [{**r, "intents": [{**x, "state": old(x["state"])} for x in r["intents"]]} for r in rows]


def only(rows: list[dict], labels=ACTIONS) -> list[dict]:
    """The same rows with only these intents: the second view, for the six action intents. Apply to gold and predictions."""
    return [{**r, "intents": [x for x in r["intents"] if x["label"] in labels]} for r in rows]


def align(gold: list[dict], rows: list[dict]) -> list[dict | None]:
    """For each gold record its prediction, {label: state}, or None if missing or invalid."""
    by_id = {r["record_id"]: r for r in rows}
    ids = [r["record_id"] for r in gold]
    if len(by_id) != len(rows) or len(set(ids)) != len(ids):
        raise ValueError("a record appears twice")
    if set(by_id) - set(ids):
        raise ValueError("predictions for records that are not in the gold file")
    out = []
    for i in ids:
        r = by_id.get(i)
        if r is None or r.get("invalid"):
            out.append(None)
            continue
        found = {x["label"]: x["state"] for x in r["intents"]}
        if len(found) != len(r["intents"]):
            raise ValueError(f"{i}: an intent is predicted twice")
        out.append(found)
    return out


def _truth(r: dict) -> dict:
    return {x["label"]: x["state"] for x in r["intents"]}


def f1_units(gold: list[dict], rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Per message (2 * correct pairs, predicted + gold pairs). Micro-F1 is sum / sum."""
    num, den = [], []
    for g, p in zip(gold, align(gold, rows)):
        t, p = _truth(g), p or {}
        num.append(2 * len(t.items() & p.items())); den.append(len(t) + len(p))
    return np.array(num, float), np.array(den, float)


def message_units(gold: list[dict], rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Per message (completely correct, 1)."""
    ok = np.array([p is not None and p == _truth(g) for g, p in zip(gold, align(gold, rows))], float)
    return ok, np.ones(len(ok))


def pair_units(gold: list[dict], rows: list[dict]) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Per contrast pair (both messages completely correct, 1), and the transition of each pair."""
    ok = dict(zip([r["record_id"] for r in gold], message_units(gold, rows)[0]))
    groups = defaultdict(dict)
    for r in gold:
        if r.get("role") in ("contrast_a", "contrast_b"):
            if r["role"] in groups[r["group_id"]]:
                raise ValueError(f"{r['group_id']}: two records with role {r['role']}")
            groups[r["group_id"]][r["role"]] = r
    both, names = [], []
    for name, g in groups.items():
        if len(g) != 2:
            raise ValueError(f"{name}: the pair is incomplete")
        a, b = g["contrast_a"], g["contrast_b"]
        label = a.get("changed_label") or b.get("changed_label")
        both.append(ok[a["record_id"]] * ok[b["record_id"]])
        names.append(" / ".join(sorted((_truth(a)[label], _truth(b)[label]))))
    return np.array(both, float), np.ones(len(both)), names


def changed_units(gold: list[dict], rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Per contrast pair (the matter that changed is right in both messages, 1). Easier than pair_units, which also needs
    every other matter of both messages to be right. Pairs come in the same order as in pair_units."""
    found = {r["record_id"]: p or {} for r, p in zip(gold, align(gold, rows))}
    pairs = defaultdict(list)
    for r in gold:
        if r.get("role") in ("contrast_a", "contrast_b"):
            pairs[r["group_id"]].append(r)
    if any(len(g) != 2 for g in pairs.values()):
        raise ValueError("a pair is incomplete")
    ok = []
    for a, b in pairs.values():
        label = a.get("changed_label") or b.get("changed_label")
        ok.append(all(found[r["record_id"]].get(label) == _truth(r)[label] for r in (a, b)))
    return np.array(ok, float), np.ones(len(ok))


def ratio(units) -> float | None:
    return float(units[0].sum() / units[1].sum()) if units[1].sum() else None


def _f1(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0


def whole_system(gold: list[dict], rows: list[dict]) -> dict:
    """Everything reported for one system and one seed on standard messages. Works with any state names; `next_step` and
    `wrong_dimension` need the seven states."""
    truth, pred = [_truth(r) for r in gold], align(gold, rows)
    states = {s for t in truth for s in t.values()}
    seven = states <= set(STATES)
    per, found, support, errors = defaultdict(Counter), Counter(), Counter(), Counter()
    by_k, topic, steps = defaultdict(list), Counter(), []
    for t, p0 in zip(truth, pred):
        p = p0 or {}
        by_k[len(t)].append(p0 is not None and p == t)
        topic.update(tp=len(t.keys() & p.keys()), fp=len(p.keys() - t.keys()), fn=len(t.keys() - p.keys()))
        for l, s in t.items():
            support[s] += 1; found[s] += l in p
            if p.get(l) == s:
                per[s]["tp"] += 1
                continue
            per[s]["fn"] += 1
            if l not in p:
                errors["missed intent"] += 1
            elif seven:
                errors.update(f"wrong {d}" for d, a, b in zip(DIMENSIONS, STATES[s], STATES[p[l]]) if a != b)
        for l, s in p.items():
            if t.get(l) != s:
                per[s]["fp"] += 1
            errors["extra intent"] += l not in t
        if seven:
            todo = lambda x: {(l, NEXT_STEP[s]) for l, s in x.items() if NEXT_STEP[s]}  # noqa: E731
            steps.append(p0 is not None and todo(p) == todo(t))
    zero = [p for t, p in zip(truth, pred) if not t]
    return {
        "messages": len(gold), "tuple_f1": ratio(f1_units(gold, rows)), "whole_message": float(np.mean([x for v in by_k.values() for x in v])),
        "whole_message_by_k": {k: {"n": len(v), "correct": int(sum(v))} for k, v in sorted(by_k.items())},
        "tuple_f1_by_state": {s: round(_f1(per[s]["tp"], per[s]["fp"], per[s]["fn"]), 4) for s in sorted(states)},
        "tuple_f1_macro_states": float(np.mean([_f1(per[s]["tp"], per[s]["fp"], per[s]["fn"]) for s in states])) if states else None,
        "topic_f1": _f1(topic["tp"], topic["fp"], topic["fn"]),
        "topic_recall_by_state": {s: {"n": support[s], "found": found[s]} for s in sorted(states)},
        "false_activation": {"n": len(zero), "messages": sum(bool(p) for p in zero)},
        "right_next_steps": float(np.mean(steps)) if steps else None,
        "errors": {e: n for e, n in errors.items() if n}, "missing_or_invalid": sum(p is None for p in pred),
    }


def given_intents(gold: list[dict], rows: list[dict]) -> dict:
    """State quality alone. `rows` hold a state for every gold intent (the model was told which intents are raised)."""
    pairs = []
    for t, p in zip([_truth(r) for r in gold], align(gold, rows)):
        p = p or {}
        if p.keys() - t.keys():
            raise ValueError("a prediction for an intent that is not in the gold record")
        pairs += [(s, p.get(l)) for l, s in t.items()]
    confusion = Counter(pairs)
    present = [s for s in STATES if any(g == s for g, _ in pairs)]
    f1s = {s: _f1(confusion[s, s], sum(p == s != g for g, p in pairs), sum(g == s != p for g, p in pairs)) for s in present}
    dims = {name: float(np.mean([p is not None and STATES[g][d] == STATES[p][d] for g, p in pairs])) if pairs else None
            for d, name in enumerate(DIMENSIONS)}
    return {"mentions": len(pairs), "accuracy": float(np.mean([g == p for g, p in pairs])) if pairs else None,
            "macro_f1": float(np.mean(list(f1s.values()))) if f1s else None, "f1_by_state": f1s, "accuracy_by_dimension": dims,
            "confusion": {s: {t or "none": confusion[s, t] for t in (*STATES, None) if confusion[s, t]} for s in present}}


def over_seeds(values: list[float]) -> dict:
    return {"mean": float(np.mean(values)), "sd": float(np.std(values, ddof=1)) if len(values) > 1 else None, "seeds": len(values)}


def difference(a: list[list[tuple]], b: list[list[tuple]], n: int = 10000, seed: int = 13) -> dict:
    """Mean of the systems in `a` minus mean of the systems in `b`, with a 95% interval from a paired bootstrap over the
    messages (or pairs). A system is a list of units, one per training seed, from f1_units, message_units or pair_units.

    Seeds are averaged inside each message first, so they do not count as extra data. For RQ1 give the two joint systems
    against the two pipelines; for RQ2 the two CF systems against the two S systems."""
    def average(system):
        return np.mean([u[0] for u in system], 0), np.mean([u[1] for u in system], 0)
    a, b = [average(s) for s in a], [average(s) for s in b]
    size = len(a[0][0])
    if not size or any(len(num) != size for num, _ in a + b):
        raise ValueError("all systems must be scored on the same messages")

    def mean_ratio(systems, idx):
        with np.errstate(invalid="ignore"):
            return np.mean([num[idx].sum(-1) / den[idx].sum(-1) for num, den in systems], 0)
    every = np.arange(size)
    idx = np.random.default_rng(seed).integers(0, size, (n, size))
    draws = mean_ratio(a, idx) - mean_ratio(b, idx)
    low, high = np.nanpercentile(draws, [2.5, 97.5])
    return {"difference": float(mean_ratio(a, every) - mean_ratio(b, every)), "low": float(low), "high": float(high),
            "units": size, "conclusive": bool(low > 0 or high < 0)}
