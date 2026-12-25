"""Offline tests for scripts/qs/pipeline_v2.py (no API calls)."""
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import pipeline as v1  # noqa: E402
from scripts.qs import pipeline_v2 as P  # noqa: E402
from scripts.qs.labels_v2 import ACTION, ALLOWED, QUIET, STATES, TRANSITIONS, TYPE_OF  # noqa: E402

SRC = pd.DataFrame([{"source_id": f"tr-{lab}-{i}", "pool": "train", "label": lab, "text": f"example {i} {lab}"}
                    for lab in TYPE_OF for i in range(5)])
EXP = [{"label": "request_refund", "state": "CONTESTED", "refusal": "said_no", "protest": "disagrees"}]
MSG = "You turned my refund down last week and I don't accept that. Please look at it again."
GOOD = {"outcome": "ok", "message": MSG, "intents": [{"label": "request_refund", "evidence": MSG[:58]}]}
READ = {"matters": [{"label": "request_refund", "polarity": "want", "time": "now", "completion": "refused",
                     "evidence": MSG, "refusal": "You turned my refund down",
                     "topic": "stated", "refused_by": "bank"}],
        "naturalness": "pass"}


@pytest.fixture(scope="module")
def specs():
    return P.build_specs("train", 360, 3, SRC, families=360)


def test_specs_follow_the_quotas(specs):
    cells = Counter((x["label"], x["state"]) for s in specs for x in s["intents"])
    allowed = {(lab, st) for lab, kind in TYPE_OF.items() for st in ALLOWED[kind]}
    assert set(cells) == allowed and len(allowed) == 66
    assert min(n for (_, st), n in cells.items() if st in ("CONTESTED", "REFUSED_CLOSED", "REVERSAL")) >= 10
    edges = Counter(frozenset((s["target"]["old"], s["target"]["new"])) for s in specs if "target" in s)
    assert set(edges) == {frozenset(t) for t in TRANSITIONS}
    assert max(edges.values()) <= 0.2 * sum(edges.values())
    pairs = Counter(p for s in specs for p in combinations(sorted(x["label"] for x in s["intents"]), 2))
    assert len(pairs) == 66 and max(pairs.values()) <= 3 * min(pairs.values())
    assert sum(s["opening"] == "greeting" for s in specs) / len(specs) <= 0.35


def test_specs_have_a_reason_and_few_quiet_matters(specs):
    for s in specs:
        states = [x["state"] for x in s["intents"]]
        assert len({x["label"] for x in s["intents"]}) == s["k"] == len(states)
        assert P.has_reason(states) and sum(st in QUIET for st in states) <= (2 if s["k"] == 3 else 1)
        if "target" in s:
            child = P.child_intents(s)
            changed = [(a["state"], b["state"]) for a, b in zip(s["intents"], child) if a["state"] != b["state"]]
            assert changed == [(s["target"]["old"], s["target"]["new"])]
            assert P.has_reason([x["state"] for x in child])
            assert not P.contradicts([(x["label"], x["state"]) for x in child])
        assert not P.contradicts([(x["label"], x["state"]) for x in s["intents"]])


def test_prompts_hide_state_names_and_the_reader_is_blind(specs):
    for s in specs:
        prompts = [P.writer_prompt(s), P.repair_prompt("text", s["intents"], ["issue"])]
        if "target" in s:
            prompts += [P.edit_prompt("text", s, m, i) for m, i in (("S", s["intents"]), ("CF", P.child_intents(s)))]
        for p in prompts:
            assert not any(st in p[1]["content"] for st in STATES)
    p = P.reader_prompt("hello")[1]["content"]
    assert not any(st in p for st in STATES) and all(a in p for a in ACTION.values())


def test_local_checks():
    assert P.local_checks(GOOD, EXP, []) == []
    quote = lambda q: {**GOOD, "intents": [{"label": "request_refund", "evidence": q}]}  # noqa: E731
    assert any("refusal" in i for i in P.local_checks(quote("Please look at it again."), EXP, []))
    assert any("exact quote" in i for i in P.local_checks(quote("not in the text"), EXP, []))
    assert P.local_checks(quote("You turned my refund down ... I don’t accept that"), EXP, []) == []
    assert any("differ" in i for i in P.local_checks({**GOOD, "intents": []}, EXP, []))
    assert any("source example" in i for i in P.local_checks(GOOD, EXP, [MSG]))
    assert any("another script" in i for i in P.local_checks({**GOOD, "message": MSG + " رفض"}, EXP, []))
    assert P.local_checks(None, EXP, []) == ["output was not valid JSON"]
    assert P.local_checks({"outcome": "infeasible"}, EXP, [])[0].startswith("INFEASIBLE")


def test_families_count_only_messages_with_a_matter():
    for wanted in (20, 1000):
        specs = P.build_specs("train", 60, 5, SRC, families=wanted)
        eligible = sum(s["k"] > 0 for s in specs)
        assert sum("target" in s for s in specs) == min(wanted, eligible)


def test_the_full_run_waits_for_both_approvals():
    specs = [{"pool": "train", "spec_id": i} for i in range(305)] + [{"pool": "dev_eval", "spec_id": -1}]
    tenth = P.gated(specs, "tenth", "")
    assert len(tenth) == 31 and {s["pool"] for s in tenth} == {"train"}
    for who in ("", "Shai", "Liza"):
        with pytest.raises(PermissionError):
            P.gated(specs, "all", who)
    assert P.gated(specs, "all", "Shai and Liza") == specs


def test_only_a_dropped_refusal_asks_for_both_facts():
    dropped = P.describe({"label": "change_pin", "state": "REFUSED_CLOSED", "refusal": "said_no", "give_up": "other_way"})
    contested = P.describe({"label": "change_pin", "state": "CONTESTED", "refusal": "said_no", "protest": "disagrees"})
    assert "must say both things" in dropped and "must say both things" not in contested


def test_no_wording_marks_a_state():
    rows = [x for spec in P.build_specs("train", 300, 31, SRC, families=200) for x in spec["intents"]]
    for state, ways in P.WAYS.items():
        used = Counter(P._way(x) for x in rows if x["state"] == state)
        assert len(used) >= len(ways) and max(used.values()) < 0.35 * sum(used.values()), state
    x = next(x for x in rows if x["state"] == "CONTESTED")
    assert P._way(x) != P._way({**x, "reworded": 1})


def test_an_edit_may_change_only_the_target():
    old = "Hi there. My PIN was changed, thanks. You refused the refund, so please pay it."
    reading = {"matters": [{"label": "change_pin", "evidence": "My PIN was changed"},
                           {"label": "request_refund", "evidence": "You refused the refund"}]}
    lost = lambda new, target="change_pin": P.changed_elsewhere(old, new, reading, target)  # noqa: E731
    assert lost("Please change my PIN. You refused the refund, so please pay it.") == []
    assert lost("Please change my PIN. You rejected the refund, so please pay it.") == ["You refused the refund, so please pay it."]
    assert lost("Hi there. My PIN was changed, thanks. Please refund me.", "request_refund") == []
    assert lost("My PIN was changed, thanks. Please refund me.", "request_refund") == ["Hi there."]
    shared = {"matters": [{"label": "change_pin", "evidence": "change my PIN"}, {"label": "request_refund", "evidence": "refund me"}]}
    one = "Please change my PIN and refund me."
    assert P.changed_elsewhere(one, "Don't touch my PIN, but refund me.", shared, "change_pin") == []
    assert P.changed_elsewhere(one, "Don't touch my PIN, but pay me back.", shared, "change_pin") == ["refund me"]


def test_an_unquoted_sentence_belongs_to_the_matter_before_it():
    """Messages 58 and 60 of the first ten percent: the follow-on about the address was reworded and nobody noticed."""
    old = "Hi, you won’t change my address. Please get that sorted anyway. Also, the ATM paid too little. It annoys me."
    reading = {"matters": [{"label": "edit_personal_details", "evidence": "you won’t change my address"},
                           {"label": "wrong_amount_of_cash_received", "evidence": "the ATM paid too little"}]}
    assert P.protected(old, reading, "wrong_amount_of_cash_received") == ["Hi, you won’t change my address.", "Please get that sorted anyway."]
    assert P.protected(old, reading, "edit_personal_details") == ["Also, the ATM paid too little.", "It annoys me."]
    assert P.protected(old, {"matters": reading["matters"][:1]}, "edit_personal_details") == []


def test_the_quote_names_the_action_and_the_solution():
    def issues(label, state, text):
        pol, time, done = STATES[state]
        m = {"label": label, "evidence": text, "topic": "stated", "polarity": pol, "time": time, "completion": done,
             "refusal": text if done == "refused" else "", "refused_by": "bank" if done == "refused" else ""}
        return P.compare({"matters": [m], "naturalness": "pass"}, [{"label": label, "state": state}], text)
    assert "does not name the action" in issues("activate_my_card", "REFUSED_CLOSED", "You said no to my new card, fair enough.")[0]
    assert issues("activate_my_card", "REFUSED_CLOSED", "You said no to activating my new card, fair enough.") == []
    assert "solved" in issues("wrong_amount_of_cash_received", "FULFILLED", "The ATM paid out too little, that's clear now.")[0]
    assert issues("wrong_amount_of_cash_received", "FULFILLED", "The ATM paid out too little, but you fixed it.") == []


def test_a_review_remark_rewrites_only_that_text(tmp_path, monkeypatch):
    monkeypatch.setattr(v1, "OUT", tmp_path)
    notes = tmp_path / "notes.json"
    notes.write_text(json.dumps([{"item_id": "x", "message": MSG, "note": "too stiff"}]), encoding="utf-8")
    monkeypatch.setattr(P, "NOTES_FILE", notes)
    better, prompts = {**GOOD, "message": MSG + " Thank you."}, []

    def fake(self, op, role, messages):
        prompts.append(messages[-1]["content"])
        return READ if role == "reader" else better if ":review" in op else GOOD

    monkeypatch.setattr(P.Run, "call", fake)
    t = P.Run("t").make_message("x", [{"content": "go"}], EXP, [])
    assert t["message"].endswith("Thank you.") and len(t["versions"]) == 2 and any("too stiff" in p for p in prompts)
    assert P.Run("t").make_message("y", [{"content": "go"}], EXP, [])["message"] == MSG


def test_a_failure_without_the_bank_is_not_a_refusal():
    m = {**READ["matters"][0], "label": "activate_my_card", "time": "past"}
    exp = [{"label": "activate_my_card", "state": "REFUSED_CLOSED"}]
    for text, ok in (("The card couldn’t be activated because my passport had expired, fair enough.", False),
                     ("You told me the card couldn’t be activated, fair enough.", True),
                     ("You refused to activate it because it couldn’t be activated online, fair enough.", True),
                     ("I asked for the card. My request to activate it was turned down, fair enough.", True)):
        quote = "turned down" if "turned" in text else "couldn’t be activated"
        r = {"matters": [{**m, "evidence": text, "refusal": quote}], "naturalness": "pass"}
        assert (P.compare(r, exp, text) == []) is ok, text


def test_quotes_keep_order_and_negation():
    text = "I asked for a refund but it was never approved. My receipt is valid."
    assert P._in_text("I asked for a refund", text) and P._in_text("a refund ... it was never approved", text)
    assert not P._in_text("I asked for a refund ... approved", text)         # drops "never"
    assert not P._in_text("My receipt ... a refund", text)                   # wrong order
    assert not P._in_text("The bank said no.", text) and not P._in_text("", text) and not P._in_text(None, text)


def test_emoji_is_allowed_and_other_scripts_are_not():
    msg = "Could I top up twice a day please? 🤔"
    assert P.local_checks({"message": msg, "intents": []}, [], []) == []
    assert P.local_checks({"message": msg + " رفض", "intents": []}, [], [])


def test_unusable_readings_are_never_accepted():
    """The case from the external review: a refusal that nobody stated, with an invented quote."""
    msg, m = "My receipt is valid. Please refund the second order.", READ["matters"][0]
    fake = {**m, "evidence": "Please refund the second order.", "refusal": "The bank said no."}
    assert not P.valid_reading({"matters": [fake], "naturalness": "pass"}, msg)
    assert P.valid_reading(READ, MSG)
    assert not P.valid_reading({"matters": READ["matters"]}, MSG)                                 # naturalness missing
    assert not P.valid_reading({**READ, "naturalness": "great"}, MSG)
    for change in ({"evidence": "invented"}, {"refusal": ""}, {"time": "soon"}):
        assert not P.valid_reading({**READ, "matters": [{**m, **change}]}, MSG)
    real = "The bank won’t reimburse me. Please reconsider."
    ok = {**m, "evidence": "Please reconsider.", "refusal": "The bank won't reimburse me."}
    assert P.valid_reading({"matters": [ok], "naturalness": "pass"}, real)
    assert P.compare({"matters": READ["matters"]}, EXP)                    # compare alone does not accept it either


def test_changed_prompt_is_not_served_from_the_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(v1, "OUT", tmp_path)
    keys = []
    monkeypatch.setattr(v1.Run, "call", lambda self, op, role, messages: keys.append(op))
    run = P.Run("t")
    for text in ("a", "a", "b"):
        run.call("x:write", "writer", [{"role": "user", "content": text}])
    assert keys[0] == keys[1] != keys[2]


def test_an_edit_that_changes_nothing_is_rejected(tmp_path, monkeypatch):
    """The case from the second external review: the same text left the export with two different states."""
    monkeypatch.setattr(v1, "OUT", tmp_path)
    copy = {**GOOD, "message": "  " + MSG.upper().replace(".", " !")}
    monkeypatch.setattr(P.Run, "call", lambda self, op, role, messages: copy if role == "writer" else READ)
    monkeypatch.setattr(P, "local_checks", lambda *a: [])
    t = P.Run("t").make_message("x:CF", [], EXP, [], original=MSG)
    assert t["status"] == "rejected" and "same text" in t["versions"][0]["issues"][0]
    assert not P.same_text("Please do cancel it", "Please do not cancel it")
    assert not P.same_text("Please cancel it", "Please cancel it on Friday")


def test_a_refusal_needs_words_that_refuse_and_the_bank_as_speaker():
    m = READ["matters"][0]
    receipt = {**READ, "matters": [{**m, "evidence": "Please refund the second order.", "refusal": "My receipt is valid."}]}
    assert P.valid_reading(receipt, "My receipt is valid. Please refund the second order.")     # the quotes are real ...
    assert "bank itself refused" in P.compare(receipt, EXP)[0]                                    # ... but nobody refused
    assert "bank itself refused" in P.compare({**READ, "matters": [{**m, "refused_by": "other"}]}, EXP)[0]
    assert not P.valid_reading({**READ, "matters": [{**m, "refused_by": ""}]}, MSG)
    for words in ("you said the charge was valid", "the bank found the amount correct", "I was told it can’t be done", "your branch said no"):
        assert P.REFUSAL_WORDS.search(words), words
    assert not P.REFUSAL_WORDS.search("My receipt is valid")


def test_a_guessed_topic_is_not_accepted():
    m = READ["matters"][0]
    assert "could be about something else" in P.compare({**READ, "matters": [{**m, "topic": "guessed"}]}, EXP)[0]
    assert not P.valid_reading({**READ, "matters": [{**m, "topic": None}]}, MSG)


def test_compare_maps_dimensions_to_states():
    assert P.compare(READ, EXP) == []
    for dim, value in (("completion", "open"), ("time", "past"), ("time", "unclear"), ("polarity", "maybe"),
                       ("polarity", "not_want")):
        issues = P.compare({**READ, "matters": [{**READ["matters"][0], dim: value}]}, EXP)
        assert len(issues) == 1 and "should be want / now / refused" in issues[0]
    assert "did not find" in P.compare({**READ, "matters": []}, EXP)[0]
    extra = [*READ["matters"], {"label": "other", "evidence": "x"}, {"label": "change_pin"}]
    assert len(P.compare({**READ, "matters": extra}, EXP)) == 2
    assert P.compare({**READ, "naturalness": "implausible"}, EXP) and P.compare({**READ, "naturalness": "questionable"}, EXP)
    assert P.compare(None, EXP) == ["READER_FAILED"]


def test_run_repairs_once_and_exports_pairs(tmp_path, monkeypatch):
    """A fake writer and reader go through the whole loop; the first reading of the base is wrong."""
    monkeypatch.setattr(v1, "OUT", tmp_path)
    spec = {"spec_id": "r2-dev_eval-c0000", "pool": "dev_eval", "kind": "pair", "k": 1, "style": "short email",
            "tone": "neutral", "opening": "direct", "directness": "direct", "link": None, "zero_kind": None,
            "intents": [{**EXP[0], "source_id": "a", "source_text": "unrelated"}],
            "target": {"label": "request_refund", "old": "CONTESTED", "new": "REFUSED_CLOSED",
                       "refusal": "said_no", "give_up": "accepts"}}
    ops = []
    edited = {**GOOD, "message": MSG + " I will leave it there."}

    def fake(self, op_id, role, messages):
        ops.append(op_id)
        if role == "writer":
            return edited if ":CF:" in op_id else GOOD
        time = "past" if ":CF:" in op_id else "later" if op_id.endswith("v0") else "now"
        return {**READ, "matters": [{**READ["matters"][0], "time": time}]}

    monkeypatch.setattr(P.Run, "call", fake)
    results = P.Run("t").run([spec], progress=False)
    assert results[0]["base"]["repaired"] and results[0]["CF"]["status"] == "accepted"
    assert sum(o.endswith(":repair") for o in ops) == 1
    man = v1.export(results, tmp_path / "data")
    assert man["dev_eval"]["roles"] == {"contrast_a": 1, "contrast_b": 1}
    rows = [json.loads(line) for line in open(tmp_path / "data" / "dev_eval.jsonl", encoding="utf-8")]
    assert [r["intents"][0]["state"] for r in rows] == ["CONTESTED", "REFUSED_CLOSED"]


def test_test_sources_need_an_explicit_request_and_are_spread():
    if not (v1.ROOT / "data" / "raw" / "data" / "test-00000-of-00001.parquet").exists():
        pytest.skip("BANKING77 is not downloaded")
    train, test = v1.load_sources(), v1.load_sources(split="test")
    assert not set(train["source_id"]) & set(test["source_id"])
    assert set(test["pool"]) == {"standard", "contrast", "human", "reserve"}
    specs = P.build_specs("test", 60, 5, test.assign(pool="test"), spread=True)
    used = [x["source_id"] for s in specs for x in s["intents"]]
    assert len(used) == len(set(used)) and set(used) <= set(test["source_id"])
