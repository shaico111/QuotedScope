"""Offline tests for scripts/qs/pipeline.py (no API calls)."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.evaluate import robustness_metrics  # noqa: E402
from scripts.qs import pipeline as P  # noqa: E402

EXP = [{"label": "change_pin", "state": "LATER"}, {"label": "exchange_rate", "state": "NOW"}]
MSG = "I'd like to change my PIN at some point next week. What rate do you use when I pay abroad?"


def test_local_checks_pass_and_fail():
    ok = {"outcome": "ok", "message": MSG, "intents": [
        {"label": "change_pin", "state": "later", "evidence": "change my PIN at some point next week"},
        {"label": "exchange_rate", "state": "NOW", "evidence": "What rate do you use"}]}
    assert P.local_checks(ok, EXP, []) == []                      # state case is normalised
    bad = {**ok, "intents": ok["intents"][:1]}
    assert any("differ" in i for i in P.local_checks(bad, EXP, []))
    assert any("exact quote" in i for i in P.local_checks(
        {**ok, "intents": [{**ok["intents"][0], "evidence": "not in text"}, ok["intents"][1]]}, EXP, []))
    assert P.local_checks(None, EXP, []) == ["output was not valid JSON"]
    assert P.local_checks({"outcome": "infeasible", "reason": "x"}, EXP, [])[0].startswith("INFEASIBLE")
    assert any("source example" in i for i in P.local_checks(ok, EXP, [MSG]))


def test_compare():
    match = {"matters": [{"label": "change_pin", "state": "LATER"}, {"label": "exchange_rate", "state": "now"}],
             "naturalness": "pass"}
    assert P.compare(match, EXP) == []
    assert any("read as NOW" in i for i in P.compare(
        {**match, "matters": [{"label": "change_pin", "state": "NOW"}, match["matters"][1]]}, EXP))
    assert any("did not find" in i for i in P.compare({**match, "matters": match["matters"][:1]}, EXP))
    assert any("outside the assignment" in i for i in P.compare(
        {**match, "matters": match["matters"] + [{"label": "other", "evidence": "x"}]}, EXP))
    assert any("implausible" in i for i in P.compare({**match, "naturalness": "implausible"}, EXP))
    assert P.compare(None, EXP) == ["READER_FAILED"]


def test_specs_keep_a_live_request_and_flip_one_state():
    src = P.load_sources()
    specs = P.build_specs("train", 120, 1, src, families=True) + P.build_specs("dev_eval", 10, 2, src, n_pairs=10)
    for s in specs:
        states = [x["state"] for x in s["intents"]]
        assert len(set(x["label"] for x in s["intents"])) == s["k"]
        assert all(st in P.ALLOWED[P.TOPICS[x["label"]][0]] for x, st in zip(s["intents"], states))
        if s["k"]:
            assert any(st in ("NOW", "LATER") for st in states)
        if "target" in s:
            t = s["target"]
            assert t["old"] != t["new"] and t["new"] in P.ALLOWED[P.TOPICS[t["label"]][0]]
            after = [t["new"] if x["label"] == t["label"] else x["state"] for x in s["intents"]]
            assert any(st in ("NOW", "LATER") for st in after)
        assert all(x["source_id"].startswith("tr-") for x in s["intents"])   # official train split only


def _accepted(msg, exp):
    return {"status": "accepted", "message": msg, "expected": exp, "versions": [], "repaired": False}


def test_export_pairs_reach_the_scorer(tmp_path):
    cf_exp = [{"label": "change_pin", "state": "NOW"}, EXP[1]]
    pair = {"spec": {"spec_id": "dev_eval-c0000", "pool": "dev_eval", "kind": "pair", "k": 2,
                     "target": {"label": "change_pin", "old": "LATER", "new": "NOW"}},
            "base": _accepted(MSG, EXP), "CF": _accepted("Can you help me change my PIN now? And the rate abroad?", cf_exp)}
    std = {"spec": {"spec_id": "dev_eval-s0000", "pool": "dev_eval", "kind": "standard", "k": 2},
           "base": _accepted(MSG, EXP)}
    fam = {"spec": {"spec_id": "train-s0000", "pool": "train", "kind": "standard", "k": 2,
                    "target": {"label": "change_pin", "old": "LATER", "new": "NOW"}},
           "base": _accepted(MSG, EXP), "S": _accepted("reworded", EXP), "CF": _accepted("flipped", cf_exp)}
    man = P.export([pair, std, fam], tmp_path)
    assert man["dev_eval"]["roles"] == {"contrast_a": 1, "contrast_b": 1, "standard": 1}
    assert man["arm_S"]["records"] == man["arm_CF"]["records"] == 2 and man["train_main"]["records"] == 1
    gold = [json.loads(l) for l in open(tmp_path / "dev_eval.jsonl", encoding="utf-8")]
    perfect = [{"record_id": r["record_id"], "label": x["label"], "state": x["state"], "invalid": False}
               for r in gold for x in r["intents"]]
    m = robustness_metrics(gold, perfect)
    assert m["contrast_pair_accuracy"] == {"correct": 1, "n": 1, "acc": 1.0}
    wrong = [dict(p, state="LATER") if p["record_id"].endswith(":CF") and p["label"] == "change_pin" else p
             for p in perfect]
    assert robustness_metrics(gold, wrong)["contrast_pair_accuracy"]["correct"] == 0


def test_partial_family_is_not_exported(tmp_path):
    fam = {"spec": {"spec_id": "train-s0001", "pool": "train", "kind": "standard", "k": 2,
                    "target": {"label": "change_pin", "old": "LATER", "new": "NOW"}},
           "base": _accepted(MSG, EXP), "S": _accepted("reworded", EXP),
           "CF": {"status": "rejected", "message": None, "expected": EXP, "versions": [], "repaired": True}}
    man = P.export([fam], tmp_path)
    assert man["arm_S"]["records"] == man["arm_CF"]["records"] == 0 and man["train_main"]["records"] == 1


def test_review_order_keeps_pairs_apart():
    from scripts.qs.pipeline import review_order
    items = [{"record_id": f"s{i}", "group_id": None} for i in range(57)]
    for g in range(14):
        items += [{"record_id": f"c{g}a", "group_id": f"c{g}"}, {"record_id": f"c{g}b", "group_id": f"c{g}"}]
    for seed in range(20):
        order = review_order(items, seed=seed)
        assert sorted(r["record_id"] for r in order) == sorted(r["record_id"] for r in items)
        pos = {}
        for i, r in enumerate(order):
            if r["group_id"]:
                pos.setdefault(r["group_id"], []).append(i)
        assert min(abs(a - b) for a, b in pos.values()) >= len(items) // 2 - 10


def test_apply_curation_holds_out_unread():
    from scripts.qs.pipeline import apply_curation
    dev = [{"record_id": "s1", "group_id": None}, {"record_id": "s2", "group_id": None},
           {"record_id": "c1a", "group_id": "c1"}, {"record_id": "c1b", "group_id": "c1"},
           {"record_id": "c2a", "group_id": "c2"}, {"record_id": "c2b", "group_id": "c2"}]
    cur = {"reviewed": ["s1", "c1a", "c1b", "c2a"], "rejected": {"c1a": "bad"}}
    kept, unread = apply_curation(dev, cur)
    assert [r["record_id"] for r in kept] == ["s1"]          # c1 rejected whole, c2 half unread, s2 unread
    assert unread == ["c2b", "s2"]
    assert apply_curation(dev, None) == ([], sorted(r["record_id"] for r in dev))
