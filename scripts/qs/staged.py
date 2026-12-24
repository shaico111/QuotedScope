"""The pipeline with the new labels: the midterm design in two steps.

  1. Detector: DistilBERT with 12 sigmoid outputs, "is this intent raised?" (same model class as the midterm detector)
  2. Tagger: reads "action in words [SEP] message" and gives polarity, time and completion for that one intent

`predict` returns the same array as the joint class models, [messages, 12, 3 dimensions, 3 classes], so that both designs
use the same decoding and the same threshold tuning (scripts/qs/joint.py) and differ only in the model.
"""
from __future__ import annotations

import json
from pathlib import Path

import torch  # before numpy/pandas users on Windows
import numpy as np
from torch import nn
from torch.nn import functional as F

from scripts.qs import joint as J
from scripts.qs.detector import predict_probs
from scripts.qs.labels_v2 import ACTION


class Tagger(nn.Module):
    """forward() returns logits [batch, 3 dimensions, 3 classes]; class c stands for the value c - 1."""

    def __init__(self, encoder: nn.Module, dropout: float = 0.1):
        super().__init__()
        self.encoder, self.drop = encoder, nn.Dropout(dropout)
        self.out = nn.Linear(encoder.config.hidden_size, 9)

    def forward(self, input_ids, attention_mask):
        h = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state[:, 0]
        x = self.out(self.drop(h)).view(-1, 3, 3).float()
        never = torch.zeros(3, 3, dtype=torch.bool, device=x.device)
        never[0, 1] = True                  # the tagger is asked only about raised intents, so polarity is never 0
        return x.masked_fill(never, -1e4)


def new_detector():
    from transformers import AutoModelForSequenceClassification
    return AutoModelForSequenceClassification.from_pretrained(
        J.CHECKPOINT, num_labels=len(J.LABELS), problem_type="multi_label_classification",
        id2label=dict(enumerate(J.LABELS)), label2id={l: i for i, l in enumerate(J.LABELS)})


def new_tagger(dropout: float = 0.1) -> Tagger:
    from transformers import AutoModel
    return Tagger(AutoModel.from_pretrained(J.CHECKPOINT), dropout)


def raised(intents: list[dict]) -> torch.Tensor:
    """Detector target: 1 for every intent of the message, whatever its state."""
    y = torch.zeros(len(J.LABELS))
    for x in intents:
        y[J.LABELS.index(x["label"])] = 1.0
    return y


def mentions(examples: list[tuple[str, list[dict]]]) -> list[tuple[str, str, str]]:
    """Tagger examples (label, message, state). Intents without a state (BANKING77 singles) teach only the detector."""
    return [(x["label"], text, x["state"]) for text, intents in examples for x in intents if x.get("state")]


def encode(tok, labels: list[str], texts: list[str], max_length: int = 128):
    return tok([ACTION[l] for l in labels], texts, truncation="only_second", max_length=max_length, padding=True, return_tensors="pt")


def tagger_targets(states: list[str]) -> torch.Tensor:
    return torch.tensor([J.VALUES[s] for s in states], dtype=torch.long) + 1


def tagger_loss(out: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    return sum(F.cross_entropy(out[:, d], y[:, d]) for d in range(3))


@torch.no_grad()
def tag(tagger: Tagger, tok, labels: list[str], texts: list[str], max_length: int = 128, batch: int = 64) -> np.ndarray:
    """[n, 3, 3] probabilities."""
    tagger.eval()
    device, out = next(tagger.parameters()).device, []
    for i in range(0, len(texts), batch):
        enc = encode(tok, labels[i:i + batch], texts[i:i + batch], max_length).to(device)
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device.type == "cuda"):
            o = tagger(enc["input_ids"], enc["attention_mask"])
        out.append(o.float().softmax(-1).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def combine(detected: np.ndarray, asked: list[tuple[int, int]], tagged: np.ndarray) -> np.ndarray:
    """detected: [n, 12]. asked: the (message, intent) of each row of tagged. The detector's score is the probability that
    the intent is raised, and the tagger shares it out between "wanted" and "not wanted"."""
    out = np.zeros((*detected.shape, 3, 3))
    out[:, :, 0, 1] = 1 - detected
    out[:, :, 0, 2] = detected              # replaced below wherever the tagger was asked
    for (n, i), t in zip(asked, tagged, strict=True):
        out[n, i, 0, [0, 2]] = detected[n, i] * t[0, [0, 2]]
        out[n, i, 1:] = t[1:]
    return out


def predict(detector, tagger: Tagger, tok, texts: list[str], gold: list[list[dict]] | None = None, max_length: int = 128) -> np.ndarray:
    """The tagger is asked about every intent that some threshold could accept, and about the gold intents if given."""
    detected = predict_probs(detector, tok, texts, str(next(detector.parameters()).device), max_length)
    asked = {(int(n), int(i)) for n, i in np.argwhere(detected >= min(J.TAUS))}
    asked |= {(n, J.LABELS.index(x["label"])) for n, row in enumerate(gold or []) for x in row}
    asked = sorted(asked)
    return combine(detected, asked, tag(tagger, tok, [J.LABELS[i] for _, i in asked], [texts[n] for n, _ in asked], max_length))


def save(detector, tagger: Tagger, tok, out_dir: Path, thresholds: dict, max_length: int = 128, **extra) -> None:
    out_dir = Path(out_dir)
    detector.save_pretrained(out_dir / "detector")
    (out_dir / "tagger").mkdir(parents=True, exist_ok=True)
    tagger.encoder.config.save_pretrained(out_dir / "tagger")
    torch.save(tagger.state_dict(), out_dir / "tagger" / "model.pt")
    tok.save_pretrained(out_dir)
    meta = {"kind": "pipeline", "labels": J.LABELS, "thresholds": thresholds, "dropout": tagger.drop.p, "max_length": max_length, **extra}
    (out_dir / "pipeline.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


def load(out_dir: Path, device: str | None = None):
    """(detector, tagger, tokenizer, meta)"""
    from transformers import AutoConfig, AutoModel, AutoModelForSequenceClassification, AutoTokenizer
    out_dir = Path(out_dir)
    meta = json.loads((out_dir / "pipeline.json").read_text(encoding="utf-8"))
    if meta["labels"] != J.LABELS:
        raise ValueError("the checkpoint uses another label order")
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    detector = AutoModelForSequenceClassification.from_pretrained(out_dir / "detector").to(device).eval()
    tagger = Tagger(AutoModel.from_config(AutoConfig.from_pretrained(out_dir / "tagger")), meta["dropout"])
    tagger.load_state_dict(torch.load(out_dir / "tagger" / "model.pt", map_location="cpu", weights_only=True))
    return detector, tagger.to(device).eval(), AutoTokenizer.from_pretrained(out_dir), meta
