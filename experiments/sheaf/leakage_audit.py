"""Thin adapter over the real train-only leakage audit.

The check itself is ``harness.leakage_audit.audit_train_stats_source``.
PR #3's published result JSON does not store an audit record, so calling this
with no fit rows does not invent a pass or a fail.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from harness.leakage_audit import audit_train_stats_source


def run_leakage_audit(
    facts: list[dict] | None = None,
    train_ids: Iterable[int] | None = None,
    test_ids: Iterable[int] | None = None,
    prompt_to_row: Mapping[str, object] | None = None,
    rows_used_for_fit: list[str] | None = None,
) -> dict[str, object]:
    """Run the real audit when fit rows are supplied.

    Without those inputs there is nothing stored to replay, so the result is
    ``leakage_audit_passed: None`` rather than a fabricated boolean.
    """
    missing = (
        facts is None
        or train_ids is None
        or test_ids is None
        or prompt_to_row is None
        or rows_used_for_fit is None
    )
    if missing:
        return {
            "leakage_audit_passed": None,
            "details": [
                "No leakage record is stored in the runtime result JSON. "
                "Pass facts, train_ids, test_ids, prompt_to_row, and rows_used_for_fit "
                "to call harness.leakage_audit.audit_train_stats_source."
            ],
        }
    assert facts is not None
    assert train_ids is not None
    assert test_ids is not None
    assert prompt_to_row is not None
    assert rows_used_for_fit is not None
    report = audit_train_stats_source(
        facts,
        list(train_ids),
        list(test_ids),
        dict(prompt_to_row),
        rows_used_for_fit,
    )
    return {"leakage_audit_passed": bool(report["passed"]), "details": [report]}


if __name__ == "__main__":
    print(run_leakage_audit())
