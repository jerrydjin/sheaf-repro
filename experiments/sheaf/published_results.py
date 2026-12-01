"""Project PR #3 runtime result JSON into the reprokit arm table.

Numbers are copied from ``accuracy_mean_sd`` and ``verdict``. Nothing here is
re-estimated. Percent fields are the stored fraction times 100, which is the
unit ``verdict_prereg.yaml`` margins use. ``source_fraction`` is the JSON value.
"""

from __future__ import annotations

from typing import Any

ARMS = ("M", "B0", "B1", "B2", "B3")


def project_runtime_result(raw: dict[str, Any], *, source: str) -> dict[str, Any]:
    """Map one whitening-harness result file onto reprokit's published-artifact shape."""
    stats = raw["accuracy_mean_sd"]
    verdict = raw["verdict"]
    arms: dict[str, dict[str, float]] = {}
    for arm in ARMS:
        fraction = float(stats[f"{arm}_mean"])
        sd = float(stats[f"{arm}_sd"])
        arms[arm] = {
            "mean": fraction * 100.0,
            "std": sd * 100.0,
            "source_fraction": fraction,
            "source_sd": sd,
        }
    return {
        "arms": arms,
        "source": source,
        "stored_verdict_label": verdict["verdict"],
        "stored_verdict_reason": verdict.get("reason", ""),
        "leace_implemented": False,
        "leace_placeholder": "LEACE_preserved_diagnostic_not_run",
        # The aggregate JSON dropped whitening_leakage_audit. Do not fill one in.
        "leakage_audit_passed": None,
    }
