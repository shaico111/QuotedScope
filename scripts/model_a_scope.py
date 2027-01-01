"""Model A scope study (results/model_a_scope/PROTOCOL.md). Local training only; no API calls, no test data.

  python scripts/model_a_scope.py items                  # build and audit the evaluation texts
  python scripts/model_a_scope.py train [--only REGEX] [--seeds 13 21 ...]
  python scripts/model_a_scope.py analyze                # scripts/model_a_scope_analyze.py

Private outputs (messages, per-message scores) go to data/pipeline/model_a_scope/<RUN>/ (git-ignored),
aggregates and run metadata to results/model_a_scope/<RUN>/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch  # must be imported before pandas/pyarrow on Windows
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import detector as D  # noqa: E402
from scripts.qs.schema import read_jsonl, write_jsonl  # noqa: E402

RUN = "scope1-20261213"
PRIV = ROOT / "data" / "pipeline" / "model_a_scope" / RUN
PUB = ROOT / "results" / "model_a_scope" / RUN
CKPT = ROOT / "models" / "model_a_scope"
DATA = ROOT / "data" / "pipeline" / "run1" / "datasets"
CHALLENGE_CFG = ROOT / "configs" / "model_a_scope_challenge.json"
SEEDS = [13, 21, 42, 87, 100]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
BASE = "distilbert/distilbert-base-uncased"
TAUS = [round(0.05 * i, 2) for i in range(1, 20)]
STEPS, EVAL_EVERY, BS, LR, WD, WARMUP, MAXLEN = 1440, 288, 32, 5e-5, 0.01, 0.1, 128
SHARES = {"none": 0.0, "low": 0.02, "high": 0.11}
CONFIGS = [f"h{h}-{o}-{s}" for h in (77, 12) for o in ("all", "in") for s in SHARES]
HISTORICAL = {"hist-A77-w1": (None, 1), "hist-A77-w6": (None, 6), "hist-A12-w1": (D.TOPICS, 1)}
SINGLE = {"si-77": None, "si-12": D.TOPICS}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_commit() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def set_seed(s: int) -> None:
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


# ------------------------------------------------------------------------------------------------ evaluation items
def _ngrams(t: str) -> set:
    t = re.sub(r"\s+", " ", t.lower()).strip()
    return {t[i:i + 5] for i in range(max(1, len(t) - 4))}


def build_items() -> list[dict]:
    """Every text any detector is scored on. `gold` = BANKING77 label names (all of them, not only the 12)."""
    cfg = json.loads(CHALLENGE_CFG.read_text(encoding="utf-8"))
    pools = D.load_pools()
    items = []

    def add(iid, set_, text, gold, stratum, **extra):
        items.append({"id": iid, "set": set_, "text": text, "gold": gold, "stratum": stratum, **extra})

    for r in pools["dev_tune"].itertuples():
        add(r.source_id, "tune", r.text, [r.label], "single_in" if r.label in D.TOPICS else "single_oos")
    for r in read_jsonl(DATA / "dev_tune.jsonl"):
        add(r["record_id"], "tune", r["message"], [i["label"] for i in r["intents"]], "generated")
    for r in read_jsonl(DATA / "dev_eval.jsonl"):
        add(r["record_id"], "dev_eval", r["message"], [i["label"] for i in r["intents"]], r["role"],
            states=[i["state"] for i in r["intents"]])

    # challenge: dev_eval-pool sources never used to anchor generation, plus authored / constructed messages
    specs = json.loads((ROOT / "data" / "pipeline" / "run1" / "specs.json").read_text(encoding="utf-8"))
    used = {i["source_id"] for s in specs for i in s["intents"]}
    train_texts = list(pools["train"]["text"])
    for f in ("train_main", "arm_S", "arm_CF"):
        train_texts += [r["message"] for r in read_jsonl(DATA / f"{f}.jsonl")]
    generated = [r["message"] for f in ("dev_tune", "dev_eval_all") for r in read_jsonl(DATA / f"{f}.jsonl")]
    refs = [_ngrams(t) for t in train_texts + generated]

    def near_dup(text):
        g = _ngrams(text)
        return any(len(g & r) / len(g | r) >= 0.8 for r in refs)

    neigh = {l for v in cfg["neighbour_labels"].values() for l in v}
    amb = set(cfg["ambiguous_source_ids"]["ids"])
    dropped, oos, ins = [], [], []
    for r in pools["dev_eval"].sort_values("source_id").itertuples():
        if r.source_id in used:
            continue
        if near_dup(r.text):
            dropped.append(r.source_id); continue
        if r.label in D.TOPICS:
            ins.append(r)
            add(f"ch-in-{r.source_id}", "challenge", r.text, [r.label], "in_scope", provenance="BANKING77 label")
        else:
            st = "ambiguous" if r.source_id in amb else "oos"
            add(f"ch-oos-{r.source_id}", "challenge", r.text, [r.label], st, provenance="BANKING77 label, screened",
                neighbour=r.label in neigh)
            if st == "oos":
                oos.append(r)
    rng = random.Random(cfg["seed"])
    n = 0
    for a in ins:
        for j, b in enumerate(rng.sample(oos, cfg["mixed_per_in_scope_source"])):
            x, y = (a.text, b.text) if j % 2 == 0 else (b.text, a.text)
            add(f"ch-mix-{n:03d}", "challenge", f"{x.strip()} Also, {y.strip()}", [a.label, b.label], "mixed",
                provenance="constructed by script", cluster=a.source_id); n += 1
    for i, t in enumerate(cfg["authored_no_intent"]):
        if not near_dup(t):
            add(f"ch-none-{i:02d}", "challenge", t, [], "no_intent", provenance="authored")
    for key, stratum in (("authored_mixed", "authored_mixed"), ("authored_hard_in_scope", "authored_in")):
        for i, m in enumerate(cfg[key]):
            add(f"ch-{stratum}-{i:02d}", "challenge", m["text"], m["labels"], stratum, provenance="authored")
    for i, p in enumerate(cfg["refusal_probes"]):
        add(f"probe-{i:02d}", "probe", p["text"], p["labels"], "probe", pair=p["pair"], target=p["target"],
            polarity=p["polarity"], context=p["context"])
    PRIV.mkdir(parents=True, exist_ok=True); PUB.mkdir(parents=True, exist_ok=True)
    write_jsonl(PRIV / "eval_items.jsonl", items)
    counts = pd.Series([f"{i['set']}/{i['stratum']}" for i in items]).value_counts().sort_index().to_dict()
    manifest = {"run": RUN, "counts": counts, "dropped_near_duplicates": len(dropped),
                "neighbour_oos": sum(bool(i.get("neighbour")) and i["stratum"] == "oos" for i in items),
                "eval_items_sha256": sha(PRIV / "eval_items.jsonl"), "challenge_config_sha256": sha(CHALLENGE_CFG),
                "dataset_sha256": {p.name: sha(p) for p in sorted(DATA.glob("*.jsonl"))},
                "sources_manifest_sha256": sha(ROOT / "data" / "manifests" / "sources.csv")}
    (PUB / "items_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(manifest["counts"], indent=1), "dropped near-dups:", len(dropped))
    return items


# ------------------------------------------------------------------------------------------------ training
def tune_task_f1(probs: np.ndarray, names: list[str], golds: list[set]) -> tuple[float, float]:
    """(best tau, micro-F1) under the common task-level criterion; ties -> smaller tau."""
    best = (TAUS[0], -1.0)
    for tau in TAUS:
        tp = fp = fn = 0
        for p, g in zip(probs, golds):
            s = set(D.decode(p, names, tau, 3, "task"))
            tp += len(s & g); fp += len(s - g); fn += len(g - s)
        f = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0
        if f > best[1]:
            best = (tau, f)
    return best


class Stream:
    """Endless shuffled passes over a list: every example is used once before any is repeated."""
    def __init__(self, data, seed):
        self.data, self.rng, self.q, self.drawn = data, np.random.default_rng(seed), [], 0

    def take(self, n):
        out = []
        while len(out) < n:
            if not self.q:
                self.q = list(self.rng.permutation(len(self.data)))
            out.append(self.data[self.q.pop()])
        self.drawn += n
        return out


def training_data(head: int, originals: str):
    names = D.output_names(head)
    l2i = {n: i for i, n in enumerate(names)}
    pool = D.load_pools(("train",))["train"]
    if originals == "in":
        pool = pool[pool["label"].isin(D.TOPICS)]
    orig = [(t, [l2i[l]] if l in l2i else []) for t, l in zip(pool["text"], pool["label"])]
    gen = [(r["message"], sorted(l2i[i["label"]] for i in r["intents"])) for r in read_jsonl(DATA / "train_main.jsonl")]
    return names, orig, gen


def train_matched(cfg_name: str, seed: int, items: list[dict], steps: int = STEPS):
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
    head, originals, share_name = cfg_name[1:].split("-")
    head, share = int(head), SHARES[share_name]
    names, orig, gen = training_data(head, originals)
    set_seed(seed)
    tok = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForSequenceClassification.from_pretrained(
        BASE, num_labels=head, problem_type="multi_label_classification",
        id2label=dict(enumerate(names)), label2id={n: i for i, n in enumerate(names)}).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WD)
    sched = get_linear_schedule_with_warmup(opt, int(WARMUP * steps), steps)
    so, sg = Stream(orig, seed), Stream(gen, seed + 1)
    tune = [i for i in items if i["set"] == "tune"]
    tune_gold = [set(i["gold"]) & set(D.TOPICS) for i in tune]
    acc, best, best_state, history, t0 = 0.0, -1.0, None, [], time.time()
    for step in range(1, steps + 1):
        acc += BS * share
        n_gen = int(acc + 1e-9); acc -= n_gen
        part = so.take(BS - n_gen) + sg.take(n_gen)
        enc = tok([p[0] for p in part], truncation=True, max_length=MAXLEN, padding=True, return_tensors="pt")
        y = torch.zeros(len(part), head)
        for r, p in enumerate(part):
            y[r, p[1]] = 1.0
        enc["labels"] = y
        model.train()
        enc = {k: v.to(DEVICE) for k, v in enc.items()}
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=DEVICE == "cuda"):
            loss = model(**enc).loss
        loss.backward(); opt.step(); sched.step(); opt.zero_grad()
        if step % EVAL_EVERY == 0 or step == steps:
            probs = D.predict_probs(model, tok, [i["text"] for i in tune], DEVICE, MAXLEN)
            tau, f = tune_task_f1(probs, names, tune_gold)
            history.append({"step": step, "loss": round(float(loss.item()), 4), "tau": tau, "tune_micro_f1": round(f, 4)})
            if f > best:
                best, best_state = f, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    sel = max(history, key=lambda h: h["tune_micro_f1"])
    meta = {"kind": "matched", "config": cfg_name, "seed": seed, "head": head, "originals": originals,
            "generated_share": share, "steps": steps, "selected_step": sel["step"], "tau_task": sel["tau"],
            "unique": {"originals": len(orig), "generated": len(gen) if share else 0},
            "exposures": {"originals": so.drawn, "generated": sg.drawn}, "history": history,
            "train_seconds": round(time.time() - t0, 1)}
    if seed == 13:
        out = CKPT / f"{cfg_name}_s13"
        model.save_pretrained(out); tok.save_pretrained(out)
        D.write_meta(out, tau=sel["tau"], labels=names, decode_mode="task", run=RUN, config=cfg_name, seed=seed,
                     dataset_sha256={"train_main.jsonl": sha(DATA / "train_main.jsonl")}, git_commit=git_commit())
    return model, tok, names, meta


def _notebook_model_a(ns: dict) -> None:
    """Load the historical training code (notebook 06) so it is re-run, not re-implemented."""
    nb = json.loads((ROOT / "notebooks" / "midterm" / "06_train_evaluate.ipynb").read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    for marker in ("def records_to_examples", "def train_model_a"):
        src = next(c for c in cells if marker in c)
        src = src.split("\ndef predict_model_a")[0]
        exec(compile(src, f"notebook06:{marker}", "exec"), ns)


def train_historical(name: str, seed: int, items):
    labels, weight = HISTORICAL[name]
    ns = {"torch": torch, "np": np, "pd": pd, "json": json, "Path": Path, "ROOT": ROOT, "P": None}
    _notebook_model_a(ns)
    out = CKPT / f"{name}_s{seed}"
    res = ns["train_model_a"]([DATA / "train_main.jsonl"], [DATA / "dev_tune.jsonl"], seed=seed, tag=RUN,
                              labels=list(labels) if labels else None, generated_weight=weight,
                              model_dir=out, results=PRIV / "historical" / f"{name}_s{seed}.json")
    det = D.Detector(out)
    steps = res["history"][-1]["steps"]
    size = res["train_size"]
    epochs = res["history"][-1]["epoch"]
    meta = {"kind": "historical", "config": name, "seed": seed, "head": len(det.names), "steps": steps,
            "selected_step": res["history"][res["selected_epoch"] - 1]["steps"], "tau_hist": res["tau"],
            "unique": {"originals": size["banking77_singles"], "generated": size["generated_records"]},
            "exposures": {"originals": size["banking77_singles"] * epochs,
                          "generated": size["generated_records"] * size["generated_repeat_factor"] * epochs},
            "history": res["history"], "train_seconds": res["runtime_s"]}
    model, tok, names = det.model, det.tok, det.names
    keep = seed == 13
    return model, tok, names, meta, (None if keep else out)


def train_single(name: str, seed: int, items):
    from scripts import train_single_intent as SI
    out = CKPT / f"{name}_s{seed}"
    res_path = PRIV / "historical" / f"{name}_s{seed}.json"
    labels = SINGLE[name]
    t0 = time.time()
    SI.main(labels=list(labels) if labels else None, seed=seed, out_model=out, out_res=res_path)
    res = json.loads(res_path.read_text(encoding="utf-8"))
    det = SingleIntentScores(out)
    steps = int(np.ceil(res["train_size"] / 32)) * len(res["history"])
    meta = {"kind": "single", "config": name, "seed": seed, "head": len(det.names), "steps": steps,
            "selected_epoch": res["selected_epoch"], "unique": {"originals": res["train_size"], "generated": 0},
            "exposures": {"originals": res["train_size"] * len(res["history"]), "generated": 0},
            "history": res["history"], "train_seconds": round(time.time() - t0, 1)}
    return det, meta, (None if seed == 13 else out)


class SingleIntentScores:
    def __init__(self, model_dir):
        from scripts.baselines import SingleIntent
        self.clf = SingleIntent(model_dir)
        self.names = self.clf.names

    def scores(self, texts):
        return self.clf.probs(texts)


def run_one(name: str, seed: int, items: list[dict]) -> None:
    meta_path = PUB / "runs" / f"{name}_s{seed}.json"
    score_path = PRIV / "scores" / f"{name}_s{seed}.npz"
    if meta_path.exists() and score_path.exists():
        print("skip (done):", name, seed); return
    texts = [i["text"] for i in items]
    cleanup = None
    if name in SINGLE:
        det, meta, cleanup = train_single(name, seed, items)
        probs, names = det.scores(texts), det.names
        del det
    else:
        if name in HISTORICAL:
            model, tok, names, meta, cleanup = train_historical(name, seed, items)
        else:
            model, tok, names, meta = train_matched(name, seed, items)
        probs = D.predict_probs(model, tok, texts, DEVICE, MAXLEN)
        del model
    torch.cuda.empty_cache()
    score_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(score_path, probs=probs.astype(np.float32), ids=np.array([i["id"] for i in items]),
                        names=np.array(names))
    meta.update(run=RUN, device=torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu",
                versions={"python": platform.python_version(), "torch": torch.__version__,
                          "transformers": __import__("transformers").__version__},
                checkpoint=BASE, batch_size=BS, lr=LR, weight_decay=WD, max_length=MAXLEN,
                eval_items_sha256=sha(PRIV / "eval_items.jsonl"), git_commit=git_commit(),
                command=" ".join(["python", "scripts/model_a_scope.py"] + sys.argv[1:]),
                run_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    if cleanup:
        shutil.rmtree(cleanup, ignore_errors=True)
    print(f"done {name} seed {seed} ({meta['train_seconds']} s)", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["items", "train", "analyze"])
    ap.add_argument("--only", default=".*")
    ap.add_argument("--seeds", type=int, nargs="*", default=SEEDS)
    a = ap.parse_args(argv)
    if a.cmd == "items":
        build_items()
    elif a.cmd == "train":
        items = read_jsonl(PRIV / "eval_items.jsonl")
        for seed in a.seeds:                       # seed by seed, so partial runs stay matched
            for name in [*HISTORICAL, *CONFIGS, *SINGLE]:
                if re.fullmatch(a.only, name):
                    run_one(name, seed, items)
    else:
        from scripts import model_a_scope_analyze
        model_a_scope_analyze.main()


if __name__ == "__main__":
    main()
