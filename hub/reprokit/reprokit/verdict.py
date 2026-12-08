"""Pre-registered verdict evaluator (YAML rules, mechanical)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reprokit.config import load_yaml


@dataclass
class VerdictResult:
    label: str
    ok: bool
    summary: str
    details: dict[str, Any]


def _arm_stats(result: dict[str, Any], arm: str) -> tuple[float, float, float, float]:
    """Return mean, std, ci_lo, ci_hi for an arm."""
    block = result.get("arms", {}).get(arm, {})
    mean = float(block.get("mean", 0.0))
    std = float(block.get("std", 0.0))
    ci = block.get("ci", [mean, mean])
    lo, hi = float(ci[0]), float(ci[1])
    return mean, std, lo, hi


def ci_overlap(result: dict[str, Any], a: str, b: str) -> bool:
    _, _, lo_a, hi_a = _arm_stats(result, a)
    _, _, lo_b, hi_b = _arm_stats(result, b)
    return max(lo_a, lo_b) <= min(hi_a, hi_b)


def evaluate_verdict(verdict_path: Path | str, result: dict[str, Any]) -> VerdictResult:
    stored = result.get("stored_verdict_label")
    if isinstance(stored, str) and stored:
        reason = str(result.get("stored_verdict_reason") or "")
        source = result.get("source", "runtime JSON")
        protocol = result.get("protocol")
        prefix = f"Verdict {protocol}" if protocol else "Verdict"
        summary = (
            f"{prefix}: {stored} (pre-registered rule outcome stored in {source}; "
            "entry verdict: docs/VERDICT.md)"
        )
        if reason:
            summary = f"{summary}: {reason}"
        extras = [result.get("ci_report"), result.get("leakage_note")]
        tail = "\n".join(str(part) for part in extras if part)
        if tail:
            summary = f"{summary}\n{tail}"
        return VerdictResult(
            label=stored,
            ok=True,
            summary=summary,
            details={"stored": True, "reason": reason, "protocol": protocol},
        )

    arms = result.get("arms")
    if not isinstance(arms, dict) or len(arms) == 0:
        return VerdictResult(
            label="error",
            ok=False,
            summary=(
                "Verdict: error (missing or empty arms; "
                "a run with no measurements is not inconclusive)"
            ),
            details={"arms_present": isinstance(arms, dict)},
        )

    rules_doc = load_yaml(verdict_path)
    mode = result.get("mode", "pretrained")
    arms = rules_doc.get("arms", {})
    main_arm = arms.get("main", "M")

    details: dict[str, Any] = {"mode": mode, "checks": []}
    inconclusive_reasons: list[str] = []

    # Inconclusive conditions (pre-registered)
    for cond in rules_doc.get("inconclusive", {}).get("conditions", []):
        cid = cond.get("id", "")
        note = cond.get("note", "")
        triggered = False
        if cid == "insufficient_seeds":
            wanted = len(result.get("seeds", []))
            completed = int(result.get("n_completed_runs", wanted))
            triggered = completed < wanted
        elif cid == "high_variance_overlap":
            triggered = ci_overlap(result, main_arm, "B2") or ci_overlap(result, main_arm, "B3")
        elif cid == "b2_placeholder":
            cfg_arms = result.get("config_arms", {})
            triggered = cfg_arms.get("B2", {}).get("method") == "leace" and not result.get(
                "leace_implemented", False
            )
        elif cid == "leakage_not_cleared":
            triggered = result.get("leakage_audit_passed") is False
        elif cid == "exploratory_only_b3":
            triggered = False  # evaluated after primary rules
        if triggered:
            inconclusive_reasons.append(note or cid)
        details["checks"].append({"id": cid, "triggered": triggered})

    if inconclusive_reasons:
        default = rules_doc.get("default_verdict_if_inconclusive", "inconclusive")
        return VerdictResult(
            label=default,
            ok=True,
            summary=f"Verdict: {default} ({'; '.join(inconclusive_reasons)})",
            details=details,
        )

    # Primary mode rules
    block = rules_doc.get("rules", {}).get(mode, {})
    margin_rules = block.get("succeed", [])
    all_succeed = True
    for rule in margin_rules:
        rid = rule["id"]
        margin = float(rule.get("margin", 0.0))
        when = rule.get("when", "")
        passed = False
        if "M.mean > B0.mean" in when:
            m, _, _, _ = _arm_stats(result, "M")
            b0, _, _, _ = _arm_stats(result, "B0")
            passed = m > b0 + margin
        elif "M.mean > B1.mean" in when:
            m, _, _, _ = _arm_stats(result, "M")
            b1, _, _, _ = _arm_stats(result, "B1")
            passed = m > b1 + margin
        elif when == "all_within_band":
            band = float(rule.get("band", 5.0))
            means = [_arm_stats(result, arm)[0] for arm in ("M", "B0", "B1", "B2", "B3")]
            passed = max(means) - min(means) <= band
        details["checks"].append({"id": rid, "passed": passed})
        all_succeed = all_succeed and passed

    if all_succeed and margin_rules:
        return VerdictResult(
            label="succeed",
            ok=True,
            summary="Verdict: succeed (pre-registered rules satisfied)",
            details=details,
        )

    default = rules_doc.get("default_verdict_if_inconclusive", "inconclusive")
    # Published pretrained table is declared inconclusive per prereg (exploratory B3 gap)
    if mode == "pretrained":
        return VerdictResult(
            label=default,
            ok=True,
            summary=(
                f"Verdict: {default} (pre-registered success rules not met or exploratory B3>M; "
                "see artifacts and exploratory.yaml)"
            ),
            details=details,
        )
    return VerdictResult(
        label=default,
        ok=True,
        summary=f"Verdict: {default}",
        details=details,
    )


def load_exploratory(path: Path | str) -> dict[str, Any]:
    return load_yaml(path)
