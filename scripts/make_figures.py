#!/usr/bin/env python3
"""Build explainer PNGs from exploratory_summary JSON."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
ARMS = ["M", "B0", "B1", "B2", "B3"]
LABELS = {
    "M": "M (H⁰ 20D)",
    "B0": "B0 raw",
    "B1": "B1 center",
    "B2": "B2 z-score",
    "B3": "B3 ZCA full",
}


def load_summary(path: Path) -> dict:
    return json.loads(path.read_text())


def pooled_ci_pct(per_seed, arm):
    lows = [r[arm]["ci_95_low"] * 100 for r in per_seed]
    highs = [r[arm]["ci_95_high"] * 100 for r in per_seed]
    mean = np.mean([r[arm]["accuracy"] for r in per_seed]) * 100
    return mean, min(lows), max(highs)


def fig_arms_by_model(summary: dict):
    models = summary.get("models", {})
    names = list(models.keys())
    x = np.arange(len(names))
    width = 0.15
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, arm in enumerate(ARMS):
        means, err_l, err_h = [], [], []
        for m in names:
            ps = models[m]["pretrained"]["per_seed"]
            if not ps:
                means.append(0)
                err_l.append(0)
                err_h.append(0)
                continue
            mu, lo, hi = pooled_ci_pct(ps, arm)
            means.append(mu)
            err_l.append(mu - lo)
            err_h.append(hi - mu)
        ax.bar(
            x + (i - 2) * width,
            means,
            width,
            label=LABELS[arm],
            yerr=np.abs([err_l, err_h]),
            capsize=2,
        )
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace("EleutherAI/", "") for n in names], rotation=15, ha="right")
    ax.set_ylabel("Hard top-1 accuracy (%)")
    ax.set_title("Arms by model (pretrained; pooled bootstrap CI)")
    ax.legend(fontsize=8, ncol=3)
    ax.set_ylim(0, 105)
    fig.tight_layout()
    path = FIG / "arms_by_model.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_layer_curve(summary: dict):
    lc = summary.get("layer_curve_gpt2", {})
    layers = lc.get("layers", [])
    if not layers:
        return None
    xs = [r["layer"] for r in layers]
    m = [r["M"] * 100 for r in layers]
    b3 = [r["B3"] * 100 for r in layers]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(xs, m, "o-", label="M (H⁰ 20D)")
    ax.plot(xs, b3, "s-", label="B3 (ZCA full)")
    if layers:
        ax.axvline(layers[0].get("paper_default_layer", 8), color="gray", ls="--", label="0.67·L (paper)")
    ax.set_xlabel("Layer index")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("GPT-2: M vs B3 across layers (seed 0)")
    ax.legend()
    fig.tight_layout()
    path = FIG / "layer_curve_gpt2.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_fair_dim(ablations: dict):
    rows = ablations.get("whitening_train_frac_sweep", [])
    full = next((r for r in rows if r["whitening_train_frac"] >= 0.99), rows[-1] if rows else None)
    if not full:
        return None
    m = full["M"] * 100
    b3 = full["B3"] * 100
    w = (full.get("B3_WPCA20") or 0) * 100
    fig, ax = plt.subplots(figsize=(5, 4))
    bars = ["M\n(20D sheaf)", "B3\n(ZCA full)", "W-PCA\n(20D fair)"]
    vals = [m, b3, w]
    ax.bar(bars, vals, color=["#2c6fbb", "#d95f02", "#1b9e77"])
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Fair-dim comparison (GPT-2, seed 0, train 100%)")
    ax.set_ylim(0, 105)
    fig.tight_layout()
    path = FIG / "fair_dim_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_train_frac(ablations: dict):
    rows = ablations.get("whitening_train_frac_sweep", [])
    if not rows:
        return None
    xs = [int(r["whitening_train_frac"] * 100) for r in rows]
    b3 = [r["B3"] * 100 for r in rows]
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot(xs, b3, "o-")
    ax.set_xlabel("% train facts used for whitening fit")
    ax.set_ylabel("B3 test accuracy (%)")
    ax.set_title("B3 sensitivity to training-set size (GPT-2, seed 0)")
    fig.tight_layout()
    path = FIG / "b3_train_frac_sweep.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else max(
        (ROOT / "runtime" / "exploratory").glob("exploratory_summary_*.json"),
        key=lambda p: p.stat().st_mtime,
        default=None,
    )
    if path is None or not path.exists():
        print("No summary JSON found")
        return
    summary = load_summary(path)
    written = [
        str(fig_arms_by_model(summary)),
        str(fig_layer_curve(summary)),
        str(fig_fair_dim(summary.get("ablations_b3", {}))),
        str(fig_train_frac(summary.get("ablations_b3", {}))),
    ]
    print(json.dumps({"figures": [w for w in written if w]}, indent=2))


if __name__ == "__main__":
    main()