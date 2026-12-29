"""Offline tests for the joint models. A tiny random encoder is used, so nothing is downloaded."""
import sys
from pathlib import Path

import torch  # noqa: F401  (before pandas on Windows)
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import joint as J  # noqa: E402
from scripts.qs.detector import TOPICS  # noqa: E402
from scripts.qs.labels_v2 import ALLOWED, STATES, TYPE_OF  # noqa: E402


def tiny(kind):
    from transformers import DistilBertConfig, DistilBertModel
    torch.manual_seed(0)
    return J.Joint(kind, DistilBertModel(DistilBertConfig(vocab_size=50, dim=16, hidden_dim=32, n_layers=1, n_heads=2,
                                                          max_position_embeddings=32)))


def perfect(kind, intents):
    """The output of a model that is certain of the given labels."""
    v = np.zeros((12, 3))
    for x in intents:
        v[J.LABELS.index(x["label"])] = J.VALUES[x["state"]]
    return v if kind == "reg" else np.eye(3)[v.astype(int) + 1]


def test_label_order_is_the_detectors():
    assert J.LABELS == TOPICS


@pytest.mark.parametrize("kind", J.KINDS)
def test_every_allowed_cell_survives_encoding_and_decoding(kind):
    cells = [(l, s) for l in J.LABELS for s in ALLOWED[TYPE_OF[l]]]
    assert len(cells) == 66
    gold = [[{"label": l, "state": s}] for l, s in cells] + [[]]
    out = np.stack([perfect(kind, g) for g in gold])
    pred = J.decode(kind, out, J.DEFAULT[kind])
    assert J.tuple_f1(gold, pred) == 1.0 and pred[-1] == [] and all(x["allowed"] for p in pred for x in p)


def test_targets_mask_what_is_not_defined():
    y = J.targets([{"label": "change_pin", "state": "REVERSAL"}, {"label": "exchange_rate"}])
    assert y[J.LABELS.index("change_pin")].tolist() == [-1, 0, 1]
    assert y[J.LABELS.index("exchange_rate")].tolist() == [1, J.MASKED, J.MASKED]
    assert y[J.LABELS.index("request_refund")].tolist() == [0, J.MASKED, J.MASKED]
    with pytest.raises(ValueError):
        J.targets([{"label": "change_pin", "state": "ACTIVE"}, {"label": "change_pin", "state": "REVERSAL"}])


@pytest.mark.parametrize("kind", J.KINDS)
def test_masked_time_and_completion_give_no_gradient(kind):
    out = torch.randn((2, 12, 3) if kind == "reg" else (2, 12, 3, 3), requires_grad=True)
    y = torch.stack([J.targets([{"label": "change_pin", "state": "CONTESTED"}]), J.targets([{"label": "request_refund"}])])
    J.loss_of(kind, out, y, 1.0).backward()
    used = out.grad.abs().reshape(2, 12, 3, -1).sum(-1) > 0
    assert used[:, :, 0].all()
    expected = torch.zeros(2, 12, dtype=torch.bool)
    expected[0, J.LABELS.index("change_pin")] = True
    assert torch.equal(used[:, :, 1], expected) and torch.equal(used[:, :, 2], expected)


@pytest.mark.parametrize("kind", J.KINDS)
def test_a_batch_without_states_or_with_lambda_zero_trains_only_polarity(kind):
    out = torch.randn((1, 12, 3) if kind == "reg" else (1, 12, 3, 3), requires_grad=True)
    for intents, lam in (([], 1.0), ([{"label": "change_pin", "state": "ACTIVE"}], 0.0)):
        loss = J.loss_of(kind, out, J.targets(intents)[None], lam)
        g, = torch.autograd.grad(loss, out)
        assert torch.isfinite(loss) and g[:, :, 0].abs().sum() > 0 and g[:, :, 1:].abs().sum() == 0


@pytest.mark.parametrize("kind", J.KINDS)
def test_padding_does_not_change_the_output(kind):
    model = tiny(kind).eval()
    ids = torch.tensor([[2, 7, 9, 3]])
    padded = torch.tensor([[2, 7, 9, 3, 0, 0, 0]])
    a = model(ids, torch.ones_like(ids))
    b = model(padded, (padded != 0).long())
    assert a.shape == ((1, 12, 3) if kind == "reg" else (1, 12, 3, 3))
    assert torch.allclose(a, b, atol=1e-5)


def test_a_combination_that_is_not_allowed_becomes_the_nearest_allowed_state():
    i = J.LABELS.index("exchange_rate")
    row = np.zeros((3, 3)); row[0] = [.8, .1, .1]; row[1] = [.1, .2, .7]; row[2] = [.1, .8, .1]   # a "not wanted" question
    assert J.state_at("att", row, "exchange_rate", J.DEFAULT["att"]) == ("DEFERRED", False)
    out = perfect("reg", [])[None].copy()
    out[0, i] = [0.9, -0.8, 0.45]                       # want / past / open does not exist; done is nearer than now
    assert J.decode("reg", out, J.DEFAULT["reg"]) == [[{"label": "exchange_rate", "state": "FULFILLED", "allowed": False}]]


def test_not_wanted_counts_as_raised_and_three_is_the_maximum():
    four = [{"label": l, "state": "UNWANTED"} for l in J.LABELS[:4]]
    for kind in J.KINDS:
        out = perfect(kind, four)[None]
        assert (J.raised_score(kind, out)[0] == [1] * 4 + [0] * 8).all()
        assert (J.numbers(kind, out)[0, :4, 0] == -1).all()
        assert len(J.decode(kind, out, J.DEFAULT[kind])[0]) == 3


def test_tuning_moves_the_thresholds_that_help_and_only_those():
    gold = [[{"label": "change_pin", "state": "DEFERRED"}], [{"label": "change_pin", "state": "ACTIVE"}]]
    out = np.stack([perfect("reg", g) for g in gold])
    assert J.tune("reg", out, gold) == (J.DEFAULT["reg"], 1.0)
    out[0, J.LABELS.index("change_pin")] = [0.3, 0.3, 0.0]          # a timid model: tau and t_high must both go down
    th, f1 = J.tune("reg", out, gold)
    assert f1 == 1.0 and th["tau"] <= 0.3 and th["t_high"] < 0.3 and th["c_high"] == 0.5


def test_tuple_f1_needs_intent_and_state():
    gold = [[{"label": "change_pin", "state": "ACTIVE"}, {"label": "exchange_rate", "state": "ACTIVE"}]]
    pred = [[{"label": "change_pin", "state": "UNWANTED"}, {"label": "exchange_rate", "state": "ACTIVE"}]]
    assert J.tuple_f1(gold, pred) == 0.5 and J.tuple_f1([[]], [[]]) == 0.0


@pytest.mark.parametrize("kind", J.KINDS)
def test_save_and_load_give_the_same_output(kind, tmp_path):
    from transformers import BertTokenizerFast
    (tmp_path / "vocab.txt").write_text("\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "my", "card", "pin"]), encoding="utf-8")
    tok = BertTokenizerFast(str(tmp_path / "vocab.txt"))
    model = tiny(kind)
    before = J.predict(model, tok, ["my card", "pin"])
    J.save(model, tok, tmp_path / "m", J.DEFAULT[kind], seed=13)
    again, tok2, meta = J.load(tmp_path / "m", "cpu")
    assert np.allclose(before, J.predict(again, tok2, ["my card", "pin"])) and meta["seed"] == 13 and not again.training
    text = (tmp_path / "m" / "joint.json").read_text().replace("change_pin", "x")
    (tmp_path / "m" / "joint.json").write_text(text)
    with pytest.raises(ValueError):
        J.load(tmp_path / "m", "cpu")


@pytest.mark.parametrize("kind", J.KINDS)
def test_every_parameter_is_trained_once(kind):
    model = tiny(kind)
    slow, fast = J.param_groups(model, 5e-5)
    ids = [id(p) for g in (slow, fast) for p in g["params"]]
    assert sorted(ids) == sorted(id(p) for p in model.parameters()) and len(set(ids)) == len(ids)
    assert slow["lr"] == 5e-5 and fast["lr"] == 1e-3 and len(slow["params"]) == len(list(model.encoder.parameters()))


def test_all_states_have_values():
    assert set(J.VALUES) == set(STATES) and len(set(J.VALUES.values())) == 7


def test_topic_calibration_uses_dev_labels_and_caps_tied_predictions():
    gold = [{"intents": [{"label": J.LABELS[0]}]}, {"intents": []}]
    prob = np.zeros((2, len(J.LABELS)))
    prob[:, 0] = [0.31, 0.29]
    assert J.tune_topic_tau(prob, gold) == 0.30
    # At 0.5 the first three tied labels win. The fourth cannot be selected.
    prob[0, :4] = 0.60
    prob[1, 0] = 0
    assert J.tune_topic_tau(prob, gold) == 0.5
    with pytest.raises(ValueError):
        J.tune_topic_tau(prob[:1], gold)
    with pytest.raises(ValueError):
        J.tune_topic_tau(prob, [{"intents": []}] * 2)
