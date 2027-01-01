"""The joint models: one pass gives polarity (P), time (T) and completion (C) for all 12 intents.

  "att"  U-att, the main joint model: every intent has its own attention over the message; classifiers shared by the intents
  "cls"  U-cls: one message vector and a separate output for every intent and dimension
  "reg"  U-reg: like "att", but each dimension is one number from -1 to +1

Shared by the training notebooks and the tests; the training loop itself is in the notebook. Design and reasons:
docs/post_midterm/04_models_and_experiments.md. Class c of a dimension stands for the value c - 1, so for polarity
class 1 (value 0) means "this intent is not raised".
"""
from __future__ import annotations

import json
from pathlib import Path

import torch  # before numpy/pandas users on Windows
import numpy as np
from torch import nn
from torch.nn import functional as F

from scripts.qs.labels_v2 import ALLOWED, COMPLETION, POLARITY, STATES, TIME, TYPE_OF

LABELS = list(TYPE_OF)                      # output order; the same as detector.TOPICS
KINDS = ("att", "cls", "reg")
CHECKPOINT = "distilbert/distilbert-base-uncased"
VALUES = {s: (POLARITY[p], TIME[t], COMPLETION[c]) for s, (p, t, c) in STATES.items()}
MASKED = -100                               # target of T and C when they are not defined
TAUS = [round(0.05 * i, 2) for i in range(1, 20)]
DEFAULT = {"cls": {"tau": 0.5}, "att": {"tau": 0.5},
           "reg": {"tau": 0.5, "t_low": -0.5, "t_high": 0.5, "c_low": -0.5, "c_high": 0.5}}


class Joint(nn.Module):
    """forward() returns class logits [batch, 12, 3 dimensions, 3 classes], or numbers [batch, 12, 3] for "reg"."""

    def __init__(self, kind: str, encoder: nn.Module, dropout: float = 0.1):
        super().__init__()
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        self.kind, self.encoder, self.drop = kind, encoder, nn.Dropout(dropout)
        dim, self.per = encoder.config.hidden_size, 1 if kind == "reg" else 3
        if kind == "cls":
            self.out = nn.Linear(dim, len(LABELS) * 3 * 3)
        else:
            self.queries = nn.Parameter(torch.randn(len(LABELS), dim) * 0.5)     # about the size of the token vectors
            # The shared classifiers must know which intent they judge: "is this what the text talks about?" depends on both.
            self.mix = nn.Linear(2 * dim, dim)
            self.out = nn.Linear(dim, 3 * self.per)

    def forward(self, input_ids, attention_mask):
        h = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        if self.kind == "cls":
            return self.out(self.drop(h[:, 0])).view(-1, len(LABELS), 3, 3)
        scores = torch.einsum("id,btd->bit", self.queries, h) / h.shape[-1] ** 0.5
        weights = scores.float().masked_fill(attention_mask[:, None, :] == 0, float("-inf")).softmax(-1).to(h.dtype)
        found = torch.einsum("bit,btd->bid", weights, h)
        asked = self.queries[None].expand(len(h), -1, -1).to(h.dtype)
        x = self.out(self.drop(F.gelu(self.mix(self.drop(torch.cat([found, asked], -1))))))
        return torch.tanh(x.float()) if self.kind == "reg" else x.view(-1, len(LABELS), 3, 3)


def new_model(kind: str, dropout: float = 0.1) -> Joint:
    from transformers import AutoModel
    return Joint(kind, AutoModel.from_pretrained(CHECKPOINT), dropout)


def param_groups(model: nn.Module, lr: float, head_lr: float = 1e-3) -> list[dict]:
    """The encoder is already trained and gets a small learning rate; the new layers start from zero knowledge and need a
    larger one. With one small rate for both, "att" did not learn (notebook 10)."""
    base = model.encoder if hasattr(model, "encoder") else model.base_model      # ours, or a Hugging Face classifier
    encoder = {id(p) for p in base.parameters()}
    return [{"params": [p for p in model.parameters() if id(p) in encoder], "lr": lr},
            {"params": [p for p in model.parameters() if id(p) not in encoder], "lr": head_lr}]


def targets(intents: list[dict]) -> torch.Tensor:
    """[12, 3] values in -1, 0, +1. An intent that is not raised has P = 0 and masked T and C. An intent without a state
    (a BANKING77 single, whose label tells only that it is raised) has P = +1 and masked T and C."""
    y = torch.full((len(LABELS), 3), MASKED, dtype=torch.long)
    y[:, 0] = 0
    for x in intents:
        i = LABELS.index(x["label"])
        if y[i, 0] != 0:
            raise ValueError(f"{x['label']} appears twice in one message")
        y[i] = torch.tensor(VALUES[x["state"]] if x.get("state") else (1, MASKED, MASKED))
    return y


def loss_of(kind: str, out: torch.Tensor, y: torch.Tensor, lam: float) -> torch.Tensor:
    """Loss of P over all 12 intents + lam * (loss of T + loss of C) over the intents that have them."""
    def one(d: int) -> torch.Tensor:
        keep = y[..., d] != MASKED
        if not keep.any():
            return out.sum() * 0.0
        o, v = out[:, :, d][keep].float(), y[..., d][keep]
        return F.mse_loss(o, v.float()) if kind == "reg" else F.cross_entropy(o, v + 1)
    return one(0) + lam * (one(1) + one(2))


@torch.no_grad()
def predict(model: Joint, tok, texts: list[str], max_length: int = 128, batch: int = 64) -> np.ndarray:
    """Class probabilities [n, 12, 3, 3], or numbers [n, 12, 3] for "reg"."""
    model.eval()
    device, out = next(model.parameters()).device, []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], truncation=True, max_length=max_length, padding=True, return_tensors="pt").to(device)
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device.type == "cuda"):
            o = model(enc["input_ids"], enc["attention_mask"])
        out.append((o.float() if model.kind == "reg" else o.float().softmax(-1)).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, len(LABELS), 3) + (() if model.kind == "reg" else (3,)))


def numbers(kind: str, out: np.ndarray) -> np.ndarray:
    """The 36 numbers from -1 to +1 per message; for class models p(+1) - p(-1)."""
    return out if kind == "reg" else out[..., 2] - out[..., 0]


def raised_score(kind: str, out: np.ndarray) -> np.ndarray:
    """How sure the model is that each intent is raised. Not the same as direction: a sure "not wanted" is raised."""
    return np.abs(out[..., 0]) if kind == "reg" else 1 - out[..., 0, 1]


def _cut(x: float, low: float, high: float) -> int:
    return -1 if x < low else 1 if x > high else 0


def state_at(kind: str, row: np.ndarray, label: str, th: dict) -> tuple[str, bool]:
    """(state, was the unconstrained choice allowed?) for one intent that is taken as raised. row: [3, 3] or [3]."""
    states = ALLOWED[TYPE_OF[label]]
    if kind == "reg":
        free = (1 if row[0] >= 0 else -1, _cut(row[1], th["t_low"], th["t_high"]), _cut(row[2], th["c_low"], th["c_high"]))
        score = lambda s: -float(np.sum((np.asarray(VALUES[s]) - row) ** 2))  # noqa: E731
    else:
        free = (1 if row[0, 2] >= row[0, 0] else -1, int(row[1].argmax()) - 1, int(row[2].argmax()) - 1)
        score = lambda s: float(np.prod([row[d, VALUES[s][d] + 1] for d in range(3)]))  # noqa: E731
    for s in states:
        if VALUES[s] == free:
            return s, True
    return max(states, key=score), False


def decode(kind: str, out: np.ndarray, th: dict, cap: int = 3) -> list[list[dict]]:
    """Per message: the intents whose raised score reaches tau, best first, at most `cap`, each with an allowed state."""
    result = []
    for row, score in zip(out, raised_score(kind, out)):
        keep = [i for i in np.argsort(-score, kind="stable") if score[i] >= th["tau"]][:cap]
        found = []
        for i in keep:
            state, allowed = state_at(kind, row[i], LABELS[i], th)
            found.append({"label": LABELS[i], "state": state, "allowed": allowed})
        result.append(found)
    return result


def rows(kind: str, out: np.ndarray, th: dict, records: list[dict], given: bool = False) -> list[dict]:
    """Predictions for scripts/qs/score_v2.py. given=True: the states of the gold intents, whatever the raised score."""
    if given:
        found = [[{"label": x["label"], "state": state_at(kind, row[LABELS.index(x["label"])], x["label"], th)[0]}
                  for x in r["intents"]] for row, r in zip(out, records, strict=True)]
    else:
        found = [[{"label": x["label"], "state": x["state"]} for x in p] for p in decode(kind, out, th)]
    return [{"record_id": r["record_id"], "intents": f, "invalid": False} for r, f in zip(records, found, strict=True)]


def tuple_f1(gold: list[list[dict]], pred: list[list[dict]]) -> float:
    """Micro-F1 over exact (intent, state) pairs; a state is one (P, T, C) triple."""
    pairs = [({(x["label"], x["state"]) for x in g}, {(x["label"], x["state"]) for x in p}) for g, p in zip(gold, pred, strict=True)]
    tp, total = sum(len(g & p) for g, p in pairs), sum(len(g) + len(p) for g, p in pairs)
    return 2 * tp / total if total else 0.0


def tune_topic_tau(prob: np.ndarray, dev_tune: list[dict]) -> float:
    """Reproduce the E3 topic micro-F1 objective and tie breaks on development data."""
    if prob.shape != (len(dev_tune), len(LABELS)) or not np.isfinite(prob).all():
        raise ValueError("Expected one finite score per development row and topic.")
    gold = [{x["label"] for x in row["intents"]} for row in dev_tune]
    positives = sum(map(len, gold))
    if not positives:
        raise ValueError("Topic calibration needs labelled development examples.")
    top = np.argsort(-prob, axis=1, kind="stable")[:, :3]

    def objective(tau):
        hits = found = 0
        for scores, indices, truth in zip(prob, top, gold, strict=True):
            predicted = {LABELS[i] for i in indices if scores[i] >= tau}
            hits += len(predicted & truth)
            found += len(predicted)
        return 2 * hits / (positives + found), -abs(tau - 0.5), tau

    return max(TAUS, key=objective)


def tune(kind: str, out: np.ndarray, gold: list[list[dict]]) -> tuple[dict, float]:
    """Thresholds from dev_tune, and their tuple micro-F1. "reg" has five. First the two cuts of T and the two of C, each
    pair by its accuracy on the gold intents; then tau by tuple micro-F1. (Improving one threshold at a time on tuple F1
    gets stuck: a lower tau looks worse until the cuts are right too.) Ties go to the value nearest to the default."""
    th = dict(DEFAULT[kind])
    if kind == "reg":
        for d, low, high in ((1, "t_low", "t_high"), (2, "c_low", "c_high")):
            x = np.array([out[n, LABELS.index(g["label"]), d] for n, row in enumerate(gold) for g in row])
            y = np.array([VALUES[g["state"]][d] for row in gold for g in row])
            _, _, th[low], th[high] = max(
                (int(sum(_cut(v, -lo, hi) == w for v, w in zip(x, y))), -abs(lo - 0.5) - abs(hi - 0.5), -lo, hi)
                for lo in TAUS for hi in TAUS)
    f1, _, th["tau"] = max((tuple_f1(gold, decode(kind, out, {**th, "tau": t})), -abs(t - 0.5), t) for t in TAUS)
    return th, f1


def save(model: Joint, tok, out_dir: Path, thresholds: dict, max_length: int = 128, **extra) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out_dir / "model.pt")
    tok.save_pretrained(out_dir)
    model.encoder.config.save_pretrained(out_dir)
    meta = {"kind": model.kind, "labels": LABELS, "thresholds": thresholds, "dropout": model.drop.p, "max_length": max_length, **extra}
    (out_dir / "joint.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


def load(out_dir: Path, device: str | None = None):
    """(model, tokenizer, meta). Refuses a checkpoint with another label order."""
    from transformers import AutoConfig, AutoModel, AutoTokenizer
    out_dir = Path(out_dir)
    meta = json.loads((out_dir / "joint.json").read_text(encoding="utf-8"))
    if meta["labels"] != LABELS:
        raise ValueError("the checkpoint uses another label order")
    model = Joint(meta["kind"], AutoModel.from_config(AutoConfig.from_pretrained(out_dir)), meta["dropout"])
    model.load_state_dict(torch.load(out_dir / "model.pt", map_location="cpu", weights_only=True))
    return (model.to(device or ("cuda" if torch.cuda.is_available() else "cpu")).eval(),
            AutoTokenizer.from_pretrained(out_dir), meta)
