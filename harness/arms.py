"""Full-state retrieval arms B0–B3 and ZCA whitening (train-only ε)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .retrieval_ext import retrieval_top1_masks, retrieval_with_basis_masks

EPS_FRACS = (1e-4, 1e-3, 1e-2, 1e-1)


@dataclass
class TrainStats:
    mean: np.ndarray
    std: np.ndarray
    zca_W: np.ndarray
    eps_chosen: float
    eps_grid: Dict[str, float]


def _train_activation_matrix(
    facts: Sequence[dict],
    train_ids: Sequence[int],
    H_by_prompt: Dict[str, np.ndarray],
    prompts: Sequence[str],
) -> np.ndarray:
    """Stack mean-pooled train-fact paraphrase activations (no test facts)."""
    rows: List[np.ndarray] = []
    prompt_to_row = {p: H_by_prompt[p] for p in prompts}
    for fid in train_ids:
        for expr in facts[fid]["expressions"]:
            if expr in prompt_to_row:
                rows.append(prompt_to_row[expr])
    if not rows:
        raise ValueError("no train activations found for statistics")
    return np.stack(rows, axis=0).astype(np.float32)


def zca_matrix(cov: np.ndarray, eps: float) -> np.ndarray:
    """ZCA whitening matrix W such that (x - μ) @ W is whitened."""
    d = cov.shape[0]
    cov_reg = cov + eps * np.eye(d, dtype=cov.dtype)
    u, s, _ = np.linalg.svd(cov_reg, full_matrices=False)
    return (u * (1.0 / np.sqrt(s + 1e-12))) @ u.T


def subsample_train_matrix(
    facts,
    train_ids: Sequence[int],
    prompt_to_row: Dict[str, np.ndarray],
    frac: float,
    seed: int,
) -> np.ndarray:
    if frac >= 0.999:
        return _train_activation_matrix_from_ids(facts, train_ids, prompt_to_row)
    rng = np.random.default_rng(seed + 501)
    n = max(1, int(round(len(train_ids) * frac)))
    sub = list(rng.choice(train_ids, size=min(n, len(train_ids)), replace=False))
    return _train_activation_matrix_from_ids(facts, sub, prompt_to_row)


def _train_activation_matrix_from_ids(facts, train_ids, prompt_to_row) -> np.ndarray:
    rows: List[np.ndarray] = []
    for fid in train_ids:
        for expr in facts[fid]["expressions"]:
            if expr in prompt_to_row:
                rows.append(prompt_to_row[expr])
    return np.stack(rows, axis=0).astype(np.float32)


def score_b3_eps_grid(
    queries: np.ndarray,
    centroids_pool: np.ndarray,
    query_fact_ids: np.ndarray,
    centroid_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]],
    train_X: np.ndarray,
    eps_ctx,
) -> Dict[str, float]:
    """Test accuracies for each pre-reg ε multiplier (train-only selection logged separately)."""
    mean = train_X.mean(axis=0)
    centered = train_X - mean
    n = max(centered.shape[0] - 1, 1)
    cov = (centered.T @ centered) / n
    d = cov.shape[0]
    trace = float(np.trace(cov))
    out: Dict[str, float] = {}
    for f in EPS_FRACS:
        eps = f * trace / d
        W = zca_matrix(cov, eps)
        st = TrainStats(mean, np.ones(d, dtype=np.float32), W, eps, {})
        acc, _ = score_full_state(
            queries, centroids_pool, query_fact_ids, centroid_fact_ids, restrict_to, "B3", st
        )
        out[f"eps_frac_{f}"] = float(acc)
        out[f"eps_value_{f:.0e}"] = float(eps)
    return out


def fit_train_stats(
    train_X: np.ndarray,
    *,
    select_eps_on: Optional[
        Tuple[
            np.ndarray,
            np.ndarray,
            np.ndarray,
            np.ndarray,
            Optional[Sequence[Sequence[int]]],
        ]
    ] = None,
) -> TrainStats:
    """Mean/std and ZCA; ε chosen by train-only hard retrieval when context given."""
    mean = train_X.mean(axis=0)
    centered = train_X - mean
    n = max(centered.shape[0] - 1, 1)
    cov = (centered.T @ centered) / n
    d = cov.shape[0]
    trace = float(np.trace(cov))
    eps_candidates = [f * trace / d for f in EPS_FRACS]
    eps_scores: Dict[str, float] = {}

    chosen = eps_candidates[0]
    best_acc = -1.0
    chosen_W = zca_matrix(cov, chosen)

    for eps in eps_candidates:
        W = zca_matrix(cov, eps)
        if select_eps_on is None:
            eps_scores[f"{eps:.6g}"] = float("nan")
            continue
        q, c, q_labels, c_ids, restrict = select_eps_on
        acc, _ = score_full_state(
            q,
            c,
            q_labels,
            c_ids,
            restrict,
            "B3",
            TrainStats(mean, np.ones(d, dtype=np.float32), W, eps, {}),
        )
        eps_scores[f"{eps:.6g}"] = acc
        if acc > best_acc:
            best_acc = acc
            chosen = eps
            chosen_W = W

    std = train_X.std(axis=0)
    std = np.where(std < 1e-8, 1.0, std)
    return TrainStats(mean=mean, std=std, zca_W=chosen_W, eps_chosen=chosen, eps_grid=eps_scores)


def transform_rows(X: np.ndarray, arm: str, stats: TrainStats) -> np.ndarray:
    if arm == "B0":
        return X
    if arm == "B1":
        return X - stats.mean
    if arm == "B2":
        return (X - stats.mean) / stats.std
    if arm == "B3":
        return (X - stats.mean) @ stats.zca_W
    raise ValueError(f"unknown arm {arm}")


def score_full_state(
    queries: np.ndarray,
    centroids_pool: np.ndarray,
    query_fact_ids: np.ndarray,
    centroid_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]],
    arm: str,
    stats: TrainStats,
    basis: Optional[np.ndarray] = None,
) -> Tuple[float, np.ndarray]:
    """Top-1 hard retrieval on full state (optional basis = None or H0)."""
    Q = transform_rows(queries, arm, stats)
    C = transform_rows(centroids_pool, arm, stats)
    return retrieval_with_basis_masks(
        Q, C, basis, centroid_fact_ids, query_fact_ids, restrict_to=restrict_to,
    )


def score_sheaf_m(
    queries: np.ndarray,
    centroids_pool: np.ndarray,
    query_fact_ids: np.ndarray,
    centroid_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]],
    h0_basis: np.ndarray,
) -> Tuple[float, np.ndarray]:
    return retrieval_with_basis_masks(
        queries, centroids_pool, h0_basis, centroid_fact_ids, query_fact_ids, restrict_to=restrict_to,
    )