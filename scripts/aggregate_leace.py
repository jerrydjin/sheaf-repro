#!/usr/bin/env python3
"""Aggregate LEACE diagnostic seeds (runtime/v2_leace/{confirmatory,holdout}) into summary.json.

Same paired basis as docs/FALSIFICATION.md: per-seed item bootstrap (2000 reps), CI = percentiles of the
mean of one replicate per seed (5000 outer draws, RNG 2026), estimate = mean of seed means.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.v2_stats import cohens_h, holm, two_level_ci  # noqa: E402
from scipy import stats  # noqa: E402

MODELS = ["gpt2", "gpt2-medium", "EleutherAI/pythia-160m", "EleutherAI/pythia-410m"]
PHASES = {"confirmatory": list(range(10)), "holdout": list(range(100, 110))}
PAPER_LEACE_GPT2 = 0.431
PAPER_H0_GPT2 = 0.853
CONTRASTS = ["M_minus_LEACE_full", "B3_full_minus_LEACE_full", "LEACE_full_minus_B0",
             "M_minus_LEACE_20", "M_minus_LEACE_rel_full", "B3_full_minus_LEACE_rel_full", "LEACE_rel_full_minus_B0"]


def main(src: Path, out: Path):
    res = {"protocol": "v2_leace_diagnostic", "paper_claim": (
        "Sheaf H0 at 20 dimensions beats LEACE's preserved subspace at full hidden dimension on held-out "
        "CounterFact retrieval across eight architectures (mean +17.1 pp; 85.3% vs. 43.1% on GPT-2)."),
        "models": {}, "missing": [], "audit": {}}
    pvals = []
    for model in MODELS:
        res["models"][model] = {}
        for phase, seeds in PHASES.items():
            rows = []
            for s in seeds:
                f = src / phase / f"{model.replace('/', '_')}__seed{s}.json"
                if f.exists():
                    rows.append(json.loads(f.read_text()))
                else:
                    res["missing"].append(f"{phase}/{f.name}")
            if not rows:
                continue
            accs = {k: float(np.mean([r["accuracies"][k] for r in rows])) for k in rows[0]["accuracies"]}
            cell = {"n_seeds": len(rows), "seeds": [r["seed"] for r in rows],
                    "accuracies_mean": accs, "contrasts": {}}
            for c in CONTRASTS:
                est, lo, hi = two_level_ci([np.array(r["contrasts"][c]["boot_reps"]) for r in rows])
                b01 = sum(r["contrasts"][c]["mcnemar"]["b01_a_only"] for r in rows)
                b10 = sum(r["contrasts"][c]["mcnemar"]["b10_b_only"] for r in rows)
                p = 1.0 if b01 + b10 == 0 else float(stats.binomtest(b01, b01 + b10, 0.5).pvalue)
                a, b = c.split("_minus_")
                cell["contrasts"][c] = {"estimate_pp": 100 * est, "ci95_pp": [100 * lo, 100 * hi],
                                        "mcnemar_b01": b01, "mcnemar_b10": b10, "mcnemar_p": p,
                                        "cohens_h": cohens_h(accs[a], accs[b])}
                if phase == "confirmatory" and c in ("M_minus_LEACE_full", "B3_full_minus_LEACE_full"):
                    pvals.append((model, c, p))
            for arm in ("LEACE_full", "B0", "LEACE_20", "LEACE_rel_full"):
                est, lo, hi = two_level_ci([np.array(r["acc_boot_reps"][arm]) for r in rows])
                cell.setdefault("accuracy_ci95_pp", {})[arm] = [100 * est, 100 * lo, 100 * hi]
            lf = cell["accuracy_ci95_pp"]["LEACE_full"]
            cell["LEACE_full_minus_paper_43.1_pp"] = {"estimate": lf[0] - 43.1, "ci95": [lf[1] - 43.1, lf[2] - 43.1],
                                                       "note": "paper value is GPT-2 only; shown for every model for reference"}
            cell["diag"] = {
                "paper_eraser_mean_rel_change": float(np.mean([r["leace_diag"]["paper_eraser_on_queries"]["mean_rel_change"] for r in rows])),
                "paper_eraser_max_rel_change": float(np.max([r["leace_diag"]["paper_eraser_on_queries"]["max_rel_change"] for r in rows])),
                "paper_labels_class_mean_gap_rel_max": float(np.max([r["leace_diag"]["paper_labels_class_mean_gap_rel"] for r in rows])),
                "agree_LEACE_full_vs_B0_min": float(np.min([r["leace_diag"]["agree_LEACE_full_vs_B0"] for r in rows])),
                "rel_eraser_mean_rel_change": float(np.mean([r["leace_diag"]["rel_eraser_on_queries"]["mean_rel_change"] for r in rows])),
                "rel_n_classes": sorted({r["leace_diag"]["rel_n_classes"] for r in rows}),
                "v2_match_max_abs": float(np.max([max(r["v2_match"].values()) for r in rows])),
            }
            res["audit"][f"{model}/{phase}"] = {
                "all_passed": all(r["leakage_audit"]["passed"] for r in rows),
                "max_train_test_fact_overlap": max(r["leakage_audit"]["train_test_fact_overlap"] for r in rows),
                "max_test_facts_with_fit_prompts": max(r["leakage_audit"]["test_facts_with_fit_prompts"] for r in rows),
                "max_fit_eval_prompt_text_overlap": max(r["leakage_audit"]["fit_eval_prompt_text_overlap"] for r in rows),
                "max_fit_eval_row_hash_overlap": max(r["leakage_audit"]["fit_eval_row_hash_overlap"] for r in rows),
            }
            cell["versions"] = rows[0].get("versions")
            res["models"][model][phase] = cell
    adj = holm([p for _, _, p in pvals])
    res["holm_confirmatory"] = [{"model": m, "contrast": c, "p": p, "p_holm": a} for (m, c, p), a in zip(pvals, adj)]
    # plain-language flags
    flags = {}
    for model, ph in res["models"].items():
        for phase, cell in ph.items():
            mc = cell["contrasts"]["M_minus_LEACE_full"]["ci95_pp"]
            bc = cell["contrasts"]["B3_full_minus_LEACE_full"]["ci95_pp"]
            flags[f"{model}/{phase}"] = {"M_beats_LEACE_full": mc[0] > 0, "B3_full_beats_LEACE_full": bc[0] > 0}
    res["flags"] = flags
    g = res["models"].get("gpt2", {}).get("confirmatory")
    if g:
        lf = g["accuracy_ci95_pp"]["LEACE_full"]
        res["gpt2_paper_leace_check"] = {"ours_mean_pp": lf[0], "ci95_pp": lf[1:], "paper_pp": 43.1,
                                          "within_5pp_like_P4": abs(lf[0] - 43.1) <= 5.0,
                                          "ci_covers_43.1": lf[1] <= 43.1 <= lf[2]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2))
    print(f"wrote {out}; missing={len(res['missing'])}")


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runtime" / "v2_leace"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else src / "summary.json"
    main(src, out)
