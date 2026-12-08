"""Project PR #3 runtime result JSON into the reprokit arm table.

Numbers are copied from ``accuracy_mean_sd`` and ``verdict``. Nothing here is
re-estimated. Percent fields are the stored fraction times 100, which is the
unit ``verdict_prereg.yaml`` margins use. ``source_fraction`` is the JSON value.
"""

from __future__ import annotations

import json
from pathlib import Path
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


TABLE2_ORDER = (
    "GPT-2",
    "Phi-2",
    "Mistral-7B",
    "OLMo-2-7B",
    "Qwen-2.5-7B",
    "Gemma-2-9B",
    "Llama-2-7B",
    "Llama-3-8B",
)


def _contrast_pp(block: dict[str, Any]) -> tuple[float, float, float]:
    if "contrasts" in block:
        node = block["contrasts"]["B3_full_minus_M"]
    else:
        node = block["B3_full_minus_M"]
    if "estimate_pp" in node:
        lo, hi = node["ci95_pp"]
        return float(node["estimate_pp"]), float(lo), float(hi)
    lo, hi = node["ci95"]
    return float(node["estimate"]) * 100.0, float(lo) * 100.0, float(hi) * 100.0


def project_table2(root: Path, *, source: str) -> dict[str, Any]:
    """Stored full-ZCA minus sheaf for all eight Table 2 models. No refit."""
    v2 = json.loads((root / "runtime/v2/summary.json").read_text(encoding="utf-8"))
    v3 = json.loads((root / "runtime/v3_table2/summary.json").read_text(encoding="utf-8"))
    v3b = json.loads((root / "runtime/v3b_gated/summary.json").read_text(encoding="utf-8"))
    if str(v2["frozen_sha256"]) != V2_FROZEN_SHA256:
        raise ValueError("v2 summary frozen_sha256 does not match the v2 replay")

    rows: dict[str, dict[str, tuple[float, float, float]]] = {}
    gpt = v2["models"]["gpt2"]
    rows["GPT-2"] = {
        "confirmatory": _contrast_pp(gpt),
        "holdout": _contrast_pp(v2["holdout"]["gpt2"]),
    }
    for summary in (v3, v3b):
        for model in summary["models"].values():
            rows[model["label"]] = {
                split: _contrast_pp(model[split]) for split in ("confirmatory", "holdout")
            }
    missing = [label for label in TABLE2_ORDER if label not in rows]
    if missing:
        raise ValueError(f"Table 2 summaries are missing {missing}")

    lines = ["Full ZCA minus sheaf, stored, eight Table 2 models (percentage points):"]
    for label in TABLE2_ORDER:
        for split in ("confirmatory", "holdout"):
            est, lo, hi = rows[label][split]
            lines.append(f"  {split} {label}: {est:.2f} [{lo:.2f}, {hi:.2f}]")
    return {
        "protocol": "table2",
        "arms": {},
        "source": source,
        "stored_verdict_label": "replayed",
        "stored_verdict_reason": (
            "eight Table 2 models, stored full-ZCA minus sheaf; not a new estimate"
        ),
        "b3_full_minus_m": {
            label: {
                split: {"estimate_pp": rows[label][split][0]}
                for split in ("confirmatory", "holdout")
            }
            for label in TABLE2_ORDER
        },
        "ci_report": "\n".join(lines),
        "leace_implemented": False,
        "leace_placeholder": "LEACE_preserved_diagnostic_not_run",
        "leakage_audit_passed": None,
        "leakage_note": (
            "This replay reads the v2, v3, and v3b summary files. "
            "It does not load a LEACE accuracy; those are in "
            "runtime/v2_leace and the v3 summaries."
        ),
    }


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
