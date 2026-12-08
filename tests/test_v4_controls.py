"""CPU-only synthetic unit tests for harness/v4_controls.py and scripts/aggregate_v4_controls.py."""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("concept_erasure")
pytest.importorskip("sklearn")

from harness.real_leace import class_mean_gap, erase  # noqa: E402
from harness.v4_controls import (  # noqa: E402
    ARMS_CONTROLS,
    edit_direction_diag,
    fit_leace_variant,
    heldout_erasure,
    heldout_rows,
    para_only_rows,
    project_out,
    top_pcs_centered,
)


def _planted_gaussian(n: int = 1200, d: int = 24, shift: float = 2.0, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(d, d)) / np.sqrt(d)
    X = rng.normal(size=(n, d)) @ A.T + 1.5
    z = (rng.random(n) < 0.5).astype(np.float32)
    w = rng.normal(size=d)
    w = w / np.linalg.norm(w)
    X = X + np.outer(z, w) * shift
    return X.astype(np.float32), z


def test_project_out_removes_directions_and_preserves_orthogonal():
    rng = np.random.default_rng(0)
    d = 16
    # Non-orthonormal basis V of rank 3.
    V = rng.normal(size=(d, 3))
    V[:, 1] = 2.5 * V[:, 0] + 0.4 * V[:, 1]
    Q, _ = np.linalg.qr(V)

    # Build X = X_in_span + X_orth.
    coeffs = rng.normal(size=(40, 3))
    raw = rng.normal(size=(40, d))
    X_orth = raw - (raw @ Q) @ Q.T
    X = coeffs @ Q.T + X_orth

    out = project_out(X, V)
    assert out.shape == X.shape
    # Component along V is removed.
    assert np.allclose(out @ Q, 0.0, atol=1e-10)
    # Orthogonal component is preserved exactly.
    assert np.allclose(out, X_orth, atol=1e-10)

    # 1D vector input + float32 preservation.
    v1 = rng.normal(size=d)
    v1_unit = v1 / np.linalg.norm(v1)
    X32 = rng.normal(size=(25, d)).astype(np.float32)
    out32 = project_out(X32, v1)
    assert out32.dtype == np.float32
    assert np.allclose(out32 @ v1_unit, 0.0, atol=1e-5)


def test_top_pcs_centered_orthonormal_and_recovers_variance_direction():
    rng = np.random.default_rng(1)
    n, d = 300, 20
    u1 = rng.normal(size=d)
    u1 /= np.linalg.norm(u1)
    u2 = rng.normal(size=d)
    u2 -= np.dot(u2, u1) * u1
    u2 /= np.linalg.norm(u2)
    # Large constant mean offset orthogonal-ish to u1, u2 should not distort centred PCs.
    mean_shift = np.full((1, d), 50.0)
    H = (
        mean_shift
        + np.outer(rng.normal(scale=12.0, size=n), u1)
        + np.outer(rng.normal(scale=5.0, size=n), u2)
        + rng.normal(scale=0.3, size=(n, d))
    ).astype(np.float32)

    V = top_pcs_centered(H, 4)
    assert V.shape == (d, 4)
    assert np.allclose(V.T @ V, np.eye(4), atol=1e-12)
    assert abs(np.dot(V[:, 0], u1)) > 0.99
    assert abs(np.dot(V[:, 1], u2)) > 0.98


def test_para_only_rows_disjoint_non_duplicated_and_skips_missing():
    rng = np.random.default_rng(2)
    d = 12
    facts = []
    prompt_to = {}
    for i in range(10):
        exprs = [f"f{i}_e{j}" for j in range(5)]
        facts.append({"expressions": exprs, "relation_id": f"R{i % 2}"})
        for e in exprs:
            prompt_to[e] = rng.normal(size=d).astype(np.float32)
    # Remove one prompt to check skipping.
    del prompt_to["f3_e1"]
    train_ids = [0, 1, 2, 3, 4, 5]

    X, z = para_only_rows(facts, train_ids, prompt_to)
    assert X.dtype == np.float32
    assert z.dtype == np.float32
    # 6 train facts * 3 expressions (0, 1, 2) minus 1 missing = 17 rows.
    assert X.shape == (17, d)
    assert int((z == 0).sum()) == 6
    assert int((z == 1).sum()) == 11

    # Verify every row is unique and z=0 / z=1 row sets are completely disjoint.
    hashes = [hashlib.sha1(np.ascontiguousarray(r).tobytes()).hexdigest() for r in X]
    assert len(hashes) == len(set(hashes))
    h0 = {h for h, lbl in zip(hashes, z) if lbl == 0}
    h1 = {h for h, lbl in zip(hashes, z) if lbl == 1}
    assert len(h0 & h1) == 0


@pytest.mark.parametrize("method,affine", [("leace", True), ("orth", True), ("leace", False)])
def test_fit_leace_variant_erases_and_has_rank1_linear_edit(method: str, affine: bool):
    X, z = _planted_gaussian(n=1000, d=24, shift=2.5, seed=3)
    assert class_mean_gap(X, z) > 0.05

    eraser, dt = fit_leace_variant(X, z, method=method, affine=affine)
    assert dt == torch.float64

    Xe = erase(eraser, X, dt)
    assert class_mean_gap(Xe, z) < 1e-6

    # Linear part of the edit: I - P should be rank 1.
    P = eraser.P.detach().cpu().numpy()
    I_minus_P = np.eye(P.shape[0], dtype=np.float64) - P
    s = np.linalg.svd(I_minus_P, compute_uv=False)
    assert s[0] > 0.1
    assert s[1] / s[0] < 1e-10


def test_edit_direction_diag_recovers_planted_rank1_direction():
    rng = np.random.default_rng(4)
    n, d = 120, 32
    Q = rng.normal(size=(n, d))
    planted = rng.normal(size=d)
    planted /= np.linalg.norm(planted)
    other = rng.normal(size=d)
    other -= np.dot(other, planted) * planted
    other /= np.linalg.norm(other)

    # Planted rank-1 edit strictly along ``planted``.
    alphas = rng.normal(loc=0.5, scale=1.5, size=n)
    Q_erased = Q - np.outer(alphas, planted)

    diag = edit_direction_diag(Q, Q_erased, mean_dir=planted, pc1=other)
    assert diag["rel_change_mean"] > 0.0
    assert diag["sv1"] > 0.0
    assert diag["sv2_over_sv1"] < 1e-12
    assert diag["abs_cos_mean_dir"] > 0.999999
    assert diag["abs_cos_pc1"] < 1e-12


def test_heldout_erasure_reduces_gap_and_auc_to_chance():
    rng = np.random.default_rng(5)
    d = 12
    n_train_facts = 400
    n_test_facts = 200
    shift = rng.normal(size=d)
    shift = 3.0 * shift / np.linalg.norm(shift)

    def make_split(n_facts: int):
        rows, labels, groups = [], [], []
        for f in range(n_facts):
            base = rng.normal(size=d)
            for j in range(3):
                y = 0 if j == 0 else 1
                v = base + rng.normal(scale=0.6, size=d) + (shift if y == 1 else 0.0)
                rows.append(v)
                labels.append(float(y))
                groups.append(f)
        return (
            np.stack(rows).astype(np.float32),
            np.asarray(labels, dtype=np.float32),
            np.asarray(groups, dtype=np.int64),
        )

    X_tr, y_tr, _ = make_split(n_train_facts)
    X_te, y_te, g_te = make_split(n_test_facts)

    eraser, dt = fit_leace_variant(X_tr, y_tr, method="leace", affine=True)
    res = heldout_erasure(X_te, y_te, g_te, eraser, dt)

    assert res["n_rows"] == len(X_te)
    assert res["n_pos"] == int((y_te == 1).sum())
    assert res["class_mean_gap_before"] > 0.1
    assert res["class_mean_gap_after"] < 0.15 * res["class_mean_gap_before"]
    assert res["cv_auc_before"] is not None and res["cv_auc_before"] > 0.9
    assert res["cv_auc_after"] is not None and abs(res["cv_auc_after"] - 0.5) < 0.08

    # Degenerate fold check: single-class labels return None for CV AUC.
    y_const = np.zeros_like(y_te)
    res_deg = heldout_erasure(X_te, y_const, g_te, eraser, dt)
    assert res_deg["cv_auc_before"] is None
    assert res_deg["cv_auc_after"] is None


def test_heldout_rows_aligns_indices_and_drops_missing():
    rng = np.random.default_rng(6)
    d = 8
    facts = [
        {"expressions": ["f0_e0", "f0_e1", "f0_e2", "f0_e3"]},
        {"expressions": ["f1_e0", "f1_e1", "f1_e2", "f1_e3"]},
    ]
    data = SimpleNamespace(
        centroid_prompts=["f0_e0", "f1_e2", "not_in_fact"],
        query_prompts=["f0_e3", "f1_e1"],
        split={"centroid_fact_id": [0, 1, 1], "query_fact_id": [0, 1]},
    )
    cent = rng.normal(size=(3, d)).astype(np.float32)
    qry = rng.normal(size=(2, d)).astype(np.float32)

    X_h, expr_idx, group = heldout_rows(data, facts, qry, cent)
    assert X_h.shape == (4, d)
    assert expr_idx.tolist() == [0, 2, 3, 1]
    assert group.tolist() == [0, 1, 0, 1]
    assert np.allclose(X_h[0], cent[0])
    assert np.allclose(X_h[1], cent[1])
    assert np.allclose(X_h[2], qry[0])
    assert np.allclose(X_h[3], qry[1])


def test_run_controls_seed_and_templated_importable():
    import harness.v4_controls as mod

    assert callable(mod.run_controls_seed)
    assert callable(mod.run_templated)


def test_aggregate_v4_controls_synthetic(tmp_path):
    from scripts.aggregate_v4_controls import (
        CONTRAST_OFFSETS,
        aggregate_controls,
        format_text_summary,
    )

    # Check contrast RNG offsets are disjoint across all seeds (0..4, 100..104).
    all_rng_seeds = set()
    for off in CONTRAST_OFFSETS.values():
        for s in list(range(5)) + list(range(100, 105)):
            val = 1000 + s + off
            assert val not in all_rng_seeds
            all_rng_seeds.add(val)

    # Create synthetic confirmatory and holdout per-seed files for gpt2.
    def make_seed_row(seed: int, phase: str) -> dict:
        n = 100
        # Plant accuracies: B0=50%, LEACE_pair_full=65%, B0_rm_mean_dir=65% (triggers R1 not_concept_specific),
        # LEACE_pair_orth=64% (R2 oblique_not_driver), LEACE_pair_noaffine=65% (R3 origin_shift_not_driver),
        # LEACE_para_only=64% vs LEACE_canon_full=55% (R4 overlap_quirk_not_driver).
        targets = {
            "M_authors": 85,
            "B0": 50,
            "LEACE_pair_full": 65,
            "LEACE_pair_orth": 64,
            "LEACE_pair_noaffine": 65,
            "B0_centered": 58,
            "B0_rm_top1": 55,
            "B0_rm_top2": 56,
            "B0_rm_mean_dir": 65,
            "B0_rm_random1": 50,
            "LEACE_para_only": 64,
            "LEACE_pair_authors_n200": 62,
            "LEACE_canon_full": 55,
        }
        correct = {a: [1] * k + [0] * (n - k) for a, k in targets.items()}
        accuracies = {a: k / n for a, k in targets.items()}
        er_stub = {
            "n_rows": 200,
            "class_mean_gap_rel_before": 0.2,
            "class_mean_gap_rel_after": 1e-9,
            "cross_cov_max_before": 0.1,
            "cross_cov_max_after": 1e-10,
            "mean_rel_change_fit_rows": 0.05,
        }
        ed_stub = {
            "rel_change_mean": 0.05,
            "sv1": 10.0,
            "sv2": 1e-6,
            "sv2_over_sv1": 1e-7,
            "abs_cos_mean_dir": 0.8,
            "abs_cos_pc1": 0.2,
        }
        return {
            "protocol": "v4_controls",
            "model": "gpt2",
            "seed": seed,
            "phase": phase,
            "n_eval": n,
            "n_pair_rows": 1050,
            "accuracies": accuracies,
            "correct": correct,
            "agree_with_B0": {a: 0.85 for a in ARMS_CONTROLS},
            "erasure": {
                a: er_stub
                for a in (
                    "LEACE_pair_full",
                    "LEACE_pair_orth",
                    "LEACE_pair_noaffine",
                    "LEACE_para_only",
                    "LEACE_pair_authors_n200",
                    "LEACE_canon_full",
                )
            },
            "edit_diag": {a: ed_stub for a in ARMS_CONTROLS if a not in ("M_authors", "B0")},
            "heldout_erasure": {
                "LEACE_pair_full": {
                    "class_mean_gap_before": 0.20,
                    "class_mean_gap_after": 0.02,
                    "cv_auc_before": 0.95,
                    "cv_auc_after": 0.52,
                    "n_rows": 300,
                    "n_pos": 200,
                },
                "LEACE_para_only": {
                    "class_mean_gap_before": 0.20,
                    "class_mean_gap_after": 0.06,
                    "cv_auc_before": 0.95,
                    "cv_auc_after": 0.65,
                    "n_rows": 300,
                    "n_pos": 200,
                },
                "LEACE_canon_full": {
                    "class_mean_gap_before": 0.18,
                    "class_mean_gap_after": 0.01,
                    "cv_auc_before": 0.93,
                    "cv_auc_after": 0.51,
                    "n_rows": 400,
                    "n_pos": 100,
                },
            },
            "fit_dtypes": {
                a: "float64"
                for a in (
                    "LEACE_pair_full",
                    "LEACE_pair_orth",
                    "LEACE_pair_noaffine",
                    "LEACE_para_only",
                    "LEACE_pair_authors_n200",
                    "LEACE_canon_full",
                )
            },
            "leakage_audit": {
                "train_test_fact_overlap": 0,
                "fit_eval_prompt_text_overlap": 0,
                "fit_eval_row_hash_overlap": 0,
            },
        }

    for phase, seeds in (("confirmatory", [0, 1]), ("holdout", [100, 101])):
        pdir = tmp_path / phase
        pdir.mkdir(parents=True)
        for s in seeds:
            (pdir / f"gpt2__seed{s}.json").write_text(json.dumps(make_seed_row(s, phase)))

    tpl_dir = tmp_path / "templated"
    tpl_dir.mkdir()
    (tpl_dir / "gpt2.json").write_text(
        json.dumps(
            {
                "model": "gpt2",
                "easy_lookup": {"Full": 0.85, "H0_sheaf_20d": 0.95, "LEACE_preserved": 0.845},
                "hard_lookup": {"Full": 0.853, "H0_sheaf_20d": 0.957, "LEACE_preserved": 0.850},
            }
        )
    )

    summary = aggregate_controls(runtime_dir=tmp_path, v4_dir=tmp_path / "missing_v4")
    rd = summary["readings"]["gpt2"]
    assert rd["R1"]["both_splits"] == "not_concept_specific"
    assert rd["R2"]["both_splits"] == "oblique_not_driver"
    assert rd["R3"]["both_splits"] == "origin_shift_not_driver"
    assert rd["R4"]["both_splits"] == "overlap_quirk_not_driver"
    assert rd["R5"]["label"] == "report_only"
    assert rd["R6"]["label"] == "reproduced_within_3pp_both"
    assert rd["R7"]["both_splits"]["LEACE_pair_full"] == "generalises_both_splits"
    assert rd["R7"]["both_splits"]["LEACE_para_only"] == "does_not_generalise_both_splits"
    assert rd["R7"]["both_splits"]["LEACE_canon_full"] == "generalises_both_splits"
    assert "verdict" not in summary
    text = format_text_summary(summary)
    assert "gpt2" in text


def test_modal_controls_app_seeds_match_harness():
    import ast
    import pathlib

    from harness.v4_controls import SEEDS_CONTROLS

    src_path = pathlib.Path(__file__).resolve().parents[1] / "modal_v4" / "controls_app.py"
    tree = ast.parse(src_path.read_text(), filename=str(src_path))
    modal_seeds = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "SEEDS_CONTROLS":
                    modal_seeds = ast.literal_eval(node.value)
    assert modal_seeds == SEEDS_CONTROLS
