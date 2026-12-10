"""Exploratory data analysis and result figures for one run (aggregates only: no message text, no record ids).

eda_figures(run_dir, out_dir)   -> data figures + eda_tables.json   (notebook 03)
result_figures(run_dir, out_dir) -> per-topic table + score chart    (notebook 04)

Palette: the dataviz reference instance (categorical slots in fixed order; blue sequential ramp).
Its slots 3-4 sit below 3:1 contrast on white, so every figure carries a legend or direct labels,
and every figure has its numbers in the matching JSON/Markdown table.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from scripts.qs.pipeline import ALLOWED, TOPICS, corpus_audit, funnel  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL4 = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]           # steps 250 / 400 / 550 / 700
GRAY, TEXT, TEXT2, GRID = "#8c8c8c", "#191919", "#666666", "#e6e6e6"
STATES = ["NOW", "LATER", "DONE", "DECLINED"]
STATE_COLOR = dict(zip(STATES, SERIES))
SEQ = LinearSegmentedColormap.from_list("blue", ["#ffffff"] + BLUE)
SPLITS = [("train_main", "train_main"), ("arm_S", "arm S"), ("arm_CF", "arm CF"), ("dev_tune", "dev_tune"),
          ("dev_eval", "dev_eval")]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 12, "axes.titleweight": "bold",
                     "axes.titlecolor": TEXT, "axes.titlelocation": "left", "figure.dpi": 150, "savefig.dpi": 150,
                     "savefig.bbox": "tight", "axes.spines.top": False, "axes.spines.right": False})


def _read(p: Path) -> list[dict]:
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def _words(s: str) -> int:
    return len(s.split())


def _note(ax, text: str, y: float = -0.16) -> None:
    ax.text(0, y, text, transform=ax.transAxes, fontsize=8.5, color=TEXT2, va="top")


def _heat(ax, M: np.ndarray, rows, cols, mask=None, fmt="{:d}") -> None:
    vmax = max(M.max(), 1)
    ax.imshow(np.ma.masked_array(M, mask) if mask is not None else M, cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if mask is not None and mask[i, j]:
                ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, color="#f2f2f2", hatch="///", ec="#d0d0d0", lw=0))
                continue
            v = M[i, j]
            ax.text(j, i, fmt.format(int(v)) if v else "·", ha="center", va="center", fontsize=8.5,
                    color="#ffffff" if v > 0.55 * vmax else TEXT)
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(rows)), rows)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def _stacked(ax, names, parts: list[dict], keys, colors, pct=True) -> None:
    """Horizontal 100% stacked bars, a 2px white gap between segments, labels inside wide segments."""
    for i, (name, d) in enumerate(zip(names, parts)):
        tot = sum(d.get(k, 0) for k in keys) or 1
        left = 0.0
        for k, c in zip(keys, colors):
            w = d.get(k, 0) / tot
            if w:
                ax.barh(i, w, left=left, color=c, height=0.62, edgecolor="#ffffff", linewidth=2)
                if w > 0.07:
                    dark = c in (ORDINAL4[1:] + [SERIES[0], SERIES[5], SERIES[6]])
                    ax.text(left + w / 2, i, f"{w:.0%}" if pct else str(d[k]), ha="center", va="center", fontsize=8.5,
                            color="#ffffff" if dark else TEXT)
            left += w
        ax.text(1.01, i, f"n={tot}", va="center", fontsize=8.5, color=TEXT2)
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def _legend(ax, labels, colors, ncol=None) -> None:
    hs = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
    ax.legend(hs, labels, ncol=ncol or len(labels), frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0),
              fontsize=9, handlelength=1.0, columnspacing=1.2)


# ------------------------------------------------------------------------------------------------

def eda_figures(run_dir: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    data = run_dir / "datasets"
    sets = {k: _read(data / f"{k}.jsonl") for k, _ in SPLITS}
    specs = json.loads((run_dir / "specs.json").read_text(encoding="utf-8"))
    style = {s["spec_id"]: s["style"] for s in specs}
    training = {r["record_id"]: r for k in ("train_main", "arm_S", "arm_CF") for r in sets[k]}  # unique messages
    topics = list(TOPICS)
    T: dict = {"n_training_messages": len(training)}

    # 1. topic x state (all unique generated training messages)
    M = np.zeros((len(topics), 4), int)
    for r in training.values():
        for i in r["intents"]:
            M[topics.index(i["label"]), STATES.index(i["state"])] += 1
    mask = np.array([[st not in ALLOWED[TOPICS[t][0]] for st in STATES] for t in topics])
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    _heat(ax, M, [f"{t}  ({TOPICS[t][0]})" for t in topics], STATES, mask)
    ax.set_title(f"Intent instances by topic and state (training: {len(training)} unique messages, {M.sum()} instances)", pad=10)
    _note(ax, "Unique union of train_main, arm S and arm CF (the arms share their 135 bases with train_main).\n"
              "Gray: state not allowed for the topic type (DECLINED exists only for action topics).")
    fig.savefig(out_dir / "fig1_topic_state.png"); plt.close(fig)
    T["topic_state"] = {t: dict(zip(STATES, map(int, M[i]))) for i, t in enumerate(topics)}

    # 2. state distribution per split
    st = [Counter(i["state"] for r in sets[k] for i in r["intents"]) for k, _ in SPLITS]
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    _stacked(ax, [n for _, n in SPLITS], st, STATES, [STATE_COLOR[s] for s in STATES])
    _legend(ax, STATES, [STATE_COLOR[s] for s in STATES])
    ax.set_title("State distribution of intent instances, by split", pad=26)
    fig.savefig(out_dir / "fig2_states_by_split.png"); plt.close(fig)
    T["states_by_split"] = {n: dict(c) for (_, n), c in zip(SPLITS, st)}

    # 3. intents per message (k) per split
    ks = [Counter(str(len(r["intents"])) for r in sets[k]) for k, _ in SPLITS]
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    _stacked(ax, [n for _, n in SPLITS], ks, ["0", "1", "2", "3"], ORDINAL4)
    _legend(ax, ["k = 0", "k = 1", "k = 2", "k = 3"], ORDINAL4)
    ax.set_title("Intents per message, by split", pad=26)
    fig.savefig(out_dir / "fig3_k_by_split.png"); plt.close(fig)
    T["k_by_split"] = {n: dict(c) for (_, n), c in zip(SPLITS, ks)}

    # 4. message length: BANKING77 sources vs generated, small multiples on one x-scale
    src = [x["source_text"] for s in specs for x in s["intents"]]
    groups = [("BANKING77 source utterances (one intent)", [_words(x) for x in src]),
              ("Generated training messages", [_words(r["message"]) for r in training.values()]),
              ("Generated dev messages (dev_tune + dev_eval)", [_words(r["message"]) for k in ("dev_tune", "dev_eval") for r in sets[k]])]
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 5.0), sharex=True)
    bins = np.arange(0, 131, 5)
    for ax, (name, w) in zip(axes, groups):
        ax.hist(w, bins=bins, color=SERIES[0], edgecolor="#ffffff", linewidth=1.5)
        ax.axvspan(20, 120, color="#f2f2f2", zorder=0)
        med = float(np.median(w))
        ax.axvline(med, color=TEXT, lw=1, ls="--")
        ax.text(med + 1.5, ax.get_ylim()[1] * 0.85, f"median {med:.0f}", fontsize=8.5, color=TEXT)
        ax.set_title(f"{name}  (n={len(w)}, {min(w)}–{max(w)} words)", fontsize=10, pad=4)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    axes[-1].set_xlabel("words per message")
    axes[0].text(121, axes[0].get_ylim()[1] * 0.85, "planned 20–120", fontsize=8.5, color=TEXT2)
    fig.suptitle("Message length", x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(out_dir / "fig4_length.png"); plt.close(fig)
    T["length_words"] = {name: {"n": len(w), "median": float(np.median(w)), "p10": float(np.percentile(w, 10)),
                                "p90": float(np.percentile(w, 90)), "min": int(min(w)), "max": int(max(w))}
                         for name, w in groups}

    # 4b. length by style (training)
    by_style = defaultdict(list)
    for rid, r in training.items():
        sid = rid.split(":")[0]
        if sid in style:
            by_style[style[sid]].append(_words(r["message"]))
    order = sorted(by_style, key=lambda s: np.median(by_style[s]))
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(order) + 1.2))
    for i, s in enumerate(order):
        w = np.array(by_style[s])
        q1, med, q3 = np.percentile(w, [25, 50, 75])
        ax.plot([w.min(), w.max()], [i, i], color=GRID, lw=2, solid_capstyle="round")
        ax.plot([q1, q3], [i, i], color=SERIES[0], lw=6, solid_capstyle="round")
        ax.plot(med, i, "o", ms=8, color="#ffffff", mec=SERIES[0], mew=2)
        ax.text(w.max() + 1.5, i, f"median {med:.0f}  (n={len(w)})", va="center", fontsize=8.5, color=TEXT2)
    ax.set_yticks(range(len(order)), order); ax.tick_params(axis="y", length=0)
    ax.set_xlabel("words per message"); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.set_xlim(0, max(max(v) for v in by_style.values()) + 22)
    ax.set_title("Training message length by assigned style (range, IQR, median)", pad=10)
    fig.savefig(out_dir / "fig4b_length_by_style.png"); plt.close(fig)
    T["length_by_style"] = {s: {"n": len(v), "median": float(np.median(v))} for s, v in by_style.items()}

    # 5. topic co-occurrence in multi-intent training messages
    C = np.zeros((len(topics), len(topics)), int)
    multi = 0
    for r in training.values():
        labs = sorted({topics.index(i["label"]) for i in r["intents"]})
        multi += len(labs) >= 2
        for a in labs:
            for b in labs:
                if a != b:
                    C[a, b] += 1
    fig, ax = plt.subplots(figsize=(6.8, 5.8))
    _heat(ax, C, topics, [t.replace("_", " ") for t in topics], np.triu(np.ones_like(C, bool)))
    ax.set_xticklabels([t.replace("_", "\n", 1) for t in topics], rotation=90, fontsize=8)
    ax.set_title(f"Topic co-occurrence in multi-intent training messages (n={multi})", pad=10)
    _note(ax, "Message-level counts: S and CF variants repeat their base's topic pair. \u00b7 = 0 occurrences.")
    fig.savefig(out_dir / "fig5_cooccurrence.png"); plt.close(fig)
    T["cooccurrence_pairs"] = {f"{topics[a]} + {topics[b]}": int(C[a, b]) for a in range(len(topics))
                               for b in range(a) if C[a, b]}

    # 6. CF state transitions
    audit = corpus_audit(data, specs)
    X = np.zeros((4, 4), int)
    for k, v in audit["cf_transitions"].items():
        a, b = k.split("->")
        X[STATES.index(a), STATES.index(b)] = v
    fig, ax = plt.subplots(figsize=(4.8, 3.9))
    _heat(ax, X, [f"from {s}" for s in STATES], [f"to {s}" for s in STATES], np.eye(4, dtype=bool))
    ax.set_title(f"Counterfactual flips ({X.sum()} CF messages)", pad=10)
    _note(ax, f"NOW <-> LATER: {X[0, 1] + X[1, 0]} of {X.sum()} ({(X[0, 1] + X[1, 0]) / X.sum():.0%}). "
              "Gray diagonal: no change by definition; \u00b7 = 0 observed.")
    fig.savefig(out_dir / "fig6_cf_transitions.png"); plt.close(fig)
    T["cf_transitions"] = audit["cf_transitions"]

    # 7. generation funnel
    f = funnel(_read(run_dir / "results.jsonl"))
    f["outcome"] = np.where(f.status != "accepted", "rejected", np.where(f.repaired, "accepted after repair", "accepted first pass"))
    keys = ["accepted first pass", "accepted after repair", "rejected"]
    cols = [SERIES[0], SERIES[2], SERIES[1]]
    rows = [("base", "base messages"), ("S", "S rewordings"), ("CF", "CF flips")]
    parts = [f[f.part == p].outcome.value_counts().to_dict() for p, _ in rows]
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    _stacked(ax, [n for _, n in rows], parts, keys, cols)
    _legend(ax, keys, cols)
    ax.set_title("Generation outcome, all pools: writer -> blind reader -> one repair", pad=26)
    fig.savefig(out_dir / "fig7_generation_funnel.png"); plt.close(fig)
    T["generation_outcome"] = {n: {k: int(v) for k, v in d.items()} for (_, n), d in zip(rows, parts)}

    (out_dir / "eda_tables.json").write_text(json.dumps(T, indent=1), encoding="utf-8")
    return T


# ------------------------------------------------------------------------------------------------

def _prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def result_figures(run_dir: Path, out_dir: Path) -> dict:
    """Per-topic detection and tagging table on the standard dev_eval messages, and the score chart."""
    out_dir.mkdir(parents=True, exist_ok=True)
    gold = [r for r in _read(run_dir / "datasets" / "dev_eval.jsonl") if r["role"] == "standard"]
    G = {r["record_id"]: {i["label"]: i["state"] for i in r["intents"]} for r in gold}
    pred = run_dir / "predictions"
    det = {n: {p["record_id"]: set(p["labels"]) for p in _read(pred / f) if p["record_id"] in G}
           for n, f in [("single-intent", "det_single.jsonl"), ("Model A", "det_modelA.jsonl"), ("Model A-12", "det_modelA12.jsonl")]
           if (pred / f).exists()}
    tag = {n: {(p["record_id"], p["label"]): p["state"] for p in _read(pred / f)}
           for n, f in [("cue rules", "tag_cue.jsonl"), ("B main", "tag_B_main.jsonl"), ("B CF", "tag_B_CF.jsonl")]}
    rows = []
    for t in TOPICS:
        row = {"topic": t, "type": TOPICS[t][0], "support": sum(t in g for g in G.values())}
        for n, d in det.items():
            tp = sum(t in d[r] and t in G[r] for r in G); fp = sum(t in d[r] and t not in G[r] for r in G)
            fn = sum(t not in d[r] and t in G[r] for r in G)
            p, rc, f1 = _prf(tp, fp, fn)
            row[f"{n} recall"], row[f"{n} F1"] = round(rc, 3), round(f1, 3)
        inst = [(r, t) for r in G if t in G[r]]
        for n, d in tag.items():
            row[f"{n} state acc"] = round(sum(d.get(k) == G[k[0]][t] for k in inst) / len(inst), 3) if inst else None
        rows.append(row)
    cols = list(rows[0])
    md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join("—" if r[c] is None else str(r[c]) for c in cols) + " |" for r in rows]
    (out_dir / "per_topic.md").write_text(
        "# Per-topic results on dev_eval standard messages (one seed; gold pending human validation)\n\n"
        "Detection recall/F1 per topic; state accuracy with gold intents (oracle tagging).\n\n" + "\n".join(md) + "\n",
        encoding="utf-8")
    (out_dir / "per_topic.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")

    # per-topic detection F1 dot plot
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    order = sorted(rows, key=lambda r: r.get("Model A F1", 0))
    names = list(det)
    for j, n in enumerate(names):
        off = (j - (len(names) - 1) / 2) * 0.22          # vertical offset so equal values stay visible
        ax.scatter([r[f"{n} F1"] for r in order], np.arange(len(order)) + off, s=60, color=[GRAY, SERIES[0], SERIES[2]][j],
                   edgecolor="#ffffff", linewidth=2, zorder=3, label=n)
    ax.set_yticks(range(len(order)), [f"{r['topic']} ({r['support']})" for r in order])
    ax.tick_params(axis="y", length=0); ax.set_xlim(-0.02, 1.02)
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9)
    ax.set_title("Detection F1 by topic (support in brackets)", pad=26)
    _note(ax, y=-0.13, text="Supports are small (3-12). Model A-12 is a secondary, closed-scope comparison; its training mix also differs.")
    ax.set_xlabel("F1 on dev_eval standard messages")
    fig.savefig(out_dir / "fig8_topic_f1.png"); plt.close(fig)

    # score chart: three panels, one 0-1 axis each; baselines gray, ours blue, secondary light
    ev = json.loads((run_dir / "eval_dev.json").read_text(encoding="utf-8"))
    inst = [i["state"] for r in gold for i in r["intents"]]
    always_now = sum(x == "NOW" for x in inst) / len(inst)
    panels = [
        ("Intent detection\nmicro-F1", [("single-intent", ev["detection"]["single-intent"]["micro_f1"], "base"),
                                         ("Model A", ev["detection"]["ModelA"]["micro_f1"], "ours")]
         + ([("Model A-12*", ev["detection"]["ModelA-12"]["micro_f1"], "sec")] if "ModelA-12" in ev["detection"] else [])),
        ("State tagging (gold intents)\naccuracy", [("always NOW", always_now, "base"),
                                                    ("majority", ev["tagging"]["majority"]["state_accuracy"]["acc"], "base"),
                                                    ("cue rules", ev["tagging"]["cue-rules"]["state_accuracy"]["acc"], "base")]
         + [(f"B {a}", ev["tagging"][f"B_{a}"]["state_accuracy"]["acc"], "ours") for a in ("main", "S", "CF")]),
        ("End to end\n(intent, state) micro-F1", [(f"A+B {a}", ev["e2e"][f"A+B_{a}"]["tuple_micro_f1"]
                                                  if "tuple_micro_f1" in ev["e2e"][f"A+B_{a}"] else ev["e2e"][f"A+B_{a}"]["micro_f1"], "ours")
                                                 for a in ("main", "S", "CF")]),
    ]
    color = {"base": GRAY, "ours": SERIES[0], "sec": SERIES[2]}
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6), gridspec_kw={"width_ratios": [len(p[1]) for p in panels]})
    for ax, (title, bars) in zip(axes, panels):
        x = np.arange(len(bars))
        ax.bar(x, [b[1] for b in bars], color=[color[b[2]] for b in bars], width=0.66, edgecolor="#ffffff", linewidth=2)
        for i, b in enumerate(bars):
            ax.text(i, b[1] + 0.02, f"{b[1]:.2f}", ha="center", fontsize=9, color=TEXT)
        ax.set_xticks(x, [b[0] for b in bars], rotation=30, ha="right")
        ax.set_ylim(0, 1.08); ax.set_title(title, fontsize=10.5)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
    _legend(axes[0], ["baseline", "ours", "secondary"], [GRAY, SERIES[0], SERIES[2]], ncol=3)
    axes[0].get_legend().set_bbox_to_anchor((0, 1.2))
    fig.subplots_adjust(top=0.78)
    fig.suptitle(f"Baselines vs our models · dev_eval, {len(gold)} standard messages, one seed, gold pending human validation",
                 x=0.01, ha="left", fontsize=11, fontweight="bold", color=TEXT, y=1.0)
    fig.text(0.01, -0.12, "*A-12: secondary comparison, 12 outputs, optimistic by construction (no out-of-scope requests in dev). "
             "Tagging uses gold intents; end to end uses Model A's intents.", fontsize=8.5, color=TEXT2)
    fig.tight_layout()
    fig.savefig(out_dir / "fig9_scores.png"); plt.close(fig)
    return {"per_topic": rows}


def rq2_and_k_figures(run_dir: Path, out_dir: Path, rq2: dict) -> None:
    """fig10: exact intent-set accuracy by k (single-intent vs Model A); fig11: RQ2 S vs CF on contrast pairs."""
    ev = json.loads((run_dir / "eval_dev.json").read_text(encoding="utf-8"))
    ks = ["0", "1", "2", "3"]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    systems = [("single-intent", GRAY), ("ModelA", SERIES[0])]
    w = 0.36
    for j, (name, col) in enumerate(systems):
        byk = ev["detection"][name]["by_k"]
        vals = [byk[k]["exact_set"]["acc"] for k in ks]
        x = np.arange(4) + (j - 0.5) * w
        ax.bar(x, vals, width=w - 0.04, color=col, edgecolor="#ffffff", linewidth=2,
               label={"ModelA": "Model A"}.get(name, name))
        for xi, k, v in zip(x, ks, vals):
            ax.text(xi, v + 0.02, f"{byk[k]['exact_set']['correct']}/{byk[k]['n']}", ha="center", fontsize=8.5, color=TEXT)
    ax.set_xticks(range(4), [f"k = {k}" for k in ks])
    ax.set_ylim(0, 1.12); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
    ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9)
    ax.set_title("Whole intent set correct, by number of intents in the message", pad=26)
    _note(ax, "dev_eval standard messages, one seed, gold pending human validation. Labels: correct / messages.", y=-0.12)
    fig.savefig(out_dir / "fig10_exact_by_k.png"); plt.close(fig)

    a, b = "S", "CF"
    n = rq2["n_pairs"]
    pa, pb = rq2[f"{a}_pair_accuracy"], rq2[f"{b}_pair_accuracy"]
    lo, hi = rq2["ci95"]
    pc = rq2["pair_counts"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.4), gridspec_kw={"width_ratios": [1, 1.4]})
    ax1.bar([0, 1], [pa, pb], color=[GRAY, SERIES[0]], width=0.6, edgecolor="#ffffff", linewidth=2)
    for x, v in zip([0, 1], [pa, pb]):
        ax1.text(x, v + 0.03, f"{round(v * n)}/{n} pairs", ha="center", fontsize=9, color=TEXT)
    ax1.set_xticks([0, 1], ["standard (S)", "counterfactual (CF)"]); ax1.tick_params(axis="x", length=0)
    ax1.set_ylim(0, 1); ax1.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax1.grid(axis="y", color=GRID, lw=0.8); ax1.set_axisbelow(True)
    ax1.set_title("Both halves of the pair correct", fontsize=10.5)
    d = rq2["diff"]
    ax2.axvline(0, color=TEXT2, lw=1)
    ax2.plot([lo, hi], [1, 1], color=SERIES[0], lw=2, solid_capstyle="round")
    ax2.plot(d, 1, "o", ms=10, color=SERIES[0], mec="#ffffff", mew=2)
    ax2.text(d, 1.22, f"CF − S = {d:+.2f}   (95% CI {lo:+.2f} to {hi:+.2f})", ha="center", fontsize=9.5, color=TEXT)
    sm = rq2["standard_messages"]
    ax2.plot([sm["ci95"][0], sm["ci95"][1]], [0, 0], color=GRAY, lw=2, solid_capstyle="round")
    ax2.plot(sm["diff"], 0, "o", ms=10, color=GRAY, mec="#ffffff", mew=2)
    ax2.text(sm["ci95"][1] + 0.03, 0, f"{sm['diff']:+.2f}   ({sm['ci95'][0]:+.2f} to {sm['ci95'][1]:+.2f})",
             ha="left", va="center", fontsize=9.5, color=TEXT)
    ax2.set_yticks([0, 1], [f"{sm['n']} standard\nmessages", f"{n} contrast\npairs"]); ax2.tick_params(axis="y", length=0)
    ax2.set_ylim(-0.5, 1.6); ax2.set_xlim(-0.4, 0.9)
    ax2.set_xlabel("difference in accuracy (CF − S), paired bootstrap, 10,000 resamples")
    ax2.grid(axis="x", color=GRID, lw=0.8); ax2.set_axisbelow(True)
    for sp in ("left",):
        ax2.spines[sp].set_visible(False)
    ax2.set_title("Difference with 95% CI", fontsize=10.5)
    fig.suptitle("RQ2: does counterfactual training data help on contrast pairs?", x=0.01, ha="left",
                 fontweight="bold", color=TEXT, y=1.04)
    fig.text(0.01, -0.1, f"Pairs: both correct {pc['both']}, only S {pc['only_S']}, only CF {pc['only_CF']}, neither {pc['neither']}. "
             "Oracle tagging, one training seed (CI covers evaluation-sample uncertainty only); gold pending human validation. "
             "Direction favours CF; the CI includes 0.", fontsize=8.5, color=TEXT2, wrap=True)
    fig.tight_layout()
    fig.savefig(out_dir / "fig11_rq2.png"); plt.close(fig)
