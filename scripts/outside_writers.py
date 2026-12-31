"""Recompute the outside-writer table (docs/post_midterm/23_outside_writers.md) from saved labels and predictions. CPU only.

    python -m scripts.outside_writers

The reference labels were written by AI agents, not by people. No model is trained or loaded here.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scripts.qs import score_v2 as sc

DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "outside1"
SEEDS = (13, 21, 42, 87, 100)
SYSTEMS = {"Joint, CF": "att_CF", "Joint, S": "att_S", "Pipeline, CF": "pipeline_CF", "Pipeline, S": "pipeline_S"}
UNCLEAR = "unclear"


def scorable(row: dict) -> bool:
    """Every one of the 12 intents has a clear state. `other` is allowed: it is dropped, the models have no such intent."""
    return row["n_intents"] != UNCLEAR and all(
        x["intent"] == "other" or (x["intent"] != UNCLEAR and x.get("status")
                                   and UNCLEAR not in (x["polarity"], x["time"], x["completion"])) for x in row["intents"])


def load() -> tuple[list[dict], dict, dict]:
    rows = json.loads((DATA / "messages_and_ai_labels.json").read_text(encoding="utf-8"))
    saved = json.loads((DATA / "predictions.json").read_text(encoding="utf-8"))
    gold = [{**r, "intents": [{"label": x["intent"], "state": x["status"]} for x in r["intents"] if x["intent"] != "other"],
             "other": any(x["intent"] == "other" for x in r["intents"])} for r in rows if scorable(r)]
    return gold, saved["runs"], saved["tokens"]


def predicted(runs: dict, system: str, seed: int, mode: str, gold: list[dict]) -> list[dict]:
    found = runs[f"{system}_{seed}"][mode]
    return [{"record_id": r["record_id"], "invalid": False,
             "intents": [{"label": k, "state": v} for k, v in found[r["record_id"]].items()]} for r in gold]


def measures(gold: list[dict], runs: dict, system: str) -> dict:
    whole = [sc.whole_system(gold, predicted(runs, system, s, "end_to_end", gold)) for s in SEEDS]
    given = [sc.given_intents(gold, predicted(runs, system, s, "topics_given", gold)) for s in SEEDS]
    act = {}
    for state in given[0]["confusion"]:
        cells = [g["confusion"][state] for g in given]
        act[state] = (sum(c.get("ACTIVE", 0) for c in cells), sum(sum(c.values()) for c in cells))
    return {"tuple_f1": np.mean([w["tuple_f1"] for w in whole]), "intent_f1": np.mean([w["topic_f1"] for w in whole]),
            "whole": np.mean([w["whole_message"] for w in whole]), "state_given": np.mean([g["accuracy"] for g in given]),
            "missed": sum(w["errors"].get("missed intent", 0) for w in whole), "read_as_active": act}


def difference(gold: list[dict], runs: dict, a: list[str], b: list[str], n: int = 10000) -> tuple[float, float, float]:
    """Mean tuple F1 of `a` minus `b` with a 95% interval. Whole writers are resampled, not messages."""
    writers = sorted({r["writer"] for r in gold})
    of = [np.array([r["writer"] == w for r in gold]) for w in writers]

    def units(systems):
        out = []
        for system in systems:
            u = [sc.f1_units(gold, predicted(runs, system, s, "end_to_end", gold)) for s in SEEDS]
            num, den = np.mean([x[0] for x in u], 0), np.mean([x[1] for x in u], 0)
            out.append((np.array([num[m].sum() for m in of]), np.array([den[m].sum() for m in of])))
        return out

    def mean_f1(systems, idx):
        return np.mean([num[idx].sum(-1) / den[idx].sum(-1) for num, den in systems], 0)
    a, b = units(a), units(b)
    idx = np.random.default_rng(13).integers(0, len(writers), (n, len(writers)))
    low, high = np.percentile(mean_f1(a, idx) - mean_f1(b, idx), [2.5, 97.5])
    every = np.arange(len(writers))
    return float(mean_f1(a, every) - mean_f1(b, every)), float(low), float(high)


def main() -> None:
    gold, runs, tokens = load()
    lang = lambda code: [r for r in gold if r["language"] == code]  # noqa: E731
    views = {"English": lang("EN"), "Hebrew, translated": lang("HE"), "Russian, translated": lang("RU"), "All": gold,
             "All, both AI labellers agreed": [r for r in gold if r["label_source"] == "both_agree"],
             "All, no intent outside the 12": [r for r in gold if not r["other"]],
             "All, up to 128 tokens and 3 intents": [r for r in gold if tokens[r["record_id"]] <= 128 and len(r["intents"]) <= 3]}
    for name, rows in views.items():
        print(f"\n{name}: {len(rows)} messages, {len({r['writer'] for r in rows})} writers")
        for title, system in SYSTEMS.items():
            m = measures(rows, runs, system)
            print(f"  {title:13} tuple F1 {m['tuple_f1']:.3f}  intent F1 {m['intent_f1']:.3f}  whole message {m['whole']:.1%}"
                  f"  state, intents given {m['state_given']:.1%}  missed intents {m['missed']}")
        print("  CF - S           {:+.3f} [{:+.3f}, {:+.3f}]".format(*difference(rows, runs, ["att_CF", "pipeline_CF"], ["att_S", "pipeline_S"])))
        print("  Joint - Pipeline {:+.3f} [{:+.3f}, {:+.3f}]".format(*difference(rows, runs, ["att_S", "att_CF"], ["pipeline_S", "pipeline_CF"])))
    print("\nJoint CF, intents given, read as ACTIVE:", {s: f"{a}/{n}" for s, (a, n) in measures(gold, runs, "att_CF")["read_as_active"].items()})


if __name__ == "__main__":
    main()
