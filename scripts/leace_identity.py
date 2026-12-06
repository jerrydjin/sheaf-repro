#!/usr/bin/env python3
"""Show why the paper's LEACE baseline is the identity. Standard library only.

Reads the stored per-seed JSON. Does not load a model and does not refit LEACE.
The cause is the official label construction, cited below.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "3b5f5b613c469ca54efb5a871ae8f3bf03a162d8"
CAUSE = (
    "Cause: vendor/gluing-lc/experiments/utils/leace.py:17-19 "
    f"at {UPSTREAM}. z=0 is a permutation of the same rows as z=1. "
    "Called from vendor/gluing-lc/experiments/retrieval.py:73. "
    "concept-erasure 0.2.4 concept_erasure/leace.py:203 zeros singular values "
    "that are not greater than svd_tol (default 0.01, line 96)."
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def v2_seed_diags(root: Path = ROOT) -> list[dict]:
    rows = []
    for path in sorted((root / "runtime/v2_leace").glob("*/*.json")):
        if path.name == "summary.json":
            continue
        diag = _load(path)["leace_diag"]
        paper = diag["paper_eraser_on_queries"]
        rows.append(
            {
                "file": str(path.relative_to(root)),
                "max_rel_change": paper["max_rel_change"],
                "mean_rel_change": paper["mean_rel_change"],
                "erased_numerical_rank": paper["erased_numerical_rank"],
                "class_mean_gap_rel": diag["paper_labels_class_mean_gap_rel"],
                "agree_with_b0": diag["agree_LEACE_full_vs_B0"],
            }
        )
    return rows


def later_identity(root: Path = ROOT) -> list[tuple[str, str, float, float]]:
    out = []
    for protocol, path in (
        ("v3", root / "runtime/v3_table2/summary.json"),
        ("v3b", root / "runtime/v3b_gated/summary.json"),
    ):
        summary = _load(path)
        for model in summary["models"].values():
            for split in ("confirmatory", "holdout"):
                ident = model[split]["leace_identity"]
                out.append(
                    (
                        protocol,
                        f"{model['label']} {split}",
                        float(ident["max_rel_change"]),
                        float(ident["min_agree_with_B0"]),
                    )
                )
    return out


def main() -> int:
    rows = v2_seed_diags()
    if not rows:
        print("No v2 LEACE seed JSON found.", file=sys.stderr)
        return 1
    summary = _load(ROOT / "runtime/v2_leace/summary.json")
    check = summary["gpt2_paper_leace_check"]
    max_change = max(row["max_rel_change"] for row in rows)
    max_rank = max(row["erased_numerical_rank"] for row in rows)
    max_gap = max(row["class_mean_gap_rel"] for row in rows)
    min_agree = min(row["agree_with_b0"] for row in rows)
    print(CAUSE)
    print(
        f"GPT-2 LEACE-full confirmatory mean {check['ours_mean_pp']:.2f} "
        f"vs paper {check['paper_pp']:.1f} "
        f"(CI covers 43.1: {check['ci_covers_43.1']})."
    )
    print(
        f"v2 LEACE seeds: {len(rows)}. "
        f"max relative eraser change {max_change:.1f}, "
        f"max erased numerical rank {max_rank}, "
        f"max relative class-mean gap {max_gap:.3e}, "
        f"min item agreement with raw {min_agree:.1f}."
    )
    later = later_identity()
    later_change = max(item[2] for item in later)
    later_agree = min(item[3] for item in later)
    print(
        f"v3 and v3b stored leace_identity: {len(later)} model-splits, "
        f"max relative change {later_change:.1f}, "
        f"min agreement with raw {later_agree:.1f}."
    )
    if max_change != 0.0 or max_rank != 0 or min_agree != 1.0 or later_change != 0.0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
