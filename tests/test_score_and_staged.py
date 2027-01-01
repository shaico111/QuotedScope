"""Offline tests for the new scorer and the pipeline with the new labels. Nothing is downloaded."""
import json
import sys
from pathlib import Path

import torch  # noqa: F401  (before pandas on Windows)
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import joint as J  # noqa: E402
from scripts.qs import score_v2 as S  # noqa: E402
from scripts.qs import staged as G  # noqa: E402
from scripts.qs.labels_v2 import STATES  # noqa: E402
from scripts.qs.schema import read_jsonl  # noqa: E402

RUN1 = ROOT / "data" / "pipeline" / "run1" / "datasets" / "dev_eval.jsonl"


def rec(i, *intents, **extra):
    return {"record_id": i, "message": i, "intents": [{"label": l, "state": s} for l, s in intents], **extra}


GOLD = [rec("a", ("change_pin", "UNWANTED"), ("exchange_rate", "ACTIVE")), rec("b", ("request_refund", "CONTESTED")), rec("c")]


# ---- scorer
def test_perfect_and_empty_predictions():
    best = S.whole_system(GOLD, GOLD)
    assert best["tuple_f1"] == best["whole_message"] == best["topic_f1"] == best["right_next_steps"] == 1.0 and not best["errors"]
    none = S.whole_system(GOLD, [])                 # nothing answered: also the message without intents is wrong
    assert none["tuple_f1"] == none["whole_message"] == none["right_next_steps"] == 0.0 and none["missing_or_invalid"] == 3


def test_one_wrong_state_one_missed_and_one_extra():
    pred = [rec("a", ("change_pin", "REVERSAL")), rec("b", ("request_refund", "CONTESTED")), rec("c", ("country_support", "ACTIVE"))]
    m = S.whole_system(GOLD, pred)
    assert m["tuple_f1"] == pytest.approx(2 * 1 / (3 + 3)) and m["whole_message"] == pytest.approx(1 / 3)
    assert m["errors"] == {"wrong completion": 1, "missed intent": 1, "extra intent": 1}
    assert m["false_activation"] == {"n": 1, "messages": 1} and m["topic_recall_by_state"]["ACTIVE"] == {"n": 1, "found": 0}


def test_naming_a_matter_people_called_other_is_a_false_positive():
    gold = [rec("only other"), rec("other and one", ("change_pin", "ACTIVE"))]          # 'other' is not in the gold, the messages stay
    right = [rec("only other"), rec("other and one", ("change_pin", "ACTIVE"))]
    named = [rec("only other", ("request_refund", "ACTIVE")), rec("other and one", ("change_pin", "ACTIVE"), ("exchange_rate", "ACTIVE"))]
    assert S.ratio(S.f1_units(gold, right)) == 1.0
    assert S.ratio(S.f1_units(gold, named)) == pytest.approx(2 * 1 / (3 + 1)) and S.message_units(gold, named)[0].sum() == 0


def test_next_step_ignores_matters_that_need_nothing():
    gold, pred = [rec("a", ("exchange_rate", "FULFILLED"), ("change_pin", "ACTIVE"))], [rec("a", ("change_pin", "ACTIVE"))]
    m = S.whole_system(gold, pred)
    assert m["right_next_steps"] == 1.0 and m["whole_message"] == 0.0
    assert set(S.NEXT_STEP) == set(STATES)


def test_bad_prediction_files_are_refused():
    for rows in ([GOLD[0], GOLD[0]], [rec("zzz")], [rec("a", ("change_pin", "ACTIVE"), ("change_pin", "UNWANTED"))]):
        with pytest.raises(ValueError):
            S.whole_system(GOLD, rows)


def test_the_view_of_the_action_intents():
    assert [len(r["intents"]) for r in S.only(GOLD)] == [1, 1, 0] and len(GOLD[0]["intents"]) == 2


def test_pairs_need_both_messages():
    pair = [rec("p1", ("change_pin", "ACTIVE"), group_id="g", role="contrast_a", changed_label="change_pin"),
            rec("p2", ("change_pin", "UNWANTED"), group_id="g", role="contrast_b", changed_label="change_pin")]
    same = [rec("p1", ("change_pin", "ACTIVE")), rec("p2", ("change_pin", "ACTIVE"))]
    assert S.pair_units(pair, pair)[0].tolist() == [1.0] and S.pair_units(pair, same)[0].tolist() == [0.0]
    assert S.pair_units(pair, pair)[2] == ["ACTIVE / UNWANTED"]
    with pytest.raises(ValueError):
        S.pair_units(pair[:1], pair[:1])


def test_given_intents():
    pred = [rec("a", ("change_pin", "REVERSAL"), ("exchange_rate", "ACTIVE")), rec("b", ("request_refund", "CONTESTED"))]
    m = S.given_intents(GOLD, pred)
    assert m["accuracy"] == pytest.approx(2 / 3) and m["macro_f1"] == pytest.approx(2 / 3)
    assert m["accuracy_by_dimension"] == {"polarity": 1.0, "time": 1.0, "completion": pytest.approx(2 / 3)}
    assert m["confusion"]["UNWANTED"] == {"REVERSAL": 1}


def test_difference_averages_seeds_and_systems():
    good, bad = S.f1_units(GOLD, GOLD), S.f1_units(GOLD, [rec("a"), rec("b"), rec("c")])
    d = S.difference([[good, good], [good]], [[bad, bad]], n=500)
    assert d["difference"] == 1.0 and d["low"] == d["high"] == 1.0 and d["conclusive"] and d["units"] == 3
    d = S.difference([[good, bad]], [[bad, good]], n=500)       # seeds that cancel out
    assert d["difference"] == 0.0 and not d["conclusive"]
    with pytest.raises(ValueError):
        S.difference([[good]], [[S.f1_units(GOLD[:2], GOLD[:2])]])


def test_legacy_view_of_every_state():
    old = {s: S.to_legacy([rec("a", ("change_pin", s))])[0]["intents"][0]["state"] for s in STATES}
    assert old == {"ACTIVE": "NOW", "DEFERRED": "LATER", "FULFILLED": "DONE", "CONTESTED": "NOW", "REFUSED_CLOSED": "DONE",
                   "UNWANTED": "DECLINED", "REVERSAL": "DECLINED"}


@pytest.mark.skipif(not RUN1.exists(), reason="run1 data is local")
def test_reproduces_the_midterm_scores():
    from scripts.evaluate import is_standard
    every = read_jsonl(RUN1)
    gold = [r for r in every if is_standard(r)]
    ids = {r["record_id"] for r in gold}
    saved = json.loads((ROOT / "results" / "run1-a12" / "evaluation.json").read_text(encoding="utf-8"))["e2e"]
    for arm in ("main", "S", "CF"):
        rows = read_jsonl(ROOT / "data" / "pipeline" / "run1-a12" / "predictions" / f"e2e_B_{arm}.jsonl")
        m, old = S.whole_system(gold, [r for r in rows if r["record_id"] in ids]), saved[f"A12+B_{arm}"]
        assert m["tuple_f1"] == pytest.approx(old["tuple_micro_f1"]) and m["whole_message"] == pytest.approx(old["exact_tuple_set"]["acc"])
    assert len(gold) == 56 and round(m["tuple_f1"], 3) == 0.905
    for arm, right in (("S", 0), ("CF", 4)):            # contrast pairs with gold intents
        found = {r["record_id"]: [] for r in every}
        for r in read_jsonl(ROOT / "data" / "pipeline" / "run1" / "predictions" / f"tag_B_{arm}.jsonl"):
            found.get(r["record_id"], []).append({"label": r["label"], "state": r["state"]})
        ok, _, _ = S.pair_units(every, [{"record_id": i, "intents": x} for i, x in found.items()])
        assert (ok.sum(), len(ok)) == (right, 6)


# ---- pipeline
def tiny():
    from transformers import DistilBertConfig, DistilBertForSequenceClassification, DistilBertModel
    torch.manual_seed(0)
    cfg = dict(vocab_size=12, dim=16, hidden_dim=32, n_layers=1, n_heads=2, max_position_embeddings=32)
    names = {"id2label": dict(enumerate(J.LABELS)), "label2id": {l: i for i, l in enumerate(J.LABELS)}}
    return DistilBertForSequenceClassification(DistilBertConfig(**cfg, **names)).eval(), G.Tagger(DistilBertModel(DistilBertConfig(**cfg))).eval()


@pytest.fixture
def tok(tmp_path):
    from transformers import DistilBertTokenizerFast
    (tmp_path / "vocab.txt").write_text("\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "my", "card", "pin", "change", "the"]), encoding="utf-8")
    return DistilBertTokenizerFast(str(tmp_path / "vocab.txt"))


def test_only_intents_with_a_state_teach_the_tagger():
    data = [("m1", [{"label": "change_pin"}]), ("m2", [{"label": "change_pin", "state": "UNWANTED"}])]
    assert G.mentions(data) == [("change_pin", "m2", "UNWANTED")]
    assert G.raised(data[0][1]).tolist() == G.raised(data[1][1]).tolist() and G.raised([]).sum() == 0
    assert G.tagger_targets(["REVERSAL", "DEFERRED"]).tolist() == [[0, 1, 2], [2, 2, 1]]


def test_tagger_never_says_not_raised_and_its_loss_is_finite():
    _, tagger = tiny()
    ids = torch.tensor([[2, 7, 3], [2, 6, 3]])
    out = tagger(ids, torch.ones_like(ids))
    assert out.shape == (2, 3, 3) and out.softmax(-1)[:, 0, 1].max() == 0
    loss = G.tagger_loss(out, G.tagger_targets(["REVERSAL", "ACTIVE"]))
    loss.backward()
    assert torch.isfinite(loss) and all(torch.isfinite(p.grad).all() for p in tagger.parameters() if p.grad is not None)


def test_combined_output_decodes_like_a_joint_model():
    detected = np.full((1, 12), 0.1)
    i = J.LABELS.index("change_pin")
    detected[0, i] = 0.8
    tagged = np.array([[[.9, 0, .1], [.1, .8, .1], [.1, .1, .8]]])            # not wanted, now, done
    out = G.combine(detected, [(0, i)], tagged)
    assert np.allclose(J.raised_score("att", out), detected)
    assert J.decode("att", out, {"tau": 0.5}) == [[{"label": "change_pin", "state": "REVERSAL", "allowed": True}]]


def test_predict_save_and_load(tok, tmp_path):
    detector, tagger = tiny()
    texts, gold = ["change my pin", "the card"], [[{"label": "change_pin", "state": "ACTIVE"}], []]
    out = G.predict(detector, tagger, tok, texts, gold)
    assert out.shape == (2, 12, 3, 3) and np.allclose(out[:, :, 0].sum(-1), 1)
    G.save(detector, tagger, tok, tmp_path / "m", {"tau": 0.4}, seed=13)
    d2, t2, tok2, meta = G.load(tmp_path / "m", "cpu")
    assert np.allclose(out, G.predict(d2, t2, tok2, texts, gold), atol=1e-6) and meta["thresholds"] == {"tau": 0.4}


def test_learning_rates_cover_both_models():
    for model in tiny():
        slow, fast = J.param_groups(model, 5e-5)
        assert len(slow["params"]) + len(fast["params"]) == len(list(model.parameters())) and fast["params"] and slow["params"]


def test_rows_for_the_scorer():
    out = np.zeros((1, 12, 3, 3)); out[..., 1] = 1.0
    i = J.LABELS.index("change_pin")
    out[0, i] = [[.7, .2, .1], [0, 1, 0], [0, .9, .1]]
    gold = [rec("a", ("change_pin", "UNWANTED"))]
    assert J.rows("att", out, {"tau": 0.5}, gold) == [{"record_id": "a", "intents": [{"label": "change_pin", "state": "UNWANTED"}], "invalid": False}]
    assert J.rows("att", out, {"tau": 0.95}, gold)[0]["intents"] == []
    assert J.rows("att", out, {"tau": 0.95}, gold, given=True)[0]["intents"] == gold[0]["intents"]
