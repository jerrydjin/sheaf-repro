---
license: mit
task_categories:
  - other
tags:
  - reproduction
  - sheaf
pretty_name: Sheaf repro artifacts
---

# Sheaf repro artifacts

The headline numbers reproduce. The paper's LEACE baseline in the official code (`experiments/utils/leace.py` lines 17–19; the only caller is `experiments/retrieval.py` line 73) is the identity, so the +17.1 pp comparison uses a vacuous baseline.

**Problem type: official-code bug.** Those lines at commit `3b5f5b6` label z=0 as a permutation of the z=1 rows, so the eraser is the identity. GPT-2 LEACE-full is 44.03 against the paper's 43.1.

The paper's Table 2 (page 7 of arXiv:2610.17117v3) mean is +17.1 pp (20D H⁰ minus LEACE-full, eight architectures). On the stored confirmatory summaries, authors'-edge sheaf minus raw averages **16.48 pp**. Full ZCA is a stronger simple baseline, not an attribution of that gap: it beats the sheaf by **11.00–21.20 pp** on all eight models and both splits. At matched 20D the sheaf beats ZCA by **35.16–55.08 pp**, so that 20D baseline is weak. The largest gap versus a hard-coded Table 2 cell is **4.99 pp** (OLMo-2-7B hold-out H⁰). The spectral ablation and the harmonic-fragility result were not tested.

This card is a static description. It is not a runnable Space. Recompute from the bundled JSON in the repository, CPU only:

```
python scripts/headline_contrasts.py
```

Python's standard library is enough. There is no requirements file in this folder.

## What is staged

This card is not uploaded. The traces to go with it, when Jerry asks, are:

- `traces/v3_table2/`
- `traces/v3b_gated/`

Summaries the script reads:

- `runtime/v2/summary.json`
- `runtime/v2_leace/summary.json`
- `runtime/v3_table2/summary.json`
- `runtime/v3b_gated/summary.json`

Disclosure (shared commits, fp16 versus an untested 4-bit setting, hold-out, random-init ZCA, seed 42): `docs/FRAMING.md`.

## Disclosure

v1’s text and the first results share commit `e44da0e`. The v2 text (`e538e90`) landed just after the exploratory sweep `6c11c90`. The v3 and v3b commits (`99407f9`, `4b04eb0`) are on the feature branches, not on `main`; the main squashes (`4dbccdb`, `871a295`) also contain the results. Those commit times are author-controlled, so they are not a third-party check. Weights are fp16. The official loader defaults to 4-bit (`experiments/utils/retrieval.py` line 49); that setting was not run. The hold-out reuses the CounterFact loader and the same fact pool. Full ZCA saturates at 79.16–94.67% with random weights on the four v2 architectures (`runtime/v2/summary.json`, `random_M_minus_B0.<model>.accuracies_mean.B3_full`). The 20D ZCA arm is `harness/v2_run.py` lines 116–126. Table 2 cells are hard-coded from page 7. Seed 42 is a single-seed check in v3 and v3b.

## Author's note

Left blank for Jerry to write in his own words.
