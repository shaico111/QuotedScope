"""Metrics for QuotedScope.

  python scripts/evaluate.py --gold GOLD.jsonl \
      [--detection NAME=PRED.jsonl ...] [--tagging NAME=PRED.jsonl ...] [--e2e NAME=PRED.jsonl ...] \
      --out results/xxx.json [--md results/xxx.md]

Standard metrics use only gold records with role "standard" (or missing/None). Contrast-pair and probe records are
robustness subsets (linked by group_id) and never enter the standard metrics.
Invalid outputs: detection -> empty set for F1, incorrect for exact-set / k-accuracy / zero-intent failure (not FP);
tagging -> wrong for state and every attribute, own INVALID confusion column; end-to-end -> no tuples, exact set wrong.
A gold item without any prediction row is treated as invalid and counted under "missing".
--e2e files may be end-to-end format ({"intents": [...]}) or tagging format (one row per predicted intent, e.g. the
output of `baselines.py cue-rules --pairs ...`); in the latter, records with no row have an empty prediction.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.schema import STATE_TO_ATTRS, STATES, read_jsonl  # noqa: E402

ATTRS = ["status", "polarity", "timing"]
INVALID = "INVALID"


# --------------------------------------------------------------------------------------------------
def frac(c: int, n: int) -> dict:
    return {"count": int(c), "n": int(n), "rate": (c / n) if n else None}


def acc(c: int, n: int) -> dict:
    return {"correct": int(c), "n": int(n), "acc": (c / n) if n else None}


def f1(tp: int, fp: int, fn: int):
    d = 2 * tp + fp + fn
    return 2 * tp / d if d else 0.0


def pct(x, nd=1):
    return "n/a" if x is None else f"{100 * x:.{nd}f}%"


def fnum(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


def sfrac(d: dict) -> str:                       # "1/10 (10%)"
    return f"{d['count']}/{d['n']} ({pct(d['rate'], 0)})" if d["n"] else "0/0 (n/a)"


def sacc(d: dict) -> str:                        # "0.800 (n=10)"
    return f"{fnum(d['acc'])} (n={d['n']})"


def is_standard(r: dict) -> bool:
    return r.get("role") in (None, "standard")


def bootstrap_ci(per_unit_values_a, per_unit_values_b, n: int = 10000, seed: int = 13):
    """Paired bootstrap of mean(a - b) resampling units (rows). 1-D inputs: one value per unit. 2-D inputs
    (units x seeds): per resample, the mean over seeds of the per-seed difference.
    Returns (mean_diff, ci_low_2.5, ci_high_97.5)."""
    d = np.asarray(per_unit_values_a, dtype=float) - np.asarray(per_unit_values_b, dtype=float)
    if d.ndim == 2:
        d = d.mean(1)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    means = d[idx].mean(1)
    return float(d.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


# --------------------------------------------------------------------------------------------------
# Detection
# --------------------------------------------------------------------------------------------------
def detection_metrics(gold: list[dict], pred_rows: list[dict]) -> dict:
    pred = {p["record_id"]: p for p in pred_rows}
    tp = Counter(); fp = Counter(); fn = Counter()
    n_inv = n_missing = 0
    exact = kacc = 0
    byk = defaultdict(lambda: [0, 0, 0])            # n, exact, kacc
    z_n = z_fp = z_fail = 0
    for r in gold:
        g = {i["label"] for i in r["intents"]}
        p = pred.get(r["record_id"])
        missing = p is None
        inv = missing or bool(p.get("invalid"))
        n_missing += missing; n_inv += inv
        ps = set() if inv else set(p["labels"])
        for l in g & ps: tp[l] += 1
        for l in ps - g: fp[l] += 1
        for l in g - ps: fn[l] += 1
        ok_exact = (not inv) and ps == g
        ok_k = (not inv) and len(ps) == len(g)
        exact += ok_exact; kacc += ok_k
        k = len(g)
        byk[k][0] += 1; byk[k][1] += ok_exact; byk[k][2] += ok_k
        if k == 0:
            z_n += 1; z_fp += (not inv and len(ps) > 0); z_fail += (inv or len(ps) > 0)
    n = len(gold)
    TP, FP, FN = sum(tp.values()), sum(fp.values()), sum(fn.values())
    present = sorted({i["label"] for r in gold for i in r["intents"]})
    macro = float(np.mean([f1(tp[l], fp[l], fn[l]) for l in present])) if present else None
    return {
        "n_messages": n,
        "micro_f1": f1(TP, FP, FN), "micro_counts": {"tp": TP, "fp": FP, "fn": FN},
        "macro_f1": macro, "labels_present": len(present), "labels_total": 77,
        "exact_set": acc(exact, n), "k_accuracy": acc(kacc, n),
        "by_k": {str(k): {"n": v[0], "exact_set": acc(v[1], v[0]), "k_accuracy": acc(v[2], v[0])} for k, v in sorted(byk.items())},
        "zero_intent_fp": frac(z_fp, z_n), "zero_intent_failure": frac(z_fail, z_n),
        "invalid": frac(n_inv, n), "missing_predictions": n_missing,
    }


# --------------------------------------------------------------------------------------------------
# Tagging
# --------------------------------------------------------------------------------------------------
def gold_instances(records: list[dict]) -> list[dict]:
    out = []
    for r in records:
        k = len(r["intents"])
        for pos, i in enumerate(r["intents"], 1):
            out.append({"rid": r["record_id"], "label": i["label"], "state": i["state"], "pos": pos, "k": k})
    return out


def align_tagging(instances: list[dict], pred_rows: list[dict]):
    """Pair each gold instance with its prediction row, matching on (record_id, label) in occurrence order."""
    by = defaultdict(list)
    for p in pred_rows:
        by[(p["record_id"], p["label"])].append(p)
    seen = Counter()
    out = []
    for g in instances:
        key = (g["rid"], g["label"])
        lst = by.get(key, [])
        p = lst[seen[key]] if seen[key] < len(lst) else None
        seen[key] += 1
        out.append(p)
    return out


def decoded(p):
    """Decoded predicted state, or None if missing/invalid."""
    if p is None or p.get("invalid") or p.get("state") not in STATES:
        return None
    return p["state"]


def tagging_metrics(gold: list[dict], pred_rows: list[dict]) -> dict:
    inst = gold_instances(gold)
    preds = align_tagging(inst, pred_rows)
    n = len(inst)
    n_missing = sum(p is None for p in preds)
    pst = [decoded(p) for p in preds]
    correct = [ps == g["state"] for g, ps in zip(inst, pst)]
    n_inv = sum(ps is None for ps in pst)

    # confusion (gold rows x predicted cols + INVALID)
    conf = {g: {s: 0 for s in STATES + [INVALID]} for g in STATES}
    for g, ps in zip(inst, pst):
        conf[g["state"]][ps if ps else INVALID] += 1
    present = [s for s in STATES if sum(conf[s].values()) > 0]
    f1s = {}
    for s in present:
        tp = conf[s][s]
        fn = sum(conf[s].values()) - tp
        fp = sum(conf[g][s] for g in STATES if g != s)
        f1s[s] = f1(tp, fp, fn)

    attr = {}
    for a in ATTRS:
        c = m = 0
        for g, ps in zip(inst, pst):
            gv = STATE_TO_ATTRS[g["state"]][a]
            if gv is None:
                continue
            m += 1
            c += (ps is not None and STATE_TO_ATTRS[ps][a] == gv)
        attr[a] = acc(c, m)

    def grouped(keyf):
        d = defaultdict(lambda: [0, 0])
        for g, ok in zip(inst, correct):
            d[keyf(g)][0] += 1; d[keyf(g)][1] += ok
        return {str(k): acc(v[1], v[0]) for k, v in sorted(d.items())}

    out = {
        "n_messages": len(gold), "n_instances": n,
        "state_accuracy": acc(sum(correct), n),
        "state_macro_f1": float(np.mean(list(f1s.values()))) if f1s else None,
        "per_state_f1": {s: {"f1": v, "support": sum(conf[s].values())} for s, v in f1s.items()},
        "states_present": len(present),
        "decoded_attribute_accuracy": attr,
        "confusion": conf,
        "accuracy_by_position": grouped(lambda g: g["pos"]),
        "accuracy_by_k": grouped(lambda g: g["k"]),
        "invalid": frac(n_inv, n), "missing_predictions": n_missing,
    }
    # Model B head diagnostics (raw heads present in file)
    if any(all(a in p for a in ATTRS) for p in pred_rows):
        heads = {}
        for a in ATTRS:
            c = m = 0
            for g, p in zip(inst, preds):
                gv = STATE_TO_ATTRS[g["state"]][a]
                if gv is None:
                    continue
                m += 1
                c += (p is not None and p.get(a) == gv)
            heads[a] = acc(c, m)
        out["head_diagnostics"] = heads
    return out


# --------------------------------------------------------------------------------------------------
# End-to-end
# --------------------------------------------------------------------------------------------------
def e2e_normalise(pred_rows: list[dict]) -> dict:
    """-> {record_id: {"intents": [(label, state)], "invalid": bool}} from e2e or tagging-format rows."""
    out = {}
    for p in pred_rows:
        rid = p["record_id"]
        if "intents" in p:
            out[rid] = {"intents": [(i["label"], i["state"]) for i in p["intents"]], "invalid": bool(p.get("invalid"))}
        else:
            e = out.setdefault(rid, {"intents": [], "invalid": False})
            if p.get("invalid") or p.get("state") not in STATES:
                e["invalid"] = True
            else:
                e["intents"].append((p["label"], p["state"]))
    return out


def e2e_metrics(gold: list[dict], pred_rows: list[dict]) -> dict:
    tagging_format = bool(pred_rows) and "intents" not in pred_rows[0]
    pred = e2e_normalise(pred_rows)
    tp = fp = fn = 0
    exact = n_inv = n_missing = 0
    byk = defaultdict(lambda: [0, 0])
    for r in gold:
        g = Counter((i["label"], i["state"]) for i in r["intents"])
        p = pred.get(r["record_id"])
        if p is None:
            if tagging_format:
                p = {"intents": [], "invalid": False}
            else:
                p = {"intents": [], "invalid": True}; n_missing += 1
        inv = p["invalid"]
        n_inv += inv
        ps = Counter() if inv else Counter(p["intents"])
        t = sum((g & ps).values())
        tp += t; fp += sum(ps.values()) - t; fn += sum(g.values()) - t
        ok = (not inv) and ps == g
        exact += ok
        k = len(r["intents"])
        byk[k][0] += 1; byk[k][1] += ok
    n = len(gold)
    return {"n_messages": n, "n_gold_tuples": tp + fn, "tuple_micro_f1": f1(tp, fp, fn), "tuple_counts": {"tp": tp, "fp": fp, "fn": fn},
            "exact_tuple_set": acc(exact, n), "by_k": {str(k): acc(v[1], v[0]) for k, v in sorted(byk.items())},
            "invalid": frac(n_inv, n), "missing_predictions": n_missing, "input_format": "tagging" if tagging_format else "e2e"}


# --------------------------------------------------------------------------------------------------
# Robustness (tagging predictions)
# --------------------------------------------------------------------------------------------------
def message_correct(r: dict, pred_by: dict) -> bool:
    seen = Counter()
    for i in r["intents"]:
        key = (r["record_id"], i["label"])
        lst = pred_by.get(key, [])
        p = lst[seen[key]] if seen[key] < len(lst) else None
        seen[key] += 1
        if decoded(p) != i["state"]:
            return False
    return True


def robustness_metrics(all_gold: list[dict], pred_rows: list[dict]) -> dict:
    pred_by = defaultdict(list)
    for p in pred_rows:
        pred_by[(p["record_id"], p["label"])].append(p)
    groups = defaultdict(dict)
    for r in all_gold:
        if r.get("group_id") and r.get("role") in ("contrast_a", "contrast_b", "probe_original", "probe_edit"):
            groups[r["group_id"]][r["role"]] = r
    out = {}
    pairs = [g for g in groups.values() if "contrast_a" in g and "contrast_b" in g]
    if pairs:
        c = ch = 0
        for g in pairs:
            ok = message_correct(g["contrast_a"], pred_by) and message_correct(g["contrast_b"], pred_by)
            c += ok
            chg = g["contrast_a"].get("changed_label") or g["contrast_b"].get("changed_label")
            ch_ok = True
            for ver in (g["contrast_a"], g["contrast_b"]):
                for i in ver["intents"]:
                    if i["label"] == chg:
                        lst = pred_by.get((ver["record_id"], i["label"]), [])
                        ch_ok &= bool(lst) and decoded(lst[0]) == i["state"]
            ch += ch_ok
        out["contrast_pair_accuracy"] = acc(c, len(pairs))
        out["contrast_changed_intent_accuracy"] = acc(ch, len(pairs))
    probes = [g for g in groups.values() if "probe_original" in g and "probe_edit" in g]
    if probes:
        rob = mod = 0
        for g in probes:
            o, e = message_correct(g["probe_original"], pred_by), message_correct(g["probe_edit"], pred_by)
            rob += (o and e); mod += e
        out["probe_robustness"] = acc(rob, len(probes))
        out["probe_modified_message_accuracy"] = acc(mod, len(probes))
    return out


# --------------------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------------------
def md_report(res: dict) -> str:
    L = []
    g = res["gold"]
    L.append(f"# Evaluation report\n\nGold: `{g['path']}` — {g['n_standard']} standard messages "
             f"({g['n_standard_instances']} intent instances; k distribution {g['k_distribution']}); "
             f"{g['n_other']} robustness-subset records excluded from standard metrics.\n")
    if res["detection"]:
        L.append("## Intent detection (standard messages)\n")
        L.append("| Method | N | Micro-F1 | Macro-F1 (labels present) | Exact set | k-accuracy | Zero-intent FP rate | Zero-intent failure rate | Invalid % |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for name, m in res["detection"].items():
            L.append(f"| {name} | {m['n_messages']} | {fnum(m['micro_f1'])} | {fnum(m['macro_f1'])} ({m['labels_present']}/77) | "
                     f"{sacc(m['exact_set'])} | {sacc(m['k_accuracy'])} | {sfrac(m['zero_intent_fp'])} | "
                     f"{sfrac(m['zero_intent_failure'])} | {sfrac(m['invalid'])} |")
        L.append("\nBreakdown by gold k (exact set / k-accuracy):\n")
        ks = sorted({k for m in res["detection"].values() for k in m["by_k"]})
        L.append("| Method | " + " | ".join(f"k={k}" for k in ks) + " |")
        L.append("| --- |" + " --- |" * len(ks))
        for name, m in res["detection"].items():
            cells = [f"{sacc(m['by_k'][k]['exact_set'])} / {fnum(m['by_k'][k]['k_accuracy']['acc'])}" if k in m["by_k"] else "-" for k in ks]
            L.append(f"| {name} | " + " | ".join(cells) + " |")
        L.append("")
    if res["tagging"]:
        L.append("## Attribute tagging (oracle: gold intents)\n")
        L.append("| Method | Instances | State acc. | 4-state macro-F1 | Decoded status acc. | Decoded polarity acc. | Decoded timing acc. | Contrast-pair acc. | Probe robustness | Invalid % |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for name, m in res["tagging"].items():
            a = m["decoded_attribute_accuracy"]; rb = m.get("robustness", {})
            L.append(f"| {name} | {m['n_instances']} | {sacc(m['state_accuracy'])} | {fnum(m['state_macro_f1'])} ({m['states_present']}/4 states) | "
                     f"{sacc(a['status'])} | {sacc(a['polarity'])} | {sacc(a['timing'])} | "
                     f"{sacc(rb['contrast_pair_accuracy']) if 'contrast_pair_accuracy' in rb else 'n/a'} | "
                     f"{sacc(rb['probe_robustness']) if 'probe_robustness' in rb else 'n/a'} | {sfrac(m['invalid'])} |")
        for name, m in res["tagging"].items():
            L.append(f"\n**{name} — confusion matrix** (rows gold, columns predicted):\n")
            L.append("| gold \\ pred | " + " | ".join(STATES + [INVALID]) + " | support |")
            L.append("| --- |" + " --- |" * (len(STATES) + 2))
            for s in STATES:
                row = m["confusion"][s]
                L.append(f"| {s} | " + " | ".join(str(row[c]) for c in STATES + [INVALID]) + f" | {sum(row.values())} |")
            L.append("\nAccuracy by mention position: " + ", ".join(f"{k}: {sacc(v)}" for k, v in m["accuracy_by_position"].items()))
            L.append("\nAccuracy by k: " + ", ".join(f"{k}: {sacc(v)}" for k, v in m["accuracy_by_k"].items()))
            if "head_diagnostics" in m:
                L.append("\nHead diagnostics (gold-applicable instances, raw heads): " +
                         ", ".join(f"{k}: {sacc(v)}" for k, v in m["head_diagnostics"].items()))
        L.append("")
    if res["e2e"]:
        L.append("## End-to-end\n")
        L.append("| Method | N | Tuple micro-F1 | Exact tuple-set acc. | Invalid % |")
        L.append("| --- | --- | --- | --- | --- |")
        for name, m in res["e2e"].items():
            L.append(f"| {name} | {m['n_messages']} | {fnum(m['tuple_micro_f1'])} (gold tuples {m['n_gold_tuples']}) | "
                     f"{sacc(m['exact_tuple_set'])} | {sfrac(m['invalid'])} |")
        L.append("")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------------------------------
def parse_named(items):
    out = {}
    for it in items or []:
        name, _, path = it.partition("=")
        if not path:
            raise SystemExit(f"expected NAME=PATH, got {it!r}")
        out[name] = path
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--detection", nargs="*", default=[], metavar="NAME=PRED")
    ap.add_argument("--tagging", nargs="*", default=[], metavar="NAME=PRED")
    ap.add_argument("--e2e", nargs="*", default=[], metavar="NAME=PRED")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    a = ap.parse_args(argv)

    all_gold = read_jsonl(a.gold)
    std = [r for r in all_gold if is_standard(r)]
    gold_path = Path(a.gold).resolve()
    shown = gold_path.relative_to(ROOT).as_posix() if gold_path.is_relative_to(ROOT) else gold_path.name   # no local paths in reports
    res = {"gold": {"path": shown, "n_standard": len(std), "n_other": len(all_gold) - len(std),
                    "n_standard_instances": sum(len(r["intents"]) for r in std),
                    "k_distribution": dict(sorted(Counter(len(r["intents"]) for r in std).items()))},
           "detection": {}, "tagging": {}, "e2e": {}}
    for name, path in parse_named(a.detection).items():
        res["detection"][name] = detection_metrics(std, read_jsonl(path))
    for name, path in parse_named(a.tagging).items():
        rows = read_jsonl(path)
        m = tagging_metrics(std, rows)
        m["robustness"] = robustness_metrics(all_gold, rows)
        res["tagging"][name] = m
    for name, path in parse_named(a.e2e).items():
        res["e2e"][name] = e2e_metrics(std, read_jsonl(path))

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md = md_report(res)
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
