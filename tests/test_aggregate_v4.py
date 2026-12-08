"""Verify runtime/v4_real_leace/summary.json observed estimates, seed CIs, and rule verdicts."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import stats

from harness.v4_config import MODELS_V4, PRIMARY, SEEDS
from scripts.aggregate_v4 import apply_rule

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime" / "v4_real_leace"


def _load_summary() -> dict:
    return json.loads((RUNTIME / "summary.json").read_text())


def _independent_primary_diffs(phase: str) -> dict[str, dict[int, float]]:
    """Independently recompute per-seed (M_authors - LEACE_pair_full) * 100 from raw JSON accuracies."""
    out: dict[str, dict[int, float]] = {m: {} for m in MODELS_V4}
    for m in MODELS_V4:
        tag = m.replace("/", "_")
        for s in SEEDS[phase]:
            row = json.loads((RUNTIME / phase / f"{tag}__seed{s}.json").read_text())
            accs = row["accuracies"]
            out[m][s] = 100.0 * (float(accs["M_authors"]) - float(accs["LEACE_pair_full"]))
    return out


def test_observed_eight_model_means_match_raw_accuracies():
    summary = _load_summary()
    for phase in ("confirmatory", "holdout"):
        diffs = _independent_primary_diffs(phase)
        per_model_means = []
        for m in MODELS_V4:
            vals = [diffs[m][s] for s in SEEDS[phase]]
            m_mean = float(np.mean(vals))
            per_model_means.append(m_mean)
            entry = summary[phase]["models"][m]["contrasts_pp"][PRIMARY]
            assert abs(entry["estimate"] - m_mean) < 1e-6
            assert entry["n_seeds_nonpositive"] == sum(1 for v in vals if v <= 0.0)
            half = float(stats.t.ppf(0.975, df=len(vals) - 1) * np.std(vals, ddof=1) / np.sqrt(len(vals)))
            assert abs(entry["seed_ci95"][0] - (m_mean - half)) < 1e-6
            assert abs(entry["seed_ci95"][1] - (m_mean + half)) < 1e-6

        expected_mean = float(np.mean(per_model_means))
        mp = summary[phase]["mean_primary_pp"]
        assert abs(mp["estimate"] - expected_mean) < 1e-6

        per_seed_8model = [float(np.mean([diffs[m][s] for m in MODELS_V4])) for s in SEEDS[phase]]
        s_mean = float(np.mean(per_seed_8model))
        s_half = float(
            stats.t.ppf(0.975, df=len(per_seed_8model) - 1)
            * np.std(per_seed_8model, ddof=1)
            / np.sqrt(len(per_seed_8model))
        )
        assert abs(mp["seed_ci95"][0] - (s_mean - s_half)) < 1e-6
        assert abs(mp["seed_ci95"][1] - (s_mean + s_half)) < 1e-6


def test_verdict_and_sensitivity_verdicts_match_rule():
    summary = _load_summary()
    assert summary["verdict"] == "fails"

    complete = summary["confirmatory"]["complete"] and summary["holdout"]["complete"]
    assert complete is True

    expected = {
        PRIMARY: apply_rule(
            complete,
            summary["confirmatory"]["mean_primary_pp"],
            summary["holdout"]["mean_primary_pp"],
        )[0],
        "M_authors_minus_LEACE_canon_full": apply_rule(
            complete,
            summary["confirmatory"]["mean_descriptive_pp"]["M_authors_minus_LEACE_canon_full"],
            summary["holdout"]["mean_descriptive_pp"]["M_authors_minus_LEACE_canon_full"],
        )[0],
        "M_authors_minus_LEACE_rel_full": apply_rule(
            complete,
            summary["confirmatory"]["mean_descriptive_pp"]["M_authors_minus_LEACE_rel_full"],
            summary["holdout"]["mean_descriptive_pp"]["M_authors_minus_LEACE_rel_full"],
        )[0],
    }
    assert summary["sensitivity_verdicts"] == expected
    assert expected[PRIMARY] == "fails"
    assert expected["M_authors_minus_LEACE_canon_full"] == "supported"
    assert expected["M_authors_minus_LEACE_rel_full"] == "supported"
