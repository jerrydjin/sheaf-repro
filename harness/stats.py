"""Bootstrap 95% CIs and McNemar for paired arms."""
from __future__ import annotations

from typing import Dict, Iterable, Tuple

import numpy as np
from scipy import stats


def bootstrap_ci(correct_mask: np.ndarray, n_resamples: int = 1000, seed: int = 0) -> Tuple[float, float, float]:
    """Percentile bootstrap CI over evaluated queries (boolean mask)."""
    idx = np.where(correct_mask)[0]
    neg = np.where(~correct_mask)[0]
    evaluated = np.concatenate([idx, neg])
    if evaluated.size == 0:
        return float("nan"), float("nan"), float("nan")
    vals = correct_mask[evaluated].astype(np.float64)
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_resamples):
        sample = rng.choice(vals, size=len(vals), replace=True)
        boots.append(sample.mean())
    boots_arr = np.array(boots)
    return float(vals.mean()), float(np.percentile(boots_arr, 2.5)), float(np.percentile(boots_arr, 97.5))


def mcnemar(mask_a: np.ndarray, mask_b: np.ndarray) -> Dict[str, float]:
    """McNemar exact test on paired query outcomes (both masks on same evaluated set)."""
    both = mask_a | mask_b
    a, b = mask_a[both], mask_b[both]
    b01 = int(np.sum(a & ~b))
    b10 = int(np.sum(~a & b))
    if b01 + b10 == 0:
        p = 1.0
    else:
        p = float(stats.binomtest(min(b01, b10), b01 + b10, 0.5).pvalue * (2 if b01 != b10 else 1))
        if b01 + b10 < 25:
            p = float(stats.binomtest(b01, b01 + b10, 0.5).pvalue)
    return {"b01_M_correct_B3_wrong": b01, "b10_M_wrong_B3_correct": b10, "p_value": p}


def summarize_seeds(per_seed: Iterable[Dict[str, float]]) -> Dict[str, float]:
    rows = list(per_seed)
    keys = rows[0].keys()
    out = {}
    for k in keys:
        vals = [r[k] for r in rows if k in r and not np.isnan(r[k])]
        if vals:
            out[f"{k}_mean"] = float(np.mean(vals))
            out[f"{k}_sd"] = float(np.std(vals, ddof=0))
    return out