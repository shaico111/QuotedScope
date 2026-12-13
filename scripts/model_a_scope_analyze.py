"""Metrics, uncertainty and the preregistered selection rule of the Model A scope study.

Everything is recomputed from the saved per-message scores; nothing is retrained.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import torch  # noqa: F401  (before numpy on Windows)
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import model_a_scope as M  # noqa: E402
from scripts.qs import detector as D  # noqa: E402
from scripts.qs.schema import STATES, read_jsonl  # noqa: E402

T = set(D.TOPICS)


def f1(tp, fp, fn):
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0


def div(a, b):
    return a / b if b else None


def tau_on(probs, names, golds) -> float:
    return M.tune_task_f1(probs, names, golds)[0]


def predictions(run, items, decode_mode, tau):
    """{item id: set of predicted labels} for one run under one decode and threshold (SI: top-1)."""
    out = {}
    for it, p in zip(items, run["probs"]):
        if run["meta"]["kind"] == "single":
            lab = run["names"][int(np.argmax(p))]
            out[it["id"]] = {lab} if decode_mode != "post" or lab in T else set()
        else:
            out[it["id"]] = set(D.decode(p, run["names"], tau, 3, decode_mode))
    return out


def dev_metrics(std, preds) -> dict:
    """Detection metrics on the 56 standard dev_eval messages; gold labels are all in scope."""
    tp, fp, fn = Counter(), Counter(), Counter()
    exact, byk, rec_state = 0, defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    multi = [0, 0]
    for r in std:
        g, p = set(r["gold"]), preds[r["id"]]
        for l in g & p: tp[l] += 1
        for l in p - g: fp[l] += 1
        for l in g - p: fn[l] += 1
        exact += p == g
        byk[len(g)][0] += p == g; byk[len(g)][1] += 1
        for l, s in zip(r["gold"], r["states"]):
            rec_state[s][0] += l in p; rec_state[s][1] += 1
        if len(g) >= 2:
            multi[0] += len(g & p); multi[1] += len(g)
    TP, FP, FN = sum(tp.values()), sum(fp.values()), sum(fn.values())
    topic = {l: {"precision": div(tp[l], tp[l] + fp[l]), "recall": div(tp[l], tp[l] + fn[l]),
                 "f1": f1(tp[l], fp[l], fn[l]), "support": tp[l] + fn[l]} for l in D.TOPICS}
    return {"precision": div(TP, TP + FP), "recall": div(TP, TP + FN), "micro_f1": f1(TP, FP, FN),
            "macro_f1": float(np.mean([v["f1"] for v in topic.values()])), "tp": TP, "fp": FP, "fn": FN,
            "exact_set": exact / len(std),
            "exact_by_k": {str(k): {"correct": v[0], "n": v[1]} for k, v in sorted(byk.items())},
            "recall_by_state": {s: {"found": rec_state[s][0], "n": rec_state[s][1]} for s in STATES},
            "multi_intent_recall": div(*multi), "declined_recall": div(*rec_state["DECLINED"]),
            "out_of_scope_labels": sum(v for l, v in fp.items() if l not in T), "per_topic": topic}


def challenge_metrics(items, preds) -> dict:
    by = defaultdict(list)
    for i in items:
        if i["set"] == "challenge":
            by[i["stratum"]].append(i)

    def far(rows, any_label=False):
        hit = [bool(preds[r["id"]] if any_label else preds[r["id"]] & T) for r in rows]
        return {"count": int(sum(hit)), "n": len(hit), "rate": div(sum(hit), len(hit))}

    def inscope(rows):
        tp = n = extra = exact = 0
        for r in rows:
            g, p = set(r["gold"]) & T, preds[r["id"]] & T
            tp += len(g & p); n += len(g); extra += bool(p - g); exact += p == g
        return {"recall": div(tp, n), "found": tp, "gold": n, "messages_with_extra": extra, "exact": exact,
                "n": len(rows)}

    out = {"oos": far(by["oos"]), "oos_neighbour": far([r for r in by["oos"] if r.get("neighbour")]),
           "oos_other": far([r for r in by["oos"] if not r.get("neighbour")]), "oos_any_label": far(by["oos"], True),
           "ambiguous": far(by["ambiguous"]), "no_intent": far(by["no_intent"])}
    for s in ("in_scope", "mixed", "authored_mixed", "authored_in"):
        out[s] = inscope(by[s])
    return out


def probe_metrics(items, preds) -> dict:
    out = defaultdict(lambda: [0, 0])
    for i in items:
        if i["set"] == "probe":
            k = f"{i['polarity']}/{'alone' if i['context'] == 'alone' else 'with_second_topic'}"
            out[k][0] += i["target"] in preds[i["id"]]; out[k][1] += 1
    return {k: {"found": v[0], "n": v[1]} for k, v in sorted(out.items())}


def load_runs(items) -> dict:
    runs = defaultdict(dict)
    ids = [i["id"] for i in items]
    for mp in sorted((M.PUB / "runs").glob("*.json")):
        meta = json.loads(mp.read_text(encoding="utf-8"))
        z = np.load(M.PRIV / "scores" / f"{mp.stem}.npz")
        if list(z["ids"]) != ids or meta["eval_items_sha256"] != M.sha(M.PRIV / "eval_items.jsonl"):
            raise RuntimeError(f"{mp.stem}: scores belong to a different evaluation item file")
        runs[meta["config"]][meta["seed"]] = {"meta": meta, "probs": z["probs"], "names": [str(n) for n in z["names"]]}
    return runs


def evaluate_run(run, items, std) -> dict:
    tune = [(i, p) for i, p in zip(items, run["probs"]) if i["set"] == "tune"]
    names, kind = run["names"], run["meta"]["kind"]
    res = {}
    if kind == "single":
        taus = {"task": None}
        modes = {"task": ("raw", None), "post": ("post", None)}
    else:
        tau = tau_on(np.stack([p for _, p in tune]), names, [set(i["gold"]) & T for i, _ in tune])
        ins = [(i, p) for i, p in tune if i["stratum"] != "single_oos"]
        taus = {"task": tau, "in_scope_tune": tau_on(np.stack([p for _, p in ins]), names,
                                                     [set(i["gold"]) & T for i, _ in ins])}
        modes = {"task": ("task", tau), "in_scope_tune": ("task", taus["in_scope_tune"])}
        if len(names) == 77:
            ref = run["meta"].get("tau_hist", tau)
            taus["historical"] = ref
            modes.update(raw=("raw", ref), post=("post", ref))
        elif kind == "historical":
            taus["historical"] = run["meta"]["tau_hist"]
            modes["raw"] = ("task", taus["historical"])
    for name, (mode, tau) in modes.items():
        preds = predictions(run, items, mode, tau)
        res[name] = {"tau": tau, "dev": dev_metrics(std, preds), "challenge": challenge_metrics(items, preds),
                     "probes": probe_metrics(items, preds)}
    return res


KEYS = {"micro_f1": lambda r: r["dev"]["micro_f1"], "precision": lambda r: r["dev"]["precision"],
        "recall": lambda r: r["dev"]["recall"], "macro_f1": lambda r: r["dev"]["macro_f1"],
        "exact_set": lambda r: r["dev"]["exact_set"], "multi_intent_recall": lambda r: r["dev"]["multi_intent_recall"],
        "declined_recall": lambda r: r["dev"]["declined_recall"], "oos_far": lambda r: r["challenge"]["oos"]["rate"],
        "oos_neighbour_far": lambda r: r["challenge"]["oos_neighbour"]["rate"],
        "no_intent_far": lambda r: r["challenge"]["no_intent"]["rate"],
        "mixed_recall": lambda r: r["challenge"]["mixed"]["recall"],
        "authored_mixed_recall": lambda r: r["challenge"]["authored_mixed"]["recall"],
        "tau": lambda r: r["tau"]}


def aggregate(per_seed: dict) -> dict:
    out = {}
    for k, get in KEYS.items():
        v = [get(r) for r in per_seed.values()]
        if any(x is None for x in v):
            continue
        out[k] = {"mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0,
                  "values": [round(float(x), 4) for x in v]}
    return out


def bootstrap_f1_diff(items, runs, a, b, std, decode_a="task", decode_b="task", results=None, n=10000, seed=13):
    """Paired bootstrap over dev messages of (seed-averaged micro-F1 of a) - (of b)."""
    seeds = sorted(set(runs[a]) & set(runs[b]))
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(std), np.full(len(std), 1 / len(std)), size=n)

    def counts(cfg, s, mode):
        preds = predictions(runs[cfg][s], items, mode, results[cfg][s][mode]["tau"])
        return np.array([[len(set(r["gold"]) & preds[r["id"]]), len(preds[r["id"]] - set(r["gold"])),
                          len(set(r["gold"]) - preds[r["id"]])] for r in std], dtype=float)

    def boot(cfg, mode):
        vals = []
        for s in seeds:
            t = W @ counts(cfg, s, mode)
            vals.append(2 * t[:, 0] / np.maximum(2 * t[:, 0] + t[:, 1] + t[:, 2], 1))
        return np.mean(vals, 0)

    d = boot(a, decode_a) - boot(b, decode_b)
    point = (np.mean([results[a][s][decode_a]["dev"]["micro_f1"] for s in seeds])
             - np.mean([results[b][s][decode_b]["dev"]["micro_f1"] for s in seeds]))
    return {"a": a, "b": b, "diff": float(point), "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
            "seeds": seeds, "n_messages": len(std)}


def select(agg: dict) -> dict:
    """PROTOCOL.md section 6."""
    multi = {c: v["task"] for c, v in agg.items() if not c.startswith("si-")}
    is77 = [c for c in multi if c.startswith("h77") or c.startswith("hist-A77")]
    ref = max(is77, key=lambda c: multi[c]["micro_f1"]["mean"])
    r = multi[ref]
    table = {}
    for c in multi:
        if c in is77:
            continue
        m = multi[c]
        g = lambda k, x=m: x[k]["mean"]
        checks = {"micro_f1": g("micro_f1") >= g("micro_f1", r) - 0.02,
                  "multi_intent_recall": g("multi_intent_recall") >= g("multi_intent_recall", r) - 0.02,
                  "declined_recall": g("declined_recall") >= g("declined_recall", r) - 0.10,
                  "oos_far": g("oos_far") <= 0.15 and g("oos_far") <= g("oos_far", r) + 0.10,
                  "mixed_recall": g("mixed_recall") >= g("mixed_recall", r) - 0.05,
                  "seed_stability": m["micro_f1"]["sd"] <= 0.03}
        table[c] = {"checks": checks, "eligible": all(checks.values()), "micro_f1": g("micro_f1"),
                    "oos_far": g("oos_far")}
    eligible = [c for c, v in table.items() if v["eligible"]]
    chosen = None
    if eligible:
        top = max(table[c]["micro_f1"] for c in eligible)
        close = [c for c in eligible if table[c]["micro_f1"] >= top - 0.01]
        chosen = min(close, key=lambda c: (table[c]["oos_far"], -table[c]["micro_f1"]))
    return {"reference_77": ref, "candidates": table, "selected": chosen}


def main():
    items = read_jsonl(M.PRIV / "eval_items.jsonl")
    std = [i for i in items if i["set"] == "dev_eval" and i["stratum"] == "standard"]
    runs = load_runs(items)
    results = {c: {s: evaluate_run(r, items, std) for s, r in sorted(v.items())} for c, v in runs.items()}
    agg = {c: {mode: aggregate({s: results[c][s][mode] for s in results[c]}) for mode in next(iter(results[c].values()))}
           for c in results}
    sel = select(agg)
    contrasts = []
    pairs = [("hist-A77-w6", "hist-A77-w1"), ("hist-A12-w1", "hist-A77-w1"), ("hist-A12-w1", "hist-A77-w6")]
    pairs += [(f"h12-{o}-{s}", f"h77-{o}-{s}") for o in ("all", "in") for s in M.SHARES]
    pairs += [(f"h{h}-{o}-high", f"h{h}-{o}-low") for h in (77, 12) for o in ("all", "in")]
    pairs += [(f"h{h}-{o}-low", f"h{h}-{o}-none") for h in (77, 12) for o in ("all", "in")]
    pairs += [(f"h{h}-all-{s}", f"h{h}-in-{s}") for h in (77, 12) for s in M.SHARES]
    if sel["selected"]:
        pairs.append((sel["selected"], sel["reference_77"]))
    for a, b in pairs:
        if a in results and b in results:
            contrasts.append(bootstrap_f1_diff(items, runs, a, b, std, results=results))
    meta = {c: {s: {k: r["meta"].get(k) for k in ("steps", "selected_step", "unique", "exposures", "train_seconds",
                                                  "device")} for s, r in sorted(v.items())} for c, v in runs.items()}
    out = {"run": M.RUN, "seeds": {c: sorted(v) for c, v in runs.items()}, "aggregate": agg, "selection": sel,
           "contrasts": contrasts, "training": meta, "per_seed": results}
    (M.PUB / "results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    (M.PUB / "tables.md").write_text(tables(out), encoding="utf-8")
    print((M.PUB / "tables.md").read_text(encoding="utf-8"))


def tables(out) -> str:
    agg = out["aggregate"]

    def cell(a, k, nd=3):
        return f"{a[k]['mean']:.{nd}f} ± {a[k]['sd']:.{nd}f}" if k in a else "-"

    cols = ["precision", "recall", "micro_f1", "macro_f1", "exact_set", "multi_intent_recall", "declined_recall",
            "oos_far", "oos_neighbour_far", "no_intent_far", "mixed_recall", "tau"]
    lines = [f"# Model A scope study, run {out['run']}", "",
             "Mean ± SD over seeds. dev_eval = 56 standard messages (96 mentions, 10 DECLINED); OOS = 384 screened "
             "out-of-scope messages; mixed = 96 constructed messages. `task` = common 12-topic decode and threshold.", ""]
    for mode in ("task", "raw", "post", "in_scope_tune"):
        rows = [(c, agg[c][mode]) for c in sorted(agg) if mode in agg[c]]
        if not rows:
            continue
        lines += [f"## Decode: {mode}", "", "| config | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        lines += [f"| {c} | " + " | ".join(cell(a, k) for k in cols) + " |" for c, a in rows]
        lines.append("")
    lines += ["## Paired bootstrap over dev messages (micro-F1, task decode, seed-averaged)", "",
              "| a | b | a − b | 95% CI |", "|---|---|---:|---|"]
    lines += [f"| {x['a']} | {x['b']} | {x['diff']:+.3f} | {x['ci95'][0]:+.3f} to {x['ci95'][1]:+.3f} |"
              for x in out["contrasts"]]
    sel = out["selection"]
    lines += ["", "## Selection (PROTOCOL.md §6)", "", f"Reference 77-output detector: `{sel['reference_77']}`. "
              f"Selected: `{sel['selected']}`.", "",
              "| 12-output config | " + " | ".join(next(iter(sel["candidates"].values()))["checks"]) + " | eligible |",
              "|---" * 8 + "|"]
    lines += [f"| {c} | " + " | ".join("pass" if v else "**fail**" for v in x["checks"].values())
              + f" | {'yes' if x['eligible'] else 'no'} |" for c, x in sorted(sel["candidates"].items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
