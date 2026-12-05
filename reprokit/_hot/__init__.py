"""Optional Rust extension (reprokit_hot); falls back to NumPy if not built."""

from __future__ import annotations

import numpy as np

try:
    from reprokit_hot import bootstrap_means_rs  # type: ignore[attr-defined]
except ImportError:
    bootstrap_means_rs = None  # type: ignore[assignment]


def bootstrap_means(values: np.ndarray, n_boot: int, seed: int) -> np.ndarray:
    if bootstrap_means_rs is not None:
        return np.asarray(bootstrap_means_rs(values.astype(np.float64), n_boot, seed))
    from reprokit.stats.bootstrap import vectorized_bootstrap_means

    return vectorized_bootstrap_means(values, n_boot=n_boot, seed=seed)
