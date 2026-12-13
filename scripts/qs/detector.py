"""Model A (the topic detector): label mapping, decoding, loading and prediction.

Shared by notebooks 06/07, scripts/model_a_scope.py and the tests. One checkpoint format covers both heads:

  <dir>/config.json       Hugging Face config; id2label holds the label names of the outputs
  <dir>/threshold.json    {"tau", "max_labels", "max_length", "labels"?, "decode"?, ...training metadata}

`decode`:
  "raw"   threshold + top-3 over every output (historical 77-output scoring: a label outside the 12 is kept)
  "task"  outputs restricted to the 12 topics first, then threshold + top-3
  "post"  raw top-3, then labels outside the 12 are removed
Historical checkpoints have no "labels"/"decode" keys and load as before (raw).
"""
from __future__ import annotations

import json
from pathlib import Path

import torch  # before numpy/pandas users on Windows
import numpy as np

from scripts.qs.schema import label_names, read_jsonl

ROOT = Path(__file__).resolve().parents[2]
TOPICS = ["activate_my_card", "change_pin", "cancel_transfer", "request_refund", "terminate_account",
          "edit_personal_details", "declined_card_payment", "transaction_charged_twice",
          "wrong_amount_of_cash_received", "exchange_rate", "top_up_limits", "country_support"]
DECODES = ("raw", "task", "post")
ACTIVE_CONFIG = ROOT / "configs" / "detector.json"


def output_names(head: int) -> list[str]:
    """Label names of the outputs, in id order. The 12-output ids are NOT the BANKING77 ids."""
    if head == 77:
        return label_names()
    if head == 12:
        return list(TOPICS)
    raise ValueError(f"unsupported head size {head}")


def check_names(names: list[str], expected: list[str] | None = None) -> None:
    """Refuse a checkpoint whose label mapping is not the one its head size requires."""
    if len(names) not in (12, 77):
        raise ValueError(f"detector has {len(names)} outputs; expected 12 or 77")
    if len(names) == 12 and names != TOPICS:
        raise ValueError(f"12-output checkpoint does not use the canonical topic order: {names}")
    if len(names) == 77 and not set(TOPICS) <= set(names):
        raise ValueError("77-output checkpoint does not contain all 12 topics")
    if expected is not None and list(expected) != list(names):
        raise ValueError("label mapping in threshold.json differs from the model config")


def decode(prob_row, names: list[str], tau: float, cap: int = 3, mode: str = "raw") -> list[str]:
    """Labels with score >= tau, highest first, at most `cap`; see the module docstring for `mode`."""
    if mode not in DECODES:
        raise ValueError(f"unknown decode {mode!r}")
    p = np.asarray(prob_row, dtype=float)
    order = np.argsort(-p, kind="stable")
    keep = [int(i) for i in order if p[i] >= tau and (mode != "task" or names[i] in TOPICS)][:cap]
    out = [names[i] for i in keep]
    return [l for l in out if l in TOPICS] if mode == "post" else out


def read_meta(model_dir: Path) -> dict:
    return json.loads((Path(model_dir) / "threshold.json").read_text(encoding="utf-8"))


def write_meta(model_dir: Path, *, tau: float, labels: list[str], decode_mode: str, max_labels: int = 3,
               max_length: int = 128, **extra) -> None:
    check_names(labels)
    if decode_mode not in DECODES:
        raise ValueError(f"unknown decode {decode_mode!r}")
    meta = {"tau": tau, "max_labels": max_labels, "max_length": max_length, "labels": list(labels),
            "decode": decode_mode, **extra}
    (Path(model_dir) / "threshold.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


def active_config() -> dict:
    """The detector the pipeline and the demo use: {"model_dir": <relative path>, "name": ...}."""
    cfg = json.loads(ACTIVE_CONFIG.read_text(encoding="utf-8"))
    cfg["model_dir"] = ROOT / cfg["model_dir"]
    return cfg


class Detector:
    def __init__(self, model_dir: Path | None = None, device: str | None = None):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.model_dir = Path(model_dir) if model_dir else active_config()["model_dir"]
        self.meta = read_meta(self.model_dir)
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(self.model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir).to(self.device).eval()
        cfg = self.model.config
        self.names = [cfg.id2label[i] for i in range(cfg.num_labels)]
        check_names(self.names, self.meta.get("labels"))
        self.tau = self.meta["tau"]
        self.cap = self.meta.get("max_labels", 3)
        self.decode_mode = self.meta.get("decode", "raw")
        self.max_length = self.meta.get("max_length", 128)

    def scores(self, texts: list[str]) -> np.ndarray:
        return predict_probs(self.model, self.tok, texts, self.device, self.max_length)

    def labels(self, texts: list[str]) -> list[list[str]]:
        return [decode(p, self.names, self.tau, self.cap, self.decode_mode) for p in self.scores(texts)]

    def predict_records(self, records: list[dict]) -> list[dict]:
        labs = self.labels([r["message"] for r in records])
        return [{"record_id": r["record_id"], "labels": l, "invalid": False} for r, l in zip(records, labs)]


@torch.no_grad()
def predict_probs(model, tok, texts: list[str], device: str, max_length: int = 128) -> np.ndarray:
    model.eval()
    out = []
    for i in range(0, len(texts), 128):
        enc = tok(texts[i:i + 128], truncation=True, max_length=max_length, padding=True, return_tensors="pt").to(device)
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
            logits = model(**enc).logits
        out.append(torch.sigmoid(logits.float()).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, model.config.num_labels))


def load_pools(splits=("train", "dev_tune", "dev_eval")) -> dict:
    """BANKING77 official-train utterances by our pool. The official test split cannot be requested here."""
    bad = set(splits) - {"train", "dev_tune", "dev_eval"}
    if bad:
        raise PermissionError(f"sealed split requested: {sorted(bad)}")
    import pandas as pd
    src = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    train = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")
    src = src[src["official_split"] == "train"].copy()
    src["text"] = train.loc[src["official_index"].to_numpy(), "text"].to_numpy()
    return {p: src[src["pool"] == p][["source_id", "text", "label_id", "label"]].reset_index(drop=True)
            for p in splits}


def records(path: Path) -> list[dict]:
    return read_jsonl(path)
