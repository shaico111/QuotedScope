"""Offline tests for experiments/generation_pilot (no API calls)."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.generation_pilot import pilot as G  # noqa: E402
from scripts.qs.labels_v2 import STATES  # noqa: E402

ROWS = G.load()


class Fake:
    """Returns one text and a reading; the first reading can miss a matter."""
    def __init__(self, s, bad=0, label=None):
        self.s, self.bad, self.label, self.prompts = s, bad, label, []

    def call(self, op, role, prompt):
        self.prompts.append((op, prompt[1]["content"]))
        return {"outcome": "ok", "message": "You said no to this last week and I would like it put right please."}

    def read(self, op, message):
        drop, self.bad = self.bad > 0, self.bad - 1
        out = []
        for x in self.s["old_assignment"]["intents"][drop:]:
            p, t, c = STATES[x["state"]]
            out.append({"label": x["label"], "polarity": p, "time": t, "completion": c, "evidence": message, "topic": "stated",
                        "refusal": "You said no to this" if c == "refused" else "", "refused_by": "bank" if c == "refused" else ""})
        return {"matters": out, "naturalness": "questionable"}


def test_situations_and_new_prompt_hold_no_names_hints_or_usual_words():
    G.check(ROWS)
    bad = copy.deepcopy(ROWS)
    bad[0]["card"]["facts"] += " They ask about the exchange rate."
    with pytest.raises(AssertionError):
        G.check(bad)


def test_both_arms_get_the_same_facts():
    for s in ROWS:
        for arm in G.ARMS:
            assert G.card_text(s["card"]) in G.first_prompt(s, arm)[1]["content"]
        assert s["old_assignment"]["intents"][0]["label"] in G.first_prompt(s, "old")[1]["content"]


@pytest.mark.parametrize("arm", G.ARMS)
def test_one_repair_and_word_checks_do_not_reject(arm):
    s = ROWS[1]
    r = G.one(Fake(s), s, arm)
    assert r["reader_agrees"] and r["first_attempt_ok"] and r["versions"][0]["word_checks"]
    fake = Fake(s, bad=1)
    r = G.one(fake, s, arm)
    assert r["reader_agrees"] and not r["first_attempt_ok"] and len(r["versions"]) == 2
    r = G.one(Fake(s, bad=2), s, arm)
    assert not r["reader_agrees"] and len(r["versions"]) == 2


def test_repair_of_the_new_arm_names_no_topic():
    for s in ROWS:
        issues = [f"the reader did not find the matter `{x['label']}` (x)" for x in s["old_assignment"]["intents"]]
        text = G.repair_prompt(s, "new", "text", [*issues, "the reader found an unintended matter `exchange_rate` (x)"])[1]["content"]
        assert not any(label in text for label in G.USUAL) and all(G.neutral(p) in text for p in s["plain_matters"])
        assert not any(G.re.search(usual, text, G.re.I) for usual in G.USUAL.values())


def test_generation_needs_the_right_approval():
    assert G.fingerprint(ROWS) == G.fingerprint(G.load())
    changed = copy.deepcopy(ROWS)
    changed[3]["card"]["facts"] += " More."
    assert G.fingerprint(changed) != G.fingerprint(ROWS)
    with pytest.raises(PermissionError):
        G.generate(ROWS, "approved")


@pytest.mark.parametrize("valid,prefer,usual,expected", [(12, "new", True, "go on"), (12, "old", True, "stop: no real"), (12, "new", False, "stop: no real"),
                                                         (9, "new", True, "fix the prompt"), (7, "new", True, "stop")])
def test_decision(valid, prefer, usual, expected):
    side = G.sides(ROWS)
    assert sum(v[0] == "old" for v in side.values()) == 6
    words = "exchange rate, top up, countries"
    res = [{"id": s["id"], "arm": a, "message": words if a == "old" and usual else "x", "reader_agrees": True, "first_attempt_ok": True,
            "versions": [{"issues": []}]}
           for s in ROWS for a in G.ARMS]
    natural = {i: side[i].index(prefer) + 1 for i in side}
    meaning = {(s["id"], n): "no" if side[s["id"]][n - 1] == "new" and k >= valid else "yes" for k, s in enumerate(ROWS) for n in (1, 2)}
    out = G.decide(ROWS, res, natural, meaning)
    assert out["decision"].startswith(expected) and out["new"]["valid"] == valid
    if expected == "stop":
        assert out["decision"] == "stop"


def test_a_wrong_message_cannot_win_on_style():
    side = G.sides(ROWS)
    res = [{"id": s["id"], "arm": a, "message": "x", "reader_agrees": a == "new", "first_attempt_ok": True,
            "versions": [{"issues": ["bad"]}, {"issues": []}]} for s in ROWS for a in G.ARMS]
    natural = {i: side[i].index("new") + 1 for i in side}
    meaning = {(i, n): "yes" if side[i][n - 1] == "new" else "no" for i in side for n in (1, 2)}
    out = G.decide(ROWS, res, natural, meaning)
    assert out["more_natural"] == {"old": 0, "new": 0, "same": 0, "pairs_with_both_valid": 0}
    assert out["old"]["attempts"] == 24 and len(out["old"]["rejected_attempts"]) == 12


def test_one_cap_for_all_versions(tmp_path, monkeypatch):
    monkeypatch.setattr(G.v1, "OUT", tmp_path)
    old = tmp_path / f"{G.NAME}_older"
    old.mkdir()
    (old / "calls.jsonl").write_text('{"cost_usd": 0.3}\n{"cost_usd": 0.25}\n', encoding="utf-8")
    assert G.spent_before() == pytest.approx(0.55) and G.folder() != old
    with pytest.raises(PermissionError, match="all versions"):
        G.generate(ROWS, G.fingerprint(ROWS))


def test_empty_messages_do_not_count_as_fewer_usual_words():
    side = G.sides(ROWS)
    res = [{"id": s["id"], "arm": a, "message": "exchange rate, top up, countries" if a == "old" or k < 10 else " ", "reader_agrees": True,
            "first_attempt_ok": True, "versions": [{"issues": []}]} for k, s in enumerate(ROWS) for a in G.ARMS]
    natural, meaning = {i: side[i].index("new") + 1 for i in side}, {(i, n): "yes" for i in side for n in (1, 2)}
    out = G.decide(ROWS, res, natural, meaning)
    assert out["old"]["usual_words"] == out["new"]["usual_words"] and out["decision"].startswith("stop: no real")
    assert out["new"]["valid"] == 10 and set(out["new"]["failed"].values()) == {"no message"}


def test_too_few_valid_pairs_are_inconclusive():
    side = G.sides(ROWS)
    res = [{"id": s["id"], "arm": a, "message": "exchange rate" if a == "old" else "x", "reader_agrees": True, "first_attempt_ok": True,
            "versions": [{"issues": []}]} for s in ROWS for a in G.ARMS]
    meaning = {(s["id"], n): "no" if side[s["id"]][n - 1] == "old" and k >= 7 else "yes" for k, s in enumerate(ROWS) for n in (1, 2)}
    out = G.decide(ROWS, res, {i: side[i].index("new") + 1 for i in side}, meaning)
    assert out["new"]["valid"] == 12 and out["decision"].startswith("inconclusive")


def test_reviewed_cards_and_their_prompts():
    card = {s["id"]: s["card"] for s in ROWS}
    assert {i for i, c in card.items() if not c["other_context"]} == {"GP03", "GP05", "GP07", "GP08", "GP11", "GP12"}
    assert "monthly fee" in card["GP06"]["facts"] and "shut their account" in card["GP06"]["facts"]
    for s in ROWS:
        issues = [f"the reader did not find the matter `{x['label']}` (x)" for x in s["old_assignment"]["intents"]]
        for arm in G.ARMS:
            for prompt in (G.first_prompt(s, arm), G.repair_prompt(s, arm, "text", issues)):
                text = prompt[1]["content"]
                assert s["card"]["facts"] in text and ("Also true:" in text) == bool(s["card"]["other_context"])
