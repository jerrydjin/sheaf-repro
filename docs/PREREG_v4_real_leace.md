# Pre-registration v4: Table 2 against a LEACE that erases

Written and committed before any v4 run. Nothing in this file was tuned on v4 results. The decision rule below is applied mechanically by `scripts/aggregate_v4.py`.

## Claim under test

arXiv:2610.17117v3, Table 2 and the abstract: on held-out CounterFact hard same-relation retrieval, sheaf H⁰ at 20 dimensions beats “LEACE’s preserved subspace at full hidden dimension” across eight architectures, **mean +17.1 pp** (H⁰ 20D − LEACE-full).

Per-model paper Δ (H⁰ 20D − LEACE-full): GPT-2 42.2, Phi-2 18.0, Mistral-7B 9.4, OLMo-2-7B 1.5, Qwen-2.5-7B 14.7, Gemma-2-9B 23.5, Llama-2-7B 12.2, Llama-3-8B 15.3. Mean 17.1. For the three gated models the paper’s LEACE-full is taken equal to its Full column, as in `docs/PREREG_v3b_gated.md`.

## Why a v4

The paper’s LEACE-full arm (`vendor/gluing-lc/experiments/utils/leace.py::fit_leace_eraser`, called at `experiments/retrieval.py:73`) labels the train pair-A rows z = 1 and a seeded row permutation of the *same* rows z = 0. The two classes contain identical rows, the concept is empty, and the fitted eraser is the identity (`docs/LEACE.md`; per-item LEACE-full = raw Full on 100% of items in every v2/v3 run). So the +17.1 is measured against raw full-state cosine, not against an erased representation. v4 asks whether the headline survives when the LEACE arm is a real, non-identity LEACE projection.

## The real LEACE (primary arm, `LEACE_pair_full`)

The authors’ other LEACE table (`experiments/retrieval.py::LeaceTemplated`, using `utils/leace.py::fit_pair_eraser` and `random_first_paraphrases`) shows the construction they intend: **z = 1 for paraphrase-pair members, z = 0 for the first paraphrase of a random fact**. v4 applies exactly that construction to the Table 2 held-out setting (`harness/real_leace.py::pair_concept_rows`):

- z = 1: the n train pair-A rows, `make_train_pairs(facts, train_ids)` (the same rows the paper fits on).
- z = 0: expression 0 (the bare CounterFact prompt plus answer) of n train facts drawn uniformly with replacement by `np.random.default_rng(seed)`.
- Fit with the reference `concept_erasure.LeaceFitter` (0.2.4), float32, falling back to float64 only if torch’s CPU `eigh` fails (as v3). Train facts only.
- Applied to held-out queries and centroids; scored at full dimension with the unchanged hard same-relation cosine scorer.

**Erasure validity check, every seed** (`harness/real_leace.py::erasure_check`, on the fit rows): relative class-conditional mean gap after erasure < 1e-3 (for a binary concept this is the LEACE covariance condition Cov(X, z) = 0), and a standardised L2 logistic probe (C = 1) for z trained on all erased fit rows has training log-loss ≥ the constant predictor's log-loss − 1e-3 (linear guardedness; see amendment A1, which replaces the original wording “5-fold stratified CV accuracy ≤ 0.55”). A seed whose eraser fails either check is excluded and reported. A model with more than 2 excluded seeds in a split counts as missing. `tests/test_real_leace.py` proves the check on synthetic data, including d > n and the paper-labels-are-identity case.

## Protocol (unchanged from v3/v3b)

CounterFact 500 facts (`azhx/counterfact`), 70/30 split by fact, hard same-relation top-1 cosine retrieval, mean pool over non-pad tokens in fp32, `max_length=64`, batch 8, layer ⌊0.67 L⌋, fp16 weights, pinned revisions from `harness/v3_config.py` (GPT-2 at the default revision as in v2). H⁰ arm = `M_authors` (edge dim 128, k = 20; the paper’s arm). Software pins as v3 (`torch==2.5.1`, `transformers==4.47.1`, `concept-erasure==0.2.4`), one A10G per container on Modal. All arms are computed in one process per seed, so every contrast is paired item by item.

Models (8): gpt2, microsoft/phi-2, mistralai/Mistral-7B-v0.1, allenai/OLMo-2-1124-7B, Qwen/Qwen2.5-7B, google/gemma-2-9b, meta-llama/Llama-2-7b-hf, meta-llama/Meta-Llama-3-8B.

Seeds: **confirmatory 0–9**, **hold-out 100–109** (same as v2/v3).

## Statistic

Per model m and split: Δ_real(m) = mean over seeds of [acc(M_authors) − acc(LEACE_pair_full)] on the evaluated items, in pp.

**8-model mean** Δ̄_real = (1/8) Σ_m Δ_real(m).

95% CI: per-seed item bootstrap (2000 replicates, RNG `1000 + seed + 101`), then 5000 outer draws (RNG 2026); each outer draw takes one replicate per seed per model, averages over seeds within model, then over the 8 models. CI = 2.5 and 97.5 percentiles.

## Decision rule (primary, both splits required)

Let P = 17.1 (paper mean) and margin = 5.0 pp (the v2 P4 tolerance), so P − margin = 12.1.

- **FAILS** (the headline does not survive a real LEACE): on the confirmatory seeds, the 95% CI of Δ̄_real has upper bound < 17.1 **and** the point estimate ≤ 12.1; **and** the same two conditions hold on the hold-out seeds 100–109.
- **SUPPORTED**: on both splits, the 95% CI lower bound of Δ̄_real ≥ 12.1 (the gap against a real LEACE is not materially below the paper’s 17.1).
- **INCONCLUSIVE**: anything else, including any of the 8 models missing in either split (results are then reported on the models that ran, but the verdict is inconclusive).

## Reported, not part of the rule

- Per-model Δ_real with CIs against the paper’s per-model Δ.
- `M_authors − LEACE_full` (the paper’s identity arm) as a parity check against v3/v3b, and `LEACE_pair_full − B0` (what the real erasure itself does to full-state retrieval).
- Sensitivity concepts, fit on every train-fact expression: `LEACE_canon_full` (expression 0 vs others, binary) and `LEACE_rel_full` (one-hot relation id); `LEACE_pair_20` (top-20 PCs of erased pair-A rows). Their contrasts with `M_authors` are descriptive and cannot change the verdict.
- Erasure diagnostics per seed (class-mean gap before/after, cross-covariance before/after, probe accuracy before/after, relative change of query vectors).

## Prior expectation (stated before running)

Our v3/v3b runs already give the paper’s comparison with the identity arm: 8-model mean of M_authors − LEACE_full = 16.5 pp (confirmatory) and 16.9 pp (hold-out), close to 17.1. A binary LEACE removes one direction from a 768–4096-dimensional state, and the v2 relation-concept LEACE moved full-state accuracy by only −0.9 to −2.4 pp. **We therefore expect LEACE_pair_full ≈ B0 and the verdict SUPPORTED.** Erasing a concept removes information; it is not expected to make full-state cosine retrieval much stronger. v4 is run because this has not been measured, not because we expect it to falsify.

## Budget

Hard cap $12 of Modal spend for v4 (app `sheaf-v4-real-leace`, volume `sheaf-v4-artifacts`), checked with the workspace billing report before and after. If the projected cost exceeds the cap, the smaller models run first and the run stops for review; the verdict is then inconclusive.

## Amendment A1 (committed before any v4 run on model activations)

The original validity check used 5-fold CV probe accuracy on the erased fit rows (≤ 0.55). On synthetic data with the run's shape (2,100 fit rows, d = 4,096) this is not a guardedness test: the eraser is fitted on all rows, so each held-out fold's class mean is pushed to the opposite side of the training folds' and CV accuracy falls far *below* chance (0.02 on synthetic data). It would pass the ≤ 0.55 bound while being uninformative. Fitting the eraser on one half and probing the other is also not a test of the arm that is scored, and with d ≈ n it measures estimation error of the eraser (0.59–0.64 on synthetic data).

The check is therefore the property LEACE guarantees on its fit distribution (Belrose et al. 2023, Thm 3.1): with Cov(X, z) = 0, no linear predictor beats the best constant under any convex loss. A standardised L2 logistic probe trained on all erased fit rows must have training log-loss ≥ constant log-loss − 1e-3. Before erasure the same probe's loss is reported, to show the concept was linearly present. CV and train accuracies are recorded as diagnostics only. The class-mean-gap condition, the decision rule, the arms, the seeds and the margin are unchanged. `tests/test_real_leace.py` also checks an out-of-sample probe is at chance (|acc − 0.5| ≤ 0.05) in a low-dimensional, large-n synthetic setting where that test is meaningful.

## Amendment A2 (fit dtype; made after one smoke seed, disclosed in full)

Before the full run, one smoke seed (GPT-2, confirmatory seed 0) was run with the eraser fitted in float32 as written above. It **failed the validity check**: class-mean gap after erasure 4.35e-4 (passes) but fit-row probe log-loss 0.6590 against the constant 0.6931 (fails), so the concept was not fully erased. In float32 the pseudo-inverse whitening in `concept_erasure` drops low-variance directions of GPT-2's activations (very large dynamic range), and the concept survives there. The smoke output, kept verbatim in `runtime/v4_real_leace/smoke_float32/`, was:

`M_authors=0.8938 B0=0.5242 LEACE_full=0.5242 LEACE_pair_full=0.6952 LEACE_pair_20=0.4088 LEACE_canon_full=0.5935 LEACE_rel_full=0.4758`

All real-LEACE erasers in v4 are therefore fitted in **float64** (`harness/real_leace.py::fit_leace`, default). Rerun of the same seed in float64: class-mean gap 6.9e-10, probe log-loss 0.6931 = constant (passes), `LEACE_pair_full=0.6697`. The change lowers the GPT-2 seed-0 real-LEACE accuracy (69.52 → 66.97), so it does not move the result toward a fail. Nothing else changes: arms, seeds, statistic, margin, validity thresholds and decision rule are as above. The float64 seed-0 file is the confirmatory seed-0 file used in the analysis.

## Amendment A3 (reporting only; written after results were seen)

The initial `scripts/aggregate_v4.py` reported the mean of the item-bootstrap replicates (`two_level_ci` / `eight_model_ci` mean) as the point estimate rather than the observed statistic defined under "Statistic" above (mean over seeds of per-seed accuracy difference, then mean over models). The two differ by 0.01–0.03 pp on the 8-model means (0.010 pp confirmatory, 0.015 pp hold-out for the primary contrast; up to 0.044 pp on individual per-model contrasts). `scripts/aggregate_v4.py` has been updated and `runtime/v4_real_leace/summary.json` regenerated so `estimate` is the observed statistic (with `boot_mean` retained for transparency) and the decision rule uses the observed `estimate`. The item-bootstrap percentile CIs (same RNG and two-level procedure) and the mechanical decision rule outcome are unchanged (`fails` on both splits: 10.15 [9.66, 10.67] confirmatory, 9.90 [9.41, 10.39] hold-out). Seed-level 95% Student-t CIs (df = 9), per-model counts of non-positive seeds for the primary contrast, and mechanical rule labels for the canonical and relation sensitivity contrasts (`sensitivity_verdicts`) were added as reporting only.
