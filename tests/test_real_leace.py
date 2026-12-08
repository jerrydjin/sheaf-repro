"""The v4 LEACE (harness/real_leace.py) erases: a linear probe is at chance and Cov(X, z) = 0 afterwards.

The paper's Table 2 labels give the identity on the same data, so the two are not the same eraser.
"""
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("concept_erasure")
pytest.importorskip("sklearn")

from harness.paths import EXPERIMENTS, VENDOR  # noqa: E402
from harness.real_leace import (  # noqa: E402
    canonical_concept_rows,
    class_mean_gap,
    cross_cov_max,
    erase,
    erasure_check,
    fit_leace,
    one_hot,
    pair_concept_rows,
    probe_accuracy,
    probe_train_logloss,
    relation_concept_rows,
)
from harness.v4_config import (  # noqa: E402
    MAX_CLASS_MEAN_GAP_AFTER,
    MAX_PROBE_ACC_AFTER,
    PROBE_LOGLOSS_TOL,
)

sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(EXPERIMENTS))
from utils.leace import fit_leace_eraser  # noqa: E402
from utils.retrieval import make_train_pairs  # noqa: E402


def _planted(n=1200, d=64, shift=1.5, seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(d, d)) / np.sqrt(d)
    X = rng.normal(size=(n, d)) @ A.T * 2.0 + 0.5
    z = (rng.random(n) < 0.5).astype(np.float32)
    w = rng.normal(size=d)
    X = X + np.outer(z, w / np.linalg.norm(w)) * shift
    return X.astype(np.float32), z


def test_binary_concept_probe_at_chance_and_cov_zero():
    X, z = _planted(n=4000)
    assert probe_accuracy(X, z) > 0.8  # the concept is linearly present before
    # Out of sample: fit the eraser on one half, probe (5-fold CV) on the erased other half.
    half = len(X) // 2
    eraser_a, dta = fit_leace(X[:half], z[:half])
    oos = probe_accuracy(erase(eraser_a, X[half:], dta), z[half:])
    assert abs(oos - 0.5) <= MAX_PROBE_ACC_AFTER - 0.5
    eraser, dt = fit_leace(X, z)
    Xe = erase(eraser, X, dt)
    # On the fit rows: no linear probe beats the constant predictor (linear guardedness).
    loss_before, const, _ = probe_train_logloss(X, z)
    loss_after, _, _ = probe_train_logloss(Xe, z)
    assert loss_before < const - 0.1
    assert loss_after >= const - PROBE_LOGLOSS_TOL
    assert class_mean_gap(Xe, z) < MAX_CLASS_MEAN_GAP_AFTER
    assert cross_cov_max(Xe, z) < 1e-4 * cross_cov_max(X, z) + 1e-6
    assert np.abs(Xe - X).max() > 0.1  # not the identity


def test_high_dim_fewer_rows_than_features():
    # 7B regime: hidden size above the number of fit rows.
    X, z = _planted(n=200, d=300, shift=1.0, seed=3)
    eraser, dt = fit_leace(X, z)
    chk = erasure_check(X, z, eraser, dt, probe=True)
    assert chk["class_mean_gap_rel_after"] < MAX_CLASS_MEAN_GAP_AFTER
    assert chk["probe_train_logloss_before"] < chk["probe_const_logloss"] - 0.1
    assert chk["probe_train_logloss_after"] >= chk["probe_const_logloss"] - PROBE_LOGLOSS_TOL
    assert chk["mean_rel_change_fit_rows"] > 0


def test_multiclass_one_hot_concept_erased():
    rng = np.random.default_rng(5)
    labels = rng.integers(0, 6, size=900)
    means = rng.normal(size=(6, 40)) * 2
    X = (rng.normal(size=(900, 40)) + means[labels]).astype(np.float32)
    Z, classes = one_hot(labels.tolist())
    assert len(classes) == 6
    eraser, dt = fit_leace(X, Z)
    Xe = erase(eraser, X, dt)
    assert class_mean_gap(X, Z) > 0.1
    assert class_mean_gap(Xe, Z) < MAX_CLASS_MEAN_GAP_AFTER


def _toy_facts(n_facts=60, n_expr=5, d=48, seed=11):
    """Expression 0 carries a surface-form shift, as the bare CounterFact prompt does."""
    rng = np.random.default_rng(seed)
    shift = rng.normal(size=d)
    shift = 1.5 * shift / np.linalg.norm(shift)
    facts, prompt_to = [], {}
    for i in range(n_facts):
        content = rng.normal(size=d) * 2
        exprs = [f"f{i}e{j}" for j in range(n_expr)]
        for j, e in enumerate(exprs):
            prompt_to[e] = (content + rng.normal(size=d) + (shift if j == 0 else 0)).astype(np.float32)
        facts.append({"expressions": exprs, "relation_id": f"P{i % 4}"})
    return facts, prompt_to


def test_pair_concept_is_real_where_paper_labels_are_identity():
    facts, prompt_to = _toy_facts()
    train_ids = list(range(40))
    pa, _ = make_train_pairs(facts, train_ids)
    H_a = np.stack([prompt_to[p] for p in pa])
    # The paper's labels: pair-A rows vs a permutation of themselves -> identity.
    paper = fit_leace_eraser(torch.from_numpy(H_a), seed=0)
    Y = np.stack(list(prompt_to.values()))
    assert np.allclose(paper(torch.from_numpy(Y)).numpy(), Y, atol=1e-5)
    # v4 primary: pair-A rows vs expression 0 of random train facts -> real erasure.
    X, z = pair_concept_rows(facts, train_ids, H_a, prompt_to, seed=0)
    assert X.shape[0] == 2 * H_a.shape[0] and z.sum() == H_a.shape[0]
    eraser, dt = fit_leace(X, z)
    chk = erasure_check(X, z, eraser, dt, probe=True)
    assert chk["class_mean_gap_rel_before"] > 10 * chk["class_mean_gap_rel_after"]
    assert chk["class_mean_gap_rel_after"] < MAX_CLASS_MEAN_GAP_AFTER
    assert chk["probe_train_logloss_after"] >= chk["probe_const_logloss"] - PROBE_LOGLOSS_TOL
    assert not np.allclose(erase(eraser, Y, dt), Y, atol=1e-3)


def test_sensitivity_concept_rows():
    facts, prompt_to = _toy_facts()
    train_ids = list(range(40))
    X, z = canonical_concept_rows(facts, train_ids, prompt_to)
    assert X.shape[0] == 200 and z.sum() == 40
    Xr, Zr, k = relation_concept_rows(facts, train_ids, prompt_to)
    assert k == 4 and Zr.shape == (200, 4) and np.allclose(Zr.sum(1), 1)
    for Xc, Zc in ((X, z), (Xr, Zr)):
        er, dt = fit_leace(Xc, Zc)
        assert class_mean_gap(erase(er, Xc, dt), Zc) < MAX_CLASS_MEAN_GAP_AFTER


def test_v4_run_row_hash_overlap_audit():
    from harness.v4_run import fit_eval_row_hash_overlap

    rng = np.random.default_rng(7)
    xp = rng.normal(size=(10, 8)).astype(np.float32)
    xc = rng.normal(size=(12, 8)).astype(np.float32)
    xr = rng.normal(size=(12, 8)).astype(np.float32)
    qry = rng.normal(size=(6, 8)).astype(np.float32)
    cent = rng.normal(size=(5, 8)).astype(np.float32)
    assert fit_eval_row_hash_overlap([xp, xc, xr], [qry, cent]) == 0
    # Inject one exact fit row into qry and one into cent.
    qry[0] = xp[3]
    cent[1] = xc[4]
    assert fit_eval_row_hash_overlap([xp, xc, xr], [qry, cent]) == 2
