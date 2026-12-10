"""Draw the two presentation diagrams into visuals/: the inference pipeline and the data-generation loop.

    python scripts/make_diagrams.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "visuals"
TEXT, TEXT2 = "#1a1a1a", "#5c5c5c"
BLUE, BLUE_BG = "#257de0", "#e8f1fc"
ORANGE, ORANGE_BG = "#f47230", "#fdeee5"
GREEN, GREEN_BG = "#00b894", "#e3f6f1"
GRAY, GRAY_BG = "#8c8c8c", "#f2f2f2"
plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.dpi": 200, "savefig.bbox": "tight"})


def box(ax, x, y, w, h, title, body="", edge=GRAY, fill=GRAY_BG):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                lw=1.6, ec=edge, fc=fill))
    if body:
        ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="top", fontsize=10.5, fontweight="bold", color=TEXT)
        ax.text(x + w / 2, y + h - 0.58, body, ha="center", va="top", fontsize=8.6, color=TEXT2, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=TEXT)


def arrow(ax, a, b, label="", color=TEXT2, rad=0.0, lx=0.0, ly=0.12):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, lw=1.4, color=color,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if label:
        ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, ha="center", fontsize=8.4, color=color)


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w * 1.0); ax.set_ylim(0, h * 1.0); ax.axis("off")
    return fig, ax


def pipeline():
    fig, ax = canvas(14, 5.2)
    ax.text(0.1, 5.0, "QuotedScope at inference: which intents, and what state is each in?", fontsize=13,
            fontweight="bold", color=TEXT, va="top")
    box(ax, 0.1, 2.0, 2.6, 2.0, "Customer message",
        "one English turn\n\"I was charged twice.\nI'll ask about countries\nlater. Don't change\nmy PIN.\"")
    box(ax, 3.3, 2.0, 2.9, 2.0, "Model A: detect",
        "tokenize (≤ 128 tokens)\nDistilBERT → 77 sigmoid\nscores; keep ≥ τ = 0.20\n→ 0 to 3 intents", BLUE, BLUE_BG)
    box(ax, 6.8, 2.0, 3.3, 2.0, "Model B: tag (per intent)",
        "tokenize \"intent [SEP] message\"\nDistilBERT cross-encoder\n3 heads: status · polarity\n· timing → decode (below)",
        ORANGE, ORANGE_BG)
    ax.text(0.1, 4.45, "The example shows the target output, not a logged model prediction "
            "(scripts/infer.py prints real ones).", fontsize=8.8, color=TEXT2)
    box(ax, 10.7, 2.0, 3.1, 2.0, "Target tuples",
        "transaction_charged_twice\n→ NOW\ncountry_support → LATER\nchange_pin → DECLINED", GREEN, GREEN_BG)
    arrow(ax, (2.7, 3.0), (3.3, 3.0))
    arrow(ax, (6.2, 3.0), (6.8, 3.0))
    arrow(ax, (10.1, 3.0), (10.7, 3.0))
    # decoding strip
    ax.text(6.8, 1.55, "Hierarchical decoding of the heads", fontsize=9.5, fontweight="bold", color=TEXT)
    steps = [("status = done", "DONE"), ("else polarity = not_want", "DECLINED"),
             ("else timing = later", "LATER"), ("else", "NOW")]
    for i, (cond, st) in enumerate(steps):
        ax.text(6.8, 1.2 - i * 0.3, f"{cond}  →  {st}", fontsize=8.6, color=TEXT2, family="DejaVu Sans Mono")
    ax.text(0.1, 1.55, "Scope: 12 BANKING77 topics", fontsize=9.5, fontweight="bold", color=TEXT)
    ax.text(0.1, 1.2, "6 action · 3 problem · 3 info topics\nDECLINED only for action topics\n"
            "Model A predictions outside the 12\ncount as false positives", fontsize=8.6, color=TEXT2,
            va="top", linespacing=1.35)
    ax.text(10.7, 1.55, "Used by", fontsize=9.5, fontweight="bold", color=TEXT)
    ax.text(10.7, 1.2, "a support router: act on NOW,\nschedule LATER, skip DONE,\nrespect DECLINED", fontsize=8.6,
            color=TEXT2, va="top", linespacing=1.35)
    fig.savefig(OUT / "pipeline_inference.png"); plt.close(fig)


def generation():
    fig, ax = canvas(14, 7.0)
    ax.text(0.1, 6.85, "How a training or evaluation message is made (run 1: 636 accepted, $2.62)", fontsize=13,
            fontweight="bold", color=TEXT, va="top")
    y = 4.4
    box(ax, 0.1, y, 2.3, 1.7, "Spec", "topics + states\nstyle + tone\nBANKING77 source\nper topic")
    box(ax, 3.0, y, 2.3, 1.7, "Writer", "GPT-5.4 Mini\nwrites the message\n+ evidence quotes", BLUE, BLUE_BG)
    box(ax, 5.9, y, 2.5, 1.7, "Local checks", "JSON format\nexact quotes\n6–90 words\nno near-copy of source")
    box(ax, 9.0, y, 2.4, 1.7, "Blind reader", "Gemini 3 Flash\nlabels it without\nseeing the spec", ORANGE, ORANGE_BG)
    box(ax, 12.0, y, 1.9, 1.7, "Accept", "reading =\nspec", GREEN, GREEN_BG)
    arrow(ax, (2.4, y + 0.85), (3.0, y + 0.85))
    arrow(ax, (5.3, y + 0.85), (5.9, y + 0.85))
    arrow(ax, (8.4, y + 0.85), (9.0, y + 0.85))
    arrow(ax, (11.4, y + 0.85), (12.0, y + 0.85), "agree", ly=0.12)
    # repair loop
    ax.add_patch(FancyArrowPatch((10.2, y), (4.15, y), arrowstyle="-|>", mutation_scale=14, lw=1.4, color=ORANGE,
                                 connectionstyle="arc3,rad=-0.25"))
    ax.text(7.2, y - 1.5, "disagree → ONE repair, with the reader's discrepancy as feedback;\n"
            "still disagrees → reject (60 rejected; 32 were LATER read as NOW)", ha="center", fontsize=8.6,
            color=ORANGE)
    # families
    ax.text(0.1, 2.25, "Matched families (training arms and dev contrast pairs)", fontsize=9.5,
            fontweight="bold", color=TEXT)
    box(ax, 0.1, 0.55, 3.4, 1.15, "base", "accepted message\nk ≥ 1 intents")
    box(ax, 4.6, 1.05, 4.0, 0.95, "S: standard reword", "same intents, same states", GRAY, GRAY_BG)
    box(ax, 4.6, 0.0, 4.0, 0.95, "CF: counterfactual", "same intents, ONE state flipped", BLUE, BLUE_BG)
    arrow(ax, (3.5, 1.25), (4.6, 1.5))
    arrow(ax, (3.5, 1.0), (4.6, 0.48))
    ax.text(9.2, 1.0, "Each version passes the same loop above. A family is kept only if\n"
            "base, S and CF all pass. The S arm and the CF arm share the bases,\n"
            "so the only difference between arms is reword vs one flip.", fontsize=8.8, color=TEXT2,
            va="center", linespacing=1.4)
    fig.savefig(OUT / "pipeline_generation.png"); plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    pipeline(); generation()
    print("wrote", OUT / "pipeline_inference.png", "and", OUT / "pipeline_generation.png")
