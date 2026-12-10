"""Model A: multi-label intent detector (plan §4.1-4.2).

DistilBERT with 77 sigmoid outputs, BCE loss (or one output per label of --labels: a restricted-label variant,
trained only on the BANKING77 singles of those labels; used as a secondary comparison, e.g. the 12-topic Model A-12).
Training data = BANKING77 train-pool singles (one positive label each) + generated records (--train-records,
0-3 gold intents each). --generated-weight W oversamples the generated records by the integer factor round(W)
(each generated record is repeated round(W) times per epoch; plan §4.1: up-weight if k>=2 is under-predicted).
Tuning data (model selection only) = BANKING77 dev_tune singles + --tune-records (optional).
Each epoch: micro-F1 at the best global threshold tau (grid 0.05..0.95, step 0.05) on the tuning set; early stopping
on that micro-F1 (patience 1). Prediction rule: labels with sigmoid >= tau, capped at the top 3 by score
(the number of capped messages is counted); empty set if none >= tau. The official test split is never touched.

Train:    .venv/Scripts/python scripts/train_model_a.py --train-records gen1.jsonl gen2.jsonl [--tune-records t.jsonl]
              [--generated-weight 2] [--max-length 128] [--seed 13] [--max-steps N (debug)] [--tag NAME]
              [--labels L1 L2 ... --model-dir models/model_a12 --results results/interim/model_a12.json]
Predict:  .venv/Scripts/python scripts/train_model_a.py --predict RECORDS.jsonl --out PRED.jsonl [--model-dir DIR]
Outputs:  models/model_a/ (checkpoint, tokenizer, threshold.json), results/interim/model_a.json
"""
from __future__ import annotations

import argparse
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
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import label_names, read_jsonl, write_jsonl  # noqa: E402

CFG = {"checkpoint": "distilbert/distilbert-base-uncased", "max_length": 128, "batch_size": 32, "lr": 5e-5,
       "weight_decay": 0.01, "warmup_ratio": 0.1, "max_epochs": 5, "patience": 1, "seed": 13,
       "max_labels_per_message": 3, "generated_weight": 1.0}
TAUS = [round(0.05 * i, 2) for i in range(1, 20)]   # 0.05 .. 0.95
OUT_MODEL = ROOT / "models" / "model_a"
OUT_RES = ROOT / "results" / "interim" / "model_a.json"


def set_seed(s: int) -> None:
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


def load_pools() -> dict[str, pd.DataFrame]:
    src = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    train = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")
    src = src[src["official_split"] == "train"].copy()
    src["text"] = train.loc[src["official_index"].to_numpy(), "text"].to_numpy()
    return {p: src[src["pool"] == p][["source_id", "text", "label_id"]].reset_index(drop=True)
            for p in ("train", "dev_tune", "dev_eval")}


def singles(df: pd.DataFrame, remap: dict[int, int] | None = None) -> list[tuple[str, list[int]]]:
    """BANKING77 singles; with `remap` (BANKING77 id -> output id) only the singles of those labels are kept."""
    if remap is None:
        return [(t, [int(l)]) for t, l in zip(df["text"], df["label_id"])]
    return [(t, [remap[int(l)]]) for t, l in zip(df["text"], df["label_id"]) if int(l) in remap]


def records_to_examples(rows: list[dict], label2id: dict[str, int]) -> list[tuple[str, list[int]]]:
    return [(r["message"], sorted({label2id[i["label"]] for i in r["intents"]})) for r in rows]


def batches(examples, tok, bs, shuffle, gen=None, max_length=128, n_labels=77):
    idx = np.arange(len(examples))
    if shuffle:
        gen.shuffle(idx)
    for i in range(0, len(idx), bs):
        part = [examples[j] for j in idx[i:i + bs]]
        enc = tok([p[0] for p in part], truncation=True, max_length=max_length, padding=True, return_tensors="pt")
        y = torch.zeros(len(part), n_labels)
        for r, p in enumerate(part):
            y[r, p[1]] = 1.0
        enc["labels"] = y
        yield enc


@torch.no_grad()
def predict_probs(model, tok, texts, device, max_length) -> np.ndarray:
    model.eval()
    out = []
    for i in range(0, len(texts), 128):
        enc = tok(texts[i:i + 128], truncation=True, max_length=max_length, padding=True, return_tensors="pt").to(device)
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
            logits = model(**enc).logits
        out.append(torch.sigmoid(logits.float()).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, model.config.num_labels))


def decide(prob_row: np.ndarray, tau: float, cap: int) -> tuple[list[int], bool]:
    """Labels with sigmoid >= tau, at most the top `cap` by score. Returns (label ids by score, was_capped)."""
    above = np.where(prob_row >= tau)[0]
    above = above[np.argsort(-prob_row[above])]
    return [int(x) for x in above[:cap]], len(above) > cap


def score_at(probs: np.ndarray, gold: list[set[int]], tau: float, cap: int) -> dict:
    tp = fp = fn = n_capped = exact = kacc = 0
    nl = probs.shape[1]
    per_tp, per_fp, per_fn = np.zeros(nl), np.zeros(nl), np.zeros(nl)
    for p, g in zip(probs, gold):
        pred, capped = decide(p, tau, cap)
        ps = set(pred); n_capped += capped
        exact += ps == g; kacc += len(ps) == len(g)
        for l in ps & g: per_tp[l] += 1
        for l in ps - g: per_fp[l] += 1
        for l in g - ps: per_fn[l] += 1
    tp, fp, fn = per_tp.sum(), per_fp.sum(), per_fn.sum()
    micro = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0
    present = [l for l in range(nl) if (per_tp[l] + per_fn[l]) > 0]      # macro over labels present in gold
    macro = float(np.mean([2 * per_tp[l] / (2 * per_tp[l] + per_fp[l] + per_fn[l]) for l in present])) if present else 0.0
    n = max(len(gold), 1)
    return {"tau": tau, "micro_f1": round(float(micro), 4), "macro_f1": round(macro, 4), "labels_present": len(present),
            "exact_set_accuracy": round(exact / n, 4), "k_accuracy": round(kacc / n, 4), "n_capped": int(n_capped), "n": len(gold)}


def best_tau(probs, gold, cap) -> dict:
    return max((score_at(probs, gold, t, cap) for t in TAUS), key=lambda r: r["micro_f1"])  # ties -> smaller tau


def evaluate(model, tok, examples, device, cap, max_length) -> dict:
    probs = predict_probs(model, tok, [e[0] for e in examples], device, max_length)
    return best_tau(probs, [set(e[1]) for e in examples], cap)


def train(args) -> None:
    CFG.update(max_length=args.max_length, seed=args.seed, generated_weight=args.generated_weight)
    if args.max_steps:
        CFG["max_steps_debug"] = args.max_steps
    set_seed(CFG["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    all_names = label_names()
    remap = None
    if args.labels:
        unknown = sorted(set(args.labels) - set(all_names))
        if unknown:
            raise SystemExit(f"unknown labels: {unknown}")
        names = list(args.labels)
        remap = {all_names.index(n): i for i, n in enumerate(names)}
        CFG["labels"] = names
    else:
        names = all_names
    label2id = {n: i for i, n in enumerate(names)}
    out_model, out_res = Path(args.model_dir), Path(args.results)
    pools = load_pools()
    gen_rows = [r for p in (args.train_records or []) for r in read_jsonl(p)]
    gen_ex = records_to_examples(gen_rows, label2id)
    rep = max(int(round(args.generated_weight)), 0)
    train_singles = singles(pools["train"], remap)
    train_ex = train_singles + gen_ex * rep
    tune_rows = [r for p in (args.tune_records or []) for r in read_jsonl(p)]
    tune_singles = singles(pools["dev_tune"], remap)
    tune_ex = tune_singles + records_to_examples(tune_rows, label2id)

    tok = AutoTokenizer.from_pretrained(CFG["checkpoint"])
    model = AutoModelForSequenceClassification.from_pretrained(
        CFG["checkpoint"], num_labels=len(names), problem_type="multi_label_classification",
        id2label=dict(enumerate(names)), label2id=label2id).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=CFG["lr"], weight_decay=CFG["weight_decay"])
    steps_per_epoch = int(np.ceil(len(train_ex) / CFG["batch_size"]))
    total = steps_per_epoch * CFG["max_epochs"]
    if args.max_steps:
        total = min(total, args.max_steps)
    sched = get_linear_schedule_with_warmup(opt, int(CFG["warmup_ratio"] * total), total)
    gen = np.random.default_rng(CFG["seed"])
    history, best, bad, step, t0, stop = [], -1.0, 0, 0, time.time(), False
    out_model.mkdir(parents=True, exist_ok=True)
    for epoch in range(1, CFG["max_epochs"] + 1):
        model.train(); losses = []
        for b in batches(train_ex, tok, CFG["batch_size"], True, gen, CFG["max_length"], len(names)):
            b = {k: v.to(device) for k, v in b.items()}
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                loss = model(**b).loss
            loss.backward(); opt.step(); sched.step(); opt.zero_grad(); losses.append(loss.item()); step += 1
            if args.max_steps and step >= args.max_steps:
                stop = True; break
        tune = evaluate(model, tok, tune_ex, device, CFG["max_labels_per_message"], CFG["max_length"])
        history.append({"epoch": epoch, "steps": step, "train_loss": round(float(np.mean(losses)), 4), "tune": tune})
        print(f"epoch {epoch}: loss {np.mean(losses):.4f}  tune micro-F1 {tune['micro_f1']} @ tau {tune['tau']}")
        if tune["micro_f1"] > best:
            best, bad = tune["micro_f1"], 0
            model.save_pretrained(out_model); tok.save_pretrained(out_model)
            (out_model / "threshold.json").write_text(json.dumps(
                {"tau": tune["tau"], "max_labels": CFG["max_labels_per_message"], "max_length": CFG["max_length"]}) + "\n")
        else:
            bad += 1
            if bad >= CFG["patience"]:
                print("early stopping"); break
        if stop:
            print(f"--max-steps {args.max_steps} reached (debug run)"); break

    sel = max(history, key=lambda h: h["tune"]["micro_f1"])
    res = {
        "model": "model_a_multilabel_distilbert" + (f"_{len(names)}labels" if remap else ""), "config": CFG, "tag": args.tag,
        "train_records_files": args.train_records or [], "tune_records_files": args.tune_records or [],
        "device": torch.cuda.get_device_name(0) if device == "cuda" else "cpu",
        "train_size": {"banking77_singles": len(train_singles), "generated_records": len(gen_ex),
                       "generated_repeat_factor": rep, "total_examples_per_epoch": len(train_ex)},
        "tune_size": {"banking77_dev_tune_singles": len(tune_singles), "tune_records": len(tune_rows), "total": len(tune_ex)},
        "history": history, "selected_epoch": sel["epoch"], "tau": sel["tune"]["tau"], "tune": sel["tune"],
        "tune_by_k": tune_by_k(out_model, tok, tune_ex, device),
        "test": "not evaluated (test-access policy)",
        "runtime_s": round(time.time() - t0, 1),
        "versions": {"torch": torch.__version__, "transformers": __import__("transformers").__version__},
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    out_res.parent.mkdir(parents=True, exist_ok=True)
    out_res.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("selected_epoch", "tau", "tune", "tune_by_k", "runtime_s")}, indent=2))


def tune_by_k(model_dir, tok, examples, device) -> dict:
    """Tuning diagnostics by gold k at the selected tau (monitors under-prediction of k >= 2, plan §4.1)."""
    model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(device)
    tau = json.loads((Path(model_dir) / "threshold.json").read_text())["tau"]
    ml = CFG["max_length"]
    probs = predict_probs(model, tok, [e[0] for e in examples], device, ml)
    out = {}
    for k in sorted({len(e[1]) for e in examples}):
        ids = [i for i, e in enumerate(examples) if len(e[1]) == k]
        s = score_at(probs[ids], [set(examples[i][1]) for i in ids], tau, CFG["max_labels_per_message"])
        out[str(k)] = {"n": len(ids), "exact_set_accuracy": s["exact_set_accuracy"], "k_accuracy": s["k_accuracy"]}
    return out


def predict(args) -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_dir = Path(args.model_dir)
    meta = json.loads((model_dir / "threshold.json").read_text())
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(device)
    names = [model.config.id2label[i] for i in range(model.config.num_labels)]
    rows = read_jsonl(args.predict)
    probs = predict_probs(model, tok, [r["message"] for r in rows], device, meta.get("max_length", CFG["max_length"]))
    out, capped = [], 0
    for r, p in zip(rows, probs):
        ids, c = decide(p, meta["tau"], meta["max_labels"]); capped += c
        out.append({"record_id": r["record_id"], "labels": [names[i] for i in ids], "invalid": False})
    write_jsonl(args.out, out)
    print(f"wrote {len(out)} detection predictions to {args.out} (tau={meta['tau']}, capped={capped})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train-records", nargs="*", help="generated training records (JSONL); several files allowed")
    ap.add_argument("--tune-records", nargs="*", help="extra tuning records (JSONL), added to BANKING77 dev_tune")
    ap.add_argument("--generated-weight", type=float, default=1.0, help="oversample generated records by round(W)")
    ap.add_argument("--max-length", type=int, default=CFG["max_length"])
    ap.add_argument("--seed", type=int, default=CFG["seed"])
    ap.add_argument("--max-steps", type=int, default=0, help="debug: stop after N optimizer steps")
    ap.add_argument("--tag", default=None, help="free-text note stored in the results JSON")
    ap.add_argument("--labels", nargs="*", help="restrict outputs and BANKING77 singles to these label names")
    ap.add_argument("--model-dir", default=str(OUT_MODEL), help="checkpoint directory (train: output; predict: input)")
    ap.add_argument("--results", default=str(OUT_RES), help="training results JSON")
    ap.add_argument("--predict", help="records JSONL to predict (uses the saved model)")
    ap.add_argument("--out", help="output JSONL for --predict")
    args = ap.parse_args()
    if args.predict:
        if not args.out:
            ap.error("--predict needs --out")
        predict(args)
    else:
        train(args)


if __name__ == "__main__":
    main()
