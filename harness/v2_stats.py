"""v2 paired bootstrap, McNemar, Cohen's h, Holm. Decision rules live in docs/PREREG_v2.md."""
from __future__ import annotations

from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
from scipy import stats


def eval_mask(n: int, restrict) -> np.ndarray:
    if restrict is None:
        return np.ones(n, dtype=bool)
    return np.array([len(c) > 1 for c in restrict], dtype=bool)


def chance_rate(restrict) -> float:
    sizes = [len(c) for c in restrict if len(c) > 1]
    if not sizes:
        return float("nan")
    return float(np.mean([1.0 / s for s in sizes]))


def item_bootstrap_diffs(
    correct_a: np.ndarray,
    correct_b: np.ndarray,
    evaluated: np.ndarray,
    n_resamples: int = 2000,
    seed: int = 0,
) -> np.ndarray:
    """Bootstrap replicates of mean(1[A]-1[B]) on evaluated items. A minus B."""
    diff = correct_a[evaluated].astype(np.float64) - correct_b[evaluated].astype(np.float64)
    if diff.size == 0:
        return np.full(n_resamples, np.nan)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, diff.size, size=(n_resamples, diff.size))
    return diff[idx].mean(axis=1)


def two_level_ci(
    seed_replicates: Sequence[np.ndarray],
    n_outer: int = 5000,
    seed: int = 2026,
) -> Tuple[float, float, float]:
    """Mean of seed means, CI from one draw per seed's item-bootstrap vector."""
    reps = [np.asarray(r, dtype=np.float64) for r in seed_replicates if len(r)]
    if not reps:
        return float("nan"), float("nan"), float("nan")
    estimate = float(np.mean([r.mean() for r in reps]))
    rng = np.random.default_rng(seed)
    draws = np.empty(n_outer, dtype=np.float64)
    for i in range(n_outer):
        draws[i] = np.mean([r[int(rng.integers(0, r.size))] for r in reps])
    return estimate, float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def mcnemar_exact(correct_a: np.ndarray, correct_b: np.ndarray, evaluated: np.ndarray) -> Dict[str, float]:
    a = correct_a[evaluated]
    b = correct_b[evaluated]
    b01 = int(np.sum(a & ~b))
    b10 = int(np.sum(~a & b))
    n = b01 + b10
    p = 1.0 if n == 0 else float(stats.binomtest(b01, n, 0.5).pvalue)
    return {"b01_a_only": b01, "b10_b_only": b10, "p_value": p}


def cohens_h(p_a: float, p_b: float) -> float:
    p_a = float(np.clip(p_a, 0.0, 1.0))
    p_b = float(np.clip(p_b, 0.0, 1.0))
    return float(2 * np.arcsin(np.sqrt(p_a)) - 2 * np.arcsin(np.sqrt(p_b)))


def holm(p_values: Sequence[float]) -> List[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    adj = np.ones(m, dtype=np.float64)
    running = 0.0
    for rank, idx in enumerate(order):
        raw = (m - rank) * float(p_values[idx])
        running = max(running, min(1.0, raw))
        adj[idx] = running
    return [float(x) for x in adj]


def accuracy_on(correct: np.ndarray, evaluated: np.ndarray) -> float:
    n = int(evaluated.sum())
    if n == 0:
        return float("nan")
    return float(correct[evaluated].sum() / n)