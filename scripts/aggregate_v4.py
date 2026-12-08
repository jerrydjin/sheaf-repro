#!/usr/bin/env python3
"""Aggregate v4 per-seed JSONs (docs/PREREG_v4_real_leace.md) into runtime/v4_real_leace/summary.json.

Applies the pre-registered validity check and decision rule mechanically. Nothing here is tuned on results.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.v2_stats import two_level_ci  # noqa: E402
from harness.v4_config import (  # noqa: E402
    ARMS_V4,
    BOOT_OFFSETS_V4,
    MARGIN_PP,
    MAX_CLASS_MEAN_GAP_AFTER,
    MODELS_V4,
    PAPER_DELTA,
    PAPER_MEAN_DELTA_PP,
    PRIMARY,
    PROBE_LOGLOSS_TOL,
    SEEDS,
)

RUNTIME = ROOT / "runtime" / "v4_real_leace"
MAX_EXCLUDED_PER_SPLIT = 2


def valid(row: dict) -> bool:
    e = row["erasure"]["pair"]
    return (e["class_mean_gap_rel_after"] < MAX_CLASS_MEAN_GAP_AFTER
            and e["probe_train_logloss_after"] >= e["probe_const_logloss"] - PROBE_LOGLOSS_TOL)


def load(phase: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {m: [] for m in MODELS_V4}
    for p in sorted((RUNTIME / phase).glob("*.json")):
        r = json.loads(p.read_text())
        if r["model"] in out and r["seed"] in SEEDS[phase]:
            out[r["model"]].append(r)
    for rows in out.values():
        rows.sort(key=lambda r: r["seed"])
    return out


def parity(phase: str, rows: list[dict]) -> dict:
    """Item-count differences of M_authors and B0 against the stored v2/v3/v3b file for the same seed."""
    diffs, n = [], 0
    for r in rows:
        tag = r["model"].replace("/", "_")
        for d in ("v3_table2", "v3b_gated", "v2"):
            p = ROOT / "runtime" / d / phase / f"{tag}__seed{r['seed']}.json"
            if p.exists():
                old = json.loads(p.read_text())["accuracies"]
                diffs.append(max(round(abs(r["accuracies"][a] - old[a]) * r["n_eval"]) for a in ("M_authors", "B0")))
                n += 1
                break
    return {"n_seeds_compared": n, "max_item_diff": max(diffs) if diffs else None,
            "n_seeds_exact": sum(1 for x in diffs if x == 0)}


def seed_t_ci(values: Sequence[float]) -> list[float]:
    """Two-sided 95% Student-t CI with df = n - 1 over per-seed observed values."""
    arr = np.asarray(values, dtype=np.float64)
    n = arr.size
    if n < 2:
        return [float("nan"), float("nan")]
    mean = float(arr.mean())
    half = float(stats.t.ppf(0.975, df=n - 1) * arr.std(ddof=1) / np.sqrt(n))
    return [mean - half, mean + half]


def eight_model_ci(per_model: list[list[np.ndarray]], n_outer: int = 5000, seed: int = 2026):
    """Mean over models of mean over seeds; CI from one item-bootstrap replicate per seed per model."""
    est = float(np.mean([np.mean([r.mean() for r in reps]) for reps in per_model]))
    rng = np.random.default_rng(seed)
    draws = np.empty(n_outer)
    for i in range(n_outer):
        draws[i] = np.mean([np.mean([r[int(rng.integers(0, r.size))] for r in reps]) for reps in per_model])
    return est, float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def _eight_model_stat(
    phase: str,
    contrast: str,
    valid_models: list[str],
    data: dict[str, list[dict]],
    models: dict[str, dict],
) -> dict:
    reps = [
        [np.array(r["contrasts"][contrast]["boot_reps"]) * 100.0 for r in data[m] if valid(r)]
        for m in valid_models
    ]
    boot_mean, lo, hi = eight_model_ci(reps)
    obs = float(np.mean([models[m]["contrasts_pp"][contrast]["estimate"] for m in valid_models]))
    by_model_seed = {
        m: {r["seed"]: 100.0 * float(r["contrasts"][contrast]["point"]) for r in data[m] if valid(r)}
        for m in valid_models
    }
    per_seed_means = [
        float(np.mean([by_model_seed[m][s] for m in valid_models]))
        for s in SEEDS[phase]
        if all(s in by_model_seed[m] for m in valid_models)
    ]
    return {
        "estimate": obs,
        "boot_mean": boot_mean,
        "ci95": [lo, hi],
        "seed_ci95": seed_t_ci(per_seed_means),
    }


def apply_rule(complete: bool, conf_stat: dict | None, hold_stat: dict | None) -> tuple[str, str]:
    """Apply the pre-registered mechanical fails/supported/inconclusive rule on both splits."""
    if not complete or conf_stat is None or hold_stat is None:
        return "inconclusive", "not all 8 models present with enough valid seeds in both splits"
    thr = PAPER_MEAN_DELTA_PP - MARGIN_PP
    conf_fails = conf_stat["ci95"][1] < PAPER_MEAN_DELTA_PP and conf_stat["estimate"] <= thr
    hold_fails = hold_stat["ci95"][1] < PAPER_MEAN_DELTA_PP and hold_stat["estimate"] <= thr
    conf_supp = conf_stat["ci95"][0] >= thr
    hold_supp = hold_stat["ci95"][0] >= thr
    if conf_fails and hold_fails:
        return "fails", "both splits: CI upper < 17.1 and point <= 12.1"
    if conf_supp and hold_supp:
        return "supported", "both splits: CI lower >= 12.1"
    return "inconclusive", "neither the fails nor the supported condition holds on both splits"


def split_block(phase: str) -> dict:
    data = load(phase)
    models, excluded, valid_models = {}, {}, []
    for m in MODELS_V4:
        rows = data[m]
        ok = [r for r in rows if valid(r)]
        excluded[m] = sorted(r["seed"] for r in rows if not valid(r))
        n_expected = len(SEEDS[phase])
        missing = len(rows) < n_expected or len(excluded[m]) > MAX_EXCLUDED_PER_SPLIT
        blk: dict = {"n_seeds_run": len(rows), "n_seeds_valid": len(ok), "excluded_seeds": excluded[m],
                     "missing": bool(missing), "paper_delta_pp": PAPER_DELTA[m]}
        if ok:
            blk["accuracy_pct"] = {}
            for a in ARMS_V4:
                est, lo, hi = two_level_ci([np.array(r["acc_boot_reps"][a]) for r in ok])
                blk["accuracy_pct"][a] = {"mean": 100 * float(np.mean([r["accuracies"][a] for r in ok])),
                                          "ci95": [100 * lo, 100 * hi]}
            blk["contrasts_pp"] = {}
            for c in BOOT_OFFSETS_V4:
                obs_vals = [100.0 * float(r["contrasts"][c]["point"]) for r in ok]
                boot_est, lo, hi = two_level_ci([np.array(r["contrasts"][c]["boot_reps"]) for r in ok])
                entry: dict = {
                    "estimate": float(np.mean(obs_vals)),
                    "boot_mean": 100.0 * boot_est,
                    "ci95": [100.0 * lo, 100.0 * hi],
                    "seed_ci95": seed_t_ci(obs_vals),
                }
                if c == PRIMARY:
                    entry["n_seeds_nonpositive"] = int(sum(1 for v in obs_vals if v <= 0.0))
                blk["contrasts_pp"][c] = entry
            ers = [r["erasure"]["pair"] for r in ok]
            blk["erasure_pair"] = {
                "max_class_mean_gap_rel_after": max(e["class_mean_gap_rel_after"] for e in ers),
                "min_class_mean_gap_rel_before": min(e["class_mean_gap_rel_before"] for e in ers),
                "min_probe_loss_minus_const_after": min(e["probe_train_logloss_after"] - e["probe_const_logloss"] for e in ers),
                "max_probe_loss_before": max(e["probe_train_logloss_before"] for e in ers),
                "mean_probe_train_acc_before": float(np.mean([e["probe_train_acc_before"] for e in ers])),
                "mean_probe_train_acc_after": float(np.mean([e["probe_train_acc_after"] for e in ers])),
                "mean_rel_change_queries": float(np.mean([e["mean_rel_change_queries"] for e in ers])),
                "fit_dtypes": sorted({e["fit_dtype"] for e in ers}),
            }
            for tag in ("canon", "rel"):
                blk[f"erasure_{tag}_max_gap_after"] = max(r["erasure"][tag]["class_mean_gap_rel_after"] for r in ok)
            if not missing:
                valid_models.append(m)
        blk["parity_vs_stored"] = parity(phase, rows)
        models[m] = blk
    complete = all(not models[m]["missing"] for m in MODELS_V4)
    out = {"models": models, "complete": complete}
    if valid_models:
        mp = _eight_model_stat(phase, PRIMARY, valid_models, data, models)
        mp["n_models"] = len(valid_models)
        out["mean_primary_pp"] = mp
        out["mean_identity_arm_pp"] = _eight_model_stat(
            phase, "M_authors_minus_LEACE_full", valid_models, data, models
        )
        out["mean_descriptive_pp"] = {
            c: _eight_model_stat(phase, c, valid_models, data, models)
            for c in (
                "M_authors_minus_LEACE_canon_full",
                "M_authors_minus_LEACE_rel_full",
                "M_authors_minus_LEACE_pair_20",
                "LEACE_pair_full_minus_B0",
            )
        }
        thr = PAPER_MEAN_DELTA_PP - MARGIN_PP
        out["fails_conditions"] = bool(mp["ci95"][1] < PAPER_MEAN_DELTA_PP and mp["estimate"] <= thr)
        out["supported_conditions"] = bool(mp["ci95"][0] >= thr)
    return out


def main() -> None:
    conf, hold = split_block("confirmatory"), split_block("holdout")
    complete = conf["complete"] and hold["complete"]
    verdict, reason = apply_rule(complete, conf.get("mean_primary_pp"), hold.get("mean_primary_pp"))
    sensitivity_verdicts = {
        PRIMARY: verdict,
        "M_authors_minus_LEACE_canon_full": apply_rule(
            complete,
            conf.get("mean_descriptive_pp", {}).get("M_authors_minus_LEACE_canon_full"),
            hold.get("mean_descriptive_pp", {}).get("M_authors_minus_LEACE_canon_full"),
        )[0],
        "M_authors_minus_LEACE_rel_full": apply_rule(
            complete,
            conf.get("mean_descriptive_pp", {}).get("M_authors_minus_LEACE_rel_full"),
            hold.get("mean_descriptive_pp", {}).get("M_authors_minus_LEACE_rel_full"),
        )[0],
    }
    summary = {
        "protocol": "v4_real_leace",
        "prereg": "docs/PREREG_v4_real_leace.md",
        "primary_contrast": PRIMARY,
        "paper_mean_delta_pp": PAPER_MEAN_DELTA_PP,
        "margin_pp": MARGIN_PP,
        "verdict": verdict,
        "verdict_reason": reason,
        "sensitivity_verdicts": sensitivity_verdicts,
        "confirmatory": conf,
        "holdout": hold,
    }
    RUNTIME.mkdir(parents=True, exist_ok=True)
    (RUNTIME / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: summary[k] for k in ("verdict", "verdict_reason", "sensitivity_verdicts")}))
    for ph, blk in (("confirmatory", conf), ("holdout", hold)):
        print(ph, json.dumps(blk.get("mean_primary_pp")), "identity:", json.dumps(blk.get("mean_identity_arm_pp")))


if __name__ == "__main__":
    main()
