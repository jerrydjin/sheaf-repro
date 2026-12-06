"""Thin adapters over the real whitening harness (sheaf-core, PR #3).

Do not reimplement the arms. B2 in that protocol is per-dimension z-score
(`harness.arms.transform_rows`), not LEACE. The LEACE diagnostic callable is
present, but no runtime JSON stores a LEACE accuracy, so that number stays a
named placeholder.
"""

from __future__ import annotations

from harness.arms import TrainStats, transform_rows

# Method names for the real arms. B2 is z-score, matching harness/arms.py.
ARM_METHODS = {
    "M": "sheaf_h0",
    "B0": "identity",
    "B1": "center",
    "B2": "per_dim_zscore",
    "B3": "zca",
}

# LEACE was never recorded in PR #3's runtime result JSON. Do not invent one.
LEACE_PRESERVED_DIAGNOSTIC_NOT_RUN = {
    "name": "LEACE_preserved_diagnostic_not_run",
    "callable": "harness.leace_arm.score_leace_preserved",
    "stored_accuracy": None,
    "reason": (
        "harness/leace_arm.py defines score_leace_preserved, and run_seed calls it "
        "as a diagnostic that is not a verdict arm. None of the published runtime "
        "result JSON files contain a LEACE accuracy. B2 remains per-dim z-score."
    ),
}


def apply_b2(x, stats: TrainStats):
    """Per-dimension z-score. Delegates to the real ``transform_rows(..., "B2")``."""
    return transform_rows(x, "B2", stats)
