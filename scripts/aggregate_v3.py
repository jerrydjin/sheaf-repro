#!/usr/bin/env python3
"""Aggregate v3 per-seed JSONs (docs/PREREG_v3_table2.md) into runtime/v3_table2/summary.json and a figure.

Reads runtime/v3_table2/{confirmatory,holdout,paper_seed,fp32_check,parity}/*.json. Applies the
pre-registered rules exactly; nothing here is tuned on results.

``--protocol v3b`` does the same for the three gated models (docs/PREREG_v3b_gated.md): reads
runtime/v3b_gated/, writes runtime/v3b_gated/summary.json. Models with no per-seed file are recorded as
``not_run_no_access`` and are left out of every rule and every Holm family.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.v2_stats import cohens_h, holm, two_level_ci  # noqa: E402
from harness.v3_config import ARMS, CONFIRMATORY, HOLDOUT, MODELS, MODELS_V3B, PAPER_SEED, PREREG_V3B_FILE_COMMIT, PREREG_V3_COMMIT  # noqa: E402

RUNTIME = ROOT / "runtime" / "v3_table2"
ACTIVE_MODELS = MODELS
PROTOCOL = "v3"
RULE_CONTRASTS = ["B3_full_minus_M", "M_minus_B3_20", "M_minus_B0"]
REPORT_CONTRASTS = RULE_CONTRASTS + [
    "M_authors_minus_LEACE_full",
    "M_minus_LEACE_full",
    "B3_full_minus_LEACE_full",
    "LEACE_full_minus_B0",
    "M_minus_LEACE_20",
]
PAPER_ARMS = {"Full": "B0", "H0_20D": "M_authors", "LEACE_full": "LEACE_full"}
P4_WINDOW_PP = 5.0
FALSIFIED_IF_AT_LEAST = 3


def load(phase: str) -> Dict[str, List[dict]]:
    out: Dict[str, List[dict]] = {m: [] for m in ACTIVE_MODELS}
    root = RUNTIME / phase
    if not root.exists():
        return out
    for path in sorted(root.glob("*.json")):
        row = json.loads(path.read_text())
        if row.get("model") in out:
            out[row["model"]].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: r["seed"])
    return out


def mcnemar_pooled(rows, key):
    from scipy import stats

    b01 = sum(r["contrasts"][key]["mcnemar"]["b01_a_only"] for r in rows)
    b10 = sum(r["contrasts"][key]["mcnemar"]["b10_b_only"] for r in rows)
    n = b01 + b10
    p = 1.0 if n == 0 else float(stats.binomtest(b01, n, 0.5).pvalue)
    return b01, b10, p


def contrast_block(rows, key) -> dict:
    est, lo, hi = two_level_ci([np.array(r["contrasts"][key]["boot_reps"]) for r in rows])
    b01, b10, p = mcnemar_pooled(rows, key)
    return {
        "estimate_pp": 100 * est,
        "ci95_pp": [100 * lo, 100 * hi],
        "ci_lo_gt_0": bool(lo > 0),
        "mcnemar_b01": b01,
        "mcnemar_b10": b10,
        "mcnemar_p": p,
        "n_seeds": len(rows),
    }


def accuracy_block(rows, arm) -> dict:
    est, lo, hi = two_level_ci([np.array(r["acc_boot_reps"][arm]) for r in rows])
    return {"mean_pct": 100 * est, "ci95_pct": [100 * lo, 100 * hi], "n_seeds": len(rows)}


def split_block(rows, expected_seeds) -> dict:
    seeds = [r["seed"] for r in rows]
    complete = sorted(seeds) == sorted(expected_seeds)
    block = {"seeds": seeds, "complete": complete}
    if not rows:
        return block
    block["accuracy"] = {arm: accuracy_block(rows, arm) for arm in ARMS}
    block["contrasts"] = {k: contrast_block(rows, k) for k in REPORT_CONTRASTS}
    acc = {arm: block["accuracy"][arm]["mean_pct"] / 100 for arm in ARMS}
    block["cohens_h"] = {
        "B3_full_vs_M": cohens_h(acc["B3_full"], acc["M"]),
        "M_vs_B3_20": cohens_h(acc["M"], acc["B3_20"]),
        "M_vs_B0": cohens_h(acc["M"], acc["B0"]),
    }
    chosen = [r["chosen_edge_dim"] for r in rows]
    block["edge_dim_counts"] = {str(e): chosen.count(e) for e in sorted(set(chosen))}
    block["audit_passed"] = all(r["leakage_audit"]["passed"] for r in rows)
    block["leace_identity"] = {
        "max_rel_change": max(r["leace_diag"]["max_rel_change_queries"] for r in rows),
        "min_agree_with_B0": min(r["leace_diag"]["agree_LEACE_full_vs_B0"] for r in rows),
    }
    block["n_eval_mean"] = float(np.mean([r["n_eval"] for r in rows]))
    if PROTOCOL == "v3b":
        dtypes = [r["leace_diag"].get("fit_dtype", "unrecorded") for r in rows]
        block["leace_fit_dtype_counts"] = {d: dtypes.count(d) for d in sorted(set(dtypes))}
    return block


def paper_comparison(block, paper) -> dict:
    out = {}
    for col, arm in PAPER_ARMS.items():
        a = block["accuracy"][arm]
        lo, hi = a["ci95_pct"]
        out[col] = {
            "arm": arm,
            "ours_pct": a["mean_pct"],
            "ci95_pct": a["ci95_pct"],
            "paper_pct": paper[col],
            "diff_pp": a["mean_pct"] - paper[col],
            "ci_covers_paper": bool(lo <= paper[col] <= hi),
            "within_5pp": bool(abs(a["mean_pct"] - paper[col]) <= P4_WINDOW_PP),
        }
    d = block["contrasts"]["M_authors_minus_LEACE_full"]
    out["delta"] = {
        "contrast": "M_authors_minus_LEACE_full",
        "ours_pp": d["estimate_pp"],
        "ci95_pp": d["ci95_pp"],
        "paper_pp": paper["delta"],
        "ci_covers_paper": bool(d["ci95_pp"][0] <= paper["delta"] <= d["ci95_pp"][1]),
    }
    out["reproduced"] = all(out[c]["within_5pp"] for c in PAPER_ARMS)
    return out


def shuffle_control(rows) -> dict:
    rows = [r for r in rows if "shuffled_label" in r]
    if len(rows) < 5:
        return {"pass": False, "note": f"{len(rows)}/5 shuffle seeds"}
    arms = {}
    ok = True
    for arm in rows[0]["shuffled_label"]["boot_reps"]:
        est, lo, hi = two_level_ci([np.array(r["shuffled_label"]["boot_reps"][arm]) for r in rows])
        chance = float(np.mean([r["shuffled_label"]["chance"] for r in rows]))
        above = lo > chance
        arms[arm] = {"mean_pct": 100 * est, "ci95_pct": [100 * lo, 100 * hi], "chance_pct": 100 * chance, "entirely_above_chance": bool(above)}
        ok = ok and not above
    return {"pass": ok, "arms": arms, "seeds": [r["seed"] for r in rows]}


def single_seed(row) -> dict:
    if row is None:
        return {"status": "missing"}
    return {
        "seed": row["seed"],
        "n_eval": row["n_eval"],
        "accuracy_pct": {a: 100 * row["accuracies"][a] for a in ARMS},
        "B3_full_minus_M_pp": 100 * row["contrasts"]["B3_full_minus_M"]["point"],
        "M_minus_B3_20_pp": 100 * row["contrasts"]["M_minus_B3_20"]["point"],
        "M_authors_minus_LEACE_full_pp": 100 * row["contrasts"]["M_authors_minus_LEACE_full"]["point"],
        "chosen_edge_dim": row["chosen_edge_dim"],
    }


def main(protocol: str = "v3", runtime: Path | None = None, *, draw_figure: bool = True) -> None:
    global RUNTIME, ACTIVE_MODELS, PROTOCOL
    PROTOCOL = protocol
    ACTIVE_MODELS = MODELS_V3B if protocol == "v3b" else MODELS
    if runtime is not None:
        RUNTIME = runtime
    elif protocol == "v3b":
        RUNTIME = ROOT / "runtime" / "v3b_gated"
    conf, hold, paper_rows, fp32 = load("confirmatory"), load("holdout"), load("paper_seed"), load("fp32_check")
    models = {}
    holm_tests = []
    not_run = []
    for model, meta in ACTIVE_MODELS.items():
        if protocol == "v3b" and not (conf[model] or hold[model] or paper_rows[model]):
            not_run.append({"model": model, "label": meta["label"], "revision": meta["revision"], "paper": meta["paper"], "status": "not_run_no_access"})
            continue
        c = split_block(conf[model], CONFIRMATORY)
        h = split_block(hold[model], HOLDOUT)
        entry = {"label": meta["label"], "revision": meta["revision"], "paper": meta["paper"], "confirmatory": c, "holdout": h}
        if conf[model]:
            r0 = conf[model][0]
            entry.update(layer=r0["layer"], n_layers=r0["n_layers"], hidden_dim=r0["hidden_dim"], n_train_rows=r0["n_train_rows"], weights_dtype=r0["weights_dtype"])
        finished = c["complete"] and h["complete"]
        if finished:
            p2c = c["contrasts"]["B3_full_minus_M"]["ci_lo_gt_0"]
            p2h = h["contrasts"]["B3_full_minus_M"]["ci_lo_gt_0"]
            shuffle = shuffle_control(conf[model])
            audit = c["audit_passed"] and h["audit_passed"]
            if not shuffle["pass"] or not audit:
                label = "inconclusive"
                why = "shuffled-label control failed" if not shuffle["pass"] else "leakage audit failed"
            elif p2c and p2h:
                label, why = "falsified", "B3_full - M CI lower bound > 0 on confirmatory and hold-out"
            elif not p2c and not p2h:
                label, why = "not_falsified", "B3_full - M CI lower bound <= 0 on both splits"
            else:
                label, why = "inconclusive", "P2 fails on one split only"
            entry["verdict"] = {
                "label": label,
                "reason": why,
                "p2_fails_confirmatory": p2c,
                "p2_fails_holdout": p2h,
                "p1_holds_confirmatory": c["contrasts"]["M_minus_B3_20"]["ci_lo_gt_0"],
                "p1_holds_holdout": h["contrasts"]["M_minus_B3_20"]["ci_lo_gt_0"],
            }
            entry["shuffled_label"] = shuffle
            entry["paper_comparison"] = {"confirmatory": paper_comparison(c, meta["paper"]), "holdout": paper_comparison(h, meta["paper"])}
            for key in RULE_CONTRASTS:
                holm_tests.append({"model": model, "contrast": key, "p": c["contrasts"][key]["mcnemar_p"]})
        else:
            entry["verdict"] = {"label": "inconclusive", "reason": f"incomplete: confirmatory {len(c['seeds'])}/10, hold-out {len(h['seeds'])}/10"}
        entry["paper_seed_42"] = single_seed(paper_rows[model][0] if paper_rows[model] else None)
        if fp32[model]:
            f = split_block(fp32[model], CONFIRMATORY)
            entry["fp32_weight_check"] = {
                "seeds": f["seeds"],
                "accuracy": {a: f["accuracy"][a] for a in ("M", "M_authors", "B0", "B3_full", "B3_20", "LEACE_full")},
                "B3_full_minus_M": f["contrasts"]["B3_full_minus_M"],
                "M_minus_B3_20": f["contrasts"]["M_minus_B3_20"],
                "M_authors_minus_LEACE_full": f["contrasts"]["M_authors_minus_LEACE_full"],
                "note": "Sensitivity only (pre-registered); does not change any label.",
            }
        models[model] = entry

    for t, a in zip(holm_tests, holm([t["p"] for t in holm_tests])):
        t["p_holm"] = a
    labels = [e["verdict"]["label"] for e in models.values()]
    n_fals = labels.count("falsified")
    all_done = all("p2_fails_confirmatory" in e["verdict"] for e in models.values())
    if protocol == "v3b":
        n = len(models)
        if n and n_fals == n and all_done:
            verdict, reason = (
                "consistent_with_v3",
                f"P2 failed on {n_fals}/{n} gated models run (pre-registered ZCA rule; confirmatory and hold-out)",
            )
        elif n_fals >= 1:
            verdict, reason = (
                "mixed",
                f"P2 failed on {n_fals}/{n} gated models run (pre-registered ZCA rule)",
            )
        elif n and labels.count("not_falsified") >= 1:
            verdict, reason = (
                "contradicts_v3",
                f"P2 failed on 0/{n} gated models run (pre-registered ZCA rule); {labels.count('not_falsified')} not_falsified",
            )
        else:
            verdict, reason = (
                "inconclusive",
                f"P2 failed on {n_fals}/{n} gated models run (pre-registered ZCA rule)"
                + ("" if all_done else "; not every model finished"),
            )
    elif n_fals >= FALSIFIED_IF_AT_LEAST:
        verdict, reason = (
            "falsified",
            f"P2 failed on {n_fals}/4 models (pre-registered ZCA rule; confirmatory and hold-out)",
        )
    else:
        verdict = "inconclusive"
        reason = (
            f"P2 failed on {n_fals}/4 models (pre-registered ZCA rule)"
            + ("" if all_done else "; not every model finished")
        )

    parity = None
    pdir = RUNTIME / "parity"
    if pdir.exists():
        parity = []
        for path in sorted(pdir.glob("*.json")):
            r = json.loads(path.read_text())
            parity.append({
                "model": r["model"], "seed": r["seed"], "gpu": r.get("gpu"), "versions": r.get("versions"),
                "edge": r["chosen_edge_dim"], "v2_edge": r.get("v2_stored_edge"),
                "max_item_diff": max(r["v2_match_items"].values()), "item_diffs": r["v2_match_items"],
            })

    # One "summary {...}" line per finished container, from the per-container logs. (jobs.jsonl on the volume
    # is not used: concurrent appends from several containers overwrite each other.)
    jobs = []
    for log in sorted((RUNTIME / "logs").glob("*.log")) if (RUNTIME / "logs").exists() else []:
        for line in log.read_text().splitlines():
            if " summary {" in line:
                job = json.loads(line.split(" summary ", 1)[1])
                job["finished_utc"] = line.split(" ", 1)[0]
                jobs.append(job)

    summary = {
        "protocol": "v3b_gated" if protocol == "v3b" else "v3_table2",
        "prereg": "docs/PREREG_v3b_gated.md" if protocol == "v3b" else "docs/PREREG_v3_table2.md",
        "prereg_v3_commit": PREREG_V3_COMMIT,
        "verdict_v3": verdict,
        "reason": reason,
        "supported_reachable": False,
        "per_model_labels": {ACTIVE_MODELS[m]["label"]: e["verdict"]["label"] for m, e in models.items()},
        "parity_check_gpt2": parity,
        "holm_confirmatory": holm_tests,
        "models": models,
        "jobs": jobs,
        "modal_est_cost_usd_finished_containers": sum(j.get("est_cost_usd", 0.0) for j in jobs),
        **({"prereg_v3b_file_commit": PREREG_V3B_FILE_COMMIT, "verdict_v3b": verdict, "not_run": not_run, "combined_table2": combined_table2(models)} if protocol == "v3b" else {}),
        "modal_cost_note": ("Wall-clock estimate for containers that finished, at published rates; the Modal billing report is authoritative." if protocol == "v3b" else "Wall-clock estimate for containers that finished, at published rates. It excludes the first full launch, stopped after the 7B LEACE eigh failure, and image builds; the Modal billing report is authoritative (docs/V3_TABLE2.md)."),
    }
    RUNTIME.mkdir(parents=True, exist_ok=True)
    (RUNTIME / "summary.json").write_text(json.dumps(summary, indent=2))
    if draw_figure:
        figure(summary)
    print(json.dumps({"verdict_v3": verdict, "reason": reason, "labels": summary["per_model_labels"]}, indent=2))


def combined_table2(v3b_models: dict) -> dict:
    """Descriptive tally across the paper's eight Table 2 models: GPT-2 (v2), the four v3 models, the v3b models run."""
    v2_summary = json.loads((ROOT / "runtime" / "v2" / "summary.json").read_text())
    v2, holdout = v2_summary["models"]["gpt2"], v2_summary["holdout"]
    v3 = json.loads((ROOT / "runtime" / "v3_table2" / "summary.json").read_text())
    rows = {"GPT-2": "falsified" if v2["contrasts"]["B3_full_minus_M"]["ci_lo_gt_0"] and holdout["gpt2"]["B3_full_minus_M"]["ci_lo_gt_0"] else "not_falsified"}
    rows.update(v3["per_model_labels"])
    rows.update({e["label"]: e["verdict"]["label"] for e in v3b_models.values()})
    run = {k: v for k, v in rows.items()}
    return {
        "labels": run,
        "n_run": len(run),
        "n_falsified": sum(v == "falsified" for v in run.values()),
        "not_run": [m["label"] for m in MODELS_V3B.values() if m["label"] not in run],
        "note": "Descriptive tally under the pre-registered full-state-ZCA P2 rule (entry verdict: docs/VERDICT.md). GPT-2 from v2, four models from v3, the gated models actually run from v3b.",
    }


def figure(summary) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = {"B3_full_minus_M": "Full ZCA − sheaf (P2)", "M_minus_B3_20": "Sheaf − ZCA 20D (P1)", "M_authors_minus_LEACE_full": "Sheaf (edge 128) − LEACE-full"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    drew = False
    for ax, split, title in ((axes[0], "confirmatory", "Confirmatory seeds 0–9"), (axes[1], "holdout", "Hold-out seeds 100–109")):
        labels, vals = [], {k: [] for k in names}
        errs = {k: [] for k in names}
        for e in summary["models"].values():
            blk = e[split]
            if "contrasts" not in blk:
                continue
            labels.append(e["label"])
            for k in names:
                c = blk["contrasts"][k]
                vals[k].append(c["estimate_pp"])
                errs[k].append((c["estimate_pp"] - c["ci95_pp"][0], c["ci95_pp"][1] - c["estimate_pp"]))
        if not labels:
            ax.set_title(title + " (no data)")
            continue
        drew = True
        x = np.arange(len(labels))
        for i, k in enumerate(names):
            ax.bar(x + (i - 1) * 0.27, vals[k], 0.27, yerr=np.abs(np.array(errs[k]).T), capsize=3, label=names[k])
        for j, e in enumerate([e for e in summary["models"].values() if "contrasts" in e[split]]):
            ax.plot(j + 0.27, e["paper"]["delta"], marker="D", color="black", ms=5, ls="none", label="Paper Δ (H⁰ − LEACE-full)" if j == 0 else None)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_title(title)
        ax.set_ylabel("Paired difference (pp), 95% CI")
    if not drew:
        plt.close(fig)
        return
    fig.suptitle(
        f"v3b gated Table 2 models: paired contrasts (prereg {PREREG_V3B_FILE_COMMIT[:7]})" if PROTOCOL == "v3b"
        else f"v3 Table 2 models: paired contrasts (prereg {PREREG_V3_COMMIT[:7]})", fontsize=11)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=9, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    out = ROOT / "docs" / "figures" / ("v3b_gated_contrasts.png" if PROTOCOL == "v3b" else "v3_table2_contrasts.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--protocol", choices=("v3", "v3b"), default="v3")
    ap.add_argument("--no-figure", action="store_true", help="Skip regenerating the matplotlib figure")
    args = ap.parse_args()
    main(args.protocol, draw_figure=not args.no_figure)
