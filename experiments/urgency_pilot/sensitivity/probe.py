r"""Does one added sentence about time change what the saved final models predict? Inference only: no training, no API.

    python -m experiments.urgency_pilot.sensitivity.probe

Messages: outside messages in which the customer wants something now for every matter (all states ACTIVE, CONTESTED or REVERSAL).
Labels are the AI labels of the outside set. One sentence is put at the end, and the prediction is compared with the one for the
unchanged message. Needs the local weights of the five final Joint CF models. Prints totals only, never a message or its prediction.

Interval: writers are drawn with replacement (5,000 draws), with all their messages, sentences and seeds. The five seeds are
pooled and not drawn again, so the interval does not cover the variation between training runs; the range over seeds is printed.
"""
from __future__ import annotations

import json
from pathlib import Path

import torch  # first: on Windows its DLLs fail to load after pandas
import numpy as np

from scripts import outside_writers as O
from scripts.qs import pipeline as v1

WANTS_NOW = {"ACTIVE", "CONTESTED", "REVERSAL"}
GROUPS = {
    "neutral": ["Thank you for your help.", "I have been a customer for six years.", "I was in town on Friday."],
    "urgent": ["This is urgent.", "Please do this as soon as possible.", "I need this today."],
    "no rush": ["There is no rush.", "This is not urgent.", "Any time this week is fine."],
    "deadline": ["I need this by Friday.", "This has to be sorted before the end of the week.", "Please answer me no later than Tuesday."],
    # added on request: the same opening with another meaning. In the last group DEFERRED is the right answer
    "now, other words": ["Please do this immediately.", "Please do this right away."],
    "condition": ["Please do this as soon as my salary arrives.", "Please do this once my salary arrives.", "Please wait until Friday before you do this."],
}
DRAWS = 5000


def load() -> list[dict]:
    out = []
    for r in O.load()[0]:
        key = {x["label"]: x["state"] for x in r["intents"]}
        if key and set(key.values()) <= WANTS_NOW:
            out.append({"id": r["record_id"], "writer": r["writer"], "text": r["english"].strip(), "key": key})
    return out


def predict(rows: list[dict]) -> list[dict]:
    """One dict per seed: (message id, sentence) -> {topic: state}. The sentence "" is the unchanged message."""
    from scripts.qs import joint as J
    jobs = [(r, s) for s in ["", *(s for g in GROUPS.values() for s in g)] for r in rows]
    items = [{"record_id": str(n), "message": f"{r['text']} {s}".strip(), "intents": [{"label": a, "state": b} for a, b in r["key"].items()]}
             for n, (r, s) in enumerate(jobs)]
    out = []
    for seed in O.SEEDS:
        model, tok, meta = J.load(v1.ROOT / "models/final" / f"att_CF_{seed}")
        found = J.rows("att", J.predict(model, tok, [x["message"] for x in items]), meta["thresholds"], items)
        out.append({(r["id"], s): {x["label"]: x["state"] for x in f["intents"]} for (r, s), f in zip(jobs, found)})
        del model
        torch.cuda.empty_cache()
    return out


def counts(rows: list[dict], runs: list[dict], sentences: list[str]) -> np.ndarray:
    """writer x seed x [right tuples, key + predicted tuples, changed messages, messages, ACTIVE right before, of these now DEFERRED]"""
    writers = sorted({r["writer"] for r in rows})
    a = np.zeros((len(writers), len(runs), 6))
    for k, run in enumerate(runs):
        for r in rows:
            before = run[r["id"], ""]
            for s in sentences:
                now = run[r["id"], s]
                active = [t for t, state in r["key"].items() if state == "ACTIVE" and before.get(t) == "ACTIVE"]
                a[writers.index(r["writer"]), k] += [len(now.items() & r["key"].items()), len(now) + len(r["key"]), now != before, 1,
                                                     len(active), sum(now.get(t) == "DEFERRED" for t in active)]
    return a


MEASURES = {"f1": lambda a: 2 * a[..., 0] / a[..., 1], "changed": lambda a: a[..., 2] / a[..., 3], "to_deferred": lambda a: a[..., 5] / a[..., 4]}


def compare(a: np.ndarray, base: np.ndarray, idx: np.ndarray) -> dict:
    out = {}
    for name, f in MEASURES.items():
        draws = f(a.sum(1)[idx].sum(1)) - f(base.sum(1)[idx].sum(1))
        seeds = f(a.sum(0)) - f(base.sum(0))
        out[name] = {"value": f(a.sum((0, 1))), "difference": f(a.sum((0, 1))) - f(base.sum((0, 1))),
                     "interval": np.nanpercentile(draws, [2.5, 97.5]).tolist(), "over_seeds": [seeds.min(), seeds.max()]}
    out["active_right_before"], out["now_deferred"] = (int(x) for x in a.sum((0, 1))[4:])
    return out


def spread(rows: list[dict], runs: list[dict], sentences: list[str]) -> dict:
    """How many different messages and writers stand behind the ACTIVE -> DEFERRED count."""
    hit = {(r["id"], r["writer"]) for run in runs for r in rows for s in sentences for t, state in r["key"].items()
           if state == "ACTIVE" and run[r["id"], ""].get(t) == "ACTIVE" and run[r["id"], s].get(t) == "DEFERRED"}
    return {"messages": len(hit), "writers": len({w for _, w in hit})}


def main() -> None:
    rows = load()
    runs = predict(rows)
    n = len({r["writer"] for r in rows})
    idx = np.random.default_rng(13).integers(0, n, (DRAWS, n))
    neutral = counts(rows, runs, GROUPS["neutral"])
    plain = counts(rows, runs, [""])
    out = {"messages": len(rows), "writers": n, "matters": sum(len(r["key"]) for r in rows),
           "active_matters": sum(s == "ACTIVE" for r in rows for s in r["key"].values()), "seeds": list(O.SEEDS),
           "unchanged_f1": float(MEASURES["f1"](plain.sum((0, 1)))), "groups": {}, "sentences": {}}
    for g, sentences in GROUPS.items():
        out["groups"][g] = compare(counts(rows, runs, sentences), neutral, idx)
        for s in sentences:
            out["sentences"][s] = {**compare(counts(rows, runs, [s]), neutral, idx), "deferred_in": spread(rows, runs, [s])}
        out["groups"][g]["deferred_in"] = spread(rows, runs, sentences)
    soon, salary = (counts(rows, runs, [f"Please do this as soon as {x}."]) for x in ("possible", "my salary arrives"))
    out["as_soon_as_condition_minus_possible"] = compare(salary, soon, idx)["to_deferred"]
    (Path(__file__).parent / "results.json").write_text(json.dumps(out, indent=1, default=lambda x: round(float(x), 4)) + "\n", encoding="utf-8", newline="\n")
    print({k: v for k, v in out.items() if k not in ("groups", "sentences")}, sep="\n")
    for part in ("groups", "sentences"):
        print()
        for name, r in out[part].items():
            f, c, d = r["f1"], r["changed"], r["to_deferred"]
            show = lambda x: f"{x['difference']:+.3f} [{x['interval'][0]:+.3f}, {x['interval'][1]:+.3f}] seeds {x['over_seeds'][0]:+.3f}..{x['over_seeds'][1]:+.3f}"  # noqa: E731
            print(f"{name:50} F1 {f['value']:.3f} {show(f)} | changed {c['value']:.3f} | to DEFERRED {r['now_deferred']}/{r['active_right_before']} {show(d)} {r['deferred_in']}")


if __name__ == "__main__":
    main()
