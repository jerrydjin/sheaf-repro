# v4 results: Table 2 against a LEACE that erases

Pre-registration: `docs/PREREG_v4_real_leace.md` (commits `34e9b59`, A1 `c8c73bf`, A2 `101d489`; see *What the prereg timeline does and does not show* below; amendment A3 records the post-results reporting fix in `scripts/aggregate_v4.py`). Per-seed JSONs: `runtime/v4_real_leace/{confirmatory,holdout}/`. Summary: `runtime/v4_real_leace/summary.json` (`scripts/aggregate_v4.py`). Tables: `scripts/report_v4.py`. Modal app `sheaf-v4-real-leace`, one A10G per model, 160 seed runs, 0 failures, every seed passed the fit-row erasure check.

## Pre-registered rule outcome (applied mechanically by `scripts/aggregate_v4.py`)

Rule, quoted from the prereg:

> **FAILS** (the headline does not survive a real LEACE): on the confirmatory seeds, the 95% CI of Δ̄_real has upper bound < 17.1 **and** the point estimate ≤ 12.1; **and** the same two conditions hold on the hold-out seeds 100–109.

| Split | Observed 8-model mean H⁰ 20D − real LEACE-full (pp) | Item-bootstrap 95% CI | Seed-level 95% t-CI (df = 9) | CI upper < 17.1 | Point ≤ 12.1 |
| --- | --- | --- | --- | --- | --- |
| Confirmatory (seeds 0–9) | **10.15** | **[9.66, 10.67]** | [9.22, 11.07] | yes | yes |
| Hold-out (seeds 100–109) | **9.90** | **[9.41, 10.39]** | [8.85, 10.95] | yes | yes |

**Mechanical pre-registered rule label (primary concept): `fails`.** That label is the mechanical output of the pre-registered rule above on the primary concept; it is not an unqualified falsification of the sheaf method. For the repository-wide scoped verdict (`falsified`, scoped strictly to the paper's Table-2 headline comparison) and canonical wording, see `docs/VERDICT.md`:

> The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).

Specifically for the v4 working-LEACE runs here (`fit_pair_eraser`), the pre-registered 8-model gap is **10.15 pp** (item-bootstrap 95% CI `[9.66, 10.67]`, seed-level t-CI `[9.22, 11.07]`) on confirmatory seeds and **9.90 pp** (item-bootstrap 95% CI `[9.41, 10.39]`, seed-level t-CI `[8.85, 10.95]`) on hold-out seeds, removing `38.5%` / `41.3%` of the observed `H⁰ − B0` gap and excluding `17.1` on both seed sets. H⁰ 20D still beats that LEACE on all 8 models on average, and canonical-vs-other (`14.45 / 14.34 pp`) and relation (`16.10 / 16.32 pp`) concepts give larger gaps that the same rule would label **SUPPORTED**.

Against the paper's own (identity) LEACE arm, the same runs give **16.49** `[15.98, 17.02]` (seed t-CI `[15.29, 17.70]`) on confirmatory seeds and **16.86** `[16.35, 17.40]` (seed t-CI `[15.39, 18.34]`) on hold-out seeds, so the paper's number reproduces with its arm. The drop comes from the eraser, not from a reproduction gap. A real pair-concept LEACE raises full-state accuracy by **6.35** `[5.95, 6.75]` pp (confirmatory) and **6.96** `[6.55, 7.35]` pp (hold-out) on average, up to +18.02 / +19.02 pp on GPT-2 and +10.76 / +12.23 pp on Llama-2-7B.

## What this does and does not show

- What triggers the mechanical `fails` label is the **size** of the +17.1 pp margin against the primary concept. H⁰ 20D still beats the real LEACE-full on all 8 models on average across both seed sets, and every per-model item-bootstrap 95% CI lower bound is > 0 (the smallest is Llama-2-7B hold-out, `1.48 [0.12, 2.82]`). However, item-bootstrap intervals condition on the 10 realised seeds and do not capture seed-to-seed variance: the seed-level 95% Student-t interval for Llama-2-7B hold-out is `[-0.76, 3.71]`, and **5 of 10 seeds** have `H⁰ − real LEACE ≤ 0` (2 of 10 on confirmatory, where the seed t-CI is `[0.49, 3.61]`). The per-model claim "H⁰ beats real LEACE" is therefore not established for Llama-2-7B hold-out across seeds.
- The `fails` label is specific to the pre-registered primary concept: the authors' Table 6 `fit_pair_eraser` construction (pair members vs expression 0 of a random fact). The two descriptive sensitivity concepts give larger 8-model gaps: canonical-vs-other **14.45** `[13.95, 14.98]` (seed t-CI `[12.93, 15.98]`) confirmatory and **14.34** `[13.82, 14.84]` (seed t-CI `[12.84, 15.84]`) hold-out; relation one-hot **16.10** `[15.58, 16.63]` (seed t-CI `[14.89, 17.31]`) confirmatory and **16.32** `[15.82, 16.85]` (seed t-CI `[14.71, 17.93]`) hold-out. Under the same pre-registered mechanical rule (`sensitivity_verdicts` in `summary.json`), **both would be labelled SUPPORTED** (item-bootstrap CI lower bounds ≥ 12.1 on both splits: 13.95 / 13.82 for canonical and 15.58 / 15.82 for relation). They are reported as descriptive sensitivity arms and do not change the pre-registered primary rule label.
- Paper Δ: `docs/PREREG_v3b_gated.md` originally noted an assumption that the paper's LEACE-full equals its Full column for Gemma-2-9B, Llama-2-7B and Llama-3-8B because a separate LEACE-full column had not been supplied to that run. The paper's own Table 2 lists LEACE-full equal to Full on all 8 models (whose mean Δ is 17.1 pp), so no assumption is needed any more.
- **Erasure check:** the fit-row probe accuracy dropping from ~0.84 to 0.500 (and `probe loss − constant = 0.0`) is **not** independent evidence of erasure. For an L2-regularised logistic probe, the gradient at `w = 0` is proportional to the cross-covariance `Cov(X, z)`, so once the class-mean gap is ~0 on the fit rows, `w = 0` is the global optimum and the probe returns the constant predictor (0.500 is simply the constant predictor's accuracy on a balanced binary split). The probe columns are kept below as **diagnostic, implied by the class-mean-gap check**. The actual evidence that the eraser erases is the class-mean gap after erasure (≤ 2.7e-9 across all 160 runs, vs < 1e-3 threshold) together with the unit tests in `tests/test_real_leace.py` (which include an out-of-sample probe test on synthetic data). No out-of-sample (held-out rows) erasure check is included in these 160 model runs.
- Parity: `M_authors` and `B0` match the stored v2/v3/v3b per-seed files item for item on Phi-2, Mistral, OLMo, both Llamas and most Gemma/GPT-2 seeds. The rest differ by at most 5 items (Qwen), consistent with fp16 GPU nondeterminism across containers.
- **Explanatory controls (`docs/V4_CONTROLS.md`, pre-registered in `docs/PREREG_v4_controls.md`):** On GPT-2 and Llama-2-7B (5 confirmatory + 5 hold-out seeds each), a label-free removal of the top-1 principal direction of the mean-centred fit rows (`B0_rm_top1`, `|cos(PC1, mean dir)| = 0.9837–0.9838` on GPT-2 and `0.9975` on Llama-2-7B) lifts raw cosine *more* than `LEACE_pair_full` (`+7.69 / +6.53` pp above `LEACE_pair_full` on GPT-2, `+5.08 / +3.34` pp on Llama-2-7B; `R1: not_concept_specific`), while removing the affine origin shift (`LEACE_pair_noaffine`) drops accuracy by `-13.86 / -11.90` pp on GPT-2 and `-13.81 / -19.05` pp on Llama-2-7B (`R3: origin_shift_drives_lift`), and orthogonal removal (`LEACE_pair_orth`) sits `+6.96 / +6.98` pp and `+2.52 / +2.34` pp above oblique LEACE. On the authors' Table-6 templated setting, GPT-2 reproduces `LEACE_preserved ≈ Full` (`85.00%` vs `85.33%`, `-0.33` pp; paper `85.0%` vs `85.3%`), showing the large CounterFact lift (`+17.51 / +19.52` pp) is specific to the CounterFact distribution. On held-out CounterFact rows, all three erasers cut the class-mean gap below 20% of its pre-erasure value (`3.5%–17.5%`), though held-out 5-fold CV AUC remains `0.584–0.819`. These controls do not change the v4 label; they suggest that much of the H⁰-minus-LEACE gap reflects how weak raw full-state cosine is along one dominant direction (two models, 5 seeds per split).
- **PC-removal baseline (`docs/V4_PCBASELINE.md`, pre-registered in `docs/PREREG_v4_pcbaseline.md`):** On all eight Table 2 models (10 confirmatory + 10 hold-out seeds each; GPT-2 and Llama-2-7B are not independent confirmation), a label-free baseline that projects the top principal direction out of raw cosine (`B0_rm_top1`) removes `59.4%` confirmatory / `61.0%` hold-out (about `60%`) of the observed `H⁰ − B0` gap (`+16.49 / +16.86 pp`), leaving an 8-model mean margin of `+6.69 pp` (seed t-CI `[+5.51, +7.88]`, item CI `[+6.21, +7.19]`) confirmatory and `+6.57 pp` (seed t-CI `[+5.66, +7.49]`, item CI `[+6.12, +7.07]`) hold-out (independent 6-model mean `+6.67 / +6.56 pp`). The mechanical pre-registered label at threshold `T = 8.55 pp` is `largely_explained`, though `~40%` (`+6.6–6.7 pp`) remains on average, 20-D H⁰ still beats `B0_rm_top1` on 6 of 8 models (retaining `>10 pp` on GPT-2, Gemma-2-9B, and Qwen2.5-7B), loses on Llama-2-7B (`-2.75 / -2.23 pp`), and ties Llama-3-8B (`+0.85 / +0.73 pp`), and the architecture-level 95% Student-t CI (`df = 7`) is `[+1.43, +11.96]` confirmatory / `[+1.26, +11.89]` hold-out (crossing `8.55 pp`). This is a 20-D vs full-dimension comparison and does not change the v4 working-LEACE label; see `docs/VERDICT.md` for the canonical wording.

## What the prereg timeline does and does not show

Factually, the timestamps across `git log`, `runtime/v4_real_leace/logs/gpt2.log`, `runtime/v4_real_leace/smoke_float32/smoke.log`, and the GitHub API for `jerrydjin/sheaf-repro` on `2026-12-06` are:

- `13:22:04Z` — local git commit `34e9b59` (v4 preregistration).
- `13:25:40Z` — local git commit `c8c73bf` (amendment A1: fit-row probe log-loss check, Modal runner, aggregator).
- `13:26:04Z`–`13:26:22Z` — GPT-2 confirmatory seed 0 float32 smoke run on Modal (`smoke_float32/smoke.log`): failed the validity check (`gap_after=4.35e-4`, `probe_loss=0.6590/0.6931`).
- `13:27:03Z`–`13:27:20Z` — GPT-2 confirmatory seed 0 float64 rerun on Modal (`gpt2.log`): passed (`gap_after=6.87e-10`, `probe_loss=0.6931/0.6931`).
- `13:27:51Z` — full 160-seed run launched on Modal (`gpt2.log`, `microsoft_phi-2.log`, `mistralai_Mistral-7B-v0.1.log` start at `13:27:51Z`; Qwen, OLMo, Gemma, Llama-2 start at `13:27:52Z`; Llama-3-8B starts at `13:28:07Z`).
- `13:28:10Z` — GPT-2 confirmatory seed 1 finished and logged (`gpt2.log`).
- `13:28:13Z` — local git commit `101d489` (amendment A2: float64 fit dtype).
- `13:28:15Z` — GitHub `/events` API (`gh api repos/jerrydjin/sheaf-repro/events`) records its first `PushEvent` on `refs/heads/cursor/v4-real-leace` (`before: c8c73bf`, `head: 101d489`), 24 s after the full run launched and 5 s after GPT-2 seed 1 logged (the earlier `CreateEvent` at `13:22:06Z` in `/events` carries no commit SHA; GitHub's `/activity` API separately records `branch_creation` at `34e9b59` at `13:22:05Z`, a push of `c8c73bf` at `13:25:41Z`, and a push of `101d489` at `13:28:14Z`).

What this does and does not establish:

- The `/events` `PushEvent` stream alone does not show the prereg preceded any activation run, commit dates are the authors' own, container log timestamps are the authors' own, and amendment A2 (`101d489`) was indisputably committed and pushed *after* the smoke run, the float64 rerun, the launch of the full 160-seed run, and GPT-2 seed 1.
- 158 of the 160 seed runs (GPT-2 seeds 2–9 and 100–109, plus all 20 seeds of the other 7 models, including all 80 hold-out seeds) finished after `13:28:15Z`.
- The prereg's own stated prior in `34e9b59` was **SUPPORTED** ("We therefore expect `LEACE_pair_full ≈ B0` and the verdict SUPPORTED").
- The sensitivity concepts (`LEACE_canon_full`, `LEACE_rel_full`, `LEACE_pair_20`) were already specified in `34e9b59` before the smoke run.
- The A2 float64 change lowered GPT-2 seed-0 `LEACE_pair_full` accuracy from `69.52%` to `66.97%`, increasing the H⁰ − real LEACE gap from `19.86` to `22.40` pp — i.e., it moved *against* a `fails` verdict — and only affects GPT-2 and Phi-2 because the six 7B–9B models (hidden size ≥ 3584) already fell back to float64 under torch 2.5.1 CPU `linalg.eigh` (`harness/v3_run.py::fit_paper_leace`).
- The 160 stored v4 per-seed JSONs record `train_test_fact_overlap = 0` and `fit_eval_prompt_text_overlap = 0`, but do not contain the `fit_eval_row_hash_overlap` audit field that v2/v3 recorded (restored in `harness/v4_run.py` for future runs).

## Results (accuracy %, observed paired differences in pp with 95% CIs)

### Confirmatory seeds

| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE (item CI) | H⁰ − real LEACE seed t-CI (≤0 seeds) | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 86.37 | 44.04 | 44.04 | 62.06 | 24.31 [22.72, 25.94] | [22.23, 26.38] (0/10) | 42.2 | 42.33 [40.70, 43.93] | 18.02 [16.41, 19.67] |
| microsoft/phi-2 | 84.26 | 69.72 | 69.72 | 69.04 | 15.22 [13.79, 16.70] | [12.87, 17.56] (0/10) | 18.0 | 14.54 [13.06, 15.93] | -0.68 [-1.83, 0.42] |
| mistralai/Mistral-7B-v0.1 | 86.26 | 78.44 | 78.44 | 81.67 | 4.58 [3.28, 5.93] | [3.28, 5.89] (0/10) | 9.4 | 7.82 [6.43, 9.19] | 3.24 [2.31, 4.18] |
| allenai/OLMo-2-1124-7B | 86.47 | 81.85 | 81.85 | 82.63 | 3.84 [2.55, 5.12] | [1.94, 5.73] (0/10) | 1.5 | 4.61 [3.29, 5.83] | 0.78 [0.46, 1.11] |
| Qwen/Qwen2.5-7B | 66.49 | 50.94 | 50.94 | 53.67 | 12.82 [11.34, 14.27] | [11.14, 14.49] (0/10) | 14.7 | 15.55 [14.05, 17.13] | 2.73 [1.58, 3.88] |
| google/gemma-2-9b | 77.45 | 55.42 | 55.42 | 64.50 | 12.96 [11.44, 14.57] | [10.53, 15.38] (0/10) | 23.5 | 22.03 [20.45, 23.59] | 9.08 [7.88, 10.25] |
| meta-llama/Llama-2-7b-hf | 82.15 | 69.34 | 69.34 | 80.10 | 2.05 [0.65, 3.47] | [0.49, 3.61] (2/10) | 12.2 | 12.81 [11.26, 14.31] | 10.76 [9.47, 12.10] |
| meta-llama/Meta-Llama-3-8B | 86.28 | 74.03 | 74.03 | 80.89 | 5.39 [4.00, 6.71] | [3.69, 7.09] (0/10) | 15.3 | 12.25 [10.83, 13.68] | 6.86 [5.68, 8.06] |
| **8-model mean** | | | | | **10.15 [9.66, 10.67]** | **[9.22, 11.07]** | 17.1 | 16.49 [15.98, 17.02] | 6.35 [5.95, 6.75] |

Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:

| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 37.84 | 48.53 [46.84, 50.16] | 48.85 | 37.52 [35.96, 39.16] | 43.67 | 42.70 [41.12, 44.29] |
| microsoft/phi-2 | 39.60 | 44.66 [43.06, 46.30] | 69.39 | 14.87 [13.35, 16.26] | 70.96 | 13.30 [11.83, 14.78] |
| mistralai/Mistral-7B-v0.1 | 42.53 | 43.73 [42.16, 45.38] | 79.69 | 6.57 [5.21, 7.95] | 78.94 | 7.32 [5.99, 8.72] |
| allenai/OLMo-2-1124-7B | 42.89 | 43.57 [41.86, 45.17] | 82.50 | 3.97 [2.69, 5.27] | 82.19 | 4.27 [3.04, 5.55] |
| Qwen/Qwen2.5-7B | 37.20 | 29.29 [27.62, 30.92] | 52.45 | 14.04 [12.49, 15.57] | 50.90 | 15.59 [14.10, 17.06] |
| google/gemma-2-9b | 36.54 | 40.92 [39.21, 42.57] | 58.25 | 19.21 [17.61, 20.90] | 55.92 | 21.53 [19.94, 23.16] |
| meta-llama/Llama-2-7b-hf | 37.24 | 44.91 [43.19, 46.57] | 72.58 | 9.57 [8.10, 11.08] | 69.59 | 12.56 [11.03, 14.08] |
| meta-llama/Meta-Llama-3-8B | 37.71 | 48.57 [46.93, 50.22] | 76.41 | 9.87 [8.46, 11.29] | 74.74 | 11.54 [10.17, 12.96] |
| **8-model mean** | | 43.02 [42.43, 43.60] | | 14.45 [13.95, 14.98] | | 16.10 [15.58, 16.63] |

Erasure check (primary eraser, on the fit rows; valid seeds / run):

| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after (diagnostic, implied by gap check) | Probe train acc before → after (diagnostic) | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |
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

| Model | H⁰ 20D (M_authors) | Full (B0) | Paper LEACE-full (identity) | Real LEACE-full | H⁰ − real LEACE (item CI) | H⁰ − real LEACE seed t-CI (≤0 seeds) | Paper Δ | H⁰ − paper LEACE | Real LEACE − Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 86.81 | 44.22 | 44.22 | 63.24 | 23.57 [22.04, 25.15] | [21.19, 25.95] (0/10) | 42.2 | 42.59 [41.07, 44.13] | 19.02 [17.46, 20.60] |
| microsoft/phi-2 | 84.61 | 70.56 | 70.56 | 71.14 | 13.47 [12.06, 14.96] | [11.48, 15.46] (0/10) | 18.0 | 14.05 [12.56, 15.53] | 0.58 [-0.51, 1.73] |
| mistralai/Mistral-7B-v0.1 | 86.73 | 78.94 | 78.94 | 82.07 | 4.66 [3.40, 5.91] | [3.51, 5.82] (0/10) | 9.4 | 7.79 [6.48, 9.17] | 3.13 [2.23, 4.04] |
| allenai/OLMo-2-1124-7B | 87.81 | 83.14 | 83.14 | 83.97 | 3.84 [2.66, 5.10] | [2.21, 5.47] (0/10) | 1.5 | 4.66 [3.45, 5.95] | 0.82 [0.49, 1.17] |
| Qwen/Qwen2.5-7B | 67.94 | 52.44 | 52.44 | 55.47 | 12.47 [10.99, 13.93] | [10.43, 14.52] (0/10) | 14.7 | 15.51 [14.02, 17.08] | 3.03 [1.97, 4.08] |
| google/gemma-2-9b | 78.67 | 54.15 | 54.15 | 63.70 | 14.97 [13.49, 16.49] | [12.83, 17.11] (0/10) | 23.5 | 24.52 [22.93, 26.08] | 9.55 [8.41, 10.67] |
| meta-llama/Llama-2-7b-hf | 82.46 | 68.76 | 68.76 | 80.99 | 1.48 [0.12, 2.82] | [-0.76, 3.71] (5/10) | 12.2 | 13.71 [12.16, 15.20] | 12.23 [10.94, 13.55] |
| meta-llama/Meta-Llama-3-8B | 86.78 | 74.71 | 74.71 | 82.07 | 4.71 [3.41, 6.04] | [3.14, 6.27] (0/10) | 15.3 | 12.06 [10.71, 13.51] | 7.36 [6.17, 8.57] |
| **8-model mean** | | | | | **9.90 [9.41, 10.39]** | **[8.85, 10.95]** | 17.1 | 16.86 [16.35, 17.40] | 6.96 [6.55, 7.35] |

Sensitivity arms (descriptive, not in the rule), H⁰ − arm in pp:

| Model | Real LEACE-20 acc | H⁰ − real LEACE-20 | Canonical-concept LEACE acc | H⁰ − canonical | Relation-concept LEACE acc | H⁰ − relation |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 38.32 | 48.49 [46.82, 50.11] | 50.70 | 36.11 [34.53, 37.69] | 45.03 | 41.78 [40.20, 43.39] |
| microsoft/phi-2 | 41.25 | 43.36 [41.75, 44.97] | 71.17 | 13.44 [11.94, 14.88] | 71.95 | 12.66 [11.16, 14.16] |
| mistralai/Mistral-7B-v0.1 | 43.28 | 43.45 [41.81, 45.15] | 79.89 | 6.84 [5.47, 8.20] | 79.48 | 7.25 [5.89, 8.58] |
| allenai/OLMo-2-1124-7B | 44.12 | 43.68 [42.06, 45.26] | 83.62 | 4.19 [2.90, 5.49] | 84.65 | 3.16 [1.91, 4.40] |
| Qwen/Qwen2.5-7B | 39.44 | 28.50 [26.90, 30.14] | 53.73 | 14.21 [12.72, 15.71] | 51.19 | 16.75 [15.28, 18.29] |
| google/gemma-2-9b | 36.91 | 41.77 [40.12, 43.53] | 57.43 | 21.25 [19.61, 22.83] | 55.11 | 23.57 [22.06, 25.17] |
| meta-llama/Llama-2-7b-hf | 37.98 | 44.49 [42.80, 46.12] | 73.69 | 8.77 [7.31, 10.23] | 68.85 | 13.61 [12.18, 15.11] |
| meta-llama/Meta-Llama-3-8B | 39.08 | 47.70 [46.07, 49.34] | 76.86 | 9.92 [8.55, 11.32] | 74.99 | 11.79 [10.42, 13.17] |
| **8-model mean** | | 42.68 [42.11, 43.23] | | 14.34 [13.82, 14.84] | | 16.32 [15.82, 16.85] |

Erasure check (primary eraser, on the fit rows; valid seeds / run):

| Model | Valid seeds | Max class-mean gap after | Min (probe loss − constant) after (diagnostic, implied by gap check) | Probe train acc before → after (diagnostic) | Query change ‖x−e(x)‖/‖x‖ | Parity with stored v2/v3 (seeds exact / compared) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 10/10 | 2.2e-09 | 0.0e+00 | 0.841 → 0.500 | 0.265 | 5/10 (max item diff 1) |
| microsoft/phi-2 | 10/10 | 1.1e-09 | 0.0e+00 | 0.842 → 0.500 | 0.253 | 10/10 (max item diff 0) |
| mistralai/Mistral-7B-v0.1 | 10/10 | 2.6e-09 | 0.0e+00 | 0.844 → 0.500 | 0.217 | 10/10 (max item diff 0) |
| allenai/OLMo-2-1124-7B | 10/10 | 8.1e-10 | 0.0e+00 | 0.842 → 0.500 | 0.062 | 10/10 (max item diff 0) |
| Qwen/Qwen2.5-7B | 10/10 | 1.2e-09 | 0.0e+00 | 0.845 → 0.500 | 0.336 | 1/10 (max item diff 2) |
| google/gemma-2-9b | 10/10 | 2.0e-09 | 0.0e+00 | 0.843 → 0.500 | 0.137 | 6/10 (max item diff 1) |
| meta-llama/Llama-2-7b-hf | 10/10 | 1.5e-09 | 0.0e+00 | 0.842 → 0.500 | 0.325 | 10/10 (max item diff 0) |
| meta-llama/Meta-Llama-3-8B | 10/10 | 1.0e-09 | 0.0e+00 | 0.844 → 0.500 | 0.275 | 10/10 (max item diff 0) |
