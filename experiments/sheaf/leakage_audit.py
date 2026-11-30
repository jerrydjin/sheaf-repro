"""Leakage checks for sheaf falsification splits."""

from __future__ import annotations


def run_leakage_audit() -> dict:
    """Run train/val/test and fact-holdout leakage checks.

    TODO:
      - Wire reprokit.data.load_facts and verify no overlap across splits
      - Confirm PCA/whitening stats fit only on train
      - Assert sheaf_h0 maps do not see eval labels
      - Return {"leakage_audit_passed": bool, "details": [...]}
    """
    return {"leakage_audit_passed": False, "details": ["not implemented"]}


if __name__ == "__main__":
    report = run_leakage_audit()
    print(report)
