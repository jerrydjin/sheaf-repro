import numpy as np

from harness.v2_run import positive_control
from harness.v2_stats import holm, two_level_ci


def test_holm_orders():
    adj = holm([0.01, 0.04, 0.03])
    assert adj[0] <= adj[2] <= adj[1] or adj[0] == min(adj)
    assert max(adj) <= 1


def test_two_level_ci_contains_mean():
    rng = np.random.default_rng(0)
    reps = [rng.normal(0.2, 0.01, size=400) for _ in range(10)]
    est, lo, hi = two_level_ci(reps, n_outer=500, seed=1)
    assert lo <= est <= hi


def test_positive_control_detects_plant():
    row = positive_control(0)
    reps = np.array(row["contrast_oracle_minus_raw"]["boot_reps"])
    lo, hi = np.percentile(reps, [2.5, 97.5])
    assert lo > 0
    assert row["accuracies"]["oracle20"] > row["accuracies"]["raw"]