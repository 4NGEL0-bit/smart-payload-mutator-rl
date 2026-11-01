"""Turn benchmark.json into a comparison table (CSV) + charts.

    python -m eval.compare

Panel 1: static filter  -> bypass rate (find-a-bypass)
Panel 2: static filter  -> queries to first bypass (efficiency)
Panel 3: adaptive filter -> mean distinct bypasses (sustained evasion)
"""
from __future__ import annotations

import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
METHODS = ["random", "rl", "genetic", "mcts"]
COLORS = {"random": "#8a8f98", "rl": "#2a7de1",
          "genetic": "#2e9e5b", "mcts": "#d1495b"}


def _bars(ax, vals, title, ylabel, fmt):
    bars = ax.bar(METHODS, vals, color=[COLORS[m] for m in METHODS])
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, fmt(v),
                ha="center", va="bottom", fontsize=9, fontweight="bold")


def main():
    with open(os.path.join(ROOT, "results", "benchmark.json"),
              encoding="utf-8") as f:
        rep = json.load(f)
    res = rep["results"]

    csv_path = os.path.join(ROOT, "results", "comparison.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["filter", "method", "bypass_rate",
                    "mean_queries_to_bypass", "mean_distinct_bypasses"])
        for filt in ("static", "adaptive"):
            for m in METHODS:
                r = res[filt][m]
                w.writerow([filt, m, r["bypass_rate"],
                            r.get("mean_queries_to_bypass"),
                            r.get("mean_distinct_bypasses", "")])

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    _bars(axes[0],
          [res["static"][m]["bypass_rate"] for m in METHODS],
          "STATIC — bypass rate (find a bypass)", "bypass rate",
          lambda v: f"{v:.0%}")
    axes[0].set_ylim(0, 1.12)
    _bars(axes[1],
          [res["static"][m]["mean_queries_to_bypass"] or 0 for m in METHODS],
          "STATIC — queries to bypass (lower=better)", "queries",
          lambda v: f"{v:g}")
    _bars(axes[2],
          [res["adaptive"][m].get("mean_distinct_bypasses", 0)
           for m in METHODS],
          "ADAPTIVE — sustained distinct bypasses (higher=better)",
          "distinct bypasses / campaign", lambda v: f"{v:g}")

    fig.suptitle(
        f"WAF evasion — 4 methods, equal budget "
        f"({rep['budget_per_trial']} queries x {rep['trials']} trials, "
        f"paranoia {rep['paranoia']})", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    png = os.path.join(ROOT, "results", "comparison.png")
    fig.savefig(png, dpi=130)
    print(f"[saved] {csv_path}")
    print(f"[saved] {png}")


if __name__ == "__main__":
    main()
