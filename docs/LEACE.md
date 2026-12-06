# LEACE baseline (v2 diagnostic)

The claim, from `docs/PREREG_v2.md`: “Sheaf H⁰ at 20 dimensions beats LEACE’s preserved subspace at full hidden dimension on held-out CounterFact retrieval across eight architectures (mean +17.1 pp; 85.3% vs. 43.1% on GPT-2).”

The stored v2 whitening-rule label used ZCA whitening (B3) as a strong full-state baseline and did not run LEACE. This note runs the paper’s own LEACE arm on the same v2 runs. It is a diagnostic. It does not change that stored label. Full ZCA is a stronger simple baseline, not an attribution of the headline gap. The spectral ablation and the harmonic-fragility result were not tested.

## What “LEACE’s preserved subspace” is in the authors’ code

Table 2 comes from `vendor/gluing-lc/experiments/retrieval.py::Leace` (upstream commit `3b5f5b6`). That code:

1. Fits `fit_leace_eraser(H_a, seed)` from `experiments/utils/leace.py`. The concept labels are z = 1 for the train pair-A activations and z = 0 for **a seeded row permutation of the same activations**. Train facts only.
2. Applies the eraser to held-out centroids and queries. `LEACE_preserved` scores them at full dimension with cosine. `LEACE_preserved_20d` projects onto the top 20 PCs of the erased train activations.

We call that exact function through `concept-erasure==0.2.4`, the reference LEACE package, with the same seeds. This is the most faithful reading: it is the code that produced the paper’s number. `LEACE-full` below is `LEACE_preserved`, and `LEACE-20` is `LEACE_preserved_20d`.

**That eraser is the identity.** Both classes contain the same rows, so the class-conditional means are identical and the cross-covariance between X and z is zero up to float noise. The largest relative class-mean gap across all 80 runs is about 1e-6. `concept-erasure` drops singular values below `svd_tol = 0.01` (`concept_erasure/leace.py`, line 203), so the projection is empty and the eraser returns its input unchanged. Measured on held-out queries, the mean and max relative change ‖x − e(x)‖/‖x‖ is **0.0** in every run. Per-item LEACE-full and raw full-state (B0) predictions agree on **100%** of items in all 80 runs. `tests/test_leace_v2.py` checks this on synthetic data, along with a positive check that a real mean-shift concept does get erased. The paper’s own Table 2 already reports Full = LEACE-full = 43.1 on GPT-2, which fits this.

Because the paper’s concept is empty, we also ran one non-degenerate **sensitivity** reading, labelled `LEACE-rel`. It is not the paper’s arm. The concept is the one-hot CounterFact relation id (31 to 34 classes), fit on every train-fact expression. It erases linear relation information, which every candidate shares in hard same-relation retrieval. It changes query vectors by 7 to 10% of their norm. We chose relation over fact identity because erasing relation is the reading most likely to *help* a full-state baseline, so it does not flatter M.

## Protocol

Everything else is frozen v2 (`frozen_sha256 = 12956d382d43…`): 500 CounterFact facts, 70/30 split by fact, layer ⌊0.67 L⌋, mean pool, k = 20, hard same-relation top-1 cosine retrieval. Models are gpt2, gpt2-medium, pythia-160m and pythia-410m. Confirmatory seeds are 0–9 and hold-out seeds are 100–109. M uses the validation-chosen edge dim recorded in each v2 seed JSON. The sweep is not redone. M, M_authors, B0, B3_full and B3_20 are recomputed in the same process, so every contrast is paired item by item.

CIs use the same paired basis as `docs/FALSIFICATION.md`: per-seed item bootstrap with 2000 replicates, then the 2.5 and 97.5 percentiles of the mean of one replicate per seed (5000 outer draws, RNG 2026). The estimate is the mean of the 10 seed means. Bootstrap seeds are `1000 + seed + offset`, with offsets in `harness/leace_v2.BOOT_OFFSETS`. The CI against 43.1 is the accuracy CI shifted by the paper’s constant, since there is nothing to pair with.

**Leakage audit.** Run for every seed (`leakage_audit` in each JSON). Train/test fact overlap is 0. No test fact has any prompt in the LEACE or ZCA fit set. Fit-versus-eval prompt-text overlap is 0, and the overlap of fit and eval activation-row hashes is 0. All 80 runs pass.

## Results (accuracy %, paired differences in pp, 95% CI)

| Model | Split | M | LEACE-full | B0 (raw full) | B3 full (ZCA) | M − LEACE-full | B3 full − LEACE-full | LEACE-full − 43.1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 86.60 | 44.02 | 44.02 | 97.66 | 42.58 [40.92, 44.14] | 53.64 [52.15, 55.12] | 0.93 [-0.50, 2.43] |
| gpt2 | holdout | 87.06 | 44.25 | 44.25 | 97.97 | 42.82 [41.20, 44.44] | 53.73 [52.25, 55.17] | 1.17 [-0.25, 2.65] |
| gpt2-medium | confirmatory | 85.30 | 47.88 | 47.88 | 98.42 | 37.43 [35.91, 39.00] | 50.54 [49.00, 52.01] | n/a (paper value is GPT-2) |
| gpt2-medium | holdout | 86.39 | 48.49 | 48.49 | 99.11 | 37.91 [36.29, 39.46] | 50.60 [49.16, 52.10] | n/a (paper value is GPT-2) |
| EleutherAI/pythia-160m | confirmatory | 82.16 | 54.00 | 54.00 | 96.98 | 28.16 [26.57, 29.75] | 42.96 [41.48, 44.39] | n/a (paper value is GPT-2) |
| EleutherAI/pythia-160m | holdout | 81.98 | 54.34 | 54.34 | 97.69 | 27.69 [26.15, 29.34] | 43.35 [41.86, 44.82] | n/a (paper value is GPT-2) |
| EleutherAI/pythia-410m | confirmatory | 84.92 | 51.60 | 51.60 | 98.54 | 33.30 [31.67, 34.90] | 46.92 [45.43, 48.41] | n/a (paper value is GPT-2) |
| EleutherAI/pythia-410m | holdout | 86.60 | 50.33 | 50.33 | 99.09 | 36.28 [34.70, 37.90] | 48.75 [47.29, 50.16] | n/a (paper value is GPT-2) |

Sensitivity and rank-matched arms:

| Model | Split | LEACE-20 acc | M − LEACE-20 | LEACE-rel full acc | LEACE-rel − B0 | M − LEACE-rel | B3 full − LEACE-rel |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 29.64 | 56.97 [55.42, 58.54] | 41.60 | -2.42 [-3.29, -1.50] | 45.02 [43.46, 46.67] | 56.05 [54.58, 57.53] |
| gpt2 | holdout | 29.78 | 57.27 [55.70, 58.83] | 42.55 | -1.70 [-2.64, -0.72] | 44.48 [42.88, 46.07] | 55.43 [53.95, 56.89] |
| gpt2-medium | confirmatory | 32.01 | 53.29 [51.73, 54.89] | 46.99 | -0.88 [-1.71, -0.05] | 38.30 [36.70, 39.86] | 51.43 [49.91, 52.91] |
| gpt2-medium | holdout | 31.31 | 55.07 [53.53, 56.58] | 46.80 | -1.70 [-2.56, -0.82] | 39.60 [37.97, 41.17] | 52.32 [50.86, 53.82] |
| EleutherAI/pythia-160m | confirmatory | 39.63 | 42.58 [40.92, 44.22] | 52.00 | -2.01 [-2.99, -1.05] | 30.19 [28.57, 31.81] | 44.97 [43.47, 46.46] |
| EleutherAI/pythia-160m | holdout | 40.48 | 41.49 [39.85, 43.16] | 52.99 | -1.35 [-2.32, -0.36] | 28.98 [27.41, 30.59] | 44.67 [43.20, 46.16] |
| EleutherAI/pythia-410m | confirmatory | 29.24 | 55.68 [54.22, 57.27] | 49.66 | -1.94 [-2.97, -0.90] | 35.29 [33.65, 36.87] | 48.86 [47.37, 50.31] |
| EleutherAI/pythia-410m | holdout | 29.27 | 57.34 [55.82, 58.88] | 49.44 | -0.88 [-1.93, 0.12] | 37.16 [35.56, 38.76] | 49.67 [48.20, 51.16] |

Pooled exact McNemar tests for M vs LEACE-full and B3 full vs LEACE-full on the 4 models (confirmatory) all have Holm-adjusted p < 1e-200 (`holm_confirmatory` in `summary.json`).

## Why the eraser is the identity

The Table 2 arm is `Leace.run` in `vendor/gluing-lc/experiments/retrieval.py` line 73, which calls `fit_leace_eraser(H_a, seed)`. That function is `vendor/gluing-lc/experiments/utils/leace.py` lines 17–19, at upstream commit [`3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`](https://github.com/CWRU-AISM/gluing-lc/blob/3b5f5b613c469ca54efb5a871ae8f3bf03a162d8/experiments/utils/leace.py#L17-L19). Line 17 permutes the train pair-A rows. Line 18 concatenates those rows with the permutation. Line 19 labels the first copy `z = 1` and the second copy `z = 0`. The two classes are the same rows. `H_a` comes from the same `encode` call as the sheaf, at `layer_frac` 0.67 (`retrieval.py` line 69), so this is not a different layer.

`concept-erasure` 0.2.4 then builds the eraser in `concept_erasure/leace.py`. The default `svd_tol` is 0.01 (line 96). Line 203 keeps only singular values of the whitened cross-covariance that are greater than that tolerance (`u *= s > self.svd_tol`). Our call is the same function (`harness/leace_v2.py` line 116). The stored per-seed records have eraser relative change 0, erased numerical rank 0, and item agreement with raw cosine of 1. `scripts/leace_identity.py` prints those records. It does not load a model.

## Verdict

**The paper’s LEACE number reproduces.** On GPT-2 we get LEACE-full = 44.03% [42.60, 45.53] (confirmatory) and 44.27% [42.85, 45.75] (hold-out). Both intervals cover the paper’s 43.1, and both are within the 5-point P4 tolerance. M beats that LEACE arm at full dimension on all 4 models and both seed splits, by 27.7 to 42.8 pp, and it also beats the rank-matched LEACE-20 and the relation-concept LEACE, but that win carries no information beyond M − B0 because the authors’ LEACE eraser is exactly the identity, so “LEACE’s preserved subspace at full hidden dimension” is the raw full hidden state. This is an official-code bug: the fit compares the train rows with a shuffle of the same rows (`docs/FRAMING.md`). The paper’s table already prints Full = LEACE-full, so the published number matches the bug. The headline, read as sheaf minus that identity baseline, reproduces. Full ZCA is a separate stronger baseline, not an attribution of the gap. The spectral ablation and the harmonic-fragility result were not tested. A non-degenerate LEACE (relation concept) is slightly worse than raw cosine on 7 of 8 cells in the four-model diagnostic. ZCA-whitened full state (B3) beats LEACE-full by 43.0 to 53.7 pp and beats M by 11 to 16 pp on those four models (`docs/FALSIFICATION.md`). Across all eight Table 2 models the same whitening gap is 11.00–21.20 pp.

## Caveats

- This file’s tables are the four-model diagnostic (GPT-2, GPT-2 Medium, Pythia-160M, Pythia-410M). Only GPT-2 is in Table 2. v3 and v3b later ran the same LEACE call on the other seven Table 2 models; LEACE-full equals raw there too. The paper’s mean of +17.1 pp is computed on our side as **16.48 pp** (`scripts/headline_contrasts.py`).
- This four-model diagnostic used Modal **T4** GPUs. The eight-model v3 and v3b runs used **A10G**. `load_causal_model` loads **fp16 weights** (`dtype=torch.float16`, `device_map='auto'`), and only pooling is fp32. The same loader produced v2, so v2’s “fp32” label applies to pooling, not to the weights. Recomputed v2 arms match the stored v2 accuracies exactly in 13 of 80 seeds, and otherwise differ by 1 to 6 items out of about 440 (max 1.39 pp, pythia-160m). That is fp16 kernel nondeterminism across hardware. Every contrast here uses arms recomputed in the same process, so the pairing is exact. Means can differ from `runtime/v2/summary.json` in the second decimal.
- The paper used `seed = 42`. It is not in this four-model diagnostic. v3 and v3b log seed 42 as one seed per Table 2 model; it is not an input to a rule.
- Versions: torch 2.5.1, transformers 4.46.3, datasets 3.1.0, concept-erasure 0.2.4, numpy 2.1.3.

## Disclosure

v1’s text and the first result JSON share commit `e44da0e`. The v2 text (`e538e90`) landed just after the exploratory sweep `6c11c90`. The v3 and v3b commits are on the feature branches; the main squashes also contain the results (`docs/FRAMING.md`). Those commit times are author-controlled, so they are not a third-party check. Weights are fp16. The official loader defaults to 4-bit (`experiments/utils/retrieval.py` line 49); that setting was not run. The hold-out reuses the CounterFact loader and the same fact pool. Full ZCA saturates at 79.16–94.67% even with random weights on the four v2 architectures (`runtime/v2/summary.json`, `random_M_minus_B0.<model>.accuracies_mean.B3_full`). The 20D ZCA arm (`harness/v2_run.py` lines 116–126) is a weak baseline. Table 2 cells are hard-coded from page 7 of the arXiv v3 PDF. Seed 42 is a single-seed check in v3 and v3b, not a rule input. The spectral ablation and the harmonic-fragility result were not tested.

## Files and commands

- `harness/leace_v2.py`: one seed (arms, LEACE fits, audit, bootstrap).
- `modal_leace/app.py`: T4 fan-out, run with `modal run --detach modal_leace/app.py`. One container runs per (split, model, seed), and results go to volume `sheaf-leace-artifacts`.
- `scripts/leace_identity.py`: CPU read of the stored JSON. Prints the file:line cause and the stored eraser change.
- `scripts/aggregate_leace.py runtime/v2_leace`: writes `runtime/v2_leace/summary.json`.
- `runtime/v2_leace/{confirmatory,holdout}/*.json` holds the per-seed raw data, including per-item correctness for every arm.
