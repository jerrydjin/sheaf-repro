"""Diagnostics (not used for verdict): outlier dims, PCA-20, Rand-20."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .retrieval_ext import cosine_sim, retrieval_with_basis_masks


def dim_contribution_shares(queries: np.ndarray, centroids: np.ndarray, query_labels: np.ndarray) -> Dict[str, float]:
    """
    Fraction of the argmax cosine at each query attributable to top-k |q_i * c_i| dims (B0, raw).
    Averaged over queries.
    """
    sims = cosine_sim(queries, centroids)
    shares = {1: [], 5: [], 10: []}
    for q in range(len(query_labels)):
        c_idx = int(query_labels[q])
        contrib = np.abs(queries[q] * centroids[c_idx])
        total = contrib.sum() + 1e-12
        order = np.argsort(contrib)[::-1]
        for k in shares:
            shares[k].append(float(contrib[order[:k]].sum() / total))
    return {f"top{k}_dim_share": float(np.mean(v)) for k, v in shares.items()}


def drop_top_variance_dims(
    queries: np.ndarray,
    centroids_pool: np.ndarray,
    centroid_fact_ids: np.ndarray,
    query_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]],
    train_var: np.ndarray,
    k_drop: int,
) -> float:
    """B0 retrieval with top-k variance dimensions zeroed (variance from train only)."""
    order = np.argsort(train_var)[::-1]
    drop = order[:k_drop]
    q = queries.copy()
    c = centroids_pool.copy()
    q[:, drop] = 0.0
    c[:, drop] = 0.0
    acc, _ = retrieval_with_basis_masks(
        q, c, None, centroid_fact_ids, query_fact_ids, restrict_to=restrict_to,
    )
    return acc


def build_centroid_matrix(
    centroids_pool: np.ndarray,
    centroid_fact_ids: np.ndarray,
    query_fact_ids: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    unique_facts = np.unique(centroid_fact_ids)
    C = np.stack([centroids_pool[centroid_fact_ids == f].mean(axis=0) for f in unique_facts])
    fact_to_idx = {int(f): i for i, f in enumerate(unique_facts)}
    query_idx = np.array([fact_to_idx[int(f)] for f in query_fact_ids])
    centroids_for_diag = C[query_idx]
    return centroids_for_diag, query_idx