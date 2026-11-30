"""Arm implementations — TODO: wire to vendor/gluing-lc retrieval utilities."""

from __future__ import annotations

# TODO: import from vendor.gluing-lc experiments.utils after PYTHONPATH includes vendor/
# M: sheafint fit_h0_pca / fit_h0_from_edges
# B3: whitened_pca_map (experiments.utils.baselines)
# B0/B1: identity / joint_pca_projection
# B2: fit_leace_eraser (placeholder → verdict inconclusive until implemented)

ARM_METHODS = {
    "M": "sheaf_h0",
    "B0": "identity",
    "B1": "pca_top",
    "B2": "leace",
    "B3": "whitened_pca",
}
