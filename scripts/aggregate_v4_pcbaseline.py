#!/usr/bin/env python3
"""Aggregate v4 PC-baseline per-seed JSONs (docs/PREREG_v4_pcbaseline.md) into summary.json.

Applies the pre-registered validity filter, two-level item-bootstrap and seed-level t-CIs,
8-model and 6-model means, parity vs stored v4 runs, and mechanical decision rules.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.v2_stats import item_bootstrap_diffs, two_level_ci  # noqa: E402
from harness.v4_config import MAX_CLASS_MEAN_GAP_AFTER  # noqa: E402
from harness.v4_pcbaseline import (  # noqa: E402
    ARMS_PC,
    MODELS_PC,
    PREREG_V4_PCBASELINE_FILE,
    SEEDS_PC,
    TRANSFORMED_ARMS_PC,
)

RUNTIME_PC = ROOT / "runtime" / "v4_pcbaseline"
RUNTIME_V4 = ROOT / "runtime" / "v4_real_leace"

PHASES = ("confirmatory", "holdout")
PRIMARY_CONTRAST = "M_authors_minus_B0_rm_top1"
SECONDARY_PC_CONTRAST = "M_authors_minus_B0_rm_top2"
THRESHOLD_PP = 8.55

MAX_EXCLUDED_PER_SPLIT = 2
MIN_VALID_SEEDS_PER_SPLIT = 5

N_BOOT = 2000
N_OUTER = 5000
OUTER_SEED = 2026

SIX_MODEL_EXCLUDED = frozenset({"gpt2", "meta-llama/Llama-2-7b-hf"})
SIX_MODELS_PC = [m for m in MODELS_PC if m not in SIX_MODEL_EXCLUDED]

PARITY_ARMS = ("M_authors", "B0", "LEACE_pair_full")
LEAKAGE_KEYS = (
    "train_test_fact_overlap",
    "fit_eval_prompt_text_overlap",
    "fit_eval_row_hash_overlap",
)

CONTRAST_PAIRS: dict[str, tuple[str, str]] = {
    "M_authors_minus_B0_rm_top1": ("M_authors", "B0_rm_top1"),
    "M_authors_minus_B0_rm_top2": ("M_authors", "B0_rm_top2"),
    "M_authors_minus_B0": ("M_authors", "B0"),
    "M_authors_minus_LEACE_pair_full": ("M_authors", "LEACE_pair_full"),
    "LEACE_pair_full_minus_B0_rm_top1": ("LEACE_pair_full", "B0_rm_top1"),
    "LEACE_pair_full_minus_B0": ("LEACE_pair_full", "B0"),
    "B0_rm_top1_minus_B0": ("B0_rm_top1", "B0"),
    # Secondary contrasts for Ha variants and rm_top2 lift.
    "M_authors_minus_B0_rm_top1_Ha": ("M_authors", "B0_rm_top1_Ha"),
    "M_authors_minus_B0_rm_top2_Ha": ("M_authors", "B0_rm_top2_Ha"),
    "B0_rm_top1_Ha_minus_B0": ("B0_rm_top1_Ha", "B0"),
    "B0_rm_top2_minus_B0": ("B0_rm_top2", "B0"),
    "B0_rm_top2_Ha_minus_B0": ("B0_rm_top2_Ha", "B0"),
}

# Distinct offsets starting at 211, spaced by 200 so 1000 + seed + offset never collides
# across contrasts or seeds (0..9, 100..109) within v4_pcbaseline. Note: offset 211 on
# confirmatory seeds 0..9 (1211..1220) overlaps with v4_real_leace hold-out RNG seeds
# (offsets 107/109/113); kept fixed so stored bootstrap CIs remain reproducible.
CONTRAST_OFFSETS: dict[str, int] = {
    name: 211 + 200 * idx for idx, name in enumerate(CONTRAST_PAIRS)
}
ACC_OFFSETS: dict[str, int] = {
    arm: 50000 + 200 * idx for idx, arm in enumerate(ARMS_PC)
}


def valid_seed(row: dict[str, Any]) -> bool:
    """Pre-registered validity filter: LEACE_pair_full class_mean_gap_rel_after < 1e-3."""
    e = row.get("erasure", {}).get("LEACE_pair_full")
    if not e:
        return False
    gap = e.get("class_mean_gap_rel_after")
    if gap is None or not np.isfinite(gap):
        return False
    return float(gap) < MAX_CLASS_MEAN_GAP_AFTER


def seed_t_ci(values: Sequence[float]) -> list[float]:
    """Two-sided 95% Student-t CI with df = n - 1 over per-seed observed values."""
    arr = np.asarray(values, dtype=np.float64)
    n = arr.size
    if n < 2:
        return [float("nan"), float("nan")]
    mean = float(arr.mean())
    half = float(stats.t.ppf(0.975, df=n - 1) * arr.std(ddof=1) / np.sqrt(n))
    return [mean - half, mean + half]


def multi_model_ci(
    per_model: list[list[np.ndarray]],
    n_outer: int = N_OUTER,
    seed: int = OUTER_SEED,
) -> tuple[float, float, float]:
    """Mean over models of mean over seeds; CI from one item-bootstrap replicate per seed per model."""
    if not per_model or any(len(reps) == 0 for reps in per_model):
        return float("nan"), float("nan"), float("nan")
    est = float(np.mean([np.mean([r.mean() for r in reps]) for reps in per_model]))
    rng = np.random.default_rng(seed)
    draws = np.empty(n_outer, dtype=np.float64)
    for i in range(n_outer):
        draws[i] = np.mean([
            np.mean([r[int(rng.integers(0, r.size))] for r in reps])
            for reps in per_model
        ])
    return est, float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def apply_pc_rule(
    conf_stat: dict[str, Any] | None,
    hold_stat: dict[str, Any] | None,
    complete: bool,
    threshold: float = THRESHOLD_PP,
) -> str:
    """Apply the pre-registered decision rule on the 8-model mean of M_authors - B0_rm_top1.

    Labels:
      - 'inconclusive': not complete (any model missing in either split) or non-finite CIs.
      - 'largely_explained': BOTH splits have item-CI upper < T and seed-level-CI upper < T.
      - 'survives': BOTH splits have item-CI lower >= T and seed-level-CI lower >= T.
      - 'partially_explained': otherwise.
    """
    if not complete or conf_stat is None or hold_stat is None:
        return "inconclusive"
    for stat in (conf_stat, hold_stat):
        ci = stat.get("ci95")
        sci = stat.get("seed_ci95")
        if (
            not ci
            or len(ci) != 2
            or not sci
            or len(sci) != 2
            or not all(v is not None and np.isfinite(v) for v in (*ci, *sci))
        ):
            return "inconclusive"

    c_lo, c_hi = float(conf_stat["ci95"][0]), float(conf_stat["ci95"][1])
    cs_lo, cs_hi = float(conf_stat["seed_ci95"][0]), float(conf_stat["seed_ci95"][1])
    h_lo, h_hi = float(hold_stat["ci95"][0]), float(hold_stat["ci95"][1])
    hs_lo, hs_hi = float(hold_stat["seed_ci95"][0]), float(hold_stat["seed_ci95"][1])

    if c_hi < threshold and cs_hi < threshold and h_hi < threshold and hs_hi < threshold:
        return "largely_explained"
    if c_lo >= threshold and cs_lo >= threshold and h_lo >= threshold and hs_lo >= threshold:
        return "survives"
    return "partially_explained"


def verdict_reason_for(label: str, threshold: float = THRESHOLD_PP) -> str:
    if label == "inconclusive":
        return "at least one model missing (fewer than 5 valid seeds or >2 excluded) in confirmatory or holdout"
    if label == "largely_explained":
        return f"both splits: item-CI upper < {threshold:.2f} pp and seed-t-CI upper < {threshold:.2f} pp"
    if label == "survives":
        return f"both splits: item-CI lower >= {threshold:.2f} pp and seed-t-CI lower >= {threshold:.2f} pp"
    return f"neither largely_explained nor survives holds on both splits at T={threshold:.2f} pp"


def label_model_split(stat: dict[str, Any] | None) -> str:
    """Per-split model label from seed-level 95% t-CI: 'h0_better' if lower > 0 else 'h0_not_better'."""
    if stat is None:
        return "h0_not_better"
    sci = stat.get("seed_ci95")
    if not sci or len(sci) != 2 or sci[0] is None or not np.isfinite(sci[0]):
        return "h0_not_better"
    return "h0_better" if float(sci[0]) > 0.0 else "h0_not_better"


def label_model_both_splits(
    conf_stat: dict[str, Any] | None,
    hold_stat: dict[str, Any] | None,
    *,
    conf_missing: bool = False,
    hold_missing: bool = False,
) -> dict[str, str]:
    """Per-model labels across confirmatory and holdout splits from seed-level t-CI."""
    c_inc = conf_missing or conf_stat is None
    h_inc = hold_missing or hold_stat is None
    c_lbl = "inconclusive" if c_inc else label_model_split(conf_stat)
    h_lbl = "inconclusive" if h_inc else label_model_split(hold_stat)
    if c_inc or h_inc:
        overall = "inconclusive"
    elif c_lbl == "h0_better" and h_lbl == "h0_better":
        overall = "h0_better_both_splits"
    else:
        overall = "h0_not_better_in_at_least_one_split"
    return {
        "confirmatory": c_lbl,
        "holdout": h_lbl,
        "label": overall,
    }


def summarize_per_model_labels(
    conf_models: dict[str, dict[str, Any]],
    hold_models: dict[str, dict[str, Any]],
    contrast: str,
) -> dict[str, Any]:
    """Compute per-model split labels, combined labels, and counts for a given contrast."""
    per_model: dict[str, dict[str, str]] = {}
    for m in MODELS_PC:
        cb = conf_models[m]
        hb = hold_models[m]
        c_missing = bool(cb.get("missing", True))
        h_missing = bool(hb.get("missing", True))
        c_stat = None if c_missing else cb.get("contrasts_pp", {}).get(contrast)
        h_stat = None if h_missing else hb.get("contrasts_pp", {}).get(contrast)
        per_model[m] = label_model_both_splits(
            c_stat, h_stat, conf_missing=c_missing, hold_missing=h_missing
        )

    counts = {
        "confirmatory_h0_better": sum(1 for v in per_model.values() if v["confirmatory"] == "h0_better"),
        "confirmatory_h0_not_better": sum(1 for v in per_model.values() if v["confirmatory"] == "h0_not_better"),
        "confirmatory_inconclusive": sum(1 for v in per_model.values() if v["confirmatory"] == "inconclusive"),
        "holdout_h0_better": sum(1 for v in per_model.values() if v["holdout"] == "h0_better"),
        "holdout_h0_not_better": sum(1 for v in per_model.values() if v["holdout"] == "h0_not_better"),
        "holdout_inconclusive": sum(1 for v in per_model.values() if v["holdout"] == "inconclusive"),
        "h0_better_both_splits": sum(1 for v in per_model.values() if v["label"] == "h0_better_both_splits"),
        "h0_not_better_in_at_least_one_split": sum(
            1 for v in per_model.values() if v["label"] == "h0_not_better_in_at_least_one_split"
        ),
        "inconclusive": sum(1 for v in per_model.values() if v["label"] == "inconclusive"),
    }
    return {"contrast": contrast, "models": per_model, "counts": counts}


def _safe_mean(vals: Sequence[float | None]) -> float | None:
    clean = [float(v) for v in vals if v is not None and np.isfinite(v)]
    return float(np.mean(clean)) if clean else None


def load_phase(runtime_dir: Path, phase: str) -> dict[str, list[dict[str, Any]]]:
    """Load per-seed JSONs for ``phase``, grouped by model and sorted by seed."""
    out: dict[str, list[dict[str, Any]]] = {m: [] for m in MODELS_PC}
    phase_dir = runtime_dir / phase
    if not phase_dir.exists():
        return out
    allowed_seeds = set(SEEDS_PC[phase])
    for path in sorted(phase_dir.glob("*.json")):
        row = json.loads(path.read_text())
        model = row.get("model")
        if model in out and row.get("seed") in allowed_seeds:
            out[model].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: int(r["seed"]))
    return out


def parity_vs_v4(v4_dir: Path, phase: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare M_authors, B0, and LEACE_pair_full against stored v4 per-seed files."""
    by_arm_diffs: dict[str, list[int]] = {a: [] for a in PARITY_ARMS}
    by_arm_acc_diffs: dict[str, list[float]] = {a: [] for a in PARITY_ARMS}
    seed_max_diffs: list[int] = []
    n_compared = 0

    for row in rows:
        tag = row["model"].replace("/", "_")
        seed = int(row["seed"])
        v4_path = v4_dir / phase / f"{tag}__seed{seed}.json"
        if not v4_path.exists():
            continue
        old = json.loads(v4_path.read_text())
        n_compared += 1
        seed_diffs: list[int] = []
        for arm in PARITY_ARMS:
            acc_diff_pp = abs(float(row["accuracies"][arm]) - float(old["accuracies"][arm])) * 100.0
            by_arm_acc_diffs[arm].append(acc_diff_pp)
            c_new = row.get("correct", {}).get(arm)
            c_old = old.get("correct", {}).get(arm)
            if c_new is not None and c_old is not None and len(c_new) == len(c_old):
                item_diff = int(np.sum(np.asarray(c_new) != np.asarray(c_old)))
            else:
                item_diff = int(
                    round(abs(float(row["accuracies"][arm]) - float(old["accuracies"][arm])) * int(row["n_eval"]))
                )
            by_arm_diffs[arm].append(item_diff)
            seed_diffs.append(item_diff)
        seed_max_diffs.append(max(seed_diffs))

    return {
        "n_seeds_compared": n_compared,
        "n_seeds_exact": int(sum(1 for d in seed_max_diffs if d == 0)),
        "max_item_diff": int(max(seed_max_diffs)) if seed_max_diffs else None,
        "by_arm": {
            arm: {
                "n_seeds_exact": int(sum(1 for d in by_arm_diffs[arm] if d == 0)),
                "max_item_diff": int(max(by_arm_diffs[arm])) if by_arm_diffs[arm] else None,
                "max_acc_diff_pp": float(max(by_arm_acc_diffs[arm])) if by_arm_acc_diffs[arm] else None,
            }
            for arm in PARITY_ARMS
        },
    }


def _aggregate_model_split(
    rows: list[dict[str, Any]],
    phase: str,
    v4_dir: Path,
    *,
    n_boot: int = N_BOOT,
    n_outer: int = N_OUTER,
) -> tuple[dict[str, Any], dict[str, list[np.ndarray]], dict[str, dict[int, float]]]:
    """Aggregate one model and split.

    Returns ``(model_block, boot_reps_pp_by_contrast, per_seed_obs_pp_by_contrast)``.
    """
    ok = [r for r in rows if valid_seed(r)]
    excluded = sorted(int(r["seed"]) for r in rows if not valid_seed(r))
    missing = len(excluded) > MAX_EXCLUDED_PER_SPLIT or len(ok) < MIN_VALID_SEEDS_PER_SPLIT

    leakage_totals = {
        k: int(sum(int(r.get("leakage_audit", {}).get(k, 0)) for r in rows))
        for k in LEAKAGE_KEYS
    }

    blk: dict[str, Any] = {
        "n_seeds_run": len(rows),
        "n_seeds_valid": len(ok),
        "n_seeds_expected": len(SEEDS_PC[phase]),
        "seeds_valid": [int(r["seed"]) for r in ok],
        "excluded_seeds": excluded,
        "missing": bool(missing),
        "parity_vs_v4": parity_vs_v4(v4_dir, phase, rows),
        "leakage_audit_totals": leakage_totals,
    }

    boot_reps_pp: dict[str, list[np.ndarray]] = {}
    obs_by_seed_pp: dict[str, dict[int, float]] = {}

    if not ok:
        return blk, boot_reps_pp, obs_by_seed_pp

    # Per-arm mean accuracy (%) and item-bootstrap 95% CI over valid seeds.
    accuracy_pct: dict[str, Any] = {}
    for arm in ARMS_PC:
        per_seed = {str(r["seed"]): 100.0 * float(r["accuracies"][arm]) for r in ok}
        seed_reps = []
        for r in ok:
            ca = np.asarray(r["correct"][arm], dtype=np.int64)
            zeros = np.zeros_like(ca)
            ev = np.ones(len(ca), dtype=bool)
            seed_reps.append(item_bootstrap_diffs(ca, zeros, ev, n_boot, ACC_OFFSETS[arm] + int(r["seed"])))
        boot_mean, lo, hi = two_level_ci(seed_reps, n_outer=n_outer, seed=OUTER_SEED)
        accuracy_pct[arm] = {
            "mean": float(np.mean(list(per_seed.values()))),
            "boot_mean": 100.0 * boot_mean,
            "ci95": [100.0 * lo, 100.0 * hi],
            "per_seed": per_seed,
        }
    blk["accuracy_pct"] = accuracy_pct

    # Paired contrasts (pp): observed mean of per-seed point diffs, item-bootstrap CI, seed t-CI.
    contrasts_pp: dict[str, Any] = {}
    for cname, (a, b) in CONTRAST_PAIRS.items():
        offset = CONTRAST_OFFSETS[cname]
        obs_vals: list[float] = []
        per_seed_map: dict[str, float] = {}
        seed_map_int: dict[int, float] = {}
        seed_reps_frac: list[np.ndarray] = []
        seed_reps_pp: list[np.ndarray] = []
        for r in ok:
            seed_int = int(r["seed"])
            ca = np.asarray(r["correct"][a], dtype=np.int64)
            cb = np.asarray(r["correct"][b], dtype=np.int64)
            ev = np.ones(len(ca), dtype=bool)
            diff_pp = 100.0 * float((ca - cb).mean())
            obs_vals.append(diff_pp)
            per_seed_map[str(seed_int)] = diff_pp
            seed_map_int[seed_int] = diff_pp
            reps = item_bootstrap_diffs(ca, cb, ev, n_boot, 1000 + seed_int + offset)
            seed_reps_frac.append(reps)
            seed_reps_pp.append(reps * 100.0)
        boot_mean, lo, hi = two_level_ci(seed_reps_frac, n_outer=n_outer, seed=OUTER_SEED)
        contrasts_pp[cname] = {
            "estimate": float(np.mean(obs_vals)),
            "boot_mean": 100.0 * boot_mean,
            "ci95": [100.0 * lo, 100.0 * hi],
            "seed_ci95": seed_t_ci(obs_vals),
            "n_seeds_nonpositive": int(sum(1 for v in obs_vals if v <= 0.0)),
            "per_seed": per_seed_map,
        }
        boot_reps_pp[cname] = seed_reps_pp
        obs_by_seed_pp[cname] = seed_map_int
    blk["contrasts_pp"] = contrasts_pp

    # Erasure summary for LEACE_pair_full over valid seeds.
    ers = [r["erasure"]["LEACE_pair_full"] for r in ok]
    fit_dtypes = sorted({
        r.get("fit_dtype") or r.get("fit_dtypes", {}).get("LEACE_pair_full", "unknown")
        for r in ok
    })
    blk["erasure_pair"] = {
        "mean_class_mean_gap_rel_before": _safe_mean([e.get("class_mean_gap_rel_before") for e in ers]),
        "mean_class_mean_gap_rel_after": _safe_mean([e.get("class_mean_gap_rel_after") for e in ers]),
        "max_class_mean_gap_rel_after": float(max(float(e["class_mean_gap_rel_after"]) for e in ers)),
        "mean_rel_change_fit_rows": _safe_mean([e.get("mean_rel_change_fit_rows") for e in ers]),
        "fit_dtypes": fit_dtypes,
    }

    # Diagnostics means over valid seeds.
    dgs = [r.get("diagnostics", {}) for r in ok]
    blk["diagnostics_mean"] = {
        "abs_cos_pc1_xp_mean_dir_xp": _safe_mean([d.get("abs_cos_pc1_xp_mean_dir_xp") for d in dgs]),
        "abs_cos_pc1_xp_pc1_ha": _safe_mean([d.get("abs_cos_pc1_xp_pc1_ha") for d in dgs]),
        "pc1_xp_var_share": _safe_mean([d.get("pc1_xp_var_share") for d in dgs]),
        "pc2_xp_var_share": _safe_mean([d.get("pc2_xp_var_share") for d in dgs]),
        "pc1_ha_var_share": _safe_mean([d.get("pc1_ha_var_share") for d in dgs]),
        "pc2_ha_var_share": _safe_mean([d.get("pc2_ha_var_share") for d in dgs]),
        "rel_change_queries": {
            arm: _safe_mean([d.get("rel_change_queries", {}).get(arm) for d in dgs])
            for arm in TRANSFORMED_ARMS_PC
        },
    }

    return blk, boot_reps_pp, obs_by_seed_pp


def _subset_mean_block(
    phase: str,
    target_models: list[str],
    expected_models: list[str],
    models_blk: dict[str, dict[str, Any]],
    all_boot_reps_pp: dict[str, dict[str, list[np.ndarray]]],
    all_obs_by_seed_pp: dict[str, dict[str, dict[int, float]]],
    *,
    n_outer: int = N_OUTER,
) -> dict[str, Any] | None:
    """Compute multi-model observed means, two-level item CIs, and seed-level t-CIs."""
    if not target_models:
        return None

    acc_means = {
        arm: float(np.mean([models_blk[m]["accuracy_pct"][arm]["mean"] for m in target_models]))
        for arm in ARMS_PC
    }

    contrasts_out: dict[str, Any] = {}
    for cname in CONTRAST_PAIRS:
        obs = float(np.mean([models_blk[m]["contrasts_pp"][cname]["estimate"] for m in target_models]))
        per_model_reps = [all_boot_reps_pp[m][cname] for m in target_models]
        boot_mean, lo, hi = multi_model_ci(per_model_reps, n_outer=n_outer, seed=OUTER_SEED)

        per_seed_means = [
            float(np.mean([all_obs_by_seed_pp[m][cname][s] for m in target_models]))
            for s in SEEDS_PC[phase]
            if all(s in all_obs_by_seed_pp[m][cname] for m in target_models)
        ]
        contrasts_out[cname] = {
            "estimate": obs,
            "boot_mean": boot_mean,
            "ci95": [lo, hi],
            "seed_ci95": seed_t_ci(per_seed_means),
            "n_seeds_nonpositive": int(sum(1 for v in per_seed_means if v <= 0.0)),
            "n_common_seeds": len(per_seed_means),
            "n_models": len(target_models),
        }

    return {
        "models": list(target_models),
        "n_models": len(target_models),
        "n_models_expected": len(expected_models),
        "complete": len(target_models) == len(expected_models),
        "accuracy_pct": acc_means,
        "contrasts_pp": contrasts_out,
    }


def _aggregate_split(
    runtime_dir: Path,
    v4_dir: Path,
    phase: str,
    *,
    n_boot: int = N_BOOT,
    n_outer: int = N_OUTER,
) -> dict[str, Any]:
    raw = load_phase(runtime_dir, phase)
    models_blk: dict[str, dict[str, Any]] = {}
    all_boot_reps_pp: dict[str, dict[str, list[np.ndarray]]] = {}
    all_obs_by_seed_pp: dict[str, dict[str, dict[int, float]]] = {}
    valid_models: list[str] = []

    for m in MODELS_PC:
        blk, breps, obs_seed = _aggregate_model_split(
            raw[m], phase, v4_dir, n_boot=n_boot, n_outer=n_outer
        )
        models_blk[m] = blk
        if not blk["missing"]:
            valid_models.append(m)
            all_boot_reps_pp[m] = breps
            all_obs_by_seed_pp[m] = obs_seed

    complete = all(not models_blk[m]["missing"] for m in MODELS_PC)
    mean_8 = _subset_mean_block(
        phase, valid_models, MODELS_PC, models_blk, all_boot_reps_pp, all_obs_by_seed_pp, n_outer=n_outer
    )
    six_valid = [m for m in SIX_MODELS_PC if m in valid_models]
    mean_6 = _subset_mean_block(
        phase, six_valid, SIX_MODELS_PC, models_blk, all_boot_reps_pp, all_obs_by_seed_pp, n_outer=n_outer
    )

    leakage_totals = {
        k: int(sum(models_blk[m]["leakage_audit_totals"][k] for m in MODELS_PC))
        for k in LEAKAGE_KEYS
    }

    arch_level_t_ci95: list[float] | None = None
    frac_h0_minus_b0_removed: dict[str, float | None] | None = None
    if valid_models:
        per_model_primary = [
            float(models_blk[m]["contrasts_pp"][PRIMARY_CONTRAST]["estimate"])
            for m in valid_models
        ]
        arch_level_t_ci95 = seed_t_ci(per_model_primary)

        mean_h0_minus_b0 = float(
            np.mean([models_blk[m]["contrasts_pp"]["M_authors_minus_B0"]["estimate"] for m in valid_models])
        )
        if abs(mean_h0_minus_b0) > 1e-12:
            frac_h0_minus_b0_removed = {
                "B0_rm_top1": float(
                    np.mean([models_blk[m]["contrasts_pp"]["B0_rm_top1_minus_B0"]["estimate"] for m in valid_models])
                )
                / mean_h0_minus_b0,
                "LEACE_pair_full": float(
                    np.mean([models_blk[m]["contrasts_pp"]["LEACE_pair_full_minus_B0"]["estimate"] for m in valid_models])
                )
                / mean_h0_minus_b0,
                "B0_rm_top2": float(
                    np.mean([models_blk[m]["contrasts_pp"]["B0_rm_top2_minus_B0"]["estimate"] for m in valid_models])
                )
                / mean_h0_minus_b0,
            }
        else:
            frac_h0_minus_b0_removed = {
                "B0_rm_top1": None,
                "LEACE_pair_full": None,
                "B0_rm_top2": None,
            }

    return {
        "complete": complete,
        "n_valid_models": len(valid_models),
        "models": models_blk,
        "mean_8model": mean_8,
        "mean_6model": mean_6,
        "mean_primary_pp": mean_8["contrasts_pp"][PRIMARY_CONTRAST] if mean_8 else None,
        "mean_primary_6model_pp": mean_6["contrasts_pp"][PRIMARY_CONTRAST] if mean_6 else None,
        "mean_h0_minus_b0_pp": mean_8["contrasts_pp"]["M_authors_minus_B0"] if mean_8 else None,
        "arch_level_t_ci95": arch_level_t_ci95,
        "frac_h0_minus_b0_removed": frac_h0_minus_b0_removed,
        "leakage_audit_totals": leakage_totals,
    }


def aggregate_pcbaseline(
    runtime_dir: Path = RUNTIME_PC,
    v4_dir: Path = RUNTIME_V4,
    *,
    n_boot: int = N_BOOT,
    n_outer: int = N_OUTER,
) -> dict[str, Any]:
    """Build the full v4 PC-baseline summary dict from ``runtime_dir``."""
    conf = _aggregate_split(runtime_dir, v4_dir, "confirmatory", n_boot=n_boot, n_outer=n_outer)
    hold = _aggregate_split(runtime_dir, v4_dir, "holdout", n_boot=n_boot, n_outer=n_outer)
    complete = bool(conf["complete"] and hold["complete"])

    verdict = apply_pc_rule(conf.get("mean_primary_pp"), hold.get("mean_primary_pp"), complete)
    reason = verdict_reason_for(verdict)

    conf_top2 = conf["mean_8model"]["contrasts_pp"][SECONDARY_PC_CONTRAST] if conf.get("mean_8model") else None
    hold_top2 = hold["mean_8model"]["contrasts_pp"][SECONDARY_PC_CONTRAST] if hold.get("mean_8model") else None
    secondary_verdict_rm_top2 = apply_pc_rule(conf_top2, hold_top2, complete)

    per_model_labels = {
        PRIMARY_CONTRAST: summarize_per_model_labels(conf["models"], hold["models"], PRIMARY_CONTRAST),
        SECONDARY_PC_CONTRAST: summarize_per_model_labels(conf["models"], hold["models"], SECONDARY_PC_CONTRAST),
    }

    leakage_totals = {
        k: int(conf["leakage_audit_totals"][k] + hold["leakage_audit_totals"][k])
        for k in LEAKAGE_KEYS
    }

    return {
        "protocol": "v4_pcbaseline",
        "prereg_file": PREREG_V4_PCBASELINE_FILE,
        "primary_contrast": PRIMARY_CONTRAST,
        "threshold_pp": THRESHOLD_PP,
        "models": list(MODELS_PC),
        "six_models": list(SIX_MODELS_PC),
        "arms": list(ARMS_PC),
        "bootstrap": {"n_resamples": n_boot, "n_outer": n_outer, "outer_seed": OUTER_SEED},
        "contrast_offsets": CONTRAST_OFFSETS,
        "complete": complete,
        "verdict": verdict,
        "verdict_reason": reason,
        "secondary_verdict_rm_top2": secondary_verdict_rm_top2,
        "secondary_verdict_rm_top2_note": (
            "descriptive_only: the pre-registration assigns no label to this contrast; "
            "the label is the same function applied for convenience"
        ),
        "per_model_labels": per_model_labels,
        "leakage_audit_totals": leakage_totals,
        "confirmatory": conf,
        "holdout": hold,
    }


def _fmt_stat(stat: dict[str, Any] | None) -> str:
    if not stat:
        return "n/a"
    est = stat["estimate"]
    lo, hi = stat["ci95"]
    slo, shi = stat["seed_ci95"]
    return f"{est:+.2f} item[{lo:+.2f},{hi:+.2f}] seed[{slo:+.2f},{shi:+.2f}]"


def format_text_summary(summary: dict[str, Any]) -> str:
    """Compact human-readable summary of verdict, 8/6-model means, per-model labels, and leakage."""
    lines = [
        "=== v4 PC-baseline summary ===",
        f"Verdict ({summary['primary_contrast']}, T={summary['threshold_pp']:.2f} pp): "
        f"{summary['verdict']} (complete={summary['complete']})",
        f"Reason: {summary['verdict_reason']}",
        f"Secondary ({SECONDARY_PC_CONTRAST}): {summary['secondary_verdict_rm_top2']} "
        f"({summary.get('secondary_verdict_rm_top2_note', 'descriptive_only')})",
        f"Leakage audit totals: {json.dumps(summary['leakage_audit_totals'])}",
    ]
    for phase in PHASES:
        blk = summary[phase]
        lines.append(f"\n[{phase}] complete={blk['complete']} valid_models={blk['n_valid_models']}/8")
        m8 = blk.get("mean_8model")
        m6 = blk.get("mean_6model")
        if m8:
            c8 = m8["contrasts_pp"]
            lines.append(f"  8-model ({m8['n_models']}/8) H0-B0     : {_fmt_stat(c8['M_authors_minus_B0'])}")
            lines.append(f"  8-model ({m8['n_models']}/8) H0-rm_top1: {_fmt_stat(c8[PRIMARY_CONTRAST])}")
            aci = blk.get("arch_level_t_ci95")
            if aci and len(aci) == 2:
                lines.append(
                    f"  8-model ({m8['n_models']}/8) arch-t-CI (df={m8['n_models'] - 1}): "
                    f"[{aci[0]:+.2f},{aci[1]:+.2f}]"
                )
            frac = blk.get("frac_h0_minus_b0_removed")
            if frac:
                f_rm1 = frac.get("B0_rm_top1")
                f_leace = frac.get("LEACE_pair_full")
                if f_rm1 is not None and f_leace is not None:
                    lines.append(
                        f"  8-model frac(H0-B0) removed: rm_top1={100.0 * f_rm1:.1f}% ({f_rm1:.3f}), "
                        f"LEACE_pair_full={100.0 * f_leace:.1f}% ({f_leace:.3f})"
                    )
            lines.append(f"  8-model ({m8['n_models']}/8) H0-rm_top2: {_fmt_stat(c8[SECONDARY_PC_CONTRAST])}")
            lines.append(f"  8-model ({m8['n_models']}/8) H0-LEACE  : {_fmt_stat(c8['M_authors_minus_LEACE_pair_full'])}")
        if m6:
            c6 = m6["contrasts_pp"]
            lines.append(f"  6-model ({m6['n_models']}/6) H0-rm_top1: {_fmt_stat(c6[PRIMARY_CONTRAST])}")
        for m in summary["models"]:
            mb = blk["models"][m]
            if mb.get("n_seeds_valid", 0) == 0:
                lines.append(f"  {m:28s}: 0/{mb['n_seeds_run']} valid (missing={mb['missing']})")
                continue
            p = mb["contrasts_pp"][PRIMARY_CONTRAST]
            p2 = mb["contrasts_pp"][SECONDARY_PC_CONTRAST]
            a = mb["accuracy_pct"]
            lines.append(
                f"  {m:28s}: valid={mb['n_seeds_valid']}/{mb['n_seeds_run']} "
                f"H0={a['M_authors']['mean']:.1f} B0={a['B0']['mean']:.1f} "
                f"LEACE={a['LEACE_pair_full']['mean']:.1f} rm1={a['B0_rm_top1']['mean']:.1f} "
                f"rm2={a['B0_rm_top2']['mean']:.1f} | "
                f"H0-rm1={_fmt_stat(p)} (<=0:{p['n_seeds_nonpositive']}) | "
                f"H0-rm2={p2['estimate']:+.2f}"
            )
    for cname in (PRIMARY_CONTRAST, SECONDARY_PC_CONTRAST):
        lbl = summary["per_model_labels"][cname]
        lines.append(f"\nPer-model labels ({cname}): {json.dumps(lbl['counts'])}")
    return "\n".join(lines)


def main() -> None:
    summary = aggregate_pcbaseline(RUNTIME_PC, RUNTIME_V4)
    RUNTIME_PC.mkdir(parents=True, exist_ok=True)
    out_path = RUNTIME_PC / "summary.json"
    out_path.write_text(json.dumps(summary, indent=1))
    print(format_text_summary(summary))
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
