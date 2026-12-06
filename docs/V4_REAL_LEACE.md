# v4 results: Table 2 against a LEACE that erases

Pre-registration: `docs/PREREG_v4_real_leace.md` (commit `34e9b59`, before any run; amendment A1 `c8c73bf`, before any run; amendment A2 `101d489`, after one GPT-2 smoke seed, disclosed in full in the prereg). Per-seed JSONs: `runtime/v4_real_leace/{confirmatory,holdout}/`. Summary: `runtime/v4_real_leace/summary.json` (`scripts/aggregate_v4.py`). Tables: `scripts/report_v4.py`. Modal app `sheaf-v4-real-leace`, one A10G per model, 160 seed runs, 0 failures, every seed passed the erasure check.

## Verdict (pre-registered rule, applied by `scripts/aggregate_v4.py`)

Rule, quoted from the prereg:

> **FAILS** (the headline does not survive a real LEACE): on the confirmatory seeds, the 95% CI of Δ̄_real has upper bound < 17.1 **and** the point estimate ≤ 12.1; **and** the same two conditions hold on the hold-out seeds 100–109.

| Split | 8-model mean H⁰ 20D − real LEACE-full (pp, 95% CI) | CI upper < 17.1 | Point ≤ 12.1 |
| --- | --- | --- | --- |
| Confirmatory (seeds 0–9) | **10.16 [9.66, 10.67]** | yes | yes |
| Hold-out (seeds 100–109) | **9.91 [9.41, 10.39]** | yes | yes |

**Verdict: `fails`.** The paper's mean +17.1 pp is not reproduced once the LEACE arm actually erases: the gap is about 10 pp, and its CI excludes 17.1 by more than 6 pp on both seed sets.

Against the paper's own (identity) LEACE arm, the same runs give 16.48 [15.98, 17.02] (confirmatory) and 16.87 [16.35, 17.40] (hold-out), so the paper's number reproduces with its arm. The drop comes from the eraser, not from a reproduction gap. A real LEACE raises full-state accuracy by 6.35 [5.95, 6.75] pp (confirmatory) and 6.96 [6.55, 7.35] pp (hold-out) on average, up to +18 to +19 pp on GPT-2 and +11 to +12 pp on Llama-2-7B.

## What this does and does not show

- What fails is the **size** of the headline (+17.1 pp). H⁰ 20D still beats the real LEACE-full on all 8 models on both seed sets (every CI lower bound > 0; the smallest is Llama-2-7B hold-out, 1.49 [0.12, 2.82]).
- The verdict rests on the pre-registered primary concept: the authors' `fit_pair_eraser` construction (pair members vs the first expression of a random fact). The two descriptive sensitivity concepts erase less useful directions and give larger gaps: canonical-vs-other 14.46 [13.95, 14.98] / 14.33 [13.82, 14.84], relation one-hot 16.11 [15.58, 16.63] / 16.34 [15.82, 16.85]. Under the same rule those would not count as fails. They are reported, and they cannot change the verdict.
- Paper Δ for Gemma-2-9B, Llama-2-7B and Llama-3-8B assumes the paper's LEACE-full equals its Full column (as in v3b). That affects only the per-model "Paper Δ" column, not the rule, which uses the stated mean 17.1.
- Parity: M_authors and B0 match the stored v2/v3/v3b per-seed files item for item on Phi-2, Mistral, OLMo, both Llamas and most Gemma/GPT-2 seeds. The rest differ by at most 5 items (Qwen), consistent with fp16 GPU nondeterminism across containers.

## Results (accuracy %, paired differences in pp with 95% CIs)

### Confirmatory seeds

| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 86.37 | 44.04 | 44.04 | 62.06 | 24.34 [22.72, 25.94] | 42.2 | 42.33 [40.70, 43.93] | 18.02 [16.41, 19.67] |
| microsoft/phi-2 | 84.26 | 69.72 | 69.72 | 69.04 | 15.24 [13.79, 16.70] | 18.0 | 14.50 [13.06, 15.93] | -0.69 [-1.83, 0.42] |
| mistralai/Mistral-7B-v0.1 | 86.26 | 78.44 | 78.44 | 81.67 | 4.60 [3.28, 5.93] | 9.4 | 7.80 [6.43, 9.19] | 3.24 [2.31, 4.18] |
| allenai/OLMo-2-1124-7B | 86.47 | 81.85 | 81.85 | 82.63 | 3.83 [2.55, 5.12] | 1.5 | 4.58 [3.29, 5.83] | 0.78 [0.46, 1.11] |
| Qwen/Qwen2.5-7B | 66.49 | 50.94 | 50.94 | 53.67 | 12.84 [11.34, 14.27] | 14.7 | 15.57 [14.05, 17.13] | 2.74 [1.58, 3.88] |
| google/gemma-2-9b | 77.45 | 55.42 | 55.42 | 64.50 | 12.97 [11.44, 14.57] | 23.5 | 22.03 [20.45, 23.59] | 9.08 [7.88, 10.25] |
| meta-llama/Llama-2-7b-hf | 82.15 | 69.34 | 69.34 | 80.10 | 2.05 [0.65, 3.47] | 12.2 | 12.79 [11.26, 14.31] | 10.78 [9.47, 12.10] |
| meta-llama/Meta-Llama-3-8B | 86.28 | 74.03 | 74.03 | 80.89 | 5.38 [4.00, 6.71] | 15.3 | 12.24 [10.83, 13.68] | 6.87 [5.68, 8.06] |
| **8-model mean** | | | | | **10.16 [9.66, 10.67]** | 17.1 | 16.48 [15.98, 17.02] | |

Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:

| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 37.84 | 48.54 [46.84, 50.16] | 48.85 | 37.54 [35.96, 39.16] | 43.67 | 42.69 [41.12, 44.29] |
| microsoft/phi-2 | 39.60 | 44.65 [43.06, 46.30] | 69.39 | 14.87 [13.35, 16.26] | 70.96 | 13.30 [11.83, 14.78] |
| mistralai/Mistral-7B-v0.1 | 42.53 | 43.71 [42.16, 45.38] | 79.69 | 6.59 [5.21, 7.95] | 78.94 | 7.33 [5.99, 8.72] |
| allenai/OLMo-2-1124-7B | 42.89 | 43.55 [41.86, 45.17] | 82.50 | 3.97 [2.69, 5.27] | 82.19 | 4.29 [3.04, 5.55] |
| Qwen/Qwen2.5-7B | 37.20 | 29.28 [27.62, 30.92] | 52.45 | 14.04 [12.49, 15.57] | 50.90 | 15.56 [14.10, 17.06] |
| google/gemma-2-9b | 36.54 | 40.87 [39.21, 42.57] | 58.25 | 19.24 [17.61, 20.90] | 55.92 | 21.55 [19.94, 23.16] |
| meta-llama/Llama-2-7b-hf | 37.24 | 44.88 [43.19, 46.57] | 72.58 | 9.58 [8.10, 11.08] | 69.59 | 12.56 [11.03, 14.08] |
| meta-llama/Meta-Llama-3-8B | 37.71 | 48.57 [46.93, 50.22] | 76.41 | 9.87 [8.46, 11.29] | 74.74 | 11.56 [10.17, 12.96] |

Erasure check (primary eraser, on the fit rows; valid seeds / run):

| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after | Probe train acc before → after | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 10/10 | 1.9e-09 | 0.0e+00 | 0.843 → 0.500 | 0.269 | 6/10 (max item diff 1) |
| microsoft/phi-2 | 10/10 | 8.0e-10 | 0.0e+00 | 0.844 → 0.500 | 0.241 | 10/10 (max item diff 0) |
| mistralai/Mistral-7B-v0.1 | 10/10 | 2.7e-09 | 0.0e+00 | 0.845 → 0.500 | 0.210 | 10/10 (max item diff 0) |
| allenai/OLMo-2-1124-7B | 10/10 | 7.8e-10 | 0.0e+00 | 0.844 → 0.500 | 0.061 | 10/10 (max item diff 0) |
| Qwen/Qwen2.5-7B | 10/10 | 1.2e-09 | 0.0e+00 | 0.847 → 0.500 | 0.329 | 3/10 (max item diff 5) |
| google/gemma-2-9b | 10/10 | 8.0e-10 | 0.0e+00 | 0.846 → 0.500 | 0.136 | 10/10 (max item diff 0) |
| meta-llama/Llama-2-7b-hf | 10/10 | 8.8e-10 | 0.0e+00 | 0.844 → 0.500 | 0.322 | 10/10 (max item diff 0) |
| meta-llama/Meta-Llama-3-8B | 10/10 | 1.0e-09 | 0.0e+00 | 0.846 → 0.500 | 0.268 | 10/10 (max item diff 0) |

### Holdout seeds

| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 86.81 | 44.22 | 44.22 | 63.24 | 23.58 [22.04, 25.15] | 42.2 | 42.61 [41.07, 44.13] | 19.00 [17.46, 20.60] |
| microsoft/phi-2 | 84.61 | 70.56 | 70.56 | 71.14 | 13.50 [12.06, 14.96] | 18.0 | 14.05 [12.56, 15.53] | 0.60 [-0.51, 1.73] |
| mistralai/Mistral-7B-v0.1 | 86.73 | 78.94 | 78.94 | 82.07 | 4.66 [3.40, 5.91] | 9.4 | 7.79 [6.48, 9.17] | 3.12 [2.23, 4.04] |
| allenai/OLMo-2-1124-7B | 87.81 | 83.14 | 83.14 | 83.97 | 3.87 [2.66, 5.10] | 1.5 | 4.67 [3.45, 5.95] | 0.82 [0.49, 1.17] |
| Qwen/Qwen2.5-7B | 67.94 | 52.44 | 52.44 | 55.47 | 12.47 [10.99, 13.93] | 14.7 | 15.53 [14.02, 17.08] | 3.03 [1.97, 4.08] |
| google/gemma-2-9b | 78.67 | 54.15 | 54.15 | 63.70 | 14.99 [13.49, 16.49] | 23.5 | 24.50 [22.93, 26.08] | 9.56 [8.41, 10.67] |
| meta-llama/Llama-2-7b-hf | 82.46 | 68.76 | 68.76 | 80.99 | 1.49 [0.12, 2.82] | 12.2 | 13.70 [12.16, 15.20] | 12.24 [10.94, 13.55] |
| meta-llama/Meta-Llama-3-8B | 86.78 | 74.71 | 74.71 | 82.07 | 4.73 [3.41, 6.04] | 15.3 | 12.09 [10.71, 13.51] | 7.35 [6.17, 8.57] |
| **8-model mean** | | | | | **9.91 [9.41, 10.39]** | 17.1 | 16.87 [16.35, 17.40] | |

Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:

| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 38.32 | 48.51 [46.82, 50.11] | 50.70 | 36.11 [34.53, 37.69] | 45.03 | 41.80 [40.20, 43.39] |
| microsoft/phi-2 | 41.25 | 43.36 [41.75, 44.97] | 71.17 | 13.43 [11.94, 14.88] | 71.95 | 12.67 [11.16, 14.16] |
| mistralai/Mistral-7B-v0.1 | 43.28 | 43.45 [41.81, 45.15] | 79.89 | 6.83 [5.47, 8.20] | 79.48 | 7.25 [5.89, 8.58] |
| allenai/OLMo-2-1124-7B | 44.12 | 43.66 [42.06, 45.26] | 83.62 | 4.18 [2.90, 5.49] | 84.65 | 3.17 [1.91, 4.40] |
| Qwen/Qwen2.5-7B | 39.44 | 28.51 [26.90, 30.14] | 53.73 | 14.20 [12.72, 15.71] | 51.19 | 16.76 [15.28, 18.29] |
| google/gemma-2-9b | 36.91 | 41.78 [40.12, 43.53] | 57.43 | 21.22 [19.61, 22.83] | 55.11 | 23.59 [22.06, 25.17] |
| meta-llama/Llama-2-7b-hf | 37.98 | 44.49 [42.80, 46.12] | 73.69 | 8.75 [7.31, 10.23] | 68.85 | 13.63 [12.18, 15.11] |
| meta-llama/Meta-Llama-3-8B | 39.08 | 47.69 [46.07, 49.34] | 76.86 | 9.93 [8.55, 11.32] | 74.99 | 11.81 [10.42, 13.17] |

Erasure check (primary eraser, on the fit rows; valid seeds / run):

| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after | Probe train acc before → after | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 10/10 | 2.2e-09 | 0.0e+00 | 0.841 → 0.500 | 0.265 | 5/10 (max item diff 1) |
| microsoft/phi-2 | 10/10 | 1.1e-09 | 0.0e+00 | 0.842 → 0.500 | 0.253 | 10/10 (max item diff 0) |
| mistralai/Mistral-7B-v0.1 | 10/10 | 2.6e-09 | 0.0e+00 | 0.844 → 0.500 | 0.217 | 10/10 (max item diff 0) |
| allenai/OLMo-2-1124-7B | 10/10 | 8.1e-10 | 0.0e+00 | 0.842 → 0.500 | 0.062 | 10/10 (max item diff 0) |
| Qwen/Qwen2.5-7B | 10/10 | 1.2e-09 | 0.0e+00 | 0.845 → 0.500 | 0.336 | 1/10 (max item diff 2) |
| google/gemma-2-9b | 10/10 | 2.0e-09 | 0.0e+00 | 0.843 → 0.500 | 0.137 | 6/10 (max item diff 1) |
| meta-llama/Llama-2-7b-hf | 10/10 | 1.5e-09 | 0.0e+00 | 0.842 → 0.500 | 0.325 | 10/10 (max item diff 0) |
| meta-llama/Meta-Llama-3-8B | 10/10 | 1.0e-09 | 0.0e+00 | 0.844 → 0.500 | 0.275 | 10/10 (max item diff 0) |

