"""CPU-only synthetic unit tests for v4 PC-baseline harness, Modal config, aggregator, and report."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

pytest.importorskip("torch")
pytest.importorskip("concept_erasure")
pytest.importorskip("scipy")

from harness.v4_config import MODELS_V4  # noqa: E402
from harness.v4_controls import top_pcs_centered  # noqa: E402
from harness.v4_pcbaseline import (  # noqa: E402
    ARMS_PC,
    MODELS_PC,
    SEEDS_PC,
    TRANSFORMED_ARMS_PC,
    top_pcs_and_var_shares,
)
from scripts.aggregate_v4_pcbaseline import (  # noqa: E402
    CONTRAST_OFFSETS,
    N_BOOT,
    N_OUTER,
    OUTER_SEED,
    PRIMARY_CONTRAST,
    SIX_MODELS_PC,
    THRESHOLD_PP,
    aggregate_pcbaseline,
    apply_pc_rule,
    format_text_summary,
    label_model_both_splits,
    label_model_split,
)
from scripts.report_v4_pcbaseline import render_report  # noqa: E402


def _stat(item_ci: tuple[float, float], seed_ci: tuple[float, float], est: float = 0.0) -> dict:
    return {"estimate": est, "ci95": list(item_ci), "seed_ci95": list(seed_ci)}


def test_apply_pc_rule_boundary_cases():
    t = THRESHOLD_PP  # 8.55

    # Inconclusive when incomplete or missing stats or non-finite CIs.
    assert apply_pc_rule(_stat((1.0, 4.0), (0.5, 4.5)), _stat((1.0, 4.0), (0.5, 4.5)), complete=False) == "inconclusive"
    assert apply_pc_rule(None, _stat((1.0, 4.0), (0.5, 4.5)), complete=True) == "inconclusive"
    assert apply_pc_rule(_stat((1.0, 4.0), (0.5, 4.5)), None, complete=True) == "inconclusive"
    assert apply_pc_rule(_stat((1.0, 4.0), (float("nan"), 4.5)), _stat((1.0, 4.0), (0.5, 4.5)), complete=True) == "inconclusive"

    # Largely explained: BOTH splits have item-CI upper < 8.55 AND seed-CI upper < 8.55.
    assert apply_pc_rule(
        _stat((2.0, t - 1e-4), (1.0, t - 1e-4)),
        _stat((1.5, t - 0.1), (0.5, t - 0.05)),
        complete=True,
    ) == "largely_explained"

    # Exact upper == T is NOT strictly < T -> partially_explained.
    assert apply_pc_rule(
        _stat((2.0, t), (1.0, t - 0.1)),
        _stat((2.0, t - 0.1), (1.0, t - 0.1)),
        complete=True,
    ) == "partially_explained"
    assert apply_pc_rule(
        _stat((2.0, t - 0.1), (1.0, t)),
        _stat((2.0, t - 0.1), (1.0, t - 0.1)),
        complete=True,
    ) == "partially_explained"

    # Survives: BOTH splits have item-CI lower >= 8.55 AND seed-CI lower >= 8.55 (exact boundary inclusive).
    assert apply_pc_rule(
        _stat((t, 12.0), (t, 13.0)),
        _stat((t + 0.5, 11.0), (t, 12.5)),
        complete=True,
    ) == "survives"

    # Slightly below T on lower bound -> partially_explained.
    assert apply_pc_rule(
        _stat((t - 1e-4, 12.0), (t + 0.2, 13.0)),
        _stat((t + 0.2, 12.0), (t + 0.2, 13.0)),
        complete=True,
    ) == "partially_explained"

    # Item-CI and seed-CI disagreeing -> partially_explained.
    # Case A: item-CI upper < T on both splits, but seed-CI upper >= T on one split.
    assert apply_pc_rule(
        _stat((3.0, 7.0), (1.0, 9.0)),
        _stat((3.0, 7.0), (2.0, 8.0)),
        complete=True,
    ) == "partially_explained"
    # Case B: item-CI lower >= T on both splits, but seed-CI lower < T on one split.
    assert apply_pc_rule(
        _stat((9.0, 12.0), (8.0, 13.0)),
        _stat((9.5, 12.5), (9.0, 13.0)),
        complete=True,
    ) == "partially_explained"
    # Case C: confirmatory largely_explained, holdout survives -> partially_explained.
    assert apply_pc_rule(
        _stat((1.0, 5.0), (0.5, 6.0)),
        _stat((10.0, 14.0), (9.5, 15.0)),
        complete=True,
    ) == "partially_explained"


def test_per_model_label_functions():
    # Split label uses seed_ci95 lower > 0 strictly.
    assert label_model_split({"seed_ci95": [0.01, 2.0]}) == "h0_better"
    assert label_model_split({"seed_ci95": [0.0, 2.0]}) == "h0_not_better"
    assert label_model_split({"seed_ci95": [-0.5, 2.0]}) == "h0_not_better"
    assert label_model_split({"seed_ci95": [float("nan"), float("nan")]}) == "h0_not_better"
    assert label_model_split(None) == "h0_not_better"

    both_pos = label_model_both_splits({"seed_ci95": [0.5, 3.0]}, {"seed_ci95": [0.1, 2.5]})
    assert both_pos == {
        "confirmatory": "h0_better",
        "holdout": "h0_better",
        "label": "h0_better_both_splits",
    }

    one_split = label_model_both_splits({"seed_ci95": [0.5, 3.0]}, {"seed_ci95": [0.0, 2.5]})
    assert one_split == {
        "confirmatory": "h0_better",
        "holdout": "h0_not_better",
        "label": "h0_not_better_in_at_least_one_split",
    }

    neither = label_model_both_splits({"seed_ci95": [-1.0, 1.0]}, {"seed_ci95": [-0.2, 0.8]})
    assert neither == {
        "confirmatory": "h0_not_better",
        "holdout": "h0_not_better",
        "label": "h0_not_better_in_at_least_one_split",
    }

    missing_one = label_model_both_splits({"seed_ci95": [0.5, 3.0]}, None)
    assert missing_one == {
        "confirmatory": "h0_better",
        "holdout": "inconclusive",
        "label": "inconclusive",
    }

    missing_flag = label_model_both_splits(
        {"seed_ci95": [0.5, 3.0]}, {"seed_ci95": [0.5, 3.0]}, hold_missing=True
    )
    assert missing_flag["label"] == "inconclusive"


def test_run_pcbaseline_seed_importable_and_constants():
    import harness.v4_pcbaseline as mod

    assert callable(mod.run_pcbaseline_seed)
    assert list(MODELS_PC) == list(MODELS_V4)
    assert len(MODELS_PC) == 8
    assert len(SIX_MODELS_PC) == 6
    assert "gpt2" not in SIX_MODELS_PC
    assert "meta-llama/Llama-2-7b-hf" not in SIX_MODELS_PC
    assert SEEDS_PC == {"confirmatory": list(range(10)), "holdout": list(range(100, 110))}
    assert (N_BOOT, N_OUTER, OUTER_SEED) == (2000, 5000, 2026)


def test_top_pcs_and_var_shares_matches_top_pcs_centered():
    rng = np.random.default_rng(7)
    n, d = 250, 16
    u1 = rng.normal(size=d)
    u1 /= np.linalg.norm(u1)
    u2 = rng.normal(size=d)
    u2 -= np.dot(u2, u1) * u1
    u2 /= np.linalg.norm(u2)
    H = (
        np.full((1, d), 25.0)
        + np.outer(rng.normal(scale=10.0, size=n), u1)
        + np.outer(rng.normal(scale=4.0, size=n), u2)
        + rng.normal(scale=0.2, size=(n, d))
    ).astype(np.float32)

    pcs, shares = top_pcs_and_var_shares(H, 2)
    ref = top_pcs_centered(H, 2)
    assert pcs.shape == (d, 2)
    assert np.allclose(pcs.T @ pcs, np.eye(2), atol=1e-12)
    assert abs(float(np.dot(pcs[:, 0], ref[:, 0]))) > 1.0 - 1e-12
    assert abs(float(np.dot(pcs[:, 1], ref[:, 1]))) > 1.0 - 1e-12
    assert 0.7 < shares[0] < 1.0
    assert 0.05 < shares[1] < shares[0]
    assert shares[0] + shares[1] <= 1.0 + 1e-12


def test_modal_pcbaseline_app_caps_and_models_ast():
    src_path = Path(__file__).resolve().parents[1] / "modal_v4" / "pcbaseline_app.py"
    tree = ast.parse(src_path.read_text(), filename=str(src_path))

    caps = None
    seeds = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "CAPS_USD":
                    caps = ast.literal_eval(node.value)
                if isinstance(target, ast.Name) and target.id == "SEEDS_PC":
                    seeds = ast.literal_eval(node.value)

    assert isinstance(caps, dict)
    assert set(caps.keys()) == set(MODELS_V4)
    assert all(k in MODELS_V4 for k in caps)
    assert all(isinstance(v, (int, float)) and v > 0 for v in caps.values())
    assert sum(caps.values()) <= 4.65 + 1e-12
    assert caps["gpt2"] == 0.08
    assert caps["microsoft/phi-2"] == 0.25
    assert seeds == SEEDS_PC


def test_contrast_rng_offsets_disjoint():
    seen = set()
    for off in CONTRAST_OFFSETS.values():
        assert off >= 211
        for s in SEEDS_PC["confirmatory"] + SEEDS_PC["holdout"]:
            val = 1000 + s + off
            assert val not in seen
            seen.add(val)


def test_aggregate_and_report_synthetic(tmp_path):
    n_eval = 80
    # Build 5 valid confirmatory and 5 valid holdout seeds for all 8 models, plus 1 invalid seed on gpt2.
    # Include slight per-model variation in B0_rm_top1 so arch_level_t_ci95 (df=7) has non-trivial width.
    model_rm1_shift = {m: (idx % 4) - 1 for idx, m in enumerate(MODELS_V4)}

    def make_row(model: str, seed: int, phase: str, gap_after: float = 1e-8) -> dict:
        offset = (seed % 5) - 2  # small per-seed variation so seed t-CI has non-zero width
        rm1_k = 66 + model_rm1_shift[model]
        targets = {
            "M_authors": 70 + offset,
            "B0": 52,
            "LEACE_pair_full": 64,
            "B0_rm_top1": rm1_k,
            "B0_rm_top2": 67,
            "B0_rm_top1_Ha": 65,
            "B0_rm_top2_Ha": 66,
        }
        correct = {a: [1] * k + [0] * (n_eval - k) for a, k in targets.items()}
        accuracies = {a: k / n_eval for a, k in targets.items()}
        return {
            "protocol": "v4_pcbaseline",
            "prereg_file": "docs/PREREG_v4_pcbaseline.md",
            "model": model,
            "seed": seed,
            "phase": phase,
            "n_eval": n_eval,
            "accuracies": accuracies,
            "correct": correct,
            "erasure": {
                "LEACE_pair_full": {
                    "n_rows": 200,
                    "class_mean_gap_rel_before": 0.25,
                    "class_mean_gap_rel_after": gap_after,
                    "cross_cov_max_before": 0.1,
                    "cross_cov_max_after": 1e-9,
                    "mean_rel_change_fit_rows": 0.08,
                }
            },
            "diagnostics": {
                "abs_cos_pc1_xp_mean_dir_xp": 0.72,
                "abs_cos_pc1_xp_pc1_ha": 0.98,
                "pc1_xp_var_share": 0.35,
                "pc2_xp_var_share": 0.12,
                "pc1_ha_var_share": 0.34,
                "pc2_ha_var_share": 0.11,
                "rel_change_queries": {a: 0.10 for a in TRANSFORMED_ARMS_PC},
            },
            "fit_dtype": "float64",
            "fit_dtypes": {"LEACE_pair_full": "float64"},
            "leakage_audit": {
                "train_test_fact_overlap": 0,
                "fit_eval_prompt_text_overlap": 0,
                "fit_eval_row_hash_overlap": 0,
            },
        }

    for phase, seeds in (("confirmatory", list(range(5))), ("holdout", list(range(100, 105)))):
        pdir = tmp_path / phase
        pdir.mkdir(parents=True)
        for m in MODELS_V4:
            tag = m.replace("/", "_")
            for s in seeds:
                (pdir / f"{tag}__seed{s}.json").write_text(json.dumps(make_row(m, s, phase)))
        # Add 1 invalid seed for gpt2 (excluded, still <=2 excluded and >=5 valid -> not missing).
        bad_seed = 9 if phase == "confirmatory" else 109
        (pdir / f"gpt2__seed{bad_seed}.json").write_text(json.dumps(make_row("gpt2", bad_seed, phase, gap_after=2e-3)))

    summary = aggregate_pcbaseline(runtime_dir=tmp_path, v4_dir=tmp_path / "no_v4", n_boot=200, n_outer=400)
    assert summary["complete"] is True
    assert summary["confirmatory"]["models"]["gpt2"]["excluded_seeds"] == [9]
    assert summary["confirmatory"]["models"]["gpt2"]["n_seeds_valid"] == 5
    assert summary["confirmatory"]["models"]["gpt2"]["missing"] is False
    # Observed H0 - B0_rm_top1 per model: (70 - (66 + shift)) / 80 * 100.
    # Shifts are [-1, 0, +1, +2, -1, 0, +1, +2] -> mean shift = +0.5 -> mean diff = 3.5 / 80 * 100 = +4.375 pp (< 8.55).
    per_model_expected_primary = np.array(
        [(70 - (66 + model_rm1_shift[m])) / n_eval * 100.0 for m in MODELS_V4], dtype=np.float64
    )
    expected_mean = float(per_model_expected_primary.mean())
    expected_half = float(
        stats.t.ppf(0.975, df=len(MODELS_V4) - 1)
        * per_model_expected_primary.std(ddof=1)
        / np.sqrt(len(MODELS_V4))
    )
    expected_arch_ci = [expected_mean - expected_half, expected_mean + expected_half]
    expected_h0_minus_b0 = (70 - 52) / n_eval * 100.0  # 22.5 pp
    expected_frac_rm1 = float(np.mean([(66 + model_rm1_shift[m] - 52) / n_eval * 100.0 for m in MODELS_V4])) / expected_h0_minus_b0
    expected_frac_leace = ((64 - 52) / n_eval * 100.0) / expected_h0_minus_b0

    for phase in ("confirmatory", "holdout"):
        assert abs(summary[phase]["mean_primary_pp"]["estimate"] - expected_mean) < 1e-6
        assert abs(summary[phase]["mean_h0_minus_b0_pp"]["estimate"] - expected_h0_minus_b0) < 1e-6
        aci = summary[phase]["arch_level_t_ci95"]
        assert len(aci) == 2
        assert abs(aci[0] - expected_arch_ci[0]) < 1e-9
        assert abs(aci[1] - expected_arch_ci[1]) < 1e-9
        frac = summary[phase]["frac_h0_minus_b0_removed"]
        assert abs(frac["B0_rm_top1"] - expected_frac_rm1) < 1e-9
        assert abs(frac["LEACE_pair_full"] - expected_frac_leace) < 1e-9

    assert "descriptive_only: the pre-registration assigns no label to this contrast" in summary["secondary_verdict_rm_top2_note"]
    assert summary["verdict"] == apply_pc_rule(
        summary["confirmatory"]["mean_primary_pp"],
        summary["holdout"]["mean_primary_pp"],
        summary["complete"],
    )
    assert summary["verdict"] == "largely_explained"
    assert summary["per_model_labels"][PRIMARY_CONTRAST]["counts"]["h0_better_both_splits"] == 8
    assert all(v == 0 for v in summary["leakage_audit_totals"].values())

    text = format_text_summary(summary)
    assert "largely_explained" in text
    assert "descriptive_only" in text
    md = render_report(summary)
    assert "## Verdict" in md
    assert "## Gap decomposition (8-model mean)" in md
    assert "arch-level t-CI (df=7)" in md
    assert "descriptive_only: the pre-registration assigns no label to this contrast" in md
    assert "**8-model mean**" in md
    assert "**6-model mean" in md
    assert "## Diagnostics" in md
    assert "## Parity vs stored v4 files" in md
