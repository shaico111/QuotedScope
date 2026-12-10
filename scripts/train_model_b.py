"""Model B: per-intent attribute tagger (plan §4.1-4.2).

Input: tokenizer text pair (intent_to_text(label), message) -> "[CLS] intent [SEP] message [SEP]".
Model: DistilBertModel + dropout + three linear heads (status 2, polarity 2, timing 2) on the [CLS] hidden state.
Loss = sum of masked cross-entropies; masks come from the GOLD parent attributes (applicable(gold_state));
a head's term is skipped when a batch has no applicable instance. Decoded state = decode_state(argmax heads).
Training instances = one per (record, gold intent) of --train-records (k = 0 records give none).
Tuning = instances of --tune-records, early stopping on decoded 4-state macro-F1 (over states present in gold).
Without --tune-records, 10% of the training records are held out (seeded, split by record) and this is stated in the results.

Train:    .venv/Scripts/python scripts/train_model_b.py --arm main --train-records gen.jsonl [--tune-records t.jsonl]
              [--max-length 128] [--seed 13] [--max-steps N (debug)]
Predict (oracle, one tagging prediction per gold intent):
          .venv/Scripts/python scripts/train_model_b.py --arm main --predict RECORDS.jsonl --out PRED.jsonl
Predict (end-to-end, tags the labels in a detection prediction file):
          ... --predict RECORDS.jsonl --pairs DETECTION_PRED.jsonl --out PRED.jsonl
Outputs:  models/model_b_<arm>/ (model.pt, config.json, tokenizer), results/interim/model_b_<arm>.json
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
from torch import nn
from transformers import AutoTokenizer, DistilBertModel, get_linear_schedule_with_warmup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import (HEADS, STATE_TO_ATTRS, STATES, applicable, decode_state, intent_to_text,  # noqa: E402
                               read_jsonl, write_jsonl)

CFG = {"checkpoint": "distilbert/distilbert-base-uncased", "max_length": 128, "batch_size": 32, "lr": 5e-5,
       "weight_decay": 0.01, "warmup_ratio": 0.1, "max_epochs": 5, "patience": 1, "seed": 13, "dropout": 0.1,
       "holdout_fraction": 0.10}
HEAD_NAMES = ["status", "polarity", "timing"]


def set_seed(s: int) -> None:
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


class TaggerB(nn.Module):
    def __init__(self, checkpoint: str, dropout: float = 0.1):
        super().__init__()
        self.encoder = DistilBertModel.from_pretrained(checkpoint)
        h = self.encoder.config.dim
        self.drop = nn.Dropout(dropout)
        self.heads = nn.ModuleDict({n: nn.Linear(h, 2) for n in HEAD_NAMES})

    def forward(self, input_ids, attention_mask):
        cls = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state[:, 0]
        cls = self.drop(cls)
        return {n: self.heads[n](cls) for n in HEAD_NAMES}


def instances(rows: list[dict]) -> list[dict]:
    """One instance per (record, gold intent)."""
    out = []
    for r in rows:
        for i in r["intents"]:
            out.append({"record_id": r["record_id"], "label": i["label"], "message": r["message"], "state": i["state"]})
    return out


def collate(part: list[dict], tok, max_length: int, with_labels: bool = True) -> dict:
    enc = tok([intent_to_text(p["label"]) for p in part], [p["message"] for p in part],
              truncation="only_second", max_length=max_length, padding=True, return_tensors="pt")
    batch = {"input_ids": enc["input_ids"], "attention_mask": enc["attention_mask"]}
    if with_labels:
        y = torch.full((len(part), 3), -1, dtype=torch.long)
        m = torch.zeros(len(part), 3, dtype=torch.bool)
        for r, p in enumerate(part):
            a, ap = STATE_TO_ATTRS[p["state"]], applicable(p["state"])
            for c, n in enumerate(HEAD_NAMES):
                if ap[n]:
                    y[r, c] = HEADS[n].index(a[n]); m[r, c] = True
        batch["y"], batch["mask"] = y, m
    return batch


def masked_loss(logits: dict, y: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    loss = 0.0
    for c, n in enumerate(HEAD_NAMES):
        if mask[:, c].any():       # skip a head's term when the batch has no applicable instance
            loss = loss + nn.functional.cross_entropy(logits[n][mask[:, c]], y[mask[:, c], c])
    return loss


@torch.no_grad()
def tag(model, tok, items: list[dict], device, max_length: int) -> list[dict]:
    """Raw head argmaxes and decoded state for each item (needs 'label' and 'message')."""
    model.eval(); out = []
    for i in range(0, len(items), 128):
        b = collate(items[i:i + 128], tok, max_length, with_labels=False)
        b = {k: v.to(device) for k, v in b.items()}
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
            lg = model(**b)
        am = {n: lg[n].argmax(-1).cpu().tolist() for n in HEAD_NAMES}
        for j in range(len(am["status"])):
            s, p, t = (HEADS[n][am[n][j]] for n in HEAD_NAMES)
            out.append({"status": s, "polarity": p, "timing": t, "state": decode_state(s, p, t)})
    return out


def state_scores(gold: list[str], pred: list[str]) -> dict:
    present = [s for s in STATES if s in set(gold)]
    f1s = {}
    for s in present:
        tp = sum(g == s and p == s for g, p in zip(gold, pred)); fp = sum(g != s and p == s for g, p in zip(gold, pred))
        fn = sum(g == s and p != s for g, p in zip(gold, pred))
        f1s[s] = round(2 * tp / (2 * tp + fp + fn), 4) if tp + fp + fn else 0.0
    n = max(len(gold), 1)
    return {"n": len(gold), "accuracy": round(sum(g == p for g, p in zip(gold, pred)) / n, 4),
            "macro_f1": round(float(np.mean(list(f1s.values()))) if f1s else 0.0, 4), "f1_by_state": f1s,
            "states_present": len(present)}


def evaluate(model, tok, items, device, max_length) -> dict:
    preds = tag(model, tok, items, device, max_length)
    return state_scores([it["state"] for it in items], [p["state"] for p in preds])


def save_model(model, tok, out_dir: Path, meta: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out_dir / "model.pt")
    tok.save_pretrained(out_dir)
    (out_dir / "config.json").write_text(json.dumps(meta, indent=2) + "\n")


def load_model(out_dir: Path, device):
    meta = json.loads((out_dir / "config.json").read_text())
    model = TaggerB(meta["checkpoint"], meta.get("dropout", 0.1))
    model.load_state_dict(torch.load(out_dir / "model.pt", map_location="cpu"))
    return model.to(device).eval(), AutoTokenizer.from_pretrained(out_dir), meta


def train(args, out_dir: Path, out_res: Path) -> None:
    CFG.update(max_length=args.max_length, seed=args.seed, max_epochs=args.max_epochs, patience=args.patience)
    if args.max_steps:
        CFG["max_steps_debug"] = args.max_steps
    set_seed(CFG["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    train_rows = [r for p in args.train_records for r in read_jsonl(p)]
    if args.tune_records:
        tune_rows, tune_mode = [r for p in args.tune_records for r in read_jsonl(p)], "tune_records"
    else:   # hold out 10% of the training records (seeded, by record)
        rng = np.random.default_rng(CFG["seed"])
        perm = rng.permutation(len(train_rows)); n_hold = max(1, int(round(CFG["holdout_fraction"] * len(train_rows))))
        hold = set(perm[:n_hold].tolist())
        tune_rows = [r for i, r in enumerate(train_rows) if i in hold]
        train_rows = [r for i, r in enumerate(train_rows) if i not in hold]
        tune_mode = f"holdout_{int(CFG['holdout_fraction'] * 100)}pct_of_training_records_by_record_seeded (no --tune-records given)"
    train_inst, tune_inst = instances(train_rows), instances(tune_rows)
    sizes = {"train_messages": len(train_rows), "train_messages_k0": sum(not r["intents"] for r in train_rows),
             "train_instances": len(train_inst), "tune_messages": len(tune_rows), "tune_instances": len(tune_inst),
             "tune_mode": tune_mode}
    print(sizes)
    if not train_inst or not tune_inst:
        sys.exit("no training or tuning instances")

    tok = AutoTokenizer.from_pretrained(CFG["checkpoint"])
    model = TaggerB(CFG["checkpoint"], CFG["dropout"]).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=CFG["lr"], weight_decay=CFG["weight_decay"])
    total = int(np.ceil(len(train_inst) / CFG["batch_size"])) * CFG["max_epochs"]
    if args.max_steps:
        total = min(total, args.max_steps)
    sched = get_linear_schedule_with_warmup(opt, int(CFG["warmup_ratio"] * total), total)
    gen = np.random.default_rng(CFG["seed"])
    meta = {"checkpoint": CFG["checkpoint"], "dropout": CFG["dropout"], "max_length": CFG["max_length"], "arm": args.arm}
    history, best, bad, step, t0, stop = [], -1.0, 0, 0, time.time(), False
    for epoch in range(1, CFG["max_epochs"] + 1):
        model.train(); losses = []
        idx = np.arange(len(train_inst)); gen.shuffle(idx)
        for i in range(0, len(idx), CFG["batch_size"]):
            b = collate([train_inst[j] for j in idx[i:i + CFG["batch_size"]]], tok, CFG["max_length"])
            b = {k: v.to(device) for k, v in b.items()}
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
                lg = model(b["input_ids"], b["attention_mask"])
            loss = masked_loss({k: v.float() for k, v in lg.items()}, b["y"], b["mask"])
            loss.backward(); opt.step(); sched.step(); opt.zero_grad(); losses.append(loss.item()); step += 1
            if args.max_steps and step >= args.max_steps:
                stop = True; break
        tune = evaluate(model, tok, tune_inst, device, CFG["max_length"])
        history.append({"epoch": epoch, "steps": step, "train_loss": round(float(np.mean(losses)), 4), "tune": tune})
        print(f"epoch {epoch}: loss {np.mean(losses):.4f}  tune state macro-F1 {tune['macro_f1']} acc {tune['accuracy']}")
        if tune["macro_f1"] > best:
            best, bad = tune["macro_f1"], 0
            save_model(model, tok, out_dir, meta)
        else:
            bad += 1
            if bad >= CFG["patience"]:
                print("early stopping"); break
        if stop:
            print(f"--max-steps {args.max_steps} reached (debug run)"); break

    sel = max(history, key=lambda h: h["tune"]["macro_f1"])
    res = {
        "model": f"model_b_{args.arm}_distilbert_tagger", "arm": args.arm, "config": CFG,
        "train_records_files": args.train_records, "tune_records_files": args.tune_records or [],
        "device": torch.cuda.get_device_name(0) if device == "cuda" else "cpu", "sizes": sizes,
        "history": history, "selected_epoch": sel["epoch"], "tune": sel["tune"],
        "runtime_s": round(time.time() - t0, 1),
        "versions": {"torch": torch.__version__, "transformers": __import__("transformers").__version__},
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    out_res.parent.mkdir(parents=True, exist_ok=True)
    out_res.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("sizes", "selected_epoch", "tune", "runtime_s")}, indent=2))


def predict(args, out_dir: Path) -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, tok, meta = load_model(out_dir, device)
    ml = meta.get("max_length", CFG["max_length"])
    rows = read_jsonl(args.predict)
    if not args.pairs:   # oracle: tag every gold intent
        items = [{"record_id": r["record_id"], "label": i["label"], "message": r["message"]}
                 for r in rows for i in r["intents"]]
        preds = tag(model, tok, items, device, ml)
        out = [{"record_id": it["record_id"], "label": it["label"], "state": p["state"], "invalid": False,
                "status": p["status"], "polarity": p["polarity"], "timing": p["timing"]} for it, p in zip(items, preds)]
        write_jsonl(args.out, out)
        print(f"wrote {len(out)} oracle tagging predictions to {args.out}")
    else:                # end-to-end: tag each predicted label
        det = {d["record_id"]: d for d in read_jsonl(args.pairs)}
        msgs = {r["record_id"]: r["message"] for r in rows}
        items = [{"record_id": r["record_id"], "label": l, "message": msgs[r["record_id"]]}
                 for r in rows for l in det.get(r["record_id"], {}).get("labels", [])]
        preds = tag(model, tok, items, device, ml)
        by_rec: dict[str, list] = {r["record_id"]: [] for r in rows}
        for it, p in zip(items, preds):
            by_rec[it["record_id"]].append({"label": it["label"], "state": p["state"]})
        out = [{"record_id": r["record_id"], "intents": by_rec[r["record_id"]],
                "invalid": bool(det.get(r["record_id"], {}).get("invalid", False))} for r in rows]
        write_jsonl(args.out, out)
        print(f"wrote {len(out)} end-to-end predictions ({len(items)} tagged intents) to {args.out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", default="main", help="main | S | CF | S_small | ... -> models/model_b_<arm>/")
    ap.add_argument("--train-records", nargs="*", help="training records (JSONL); several files allowed")
    ap.add_argument("--tune-records", nargs="*", help="tuning records (JSONL); omit to hold out 10%% of training records")
    ap.add_argument("--max-length", type=int, default=CFG["max_length"])
    ap.add_argument("--seed", type=int, default=CFG["seed"])
    ap.add_argument("--max-epochs", type=int, default=CFG["max_epochs"], help="small corpora need more epochs")
    ap.add_argument("--patience", type=int, default=CFG["patience"], help="epochs without tuning gain before stopping")
    ap.add_argument("--max-steps", type=int, default=0, help="debug: stop after N optimizer steps")
    ap.add_argument("--predict", help="records JSONL to tag (uses the saved model of --arm)")
    ap.add_argument("--pairs", help="detection predictions JSONL -> end-to-end mode")
    ap.add_argument("--out", help="output JSONL for --predict")
    args = ap.parse_args()
    out_dir = ROOT / "models" / f"model_b_{args.arm}"
    out_res = ROOT / "results" / "interim" / f"model_b_{args.arm}.json"
    if args.predict:
        if not args.out:
            ap.error("--predict needs --out")
        predict(args, out_dir)
    else:
        if not args.train_records:
            ap.error("training needs --train-records")
        train(args, out_dir, out_res)


if __name__ == "__main__":
    main()
