#!/usr/bin/env python3
"""Aggregate v4 control per-seed JSONs (docs/PREREG_v4_controls.md) into summary.json.

Computes per-arm accuracies, paired item-bootstrap contrasts, erasure/edit/held-out diagnostics,
parity against stored v4 runs, and mechanical prereg readings R1-R7. Produces no overall verdict.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.v2_stats import item_bootstrap_diffs, two_level_ci  # noqa: E402
from harness.v4_controls import (  # noqa: E402
    ARMS_CONTROLS,
    LEACE_ARMS,
    MODELS_CONTROLS,
    NO_CONCEPT_ARMS,
    PREREG_V4_CONTROLS_FILE,
    SEEDS_CONTROLS,
)

RUNTIME_CONTROLS = ROOT / "runtime" / "v4_controls"
RUNTIME_V4 = ROOT / "runtime" / "v4_real_leace"

N_BOOT = 2000
N_OUTER = 5000
OUTER_SEED = 2026
PARITY_ARMS = ("M_authors", "B0", "LEACE_pair_full")
HELDOUT_ERASERS = ("LEACE_pair_full", "LEACE_para_only", "LEACE_canon_full")
PAPER_TABLE6_GPT2 = {"Full": 85.3, "H0_sheaf_20d": 95.7, "LEACE_preserved": 85.0}


def _build_contrast_spec() -> tuple[dict[str, tuple[str, str]], dict[str, int]]:
    """Fixed, ordered contrasts and disjoint RNG offsets (spaced by 1000 across all seeds)."""
    pairs: dict[str, tuple[str, str]] = {}
    for arm in ARMS_CONTROLS:
        if arm != "B0":
            pairs[f"{arm}_minus_B0"] = (arm, "B0")
    for arm in ARMS_CONTROLS:
        if arm != "LEACE_pair_full":
            pairs[f"{arm}_minus_LEACE_pair_full"] = (arm, "LEACE_pair_full")
    for arm in ARMS_CONTROLS:
        if arm != "M_authors":
            pairs[f"M_authors_minus_{arm}"] = ("M_authors", arm)
    pairs["LEACE_para_only_minus_LEACE_canon_full"] = ("LEACE_para_only", "LEACE_canon_full")
    offsets = {name: 10000 + 1000 * idx for idx, name in enumerate(pairs)}
    return pairs, offsets


CONTRAST_PAIRS, CONTRAST_OFFSETS = _build_contrast_spec()
ACC_OFFSETS = {arm: 100000 + 1000 * idx for idx, arm in enumerate(ARMS_CONTROLS)}


def _safe_mean(vals: list[float | None]) -> float | None:
    clean = [float(v) for v in vals if v is not None and np.isfinite(v)]
    return float(np.mean(clean)) if clean else None


def load_phase(runtime_dir: Path, phase: str) -> dict[str, list[dict[str, Any]]]:
    """Load per-seed control JSONs for ``phase``, grouped by model and sorted by seed."""
    out: dict[str, list[dict[str, Any]]] = {m: [] for m in MODELS_CONTROLS}
    phase_dir = runtime_dir / phase
    if not phase_dir.exists():
        return out
    allowed_seeds = set(SEEDS_CONTROLS[phase])
    for path in sorted(phase_dir.glob("*.json")):
        row = json.loads(path.read_text())
        model = row.get("model")
        if model in out and row.get("seed") in allowed_seeds:
            out[model].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: int(r["seed"]))
    return out


def load_templated(runtime_dir: Path) -> dict[str, dict[str, Any]]:
    """Load optional Table-6 templated JSONs from ``<runtime_dir>/templated/*.json``."""
    out: dict[str, dict[str, Any]] = {}
    tpl_dir = runtime_dir / "templated"
    if not tpl_dir.exists():
        return out
    for model in MODELS_CONTROLS:
        tag = model.replace("/", "_")
        direct = tpl_dir / f"{tag}.json"
        if direct.exists():
            out[model] = json.loads(direct.read_text())
            continue
        matches = sorted(tpl_dir.glob(f"{tag}_*.json"), key=lambda p: p.stat().st_mtime)
        if matches:
            out[model] = json.loads(matches[-1].read_text())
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
                item_diff = int(round(abs(float(row["accuracies"][arm]) - float(old["accuracies"][arm])) * int(row["n_eval"])))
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
) -> dict[str, Any]:
    """Aggregate all metrics, contrasts, diagnostics, and parity for one model and split."""
    expected_n = len(SEEDS_CONTROLS[phase])
    blk: dict[str, Any] = {
        "n_seeds_run": len(rows),
        "n_seeds_expected": expected_n,
        "seeds": [int(r["seed"]) for r in rows],
        "complete": len(rows) == expected_n,
        "parity_vs_v4": parity_vs_v4(v4_dir, phase, rows),
    }
    if not rows:
        return blk

    # Per-arm accuracies (%) with two-level item-bootstrap 95% CIs.
    accuracy_pct: dict[str, Any] = {}
    for arm in ARMS_CONTROLS:
        per_seed = {str(r["seed"]): 100.0 * float(r["accuracies"][arm]) for r in rows}
        seed_reps = []
        for r in rows:
            ca = np.asarray(r["correct"][arm], dtype=np.int64)
            zeros = np.zeros_like(ca)
            ev = np.ones(len(ca), dtype=bool)
            seed_reps.append(item_bootstrap_diffs(ca, zeros, ev, N_BOOT, ACC_OFFSETS[arm] + int(r["seed"])))
        boot_mean, lo, hi = two_level_ci(seed_reps, n_outer=N_OUTER, seed=OUTER_SEED)
        accuracy_pct[arm] = {
            "mean": float(np.mean(list(per_seed.values()))),
            "boot_mean": 100.0 * boot_mean,
            "ci95": [100.0 * lo, 100.0 * hi],
            "per_seed": per_seed,
        }
    blk["accuracy_pct"] = accuracy_pct

    # Paired contrasts (pp) with item-bootstrap 95% CIs via two_level_ci.
    contrasts_pp: dict[str, Any] = {}
    for cname, (a, b) in CONTRAST_PAIRS.items():
        offset = CONTRAST_OFFSETS[cname]
        per_seed_vals: list[float] = []
        per_seed_map: dict[str, float] = {}
        seed_reps = []
        for r in rows:
            ca = np.asarray(r["correct"][a], dtype=np.int64)
            cb = np.asarray(r["correct"][b], dtype=np.int64)
            ev = np.ones(len(ca), dtype=bool)
            diff_pp = 100.0 * float((ca - cb).mean())
            per_seed_vals.append(diff_pp)
            per_seed_map[str(r["seed"])] = diff_pp
            seed_reps.append(item_bootstrap_diffs(ca, cb, ev, N_BOOT, 1000 + int(r["seed"]) + offset))
        boot_mean, lo, hi = two_level_ci(seed_reps, n_outer=N_OUTER, seed=OUTER_SEED)
        contrasts_pp[cname] = {
            "estimate_pp": float(np.mean(per_seed_vals)),
            "boot_mean_pp": 100.0 * boot_mean,
            "ci95_pp": [100.0 * lo, 100.0 * hi],
            "per_seed_pp": per_seed_map,
        }
    blk["contrasts_pp"] = contrasts_pp

    # Erasure diagnostics (mean/max over seeds).
    erasure_summary: dict[str, Any] = {}
    for arm in LEACE_ARMS:
        ers = [r["erasure"][arm] for r in rows if arm in r.get("erasure", {})]
        if not ers:
            continue
        erasure_summary[arm] = {
            "mean_class_mean_gap_rel_before": _safe_mean([e.get("class_mean_gap_rel_before") for e in ers]),
            "mean_class_mean_gap_rel_after": _safe_mean([e.get("class_mean_gap_rel_after") for e in ers]),
            "max_class_mean_gap_rel_after": float(max(e["class_mean_gap_rel_after"] for e in ers)),
            "mean_cross_cov_max_before": _safe_mean([e.get("cross_cov_max_before") for e in ers]),
            "mean_cross_cov_max_after": _safe_mean([e.get("cross_cov_max_after") for e in ers]),
            "mean_rel_change_fit_rows": _safe_mean([e.get("mean_rel_change_fit_rows") for e in ers]),
            "fit_dtypes": sorted({r.get("fit_dtypes", {}).get(arm, "unknown") for r in rows}),
        }
    blk["erasure_summary"] = erasure_summary

    # Edit direction diagnostics (mean over seeds).
    edit_keys = ("rel_change_mean", "sv1", "sv2", "sv2_over_sv1", "abs_cos_mean_dir", "abs_cos_pc1")
    edit_summary: dict[str, Any] = {}
    for arm in ARMS_CONTROLS:
        eds = [r["edit_diag"][arm] for r in rows if arm in r.get("edit_diag", {})]
        if not eds:
            continue
        edit_summary[arm] = {k: _safe_mean([d.get(k) for d in eds]) for k in edit_keys}
    blk["edit_summary"] = edit_summary

    # Agreement with B0 (mean over seeds).
    blk["agree_with_B0_mean"] = {
        arm: _safe_mean([r.get("agree_with_B0", {}).get(arm) for r in rows])
        for arm in ARMS_CONTROLS
    }

    # Held-out erasure summary (mean over seeds).
    ho_summary: dict[str, Any] = {}
    for arm in HELDOUT_ERASERS:
        hos = [r["heldout_erasure"][arm] for r in rows if arm in r.get("heldout_erasure", {})]
        if not hos:
            continue
        gap_before = _safe_mean([h.get("class_mean_gap_before") for h in hos])
        gap_after = _safe_mean([h.get("class_mean_gap_after") for h in hos])
        seed_ratios = [
            float(h["class_mean_gap_after"]) / float(h["class_mean_gap_before"])
            for h in hos
            if h.get("class_mean_gap_before") is not None
            and h.get("class_mean_gap_after") is not None
            and float(h["class_mean_gap_before"]) > 0.0
        ]
        ho_summary[arm] = {
            "class_mean_gap_before": gap_before,
            "class_mean_gap_after": gap_after,
            "gap_ratio": (
                float(gap_after / gap_before)
                if gap_before is not None and gap_after is not None and gap_before > 0.0
                else None
            ),
            "per_seed_gap_ratio_mean": _safe_mean(seed_ratios),
            "cv_auc_before": _safe_mean([h.get("cv_auc_before") for h in hos]),
            "cv_auc_after": _safe_mean([h.get("cv_auc_after") for h in hos]),
            "n_rows_mean": _safe_mean([h.get("n_rows") for h in hos]),
            "n_pos_mean": _safe_mean([h.get("n_pos") for h in hos]),
        }
    blk["heldout_erasure_summary"] = ho_summary

    # Leakage audit summary (max over seeds; all should be 0).
    blk["leakage_audit_max"] = {
        key: int(max(r["leakage_audit"][key] for r in rows))
        for key in ("train_test_fact_overlap", "fit_eval_prompt_text_overlap", "fit_eval_row_hash_overlap")
    }
    blk["n_pair_rows_mean"] = _safe_mean([r.get("n_pair_rows") for r in rows])
    return blk


def _r1_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    contrasts = blk["contrasts_pp"]
    lift_pp = contrasts["LEACE_pair_full_minus_B0"]["estimate_pp"]
    diffs = {a: contrasts[f"{a}_minus_LEACE_pair_full"]["estimate_pp"] for a in NO_CONCEPT_ARMS}
    best_arm = max(NO_CONCEPT_ARMS, key=lambda a: diffs[a])
    best_diff = diffs[best_arm]
    if best_diff >= -1.0:
        label = "not_concept_specific"
    elif best_diff < -5.0:
        label = "concept_specific"
    else:
        label = "inconclusive"
    return {
        "label": label,
        "L_pp": lift_pp,
        "best_no_concept_arm": best_arm,
        "best_diff_vs_pair_pp": best_diff,
        "no_concept_minus_pair_pp": diffs,
    }


def _r2_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    c = blk["contrasts_pp"]["LEACE_pair_orth_minus_LEACE_pair_full"]
    diff = c["estimate_pp"]
    if abs(diff) <= 2.0:
        label = "oblique_not_driver"
    elif diff < -5.0:
        label = "oblique_drives_lift"
    else:
        label = "inconclusive"
    return {"label": label, "orth_minus_pair_pp": diff, "ci95_pp": c["ci95_pp"]}


def _r3_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    c = blk["contrasts_pp"]["LEACE_pair_noaffine_minus_LEACE_pair_full"]
    diff = c["estimate_pp"]
    if abs(diff) <= 2.0:
        label = "origin_shift_not_driver"
    elif diff < -5.0:
        label = "origin_shift_drives_lift"
    else:
        label = "inconclusive"
    return {"label": label, "noaffine_minus_pair_pp": diff, "ci95_pp": c["ci95_pp"]}


def _r4_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    c_pair = blk["contrasts_pp"]["LEACE_para_only_minus_LEACE_pair_full"]
    c_canon = blk["contrasts_pp"]["LEACE_para_only_minus_LEACE_canon_full"]
    d_pair = c_pair["estimate_pp"]
    d_canon = c_canon["estimate_pp"]
    within_pair = abs(d_pair) <= 2.0
    within_canon = abs(d_canon) <= 2.0
    if within_pair and not within_canon:
        label = "overlap_quirk_not_driver"
    elif within_canon and not within_pair:
        label = "depends_on_overlap_quirk"
    elif within_pair and within_canon:
        label = "within_2pp_of_both"
    else:
        label = "inconclusive"
    edit = blk.get("edit_summary", {})
    return {
        "label": label,
        "para_only_minus_pair_pp": d_pair,
        "para_only_minus_pair_ci95_pp": c_pair["ci95_pp"],
        "para_only_minus_canon_pp": d_canon,
        "para_only_minus_canon_ci95_pp": c_canon["ci95_pp"],
        "concept_edit_diag": {
            arm: edit.get(arm)
            for arm in ("LEACE_pair_full", "LEACE_para_only", "LEACE_canon_full")
        },
    }


def _r5_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    c = blk["contrasts_pp"]["LEACE_pair_authors_n200_minus_LEACE_pair_full"]
    return {
        "label": "report_only",
        "authors_n200_minus_pair_pp": c["estimate_pp"],
        "ci95_pp": c["ci95_pp"],
        "per_seed_pp": c["per_seed_pp"],
        "n_pair_rows_mean": blk.get("n_pair_rows_mean"),
        "n200_fit_dtypes": blk.get("erasure_summary", {}).get("LEACE_pair_authors_n200", {}).get("fit_dtypes"),
    }


def _r7_split(blk: dict[str, Any]) -> dict[str, Any] | None:
    if blk.get("n_seeds_run", 0) == 0:
        return None
    ho = blk.get("heldout_erasure_summary", {})
    out: dict[str, Any] = {}
    for arm in HELDOUT_ERASERS:
        h = ho.get(arm)
        if not h or h.get("gap_ratio") is None:
            out[arm] = {"label": "missing"}
            continue
        ratio = float(h["gap_ratio"])
        label = "generalises_gap_ratio_le_20pct" if ratio <= 0.20 else "does_not_generalise_gap_ratio_gt_20pct"
        out[arm] = {
            "label": label,
            "gap_ratio": ratio,
            "class_mean_gap_before": h["class_mean_gap_before"],
            "class_mean_gap_after": h["class_mean_gap_after"],
            "cv_auc_before": h["cv_auc_before"],
            "cv_auc_after": h["cv_auc_after"],
        }
    return out


def _combine_same_label(conf: dict[str, Any] | None, hold: dict[str, Any] | None) -> str:
    if conf is None or hold is None:
        return "incomplete"
    if conf["label"] == hold["label"]:
        return conf["label"]
    return "inconclusive"


def evaluate_readings(
    model: str,
    conf_blk: dict[str, Any],
    hold_blk: dict[str, Any],
    templated_row: dict[str, Any] | None,
) -> dict[str, Any]:
    """Evaluate prereg readings R1-R7 mechanically for one model."""
    # R1: Concept-specific or generic?
    r1_c, r1_h = _r1_split(conf_blk), _r1_split(hold_blk)
    if r1_c is None or r1_h is None:
        r1_both = "incomplete"
        arms_both: list[str] = []
    else:
        arms_both = [
            a
            for a in NO_CONCEPT_ARMS
            if r1_c["no_concept_minus_pair_pp"][a] >= -1.0 and r1_h["no_concept_minus_pair_pp"][a] >= -1.0
        ]
        if arms_both:
            r1_both = "not_concept_specific"
        elif r1_c["best_diff_vs_pair_pp"] < -5.0 and r1_h["best_diff_vs_pair_pp"] < -5.0:
            r1_both = "concept_specific"
        else:
            r1_both = "inconclusive"
    r1 = {
        "both_splits": r1_both,
        "arms_within_1pp_both_splits": arms_both,
        "confirmatory": r1_c,
        "holdout": r1_h,
    }

    # R2: Oblique vs orthogonal.
    r2_c, r2_h = _r2_split(conf_blk), _r2_split(hold_blk)
    r2 = {"both_splits": _combine_same_label(r2_c, r2_h), "confirmatory": r2_c, "holdout": r2_h}

    # R3: Origin shift.
    r3_c, r3_h = _r3_split(conf_blk), _r3_split(hold_blk)
    r3 = {"both_splits": _combine_same_label(r3_c, r3_h), "confirmatory": r3_c, "holdout": r3_h}

    # R4: Why the gap depends on the concept.
    r4_c, r4_h = _r4_split(conf_blk), _r4_split(hold_blk)
    r4 = {"both_splits": _combine_same_label(r4_c, r4_h), "confirmatory": r4_c, "holdout": r4_h}

    # R5: Fit size (report only).
    r5 = {"label": "report_only", "confirmatory": _r5_split(conf_blk), "holdout": _r5_split(hold_blk)}

    # R6: Table 6 templated run.
    if templated_row is None:
        r6: dict[str, Any] = {"label": "not_run"}
        if model == "gpt2":
            r6["paper_reference_pct"] = PAPER_TABLE6_GPT2
    else:
        easy = templated_row.get("easy_lookup", {})
        hard = templated_row.get("hard_lookup", {})
        keys = ("Full", "H0_sheaf_20d", "LEACE_preserved")
        easy_pct = {k: 100.0 * float(easy[k]) for k in keys if k in easy}
        hard_pct = {k: 100.0 * float(hard[k]) for k in keys if k in hard}
        easy_diff = (
            easy_pct["LEACE_preserved"] - easy_pct["Full"]
            if "LEACE_preserved" in easy_pct and "Full" in easy_pct
            else None
        )
        hard_diff = (
            hard_pct["LEACE_preserved"] - hard_pct["Full"]
            if "LEACE_preserved" in hard_pct and "Full" in hard_pct
            else None
        )
        easy_within_3 = easy_diff is not None and abs(easy_diff) <= 3.0
        hard_within_3 = hard_diff is not None and abs(hard_diff) <= 3.0
        if model == "gpt2":
            if easy_within_3 and hard_within_3:
                r6_label = "reproduced_within_3pp_both"
            elif hard_within_3:
                r6_label = "reproduced_within_3pp_hard_only"
            elif easy_within_3:
                r6_label = "reproduced_within_3pp_easy_only"
            else:
                r6_label = "not_reproduced_within_3pp"
        else:
            r6_label = "report_only_not_in_paper_table6"
        r6 = {
            "label": r6_label,
            "easy_lookup_pct": easy_pct,
            "hard_lookup_pct": hard_pct,
            "easy_leace_minus_full_pp": easy_diff,
            "hard_leace_minus_full_pp": hard_diff,
            "easy_within_3pp_of_full": easy_within_3,
            "hard_within_3pp_of_full": hard_within_3,
            "counterfact_lift_pp": {
                "confirmatory": r1_c["L_pp"] if r1_c else None,
                "holdout": r1_h["L_pp"] if r1_h else None,
            },
        }
        if model == "gpt2":
            r6["paper_reference_pct"] = PAPER_TABLE6_GPT2

    # R7: Held-out erasure generalisation (20% gap-ratio threshold).
    r7_c, r7_h = _r7_split(conf_blk), _r7_split(hold_blk)
    r7_both: dict[str, str] = {}
    for arm in HELDOUT_ERASERS:
        lc = r7_c[arm]["label"] if r7_c and arm in r7_c else "missing"
        lh = r7_h[arm]["label"] if r7_h and arm in r7_h else "missing"
        if lc == "missing" or lh == "missing":
            r7_both[arm] = "incomplete"
        elif lc == lh == "generalises_gap_ratio_le_20pct":
            r7_both[arm] = "generalises_both_splits"
        elif lc == lh == "does_not_generalise_gap_ratio_gt_20pct":
            r7_both[arm] = "does_not_generalise_both_splits"
        else:
            r7_both[arm] = "mixed_across_splits"
    r7 = {"both_splits": r7_both, "confirmatory": r7_c, "holdout": r7_h}

    return {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6, "R7": r7}


def aggregate_controls(
    runtime_dir: Path = RUNTIME_CONTROLS,
    v4_dir: Path = RUNTIME_V4,
) -> dict[str, Any]:
    """Build the full v4 controls summary dict from ``runtime_dir``."""
    conf_raw = load_phase(runtime_dir, "confirmatory")
    hold_raw = load_phase(runtime_dir, "holdout")
    templated = load_templated(runtime_dir)

    conf_models = {m: _aggregate_model_split(conf_raw[m], "confirmatory", v4_dir) for m in MODELS_CONTROLS}
    hold_models = {m: _aggregate_model_split(hold_raw[m], "holdout", v4_dir) for m in MODELS_CONTROLS}
    readings = {
        m: evaluate_readings(m, conf_models[m], hold_models[m], templated.get(m))
        for m in MODELS_CONTROLS
    }

    return {
        "protocol": "v4_controls",
        "prereg_file": PREREG_V4_CONTROLS_FILE,
        "models": list(MODELS_CONTROLS),
        "arms": list(ARMS_CONTROLS),
        "bootstrap": {"n_resamples": N_BOOT, "n_outer": N_OUTER, "outer_seed": OUTER_SEED},
        "contrast_offsets": CONTRAST_OFFSETS,
        "confirmatory": {"models": conf_models},
        "holdout": {"models": hold_models},
        "templated": templated,
        "readings": readings,
    }


def format_text_summary(summary: dict[str, Any]) -> str:
    """Compact human-readable summary of accuracies, key contrasts, parity, and readings R1-R7."""
    lines: list[str] = ["=== v4 controls summary ==="]
    for model in summary["models"]:
        lines.append(f"\nModel: {model}")
        for phase in ("confirmatory", "holdout"):
            blk = summary[phase]["models"][model]
            n_run = blk["n_seeds_run"]
            n_exp = blk["n_seeds_expected"]
            par = blk["parity_vs_v4"]
            lines.append(
                f"  [{phase}] seeds={n_run}/{n_exp} "
                f"parity_vs_v4: exact={par['n_seeds_exact']}/{par['n_seeds_compared']} "
                f"max_item_diff={par['max_item_diff']}"
            )
            if n_run == 0:
                continue
            accs = blk["accuracy_pct"]
            acc_str = " ".join(f"{a}={accs[a]['mean']:.2f}" for a in ARMS_CONTROLS)
            lines.append(f"    acc(%): {acc_str}")
            c = blk["contrasts_pp"]
            key_c = (
                "LEACE_pair_full_minus_B0",
                "M_authors_minus_LEACE_pair_full",
                "LEACE_pair_orth_minus_LEACE_pair_full",
                "LEACE_pair_noaffine_minus_LEACE_pair_full",
                "B0_centered_minus_LEACE_pair_full",
                "B0_rm_top1_minus_LEACE_pair_full",
                "B0_rm_mean_dir_minus_LEACE_pair_full",
                "LEACE_para_only_minus_LEACE_pair_full",
                "LEACE_pair_authors_n200_minus_LEACE_pair_full",
            )
            c_str = " | ".join(f"{k}={c[k]['estimate_pp']:+.2f} [{c[k]['ci95_pp'][0]:+.2f},{c[k]['ci95_pp'][1]:+.2f}]" for k in key_c)
            lines.append(f"    contrasts(pp): {c_str}")
        rd = summary["readings"][model]
        lines.append(
            f"  [readings] R1={rd['R1']['both_splits']} R2={rd['R2']['both_splits']} "
            f"R3={rd['R3']['both_splits']} R4={rd['R4']['both_splits']} "
            f"R6={rd['R6']['label']} R7={rd['R7']['both_splits']}"
        )
    return "\n".join(lines)


def main() -> None:
    summary = aggregate_controls(RUNTIME_CONTROLS, RUNTIME_V4)
    RUNTIME_CONTROLS.mkdir(parents=True, exist_ok=True)
    out_path = RUNTIME_CONTROLS / "summary.json"
    out_path.write_text(json.dumps(summary, indent=1))
    print(format_text_summary(summary))
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
