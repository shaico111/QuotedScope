"""Offline tests for the LLM baselines: nothing is downloaded or paid."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.qs import llm  # noqa: E402
from scripts.qs.openrouter import Result  # noqa: E402

EXAMPLE = {"message": "m", "intents": [{"label": "change_pin", "state": "REVERSAL"}, {"label": "exchange_rate", "state": "ACTIVE"}]}


@pytest.mark.parametrize("prompt", llm.PROMPTS)
def test_example_answers_read_back_as_the_label(prompt):
    assert llm.row("a", llm.answer(EXAMPLE, prompt)) == {"record_id": "a", "intents": EXAMPLE["intents"], "invalid": False}
    chat = llm.messages("hello", prompt, [EXAMPLE])
    assert [m["role"] for m in chat] == ["system", "user", "assistant", "user"] and "hello" in chat[-1]["content"]


def test_bad_answers_are_invalid_and_other_is_dropped():
    one = lambda *m: json.dumps({"matters": list(m)})  # noqa: E731
    pin = {"label": "change_pin", "state": "ACTIVE"}
    assert llm.row("a", one(pin, {"label": "other", "state": "ACTIVE"}))["intents"] == [pin]
    assert not llm.row("a", '```json\n{"matters": []}\n```')["invalid"]
    for bad in (None, "", "no", "[]", one(pin, pin), one({"label": "loan", "state": "ACTIVE"}), one({"label": "exchange_rate", "state": "REVERSAL"}),
                one({"label": "change_pin", "polarity": "not_want", "time": "later", "completion": "refused"}), one({"label": "change_pin"}), one("x")):
        assert llm.row("a", bad)["invalid"], bad


def test_calls_are_replayed_and_failures_are_not_scored(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "CALLS", tmp_path / "calls.jsonl")
    paid = []
    def chat(messages, *, record_id, **k):
        paid.append(record_id)
        return Result(record_id != "bad", "{}", "stop", None, None, 1, 1, 0.0, 0, error="x" if record_id == "bad" else None)
    monkeypatch.setattr(llm.openrouter, "chat", chat)
    chats = {"a": llm.messages("1", "states"), "b": llm.messages("2", "states")}
    llm.ask_haiku(chats, "off", "t"); llm.ask_haiku(chats, "off", "t")
    assert sorted(paid) == ["a", "b"]
    llm.ask_haiku(chats, "medium", "t")
    assert len(paid) == 4                                         # another setting is another call
    with pytest.raises(RuntimeError):
        llm.ask_haiku({"bad": llm.messages("3", "states")}, "off", "t")
