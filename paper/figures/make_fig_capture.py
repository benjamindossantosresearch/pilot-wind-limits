#!/usr/bin/env python3
"""
make_fig_capture.py

Figure added in revision 1 at a reviewer's request: the prespecified test of archive capture
against wind, in both samples. Each row is the estimated change in capture (detected operations
over tower operations) per 10 kt of daily mean wind or mean best-runway crosswind, with its 95%
interval, from capture_weather/summary.txt (development) and us_tower_compare_v31/summary.txt
(confirmatory). The test passes when the estimate lies within 5% and the interval within 10%.

    python3 paper/figures/make_fig_capture.py

Writes paper/figures/capture.pdf and capture.png.
"""

import os
import re
import sys

import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import figstyle as fs  # noqa: E402

C = fs.COLORS
PAT = r"capture change per 10 kt {w}: ([+-][\d.]+)% \(95% CI ([+-][\d.]+) to ([+-][\d.]+)\)"
PAT_US = r"Capture against weather, {w} \(([\d,]+) airport-days\): ([+-][\d.]+)% per 10 kt \(95% CI ([+-][\d.]+) to ([+-][\d.]+)\)"


def dev(block, w):
    t = open("capture_weather/summary.txt").read()
    seg = t.split(block, 1)[1]
    m = re.search(PAT.format(w=w), seg)
    return tuple(float(x) for x in m.groups())


def us(w):
    t = open("us_tower_compare_v31/summary.txt").read()
    m = re.search(PAT_US.format(w=re.escape(w)), t)
    return tuple(float(x) for x in m.groups()[1:])


def main():
    fs.apply()
    rows = [
        ("Development, 5 well-covered\ntowered airports, 5,240 days", "Well-covered airports (BED, BDR, HVN, LWM, OWD), mean wind", None),
        ("Development, all 12 towered\nairports, 9,465 days", "All 12 airports, mean wind", None),
        ("Confirmatory, 20 towered\nairports, 6,121 days", None, "us"),
    ]
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 2.7))
    ax.axvspan(-5, 5, color="#e3f1e1", lw=0, zorder=0)
    for x in (-10, 10):
        ax.axvline(x, color=fs.MUTED, lw=0.7, ls=(0, (1, 2)), zorder=1)
    ax.axvline(0, color=fs.MUTED, lw=0.7, zorder=1)
    ax.grid(False)
    ylabels, ys = [], []
    for i, (lab, block, kind) in enumerate(rows):
        y0 = len(rows) - 1 - i
        for dy, w, col, mk, name in ((0.14, "mean wind", fs.INK, "o", "Daily mean wind"),
                                     (-0.14, "mean best-runway crosswind", C["fleet"], "s", "Daily mean crosswind")):
            est, lo, hi = us(w) if kind == "us" else dev(block.replace("mean wind", "").rstrip(", "), w)
            ok = abs(est) <= 5 and lo >= -10 and hi <= 10
            ax.plot([lo, hi], [y0 + dy] * 2, color=col, lw=1.4, zorder=3)
            ax.plot(est, y0 + dy, mk, color=col, ms=5, mfc=col if ok else "white", mew=1.2, zorder=4,
                    label=name if i == 0 else None)
            ax.text(10.9, y0 + dy, f"{est:+.1f}% ({lo:+.1f} to {hi:+.1f}), {'pass' if ok else 'fail'}",
                    fontsize=7.8, color=col, va="center", ha="left")
        ylabels.append(lab)
        ys.append(y0)
    ax.set_yticks(ys)
    ax.set_yticklabels(ylabels, fontsize=8.2)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-12, 10.5)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_xlabel("Change in capture per 10 kt of wind (%)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=2, fontsize=8, handlelength=1.4)
    fig.tight_layout()
    fs.save(fig, os.path.join(HERE, "capture"))


if __name__ == "__main__":
    main()
