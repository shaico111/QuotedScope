"""Refusal / missed-topic diagnosis and the scope-study figures (run after analyze and e2e).

Everything here is a post-hoc diagnostic: the minimal pairs below were written after the dev_eval results were seen.
They are constructed texts, used only to probe the failures, never for training, tuning or selection.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import torch  # before numpy on Windows
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import model_a_scope as M  # noqa: E402
from scripts.qs import detector as D  # noqa: E402
from scripts.qs import plotstyle as S  # noqa: E402
from scripts.qs.schema import read_jsonl  # noqa: E402

FIG = M.PUB / "figures"
CASES = ["dev_eval-s0004", "dev_eval-s0026", "dev_eval-s0034", "dev_eval-s0042", "dev_eval-s0056"]
SHOWN = ["hist-A77-w1", "hist-A77-w6", "hist-A12-w1", "h77-all-high", "h12-all-low", "h12-all-high"]
ABLATIONS = {   # missed topic: record and two single edits of its message (old text -> new text)
    "activate_my_card": {"record": "dev_eval-s0056",
                         "topic_wording": ("what I have to do to get it working", "what I have to do to activate it"),
                         "other_request_removed": (" Also, please don\u2019t change the PIN on it \u2014 I want to keep "
                                                   "the one I already set up.", "")},
    "country_support": {"record": "dev_eval-s0042",
                        "topic_wording": ("does my card work in Spain and Japan?",
                                          "which countries do you support, for example Spain and Japan?"),
                        "other_request_removed": (" I noticed an ATM gave me $60 when I asked for $100, but I\u2019ll "
                                                  "deal with that later once I\u2019m back home and can check the "
                                                  "receipt.", "")},
}
DEMO = ["Hi, I already activated the new card last night, thanks. Could you tell me today's exchange rate for euros? "
        "Next month I'll probably want to close this account."]


def diagnosis() -> dict:
    items = read_jsonl(M.PRIV / "eval_items.jsonl")
    index = {i["id"]: n for n, i in enumerate(items)}
    res = json.loads((M.PUB / "results.json").read_text(encoding="utf-8"))
    out = {"cases": {}, "ablations": {}, "demo_message": {}}
    for case in CASES:
        item = items[index[case]]
        for cfg in SHOWN:
            for seed in M.SEEDS:
                z = np.load(M.PRIV / "scores" / f"{cfg}_s{seed}.npz")
                names, p = [str(n) for n in z["names"]], z["probs"][index[case]]
                t = res["per_seed"][cfg][str(seed)]
                tau = (t["raw"] if cfg.startswith("hist") else t["task"])["tau"]
                mode = "raw" if cfg.startswith("hist") and len(names) == 77 else "task"
                kept = D.decode(p, names, tau, 3, mode)
                order = [names[i] for i in np.argsort(-p, kind="stable")]
                out["cases"].setdefault(case, {}).setdefault(cfg, {})[str(seed)] = {
                    "tau": tau, "decode": mode, "top3": [[n, round(float(p[names.index(n)]), 3)] for n in order[:3]],
                    "gold": {g: {"score": round(float(p[names.index(g)]), 3), "rank": order.index(g) + 1,
                                 "kept": g in kept} for g in item["gold"]}}
    detectors = {"A77 run1": D.Detector(ROOT / "models" / "model_a"), "active A12": D.Detector()}
    for name, det in detectors.items():
        for topic, spec in ABLATIONS.items():
            text = items[index[spec["record"]]]["text"]
            variants = {"original": text}
            for key in ("topic_wording", "other_request_removed"):
                old, new = spec[key]
                assert old in text, (spec["record"], key)
                variants[key] = text.replace(old, new)
            probs = det.scores(list(variants.values()))
            out["ablations"].setdefault(topic, {"record": spec["record"]})[name] = {
                **{k: round(float(p[det.names.index(topic)]), 3) for k, p in zip(variants, probs)}, "tau": det.tau}
        for p in det.scores(DEMO):
            out["demo_message"][name] = {"kept": D.decode(p, det.names, det.tau, det.cap, det.decode_mode),
                                         "gold": ["activate_my_card", "exchange_rate", "terminate_account"]}
    out["ablation_edits"] = ABLATIONS
    train = D.load_pools(("train",))["train"]
    gen = read_jsonl(M.DATA / "train_main.jsonl")
    out["training_exposure"] = {
        t: {"banking77_train_singles": int((train["label"] == t).sum()),
            "generated_mentions": sum(i["label"] == t for r in gen for i in r["intents"]),
            "generated_declined": sum(i["label"] == t and i["state"] == "DECLINED" for r in gen for i in r["intents"])}
        for t in D.TOPICS}
    return out


def figures() -> None:
    res = json.loads((M.PUB / "results.json").read_text(encoding="utf-8"))
    agg = res["aggregate"]
    S.apply()
    FIG.mkdir(parents=True, exist_ok=True)
    rows = [("77 outputs, historical mix", "hist-A77-w1"), ("77 outputs, generated ×6", "hist-A77-w6"),
            ("77 outputs, more generated", "h77-all-high"), ("12 outputs, in-scope only", "h12-in-high"),
            ("12 outputs, + OOS negatives", "h12-all-none"), ("12 outputs, + negatives, some generated", "h12-all-low"),
            ("12 outputs, + negatives, more generated", "h12-all-high"), ("single intent, 12", "si-12"),
            ("single intent, 77", "si-77")]
    panels = [("Detection micro-F1\n(dev_eval, higher is better)", lambda c: agg[c]["task"]["micro_f1"]),
              ("Constructed mixed messages\nrecall (higher is better)", lambda c: agg[c]["task"]["mixed_recall"]),
              ("Out-of-scope false activation\n(lower is better)", lambda c: agg[c]["task"]["oos_far"])]
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 4.6), sharey=True)
    y = np.arange(len(rows))[::-1]
    for ax, (title, get) in zip(axes, panels):
        vals = [get(c) for _, c in rows]
        ax.barh(y, [v["mean"] for v in vals], xerr=[v["sd"] for v in vals], height=0.66,
                color=[S.SERIES[0] if c == "h12-all-high" else S.GRAY for _, c in rows])
        for yi, v in zip(y, vals):
            ax.text(min(v["mean"] + v["sd"], 1.0) + 0.02, yi, f"{v['mean']:.2f}", va="center", fontsize=8.5, color=S.TEXT)
        ax.set_xlim(0, 1.18); ax.set_title(title, fontsize=10); ax.grid(axis="x", color=S.GRID, lw=0.8)
        ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(y, [r[0] for r in rows])
    fig.text(0.01, -0.02, "Mean ± sd over 5 seeds; threshold tuned per model on the same task-level tuning set; 12-topic "
             "decode. Development data only. Single-intent always outputs exactly one topic.", fontsize=8.5, color=S.TEXT2)
    fig.tight_layout()
    fig.savefig(FIG / "fig_scope_ablation.png", dpi=200, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    out = diagnosis()
    (M.PUB / "diagnosis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    figures()
    print(json.dumps({k: out[k] for k in ("ablations", "demo_message")}, ensure_ascii=False))
