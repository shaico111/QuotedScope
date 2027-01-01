r"""Score the human labels of 40 outside messages. CPU only, no training.

    python -m experiments.human_labels_40.score agree FOLDER     1: agreement between the people. Reads no AI label and no prediction
    python -m experiments.human_labels_40.score final FOLDER     2: people against AI labels, then A, B and C with the human labels

FOLDER holds one sheet per labeller (NAME.xlsx), key.json, assignment_v2.json. The decisions after the discussion are in
decided.json next to this file ({"H01": {"request_refund": "ACTIVE"}, "H02": null}; null = left out). A decision replaces the automatic answer of any message.
accepted_after_ai_proposal.json holds four answers that were changed later, on a proposal by an AI assistant. They are not used for the main
result: there the answers of the reviewers stay, so the number of messages is the same with and without them. The folder stays local until everybody has finished.

Rules fixed before any label came back: the 10 shared messages by majority of the complete answer; the others by
one of the two first labellers ("primary"). The second labels of the third person, who had worked with the messages before,
measure agreement only. Changed on 1 January 2027, after the labels came in: a decision also replaces an automatic answer. No majority, "unclear" or no fitting state: discussed without AI labels
or predictions. A message that a labeller wrote does not count for that labeller.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np

from scripts import outside_writers as O
from scripts.qs import score_v2 as sc
from scripts.qs.labels_v2 import ALLOWED, TYPE_OF

UNCLEAR, OWN = "unclear", "own"


def answer(row: tuple) -> dict | str | None:
    """One sheet row -> {topic: state}, with `other` -> count; "unclear", "own" or None (empty). Raises on a row that contradicts itself."""
    count, cells = str(row[2]).strip() if row[2] is not None else "", row[3:9]
    if not count and not any(cells):
        return None
    if count.startswith("כתבתי"):
        return OWN
    if count.startswith("לא ברור"):
        return UNCLEAR
    found, other = {}, 0
    for topic, state in zip(cells[::2], cells[1::2]):
        if not topic:
            if state:
                raise ValueError(f"{row[0]}: a state without a topic")
            continue
        topic, state = topic.split("|")[0].strip(), (state or "").split("|")[0].strip()
        if topic == "other":
            other += 1
            continue
        if topic not in TYPE_OF or topic in found:
            raise ValueError(f"{row[0]}: unknown or repeated topic {topic}")
        if state.startswith("לא מתאים"):
            return UNCLEAR
        if state not in ALLOWED[TYPE_OF[topic]]:
            raise ValueError(f"{row[0]}: state {state or 'missing'} for {topic}")
        found[topic] = state
    if not count.replace(".0", "").isdigit() or int(float(count)) != len(found) + other:
        raise ValueError(f"{row[0]}: the number is {count or 'missing'}, but {len(found) + other} matters are filled")
    return {**found, **({"other": other} if other else {})}


def read(folder: Path) -> tuple[dict, dict]:
    from openpyxl import load_workbook
    plan = json.loads((folder / "assignment_v2.json").read_text(encoding="utf-8"))
    sheets, problems = {}, []
    for p in plan["sheets"]:
        sheets[p] = {}
        for row in load_workbook(folder / f"{p}.xlsx", data_only=True)["תיוג"].iter_rows(min_row=2, max_col=10, values_only=True):
            if row[0]:
                try:
                    sheets[p][row[0]] = answer(row)
                    if sheets[p][row[0]] is None:
                        problems.append(f"{p} {row[0]}: empty")
                except ValueError as e:
                    problems.append(f"{p} {e}")
        if set(sheets[p]) | {x.split()[1].rstrip(":") for x in problems if x.startswith(p)} != set(plan["sheets"][p]):
            problems.append(f"{p}: the messages differ from the assignment")
    if problems:
        raise SystemExit("Ask the labellers to correct these first:\n" + "\n".join(problems))
    return sheets, plan


def topics(a: dict) -> dict:
    return {k: v for k, v in a.items() if k != "other"}


def final_answer(i: str, sheets: dict, shared: set, primary: list) -> dict | None:
    """The human answer, or None if it has to be discussed or has no usable label."""
    if i in shared:
        votes = [json.dumps(sheets[p][i], sort_keys=True) for p in sheets if sheets[p].get(i) not in (None, OWN)]
        top, n = Counter(votes).most_common(1)[0] if votes else ("null", 0)
        best = json.loads(top)
        return best if n >= 2 and isinstance(best, dict) else None
    got = [sheets[p][i] for p in primary if i in sheets[p]]
    return got[0] if len(got) == 1 and isinstance(got[0], dict) else None


def settle(automatic: dict, decided: dict) -> dict:
    """The decisions of the team go before the automatic choice, for every message. None = left out."""
    unknown, missing = set(decided) - set(automatic), {i for i, a in automatic.items() if a is None} - set(decided)
    if unknown or missing:
        raise SystemExit(f"decided.json: unknown {sorted(unknown)}, still to decide {sorted(missing)}")
    for i, a in decided.items():
        bad = [t for t, s in (a or {}).items() if t != "other" and (t not in TYPE_OF or s not in ALLOWED[TYPE_OF[t]])]
        if bad:
            raise SystemExit(f"decided.json: {i} has an impossible answer for {', '.join(bad)}")
    return {**automatic, **decided}


def agreement(sheets: dict) -> None:
    for a, b in combinations(sheets, 2):
        both = [i for i in sheets[a] if i in sheets[b] and OWN not in (sheets[a][i], sheets[b][i])]
        x, y = [[sheets[p][i] for i in both] for p in (a, b)]
        same = sum(u == v for u, v in zip(x, y))
        pairs = [(u, v) for u, v in zip(x, y) if isinstance(u, dict) and isinstance(v, dict)]
        sets = sum(topics(u).keys() == topics(v).keys() for u, v in pairs)
        states = [(u[t], v[t]) for u, v in pairs for t in topics(u).keys() & topics(v).keys()]
        print(f"{a} and {b}: whole answer equal {same}/{len(both)}, same topics {sets}/{len(pairs)}, "
              f"same state on shared topics {sum(s == t for s, t in states)}/{len(states)}")


def compare(gold: list[dict], preds: dict) -> None:
    """Pooled tuple F1 per condition and B - A, B - C. Whole writers are resampled."""
    units = {}
    for name, runs in preds.items():
        u = []
        for run in runs:
            found = [{"record_id": r["record_id"], "invalid": False,
                      "intents": [{"label": k, "state": v} for k, v in run[r["record_id"]].items()]} for r in gold]
            u.append(sc.f1_units(gold, found))
        units[name] = np.mean([x[0] for x in u], 0), np.mean([x[1] for x in u], 0)
        print(f"  {name}: tuple F1 {units[name][0].sum() / units[name][1].sum():.3f}")
    writers = sorted({r["writer"] for r in gold})
    of = np.array([[r["writer"] == w for r in gold] for w in writers], float)
    idx = np.random.default_rng(13).integers(0, len(writers), (10000, len(writers)))
    f1 = lambda name, i: (of @ units[name][0])[i].sum(-1) / (of @ units[name][1])[i].sum(-1)  # noqa: E731
    for a, b in (("B", "A"), ("B", "C")):
        low, high = np.nanpercentile(f1(a, idx) - f1(b, idx), [2.5, 97.5])
        every = np.arange(len(writers))
        print(f"  {a} - {b}: {f1(a, every) - f1(b, every):+.3f} [{low:+.3f}, {high:+.3f}]")


def main(step: str, folder: Path) -> None:
    sheets, plan = read(folder)
    key = json.loads((folder / "key.json").read_text(encoding="utf-8"))["ids"]
    human = {i: final_answer(i, sheets, set(plan["shared"]), plan["primary"]) for i in sorted(key)}
    agreement(sheets)
    open_ = [i for i, a in human.items() if a is None]
    print(f"clear human answer: {len(human) - len(open_)} of {len(human)}; to discuss: {', '.join(open_) or 'none'}")
    if step == "agree":
        return
    path = Path(__file__).with_name("decided.json")
    decided = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    human = settle(human, decided)
    late = json.loads(Path(__file__).with_name("accepted_after_ai_proposal.json").read_text(encoding="utf-8"))
    human, changed = ({key[i]: topics(a) for i, a in x.items() if a is not None} for x in (human, {**human, **late}))
    ai, runs, _ = O.load()
    ai = [r for r in ai if r["record_id"] in human]
    of_ai = {r["record_id"]: {x["label"]: x["state"] for x in r["intents"]} for r in ai}
    print(f"\n{len(human)} messages. People and AI answer equal: {sum(of_ai[i] == human[i] for i in human)}"
          f" (with the {len(late)} answers changed after an AI proposal: {sum(of_ai[i] == changed[i] for i in changed)} of {len(changed)})")
    saved = json.loads((O.DATA / "training_predictions.json").read_text(encoding="utf-8"))["runs"]
    preds = {"A": [runs[f"att_CF_{s}"]["end_to_end"] for s in O.SEEDS],
             **{arm: [saved[f"{arm}_{s}"]["end_to_end"] for s in O.SEEDS] for arm in "BC"}}
    for name, labels in (("labels of the reviewers", human), ("AI labels, same messages", of_ai)):
        print(name)
        compare([{**r, "intents": [{"label": k, "state": v} for k, v in labels[r["record_id"]].items()]} for r in ai], preds)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("agree", "final"):
        raise SystemExit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
