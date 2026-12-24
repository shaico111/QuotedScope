"""Guide v2 labels and the labelling-pilot sheets."""
import json

import pytest
from openpyxl import load_workbook

from scripts.qs import pilot
from scripts.qs.labels_v2 import ALLOWED, INTENTS, STATES, state_of

ITEMS = [
    {"id": "a", "message": "You said no to my refund. Try again.",
     "intents": [{"label": "request_refund", "state": "CONTESTED"}]},
    {"id": "b", "message": "Hello there.", "intents": []},
]


def fill(path, contested_time="now"):
    wb = load_workbook(path)
    ws = wb["annotate"]
    col = {c.value: c.column for c in ws[1]}
    for row in range(2, ws.max_row + 1):
        refund = "refund" in ws.cell(row, 2).value
        values = {"n_intents": 1 if refund else 0, "naturalness": "ok", "minutes": 0.5}
        if refund:
            values |= {"i1_label": "request_refund", "i1_polarity": "want", "i1_time": contested_time,
                       "i1_completion": "refused", "i1_evidence": "said no to my refund"}
        for name, v in values.items():
            ws.cell(row, col[name], v)
    wb.save(path)


@pytest.fixture
def sheets(tmp_path):
    (tmp_path / "items.json").write_text(json.dumps(ITEMS), encoding="utf-8")
    return tmp_path, pilot.build(tmp_path)


def test_states_round_trip_and_cell_count():
    assert all(state_of("request_refund", *v) == s for s, v in STATES.items())
    assert sum(len(names) * len(ALLOWED[kind]) for kind, names in INTENTS.items()) == 66
    assert state_of("exchange_rate", "want", "now", "refused") == "OUTSIDE"
    assert state_of("request_refund", "want", "later", "refused") == "OUTSIDE"
    assert state_of("request_refund", "want", "unclear", "open") == "unclear"


def test_sheets_are_blind_and_never_overwritten(sheets):
    folder, paths = sheets
    for p in paths:
        text = " ".join(str(c) for ws in load_workbook(p) if ws.title != "lists"
                        for r in ws.iter_rows(values_only=True) for c in r if c)
        assert "CONTESTED" not in text and "request_refund" not in text
    with pytest.raises(FileExistsError):
        pilot.build(folder)


def test_check_and_score(sheets):
    folder, paths = sheets
    with pytest.raises(SystemExit):
        pilot.score(folder)                 # nothing is filled in yet
    fill(paths[0])
    fill(paths[1], contested_time="past")
    assert pilot.check(paths[0]) == []
    r = pilot.score(folder)
    assert (r["same_intents"], r["full_match"], r["matched_intents"]) == (2, 1, 1)
    assert r["polarity"]["agree"] == 1 and r["time"]["agree"] == 0
    assert r["per_state"]["CONTESTED"] == {"n": 1, "a": 1, "b": 0}
    assert load_workbook(folder / "disagreements.xlsx").active.max_row == 2


def test_core_items_come_first_and_partial_sheets_score(tmp_path):
    items = [{"id": str(n), "message": f"Hello {n}.", "intents": [], "core": n >= 3} for n in range(6)]
    (tmp_path / "items.json").write_text(json.dumps(items), encoding="utf-8")
    paths = pilot.build(tmp_path)
    key = json.loads((tmp_path / "PRIVATE_key.json").read_text(encoding="utf-8"))
    assert {key[n]["id"] for n in "123"} == {"3", "4", "5"}
    fill(paths[0])
    wb = load_workbook(paths[1])
    ws = wb["annotate"]
    col = {c.value: c.column for c in ws[1]}
    for row in (2, 3, 4):
        for name, v in (("n_intents", 0), ("naturalness", "ok"), ("minutes", 1)):
            ws.cell(row, col[name], v)
    wb.save(paths[1])
    assert pilot.score(tmp_path)["items"] == 3
