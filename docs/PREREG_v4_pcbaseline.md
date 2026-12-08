# Pre-registration addendum: v4 PC-removal baseline

Committed and pushed before any run of this step. Nothing in this file is tuned on results from this step. The primary label below is applied mechanically by `scripts/aggregate_v4_pcbaseline.py`.

## Motivation and disclosure

This step is motivated by the exploratory v4 controls (`docs/V4_CONTROLS.md`, `gpt2` and `meta-llama/Llama-2-7b-hf`, 5+5 seeds). In those controls, removing the top-1 principal direction of the fit rows from raw full-state cosine (with no labels) lifted accuracy more than the working pair-concept LEACE did, and on Llama-2-7B the resulting full-dimension baseline sat at or above the paper's 20-D H0 (`M_authors`).

Those controls were exploratory. This step is the confirmatory test on the six other Table 2 models, plus a re-run of `gpt2` and `meta-llama/Llama-2-7b-hf` on all 10+10 seeds; those two models are therefore **not** independent confirmation. The decision rules below were written after seeing the controls' GPT-2 and Llama-2-7B results and before any data from the other six models.

This comparison is 20-D H0 against a full-dimension label-free baseline, which is not the paper's stated comparison (H0 vs LEACE-preserved). It tests how much of the paper's +17.1 pp Table 2 headline margin survives against a trivially stronger raw-cosine baseline. It does not change, re-open, or re-score the v4 verdict (`docs/PREREG_v4_real_leace.md`).

## Fixed design

- **Models:** the 8 Table 2 models of v4 (`harness/v4_config.py::MODELS_V4`): `gpt2`, `microsoft/phi-2`, `mistralai/Mistral-7B-v0.1`, `allenai/OLMo-2-1124-7B`, `Qwen/Qwen2.5-7B`, `google/gemma-2-9b`, `meta-llama/Llama-2-7b-hf`, `meta-llama/Meta-Llama-3-8B`. Same pinned revisions as v4 (`harness/v4_config.py::REVISIONS`).
- **Protocol and infrastructure:** CounterFact 500 facts (`azhx/counterfact`), 70/30 split by fact, mean pool over non-pad tokens in fp32 (`max_length=64`, batch 8), hard same-relation top-1 cosine scorer, layer `floor(0.67 L)`, fp16 weights, same software pins as v4 (`torch==2.5.1`, `transformers==4.47.1`, `concept-erasure==0.2.4`). One NVIDIA A10G per model on Modal app `sheaf-v4-pcbaseline`, volume `sheaf-v4-pcbaseline-artifacts`.
- **Seeds and pairing:** all confirmatory seeds `0-9` and hold-out seeds `100-109` (same as v4). Seeds run confirmatory first, then hold-out. Every arm is computed in the same process per seed, so all contrasts are paired item by item.
- **Arms (scored at full hidden dimension with cosine unless stated):**
  - `M_authors`: the paper's H0 20-D arm (edge dim 128, `k=20`).
  - `B0`: raw full-state cosine.
  - `LEACE_pair_full`: the v4 primary arm recomputed in-process (`concept_erasure.LeaceFitter` in float64, authors' `fit_pair_eraser` construction on `harness/real_leace.py::pair_concept_rows`).
  - `B0_rm_top1` and `B0_rm_top2` (primary baselines): raw cosine after projecting out the top-1 / top-2 principal directions from queries and centroids (projection applied to uncentred vectors). Principal directions come from the SVD of the mean-centred pair-concept fit rows `Xp` (the same `2n` fit rows that `LEACE_pair_full` is fit on, `harness/real_leace.py::pair_concept_rows`), using no labels.
  - `B0_rm_top1_Ha` and `B0_rm_top2_Ha` (secondary descriptive arms; cannot affect any label): same projection applied to uncentred vectors, but with principal directions from the SVD of the mean-centred train pair-A rows `H_a` only (the construction used in the exploratory controls).
- **Diagnostics (recorded per seed):**
  - `|cos|` of `Xp` PC1 with the fit-row mean direction and with PC1 of `H_a`.
  - Variance share of PC1 and PC2 of `Xp` (and of `H_a`).
  - Mean relative query change `||x - e(x)|| / ||x||` per transformed arm.
  - `LEACE_pair_full` fit-row relative class-mean gap after erasure: validity threshold `< 1e-3` as in v4. A seed that fails is excluded and reported; a model with `> 2` excluded seeds in a split counts as missing.
  - Leakage audit per seed, including train/test fact overlap, fit/eval prompt-text overlap, and fit/eval activation row-hash overlap.
  - Item-level parity of `M_authors`, `B0`, and `LEACE_pair_full` against the stored v4 per-seed files (`runtime/v4_real_leace/`), reported only.

## Statistics and contrasts

- **Point estimates (as v4 / v4 controls):** per-model observed contrast = mean over valid seeds of the paired per-seed accuracy difference in percentage points (`pp`); 8-model mean = unweighted mean over the 8 models.
- **Confidence intervals:**
  - *Item-bootstrap 95% CI:* per-seed item bootstrap (2000 replicates, RNG `1000 + seed + offset`, with offsets fixed in `scripts/aggregate_v4_pcbaseline.py` and disjoint from earlier protocols), aggregated via 5000 outer two-level draws (RNG 2026); 2.5 and 97.5 percentiles.
  - *Seed-level 95% Student-t CI:* per model, Student-t CI over seeds with `df = n_seeds - 1`; for the 8-model mean, Student-t CI over seeds of the per-seed model-mean (`df = n_seeds - 1`).
- **Primary contrast:** 8-model mean of `M_authors - B0_rm_top1`, computed separately for confirmatory and hold-out splits.
- **Secondary contrasts (descriptive only; no label):** `M_authors - B0_rm_top2`, `M_authors - B0`, `M_authors - LEACE_pair_full`, `LEACE_pair_full - B0_rm_top1`, and the primary contrast `M_authors - B0_rm_top1` restricted to the six models other than `gpt2` and `meta-llama/Llama-2-7b-hf`.

## Decision rules

Threshold `T = 17.1 / 2 = 8.55 pp` (half of the paper's 8-model mean margin; the choice of half is arbitrary and fixed in advance).

### Primary label (8-model mean of `M_authors - B0_rm_top1`)

Applied mechanically by `scripts/aggregate_v4_pcbaseline.py`:

- **`largely_explained`** ("the headline margin is largely explained by raw-cosine anisotropy"): on **both** splits, the item-bootstrap 95% CI upper bound `< 8.55` **and** the seed-level t-CI upper bound `< 8.55`.
- **`survives`** ("the sheaf margin survives a label-free 1-direction baseline"): on **both** splits, the item-bootstrap 95% CI lower bound `>= 8.55` **and** the seed-level t-CI lower bound `>= 8.55`.
- **`partially_explained`**: anything else with all 8 models complete (neither condition holds, e.g., the margin is reduced below 17.1 pp without clearing either bound on both splits).
- **`inconclusive`**: any of the 8 models has fewer than 5 valid seeds in either split (e.g., from the budget stop below) or counts as missing (`> 2` validity-excluded seeds in a split).

### Per-model labels (descriptive, same rule family)

For each model and split, apply the seed-level 95% Student-t CI of `M_authors - B0_rm_top1`:

- `h0_better`: lower bound `> 0`.
- `h0_not_better`: CI includes `0` or is entirely below `0` (lower bound `<= 0`).

Across splits, each complete model receives one label:

- `h0_better_both_splits`: `h0_better` on both confirmatory and hold-out splits.
- `h0_not_better_in_at_least_one_split`: `h0_not_better` on confirmatory, hold-out, or both.
- `inconclusive`: model missing or fewer than 5 valid seeds in either split.

Report the counts of models in each class. Apply the same per-model labelling to `M_authors - B0_rm_top2` as a secondary reading.

### What the labels mean and do not mean

The rule does not produce a `falsified` label. `largely_explained` does not show the sheaf method is wrong or that the paper's measured Table 2 numbers are wrong (those reproduce with the paper's arm in v4); it says that most of the +17.1 pp gap to "LEACE" is a gap to a weak raw-cosine baseline. A `survives` result would say the opposite and will be reported as such, including that it contradicts the exploratory Llama-2-7B control. No label is a claim of statistical significance beyond the stated CIs.

## Budget and stopping

- **Step cap:** hard stop at `$5.00` for this step (estimated from container wall clock times published Modal rates, as in v4).
- **Per-container caps:** `gpt2` `$0.08`, `microsoft/phi-2` `$0.25`, and each of the six 7-9B models `$0.72` (sum of caps `$4.65`). Before each seed, the runner checks elapsed estimated cost and stops if the model's cap is exceeded. Stopped seeds are reported as missing; nothing is rerun to improve a result.
- **Combined spend cap:** total hackathon spend across `leela-*`, `sheaf-*`, and `bdlru-*` apps must stay below `$59` (approximately `$50.11` as of 8 Dec 12:30 UTC per `hackspend.sh`, whose billing report is day-granular and may undercount).
- **Re-encoding and gated models:** no cached activations exist from earlier runs (v4 per-seed JSONs store per-item correctness only), so every seed re-encodes from scratch. Gated models (`google/gemma-2-9b`, `meta-llama/Llama-2-7b-hf`, `meta-llama/Meta-Llama-3-8B`) use the same access path as v3b/v4, with the Hugging Face token passed only as an in-memory Modal secret and never printed.

## Reporting commitments and limitations

- **Tables and summaries:** for both confirmatory and hold-out splits, report a per-model table covering `M_authors` (H0), `B0`, `LEACE_pair_full`, `B0_rm_top1`, `B0_rm_top2`, and `M_authors - B0_rm_top1` with both item-bootstrap and seed-level Student-t 95% CIs.
- **Aggregate and subset results:** report the 8-model means, the mechanical primary label, per-model label counts (for `B0_rm_top1` and `B0_rm_top2`), and the six-model subset excluding `gpt2` and `meta-llama/Llama-2-7b-hf`.
- **Secondary arms and audits:** report all secondary contrasts, `B0_rm_top1_Ha` and `B0_rm_top2_Ha`, PC/edit/erasure diagnostics, leakage audits, and v4 parity checks.
- **Limitations:** single layer (`floor(0.67 L)`), hard same-relation retrieval only, principal directions fit on one set of rows (`Xp`, with `H_a` reported as a descriptive sensitivity), and a full-dimension baseline compared against 20-D H0 (a different comparison from the paper's stated Table 2 comparison).
- **Planned outputs:**
  - Per-seed JSONs: `runtime/v4_pcbaseline/{confirmatory,holdout}/<model>__seed<N>.json`
  - Aggregated summary: `runtime/v4_pcbaseline/summary.json` (`scripts/aggregate_v4_pcbaseline.py`)
  - Report: `docs/V4_PCBASELINE.md`

## Timeline

- Pushed at: `<filled in by the commit message, not here>`
- The push timestamp will be taken from the GitHub events API, compared against the first container start time in the Modal logs, and reported in `docs/V4_PCBASELINE.md`.
