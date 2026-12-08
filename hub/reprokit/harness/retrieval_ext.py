"""Per-query retrieval masks for bootstrap and McNemar."""
from typing import Optional, Sequence, Tuple

import numpy as np


def cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a_n = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-10)
    b_n = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-10)
    return a_n @ b_n.T


def retrieval_top1_masks(
    centroids: np.ndarray,
    queries: np.ndarray,
    query_labels: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]] = None,
) -> Tuple[float, np.ndarray]:
    sims = cosine_sim(queries, centroids)
    n = len(query_labels)
    correct = np.zeros(n, dtype=bool)
    if restrict_to is None:
        preds = np.argmax(sims, axis=1)
        correct = preds == query_labels
        return float(correct.mean()), correct

    eval_mask = np.zeros(n, dtype=bool)
    for q in range(n):
        cands = restrict_to[q]
        if len(cands) <= 1:
            continue
        eval_mask[q] = True
        pred_local = int(np.argmax(sims[q, cands]))
        correct[q] = cands[pred_local] == query_labels[q]
    n_eval = int(eval_mask.sum())
    acc = float(correct[eval_mask].sum() / max(n_eval, 1))
    return acc, correct & eval_mask


def retrieval_with_basis_masks(
    H_query: np.ndarray,
    H_centroid_pool: np.ndarray,
    basis: Optional[np.ndarray],
    centroid_fact_ids: np.ndarray,
    query_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]] = None,
) -> Tuple[float, np.ndarray]:
    if basis is not None:
        Q = H_query @ basis
        C = H_centroid_pool @ basis
    else:
        Q, C = H_query, H_centroid_pool

    unique_facts = np.unique(centroid_fact_ids)
    centroids = np.stack([C[centroid_fact_ids == f].mean(axis=0) for f in unique_facts])
    fact_to_idx = {int(f): i for i, f in enumerate(unique_facts)}
    query_idx = np.array([fact_to_idx[int(f)] for f in query_fact_ids])

    restrict_idx = None
    if restrict_to is not None:
        restrict_idx = [
            [fact_to_idx[int(f)] for f in cand_facts if int(f) in fact_to_idx]
            for cand_facts in restrict_to
        ]
    return retrieval_top1_masks(centroids, Q, query_idx, restrict_idx)