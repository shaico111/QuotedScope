import torch  # noqa: F401  before scikit-learn on Windows
import numpy as np

from scripts.qs import score_v2 as S
from scripts.qs import words as W


def test_only_interactions_let_a_word_mean_different_things_per_topic():
    # "alpha" means FULFILLED for one topic and ACTIVE for the other: no single weight per word can say this
    rows = [("alpha now", "change_pin", "FULFILLED"), ("beta now", "change_pin", "ACTIVE"),
            ("alpha now", "request_refund", "ACTIVE"), ("beta now", "request_refund", "FULFILLED")] * 5
    texts, labels, states = map(list, zip(*rows))
    right = {k: np.mean([a == b for a, b in zip(W.States(k).fit(texts, labels, states).predict(texts, labels), states)]) for k in W.KINDS}
    assert right["interaction"] == 1.0 and right["plain"] < 1.0


def test_states_not_allowed_for_the_topic_are_never_predicted():
    m = W.States("plain").fit(["please undo it", "undo it now", "tell me now", "tell me please"],
                              ["change_pin", "change_pin", "exchange_rate", "exchange_rate"], ["REVERSAL", "REVERSAL", "ACTIVE", "ACTIVE"])
    assert m.predict(["undo it now"], ["exchange_rate"]) == ["ACTIVE"]


def test_the_two_pair_measures_differ_when_another_matter_is_wrong():
    def rec(i, role, a, b):
        return {"record_id": i, "message": "", "group_id": "g", "role": role, "changed_label": "change_pin",
                "intents": [{"label": "change_pin", "state": a}, {"label": "exchange_rate", "state": b}]}
    gold = [rec("1", "contrast_a", "ACTIVE", "ACTIVE"), rec("2", "contrast_b", "DEFERRED", "ACTIVE")]
    pred = [rec("1", None, "ACTIVE", "DEFERRED"), rec("2", None, "DEFERRED", "ACTIVE")]
    assert S.changed_units(gold, pred)[0].tolist() == [1.0] and S.pair_units(gold, pred)[0].tolist() == [0.0]
    pred[1]["intents"][0]["state"] = "ACTIVE"
    assert S.changed_units(gold, pred)[0].tolist() == [0.0]
