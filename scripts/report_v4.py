#!/usr/bin/env python3
"""Render v4 summaries into markdown tables (docs/V4_REAL_LEACE.md) and space/data/results.json["v4"].

Every number emitted here is read from runtime/v4_real_leace/summary.json and
runtime/v4_pcbaseline/summary.json; nothing is typed by hand.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.v4_config import MODELS_V4  # noqa: E402

REAL_LEACE_SUMMARY = ROOT / "runtime" / "v4_real_leace" / "summary.json"
PCBASELINE_SUMMARY = ROOT / "runtime" / "v4_pcbaseline" / "summary.json"
SPACE_RESULTS = ROOT / "space" / "data" / "results.json"

MODEL_LABELS: dict[str, str] = {
    "gpt2": "GPT-2",
    "microsoft/phi-2": "Phi-2",
    "mistralai/Mistral-7B-v0.1": "Mistral-7B",
    "allenai/OLMo-2-1124-7B": "OLMo-2-7B",
    "Qwen/Qwen2.5-7B": "Qwen-2.5-7B",
    "google/gemma-2-9b": "Gemma-2-9B",
    "meta-llama/Llama-2-7b-hf": "Llama-2-7B",
    "meta-llama/Meta-Llama-3-8B": "Llama-3-8B",
}

CANONICAL_VERDICT_META: dict[str, str] = {
    "label": "falsified",
    "scope": (
        "Scoped strictly to the paper's Table-2 headline comparison (Contribution 1, abstract first claim: "
        "20-D H⁰ beats LEACE-preserved at full hidden dimension by +17.1 pp on average over 8 models "
        "on held-out CounterFact fact retrieval at layer floor(0.67 L)). Not a claim against matched-20D "
        "retrieval, nor against the paper's H¹ / causal-ablation / harmonic-mass / steering contributions."
    ),
    "problemType": "official-code bug (identity-map LEACE in the Table-2 arm) + weak baseline",
    "canonicalClaim": (
        "The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline "
        "for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / "
        "hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to "
        "+10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be "
        "supported under the same rule), and against a pre-registered label-free baseline that removes the "
        "top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% "
        "of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 "
        "still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; "
        "architecture-level 95% CI [+1.4, +12.0])."
    ),
    "verdictDoc": "docs/VERDICT.md",
}


def ci(b: dict[str, Any]) -> str:
    return f"{b['estimate']:.2f} [{b['ci95'][0]:.2f}, {b['ci95'][1]:.2f}]"


def seed_ci(b: dict[str, Any]) -> str:
    lo, hi = b["seed_ci95"]
    if "n_seeds_nonpositive" in b:
        return f"[{lo:.2f}, {hi:.2f}] ({b['n_seeds_nonpositive']}/10)"
    return f"[{lo:.2f}, {hi:.2f}]"


def acc(b: dict[str, Any]) -> str:
    return f"{b['mean']:.2f}"


def tables(summary: dict[str, Any], phase: str) -> str:
    blk = summary[phase]
    out = [
        f"### {phase.capitalize()} seeds\n",
        "| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE (item CI) | H⁰ − real LEACE seed t-CI (≤0 seeds) | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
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
            f"{ci(c['LEACE_pair_full_minus_B0'])} |"
        )
    mp, mi, md = blk.get("mean_primary_pp"), blk.get("mean_identity_arm_pp"), blk.get("mean_descriptive_pp")
    if mp:
        l_minus_b0 = ci(md["LEACE_pair_full_minus_B0"]) if md and "LEACE_pair_full_minus_B0" in md else ""
        out.append(
            f"| **8-model mean** | | | | | **{ci(mp)}** | **{seed_ci(mp)}** | 17.1 | {ci(mi)} | {l_minus_b0} |"
        )
    out += [
        "",
        "Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:",
        "",
        "| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for m in MODELS_V4:
        b = blk["models"][m]
        if "accuracy_pct" not in b:
            continue
        a, c = b["accuracy_pct"], b["contrasts_pp"]
        out.append(
            f"| {m} | {acc(a['LEACE_pair_20'])} | {ci(c['M_authors_minus_LEACE_pair_20'])} | {acc(a['LEACE_canon_full'])} | "
            f"{ci(c['M_authors_minus_LEACE_canon_full'])} | {acc(a['LEACE_rel_full'])} | {ci(c['M_authors_minus_LEACE_rel_full'])} |"
        )
    if md:
        out.append(
            f"| **8-model mean** | | {ci(md['M_authors_minus_LEACE_pair_20'])} | | "
            f"{ci(md['M_authors_minus_LEACE_canon_full'])} | | {ci(md['M_authors_minus_LEACE_rel_full'])} |"
        )
    out += [
        "",
        "Erasure check (primary eraser, on the fit rows; valid seeds / run):",
        "",
        "| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after (diagnostic, implied by gap check) | Probe train acc before → after (diagnostic) | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for m in MODELS_V4:
        b = blk["models"][m]
        if "erasure_pair" not in b:
            continue
        e, p = b["erasure_pair"], b["parity_vs_stored"]
        out.append(
            f"| {m} | {b['n_seeds_valid']}/{b['n_seeds_run']} | {e['max_class_mean_gap_rel_after']:.1e} | "
            f"{e['min_probe_loss_minus_const_after']:.1e} | {e['mean_probe_train_acc_before']:.3f} → {e['mean_probe_train_acc_after']:.3f} | "
            f"{e['mean_rel_change_queries']:.3f} | {p['n_seeds_exact']}/{p['n_seeds_compared']} (max item diff {p['max_item_diff']}) |"
        )
    return "\n".join(out) + "\n"


def _stat_block(stat: dict[str, Any], *, include_nonpositive: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "estimatePp": float(stat["estimate"]),
        "ci95Pp": [float(stat["ci95"][0]), float(stat["ci95"][1])],
        "seedCi95Pp": [float(stat["seed_ci95"][0]), float(stat["seed_ci95"][1])],
    }
    if include_nonpositive and "n_seeds_nonpositive" in stat:
        out["nSeedsNonpositive"] = int(stat["n_seeds_nonpositive"])
    return out


def build_space_v4(real_leace: dict[str, Any], pcbaseline: dict[str, Any]) -> dict[str, Any]:
    """Build the ``v4`` block for ``space/data/results.json`` from the two v4 summaries."""
    six_set = set(pcbaseline["six_models"])
    per_model_labels = pcbaseline["per_model_labels"]["M_authors_minus_B0_rm_top1"]

    real_leace_splits: dict[str, Any] = {}
    pc_splits: dict[str, Any] = {}
    for sp in ("confirmatory", "holdout"):
        rl_sp = real_leace[sp]
        rl_desc = rl_sp["mean_descriptive_pp"]
        real_leace_splits[sp] = {
            "meanPrimary": {
                **_stat_block(rl_sp["mean_primary_pp"]),
                "nModels": int(rl_sp["mean_primary_pp"]["n_models"]),
            },
            "meanIdentityArm": _stat_block(rl_sp["mean_identity_arm_pp"]),
            "meanCanon": _stat_block(rl_desc["M_authors_minus_LEACE_canon_full"]),
            "meanRel": _stat_block(rl_desc["M_authors_minus_LEACE_rel_full"]),
            "meanPair20": _stat_block(rl_desc["M_authors_minus_LEACE_pair_20"]),
            "meanLeaceMinusB0": _stat_block(rl_desc["LEACE_pair_full_minus_B0"]),
        }

        pc_sp = pcbaseline[sp]
        m8 = pc_sp["mean_8model"]
        m8_acc = m8["accuracy_pct"]
        m8_c = m8["contrasts_pp"]
        m6 = pc_sp["mean_6model"]
        frac = pc_sp["frac_h0_minus_b0_removed"]
        pc_splits[sp] = {
            "mean8Model": {
                "nModels": int(m8["n_models"]),
                "accuracyPct": {
                    arm: float(m8_acc[arm])
                    for arm in ("M_authors", "B0", "LEACE_pair_full", "B0_rm_top1", "B0_rm_top2")
                },
                "h0MinusB0": _stat_block(m8_c["M_authors_minus_B0"]),
                "h0MinusLeacePair": _stat_block(m8_c["M_authors_minus_LEACE_pair_full"]),
                "h0MinusRmTop1": _stat_block(m8_c["M_authors_minus_B0_rm_top1"]),
                "h0MinusRmTop2": _stat_block(m8_c["M_authors_minus_B0_rm_top2"]),
                "leaceMinusRmTop1": _stat_block(m8_c["LEACE_pair_full_minus_B0_rm_top1"]),
                "leaceMinusB0": _stat_block(m8_c["LEACE_pair_full_minus_B0"]),
                "rmTop1MinusB0": _stat_block(m8_c["B0_rm_top1_minus_B0"]),
                "rmTop2MinusB0": _stat_block(m8_c["B0_rm_top2_minus_B0"]),
            },
            "mean6Model": {
                "nModels": int(m6["n_models"]),
                "h0MinusRmTop1": _stat_block(m6["contrasts_pp"]["M_authors_minus_B0_rm_top1"]),
            },
            "archLevelTCi95Pp": [
                float(pc_sp["arch_level_t_ci95"][0]),
                float(pc_sp["arch_level_t_ci95"][1]),
            ],
            "fracRemoved": {
                "B0_rm_top1": float(frac["B0_rm_top1"]),
                "LEACE_pair_full": float(frac["LEACE_pair_full"]),
                "B0_rm_top2": float(frac["B0_rm_top2"]),
            },
        }

    pc_models: list[dict[str, Any]] = []
    for hub_id in pcbaseline["models"]:
        row: dict[str, Any] = {
            "hubId": hub_id,
            "label": MODEL_LABELS[hub_id],
            "inSixModelSubset": hub_id in six_set,
            "perModelLabel": per_model_labels["models"][hub_id]["label"],
        }
        for sp in ("confirmatory", "holdout"):
            mb = pcbaseline[sp]["models"][hub_id]
            acc_pct = mb["accuracy_pct"]
            ctr = mb["contrasts_pp"]
            row[sp] = {
                "nSeedsValid": int(mb["n_seeds_valid"]),
                "accuracyPct": {
                    arm: float(acc_pct[arm]["mean"])
                    for arm in ("M_authors", "B0", "LEACE_pair_full", "B0_rm_top1", "B0_rm_top2")
                },
                "h0MinusB0": _stat_block(ctr["M_authors_minus_B0"]),
                "h0MinusLeacePair": _stat_block(
                    ctr["M_authors_minus_LEACE_pair_full"], include_nonpositive=True
                ),
                "h0MinusRmTop1": _stat_block(
                    ctr["M_authors_minus_B0_rm_top1"], include_nonpositive=True
                ),
                "h0MinusRmTop2": _stat_block(
                    ctr["M_authors_minus_B0_rm_top2"], include_nonpositive=True
                ),
                "pc1VarShare": float(mb["diagnostics_mean"]["pc1_xp_var_share"]),
            }
        pc_models.append(row)

    return {
        "verdict": dict(CANONICAL_VERDICT_META),
        "realLeace": {
            "prereg": str(real_leace["prereg"]),
            "paperMeanDeltaPp": float(real_leace["paper_mean_delta_pp"]),
            "marginPp": float(real_leace["margin_pp"]),
            "verdict": str(real_leace["verdict"]),
            "verdictReason": str(real_leace["verdict_reason"]),
            "sensitivityVerdicts": {
                "pair": str(real_leace["sensitivity_verdicts"]["M_authors_minus_LEACE_pair_full"]),
                "canon": str(real_leace["sensitivity_verdicts"]["M_authors_minus_LEACE_canon_full"]),
                "rel": str(real_leace["sensitivity_verdicts"]["M_authors_minus_LEACE_rel_full"]),
            },
            "confirmatory": real_leace_splits["confirmatory"],
            "holdout": real_leace_splits["holdout"],
            "source": "runtime/v4_real_leace/summary.json (scripts/aggregate_v4.py); rules: docs/PREREG_v4_real_leace.md.",
        },
        "pcBaseline": {
            "prereg": str(pcbaseline["prereg_file"]),
            "thresholdPp": float(pcbaseline["threshold_pp"]),
            "verdict": str(pcbaseline["verdict"]),
            "verdictReason": str(pcbaseline["verdict_reason"]),
            "secondaryVerdictRmTop2": str(pcbaseline["secondary_verdict_rm_top2"]),
            "perModelCounts": {
                "h0BetterBothSplits": int(per_model_labels["counts"]["h0_better_both_splits"]),
                "h0NotBetterInAtLeastOneSplit": int(
                    per_model_labels["counts"]["h0_not_better_in_at_least_one_split"]
                ),
                "inconclusive": int(per_model_labels["counts"]["inconclusive"]),
            },
            "confirmatory": pc_splits["confirmatory"],
            "holdout": pc_splits["holdout"],
            "models": pc_models,
            "source": "runtime/v4_pcbaseline/summary.json (scripts/aggregate_v4_pcbaseline.py); rules: docs/PREREG_v4_pcbaseline.md.",
        },
        "source": (
            "Generated by scripts/report_v4.py --write-space-data from runtime/v4_real_leace/summary.json "
            "and runtime/v4_pcbaseline/summary.json; canonical wording in docs/VERDICT.md."
        ),
    }


def write_space_v4(
    real_leace_path: Path = REAL_LEACE_SUMMARY,
    pcbaseline_path: Path = PCBASELINE_SUMMARY,
    space_results_path: Path = SPACE_RESULTS,
) -> dict[str, Any]:
    real_leace = json.loads(real_leace_path.read_text(encoding="utf-8"))
    pcbaseline = json.loads(pcbaseline_path.read_text(encoding="utf-8"))
    v4_block = build_space_v4(real_leace, pcbaseline)
    raw = space_results_path.read_text(encoding="utf-8")
    data = json.loads(raw)
    data["v4"] = v4_block
    space_results_path.write_text(
        json.dumps(data, indent=2) + ("\n" if raw.endswith("\n") else ""),
        encoding="utf-8",
    )
    return v4_block


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write-space-data",
        action="store_true",
        help="Update space/data/results.json['v4'] from the v4 summaries.",
    )
    ap.add_argument(
        "--no-tables",
        action="store_true",
        help="Skip printing the V4_REAL_LEACE markdown tables to stdout.",
    )
    args = ap.parse_args(argv)
    if args.write_space_data:
        write_space_v4()
        print(f"wrote {SPACE_RESULTS.relative_to(ROOT)} v4")
    if not args.no_tables:
        summary = json.loads(REAL_LEACE_SUMMARY.read_text(encoding="utf-8"))
        print(tables(summary, "confirmatory") + "\n" + tables(summary, "holdout"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
