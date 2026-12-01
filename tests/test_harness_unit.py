"""Unit tests without GPU."""
import numpy as np

from harness.arms import TrainStats, transform_rows, zca_matrix
from harness.stats import bootstrap_ci, mcnemar
from harness.verdict import apply_verdict, reproduction_check


def test_transforms_shape():
    rng = np.random.default_rng(0)
    x = rng.standard_normal((10, 8)).astype(np.float32)
    mean = x.mean(0)
    std = x.std(0)
    W = zca_matrix(np.cov(x.T), 1e-3)
    st = TrainStats(mean, std, W, 1e-3, {})
    for arm in ("B0", "B1", "B2", "B3"):
        y = transform_rows(x, arm, st)
        assert y.shape == x.shape


def test_verdict_falsified_overlap():
    # CIs overlap → falsified-as-stated (fraction inputs)
    v = apply_verdict(0.80, 0.45, 0.75, (0.80, 0.70, 0.85), (0.75, 0.72, 0.78))
    assert v["verdict"] == "falsified_as_stated"


def test_reproduction_band():
    assert reproduction_check(0.84, 0.44) == "reproduced"
    assert reproduction_check(0.95, 0.44) == "not_reproduced_M"


def test_mcnemar_symmetric():
    a = np.array([True, True, False, False])
    b = np.array([True, False, False, False])
    out = mcnemar(a, b)
    assert out["b01_M_correct_B3_wrong"] == 1
    assert out["b10_M_wrong_B3_correct"] == 0


def test_bootstrap_ci():
    mask = np.array([True, True, False, True, False])
    m, lo, hi = bootstrap_ci(mask, n_resamples=500, seed=1)
    assert lo <= m <= hi