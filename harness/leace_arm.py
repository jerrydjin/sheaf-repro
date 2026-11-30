"""LEACE preserved-subspace diagnostic.

Pre-registration arm B2 is per-dimension z-score (harness/arms.py), not LEACE.
The public sheaf-repro stub (experiments/sheaf/arms.py on PR #1) labels B2 as
``leace``; that mapping is wrong for this protocol. Call ``score_leace_preserved``
as an extra diagnostic. It does not enter the verdict.
"""
from __future__ import annotations

import sys
from typing import Optional, Sequence, Tuple

import numpy as np
import torch

from harness.paths import EXPERIMENTS, VENDOR
from harness.retrieval_ext import retrieval_with_basis_masks

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from utils.leace import fit_leace_eraser  # noqa: E402


def score_leace_preserved(
    train_pairs_a: np.ndarray,
    queries: np.ndarray,
    centroids_pool: np.ndarray,
    query_fact_ids: np.ndarray,
    centroid_fact_ids: np.ndarray,
    restrict_to: Optional[Sequence[Sequence[int]]],
    seed: int,
) -> Tuple[float, np.ndarray]:
    """Fit LEACE on train-pair activations only; score held-out hard retrieval."""
    eraser = fit_leace_eraser(torch.from_numpy(train_pairs_a.astype(np.float32)), seed)
    q = eraser(torch.from_numpy(queries.astype(np.float32))).detach().cpu().numpy()
    c = eraser(torch.from_numpy(centroids_pool.astype(np.float32))).detach().cpu().numpy()
    return retrieval_with_basis_masks(
        q, c, None, centroid_fact_ids, query_fact_ids, restrict_to=restrict_to,
    )