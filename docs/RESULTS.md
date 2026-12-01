# Results — Sheaf whitening falsification harness

**Pre-registered run (GPT-2):** CPU, `n_facts=500`, seeds `0–4`, layer `int(0.67·L)`.  
**Exploratory sweep:** CPU, same protocol on **gpt2-medium**, **Pythia-160m**, **Pythia-410m** + random-weights controls (`runtime/exploratory/`).  
**Layer curve:** `n_facts=300` (memory limit on VM); per-layer **M** and **B3**, H⁰ refit each layer.

| Artifact | Path |
| --- | --- |
| Primary GPT-2 | `runtime/results/whitening_harness_20261130T090037Z.json` |
| GPT-2 random weights | `runtime/results/whitening_harness_20261130T091420Z.json` |
| Multi-model sweep | `runtime/exploratory/generalization_*.json` |
| B3 ablations | `runtime/exploratory/ablations_b3_gpt2.json` |
| Layer curve | `runtime/exploratory/layer_curve_gpt2.json` |
| Summary | `runtime/exploratory/exploratory_summary_20261130T174500Z.json` |
| Figures | `docs/figures/*.png` |
| Logs | `logs/exploratory_suite.log`, `logs/layer_curve_rerun.log` |

---

## Primary verdict (pre-registered §5) — GPT-2 only

**Label: `inconclusive`**

| Check | Outcome |
| --- | --- |
| Table 2 reproduction | **`reproduced`** — M **86.5%** (paper 85.3%), B0 **44.7%** (paper 43.1%), both within ±5 pp. |
| Falsified-as-stated | **No** — \|M − B3\| ≈ **11.7 pp**; CIs do **not** overlap. |
| Claim holds (M beats B3 by >20 pp) | **No** — B3 is **above** M. |

Official line: `gap=-11.65, ci_overlap=False, separated=True` (`harness/verdict.py`).

---

## Post-hoc observation (exploratory only)

Pretrained **ZCA full state (B3)** often **exceeds** sheaf **M** by **~10–15 pp** on GPT-2 with separated CIs — **not** covered by the pre-reg falsification branches (which targeted B3 ≈ M). See generalization table below; this does **not** change the primary label.

---

## Exploratory: multi-model generalization (seeds 0–4, n_facts=500, CPU)

Mean hard top-1 accuracy (%). Layer = `int(0.67·L)` for each architecture.

| Model | M | B0 | B1 | B2 | B3 | M (rand wt) | B3 (rand wt) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **gpt2** | 86.5 ± 2.7 | 44.7 ± 6.3 | 27.3 ± 3.3 | 72.4 ± 4.5 | **98.1 ± 1.3** | 49.0 ± 2.3 | 81.1 ± 2.6 |
| **gpt2-medium** | 84.7 | 47.6 | 31.0 | 77.8 | **98.5** | 49.1 | 78.5 |
| **Pythia-160m** | 80.6 | 55.3 | 28.6 | 63.5 | **97.6** | 56.2 | 94.9 |
| **Pythia-410m** | 86.4 | 52.3 | 30.2 | 69.7 | **98.5** | 53.6 | 93.6 |

*(± only computed for gpt2 in primary JSON; other rows are mean across 5 seeds from exploratory JSON.)*

**Pattern (exploratory):** On every **pretrained** checkpoint, **B3 ≫ M** and **B3 ≫ B0**; **B0** stays in a ~45–55% band (except GPT-2’s paper-near 44.7%). **Random-weights:** M/B0/B1/B2 cluster ~46–57%; **B3** stays **79–95%**, so high B3 is not explained by pretrained semantic features alone.

---

## Exploratory: B3 ablations (GPT-2, seed 0)

**(a) ε sweep on test** (train picks one ε; all four multipliers scored on held-out): accuracies **96.5–99.1%** across ε ∈ `{1e-4,…,1e-1}·tr(Σ)/d` at 100% train — B3 robust to ε.

**(b) Whitening fit on fraction of train facts:** B3 **96.5% @ 10%** → **99.1% @ 100%** (same test split).

**(c) Fair-dim W-PCA 20D** (paper Table 12 style vs full-dim ZCA): at 100% train facts, **M ≈ 89.4%**, **B3 ≈ 99.1%**, **W-PCA-20 ≈ 33.7%** — sheaf M still beats **W-PCA-20**; full-state ZCA is a different, stronger baseline.

See `runtime/exploratory/ablations_b3_gpt2.json` and `docs/figures/fair_dim_comparison.png`, `b3_train_frac_sweep.png`.

---

## Exploratory: GPT-2 layer curve

**M vs B3** at each layer (seed 0, n_facts=300): B3 at or near ceiling for most layers; M peaks near mid/late layers. Figure: `docs/figures/layer_curve_gpt2.png`. Rerun log: `logs/layer_curve_rerun.log`.

---

## Figures (for Space)

| Figure | Path |
| --- | --- |
| Arms by model (with CI bars) | `docs/figures/arms_by_model.png` |
| Layer curve | `docs/figures/layer_curve_gpt2.png` |
| M vs B3 vs W-PCA-20 | `docs/figures/fair_dim_comparison.png` |
| B3 vs train-fraction for whitening | `docs/figures/b3_train_frac_sweep.png` |

Regenerate: `python3 scripts/make_figures.py runtime/exploratory/exploratory_summary_20261130T174500Z.json`

---

## B3 leakage (unchanged)

Whitening stats fit **train paraphrases only**; ε on train split only. Audit: `harness/leakage_audit.py`. No eval leakage (see prior seed-0 check).

---

## Re-run commands

```bash
# Pre-registered
python3 scripts/run_whitening_harness.py --model gpt2 --seeds 0,1,2,3,4

# Exploratory suite (multi-model + ablations + layer curve)
python3 scripts/run_exploratory_suite.py --n-facts 500
```

---

## v2 confirmatory protocol

The v1 label above is unchanged. The judge-facing v2 result, including the decision table, is `docs/FALSIFICATION.md`. v2 was pre-registered in `docs/PREREG_v2.md` before those runs.

The v1 GPT-2 mean of 86.48% (seeds 0–4) has a Student \(t\) 95% interval **[82.71, 90.25]** on the five seed accuracies. Paper 85.3 sits inside it. B0 44.70% has interval **[35.90, 53.51]**, which contains 43.1. That interval is not the item bootstrap stored in the v1 JSON.

## Commit

The SHA of the commit that adds the v2 write-up is the `git log` entry for `docs/FALSIFICATION.md`. The line that used to pin `6c11c90` described only the exploratory sweep.