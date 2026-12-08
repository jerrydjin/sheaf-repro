# Pre-registration addendum v3: the four ungated Table 2 models

Written and committed **before** any v3 GPU job. It extends `docs/PREREG_v2.md` (committed at `e538e902e8ede4a576880632dab4c8306b904f01`) to four more of the paper's Table 2 architectures. v1 and v2 and their verdicts are unchanged and stay on record. Nothing in v2 is re-scored. No v3 number has been seen when this file is committed.

## Why

v2 ran `gpt2`, `gpt2-medium`, `EleutherAI/pythia-160m` and `EleutherAI/pythia-410m`. Only GPT-2 is in the paper's Table 2. The other seven Table 2 models are 2.7–9B models. Three of them (Gemma-2-9B, Llama-2-7B, Llama-3-8B) are gated on Hugging Face and are out of scope here. v3 runs the other four.

## Models (all four required), pinned revisions

| Model | Hugging Face id | Revision (commit) | Paper Table 2: Full / H⁰ 20D / LEACE-full / Δ |
| --- | --- | --- | --- |
| Phi-2 | `microsoft/phi-2` | `810d367871c1d460086d9f82db8696f2e0a0fcd0` | 69.1 / 87.1 / 69.1 / +18.0 |
| Mistral-7B | `mistralai/Mistral-7B-v0.1` | `27d67f1b5f57dc0953326b2601d68371d40ea8da` | 77.7 / 87.1 / 77.7 / +9.4 |
| OLMo-2-7B | `allenai/OLMo-2-1124-7B` | `7df9a82518afdecae4e8c026b27adccc8c1f0032` | 81.3 / 82.8 / 81.3 / +1.5 |
| Qwen-2.5-7B | `Qwen/Qwen2.5-7B` | `d149729398750b98c0af14eb82c78cfe92750796` | 49.4 / 64.1 / 49.4 / +14.7 |

Δ is the paper's H⁰ 20D − LEACE-full. Dataset: `azhx/counterfact` at revision `c01c413f856ee38f5c080c9fc5e87aff478e2ff9` (recorded; the vendored loader reads the default branch, and the run logs the resolved revision).

## Protocol (identical to v2 unless stated)

CounterFact 500 facts, 70/30 split by fact, hard same-relation cosine retrieval, mean pool over non-pad tokens, `max_length=64`, batch size 8, layer \(\lfloor 0.67 L \rfloor\) indexed exactly as in v2 (`hidden_states[layer]`), \(k=20\). Everything is fit on train facts only.

Arms, per seed, all scored on the same items in the same process so every contrast is paired:

- **M**: sheaf H⁰, edge dim chosen on the inner validation split from {32, 64, 128, 256} (30% of train facts, `seed + 17` permutation, ties prefer 128, else the smaller), refit on all train facts.
- **M_authors**: sheaf H⁰ at the authors' edge dim 128. This is the paper's "H⁰ 20D" column.
- **B0**: raw full state. The paper's "Full" column.
- **B3_full**: train-only ZCA, one shrinkage \(\varepsilon = 10^{-2}\,\mathrm{tr}(\Sigma)/d\), no grid.
- **B3_20**: the same ZCA, then the top 20 principal components of the whitened train matrix.
- **LEACE_full**: the paper's arm, the exact upstream call `utils/leace.py::fit_leace_eraser(H_a, seed)`, scored at full dimension. The paper's "LEACE-full" column.
- **LEACE_20**: top 20 PCs of the erased train pairs (`top_pcs`), the paper's 20D LEACE arm.

Known difference, stated before the runs: for these models the hidden size (2560–4096) exceeds the number of train rows, so \(\Sigma\) is rank-deficient. The \(\varepsilon\) rule is not changed for that.

**Precision.** Weights load in **fp16** (`torch_dtype=torch.float16`, `device_map="auto"`), mean pooling in **fp32**, exactly the v2 loader with a pinned `revision`. This matches v2 as run (see the v2 erratum). If any pooled activation in a model is non-finite under fp16, that model is re-run with **bf16** weights, everything else unchanged, and labelled bf16 in every table. No other fallback.

**Optional fp32-weight check (budget permitting, sensitivity only).** Phi-2 with fp32 weights, confirmatory seeds 0–9. Reported beside the fp16 result. It does not change any label.

## Seeds

- **Confirmatory:** 0–9.
- **Hold-out:** 100–109.
- **Paper split:** seed 42 (the authors' default seed), one seed per model. Reported as a single-seed comparison with the paper's numbers. It is **not** an input to any rule below.

## Statistics (identical to v2)

Paired item scores \(c_i = \mathbf{1}[A] - \mathbf{1}[B]\) on queries with at least two same-relation candidates. 2000 item-level bootstrap replicates per seed (RNG `1000 + seed + offset`; offsets 0 for M − B3_20, 17 for B3_full − M, 29 for M − B0, as in v2). Across seeds: estimate = mean of seed means; 95% CI = 2.5 and 97.5 percentiles over 5000 outer draws of the mean of one replicate per seed (RNG 2026). Accuracy intervals for the paper comparison use the same two-level bootstrap on per-item correctness. Exact McNemar pooled over seeds; Holm over 3 contrasts × 4 models = 12 p-values (reported; does not replace the CI rule). Cohen's h on mean accuracies.

## Decision rules

Per model, per split:

- **P2 fails** (full-state whitening beats the sheaf) if B3_full − M has 95% CI lower bound **> 0**.
- **P1 holds** (the sheaf beats matched-width whitening) if M − B3_20 has 95% CI lower bound **> 0**.

Per model verdict:

- **Falsified on this model:** P2 fails on confirmatory seeds 0–9 **and** on hold-out seeds 100–109.
- **Not falsified on this model:** P2 does not fail on either split.
- **Split:** P2 fails on one split only. Reported as inconclusive for that model.

v3 verdict across the four models, same thresholds as v2:

- **Falsified:** falsified on at least 3 of 4 models.
- **Inconclusive:** anything else, including a model that does not finish.
- **Supported** is not reachable in v3: v2 required the random-init P3 control, and random-init 7B controls are out of scope for this budget. If P2 does not fail on at least 3 of 4, the result is reported as inconclusive with the P1/P2 numbers, not as support.

**Paper comparison (reported, not a rule).** For each model: our mean B0, M_authors and LEACE_full with 95% CIs (confirmatory and hold-out) against the paper's Full, H⁰ 20D and LEACE-full; whether each CI covers the paper number and whether the mean is within 5 points (the v2 P4 tolerance); our M_authors − LEACE_full against the paper's Δ. A model whose numbers do not match the paper is labelled `not_reproduced` on that comparison and the decision rules above still apply.

Reading v2 and v3 together across the paper's Table 2 is descriptive only: GPT-2 from v2 plus the four v3 models is 5 of 8 Table 2 architectures.

## Controls (logged; they can force a label)

- **Shuffled-label control**, every v3 model, confirmatory seeds 0–4: permute test query fact ids within relation (RNG `seed + 99`) before scoring, as in v2. If any arm's accuracy CI lies entirely above analytic chance, that model's label is forced to **inconclusive**.
- **Leakage audit** every seed: no train/test fact overlap, no fit/eval prompt text overlap, no fit/eval activation-row overlap. A failed audit forces that model to **inconclusive**.
- **Pipeline parity check** before the v3 models: GPT-2 seed 0 through the v3 code on the v3 GPU and software must reproduce the stored v2 accuracies within the fp16 cross-hardware tolerance already documented (at most 6 items out of about 440 per arm). If it does not, stop and report; no v3 model is run.
- **Phi-2 smoke**: Phi-2 seed 0 first; check finite activations, layer index, hidden size, and that every arm scores, before the 7B models start.
- The v2 positive control is model-free and already passed; it is not re-run.

## Compute and budget

Modal, workspace `jerrydjin`, app `sheaf-v3`, one 24 GB GPU (A10G) per model. This run is capped at **$25**; jobs are stopped before that. Per-job wall time and estimated cost are logged. Software: `torch==2.5.1`, `transformers==4.47.1` (OLMo-2 needs ≥ 4.47), `accelerate==1.1.1`, `datasets==3.1.0`, `concept-erasure==0.2.4`. v2 used `transformers==4.46.3`; the parity check above covers that change.

## Config hash

Every v3 JSON stores `config_sha256` of its frozen config (sorted keys, no results) and the commit of this file.

> Note (added after the original run, text above unchanged): the current verdict for the paper's Table-2 headline is in docs/VERDICT.md; the label above is the historical label of this pre-registration.
