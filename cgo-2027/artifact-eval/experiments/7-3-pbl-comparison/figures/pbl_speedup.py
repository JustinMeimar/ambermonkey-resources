#!/usr/bin/env python3
"""Compact horizontal bars for Octane speedup of PBL and AmberMonkey over each shell's interpreter."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "figures"))
from figure_runtime import use_project_python

use_project_python()


import matplotlib.pyplot as plt
import numpy as np
from figure_data import parse_data

PROJECT_DIR = Path(__file__).resolve().parents[3]
from benchmark_stats import bootstrap_ratio_ci  # noqa: E402
from figure_style import (  # noqa: E402
    FONT_SIZES,
    apply_amber_style,
    darken_color,
    figure_size,
    load_configurations,
)

from common import run_values, save_png_and_pdf, validate_data  # noqa: E402


CONFIGS = load_configurations(PROJECT_DIR / "configurations.toml")
# (label, variant, same-binary interpreter it is normalized to)
SERIES = (
    ("Portable Baseline Interpreter (PBL)", "pbl", "pbl-interp-only"),
    ("AmberMonkey", "aot-corpus", "interp-only"),
)
LOCAL_FONT_SCALE = 1.08

apply_amber_style("single")
data = parse_data(json.load(sys.stdin))
validate_data(data)

rng = np.random.default_rng(0)
results = [
    bootstrap_ratio_ci(
        run_values(data.columns[variant], "score"),
        run_values(data.columns[baseline], "score"),
        rng,
    )
    for _, variant, baseline in SERIES
]

fig, ax = plt.subplots(figsize=figure_size("single", 0.95))
centers = np.arange(len(SERIES))[::-1].astype(float)
bar_height = 0.42
xmax = max(value + upper for value, _, upper in results) * 1.18

for center, (label, variant, _), (value, lower, upper) in zip(centers, SERIES, results):
    color = CONFIGS[variant]["color"]
    ax.barh(
        center,
        value,
        height=bar_height,
        color=color,
        edgecolor=darken_color(color),
        linewidth=0.55,
        xerr=np.array([[lower], [upper]]),
        error_kw={"ecolor": "#222222", "elinewidth": 0.75, "capsize": 2.0, "capthick": 0.75},
        zorder=2,
    )
    ax.text(
        value + upper + xmax * 0.01,
        center,
        f"{value:.2f}×",
        ha="left",
        va="center",
        fontsize=FONT_SIZES["annotation"] * LOCAL_FONT_SCALE,
        fontweight="semibold",
        color="#333333",
    )
    ax.text(
        xmax * 0.01,
        center + bar_height / 2 + 0.04,
        label,
        ha="left",
        va="bottom",
        fontsize=FONT_SIZES["annotation"] * LOCAL_FONT_SCALE,
        color="#222222",
    )

ax.axvline(1.0, color="#555555", linewidth=0.8, linestyle="--", zorder=1)
ax.set_xlim(0, xmax)
ax.set_ylim(-0.4, len(SERIES) - 0.25)
ticks = np.arange(0, xmax, 0.5)
ax.set_xticks(ticks, [f"{tick:g}×" for tick in ticks])
ax.set_xlabel("Octane 2 speedup over the C++ interpreter",
              fontsize=FONT_SIZES["tick"] * LOCAL_FONT_SCALE, labelpad=1.5)
ax.tick_params(axis="x", labelsize=FONT_SIZES["tick"] * LOCAL_FONT_SCALE)
ax.set_yticks([])
ax.grid(axis="x", color="#D8D8D8", linewidth=0.55, zorder=0)
ax.grid(False, axis="y")
for side in ("right", "top"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color("#222222")
ax.spines["left"].set_linewidth(0.8)
ax.spines["bottom"].set_color("#777777")
ax.spines["bottom"].set_linewidth(0.65)

fig.subplots_adjust(left=0.03, right=0.98, bottom=0.36, top=0.98)
save_png_and_pdf(fig, (Path(sys.argv[1]) / "pbl-speedup.pdf"))
