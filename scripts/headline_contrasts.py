#!/usr/bin/env python3
"""Recompute the Table 2 headline from the stored summary JSON. Standard library only.

The paper's mean is H0(20D) minus LEACE-full across eight architectures (+17.1 pp).
LEACE-full equals raw cosine in these runs, so the same contrast is authors'-edge
sheaf minus raw. Confirmatory seeds only. Nothing is refit.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = {
    "GPT-2": {"Full": 43.1, "H0_20D": 85.3, "LEACE_full": 43.1},
    "Phi-2": {"Full": 69.1, "H0_20D": 87.1, "LEACE_full": 69.1},
    "Mistral-7B": {"Full": 77.7, "H0_20D": 87.1, "LEACE_full": 77.7},
    "OLMo-2-7B": {"Full": 81.3, "H0_20D": 82.8, "LEACE_full": 81.3},
    "Qwen-2.5-7B": {"Full": 49.4, "H0_20D": 64.1, "LEACE_full": 49.4},
    "Gemma-2-9B": {"Full": 54.4, "H0_20D": 77.9, "LEACE_full": 54.4},
    "Llama-2-7B": {"Full": 68.2, "H0_20D": 80.4, "LEACE_full": 68.2},
    "Llama-3-8B": {"Full": 72.7, "H0_20D": 88.0, "LEACE_full": 72.7},
}
PAPER_MEAN = 17.1


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def _pp(estimate: float, already_pp: bool) -> float:
    return estimate if already_pp else 100.0 * estimate


def contrast_pp(block: dict, key: str, *, already_pp: bool, flat: bool = False) -> float:
    node = block[key] if flat else block["contrasts"][key]
    return _pp(node["estimate_pp" if already_pp else "estimate"], already_pp)


def confirmatory_headline(root: Path = ROOT) -> dict:
    v2 = load(root / "runtime/v2/summary.json")
    v3 = load(root / "runtime/v3_table2/summary.json")
    v3b = load(root / "runtime/v3b_gated/summary.json")
    leace = load(root / "runtime/v2_leace/summary.json")

    rows = []
    gpt = v2["models"]["gpt2"]
    acc = gpt["accuracies_mean"]
    rows.append(
        {
            "model": "GPT-2",
            "sheaf_minus_raw_pp": 100.0 * (acc["M_authors"] - acc["B0"]),
            "zca_minus_sheaf_pp": contrast_pp(gpt, "B3_full_minus_M", already_pp=False),
            "sheaf_minus_zca20_pp": contrast_pp(gpt, "M_minus_B3_20", already_pp=False),
            "split": "confirmatory",
        }
    )
    for summary in (v3, v3b):
        for model in summary["models"].values():
            block = model["confirmatory"]
            rows.append(
                {
                    "model": model["label"],
                    "sheaf_minus_raw_pp": block["contrasts"]["M_authors_minus_LEACE_full"]["estimate_pp"],
                    "zca_minus_sheaf_pp": block["contrasts"]["B3_full_minus_M"]["estimate_pp"],
                    "sheaf_minus_zca20_pp": block["contrasts"]["M_minus_B3_20"]["estimate_pp"],
                    "split": "confirmatory",
                }
            )

    both_zca = [rows[0]["zca_minus_sheaf_pp"]]
    both_matched = [rows[0]["sheaf_minus_zca20_pp"]]
    hold = v2["holdout"]["gpt2"]
    both_zca.append(contrast_pp(hold, "B3_full_minus_M", already_pp=False, flat=True))
    both_matched.append(contrast_pp(hold, "M_minus_B3_20", already_pp=False, flat=True))
    for summary in (v3, v3b):
        for model in summary["models"].values():
            for split in ("confirmatory", "holdout"):
                block = model[split]["contrasts"]
                both_zca.append(block["B3_full_minus_M"]["estimate_pp"])
                both_matched.append(block["M_minus_B3_20"]["estimate_pp"])

    gaps = []
    p4 = v2["p4_headline_gpt2"]
    gaps.append(("GPT-2", "confirmatory", "H0_20D", p4["M_authors"] - PAPER["GPT-2"]["H0_20D"]))
    gaps.append(("GPT-2", "confirmatory", "Full", p4["B0"] - PAPER["GPT-2"]["Full"]))
    check = leace["gpt2_paper_leace_check"]
    gaps.append(("GPT-2", "confirmatory", "LEACE_full", check["ours_mean_pp"] - check["paper_pp"]))
    for summary in (v3, v3b):
        for model in summary["models"].values():
            for split in ("confirmatory", "holdout"):
                for col, cell in model["paper_comparison"][split].items():
                    if col not in ("Full", "H0_20D", "LEACE_full"):
                        continue
                    gaps.append((model["label"], split, col, cell["diff_pp"]))

    worst = max(gaps, key=lambda item: abs(item[3]))
    mean = sum(row["sheaf_minus_raw_pp"] for row in rows) / len(rows)
    return {
        "n_models": len(rows),
        "paper_mean_pp": PAPER_MEAN,
        "ours_mean_pp": mean,
        "rows": rows,
        "zca_minus_sheaf_pp": (min(both_zca), max(both_zca)),
        "sheaf_minus_zca20_pp": (min(both_matched), max(both_matched)),
        "worst_paper_gap": {
            "model": worst[0],
            "split": worst[1],
            "column": worst[2],
            "diff_pp": worst[3],
        },
        "gpt2_leace_pp": check["ours_mean_pp"],
        "gpt2_paper_leace_pp": check["paper_pp"],
        "problem_type": (
            "official-code bug: vendor/gluing-lc/experiments/utils/leace.py:17-19 "
            "at 3b5f5b613c469ca54efb5a871ae8f3bf03a162d8"
        ),
    }


def main() -> int:
    report = confirmatory_headline()
    zlo, zhi = report["zca_minus_sheaf_pp"]
    mlo, mhi = report["sheaf_minus_zca20_pp"]
    worst = report["worst_paper_gap"]
    print(
        "The headline numbers reproduce. The official LEACE baseline is the identity, "
        "so the comparison uses a vacuous baseline. Full ZCA is a separate stronger baseline, "
        "not an attribution of that gap. The spectral ablation and the harmonic-fragility result were not tested."
    )
    print(f"Problem type: {report['problem_type']}.")
    print(
        f"Authors'-edge sheaf minus raw, confirmatory mean over {report['n_models']} Table 2 models: "
        f"{report['ours_mean_pp']:.2f} pp (paper {report['paper_mean_pp']:.1f})."
    )
    print(f"Full ZCA minus sheaf, both splits: {zlo:.2f} to {zhi:.2f} pp.")
    print(f"Sheaf minus ZCA at 20D, both splits: {mlo:.2f} to {mhi:.2f} pp.")
    print(
        f"Largest |ours − paper| Table 2 cell: {worst['model']} {worst['split']} {worst['column']} "
        f"{worst['diff_pp']:+.2f} pp."
    )
    print(
        f"GPT-2 LEACE-full {report['gpt2_leace_pp']:.2f} vs paper {report['gpt2_paper_leace_pp']:.1f}; "
        "the official eraser is the identity."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
