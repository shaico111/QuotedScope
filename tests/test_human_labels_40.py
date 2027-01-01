"""Offline tests for experiments/human_labels_40 with invented answers."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.human_labels_40 import score as H  # noqa: E402


def row(count, *cells, i="H01"):
    return (i, "text", count, *cells, *[None] * (6 - len(cells)), None)


def test_rows():
    assert H.answer(row("2", "change_pin | x", "ACTIVE | x", "other | x")) == {"change_pin": "ACTIVE", "other": 1}
    assert H.answer(row(0)) == {} and H.answer(row(None)) is None
    assert H.answer(row("לא ברור")) == H.UNCLEAR and H.answer(row("כתבתי את ההודעה הזאת")) == H.OWN
    assert H.answer(row("1", "change_pin | x", "לא מתאים לאף מצב (לכתוב בהערה)")) == H.UNCLEAR


@pytest.mark.parametrize("bad", [row("1"), row("2", "change_pin | x", "ACTIVE | x"), row("1", "change_pin | x"), row("1", None, "ACTIVE | x"),
                                 row("1", "exchange_rate | x", "REVERSAL | x"), row(None, "change_pin | x", "ACTIVE | x"),
                                 row("2", "change_pin | x", "ACTIVE | x", "change_pin | x", "ACTIVE | x")])
def test_contradicting_rows_are_reported(bad):
    with pytest.raises(ValueError):
        H.answer(bad)


def test_a_decision_goes_before_the_automatic_answer():
    fulfilled = {"transaction_charged_twice": "FULFILLED"}
    out = H.settle({"H01": {"change_pin": "ACTIVE"}, "H07": {"request_refund": "FULFILLED"}, "H04": None}, {"H07": fulfilled, "H04": None})
    assert out == {"H01": {"change_pin": "ACTIVE"}, "H07": fulfilled, "H04": None}
    for bad in ({}, {"H04": None, "H99": None}, {"H04": {"change_pin": "done"}}):
        with pytest.raises(SystemExit):
            H.settle({"H04": None}, bad)


def test_final_answer():
    a, b = {"change_pin": "ACTIVE"}, {"change_pin": "UNWANTED"}
    f = lambda d, n, l, shared: H.final_answer("H01", {p: {} if x == 0 else {"H01": x} for p, x in zip("abc", (d, n, l))}, {"H01"} if shared else set(), ["a", "b"])  # noqa: E731, E741
    assert f(a, b, a, True) == a and f(a, b, {}, True) is None and f(a, H.OWN, a, True) == a
    assert f(H.UNCLEAR, H.UNCLEAR, a, True) is None
    assert f(a, 0, b, False) == a                # the third person's second label does not decide
    assert f(H.UNCLEAR, 0, a, False) is None and f(H.OWN, 0, a, False) is None


def test_saved_decisions_are_possible_answers():
    import json
    saved, late = (json.loads(Path(H.__file__).with_name(f).read_text(encoding="utf-8")) for f in ("decided.json", "accepted_after_ai_proposal.json"))
    assert set(late) == {"H05", "H28", "H33", "H38"} and not set(late) & set(saved) and H.settle(dict.fromkeys(late), late) == late
    assert len(saved) == 12 and [i for i, a in saved.items() if a is None] == ["H04"]
    assert H.settle(dict.fromkeys(saved), saved) == saved
