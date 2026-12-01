#!/usr/bin/env python3
"""Aggregate v2 seed JSONs into the confirmatory table, Holm tests, and one figure."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.v2_run import config_sha256
from harness.v2_stats import cohens_h, holm, two_level_ci

MODELS = [
    "gpt2",
    "gpt2-medium",
    "EleutherAI/pythia-160m",
    "EleutherAI/pythia-410m",
]
CONTRASTS = ["M_minus_B3_20", "B3_full_minus_M", "M_minus_B0"]


def _load(phase: str) -> dict:
    root = ROOT / "runtime" / "v2" / phase
    out = {m: [] for m in MODELS}
    if not root.exists():
        return out
    for path in sorted(root.glob("*.json")):
        if path.name.startswith("FAIL_"):
            continue
        row = json.loads(path.read_text())
        if row.get("model") in out:
            out[row["model"]].append(row)
    return out


def _ci_block(rows, key):
    reps = [np.array(r["contrasts"][key]["boot_reps"]) for r in rows]
    est, lo, hi = two_level_ci(reps)
    b01 = sum(r["contrasts"][key]["mcnemar"]["b01_a_only"] for r in rows)
    b10 = sum(r["contrasts"][key]["mcnemar"]["b10_b_only"] for r in rows)
    # Rebuild a dummy pair of counts for the exact test via the stored counts.
    from scipy import stats
    n = b01 + b10
    p = 1.0 if n == 0 else float(stats.binomtest(b01, n, 0.5).pvalue)
    return {
        "estimate": est,
        "ci95": [lo, hi],
        "ci_lo_gt_0": bool(lo > 0),
        "mcnemar_b01": b01,
        "mcnemar_b10": b10,
        "mcnemar_p": p,
        "n_seeds": len(rows),
    }


def _mean_acc(rows, arm):
    return float(np.mean([r["accuracies"][arm] for r in rows]))


def main():
    conf = _load("confirmatory")
    rand = _load("random")
    hold = _load("holdout")
    frozen = config_sha256()
    tests = []
    per_model = {}
    for model in MODELS:
        rows = conf[model]
        if len(rows) < 10:
            per_model[model] = {"status": f"incomplete ({len(rows)}/10 seeds)"}
            continue
        block = {"accuracies_mean": {a: _mean_acc(rows, a) for a in ["M", "M_authors", "B0", "B3_full", "B3_20"]}}
        block["contrasts"] = {}
        for key in CONTRASTS:
            block["contrasts"][key] = _ci_block(rows, key)
            tests.append({"model": model, "contrast": key, "p": block["contrasts"][key]["mcnemar_p"]})
        p_m = block["accuracies_mean"]["M"]
        p_b0 = block["accuracies_mean"]["B0"]
        p_b3 = block["accuracies_mean"]["B3_full"]
        p_b20 = block["accuracies_mean"]["B3_20"]
        block["cohens_h"] = {
            "M_vs_B3_20": cohens_h(p_m, p_b20),
            "B3_full_vs_M": cohens_h(p_b3, p_m),
            "M_vs_B0": cohens_h(p_m, p_b0),
        }
        chosen = [r["chosen_edge_dim"] for r in rows]
        block["edge_dim_counts"] = {str(e): chosen.count(e) for e in sorted(set(chosen))}
        per_model[model] = block

    pvals = [t["p"] for t in tests]
    adj = holm(pvals) if pvals else []
    for t, a in zip(tests, adj):
        t["p_holm"] = a

    def fails_p2(block):
        return block.get("contrasts", {}).get("B3_full_minus_M", {}).get("ci_lo_gt_0", False)

    def holds_p1(block):
        return block.get("contrasts", {}).get("M_minus_B3_20", {}).get("ci_lo_gt_0", False)

    complete = [m for m in MODELS if "contrasts" in per_model.get(m, {})]
    n_p2 = sum(1 for m in complete if fails_p2(per_model[m]))
    n_p1 = sum(1 for m in complete if holds_p1(per_model[m]))
    n_both = sum(1 for m in complete if holds_p1(per_model[m]) and not fails_p2(per_model[m]))

    hold_p2 = 0
    hold_p1 = 0
    hold_detail = {}
    for model in MODELS:
        rows = hold[model]
        if len(rows) < 10:
            hold_detail[model] = f"incomplete ({len(rows)}/10)"
            continue
        c_full = _ci_block(rows, "B3_full_minus_M")
        c_20 = _ci_block(rows, "M_minus_B3_20")
        c_b0 = _ci_block(rows, "M_minus_B0")
        hold_detail[model] = {
            "accuracies_mean": {a: _mean_acc(rows, a) for a in ["M", "M_authors", "B0", "B3_full", "B3_20"]},
            "B3_full_minus_M": c_full,
            "M_minus_B3_20": c_20,
            "M_minus_B0": c_b0,
        }
        hold_p2 += int(c_full["ci_lo_gt_0"])
        hold_p1 += int(c_20["ci_lo_gt_0"])
    hold_both = 0
    for detail in hold_detail.values():
        if isinstance(detail, dict) and detail["M_minus_B3_20"]["ci_lo_gt_0"] and not detail["B3_full_minus_M"]["ci_lo_gt_0"]:
            hold_both += 1

    p3_fail = 0
    p3_detail = {}
    for model in MODELS:
        rows = rand[model]
        if len(rows) < 10:
            p3_detail[model] = f"incomplete ({len(rows)}/10)"
            continue
        c = _ci_block(rows, "M_minus_B0")
        p3_detail[model] = {
            "M_minus_B0": c,
            "accuracies_mean": {a: _mean_acc(rows, a) for a in ["M", "M_authors", "B0", "B3_full", "B3_20"]},
        }
        # P3 fails if random-init M-B0 CI lo > 0.10
        p3_fail += int(c["ci95"][0] > 0.10)

    # Controls
    pos_path = ROOT / "runtime" / "v2" / "positive_control.json"
    positive = json.loads(pos_path.read_text()) if pos_path.exists() else None
    pos_pass = False
    if positive:
        reps = np.array(positive["contrast_oracle_minus_raw"]["boot_reps"])
        pos_pass = float(np.percentile(reps, 2.5)) > 0

    shuffle_ok = True
    shuffle_notes = []
    for model in ["gpt2"]:
        rows = [r for r in conf[model] if "shuffled_label" in r]
        if len(rows) < 5:
            shuffle_ok = False
            shuffle_notes.append(f"gpt2 shuffle seeds {len(rows)}/5")
            continue
        for arm in ["M", "B0", "B3_full", "B3_20"]:
            reps = [np.array(r["shuffled_label"]["boot_reps"][arm]) for r in rows]
            est, lo, hi = two_level_ci(reps)
            chance = float(np.mean([r["shuffled_label"]["chance"] for r in rows]))
            covers = lo <= chance <= hi
            shuffle_notes.append({"arm": arm, "mean": est, "ci": [lo, hi], "chance": chance, "covers": covers})
            if not covers:
                shuffle_ok = False

    finished = len(complete) == 4 and all(len(hold[m]) >= 10 for m in MODELS) and all(len(rand[m]) >= 10 for m in MODELS)
    if not finished or not pos_pass or not shuffle_ok:
        verdict = "inconclusive"
        reason = "incomplete run or a required control failed" if finished else "not all four models finished confirmatory, hold-out, and random-init"
        if finished and not pos_pass:
            reason = "positive control failed"
        if finished and pos_pass and not shuffle_ok:
            reason = "shuffled-label control failed"
    elif n_p2 >= 3 and hold_p2 >= 3:
        verdict = "falsified"
        reason = f"B3_full-M CI lower bound > 0 on {n_p2}/4 confirmatory and {hold_p2}/4 hold-out models"
    elif n_both >= 3 and p3_fail <= 1 and hold_both >= 3:
        verdict = "supported"
        reason = (
            f"P1 and not-P2 on {n_both}/4 confirmatory and {hold_both}/4 hold-out; "
            f"P3 failed on {p3_fail}/4"
        )
    else:
        verdict = "inconclusive"
        reason = (
            f"P2 fails on {n_p2}/4 confirmatory and {hold_p2}/4 hold-out; "
            f"P1 holds on {n_p1}/4; joint support {n_both}/4 confirmatory, {hold_both}/4 hold-out"
        )

    # Headline P4 from confirmatory M_authors / B0 on gpt2
    p4 = None
    if "accuracies_mean" in per_model.get("gpt2", {}):
        m = per_model["gpt2"]["accuracies_mean"]["M_authors"] * 100
        b0 = per_model["gpt2"]["accuracies_mean"]["B0"] * 100
        p4 = {"M_authors": m, "B0": b0, "reproduced": abs(m - 85.3) <= 5 and abs(b0 - 43.1) <= 5}

    summary = {
        "frozen_sha256": frozen,
        "prereg": "docs/PREREG_v2.md",
        "prereg_commit": "e538e902e8ede4a576880632dab4c8306b904f01",
        "verdict_v2": verdict,
        "reason": reason,
        "v1_verdict_on_record": "inconclusive",
        "p4_headline_gpt2": p4,
        "n_p2_fail_confirmatory": n_p2,
        "n_p2_fail_holdout": hold_p2,
        "n_p1_hold_confirmatory": n_p1,
        "n_p3_fail_random": p3_fail,
        "positive_control_pass": pos_pass,
        "shuffled_label_pass": shuffle_ok,
        "shuffled_notes": shuffle_notes,
        "holm_family": tests,
        "models": per_model,
        "holdout": hold_detail,
        "random_M_minus_B0": p3_detail,
        "layers_gpt2_seed0": _layer_holm(),
    }
    dest = ROOT / "runtime" / "v2" / "summary.json"
    dest.write_text(json.dumps(summary, indent=2))
    _figure(summary, frozen)
    print(json.dumps({"verdict": verdict, "reason": reason, "written": str(dest)}, indent=2))


def _layer_holm():
    path = ROOT / "runtime" / "v2" / "layers_gpt2_seed0.json"
    if not path.exists():
        return {"status": "missing"}
    payload = json.loads(path.read_text())
    tests = []
    accuracies = []
    for row in payload.get("layers", []):
        accuracies.append({"layer": row["layer"], "accuracies": row["accuracies"]})
        for contrast, key in (
            ("B3_full_vs_M", "mcnemar_B3_full_vs_M"),
            ("M_vs_B3_20", "mcnemar_M_vs_B3_20"),
        ):
            mc = row[key]
            tests.append({
                "layer": row["layer"],
                "contrast": contrast,
                "p": mc["p_value"],
                "b01_a_only": mc["b01_a_only"],
                "b10_b_only": mc["b10_b_only"],
            })
    adj = holm([t["p"] for t in tests]) if tests else []
    for t, a in zip(tests, adj):
        t["p_holm"] = a
    return {
        "status": "ok",
        "config_sha256": payload.get("config_sha256"),
        "frozen_sha256": payload.get("frozen_sha256"),
        "n_layers": payload.get("n_layers"),
        "note": payload.get("note"),
        "accuracies": accuracies,
        "holm_family": tests,
    }


def _panel(ax, blocks, title):
    labels = []
    series = {k: [] for k in CONTRASTS}
    errs = {k: [] for k in CONTRASTS}
    for model in MODELS:
        block = blocks.get(model)
        if not isinstance(block, dict):
            continue
        src = block.get("contrasts", block)
        if "M_minus_B3_20" not in src:
            continue
        labels.append(model.replace("EleutherAI/", ""))
        for key in CONTRASTS:
            est = src[key]["estimate"] * 100
            lo, hi = src[key]["ci95"]
            series[key].append(est)
            errs[key].append((est - lo * 100, hi * 100 - est))
    if not labels:
        ax.set_title(title + " (incomplete)")
        return False
    x = np.arange(len(labels))
    width = 0.25
    names = {
        "M_minus_B3_20": "M − B3 (20D)",
        "B3_full_minus_M": "B3 full − M",
        "M_minus_B0": "M − B0",
    }
    for i, key in enumerate(CONTRASTS):
        yerr = np.array(errs[key]).T
        ax.bar(x + (i - 1) * width, series[key], width, label=names[key], yerr=np.abs(yerr), capsize=3)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.set_ylabel("Paired difference (pp)")
    ax.set_title(title)
    ax.legend(fontsize=8)
    return True


def _figure(summary, frozen):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=True)
    ok = _panel(axes[0], summary["models"], "Confirmatory seeds 0–9")
    _panel(axes[1], summary["holdout"], "Hold-out seeds 100–109")
    fig.suptitle(f"v2 paired contrasts, 95% CI\nfrozen config {frozen[:12]}", fontsize=11)
    fig.tight_layout()
    if not ok:
        plt.close(fig)
        return
    path = ROOT / "docs" / "figures" / "v2_contrasts.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    sidecar = {
        "figure": "docs/figures/v2_contrasts.png",
        "frozen_sha256": frozen,
        "source": "runtime/v2/summary.json",
        "contrasts": CONTRASTS,
    }
    (ROOT / "docs" / "figures" / "v2_contrasts.json").write_text(json.dumps(sidecar, indent=2))


if __name__ == "__main__":
    main()