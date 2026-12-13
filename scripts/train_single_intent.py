"""Single-intent DistilBERT baseline.

A 77-way softmax classifier trained on the BANKING77 train pool only. It is used three ways:
  1. the "one intent per message" baseline for intent detection,
  2. the clause classifier inside the clause-split baseline detector,
  3. the clause aligner of the cue-word state rules.

Model selection uses the dev_tune pool only (early stopping on accuracy, patience 1). The clean dev_eval
accuracy is reported. The official test split is NOT touched.

Run:  .venv/Scripts/python scripts/train_single_intent.py
Outputs: models/single_intent/ (git-ignored checkpoint), results/interim/single_intent.json
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch  # must be imported before pandas/pyarrow on Windows (otherwise c10.dll fails to initialise)
import numpy as np
import pandas as pd
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.task2_partition import label_names  # noqa: E402

CFG = {"checkpoint": "distilbert/distilbert-base-uncased", "max_length": 128, "batch_size": 32, "lr": 5e-5,
       "weight_decay": 0.01, "warmup_ratio": 0.1, "max_epochs": 5, "patience": 1, "seed": 13}
OUT_MODEL = ROOT / "models" / "single_intent"
OUT_RES = ROOT / "results" / "interim" / "single_intent.json"


def set_seed(s: int) -> None:
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


def load_pools() -> dict[str, pd.DataFrame]:
    src = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    train = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")
    src = src[src["official_split"] == "train"].copy()
    src["text"] = train.loc[src["official_index"].to_numpy(), "text"].to_numpy()
    return {p: src[src["pool"] == p][["source_id", "text", "label_id"]].reset_index(drop=True)
            for p in ("train", "dev_tune", "dev_eval")}


def batches(df, tok, bs, shuffle, gen=None):
    idx = np.arange(len(df))
    if shuffle:
        gen.shuffle(idx)
    for i in range(0, len(idx), bs):
        part = df.iloc[idx[i:i + bs]]
        enc = tok(part["text"].tolist(), truncation=True, max_length=CFG["max_length"], padding=True, return_tensors="pt")
        enc["labels"] = torch.tensor(part["label_id"].to_numpy())
        yield enc


@torch.no_grad()
def evaluate(model, tok, df, device) -> dict:
    model.eval()
    preds = []
    for b in batches(df, tok, 128, shuffle=False):
        b = {k: v.to(device) for k, v in b.items()}
        preds.append(model(**{k: v for k, v in b.items() if k != "labels"}).logits.argmax(-1).cpu().numpy())
    p = np.concatenate(preds)
    y = df["label_id"].to_numpy()
    acc = float((p == y).mean())
    f1s = []
    for c in np.unique(y):                      # macro-F1 over labels present in the gold set
        tp = ((p == c) & (y == c)).sum(); fp = ((p == c) & (y != c)).sum(); fn = ((p != c) & (y == c)).sum()
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0)
    return {"n": int(len(y)), "accuracy": round(acc, 4), "macro_f1": round(float(np.mean(f1s)), 4),
            "labels_present": int(len(np.unique(y)))}


def main(labels=None, seed=None, out_model=OUT_MODEL, out_res=OUT_RES) -> None:
    """Defaults reproduce the historical 77-way baseline. `labels` restricts the classifier (and every split) to
    those labels, with contiguous output ids in the given order."""
    cfg = dict(CFG, seed=CFG["seed"] if seed is None else seed)
    set_seed(cfg["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    pools = load_pools()
    names = label_names(ROOT / "data" / "raw" / "README.md")
    if labels:
        remap = {names.index(n): i for i, n in enumerate(labels)}
        pools = {k: df[df["label_id"].isin(list(remap))].assign(label_id=lambda d: d["label_id"].map(remap))
                 for k, df in pools.items()}
        names = list(labels)
        cfg["labels"] = names
    tok = AutoTokenizer.from_pretrained(CFG["checkpoint"])
    model = AutoModelForSequenceClassification.from_pretrained(
        CFG["checkpoint"], num_labels=len(names), id2label=dict(enumerate(names)), label2id={n: i for i, n in enumerate(names)}
    ).to(device)
    lens = [len(x) for x in tok(pools["train"]["text"].tolist())["input_ids"]]
    n_trunc = int(sum(l > CFG["max_length"] for l in lens))

    opt = torch.optim.AdamW(model.parameters(), lr=CFG["lr"], weight_decay=CFG["weight_decay"])
    steps_per_epoch = int(np.ceil(len(pools["train"]) / CFG["batch_size"]))
    total = steps_per_epoch * CFG["max_epochs"]
    sched = get_linear_schedule_with_warmup(opt, int(CFG["warmup_ratio"] * total), total)
    gen = np.random.default_rng(cfg["seed"])
    history, best, bad, t0 = [], -1.0, 0, time.time()
    for epoch in range(1, CFG["max_epochs"] + 1):
        model.train(); losses = []
        for b in batches(pools["train"], tok, CFG["batch_size"], shuffle=True, gen=gen):
            b = {k: v.to(device) for k, v in b.items()}
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                loss = model(**b).loss
            loss.backward(); opt.step(); sched.step(); opt.zero_grad(); losses.append(loss.item())
        tune = evaluate(model, tok, pools["dev_tune"], device)
        history.append({"epoch": epoch, "train_loss": round(float(np.mean(losses)), 4), "dev_tune": tune})
        print(f"epoch {epoch}: loss {np.mean(losses):.4f}  dev_tune acc {tune['accuracy']}")
        if tune["accuracy"] > best:
            best, bad = tune["accuracy"], 0
            model.save_pretrained(out_model); tok.save_pretrained(out_model)
        else:
            bad += 1
            if bad > CFG["patience"] - 1:
                print("early stopping"); break

    model = AutoModelForSequenceClassification.from_pretrained(out_model).to(device)
    res = {
        "model": "single_intent_distilbert", "config": cfg, "device": torch.cuda.get_device_name(0) if device == "cuda" else "cpu",
        "train_size": len(pools["train"]), "train_texts_truncated": n_trunc,
        "history": history, "selected_epoch": max(history, key=lambda h: h["dev_tune"]["accuracy"])["epoch"],
        "dev_tune": evaluate(model, tok, pools["dev_tune"], device),
        "dev_eval_clean": evaluate(model, tok, pools["dev_eval"], device),
        "test": "not evaluated (test-access policy: only after the experiment lock)",
        "runtime_s": round(time.time() - t0, 1),
        "versions": {"torch": torch.__version__, "transformers": __import__("transformers").__version__},
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    Path(out_res).parent.mkdir(parents=True, exist_ok=True)
    Path(out_res).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("selected_epoch", "dev_tune", "dev_eval_clean", "runtime_s", "train_texts_truncated")}, indent=2))


if __name__ == "__main__":
    main()
