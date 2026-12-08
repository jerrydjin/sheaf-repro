# v4 PC-removal baseline: 8-model results

## Purpose and status

This follow-up was pre-registered in `docs/PREREG_v4_pcbaseline.md` to test how much of the paper's `+17.1 pp` Table 2 headline margin (`H⁰ 20D` over its Table 2 LEACE arm) survives against a minimal, label-free baseline that projects out the top principal direction(s) of raw full-state activations. For the repository-wide verdict wording and scope, see `docs/VERDICT.md`.

It was motivated by the exploratory v4 controls (`docs/V4_CONTROLS.md`, GPT-2 and Llama-2-7B, 5 confirmatory + 5 hold-out seeds), where removing the top-1 principal direction of the fit rows lifted raw cosine more than working pair-concept LEACE and reached at or above 20-D H⁰ on Llama-2-7B. Because the decision rules in `docs/PREREG_v4_pcbaseline.md` were written after seeing those GPT-2 and Llama-2-7B control results and before any data existed from the other six Table 2 models, **GPT-2 and Llama-2-7B are not independent confirmation**; the six-model subset excluding them is therefore reported alongside the 8-model mean.

This comparison pits 20-D H⁰ (`M_authors`) against a full-dimension label-free baseline (`B0_rm_top1`, with `B0_rm_top2` and `H_a`-fit variants as secondary arms), which is **not** the paper's stated Table 2 comparison (H⁰ vs LEACE-preserved). It does not change, re-open, or re-score the v4 verdict (`docs/PREREG_v4_real_leace.md`, `docs/V4_REAL_LEACE.md`).

## Run facts and timeline

- **Pre-registration commit:** `7d33a6b1890432145cad3f554f14fa92be738748` (`docs/PREREG_v4_pcbaseline.md`), committed `2026-12-08T12:36:19Z`, pushed `2026-12-08T12:36:36Z` (git push time recorded on the box; the GitHub `/events` API had not listed branch pushes when checked, so the push time is box-recorded rather than third-party verified via `/events`).
- **Code commit:** `e17765f`, pushed `2026-12-08T12:42:04Z`.
- **Container timeline (UTC, `2026-12-08`):**
  - First container start (GPT-2 smoke seed 0, same code, same arms): `12:42:18Z`.
  - Full run launched: `12:42:44Z` (first full-run container started `12:42:55Z`).
  - Last container finished: `13:13:43Z`.
  - The pre-registration was therefore pushed **5m42s** before the first container started (`12:36:36Z` vs `12:42:18Z`) and before any data existed.
- **Completion and integrity:** All **160 model-seeds** (8 models × 20 seeds: confirmatory `0–9` and hold-out `100–109`) completed on Modal app `sheaf-v4-pcbaseline` (volume `sheaf-v4-pcbaseline-artifacts`, one NVIDIA A10G per model), with **`0` failures** and **`0` budget stops**. No seed was rerun or dropped. No cached activations existed from earlier runs, so every seed re-encoded from scratch. Leakage audits recorded `0` overlaps across all 160 seeds, and item-level parity with stored v4 files (`runtime/v4_real_leace/`) was `10/10` exact (`0` item diffs) on every model, split, and shared arm (`M_authors`, `B0`, `LEACE_pair_full`).
- **Estimated cost:** Estimated from container wall clock × the runner's published-rate formula from the eight job summaries in `runtime/v4_pcbaseline/job_summaries.jsonl`:
  - `gpt2`: `$0.0654` (`164.0 s`, cap `$0.08`)
  - `microsoft/phi-2`: `$0.2606` (`653.8 s`, cap `$0.25`)
  - `Qwen/Qwen2.5-7B`: `$0.5425` (`1360.7 s`, cap `$0.72`)
  - `meta-llama/Llama-2-7b-hf`: `$0.5493` (`1377.7 s`, cap `$0.72`)
  - `meta-llama/Meta-Llama-3-8B`: `$0.5438` (`1364.1 s`, cap `$0.72`)
  - `allenai/OLMo-2-1124-7B`: `$0.5582` (`1400.1 s`, cap `$0.72`)
  - `mistralai/Mistral-7B-v0.1`: `$0.6009` (`1507.3 s`, cap `$0.72`)
  - `google/gemma-2-9b`: `$0.7364` (`1847.2 s`, cap `$0.72`)
  - Sum of the eight full-run containers: **`$3.8571`** (`$3.86`); adding the **`$0.0066`** GPT-2 smoke seed gives **`$3.8637`** (**`~$3.86`**, under `$3.87`). The `$5.00` step hard stop was not reached (phi-2 and gemma-2-9b crossed their per-container caps during their final seed because the cap check runs before each seed, so `stopped_budget` remained `false` on all containers).
  - Note on log completeness: `runtime/v4_pcbaseline/jobs.jsonl` on the Modal volume lost lines to concurrent writes across containers, so `runtime/v4_pcbaseline/job_summaries.jsonl` (copied from the launch log) is the complete record.
  - Hackathon-wide spend from `hackspend.sh` is reported separately by the owner and is not stated here.
- **Artifacts:** Per-seed JSONs in `runtime/v4_pcbaseline/{confirmatory,holdout}/`, aggregated summary in `runtime/v4_pcbaseline/summary.json` (`scripts/aggregate_v4_pcbaseline.py`), report tables from `scripts/report_v4_pcbaseline.py`.

## Results (verbatim output of `scripts/report_v4_pcbaseline.py`)

## Verdict

- **Primary contrast**: `M_authors_minus_B0_rm_top1` (threshold `T = 8.55 pp`)
- **Primary verdict**: `largely_explained` (complete=`True`)
- **Rule basis**: both splits: item-CI upper < 8.55 pp and seed-t-CI upper < 8.55 pp
- **Secondary (`M_authors_minus_B0_rm_top2`)**: `largely_explained` (descriptive_only: the pre-registration assigns no label to this contrast; the label is the same function applied for convenience)
- **Confirmatory 8-model mean** (8/8): item +6.69 [+6.21, +7.19], seed t-CI [+5.51, +7.88] (0/10), arch-level t-CI (df=7) [+1.43, +11.96]
- **Confirmatory observed H0 − B0 & fraction removed** (8/8): H0 − B0 +16.49 [+15.97, +17.02] (seed t-CI [+15.29, +17.70] (0/10)); fraction removed: `B0_rm_top1` 59.4% (0.594), `LEACE_pair_full` 38.5% (0.385)
- **Confirmatory 6-model mean** (6/6): item +6.67 [+6.13, +7.24], seed t-CI [+5.47, +7.86] (0/10)
- **Holdout 8-model mean** (8/8): item +6.57 [+6.12, +7.07], seed t-CI [+5.66, +7.49] (0/10), arch-level t-CI (df=7) [+1.26, +11.89]
- **Holdout observed H0 − B0 & fraction removed** (8/8): H0 − B0 +16.86 [+16.31, +17.36] (seed t-CI [+15.39, +18.34] (0/10)); fraction removed: `B0_rm_top1` 61.0% (0.610), `LEACE_pair_full` 41.3% (0.413)
- **Holdout 6-model mean** (6/6): item +6.56 [+6.04, +7.13], seed t-CI [+5.72, +7.40] (0/10)
- **Per-model seed-t-CI counts (`M_authors_minus_B0_rm_top1`)**: confirmatory `h0_better`=6/8, holdout `h0_better`=6/8, `h0_better_both_splits`=6/8, `h0_not_better_in_at_least_one_split`=2/8, `inconclusive`=0/8
- **Per-model seed-t-CI counts (`M_authors_minus_B0_rm_top2`)**: confirmatory `h0_better`=5/8, holdout `h0_better`=5/8, `h0_better_both_splits`=5/8, `h0_not_better_in_at_least_one_split`=3/8, `inconclusive`=0/8
- **Leakage audit totals**: train_test_fact_overlap=0, fit_eval_prompt_text_overlap=0, fit_eval_row_hash_overlap=0

## Gap decomposition (8-model mean)

| Split | Contrast | Remaining H0 − arm (pp, item 95% CI) | Seed t-CI (df=9) | Lift over B0 (arm − B0, pp) | Fraction of H0 − B0 removed |
| --- | --- | --- | --- | --- | --- |
| Confirmatory | H0 − B0 (raw cosine / identity LEACE) | +16.49 [+15.97, +17.02] | [+15.29, +17.70] (0/10) | — | 0.0% (0.000) |
| Confirmatory | H0 − LEACE_pair_full (working LEACE) | +10.15 [+9.62, +10.65] | [+9.22, +11.07] (0/10) | +6.35 | 38.5% (0.385) |
| Confirmatory | H0 − B0_rm_top1 (top-1 PC removed) | +6.69 [+6.21, +7.19] | [+5.51, +7.88] (0/10) | +9.80 | 59.4% (0.594) |
| Confirmatory | H0 − B0_rm_top2 (top-2 PCs removed, secondary) | +5.01 [+4.51, +5.49] | [+3.98, +6.04] (0/10) | +11.48 | 69.6% (0.696) |
| Holdout | H0 − B0 (raw cosine / identity LEACE) | +16.86 [+16.31, +17.36] | [+15.39, +18.34] (0/10) | — | 0.0% (0.000) |
| Holdout | H0 − LEACE_pair_full (working LEACE) | +9.90 [+9.38, +10.38] | [+8.85, +10.95] (0/10) | +6.96 | 41.3% (0.413) |
| Holdout | H0 − B0_rm_top1 (top-1 PC removed) | +6.57 [+6.12, +7.07] | [+5.66, +7.49] (0/10) | +10.29 | 61.0% (0.610) |
| Holdout | H0 − B0_rm_top2 (top-2 PCs removed, secondary) | +5.06 [+4.58, +5.52] | [+4.17, +5.95] (0/10) | +11.80 | 70.0% (0.700) |

## Primary results (per-model, per-split)

### Confirmatory seeds

| Model | Valid | H0 (%) | B0 (%) | Real LEACE (%) | rm_top1 (%) | rm_top2 (%) | H0 − rm_top1 (item 95% CI) | H0 − rm_top1 seed t-CI (≤0 seeds) | H0 − rm_top2 (item 95% CI) | H0 − rm_top2 seed t-CI (≤0 seeds) | Split label |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 10/10 | 86.37 | 44.04 | 62.06 | 70.06 | 71.58 | +16.31 [+14.83, +17.79] | [+13.81, +18.81] (0/10) | +14.79 [+13.30, +16.27] | [+12.56, +17.02] (0/10) | `h0_better` |
| microsoft/phi-2 | 10/10 | 84.26 | 69.72 | 69.04 | 75.35 | 75.79 | +8.91 [+7.58, +10.30] | [+6.68, +11.14] (0/10) | +8.47 [+7.11, +9.82] | [+6.23, +10.72] (0/10) | `h0_better` |
| mistralai/Mistral-7B-v0.1 | 10/10 | 86.26 | 78.44 | 81.67 | 82.71 | 87.04 | +3.55 [+2.26, +4.91] | [+2.05, +5.05] (1/10) | -0.78 [-2.01, +0.42] | [-2.32, +0.76] (6/10) | `h0_better` |
| allenai/OLMo-2-1124-7B | 10/10 | 86.47 | 81.85 | 82.63 | 82.18 | 82.93 | +4.29 [+3.01, +5.54] | [+2.58, +6.00] (0/10) | +3.53 [+2.24, +4.81] | [+1.90, +5.17] (0/10) | `h0_better` |
| Qwen/Qwen2.5-7B | 10/10 | 66.49 | 50.94 | 53.67 | 56.02 | 58.39 | +10.47 [+8.98, +11.97] | [+9.06, +11.89] (0/10) | +8.10 [+6.61, +9.53] | [+6.40, +9.80] (0/10) | `h0_better` |
| google/gemma-2-9b | 10/10 | 77.45 | 55.42 | 64.50 | 65.52 | 65.75 | +11.93 [+10.41, +13.54] | [+8.83, +15.03] (0/10) | +11.70 [+10.16, +13.26] | [+8.71, +14.70] (0/10) | `h0_better` |
| meta-llama/Llama-2-7b-hf | 10/10 | 82.15 | 69.34 | 80.10 | 84.90 | 86.85 | -2.75 [-4.05, -1.41] | [-4.36, -1.14] (8/10) | -4.70 [-5.98, -3.41] | [-6.11, -3.29] (10/10) | `h0_not_better` |
| meta-llama/Meta-Llama-3-8B | 10/10 | 86.28 | 74.03 | 80.89 | 85.43 | 87.31 | +0.85 [-0.40, +2.06] | [-0.88, +2.58] (5/10) | -1.03 [-2.21, +0.19] | [-2.24, +0.18] (7/10) | `h0_not_better` |
| **8-model mean** | 8/8 | 81.97 | 65.47 | 71.82 | 75.27 | 76.96 | **+6.69 [+6.21, +7.19]** | **[+5.51, +7.88] (0/10)** | +5.01 [+4.51, +5.49] | [+3.98, +6.04] (0/10) | |
| **6-model mean (excl. GPT-2, Llama-2-7B)** | 6/6 | 81.20 | 68.40 | 72.07 | 74.53 | 76.20 | **+6.67 [+6.13, +7.24]** | **[+5.47, +7.86] (0/10)** | +5.00 [+4.45, +5.54] | [+3.94, +6.06] (0/10) | |

### Holdout seeds

| Model | Valid | H0 (%) | B0 (%) | Real LEACE (%) | rm_top1 (%) | rm_top2 (%) | H0 − rm_top1 (item 95% CI) | H0 − rm_top1 seed t-CI (≤0 seeds) | H0 − rm_top2 (item 95% CI) | H0 − rm_top2 seed t-CI (≤0 seeds) | Split label |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 10/10 | 86.81 | 44.22 | 63.24 | 71.34 | 72.25 | +15.47 [+13.98, +16.93] | [+13.52, +17.43] (0/10) | +14.56 [+13.05, +16.02] | [+12.47, +16.65] (0/10) | `h0_better` |
| microsoft/phi-2 | 10/10 | 84.61 | 70.56 | 71.14 | 77.63 | 77.74 | +6.98 [+5.62, +8.35] | [+5.52, +8.44] (0/10) | +6.87 [+5.54, +8.32] | [+5.69, +8.05] (0/10) | `h0_better` |
| mistralai/Mistral-7B-v0.1 | 10/10 | 86.73 | 78.94 | 82.07 | 83.70 | 86.98 | +3.03 [+1.77, +4.38] | [+2.00, +4.07] (0/10) | -0.25 [-1.44, +0.98] | [-1.40, +0.90] (5/10) | `h0_better` |
| allenai/OLMo-2-1124-7B | 10/10 | 87.81 | 83.14 | 83.97 | 83.74 | 84.76 | +4.07 [+2.86, +5.33] | [+2.48, +5.66] (0/10) | +3.04 [+1.78, +4.23] | [+1.43, +4.66] (0/10) | `h0_better` |
| Qwen/Qwen2.5-7B | 10/10 | 67.94 | 52.44 | 55.47 | 57.76 | 59.90 | +10.18 [+8.75, +11.69] | [+8.30, +12.07] (0/10) | +8.04 [+6.57, +9.46] | [+5.94, +10.14] (0/10) | `h0_better` |
| google/gemma-2-9b | 10/10 | 78.67 | 54.15 | 63.70 | 64.32 | 64.73 | +14.35 [+12.85, +15.86] | [+12.17, +16.53] (0/10) | +13.94 [+12.35, +15.41] | [+11.66, +16.21] (0/10) | `h0_better` |
| meta-llama/Llama-2-7b-hf | 10/10 | 82.46 | 68.76 | 80.99 | 84.69 | 87.25 | -2.23 [-3.52, -0.89] | [-4.46, +0.00] (7/10) | -4.79 [-6.02, -3.51] | [-6.87, -2.70] (9/10) | `h0_not_better` |
| meta-llama/Meta-Llama-3-8B | 10/10 | 86.78 | 74.71 | 82.07 | 86.04 | 87.73 | +0.73 [-0.46, +1.96] | [-0.82, +2.28] (4/10) | -0.95 [-2.19, +0.24] | [-2.04, +0.13] (9/10) | `h0_not_better` |
| **8-model mean** | 8/8 | 82.73 | 65.87 | 72.83 | 76.15 | 77.67 | **+6.57 [+6.12, +7.07]** | **[+5.66, +7.49] (0/10)** | +5.06 [+4.58, +5.52] | [+4.17, +5.95] (0/10) | |
| **6-model mean (excl. GPT-2, Llama-2-7B)** | 6/6 | 82.09 | 68.99 | 73.07 | 75.53 | 76.98 | **+6.56 [+6.04, +7.13]** | **[+5.72, +7.40] (0/10)** | +5.11 [+4.56, +5.66] | [+4.32, +5.90] (0/10) | |

## Secondary arms and contrasts (Ha variants, H0 − LEACE, LEACE − rm_top1)

### Confirmatory seeds

| Model | rm_top1_Ha (%) | rm_top2_Ha (%) | H0 − rm_top1_Ha | H0 − rm_top2_Ha | H0 − LEACE | LEACE − rm_top1 | LEACE − B0 | rm_top1 − B0 | H0 − B0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 70.18 | 72.43 | +16.19 [+14.73, +17.60] | +13.94 [+12.47, +15.37] | +24.31 [+22.72, +25.84] | -8.00 [-9.22, -6.76] | +18.02 [+16.38, +19.57] | +26.02 [+24.53, +27.55] | +42.33 [+40.78, +43.94] |
| microsoft/phi-2 | 75.51 | 76.91 | +8.75 [+7.38, +10.17] | +7.35 [+5.94, +8.69] | +15.22 [+13.76, +16.62] | -6.31 [-7.30, -5.30] | -0.68 [-1.76, +0.47] | +5.63 [+4.74, +6.60] | +14.54 [+13.10, +16.02] |
| mistralai/Mistral-7B-v0.1 | 81.98 | 87.20 | +4.28 [+2.93, +5.57] | -0.94 [-2.20, +0.31] | +4.58 [+3.28, +5.94] | -1.03 [-1.77, -0.28] | +3.24 [+2.33, +4.17] | +4.27 [+3.43, +5.10] | +7.82 [+6.49, +9.24] |
| allenai/OLMo-2-1124-7B | 82.24 | 82.70 | +4.22 [+2.99, +5.52] | +3.76 [+2.49, +5.08] | +3.84 [+2.54, +5.13] | +0.45 [+0.06, +0.87] | +0.78 [+0.46, +1.12] | +0.33 [+0.00, +0.67] | +4.61 [+3.32, +5.91] |
| Qwen/Qwen2.5-7B | 56.18 | 58.76 | +10.31 [+8.83, +11.78] | +7.74 [+6.22, +9.16] | +12.82 [+11.31, +14.30] | -2.34 [-3.24, -1.49] | +2.73 [+1.65, +3.86] | +5.07 [+4.11, +6.08] | +15.55 [+14.02, +17.06] |
| google/gemma-2-9b | 65.82 | 66.28 | +11.64 [+10.08, +13.18] | +11.18 [+9.68, +12.75] | +12.96 [+11.33, +14.49] | -1.02 [-1.89, -0.20] | +9.08 [+7.89, +10.27] | +10.10 [+9.02, +11.22] | +22.03 [+20.47, +23.63] |
| meta-llama/Llama-2-7b-hf | 84.79 | 87.62 | -2.64 [-3.89, -1.32] | -5.47 [-6.70, -4.15] | +2.05 [+0.66, +3.41] | -4.81 [-5.67, -4.01] | +10.76 [+9.42, +12.11] | +15.56 [+14.37, +16.72] | +12.81 [+11.31, +14.34] |
| meta-llama/Meta-Llama-3-8B | 85.39 | 88.34 | +0.90 [-0.36, +2.11] | -2.06 [-3.29, -0.85] | +5.39 [+4.07, +6.75] | -4.54 [-5.37, -3.69] | +6.86 [+5.70, +8.01] | +11.40 [+10.32, +12.42] | +12.25 [+10.84, +13.69] |
| **8-model mean** | 75.26 | 77.53 | +6.71 [+6.23, +7.21] | +4.43 [+3.98, +4.93] | +10.15 [+9.62, +10.65] | -3.45 [-3.76, -3.13] | +6.35 [+5.96, +6.75] | +9.80 [+9.45, +10.17] | +16.49 [+15.97, +17.02] |
| **6-model mean** | 74.52 | 76.70 | +6.68 [+6.11, +7.26] | +4.50 [+3.96, +5.07] | +9.13 [+8.55, +9.71] | -2.47 [-2.80, -2.13] | +3.67 [+3.27, +4.09] | +6.13 [+5.77, +6.50] | +12.80 [+12.19, +13.38] |

### Holdout seeds

| Model | rm_top1_Ha (%) | rm_top2_Ha (%) | H0 − rm_top1_Ha | H0 − rm_top2_Ha | H0 − LEACE | LEACE − rm_top1 | LEACE − B0 | rm_top1 − B0 | H0 − B0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 71.42 | 72.91 | +15.39 [+13.88, +16.82] | +13.90 [+12.48, +15.32] | +23.57 [+21.98, +25.17] | -8.10 [-9.29, -6.89] | +19.02 [+17.42, +20.67] | +27.11 [+25.59, +28.63] | +42.59 [+41.04, +44.14] |
| microsoft/phi-2 | 77.70 | 78.98 | +6.92 [+5.52, +8.33] | +5.63 [+4.20, +7.02] | +13.47 [+12.00, +14.93] | -6.49 [-7.52, -5.48] | +0.58 [-0.51, +1.77] | +7.07 [+6.15, +8.05] | +14.05 [+12.51, +15.57] |
| mistralai/Mistral-7B-v0.1 | 82.92 | 86.82 | +3.81 [+2.50, +5.07] | -0.09 [-1.30, +1.13] | +4.66 [+3.29, +5.90] | -1.63 [-2.41, -0.86] | +3.13 [+2.21, +4.06] | +4.76 [+3.94, +5.60] | +7.79 [+6.45, +9.12] |
| allenai/OLMo-2-1124-7B | 83.58 | 84.56 | +4.23 [+2.99, +5.44] | +3.25 [+1.98, +4.49] | +3.84 [+2.55, +5.11] | +0.23 [-0.16, +0.62] | +0.82 [+0.48, +1.17] | +0.59 [+0.28, +0.91] | +4.66 [+3.41, +5.90] |
| Qwen/Qwen2.5-7B | 57.78 | 60.00 | +10.16 [+8.66, +11.59] | +7.94 [+6.47, +9.40] | +12.47 [+10.97, +13.92] | -2.29 [-3.16, -1.50] | +3.03 [+1.96, +4.08] | +5.32 [+4.43, +6.20] | +15.51 [+13.96, +16.99] |
| google/gemma-2-9b | 64.05 | 64.81 | +14.62 [+13.14, +16.14] | +13.86 [+12.36, +15.35] | +14.97 [+13.49, +16.48] | -0.62 [-1.36, +0.17] | +9.55 [+8.46, +10.74] | +10.17 [+9.15, +11.23] | +24.52 [+22.85, +26.10] |
| meta-llama/Llama-2-7b-hf | 84.72 | 87.39 | -2.25 [-3.55, -0.95] | -4.93 [-6.22, -3.64] | +1.48 [+0.12, +2.87] | -3.71 [-4.55, -2.84] | +12.23 [+10.91, +13.61] | +15.94 [+14.74, +17.13] | +13.71 [+12.26, +15.18] |
| meta-llama/Meta-Llama-3-8B | 86.09 | 88.58 | +0.69 [-0.55, +1.91] | -1.80 [-3.03, -0.67] | +4.71 [+3.37, +6.02] | -3.97 [-4.81, -3.15] | +7.36 [+6.16, +8.54] | +11.33 [+10.29, +12.42] | +12.06 [+10.67, +13.43] |
| **8-model mean** | 76.03 | 78.00 | +6.69 [+6.21, +7.17] | +4.72 [+4.25, +5.18] | +9.90 [+9.38, +10.38] | -3.32 [-3.62, -3.02] | +6.96 [+6.57, +7.38] | +10.29 [+9.93, +10.67] | +16.86 [+16.31, +17.36] |
| **6-model mean** | 75.35 | 77.29 | +6.74 [+6.15, +7.31] | +4.80 [+4.23, +5.33] | +9.02 [+8.45, +9.56] | -2.46 [-2.78, -2.14] | +4.08 [+3.68, +4.49] | +6.54 [+6.19, +6.92] | +13.10 [+12.50, +13.64] |

## Diagnostics (mean over valid seeds)

### Confirmatory seeds

| Model | \|cos(PC1_Xp, mean_Xp)\| | \|cos(PC1_Xp, PC1_Ha)\| | PC1_Xp var | PC2_Xp var | PC1_Ha var | PC2_Ha var | Rel Δq LEACE | Rel Δq rm_top1 | Rel Δq rm_top2 | Max LEACE gap after | Fit dtype |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 0.9836 | 1.0000 | 0.9443 | 0.0046 | 0.9423 | 0.0041 | 0.2686 | 0.9706 | 0.9724 | 1.87e-09 | float64 |
| microsoft/phi-2 | 0.9749 | 0.9995 | 0.6603 | 0.0195 | 0.6461 | 0.0157 | 0.2410 | 0.9113 | 0.9133 | 8.05e-10 | float64 |
| mistralai/Mistral-7B-v0.1 | 0.9816 | 0.9985 | 0.6852 | 0.0219 | 0.6934 | 0.0405 | 0.2099 | 0.9450 | 0.9467 | 2.72e-09 | float64 |
| allenai/OLMo-2-1124-7B | 0.0643 | 0.7051 | 0.0448 | 0.0392 | 0.0346 | 0.0328 | 0.0610 | 0.1033 | 0.1595 | 7.77e-10 | float64 |
| Qwen/Qwen2.5-7B | 0.9996 | 1.0000 | 0.9939 | 0.0005 | 0.9946 | 0.0003 | 0.3286 | 0.9985 | 0.9986 | 1.24e-09 | float64 |
| google/gemma-2-9b | 0.9229 | 0.9994 | 0.4975 | 0.0360 | 0.5011 | 0.0279 | 0.1357 | 0.8879 | 0.8896 | 8.00e-10 | float64 |
| meta-llama/Llama-2-7b-hf | 0.9975 | 1.0000 | 0.9702 | 0.0014 | 0.9701 | 0.0014 | 0.3215 | 0.9916 | 0.9937 | 8.83e-10 | float64 |
| meta-llama/Meta-Llama-3-8B | 0.9842 | 0.9999 | 0.8057 | 0.0098 | 0.8099 | 0.0090 | 0.2678 | 0.9555 | 0.9645 | 1.03e-09 | float64 |

### Holdout seeds

| Model | \|cos(PC1_Xp, mean_Xp)\| | \|cos(PC1_Xp, PC1_Ha)\| | PC1_Xp var | PC2_Xp var | PC1_Ha var | PC2_Ha var | Rel Δq LEACE | Rel Δq rm_top1 | Rel Δq rm_top2 | Max LEACE gap after | Fit dtype |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 0.9837 | 1.0000 | 0.9433 | 0.0046 | 0.9415 | 0.0042 | 0.2651 | 0.9703 | 0.9721 | 2.19e-09 | float64 |
| microsoft/phi-2 | 0.9752 | 0.9996 | 0.6627 | 0.0191 | 0.6504 | 0.0157 | 0.2535 | 0.9104 | 0.9122 | 1.09e-09 | float64 |
| mistralai/Mistral-7B-v0.1 | 0.9813 | 0.9987 | 0.6777 | 0.0203 | 0.6881 | 0.0382 | 0.2167 | 0.9441 | 0.9458 | 2.59e-09 | float64 |
| allenai/OLMo-2-1124-7B | 0.0420 | 0.8092 | 0.0436 | 0.0374 | 0.0350 | 0.0316 | 0.0616 | 0.1042 | 0.1556 | 8.09e-10 | float64 |
| Qwen/Qwen2.5-7B | 0.9996 | 1.0000 | 0.9937 | 0.0004 | 0.9945 | 0.0003 | 0.3363 | 0.9986 | 0.9986 | 1.20e-09 | float64 |
| google/gemma-2-9b | 0.9221 | 0.9994 | 0.4915 | 0.0365 | 0.4955 | 0.0286 | 0.1372 | 0.8866 | 0.8882 | 2.01e-09 | float64 |
| meta-llama/Llama-2-7b-hf | 0.9974 | 1.0000 | 0.9697 | 0.0013 | 0.9700 | 0.0014 | 0.3248 | 0.9917 | 0.9940 | 1.52e-09 | float64 |
| meta-llama/Meta-Llama-3-8B | 0.9839 | 0.9999 | 0.8024 | 0.0095 | 0.8078 | 0.0090 | 0.2748 | 0.9548 | 0.9638 | 1.03e-09 | float64 |

## Parity vs stored v4 files

| Model | Split | Seeds exact / compared | Max item diff | M_authors (exact, max item, max pp) | B0 (exact, max item, max pp) | LEACE_pair_full (exact, max item, max pp) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| microsoft/phi-2 | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| mistralai/Mistral-7B-v0.1 | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| allenai/OLMo-2-1124-7B | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| Qwen/Qwen2.5-7B | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| google/gemma-2-9b | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| meta-llama/Llama-2-7b-hf | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| meta-llama/Meta-Llama-3-8B | confirmatory | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| gpt2 | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| microsoft/phi-2 | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| mistralai/Mistral-7B-v0.1 | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| allenai/OLMo-2-1124-7B | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| Qwen/Qwen2.5-7B | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| google/gemma-2-9b | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| meta-llama/Llama-2-7b-hf | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |
| meta-llama/Meta-Llama-3-8B | holdout | 10/10 | 0 | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp | 10/10, 0, 0.000 pp |

## Mechanical reading

- **Primary pre-registered label (`M_authors - B0_rm_top1`, threshold `T = 8.55 pp`):** **`largely_explained`** (`complete = true`). This is strictly the name of the mechanical pre-registered label at threshold `T = 8.55 pp` (half of the paper's `17.1 pp`), not a claim that raw-cosine anisotropy explains the entire margin: about `~60%` (`59.4%` confirmatory / `61.0%` hold-out) of the observed `H0 − B0` gap is removed, while `~40%` (`+6.69 / +6.57 pp`) remains on average, `H0` still wins on `6/8` models, and GPT-2 (`+16.31 / +15.47 pp`), Gemma-2-9B (`+11.93 / +14.35 pp`), and Qwen2.5-7B (`+10.47 / +10.18 pp`) retain `>10 pp` margins. On both splits, both the item-bootstrap 95% CI upper bound and the seed-level 95% Student-t CI upper bound sit below `8.55 pp`:
  - **Confirmatory (seeds `0–9`):** 8-model mean **`+6.69 pp`**, item-bootstrap 95% CI **`[+6.21, +7.19]`**, seed-level 95% t-CI **`[+5.51, +7.88]`**, architecture-level 95% t-CI (`df = 7`) **`[+1.43, +11.96]`**.
  - **Hold-out (seeds `100–109`):** 8-model mean **`+6.57 pp`**, item-bootstrap 95% CI **`[+6.12, +7.07]`**, seed-level 95% t-CI **`[+5.66, +7.49]`**, architecture-level 95% t-CI (`df = 7`) **`[+1.26, +11.89]`**.
  - The independent 6-model subset excluding GPT-2 and Llama-2-7B gives virtually the same result (`+6.67 pp`, item CI `[+6.13, +7.24]`, seed t-CI `[+5.47, +7.86]` confirmatory; `+6.56 pp`, item CI `[+6.04, +7.13]`, seed t-CI `[+5.72, +7.40]` hold-out).
- **Per-model seed-t-CI labels (`M_authors - B0_rm_top1`):** **`6/8`** `h0_better_both_splits` (`gpt2`, `microsoft/phi-2`, `mistralai/Mistral-7B-v0.1`, `allenai/OLMo-2-1124-7B`, `Qwen/Qwen2.5-7B`, `google/gemma-2-9b`), **`2/8`** `h0_not_better_in_at_least_one_split` (`meta-llama/Llama-2-7b-hf` and `meta-llama/Meta-Llama-3-8B`, both `h0_not_better` on both splits), and **`0/8`** `inconclusive`.
- **Secondary reading (`M_authors - B0_rm_top2`, descriptive only):** `+5.01 pp` confirmatory / `+5.06 pp` hold-out (`69.6%` / `70.0%` of `H0 − B0` removed), with `5/8` `h0_better_both_splits` and `3/8` `h0_not_better_in_at_least_one_split` (Mistral-7B, Llama-2-7B, Llama-3-8B). The pre-registration assigns **no** label to this secondary contrast; applying the same rule function for convenience gives `largely_explained` (`descriptive_only` in `summary.json`).
- **No `falsified` label in this pre-registration:** As defined in `docs/PREREG_v4_pcbaseline.md`, the pre-registered rule here does not have or produce a `falsified` label (its labels are `largely_explained`, `survives`, `partially_explained`, and `inconclusive`). For the repository-wide scoped verdict on the paper's Table-2 headline comparison, see `docs/VERDICT.md`.

## What this does and does not show

- **How much of the observed `H0 − B0` gap disappears (paired denominator):** The paper's single-seed 8-model mean margin is `+17.1 pp` over its Table 2 "LEACE" arm, which is an identity map (`docs/V4_REAL_LEACE.md`). On our 10-seed splits, the observed paired `H0 − B0` 8-model mean is **`+16.49 pp`** confirmatory and **`+16.86 pp`** hold-out (`+16.5 / +16.9 pp`). Using the paired observed denominator `(arm − B0) / (H0 − B0)`:
  - Working pair-concept LEACE (`LEACE_pair_full`) lifts raw cosine by `+6.35 / +6.96 pp`, removing **`38.5%`** confirmatory / **`41.3%`** hold-out of the `H0 − B0` gap and leaving **`+10.15 / +9.90 pp`**.
  - Top-1 PC removal (`B0_rm_top1`) lifts raw cosine by `+9.80 / +10.29 pp`, removing **`59.4%`** confirmatory / **`61.0%`** hold-out of the `H0 − B0` gap and leaving **`+6.69 / +6.57 pp`** (`~40%` remaining).
  - Top-2 PC removal (`B0_rm_top2`, secondary) lifts raw cosine by `+11.48 / +11.80 pp`, removing **`69.6%`** confirmatory / **`70.0%`** hold-out of the `H0 − B0` gap and leaving **`+5.01 / +5.06 pp`**.
- **What still survives:** About `~40%` of the gap (**`+6.69 / +6.57 pp`**) remains on average, with both item-bootstrap and seed-level 95% CIs strictly excluding `0` on both splits (and the same holds on the 6-model independent subset). Per model, 20-D H⁰ beats `B0_rm_top1` with seed-level 95% CI strictly above `0` in **6 of 8 models on both splits**, retaining **`>10 pp`** margins on GPT-2 (`+16.31 / +15.47 pp`), Gemma-2-9B (`+11.93 / +14.35 pp`), and Qwen2.5-7B (`+10.47 / +10.18 pp`), alongside Phi-2 (`+8.91 / +6.98 pp`), OLMo-2-7B (`+4.29 / +4.07 pp`), and Mistral-7B (`+3.55 / +3.03 pp`).
- **Where H⁰ does not beat `B0_rm_top1`:** On `meta-llama/Llama-2-7b-hf`, H⁰ trails `B0_rm_top1` on both splits: `-2.75 pp` confirmatory (item CI `[-4.05, -1.41]`, seed t-CI `[-4.36, -1.14]`, `8/10` seeds `<= 0`) and `-2.23 pp` hold-out (item CI `[-3.52, -0.89]`, `7/10` seeds `<= 0`, while the seed-level 95% t-CI upper bound is `+0.0025 pp`, essentially touching `0` and rounded to `[-4.46, +0.00]` in the table above). On `meta-llama/Meta-Llama-3-8B`, the two arms are statistically indistinguishable (`+0.85 pp`, item CI `[-0.40, +2.06]`, seed t-CI `[-0.88, +2.58]` confirmatory; `+0.73 pp`, item CI `[-0.46, +1.96]`, seed t-CI `[-0.82, +2.28]` hold-out).
- **Two-direction removal (`B0_rm_top2`):** Projecting out the top 2 principal directions removes H⁰'s advantage on a third model, `mistralai/Mistral-7B-v0.1` (`-0.78 / -0.25 pp`), alongside Llama-2-7B (`-4.70 / -4.79 pp`) and Llama-3-8B (`-1.03 / -0.95 pp`), leaving **5 of 8** models where H⁰ beats `B0_rm_top2` on both splits (`8-model mean +5.01 / +5.06 pp`). Fitting PCs on `H_a` alone (`B0_rm_top1_Ha`, `B0_rm_top2_Ha`) yields nearly identical margins (`+6.71 / +6.69 pp` and `+4.43 / +4.72 pp`).
- **Role of raw-state anisotropy (and the OLMo-2 contrast):** In seven of the eight models (GPT-2, Phi-2, Mistral, Qwen, Gemma, Llama-2, Llama-3), the raw activations have a dominant direction (`PC1_Xp` variance share `0.49–0.99`, `|cos(PC1_Xp, mean_Xp)| = 0.92–1.00`), so projecting it out is a large edit (`Rel Δq rm_top1 = 0.89–1.00`) that substantially lifts raw cosine (`+4.27` to `+27.11 pp`). `allenai/OLMo-2-1124-7B` has no dominant direction (`PC1_Xp` variance share `~4.4%`, `|cos(PC1_Xp, mean_Xp)| = 0.04–0.06`, `Rel Δq rm_top1 = 0.10`), so the PC-removal baseline barely changes it (`+0.33 / +0.59 pp`), and H⁰'s margin on OLMo-2 (`+4.29 / +4.07 pp`) is **not** an anisotropy effect.

## Caveats from adversarial review

- **Architecture-level CI crosses the `8.55 pp` threshold:** With models as the sampling unit (`df = n_models - 1 = 7`), the 95% Student-t CI over the 8 per-model observed `H0 − B0_rm_top1` contrasts is **`[+1.43, +11.96]`** (confirmatory) and **`[+1.26, +11.89]`** (hold-out). Both intervals comfortably cross `T = 8.55 pp`, so treating architectures as the sampling unit, the `largely_explained` label is not supported by an inferential interval; the narrower seed-level t-CI (`df = 9`) licenses inference only for the unweighted mean of these 8 fixed models on CounterFact.
- **Seed-level and item-bootstrap CIs understate uncertainty:** The 10 seeds per split are resamples of 500-fact splits from the CounterFact benchmark (sharing the same ~40 relation templates/distribution). Furthermore, the item bootstrap resamples queries i.i.d. without clustering by test fact (150 test facts, ~2.9 queries/fact), conditions on the 10 realised seeds, and treats models as independent even though all 8 models share the exact same queries per seed.
- **Specific uncentred projection, not a generic "anisotropy fix":** `B0_rm_top1` was chosen after seeing the exploratory GPT-2 and Llama-2-7B controls (`docs/V4_CONTROLS.md`), where standard mean-centring (`B0_centered`) collapsed accuracy (`-15.20 / -15.01 pp` on GPT-2 and `-36.98 / -36.87 pp` on Llama-2-7B) and exact fit-row mean-direction removal (`B0_rm_mean_dir`) gave only `+2.25 / +3.74 pp` (GPT-2) and `+1.56 / +2.03 pp` (Llama-2-7B). Top-1 PC removal is therefore a specific uncentred projection, not a generic anisotropy fix, and GPT-2 and Llama-2-7B are not independent confirmation (the 6-model out-of-sample subset is reported alongside).
- **No matched-20D PC-removed baseline:** This protocol compares 20-D H⁰ against a full-dimension (`d − 1`) baseline, matching the arena of the paper's Table 2 headline. No matched-20D PC-removed baseline (e.g., PCs 2–21 after removing PC1) was run; H⁰'s matched-20D advantage over `PCA-20`, `LEACE-20D`, and `B3_20` (`+35` to `+55 pp`) is untouched.
- **Unmeasured subspace overlap:** Whether H⁰'s 20-D basis itself excludes or overlaps with PC1 was not measured.
- **Arbitrary threshold and scope boundaries:** The `T = 8.55 pp` cutoff (half of `17.1 pp`) is arbitrary, though fixed prior to running the six unseen models. Results cover a single layer (`floor(0.67 L)`) and hard same-relation CounterFact retrieval only.

## Pre-registration deviations

- **Secondary `rm_top2` label is descriptive only:** `docs/PREREG_v4_pcbaseline.md` assigns no decision label to secondary contrasts (`M_authors - B0_rm_top2` is descriptive only; per-model labels are defined for it, not an 8-model verdict). `scripts/aggregate_v4_pcbaseline.py` also records `secondary_verdict_rm_top2 = "largely_explained"` for convenience; both `summary.json` and the report explicitly mark it `descriptive_only: the pre-registration assigns no label to this contrast; the label is the same function applied for convenience`.
- **RNG-offset cross-protocol collision:** `docs/PREREG_v4_pcbaseline.md` stated that bootstrap RNG offsets are disjoint from earlier protocols. That statement is inaccurate: offset `211` on confirmatory seeds `0–9` (RNG seeds `1211–1220`) collides with RNG seeds used for some `v4_real_leace` hold-out contrasts (offsets `107`, `109`, `113`). Offsets remain internally disjoint within `v4_pcbaseline`; the cross-protocol collision is statistically harmless and the CI procedure is otherwise identical.
- **GPU string:** The pre-registration requests Modal `A10G`; per-seed JSONs and `job_summaries.jsonl` record `"NVIDIA A10"` (Modal's A10G fulfillment).
- **Per-container caps crossed on final seed:** `microsoft/phi-2` (`$0.2606 > $0.25`) and `google/gemma-2-9b` (`$0.7364 > $0.72`) crossed their per-container caps during their last seed because the budget check runs before each seed; total run cost (`$3.86`) remained well below the `$5.00` step cap.
- **Push timestamp source:** The pre-registration push timestamp (`2026-12-08T12:36:36Z`) is box-recorded rather than retrieved from the GitHub `/events` API, which had not listed branch pushes when checked.

## Canonical claim (see `docs/VERDICT.md`)

> The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).
