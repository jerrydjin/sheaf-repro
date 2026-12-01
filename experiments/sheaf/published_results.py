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
        "protocol": "v1",
        "arms": arms,
        "source": source,
        "stored_verdict_label": verdict["verdict"],
        "stored_verdict_reason": verdict.get("reason", ""),
        "leace_implemented": False,
        "leace_placeholder": "LEACE_preserved_diagnostic_not_run",
        # The aggregate JSON dropped whitening_leakage_audit. Do not fill one in.
        "leakage_audit_passed": None,
    }


# docs/FALSIFICATION.md reads this aggregate. Confirmatory contrasts are
# ``models``; hold-out contrasts are ``holdout``. Both use this frozen config.
V2_FROZEN_SHA256 = "12956d382d43a023a3dc74d8dcc3e80d550e73cf65831e5cd96e2abbee816ab7"
V2_LEAKAGE_NOTE = (
    "v2 summary JSON has no leakage-audit record; leakage_audit_passed left unset."
)


def _b3_full_minus_m(block: dict[str, Any]) -> dict[str, Any]:
    if "B3_full_minus_M" in block:
        contrast = block["B3_full_minus_M"]
    else:
        contrast = block["contrasts"]["B3_full_minus_M"]
    return dict(contrast)


def format_b3_full_minus_m(table: dict[str, Any]) -> str:
    """Percentage-point display of stored paired CIs. Not a new estimate."""
    lines = ["B3 full − M paired CIs (stored, percentage points):"]
    for split in ("confirmatory", "holdout"):
        rows = table.get(split) or {}
        for model, row in rows.items():
            estimate = float(row["estimate"])
            lo, hi = row["ci95"]
            lines.append(
                f"  {split} {model}: {estimate * 100:.2f} "
                f"[{float(lo) * 100:.2f}, {float(hi) * 100:.2f}]"
            )
    return "\n".join(lines)


def project_v2_summary(raw: dict[str, Any], *, source: str) -> dict[str, Any]:
    """Replay the v2 confirmatory and hold-out aggregate. Do not recompute CIs."""
    frozen = str(raw["frozen_sha256"])
    if frozen != V2_FROZEN_SHA256:
        raise ValueError(f"v2 summary frozen_sha256 is {frozen}, expected {V2_FROZEN_SHA256}")
    confirmatory = {
        model: _b3_full_minus_m(block) for model, block in raw["models"].items()
    }
    holdout = {
        model: _b3_full_minus_m(block) for model, block in raw["holdout"].items()
    }
    contrasts = {"confirmatory": confirmatory, "holdout": holdout}
    return {
        "protocol": "v2",
        "arms": {},
        "source": source,
        "frozen_sha256": frozen,
        "stored_verdict_label": raw["verdict_v2"],
        "stored_verdict_reason": raw.get("reason", ""),
        "v1_verdict_on_record": raw.get("v1_verdict_on_record"),
        "b3_full_minus_m": contrasts,
        "ci_report": format_b3_full_minus_m(contrasts),
        "leace_implemented": False,
        "leace_placeholder": "LEACE_preserved_diagnostic_not_run",
        "leakage_audit_passed": None,
        "leakage_note": V2_LEAKAGE_NOTE,
    }
