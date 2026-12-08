#!/usr/bin/env python3
"""Render runtime/v4_real_leace/summary.json as the plain results tables in docs/V4_REAL_LEACE.md."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.v4_config import MODELS_V4  # noqa: E402

S = json.loads((ROOT / "runtime" / "v4_real_leace" / "summary.json").read_text())


def ci(b):
    return f"{b['estimate']:.2f} [{b['ci95'][0]:.2f}, {b['ci95'][1]:.2f}]"


def seed_ci(b):
    lo, hi = b["seed_ci95"]
    if "n_seeds_nonpositive" in b:
        return f"[{lo:.2f}, {hi:.2f}] ({b['n_seeds_nonpositive']}/10)"
    return f"[{lo:.2f}, {hi:.2f}]"


def acc(b):
    return f"{b['mean']:.2f}"


def tables(phase: str) -> str:
    blk = S[phase]
    out = [f"### {phase.capitalize()} seeds\n",
           "| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE (item CI) | H⁰ − real LEACE seed t-CI (≤0 seeds) | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m in MODELS_V4:
        b = blk["models"][m]
        if "accuracy_pct" not in b:
            out.append(f"| {m} | not run | | | | | | {b['paper_delta_pp']:.1f} | | |")
            continue
        a, c = b["accuracy_pct"], b["contrasts_pp"]
        prim = c["M_authors_minus_LEACE_pair_full"]
        out.append(
            f"| {m} | {acc(a['M_authors'])} | {acc(a['B0'])} | {acc(a['LEACE_full'])} | {acc(a['LEACE_pair_full'])} | "
            f"{ci(prim)} | {seed_ci(prim)} | {b['paper_delta_pp']:.1f} | {ci(c['M_authors_minus_LEACE_full'])} | "
            f"{ci(c['LEACE_pair_full_minus_B0'])} |")
    mp, mi, md = blk.get("mean_primary_pp"), blk.get("mean_identity_arm_pp"), blk.get("mean_descriptive_pp")
    if mp:
        l_minus_b0 = ci(md["LEACE_pair_full_minus_B0"]) if md and "LEACE_pair_full_minus_B0" in md else ""
        out.append(
            f"| **8-model mean** | | | | | **{ci(mp)}** | **{seed_ci(mp)}** | 17.1 | {ci(mi)} | {l_minus_b0} |"
        )
    out += ["", "Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:", "",
            "| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for m in MODELS_V4:
        b = blk["models"][m]
        if "accuracy_pct" not in b:
            continue
        a, c = b["accuracy_pct"], b["contrasts_pp"]
        out.append(
            f"| {m} | {acc(a['LEACE_pair_20'])} | {ci(c['M_authors_minus_LEACE_pair_20'])} | {acc(a['LEACE_canon_full'])} | "
            f"{ci(c['M_authors_minus_LEACE_canon_full'])} | {acc(a['LEACE_rel_full'])} | {ci(c['M_authors_minus_LEACE_rel_full'])} |")
    if md:
        out.append(
            f"| **8-model mean** | | {ci(md['M_authors_minus_LEACE_pair_20'])} | | "
            f"{ci(md['M_authors_minus_LEACE_canon_full'])} | | {ci(md['M_authors_minus_LEACE_rel_full'])} |"
        )
    out += ["", "Erasure check (primary eraser, on the fit rows; valid seeds / run):", "",
            "| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after (diagnostic, implied by gap check) | Probe train acc before → after (diagnostic) | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for m in MODELS_V4:
        b = blk["models"][m]
        if "erasure_pair" not in b:
            continue
        e, p = b["erasure_pair"], b["parity_vs_stored"]
        out.append(
            f"| {m} | {b['n_seeds_valid']}/{b['n_seeds_run']} | {e['max_class_mean_gap_rel_after']:.1e} | "
            f"{e['min_probe_loss_minus_const_after']:.1e} | {e['mean_probe_train_acc_before']:.3f} → {e['mean_probe_train_acc_after']:.3f} | "
            f"{e['mean_rel_change_queries']:.3f} | {p['n_seeds_exact']}/{p['n_seeds_compared']} (max item diff {p['max_item_diff']}) |")
    return "\n".join(out) + "\n"


body = tables("confirmatory") + "\n" + tables("holdout")
print(body)
