"""Vectorized bootstrap CIs (index-matrix resampling, no Python loops over draws)."""

from __future__ import annotations

import numpy as np


def vectorized_bootstrap_means(
    values: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> np.ndarray:
    """Return shape (n_boot,) of bootstrap sample means.

    ``values`` is 1-D float array of length n.
    """
    arr = np.asarray(values, dtype=np.float64).ravel()
    n = arr.shape[0]
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    return arr[idx].mean(axis=1)


def bootstrap_ci(
    values: np.ndarray | list[float],
    n_boot: int = 2000,
    ci: float = 0.95,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Bootstrap mean and percentile CI. Returns (mean, lo, hi)."""
    arr = np.asarray(values, dtype=np.float64).ravel()
    n = arr.shape[0]
    if n == 0:
        return 0.0, 0.0, 0.0
    boot = vectorized_bootstrap_means(arr, n_boot=n_boot, seed=seed)
    alpha = (1 - ci) / 2
    lo = float(np.percentile(boot, alpha * 100))
    hi = float(np.percentile(boot, (1 - alpha) * 100))
    return float(arr.mean()), lo, hi
