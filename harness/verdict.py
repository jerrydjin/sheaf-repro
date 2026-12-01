"""Pre-registered verdict lines (v1, 29 Nov 2026). Do not edit."""
from __future__ import annotations

from typing import Any, Dict, List, Optional


PAPER_M = 85.3
PAPER_B0 = 43.1


def _as_percent(x: float) -> float:
    """Accuracies are fractions in [0, 1]; paper targets are percent."""
    return x * 100.0 if x <= 1.0 else x


def reproduction_check(m_mean: float, b0_mean: float) -> str:
    m_mean = _as_percent(m_mean)
    b0_mean = _as_percent(b0_mean)
    m_ok = abs(m_mean - PAPER_M) <= 5.0
    b0_ok = abs(b0_mean - PAPER_B0) <= 5.0
    if m_ok and b0_ok:
        return "reproduced"
    if not m_ok:
        return "not_reproduced_M"
    return "not_reproduced_B0"


def primary_verdict(
    m_mean: float,
    b3_mean: float,
    m_ci: tuple[float, float, float],
    b3_ci: tuple[float, float, float],
) -> Dict[str, Any]:
    """
    Returns verdict label and reasoning per pre-registration §5.

    - Falsified-as-stated: B3 within 10 pts of M OR 95% CIs overlap
    - Claim holds: M − B3 > 20 with non-overlapping 95% CIs
    - Inconclusive: otherwise
    """
    m_mean = _as_percent(m_mean)
    b3_mean = _as_percent(b3_mean)
    _, m_lo, m_hi = m_ci
    _, b3_lo, b3_hi = b3_ci
    m_lo, m_hi, b3_lo, b3_hi = map(_as_percent, (m_lo, m_hi, b3_lo, b3_hi))
    ci_overlap = not (m_hi < b3_lo or b3_hi < m_lo)
    gap = m_mean - b3_mean
    gap_large = gap > 20.0
    cis_separated = m_hi < b3_lo or b3_hi < m_lo
    falsified = abs(b3_mean - m_mean) <= 10.0 or ci_overlap
    claim_holds = gap_large and cis_separated

    if falsified:
        label = "falsified_as_stated"
        reason = (
            "B3 mean within 10 pts of M or 95% CIs overlap "
            f"(M={m_mean:.2f}, B3={b3_mean:.2f}, gap={gap:.2f}, overlap={ci_overlap})"
        )
    elif claim_holds:
        label = "claim_holds"
        reason = f"M−B3={gap:.2f} > 20 with non-overlapping 95% CIs"
    else:
        label = "inconclusive"
        reason = f"gap={gap:.2f}, ci_overlap={ci_overlap}, separated={cis_separated}"

    return {
        "verdict": label,
        "reason": reason,
        "gap_M_minus_B3_pp": gap,
        "ci_overlap_M_B3": ci_overlap,
    }


def apply_verdict(
    m_mean: float,
    b0_mean: float,
    b3_mean: float,
    m_ci: tuple[float, float, float],
    b3_ci: tuple[float, float, float],
) -> Dict[str, Any]:
    out = primary_verdict(m_mean, b3_mean, m_ci, b3_ci)
    out["reproduction"] = reproduction_check(m_mean, b0_mean)
    out["paper_numbers"] = {"M_H0_20d": PAPER_M, "B0_Full": PAPER_B0}
    out["ours_means_across_seeds_pct"] = {
        "M": _as_percent(m_mean),
        "B0": _as_percent(b0_mean),
        "B3": _as_percent(b3_mean),
    }
    return out