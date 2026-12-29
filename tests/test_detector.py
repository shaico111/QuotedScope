"""Offline tests for the topic detector (Model A): mapping, decoding, checkpoints, guards. No API, no test split."""
import inspect
import json
import sys
from pathlib import Path

import torch  # noqa: F401  (before pandas on Windows)
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import model_a_scope as M  # noqa: E402
from scripts import train_single_intent as SI  # noqa: E402
from scripts.qs import detector as D  # noqa: E402
from scripts.qs import openrouter as OR  # noqa: E402
from scripts.qs import pipeline as P  # noqa: E402
from scripts.qs.schema import read_jsonl  # noqa: E402

HAS_CARD = (ROOT / "data" / "raw" / "README.md").exists()
HAS_POOLS = (ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet").exists()
HAS_RUN = (M.DATA / "train_main.jsonl").exists()
NAMES77 = D.TOPICS + [f"other_{i}" for i in range(65)]


def test_canonical_labels_match_the_pipeline_scope():
    assert D.TOPICS == list(P.TOPICS)
    assert D.output_names(12) == D.TOPICS and len(set(D.TOPICS)) == 12
    with pytest.raises(ValueError):
        D.output_names(13)


@pytest.mark.skipif(not HAS_CARD, reason="BANKING77 card not downloaded")
def test_12_output_ids_are_not_banking77_ids():
    all77 = D.output_names(77)
    assert len(all77) == 77 and set(D.TOPICS) <= set(all77)
    assert [all77.index(t) for t in D.TOPICS] != list(range(12))


def test_check_names_rejects_wrong_mappings():
    D.check_names(D.TOPICS)
    D.check_names(NAMES77)
    for bad in (D.TOPICS[::-1], D.TOPICS[:11], NAMES77[12:] + NAMES77[:11] + ["x"]):
        with pytest.raises(ValueError):
            D.check_names(bad)
    with pytest.raises(ValueError):
        D.check_names(D.TOPICS, expected=D.TOPICS[::-1])


def test_decode_scope_filter_order_and_cap():
    names = NAMES77
    p = np.zeros(77)
    p[20], p[30] = 0.95, 0.90          # two out-of-scope outputs
    p[0], p[1], p[2], p[3] = 0.80, 0.70, 0.60, 0.50
    assert D.decode(p, names, 0.2, 3, "raw") == ["other_8", "other_18", D.TOPICS[0]]
    assert D.decode(p, names, 0.2, 3, "post") == [D.TOPICS[0]]                  # filtered AFTER top-3
    assert D.decode(p, names, 0.2, 3, "task") == D.TOPICS[:3]                   # filtered BEFORE top-3
    with pytest.raises(ValueError):
        D.decode(p, names, 0.2, 3, "masked")


@pytest.mark.parametrize("k", [0, 1, 2, 3])
def test_decode_returns_zero_to_three(k):
    p = np.full(12, 0.01)
    p[:k] = [0.9, 0.8, 0.7][:k]
    assert D.decode(p, D.TOPICS, 0.5, 3, "task") == D.TOPICS[:k]
    assert D.decode(p, D.TOPICS, 0.5, 3, "task") == D.decode(p, D.TOPICS, 0.5, 3, "raw")


def test_decode_is_deterministic_on_ties():
    p = np.full(12, 0.6)
    assert D.decode(p, D.TOPICS, 0.5) == D.TOPICS[:3]


def test_threshold_round_trip_and_legacy_format(tmp_path):
    D.write_meta(tmp_path, tau=0.35, labels=D.TOPICS, decode_mode="task", run="x")
    meta = D.read_meta(tmp_path)
    assert (meta["tau"], meta["max_labels"], meta["max_length"], meta["decode"], meta["run"]) == (0.35, 3, 128, "task", "x")
    assert meta["labels"] == D.TOPICS
    (tmp_path / "threshold.json").write_text('{"tau": 0.2, "max_labels": 3, "max_length": 128}')   # historical
    assert "labels" not in D.read_meta(tmp_path)


def _tiny_checkpoint(path: Path, names: list[str], meta_labels=None):
    from transformers import DistilBertConfig, DistilBertForSequenceClassification, DistilBertTokenizerFast
    path.mkdir(parents=True)
    vocab = path / "v.txt"
    vocab.write_text("\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "card", "please"]))
    DistilBertTokenizerFast(vocab_file=str(vocab)).save_pretrained(path)
    cfg = DistilBertConfig(vocab_size=7, dim=8, hidden_dim=8, n_heads=2, n_layers=1, num_labels=len(names),
                           id2label=dict(enumerate(names)), label2id={n: i for i, n in enumerate(names)})
    DistilBertForSequenceClassification(cfg).save_pretrained(path)
    meta = {"tau": 0.0, "max_labels": 3, "max_length": 16}
    if meta_labels:
        meta.update(labels=meta_labels, decode="task")
    (path / "threshold.json").write_text(json.dumps(meta))


def test_detector_loads_both_heads_and_refuses_a_mismatch(tmp_path):
    _tiny_checkpoint(tmp_path / "new", D.TOPICS, D.TOPICS)
    _tiny_checkpoint(tmp_path / "old77", NAMES77)
    _tiny_checkpoint(tmp_path / "bad", D.TOPICS, D.TOPICS[::-1])
    new, old = D.Detector(tmp_path / "new", "cpu"), D.Detector(tmp_path / "old77", "cpu")
    assert (len(new.names), new.decode_mode, len(old.names), old.decode_mode) == (12, "task", 77, "raw")
    preds = new.predict_records([{"record_id": "r", "message": "card please"}])
    assert len(preds[0]["labels"]) == 3 and set(preds[0]["labels"]) <= set(D.TOPICS)     # structure only
    with pytest.raises(ValueError):
        D.Detector(tmp_path / "bad", "cpu")


def test_sealed_split_cannot_be_requested():
    with pytest.raises(PermissionError):
        D.load_pools(("train", "test"))


def test_paid_api_calls_need_an_explicit_opt_in(monkeypatch):
    monkeypatch.delenv(OR.PAID_API_FLAG, raising=False)
    monkeypatch.setattr(OR.urllib.request, "urlopen", lambda *a, **k: pytest.fail("network call attempted"))
    with pytest.raises(OR.BudgetError, match="disabled"):
        OR.chat([{"role": "user", "content": "x"}], record_id="t", attempt=1, purpose="test")


def test_single_intent_defaults_are_the_historical_ones():
    sig = inspect.signature(SI.main).parameters
    assert sig["labels"].default is None and sig["seed"].default is None
    assert sig["out_model"].default == SI.OUT_MODEL == ROOT / "models" / "single_intent"
    assert SI.CFG["seed"] == 13


def test_streams_use_every_example_before_repeating():
    s = M.Stream(list(range(10)), 13)
    first = s.take(10)
    assert sorted(first) == list(range(10)) and s.drawn == 10
    assert len(set(s.take(10))) == 10


@pytest.mark.skipif(not (HAS_POOLS and HAS_RUN and HAS_CARD), reason="local data missing")
def test_out_of_scope_target_encoding():
    names12, orig12, gen12 = M.training_data(12, "all")
    names77, orig77, _ = M.training_data(77, "all")
    assert len(orig12) == len(orig77) == 9005
    assert sum(not y for _, y in orig12) == 9005 - 1514          # outside-scope singles: all-zero targets
    assert all(len(y) == 1 for _, y in orig77)
    assert len(M.training_data(12, "in")[1]) == 1514 and len(M.training_data(77, "in")[1]) == 1514
    assert len(gen12) == 184 and max(len(y) for _, y in gen12) == 3


@pytest.mark.skipif(not HAS_RUN, reason="local run1 data missing")
def test_challenge_is_disjoint_from_training_and_anchors():
    items_path = M.PRIV / "eval_items.jsonl"
    if not items_path.exists():
        pytest.skip("run scripts/model_a_scope.py items")
    items = read_jsonl(items_path)
    train = set()
    for f in ("train_main", "arm_S", "arm_CF"):
        train |= {r["message"] for r in read_jsonl(M.DATA / f"{f}.jsonl")}
    specs = json.loads((ROOT / "data" / "pipeline" / "run1" / "specs.json").read_text(encoding="utf-8"))
    used = {i["source_id"] for s in specs for i in s["intents"]}
    ch = [i for i in items if i["set"] == "challenge"]
    assert not {i["text"] for i in ch} & train
    ids = [i["id"].split("-", 2)[-1] for i in ch if i["id"].startswith(("ch-in-", "ch-oos-"))]
    assert not set(ids) & used
    tune_ids = {i["id"] for i in items if i["set"] == "tune"}
    assert not set(ids) & tune_ids


# ---- the migrated pipeline, checked on the local run artefacts (skipped where they are not present) ----
_ROOT = D.ROOT
_ACT = _ROOT / "data" / "pipeline" / "run1-a12" / "predictions"
_RUN1 = _ROOT / "data" / "pipeline" / "run1" / "predictions"
_needs_run = pytest.mark.skipif(not (_ACT.exists() and (D.active_config()["model_dir"] / "config.json").exists()),
                                reason="local checkpoints/predictions not available")


def _rows(path):
    return {r["record_id"]: r for r in read_jsonl(path)}


@_needs_run
def test_active_detector_is_the_one_in_the_saved_end_to_end_predictions():
    gold = read_jsonl(_ROOT / "data" / "pipeline" / "run1" / "datasets" / "dev_eval.jsonl")
    det = D.Detector()
    assert det.names == D.TOPICS
    now = {p["record_id"]: p["labels"] for p in det.predict_records(gold)}
    assert now == {k: v["labels"] for k, v in _rows(_ACT / "det_modelA12_oos.jsonl").items()}
    for arm in ("main", "S", "CF"):                      # A -> B: Model B tagged exactly Model A's intents
        e2e = _rows(_ACT / f"e2e_B_{arm}.jsonl")
        assert {k: [i["label"] for i in v["intents"]] for k, v in e2e.items()} == now


@_needs_run
def test_rq2_oracle_tags_are_unchanged():
    stored = json.loads((_ROOT / "results" / "model_a_scope" / "scope1-20261213" / "e2e.json").read_text("utf-8"))
    assert stored["oracle_identical_to_run1"] == {"main": True, "S": True, "CF": True}
    assert stored["historical_e2e_reproduced"] == {"main": True, "S": True, "CF": True}


def test_demo_notebook_loads_the_active_detector():
    nb = json.loads((_ROOT / "notebooks" / "midterm" / "07_demo.ipynb").read_text("utf-8"))
    code = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "D.Detector(" in code and '"model_a"' not in code
