"""Mutate in-memory copies. The archived answers and predictions must stay fixed."""
from copy import deepcopy

import pytest

from scripts import verify_release as audit


@pytest.fixture(scope="module")
def release():
    return audit.read_release()


@pytest.fixture(scope="module")
def scores(release):
    return audit.recompute(release[0])


def test_complete_verification_and_supplement(release, scores):
    data, published = release
    computed, pairs, actions = scores
    assert audit.compare(computed, published) == 924
    assert computed["E3"]["att - att with lambda 0"]["high"] < 0
    assert not computed["six_action_intents"]["CF - S, both messages right"]["conclusive"]
    archive = audit.ROOT / "results/supplementary/analysis.md"
    report = audit.supplementary(data, pairs, actions)
    assert report == archive.read_text(encoding="utf-8")
    assert "19 of 40 net extra correct pair decisions (47.5%)" in report
    assert "Exploratory multiple topics | 38 | 0.607895 | 0.663158 | +0.055263" in report
    assert "mean of the five differences is +0.085106" in report


@pytest.mark.parametrize("view", ["end_to_end", "topics_given"])
@pytest.mark.parametrize("mutation", ["missing", "duplicate", "extra", "substitution", "order"])
def test_keyed_runs_require_exact_ids(view, mutation):
    truth = {"x": {}, "y": {}}
    ids = {
        "missing": ["x"], "duplicate": ["x", "x"], "extra": ["x", "y", "z"],
        "substitution": ["x", "z"], "order": ["y", "x"],
    }[mutation]
    rows = [{"record_id": i, "intents": [], "invalid": False} for i in ids]
    with pytest.raises(ValueError, match="ID"):
        audit.check_run(rows, truth, view, "test")


def test_given_topics_cannot_drop_a_topic():
    rows = [{"record_id": "a", "intents": [], "invalid": False}]
    truth = {"a": {"activate_my_card": "ACTIVE"}}
    with pytest.raises(ValueError, match="Gold topics"):
        audit.check_run(rows, truth, "topics_given", "test")


@pytest.mark.parametrize("change", ["missing", "shape", "nan", "above_one", "reorder", "threshold"])
def test_drift_in_anonymous_att0_arrays_outside_standard_rows(release, change):
    data = release[0]
    topics = deepcopy(data.topics)
    run = topics["att0 | CF"][-1]
    scores = run[0]
    if change == "missing":
        scores.pop()
    elif change == "shape":
        scores[-1].pop()
    elif change == "nan":
        scores[-1][0] = float("nan")
    elif change == "above_one":
        scores[-1][0] = 1.01
    elif change == "reorder":
        scores[-1], scores[-2] = scores[-2], scores[-1]
    elif change == "threshold":
        run[1] += 0.01
    with pytest.raises(ValueError, match="opic"):
        audit.check_topics(topics, data.thresholds, data.truth, data.preds["end_to_end"])


def test_keyed_selection_checked_even_on_author_messages(release):
    data = release[0]
    end = deepcopy(data.preds["end_to_end"])
    end["att | S"][0][data.own[-1]] = {"unexpected": "ACTIVE"}
    with pytest.raises(ValueError, match="Topic selection mismatch"):
        audit.check_topics(data.topics, data.thresholds, data.truth, end)


@pytest.mark.parametrize("change", ["secondary", "flag", "author", "detail", "null", "extra"])
def test_reject_corrupt_nonprimary_fields(release, scores, change):
    altered = deepcopy(release[1])
    if change == "secondary":
        altered["secondary"]["true topics given"]["att - pipeline"]["tuple F1"]["low"] = 0.5
    elif change == "flag":
        altered["E3"]["att - att with lambda 0"]["conclusive"] = 1
    elif change == "author":
        altered["human_written"][0]["tuple F1"] = 0.0
    elif change == "detail":
        del altered["detail"][0]["topic F1"]
    elif change == "null":
        altered["tables"]["end to end"][-1]["tuple F1 sd"] = 0.0
    elif change == "extra":
        altered["unexpected"] = True
    with pytest.raises(ValueError):
        audit.compare(scores[0], altered)


@pytest.mark.parametrize("model,field", [
    ("reg_CF_13", "tau"), ("att0_CF_13", "tau"), ("att_CF_13", "sha256"),
])
def test_recorded_model_settings_are_pinned(tmp_path, model, field):
    import json
    path = tmp_path / "final_models.json"
    source = audit.ROOT / "results/run2/final_models.json"
    # A Windows checkout may normalize newlines in this text file.
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    path.write_bytes(raw.replace(b"\n", b"\r\n"))
    manifest = json.loads(raw)
    assert audit.read_model_manifest(path) == manifest["models"]
    entry = manifest["models"][model]
    if field == "tau":
        entry["thresholds"]["tau"] += 0.01
    else:
        entry["sha256"][0] = "0" * 16
    path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Model manifest"):
        audit.read_model_manifest(path)
