"""Offline regression checks for future LLM evaluations, the public CLI and staged decoding."""
import hashlib
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import predict  # noqa: E402
from scripts.qs import llm  # noqa: E402
from scripts.qs.openrouter import Result  # noqa: E402


def answer(*items):
    return json.dumps({"matters": items})


PIN = {"label": "change_pin", "state": "ACTIVE"}
RATE = {"label": "exchange_rate", "state": "ACTIVE"}
CARD = {"label": "activate_my_card", "state": "ACTIVE"}
OTHER = {"label": "other", "state": "ACTIVE"}


@pytest.mark.parametrize("text,reason", [
    (None, "missing"), ("   ", "blank"), (False, "type"), ("[]", "schema"),
    ('{"matters": [], "matters": []}', "json"),
    ('{"matters":[{"label":"change_pin","state":"ACTIVE","state":"ACTIVE"}]}', "json"),
    (answer(PIN) + " OK", "json"), (answer(1), "type"), (answer({"label": []}), "type"),
    (answer({"label": "change_pin", "state": {}}), "type"),
    (answer({"label": "other"}), "schema"), (answer(dict(OTHER, state="UK")), "state"),
    (answer(dict(PIN, time="now")), "schema"), (answer(PIN, PIN), "duplicate"),
    (answer(OTHER, OTHER), "duplicate"), (answer(dict(RATE, state="REVERSAL")), "state"),
    (answer(PIN, RATE, CARD, OTHER), "over_cap"), (answer(dict(PIN, label="loan")), "unknown_label"),
])
def test_invalid_reply_is_never_a_valid_empty_prediction(text, reason):
    assert llm.row_v2("a", text) == {"record_id": "a", "intents": [], "invalid": True, "invalid_reason": reason}


def test_historical_parser_and_strict_policy_are_separate():
    for text in (answer(PIN, RATE, CARD, dict(PIN, label="cancel_transfer")), "~~~" + answer() + "~~~"):
        assert not llm.row("a", text)["invalid"]
        assert llm.row_v2("a", text)["invalid"]
    assert llm.row("a", answer({"label": []}))["invalid"]
    assert llm.row_v2("a", answer()) == {"record_id": "a", "intents": [], "invalid": False}
    assert llm.row_v2("a", answer(PIN, RATE, OTHER))["intents"] == [PIN, RATE]
    assert llm.row_v2("a", answer(PIN, RATE, CARD))["intents"] == [PIN, RATE, CARD]
    assert llm.row_v2("a", answer(PIN), prompt="guide")["invalid"]
    guide = llm.answer({"intents": [PIN, RATE]}, "guide")
    assert llm.row_v2("a", guide, prompt="guide")["intents"] == [PIN, RATE]


@pytest.mark.parametrize("finish,content", [("length", answer()), (None, answer()), ("stop", None)])
def test_incomplete_haiku_call_blocks_scoring_and_paid_retries(tmp_path, monkeypatch, finish, content):
    monkeypatch.setattr(llm, "CALLS", tmp_path / "calls.jsonl")
    paid = []

    def fake_chat(messages, **kwargs):
        assert not kwargs["retry_transient"]
        paid.append(messages)
        return Result(True, content, finish, None, None, 1, 1, 0.0, 0)

    monkeypatch.setattr(llm.openrouter, "chat", fake_chat)
    chats = {"a": llm.messages("1", "states")}
    with pytest.raises(RuntimeError, match="incomplete"):
        llm.ask_haiku_rows(chats, "off", "test")
    chats["b"] = llm.messages("2", "states")
    with pytest.raises(RuntimeError, match="incomplete"):
        llm.ask_haiku_rows(chats, "off", "test")
    assert paid == [chats["a"]]


def test_qwen_generated_eos_only_and_private_log(tmp_path):
    import numpy as np

    class Batch(dict):
        def to(self, device):
            return self

    class Tokenizer:
        def apply_chat_template(self, *args, **kwargs):
            return "input"

        def __call__(self, *args, **kwargs):
            return Batch(input_ids=np.array([[1, 9], [1, 9]]))

        def batch_decode(self, tokens, **kwargs):
            return [answer(), answer()]

    qwen = llm.Qwen.__new__(llm.Qwen)
    qwen.tok = Tokenizer()
    qwen.torch = SimpleNamespace(no_grad=nullcontext)
    qwen.model = SimpleNamespace(device="cpu", generation_config=SimpleNamespace(eos_token_id=[9, 10]),
                                 config=SimpleNamespace(_commit_hash="fixture"),
                                 generate=lambda **kwargs: np.array([[1, 9, 5, 10], [1, 9, 5, 6]]))
    chats = {"ok": [], "cut": []}
    assert qwen.ask(chats) == {"ok": answer(), "cut": answer()}
    log = tmp_path / "qwen.jsonl"
    rows = qwen.ask_rows(chats, prompt="states", log=log)
    assert not rows["ok"]["invalid"] and rows["cut"]["invalid_reason"] == "incomplete"
    assert [json.loads(line)["finish_reason"] for line in log.read_text().splitlines()] == ["stop", "length"]
    with pytest.raises(FileExistsError):
        qwen.ask_rows(chats, log=log)


@pytest.mark.parametrize("name,metadata", [
    ("att0_CF_13", {"kind": "att"}), ("changed", {"kind": "att", "lam": 0}),
    ("renamed", {"kind": "att", "task": "topics_only"}), ("model", {"kind": "att0"}),
])
def test_att0_refused_before_torch_or_model_load(tmp_path, name, metadata):
    model = tmp_path / name
    model.mkdir()
    (model / "joint.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="att0"):
        predict.read("message", model)


def test_legacy_attention_model_guard_checks_the_weights(tmp_path, monkeypatch):
    monkeypatch.setattr(predict, "ROOT", tmp_path)
    root = tmp_path / "results" / "run2"
    root.mkdir(parents=True)
    models = {name: {"sha256": [hashlib.sha256(name.encode()).hexdigest()[:16]]}
              for name in ("att0_CF_13", "att_CF_13")}
    (root / "final_models.json").write_text(json.dumps({"models": models}))
    (root / "joint.json").write_text(json.dumps({"kind": "att"}))
    (root / "model.pt").write_bytes(b"att0_CF_13")
    with pytest.raises(ValueError, match="unverified"):
        predict.require_full_state(root)
    (root / "model.pt").write_bytes(b"att_CF_13")
    predict.require_full_state(root)
    (root / "joint.json").write_text(json.dumps({"kind": "att", "task": "full_state", "lam": 0.5}))
    (root / "model.pt").write_bytes(b"retrained")
    predict.require_full_state(root)


def test_staged_development_predictions_do_not_require_gold(monkeypatch):
    torch = pytest.importorskip("torch")
    import numpy as np

    from scripts.qs import joint as joint
    from scripts.qs import staged

    # Use all real dev_eval texts, with synthetic detector/tagger scores so no checkpoint is needed.
    path = Path(__file__).resolve().parents[1] / "data" / "processed" / "run2" / "dev_eval.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    texts = [r["message"] for r in records]
    gold = [r["intents"] for r in records]
    scores = np.full((len(records), len(joint.LABELS)), 0.049, dtype=np.float32)
    for i in range(len(records)):
        scores[i, i % len(joint.LABELS)] = 0.95
        scores[i, (i + 1) % len(joint.LABELS)] = 0.21
    monkeypatch.setattr(staged, "predict_probs", lambda *args: scores)
    calls = []

    def tag(tagger, tok, labels, messages, length):
        calls.append(list(zip(labels, messages)))
        # Different tags by label also expose indexing mistakes when extra candidates are interleaved.
        return np.array([[[0, 0, 1], [0, 0, 1] if joint.LABELS.index(label) % 2 else [0, 1, 0], [0, 1, 0]]
                         for label in labels])

    monkeypatch.setattr(staged, "tag", tag)
    detector = torch.nn.Linear(1, 1)
    inputs = (detector, None, None, texts)
    normal = staged.predict(*inputs)
    diagnostic = staged.predict(*inputs, gold=gold)
    assert len(calls[0]) == 2 * len(records) < len(calls[1])
    for tau in joint.TAUS:
        assert joint.decode("att", normal, {"tau": tau}) == joint.decode("att", diagnostic, {"tau": tau})


def test_development_check_reports_decoded_differences(monkeypatch):
    pytest.importorskip("torch")
    from scripts import check_pipeline
    from scripts.qs import staged, joint

    records = [{"record_id": "example", "message": "Check my PIN", "intents": []}]
    meta = {"thresholds": {"tau": 0.25}, "max_length": 128}
    monkeypatch.setattr(staged, "predict", lambda *a, **kw: "gold" in kw)
    monkeypatch.setattr(joint, "decode", lambda kind, result, th: [[]])
    assert check_pipeline.compare(None, None, None, meta, records) == []
    def different(kind, result, th):
        return [[{"label": "change_pin", "state": "ACTIVE"}]] if result and th["tau"] == 0.25 else [[]]
    monkeypatch.setattr(joint, "decode", different)
    errors = check_pipeline.compare(None, None, None, meta, records)
    assert len(errors) == 1 and errors[0]["record_id"] == "example" and errors[0]["tau"] == 0.25
