#!/usr/bin/env python3
"""
Generate a publication-quality 2-panel figure for the main paper's
Novelty Assessment section.

Panel (a): Task 1 — Novelty Stance Distribution (horizontal stacked bars)
Panel (b): Task 3 — Verification Label Distribution (horizontal stacked bars)

Both panels compare Human vs. each LLM reviewer side by side, allowing
the reader to see the relationship between how models perceive novelty
(Task 1) and how they verify claims (Task 3).

Output: docs/paper/images/novelty_detailed_analysis.pdf
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
# Reset ALL rcParams to defaults first to avoid dark-theme contamination
matplotlib.rcParams.update(matplotlib.rcParamsDefault)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CONFERENCES = ["ICLR2024", "ICLR2025", "ICLR2026", "ICML2025", "Neurlps2025"]
MODELS = ["human", "sea", "deepreview", "reviewer2", "cyclereview", "tree"]
MODEL_LABELS = ["Human", "SEA", "DeepReview", "Reviewer2", "CycleReview", "TreeReview"]

STANCE_KEYS = ["novel", "somewhat_novel", "not_novel", "unclear"]
STANCE_LABELS = ["Novel", "Somewhat Novel", "Not Novel", "Unclear"]
STANCE_COLORS = ["#2ca02c", "#ff7f0e", "#d62728", "#7f7f7f"]

ALL_LABELS = ["SUPPORTED", "OVERSTATED", "AMBIGUOUS", "UNDERSTATED", "UNSUPPORTED"]
LABEL_COLORS = ["#2ca02c", "#ff7f0e", "#7f7f7f", "#1f77b4", "#d62728"]

TARGET_MODELS = ["sea", "deepreview", "reviewer2", "cyclereview", "tree"]


def load_benchmarks(bench_dir: Path) -> Dict[str, Dict]:
    data = {}
    for conf in CONFERENCES:
        candidates = [
            bench_dir / f"benchmark_{conf}_6models.json",
            bench_dir / f"benchmark_{conf}_6models_p123_shared.json",
            bench_dir / f"benchmark_{conf}_6models_p13.json",
        ]
        for p in candidates:
            if p.exists():
                with p.open() as f:
                    data[conf] = json.load(f)
                break
    return data


def create_figure(benchmarks: Dict[str, Dict], out_path: Path):
    """Create the 2-panel figure for the main paper."""

    # Force clean white academic style
    plt.style.use("default")
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "serif"],
        "mathtext.fontset": "dejavuserif",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
    })

    fig, (ax_a, ax_b) = plt.subplots(
        1, 2, figsize=(14, 5.5),
        gridspec_kw={"width_ratios": [1.0, 1.0], "wspace": 0.40}
    )
    fig.patch.set_facecolor("white")

    # ==================================================================
    # Panel (a): Task 1 — Novelty Stance Distribution (horizontal bars)
    # ==================================================================

    avg_dist = {}
    total_claims = {}
    for model in MODELS:
        vals = {s: 0.0 for s in STANCE_KEYS}
        count = 0
        tc = 0
        for conf in CONFERENCES:
            p1 = benchmarks.get(conf, {}).get("phase1_extraction", {})
            dist = p1.get("stance_distributions", {}).get("per_model", {}).get(model, {})
            if dist:
                for s in STANCE_KEYS:
                    vals[s] += dist.get(s, 0)
                count += 1
            tc += p1.get("stance_distributions", {}).get(
                "total_claims_per_model", {}
            ).get(model, 0)
        if count > 0:
            avg_dist[model] = {s: vals[s] / count * 100 for s in STANCE_KEYS}
        total_claims[model] = tc

    # Y positions: models ordered bottom to top (Human at top)
    y_positions = np.arange(len(MODELS))
    bar_height = 0.65

    for model, label, yi in zip(MODELS, MODEL_LABELS, y_positions):
        if model not in avg_dist:
            continue
        left = 0.0
        for si, (stance, color) in enumerate(zip(STANCE_KEYS, STANCE_COLORS)):
            val = avg_dist[model][stance]
            bar = ax_a.barh(
                yi, val, bar_height,
                left=left,
                color=color,
                edgecolor="white", linewidth=0.5,
                label=STANCE_LABELS[si] if model == MODELS[0] else None,
            )
            # Annotate percentage inside bar if wide enough
            if val > 6:
                txt_x = left + val / 2
                ax_a.text(
                    txt_x, yi, f"{val:.0f}%",
                    ha="center", va="center",
                    fontsize=7.5, fontweight="bold",
                    color="white" if color != "#7f7f7f" else "black",
                )
            left += val

    ax_a.set_yticks(y_positions)
    ax_a.set_yticklabels(
        [f"{lbl}  (n={total_claims[m]:,})" for m, lbl in zip(MODELS, MODEL_LABELS)],
        fontsize=9.5,
    )
    ax_a.set_xlabel("Proportion of Claims (%)", fontsize=11)
    ax_a.set_title(
        "(a) Task 1: Novelty Stance Distribution",
        fontsize=13, fontweight="bold", pad=12,
    )
    ax_a.set_xlim(0, 105)
    ax_a.xaxis.set_major_locator(mticker.MultipleLocator(20))
    ax_a.grid(axis="x", alpha=0.15, linewidth=0.4, color="#999999")
    ax_a.invert_yaxis()  # Human at top

    # Legend for stances
    handles_a, labels_a = ax_a.get_legend_handles_labels()
    ax_a.legend(
        handles_a, labels_a,
        fontsize=8, ncol=2, loc="lower right",
        frameon=True, framealpha=0.95,
        edgecolor="#CCCCCC", fancybox=False,
    )

    # ==================================================================
    # Panel (b): Task 3 — Verification Label Distribution (horizontal bars)
    # ==================================================================

    label_totals = {}
    for model in MODELS:
        label_totals[model] = {l: 0 for l in ALL_LABELS}
        for conf in CONFERENCES:
            ld = (
                benchmarks.get(conf, {})
                .get("phase3_verification", {})
                .get("label_distributions", {})
                .get(model, {})
            )
            for l in ALL_LABELS:
                label_totals[model][l] += ld.get(l, 0)

    # Convert to percentages
    label_pcts = {}
    total_verif_claims = {}
    for model in MODELS:
        grand = sum(label_totals[model].values())
        total_verif_claims[model] = grand
        label_pcts[model] = {
            l: label_totals[model][l] / grand * 100 if grand > 0 else 0
            for l in ALL_LABELS
        }

    for model, label, yi in zip(MODELS, MODEL_LABELS, y_positions):
        left = 0.0
        for li, (vlabel, color) in enumerate(zip(ALL_LABELS, LABEL_COLORS)):
            val = label_pcts[model][vlabel]
            bar = ax_b.barh(
                yi, val, bar_height,
                left=left,
                color=color,
                edgecolor="white", linewidth=0.5,
                label=vlabel if model == MODELS[0] else None,
            )
            # Annotate percentage inside bar if wide enough
            if val > 6:
                txt_x = left + val / 2
                ax_b.text(
                    txt_x, yi, f"{val:.0f}%",
                    ha="center", va="center",
                    fontsize=7.5, fontweight="bold",
                    color="white" if color != "#7f7f7f" else "black",
                )
            left += val

    ax_b.set_yticks(y_positions)
    ax_b.set_yticklabels(
        [
            f"{lbl}  (n={total_verif_claims[m]:,})"
            for m, lbl in zip(MODELS, MODEL_LABELS)
        ],
        fontsize=9.5,
    )
    ax_b.set_xlabel("Proportion of Claims (%)", fontsize=11)
    ax_b.set_title(
        "(b) Task 3: Verification Label Distribution",
        fontsize=13, fontweight="bold", pad=12,
    )
    ax_b.set_xlim(0, 105)
    ax_b.xaxis.set_major_locator(mticker.MultipleLocator(20))
    ax_b.grid(axis="x", alpha=0.15, linewidth=0.4, color="#999999")
    ax_b.invert_yaxis()  # Human at top

    # Legend for verification labels
    handles_b, labels_b = ax_b.get_legend_handles_labels()
    ax_b.legend(
        handles_b, labels_b,
        fontsize=8, ncol=2, loc="lower right",
        frameon=True, framealpha=0.95,
        edgecolor="#CCCCCC", fancybox=False,
    )

    # Save
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_path), bbox_inches="tight", dpi=300, facecolor="white")
    png_path = str(out_path).replace(".pdf", ".png")
    fig.savefig(png_path, bbox_inches="tight", dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved: {out_path}", file=sys.stderr)
    print(f"Saved: {png_path}", file=sys.stderr)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--bench-dir", type=Path,
                        default=Path("results/benchmarks/all_conferences_balanced199"))
    parser.add_argument("--out", type=Path,
                        default=Path("docs/paper/images/novelty_detailed_analysis.pdf"))
    args = parser.parse_args()

    benchmarks = load_benchmarks(args.bench_dir)
    print(f"Loaded {len(benchmarks)} conferences", file=sys.stderr)
    create_figure(benchmarks, args.out)


if __name__ == "__main__":
    main()
