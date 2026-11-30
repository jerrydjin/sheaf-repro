"""McNemar test for paired binary outcomes (vectorized discordant counts)."""

from __future__ import annotations

import numpy as np
from scipy.stats import binomtest
from scipy.stats import chi2 as chi2_dist


def mcnemar_pvalue(s1: np.ndarray, s2: np.ndarray) -> float:
    a = np.asarray(s1, dtype=np.int8).ravel()
    b = np.asarray(s2, dtype=np.int8).ravel()
    only_a = int(((a == 1) & (b == 0)).sum())
    only_b = int(((a == 0) & (b == 1)).sum())
    n_disc = only_a + only_b
    if n_disc == 0:
        return 1.0
    if n_disc < 25:
        return float(binomtest(only_a, n_disc, 0.5).pvalue)
    chi2 = (abs(only_a - only_b) - 1) ** 2 / n_disc
    return float(1 - chi2_dist.cdf(chi2, df=1))
