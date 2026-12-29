import pytest

from scripts.show_example import replay
from scripts import run2_data


def test_pair_success_and_failure():
    text = replay("r2-test-c0001")
    assert "att | S    0/5 correct (both messages)" in text
    assert "att | CF    5/5 correct (both messages)" in text
    assert replay("r2-test-c0001:CF") == text


def test_author_and_bad_id():
    text = replay("own-liza-04")
    assert "DEFERRED" in text and "ACTIVE" in text
    assert "att | CF    0/5 correct (whole message)" in text
    with pytest.raises(ValueError, match="scored record"):
        replay("unscored")


def test_restore_leaves_existing_files_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(run2_data, "ROOT", tmp_path)
    monkeypatch.setattr(run2_data, "RUN", tmp_path / "archive")
    existing = run2_data.RUN / "training/held_predictions.json"
    existing.parent.mkdir(parents=True)
    existing.write_text("private predictions", encoding="utf-8")
    with pytest.raises(SystemExit, match="Nothing was changed"):
        run2_data.restore()
    assert existing.read_text(encoding="utf-8") == "private predictions"
    assert not (run2_data.RUN / "results.jsonl").exists()


def test_public_restore(tmp_path, monkeypatch):
    monkeypatch.setattr(run2_data, "ROOT", tmp_path)
    monkeypatch.setattr(run2_data, "RUN", tmp_path / "archive")
    run2_data.restore()
    import json
    held = json.loads((run2_data.RUN / "training/held_predictions.json").read_text(encoding="utf-8"))
    assert len(held["gold"]) == 468 and held["predictions"] == {}
    with pytest.raises(SystemExit, match="Nothing was changed"):
        run2_data.restore()


def test_publish_preserves_public_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(run2_data, "ROOT", tmp_path)
    monkeypatch.setattr(run2_data, "RUN", tmp_path / "local")
    run2_data.restore()
    monkeypatch.setattr(run2_data, "PUBLIC", tmp_path / "protected")
    run2_data.publish()
    assert (tmp_path / "exports/run2/train_main.jsonl").is_file()
    assert not run2_data.PUBLIC.exists()
    with pytest.raises(FileExistsError):
        run2_data.publish()


def test_no_wrong_states_in_fold_diagnostic(capsys):
    import json
    import random
    import re
    import pandas as pd

    path = run2_data.ROOT / "notebooks/15_error_analysis.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cell = next(c for c in notebook["cells"] if c["id"] == "c5")
    row = {"intents": [{"label": "change_pin", "state": "ACTIVE"},
                       {"label": "activate_my_card", "state": "ACTIVE"}], "message": "Both now."}
    truth = lambda r: {x["label"]: x["state"] for x in r["intents"]}
    runs = {key: [{"a": truth(row)}] for key in ("att CF", "pipeline CF")}
    env = dict(has_folds=True, pd=pd, random=random, re=re, RUNS=runs,
               truth=truth, gold={"a": row})
    exec(compile("".join(cell["source"]), str(path), "exec"), env)
    assert capsys.readouterr().out.count("Comparison rates are undefined.") == 2
