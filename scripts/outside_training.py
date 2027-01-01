"""Does training on messages by other people help on writers the model has not seen? (docs/post_midterm/24_outside_training.md)

    python -m scripts.outside_training                  recompute the published tables from saved predictions, CPU only
    python -m scripts.outside_training --train 0 1      train again (part 0 of 1); needs a GPU and the data of notebook 01

A: the final Joint CF models, no new training. B: the same training data plus messages by the outside writers of the
other five groups. C: the same training data plus as many generated rewordings (S). The outside labels are AI labels.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

if "--train" in sys.argv:
    import torch  # before pandas on Windows; scoring does not need it
import numpy as np

from scripts import outside_writers as O, run2_data as D
from scripts.qs import score_v2 as sc

ROOT = Path(__file__).resolve().parents[1]
SAVED = O.DATA / "training_predictions.json"
NEW = ROOT / "models" / "outside_training"  # git-ignored
STEPS, BATCH, FOLDS = 800, 32, 6


def read(name: str) -> list[dict]:
    return D.read(D.PUBLIC / f"{name}.jsonl")


def added(arm: str, fold: int, gold: list[dict], folds: dict) -> list[dict]:
    """What B or C adds to the CF training set when the writers of `fold` are tested."""
    others = [r for r in gold if folds[r["writer"]] != fold]
    if arm == "B":
        return [{**r, "message": r["english"]} for r in others]
    rewordings = [r for r in read("arm_S") if r["record_id"].endswith(":S")]
    return [rewordings[i] for i in np.random.default_rng(1000 + fold).permutation(len(rewordings))[:len(others)]]


def train_again(part: int, parts: int) -> None:
    from transformers import AutoTokenizer, get_linear_schedule_with_warmup

    from scripts.qs import joint as J
    from scripts.qs.detector import load_pools

    cfg = json.loads((ROOT / "results/run2/dev_comparison.json").read_text(encoding="utf-8"))["chosen"]["att"]
    gold, _, _ = O.load()
    folds = json.loads(SAVED.read_text(encoding="utf-8"))["folds"]
    base = read("train_main") + [r for r in read("arm_CF") if r["record_id"].endswith(":CF")]
    questions = load_pools(("train",))["train"]
    singles = [(t, [{"label": x}] if x in J.LABELS else []) for t, x in zip(questions["text"], questions["label"])]
    tune, dev = read("dev_tune"), read("dev_eval")

    def endless(data, seed):
        rng, queue = np.random.default_rng(seed), []

        def take(n):
            out = []
            while len(out) < n:
                if not queue:
                    queue.extend(rng.permutation(len(data)))
                out.append(data[queue.pop()])
            return out
        return take

    NEW.mkdir(parents=True, exist_ok=True)
    jobs = [(arm, fold, seed) for seed in O.SEEDS for fold in range(FOLDS) for arm in "BC"]
    for arm, fold, seed in jobs[part::parts]:
        path = NEW / f"{arm}_{fold}_{seed}.json"
        if path.exists():
            continue
        tok = AutoTokenizer.from_pretrained(J.CHECKPOINT)
        random.seed(seed), np.random.seed(seed), torch.manual_seed(seed), torch.cuda.manual_seed_all(seed)
        model = J.new_model("att").to("cuda")
        opt = torch.optim.AdamW(J.param_groups(model, cfg["lr"], 1e-3), weight_decay=0.01)
        sched = get_linear_schedule_with_warmup(opt, int(0.1 * STEPS), STEPS)
        n = round(BATCH * cfg["share"])
        whole = endless([(r["message"], r["intents"]) for r in base + added(arm, fold, gold, folds)], seed)
        single = endless(singles, seed + 1)
        for _ in range(STEPS):
            batch = whole(n) + single(BATCH - n)
            enc = tok([t for t, _ in batch], truncation=True, max_length=128, padding=True, return_tensors="pt").to("cuda")
            y = torch.stack([J.targets(x) for _, x in batch]).to("cuda")
            model.train()
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                out = model(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            J.loss_of("att", out.float(), y, cfg["lam"]).backward()
            opt.step(), sched.step(), opt.zero_grad()
        cut, _ = J.tune("att", J.predict(model, tok, [r["message"] for r in tune]), [r["intents"] for r in tune])
        test = [{**r, "message": r["english"]} for r in gold if folds[r["writer"]] == fold]
        result = {}
        for name, rows in (("test", test), ("dev_eval", dev)):
            p = J.predict(model, tok, [r["message"] for r in rows])
            result[name] = J.rows("att", p, cut, rows)
            result[name + "_given"] = J.rows("att", p, cut, rows, given=True)
        path.write_text(json.dumps({"cut": cut, **result}), encoding="utf-8")
        print(path.stem, cut, flush=True)
        del model
        torch.cuda.empty_cache()


def nearest(gold: list[dict], folds: dict) -> np.ndarray:
    """Highest character n-gram similarity of each message to a message in another group, which B trains on."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    x = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit_transform([r["english"] for r in gold])
    sim, fold = (x @ x.T).toarray(), np.array([folds[r["writer"]] for r in gold])
    sim[fold[:, None] == fold[None]] = -1
    return sim.max(1)


def main() -> None:
    gold, published, _ = O.load()
    saved = json.loads(SAVED.read_text(encoding="utf-8"))
    folds, runs = saved["folds"], {f"A_{s}": published[f"att_CF_{s}"] for s in O.SEEDS} | saved["runs"]
    f1 = lambda rows, arm: np.mean([sc.ratio(sc.f1_units(rows, O.predicted(runs, arm, s, "end_to_end", rows))) for s in O.SEEDS])  # noqa: E731

    print("What is added for the six groups")
    for arm in "BC":
        sets = [added(arm, k, gold, folds) for k in range(FOLDS)]
        states = Counter(x["state"] for rows in sets for r in rows for x in r["intents"])
        print(f"  {arm}: {min(map(len, sets))}-{max(map(len, sets))} messages, {sum(states.values()) / sum(map(len, sets)):.2f} intents each,",
              {s: f"{n / sum(states.values()):.0%}" for s, n in states.most_common()})

    views = {"All": gold} | {name: [r for r in gold if r["language"] == code] for name, code in
                             (("English", "EN"), ("Hebrew, translated", "HE"), ("Russian, translated", "RU"))}
    views["Both AI labellers agreed"] = [r for r in gold if r["label_source"] == "both_agree"]
    # the only two scored messages in different groups whose writers received the same situation
    views["Without the two messages about a shared situation"] = [r for r in gold if r["record_id"] not in ("outside-079", "outside-124")]
    sets = [(folds[r["writer"]], {(x["label"], x["state"]) for x in r["intents"]}) for r in gold]
    seen = [any(f != g and a == b for g, b in sets) for f, a in sets]
    views["Same label set in B's outside messages"] = [r for r, s in zip(gold, seen) if s]
    views["Label set not in B's outside messages"] = [r for r, s in zip(gold, seen) if not s]
    close = nearest(gold, folds)
    for name, keep in zip(("Least similar third", "Middle third", "Most similar third"),
                          (np.digitize(close, np.quantile(close, [1 / 3, 2 / 3])) == b for b in range(3))):
        views[name] = [r for r, k in zip(gold, keep) if k]
    for name, rows in views.items():
        print(f"\n{name}: {len(rows)} messages, {len({r['writer'] for r in rows})} writers")
        for arm in "ABC":
            m = O.measures(rows, runs, arm)
            print(f"  {arm} tuple F1 {m['tuple_f1']:.3f}  intent F1 {m['intent_f1']:.3f}  whole message {m['whole']:.1%}"
                  f"  state, intents given {m['state_given']:.1%}  missed intents {m['missed']}")
        for a, b in ("BA", "BC", "CA"):
            print(f"  {a} - {b} {{:+.3f}} [{{:+.3f}}, {{:+.3f}}]".format(*O.difference(rows, runs, [a], [b])))

    print()
    for arm in "ABC":
        print(arm, "intents given, read as ACTIVE:", {s: f"{a}/{n}" for s, (a, n) in O.measures(gold, runs, arm)["read_as_active"].items()})
    for arm in "ABC":
        found = [(r["intents"], O.predicted(runs, arm, s, "end_to_end", [r])[0]["intents"]) for s in O.SEEDS for r in gold]
        wrong = sum(len({x["label"] for x in p} - {x["label"] for x in g}) for g, p in found)
        print(f"{arm} wrongly added intents {wrong}, correct empty answers {sum(not g and not p for g, p in found)}/{sum(not g for g, _ in found)}")
    gain = [f1(rows, "B") - f1(rows, "A") for w in sorted(folds) for rows in [[r for r in gold if r["writer"] == w]]]
    print(f"B better than A for {sum(g > 0 for g in gain)} of {len(gain)} writers, smallest gain {min(gain):+.3f}")

    dev = read("dev_eval")
    single, pairs = [r for r in dev if r["role"] == "standard"], [r for r in dev if r["role"] != "standard"]
    print("\nGenerated development messages")
    for arm in "ABC":
        models = [m for k, m in saved["dev_eval"].items() if k[0] == arm]
        rows = lambda m, g: [{"record_id": r["record_id"], "invalid": False,  # noqa: E731
                              "intents": [{"label": k, "state": v} for k, v in m[r["record_id"]].items()]} for r in g]
        print(f"  {arm} ({len(models)} models) tuple F1 {np.mean([sc.ratio(sc.f1_units(single, rows(m, single))) for m in models]):.3f}"
              f"  both messages of a pair {np.mean([sc.ratio(sc.pair_units(pairs, rows(m, pairs))[:2]) for m in models]):.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs=2, type=int, metavar=("PART", "PARTS"))
    args = ap.parse_args()
    train_again(*args.train) if args.train else main()
