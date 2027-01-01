"""Generation gates and rerun isolation, without model downloads or paid calls."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.qs import run_paths as R


def test_fresh_training_runs(tmp_path, monkeypatch):
    monkeypatch.delenv("QS_TRAIN_ID", raising=False)
    dev = R.new_repeat(tmp_path, "development")
    final = R.new_repeat(tmp_path, "final")
    assert dev == R.repeat_path(tmp_path, "development")
    assert final == tmp_path / "models/repeats/trial-01/final"
    checkpoint = final / "model.pt"
    checkpoint.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        R.new_repeat(tmp_path, "final")
    monkeypatch.setenv("QS_TRAIN_ID", "rerun-2")
    assert R.new_repeat(tmp_path, "final") != final
    assert checkpoint.read_bytes() == b"keep"


@pytest.mark.parametrize("bad", ["", ".", "..", "../run2", "/tmp", "a\\b"])
def test_invalid_ids(tmp_path, monkeypatch, bad):
    monkeypatch.setenv("QS_GENERATION_ID", bad)
    monkeypatch.setenv("QS_TRAIN_ID", bad)
    with pytest.raises(ValueError):
        R.generation_path(tmp_path)
    with pytest.raises(ValueError):
        R.new_repeat(tmp_path, "development")


def test_new_plan_never_replaces_run2_or_a_previous_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("QS_GENERATION_ID", "run2")
    path = R.save_plan(tmp_path, [{"spec_id": "A", "pool": "train"}])
    assert path == tmp_path / "generation-run2"
    with pytest.raises(FileExistsError):
        R.save_plan(tmp_path, [])
    (path / "specs.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        R.checked_specs(tmp_path, "tenth", "")


def test_sample_then_approval_for_same_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("QS_GENERATION_ID", "example")
    specs = [{"spec_id": i, "pool": "train" if i < 11 else "dev_eval"} for i in range(15)]
    results = R.save_plan(tmp_path, specs) / "results.jsonl"
    sample = R.checked_specs(tmp_path, "tenth", "")
    assert sample == [specs[0], specs[10]]
    approve = "Shai and Liza"
    with pytest.raises(PermissionError):
        R.checked_specs(tmp_path, "all", approve)
    results.write_text(json.dumps({"spec": sample[0], "base": {"status": "accepted"}}) + "\n" +
                       json.dumps({"spec": sample[1], "stopped": "budget"}), encoding="utf-8")
    with pytest.raises(PermissionError):
        R.checked_specs(tmp_path, "all", approve)
    assert R.checked_specs(tmp_path, "tenth", "") == sample

    def completed(rows):
        results.write_text("".join(json.dumps({"spec": s, "base": {"status": "accepted"}}) + "\n"
                                   for s in rows), encoding="utf-8")

    completed([{"spec_id": "old", "pool": "train"}, sample[1]])
    with pytest.raises(ValueError, match="another plan"):
        R.checked_specs(tmp_path, "all", approve)
    results.write_text("".join(json.dumps({"spec": r, "base": {"status": "rejected"}}) + "\n"
                               for r in sample), encoding="utf-8")
    with pytest.raises(PermissionError, match="No sample messages"):
        R.checked_specs(tmp_path, "all", approve)
    completed(sample)
    for approval in ("", "Shai", "Shai and Liza did not approve"):
        with pytest.raises(PermissionError):
            R.checked_specs(tmp_path, "all", approval)
    assert R.checked_specs(tmp_path, "all", approve) == specs
    completed(specs)
    with pytest.raises(FileExistsError):
        R.checked_specs(tmp_path, "tenth", "")
    with pytest.raises(FileExistsError):
        R.checked_specs(tmp_path, "all", approve)


def test_paid_notebook_starts_on_sample_without_approval(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / "notebooks" / "02_generate.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    params = {}
    exec("".join(cells[2]["source"]), params)
    assert params["PART"] == "tenth" and params["APPROVED_BY"] == ""

    monkeypatch.setenv("QS_GENERATION_ID", "budget")
    R.save_plan(tmp_path, [{"spec_id": "a", "pool": "train"}])
    # Simulate budget exhaustion with no network client or credentials.
    stopped = SimpleNamespace(run=lambda specs: [{"spec": s, "stopped": "cap reached"} for s in specs])
    params.update(P=SimpleNamespace(OUT=tmp_path, preflight=lambda *args: None), R=R,
                  V2=SimpleNamespace(Run=lambda *args, **kwargs: stopped),
                  os=SimpleNamespace(environ={}), PAID_API_FLAG="test_flag")
    paid = "".join(cells[4]["source"]).removeprefix("%%time\n")
    with pytest.raises(PermissionError, match="disabled"):
        exec(paid, params)
    params["os"].environ["test_flag"] = "1"
    with pytest.raises(RuntimeError, match="Check the budget.*cap reached"):
        exec(paid, params)
