"""Shared figure style for the notebooks: palette, matplotlib defaults and four small drawing helpers.

The figures themselves (what is counted and plotted) live in notebooks 04 (EDA), 06 (results) and 07 (diagrams).
Palette: the dataviz reference instance (categorical slots in fixed order; blue sequential ramp). Its slots 3-4 sit
below 3:1 contrast on white, so every figure carries a legend or direct labels.
"""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL4 = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]           # steps 250 / 400 / 550 / 700
GRAY, TEXT, TEXT2, GRID = "#8c8c8c", "#191919", "#666666", "#e6e6e6"
STATES = ["NOW", "LATER", "DONE", "DECLINED"]
STATE_COLOR = dict(zip(STATES, SERIES))
SEQ = LinearSegmentedColormap.from_list("blue", ["#ffffff"] + BLUE)


def apply() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                         "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 12,
                         "axes.titleweight": "bold", "axes.titlecolor": TEXT, "axes.titlelocation": "left",
                         "figure.dpi": 100, "savefig.dpi": 150, "savefig.bbox": "tight", "axes.spines.top": False,
                         "axes.spines.right": False})


def note(ax, text: str, y: float = -0.16) -> None:
    """A gray footnote under the axes."""
    ax.text(0, y, text, transform=ax.transAxes, fontsize=8.5, color=TEXT2, va="top")


def heat(ax, M: np.ndarray, rows, cols, mask=None, fmt="{:d}") -> None:
    """Annotated count heatmap; masked cells are hatched gray, zeros print as a dot."""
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


def stacked(ax, names, parts: list[dict], keys, colors) -> None:
    """Horizontal 100% stacked bars, a 2px white gap between segments, percentages inside wide segments."""
    for i, (name, d) in enumerate(zip(names, parts)):
        tot = sum(d.get(k, 0) for k in keys) or 1
        left = 0.0
        for k, c in zip(keys, colors):
            w = d.get(k, 0) / tot
            if w:
                ax.barh(i, w, left=left, color=c, height=0.62, edgecolor="#ffffff", linewidth=2)
                if w > 0.07:
                    dark = c in (ORDINAL4[1:] + [SERIES[0], SERIES[5], SERIES[6]])
                    ax.text(left + w / 2, i, f"{w:.0%}", ha="center", va="center", fontsize=8.5,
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


def legend(ax, labels, colors, ncol=None) -> None:
    """Square-swatch legend above the axes."""
    hs = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
    ax.legend(hs, labels, ncol=ncol or len(labels), frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0),
              fontsize=9, handlelength=1.0, columnspacing=1.2)
