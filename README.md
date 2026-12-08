# sheaf-repro

# Sheaf whitening falsification harness

Reproduction and **whitened full-state falsification** for [Sheaf-Theoretic Decomposition of Transformer Representations](https://arxiv.org/abs/2610.17117) (NeurIPS 2026 ML Intern Repro hackathon).

**Targets:** Best falsification, explainer Space (notes only here), open artifact (this repo).

## Current verdict

Canonical wording lives in [`docs/VERDICT.md`](docs/VERDICT.md).

- **Verdict label:** `falsified`, scoped strictly to the paper's Table-2 headline comparison (Contribution 1, abstract first claim: 20-D H⁰ beats LEACE-preserved at full hidden dimension by `+17.1 pp` on average over 8 models). Not a claim against matched-20D retrieval, nor against the paper's H¹ / causal-ablation / harmonic-mass / steering contributions.
- **Problem type:** official-code bug (identity-map LEACE in the Table-2 arm) + weak baseline.
- **Canonical claim:** The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).
- **Full-state ZCA (v2/v3/v3b historical labels):** Across all 8 Table 2 models, pre-registered full-state ZCA (`B3_full`) beats 20-D H⁰ (`M`) by `+11.00` to `+21.20 pp` across both splits (`v2` GPT-2, `v3`, `v3b`), while at matched 20D H⁰ beats 20-D ZCA (`B3_20`) by `+35.16` to `+55.08 pp`.

## Upstream (pinned)

| Field | Value |
| --- | --- |
| Repository | [CWRU-AISM/gluing-lc](https://github.com/CWRU-AISM/gluing-lc) |
| Commit | `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8` |
| Vendored copy | `vendor/gluing-lc/` |
| Paper Table 2 | `PYTHONPATH=experiments:. python vendor/gluing-lc/experiments/retrieval.py leace --model gpt2` |

## Quick start

```bash
pip install -r requirements.txt
pytest -q
python scripts/run_whitening_harness.py --model gpt2          # full 5-seed protocol (GPU)
python scripts/run_whitening_harness.py --smoke               # CPU-friendly smoke
```

## Protocol

Pre-registered arms **M**, **B0–B3**, seeds **0–4**, 1000-bootstrap 95% CIs, McNemar **M vs B3**, fixed verdict lines — see `docs/PREREGISTRATION.md` and `docs/space_explainer.md`.

v2 confirmatory rule (committed before the v2 runs): `docs/PREREG_v2.md`. Judge-facing result: `docs/FALSIFICATION.md`.

```bash
python3 scripts/run_v2.py --phase positive
python3 scripts/run_v2.py --phase confirmatory
python3 scripts/run_v2.py --phase random
python3 scripts/run_v2.py --phase holdout
python3 scripts/run_v2.py --phase layers --models gpt2
python3 scripts/aggregate_v2.py
```

Free GPU runbook: `docs/KAGGLE_COLAB.md`. Trace layout for Hub: `docs/trace_layout.md`.

## Layout

| Path | Purpose |
| --- | --- |
| `harness/` | Arms, stats, verdict, per-seed runner |
| `scripts/run_whitening_harness.py` | End-to-end entrypoint |
| `runtime/results/` | JSON summaries |
| `logs/` | Run logs (success + failure) |
| `docs/space_explainer.md` | Draft copy for public Space |
| `space/` | Static Next.js explainer (the Hub Space); `space/hub/README.md` is the Space card |
| `harness/v3_run.py`, `harness/v3_config.py` | v3 per-seed runner (pinned revisions, paired arms + paper LEACE) |
| `modal_v3/app.py` | Modal A10G runner for v3 (`--stage parity|smoke|smoke7b|full|fp32`, v3b: `smoke_gemma|gated`) |
| `scripts/aggregate_v3.py`, `scripts/report_v3.py` | v3 rules → `runtime/v3_table2/summary.json` → docs, README block, Space data |
| `traces/v3_table2/` | v3 run logs (Modal CLI and per-container), redacted |
| `docs/PREREG_v3b_gated.md`, `docs/V3B_GATED.md` | v3b pre-registration (Gemma-2-9B, Llama-2-7B, Llama-3-8B) and results |
| `runtime/v3b_gated/`, `traces/v3b_gated/` | v3b per-seed JSON, summary, and run trace |
| `docs/PREREG_v4_real_leace.md`, `docs/V4_REAL_LEACE.md` | v4 pre-registration and results (Table 2 against a working LEACE on all 8 models) |
| `harness/real_leace.py`, `harness/v4_run.py`, `scripts/aggregate_v4.py`, `scripts/report_v4.py`, `runtime/v4_real_leace/` | v4 working-LEACE runner, aggregator, report generator, and per-seed/summary JSONs |
| `docs/PREREG_v4_controls.md`, `docs/V4_CONTROLS.md` | v4 explanatory controls pre-registration and results (GPT-2 and Llama-2-7B, readings R1–R7) |
| `harness/v4_controls.py`, `modal_v4/controls_app.py`, `scripts/aggregate_v4_controls.py`, `scripts/report_v4_controls.py`, `runtime/v4_controls/` | v4 controls runner, Modal app (`sheaf-v4-controls`), aggregator, report generator, and per-seed/summary JSONs |
| `docs/VERDICT.md` | Canonical verdict wording, scope, gap decomposition, and known limits (single source of truth) |
| `docs/PREREG_v4_pcbaseline.md`, `docs/V4_PCBASELINE.md` | v4 PC-removal baseline pre-registration and 8-model results (label-free top-1/top-2 PC projection) |
| `harness/v4_pcbaseline.py`, `modal_v4/pcbaseline_app.py`, `scripts/aggregate_v4_pcbaseline.py`, `scripts/report_v4_pcbaseline.py`, `runtime/v4_pcbaseline/` | v4 PC-baseline runner, Modal app (`sheaf-v4-pcbaseline`), aggregator, report generator, and per-seed/summary JSONs |
| `reprokit/` | CPU replay of the stored summaries, including all 8 Table 2 models (`docs/REPROKIT.md`) |

The root license is MIT (`LICENSE`).

## Scope

The v2 pre-registration ran 4 models: `gpt2`, `gpt2-medium`, `EleutherAI/pythia-160m` and `EleutherAI/pythia-410m`. Only GPT-2 is one of the paper's 8 Table 2 architectures; the other three are smaller models the paper does not report.

**v3 (the paper's own models).** A pre-registration addendum (`docs/PREREG_v3_table2.md`, committed at `99407f9` before any run) applied the same full-state-ZCA P2 rule to four more Table 2 models: Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B. Full-state ZCA beats the sheaf on 4 of 4 on both seed splits, by 11.82–21.20 pp; at matched 20D the sheaf wins by 35.16–54.02 pp. Historical v3 pre-registered ZCA label: **falsified** (under the v3 P2 rule). Detail: `docs/V3_TABLE2.md`. With GPT-2 from v2, 5 of the paper's 8 Table 2 models were covered after v3.

**v3b (the gated models).** A second addendum (`docs/PREREG_v3b_gated.md`, committed at `4b04eb0` before any v3b run) covered the three gated Table 2 models: Gemma-2-9B, Llama-2-7B and Llama-3-8B. Gemma-2-9B was run first; the Llama licences were approved later and both Llamas were then run under the same unchanged addendum. Full-state ZCA beats the sheaf on both seed splits on all three, by 12.03–18.02 pp, and at matched 20D the sheaf wins by 50.42–53.59 pp: all three **falsified** under the v3b full-state-ZCA P2 rule, consistent with v3. Raw and sheaf accuracies are within 5 pp of the paper's Table 2 numbers on every model and split. Detail: `docs/V3B_GATED.md`. With GPT-2 from v2 (`+11.09 / +11.00 pp`), the four v3 models and these three, **all 8 of the paper's Table 2 models are covered, all `falsified` under the pre-registered full-state-ZCA P2 rule** (`+11.00` to `+21.20 pp`; see `docs/VERDICT.md` for the repository-wide scoped verdict).

All 8 of the paper's Table 2 models have been run under the pre-registered protocols; see the per-model numbers below.

**Verdict:** `falsified` (scoped to the Table-2 headline comparison; official-code bug [identity-map LEACE] + weak baseline) — see [`docs/VERDICT.md`](docs/VERDICT.md) for the canonical claim, v4 working-LEACE / PC-baseline decomposition, and known limits. Per-model labels in the v2/v3/v3b sections below are historical **pre-registered full-state-ZCA P2 rule** outcomes, not standalone entry verdicts.

**v4 (Table 2 against a working LEACE).** Table 2's LEACE arm is the identity map (class 0 is a permutation of the same rows as class 1), so the paper's +17.1 pp is a margin over raw full-state cosine. A separate pre-registered follow-up (`docs/PREREG_v4_real_leace.md`, `docs/V4_REAL_LEACE.md`) tests all 8 Table 2 models against a working LEACE built the way the authors build it for their Table 6 (`fit_pair_eraser`): the pre-registered 8-model H⁰ 20D − real LEACE gap is 10.15 pp (item-bootstrap 95% CI [9.66, 10.67], seed-level t-CI [9.22, 11.07]) on confirmatory seeds and 9.90 pp ([9.41, 10.39], seed t-CI [8.85, 10.95]) on hold-out seeds, which excludes 17.1 on both seed sets (mechanical pre-registered rule label `fails`). H⁰ 20D still beats that LEACE on all 8 models on average (though Llama-2-7B hold-out has seed t-CI [-0.76, 3.71] and 5/10 non-positive seeds). The size of the gap depends on which concept is erased: canonical-vs-other (14.45 / 14.34 pp) and relation (16.10 / 16.32 pp) concepts give larger gaps that the same rule labels `supported`.

**v4 controls (why working LEACE lifts raw cosine).** A pre-registered explanatory follow-up (`docs/PREREG_v4_controls.md`, `docs/V4_CONTROLS.md`) on GPT-2 and Llama-2-7B (5 confirmatory + 5 hold-out seeds each) shows that a label-free removal of the top-1 principal direction of the mean-centred fit rows (`B0_rm_top1`) lifts raw cosine *more* than `LEACE_pair_full` (`+7.69 / +6.53` pp above `LEACE_pair_full` on GPT-2 and `+5.08 / +3.34` pp on Llama-2-7B; `R1: not_concept_specific`), reaching at or above 20-D H⁰ on Llama-2-7B (`M_authors − B0_rm_top1 = -1.57 / -1.34` pp) while H⁰ still leads on GPT-2 (`+16.58 / +17.21` pp). Orthogonal rank-1 removal outperforms oblique LEACE (`+6.96 / +6.98` pp on GPT-2, `+2.52 / +2.34` pp on Llama-2-7B) and dropping the affine shift loses `-13.86 / -11.90` pp (GPT-2) and `-13.81 / -19.05` pp (Llama-2-7B), so the lift comes from the affine edit along that dominant direction rather than inverse-covariance whitening. On the authors' Table-6 templated setting, GPT-2 reproduces `LEACE_preserved ≈ Full` (`85.00%` vs `85.33%`, paper `85.0%` vs `85.3%`), confirming the CounterFact lift is distribution-specific; on held-out CounterFact rows the class-mean gap drops below 20% (`3.5%–17.5%`) while CV AUC stays `0.584–0.819`. The v4 label is unchanged; these controls suggest that much of the H⁰-minus-LEACE gap reflects how weak raw full-state cosine is rather than a LEACE-versus-sheaf difference (two models, 5 seeds per split).

**v4 PC-removal baseline (8-model test of top-PC projection).** A pre-registered follow-up (`docs/PREREG_v4_pcbaseline.md`, `docs/V4_PCBASELINE.md`) tests that label-free baseline across all eight Table 2 models (10 confirmatory + 10 hold-out seeds each; GPT-2 and Llama-2-7B are not independent confirmation because the rules followed the controls): projecting the top principal direction out of raw cosine removes `59.4%` confirmatory / `61.0%` hold-out (about `60%`) of the observed `H⁰ − B0` gap (`+16.49 / +16.86 pp`), leaving an 8-model mean margin of `+6.69 pp` (seed t-CI `[+5.51, +7.88]`, item CI `[+6.21, +7.19]`) confirmatory and `+6.57 pp` (seed t-CI `[+5.66, +7.49]`, item CI `[+6.12, +7.07]`) hold-out (independent 6-model mean `+6.67 / +6.56 pp`). The mechanical pre-registered label at threshold `T = 8.55 pp` is `largely_explained`, though `~40%` (`+6.6–6.7 pp`) remains on average, 20-D H⁰ still beats `B0_rm_top1` on 6 of 8 models (retaining `>10 pp` on GPT-2, Gemma-2-9B, and Qwen2.5-7B), loses on Llama-2-7B (`-2.75 / -2.23 pp`), and ties Llama-3-8B (`+0.85 / +0.73 pp`), and the architecture-level 95% Student-t CI (`df = 7`) is `[+1.43, +11.96]` confirmatory / `[+1.26, +11.89]` hold-out (crossing `8.55 pp`). This is a 20-D vs full-dimension comparison and does not change the v4 working-LEACE label; see `docs/VERDICT.md` for the canonical wording.

<!-- v3:begin -->
## v3: the paper's own Table 2 models

Pre-registration addendum: `docs/PREREG_v3_table2.md`, committed at `99407f9ee45c5f68cd59c74db1ca7b29cf951113` before any v3 GPU job. Built by `scripts/aggregate_v3.py` from the per-seed JSON in `runtime/v3_table2/`.

**Verdict:** `falsified` (scoped to the Table-2 headline comparison; official-code bug [identity-map LEACE] + weak baseline) — the Table-2 LEACE arm is the identity map, working LEACE and label-free top-1-PC removal cut ~38–61% of the `H⁰ − B0` gap, and full-state ZCA beats 20-D H⁰ across all 8 Table 2 models. See `docs/VERDICT.md` for the canonical claim and known limits. The table below reports the historical pre-registered full-state-ZCA P2 rule outcome (`B3_full − M`), not the standalone entry verdict.

Full ZCA − sheaf is the pre-registered P2 contrast: B3_full − M with the validation-chosen edge dim. Intervals are paired two-level bootstraps over the 10 seeds.

| Model | Split | Full ZCA − sheaf (pp) | Sheaf − ZCA 20D (pp) | Sheaf − raw (pp) | B3_full − M CI lo > 0 |
| --- | --- | --- | --- | --- | --- |
| Phi-2 | Confirmatory 0–9 | +14.51 [13.43, 15.57] | +49.00 [47.35, 50.61] | +14.91 [13.44, 16.40] | yes |
| Phi-2 | Hold-out 100–109 | +14.70 [13.63, 15.75] | +48.23 [46.61, 49.84] | +13.99 [12.45, 15.48] | yes |
| Mistral-7B | Confirmatory 0–9 | +12.82 [11.81, 13.85] | +48.57 [46.88, 50.21] | +8.46 [7.08, 9.83] | yes |
| Mistral-7B | Hold-out 100–109 | +12.21 [11.27, 13.18] | +48.33 [46.66, 49.95] | +8.69 [7.30, 10.13] | yes |
| OLMo-2-7B | Confirmatory 0–9 | +12.43 [11.47, 13.43] | +52.10 [50.46, 53.75] | +5.27 [3.94, 6.56] | yes |
| OLMo-2-7B | Hold-out 100–109 | +11.82 [10.84, 12.77] | +54.02 [52.38, 55.58] | +4.66 [3.39, 5.91] | yes |
| Qwen-2.5-7B | Confirmatory 0–9 | +19.94 [18.63, 21.25] | +37.70 [36.02, 39.38] | +22.96 [21.39, 24.52] | yes |
| Qwen-2.5-7B | Hold-out 100–109 | +21.20 [19.86, 22.57] | +35.16 [33.56, 36.79] | +20.18 [18.63, 21.70] | yes |

**Against the paper's Table 2.** Accuracies in %, seed means with 95% CIs. The paper reports one number per model (the upstream default split is seed 42). "Within 5 pp" is the v2 P4 tolerance; it is reported, not a rule.

| Model | Split | Full (raw): ours / paper | H⁰ 20D (authors' edge 128): ours / paper | LEACE-full: ours / paper | Δ H⁰ − LEACE: ours / paper | Within 5 pp |
| --- | --- | --- | --- | --- | --- | --- |
| Phi-2 | Confirmatory | 69.71 [68.33, 71.06] / 69.1 | 84.26 [83.13, 85.33] / 87.1 | 69.72 [68.41, 71.09] / 69.1 | +14.50 [13.06, 15.93] / +18.0 | all three |
| Phi-2 | Hold-out | 70.56 [69.20, 71.88] / 69.1 | 84.60 [83.49, 85.68] / 87.1 | 70.56 [69.22, 71.89] / 69.1 | +14.05 [12.56, 15.53] / +18.0 | all three |
| Mistral-7B | Confirmatory | 78.42 [77.22, 79.59] / 77.7 | 86.24 [85.22, 87.25] / 87.1 | 78.41 [77.21, 79.66] / 77.7 | +7.80 [6.43, 9.19] / +9.4 | all three |
| Mistral-7B | Hold-out | 78.92 [77.68, 80.10] / 77.7 | 86.73 [85.70, 87.74] / 87.1 | 78.94 [77.75, 80.18] / 77.7 | +7.79 [6.48, 9.17] / +9.4 | all three |
| OLMo-2-7B | Confirmatory | 81.85 [80.71, 82.96] / 81.3 | 86.45 [85.39, 87.47] / 82.8 | 81.84 [80.72, 82.98] / 81.3 | +4.58 [3.29, 5.83] / +1.5 | all three |
| OLMo-2-7B | Hold-out | 83.14 [82.02, 84.22] / 81.3 | 87.79 [86.81, 88.76] / 82.8 | 83.12 [82.04, 84.24] / 81.3 | +4.67 [3.45, 5.95] / +1.5 | all three |
| Qwen-2.5-7B | Confirmatory | 50.97 [49.52, 52.41] / 49.4 | 66.50 [65.04, 67.87] / 64.1 | 50.98 [49.54, 52.49] / 49.4 | +15.57 [14.05, 17.13] / +14.7 | all three |
| Qwen-2.5-7B | Hold-out | 52.52 [51.05, 53.98] / 49.4 | 68.02 [66.66, 69.36] / 64.1 | 52.50 [51.03, 53.95] / 49.4 | +15.53 [14.03, 17.06] / +14.7 | all three |

**Seed 42 (the paper's split), one seed, no CI.** Not an input to any rule.

| Model | n | Raw | Sheaf (authors) | LEACE-full | Full ZCA | Full ZCA − sheaf (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Phi-2 | 443 | 71.78 | 83.75 | 71.78 | 99.10 | +15.35 |
| Mistral-7B | 443 | 79.23 | 86.68 | 79.23 | 99.77 | +13.09 |
| OLMo-2-7B | 443 | 81.26 | 86.46 | 81.26 | 99.77 | +13.32 |
| Qwen-2.5-7B | 443 | 50.79 | 67.95 | 50.79 | 95.03 | +21.90 |

**Controls and run facts.**

- Pipeline parity: gpt2 seed 0 on NVIDIA A10: max 0 items different from the stored v2 accuracies.
- Phi-2: layer 21 of 32, hidden size 2560, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 4, 256 × 6.
- Mistral-7B: layer 21 of 32, hidden size 4096, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 4, 256 × 6.
- OLMo-2-7B: layer 21 of 32, hidden size 4096, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 3, 256 × 7.
- Qwen-2.5-7B: layer 18 of 28, hidden size 3584, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 256 × 10.

**fp32-weight check.**

- Phi-2, fp32 weights, seeds 0–9: raw 69.73, sheaf (authors) 84.17, full ZCA 99.17; full ZCA − sheaf +14.60 [13.53, 15.68] pp. Sensitivity only.

**Notes.**

- Every arm in a seed is scored on the same queries in the same process, so the contrasts are paired item by item. Accuracy intervals for raw and LEACE-full can differ in the second decimal although the item-level predictions are identical, because each arm's accuracy bootstrap has its own RNG offset.
- The paper's LEACE call fits in float32. On the 7B models torch 2.5.1's CPU `linalg.eigh` fails for that call ("Argument 8 has illegal value"; the float32 workspace size is not exactly representable once the hidden size passes about 2,900). For those seeds the same call is repeated in float64; the dtype used is stored per seed (`leace_diag.fit_dtype`). Phi-2 fits in float32. The eraser is the identity either way.
- The hidden size (2,560–4,096) is larger than the number of train rows, so the ZCA covariance is rank-deficient; the pre-registered shrinkage was not changed for that (stated in the addendum before the runs).
- Weights are fp16 as pre-registered. The upstream `HeldOutData` default is `quantize='4bit'`; if the paper's 7B rows used that default, it could account for part of the gap between our accuracies and the paper's. This was not tested.
- Wall-clock cost of the containers that finished: $3.03 at published rates. The first full launch was stopped after the eigh failure and is not in that figure; the Modal billing report is authoritative.

Detail: `docs/V3_TABLE2.md`.
<!-- v3:end -->

<!-- v3b:begin -->
## v3b: the gated Table 2 models

Pre-registration addendum: `docs/PREREG_v3b_gated.md`, committed at `4b04eb0dced1077040fefefedf1767e65e19d4ff` before any v3b GPU job. Built by `scripts/aggregate_v3.py --protocol v3b` from the per-seed JSON in `runtime/v3b_gated/`.

**Verdict:** `falsified` (scoped to the Table-2 headline comparison; official-code bug [identity-map LEACE] + weak baseline) — the Table-2 LEACE arm is the identity map, working LEACE and label-free top-1-PC removal cut ~38–61% of the `H⁰ − B0` gap, and full-state ZCA beats 20-D H⁰ across all 8 Table 2 models. See `docs/VERDICT.md` for the canonical claim and known limits. The table below reports the historical pre-registered full-state-ZCA P2 rule outcome (`B3_full − M`), not the standalone entry verdict.

**Access.** A model that was not accessible when the run was launched was not run.

| Model | Status |
| --- | --- |
| Gemma-2-9B | run (access granted) |
| Llama-2-7B | run (access granted) |
| Llama-3-8B | run (access granted) |

**Across the paper's eight Table 2 models (descriptive, pre-registered ZCA-rule outcome).** All 8 of the paper's Table 2 models have been run under the pre-registered full-state-ZCA P2 rule (P2 failed on 8/8 models across both splits; see the per-model numbers below).

**Verdict:** `falsified` (scoped to the Table-2 headline comparison; official-code bug [identity-map LEACE] + weak baseline) — the Table-2 LEACE arm is the identity map, working LEACE and label-free top-1-PC removal cut ~38–61% of the `H⁰ − B0` gap, and full-state ZCA beats 20-D H⁰ across all 8 Table 2 models. See `docs/VERDICT.md` for the canonical claim and known limits. The table below reports the historical pre-registered full-state-ZCA P2 rule outcome (`B3_full − M`), not the standalone entry verdict.

Full ZCA − sheaf is the pre-registered P2 contrast: B3_full − M with the validation-chosen edge dim. Intervals are paired two-level bootstraps over the 10 seeds.

| Model | Split | Full ZCA − sheaf (pp) | Sheaf − ZCA 20D (pp) | Sheaf − raw (pp) | B3_full − M CI lo > 0 |
| --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | Confirmatory 0–9 | +18.02 [16.85, 19.19] | +50.42 [48.77, 52.12] | +25.44 [23.84, 27.07] | yes |
| Gemma-2-9B | Hold-out 100–109 | +16.32 [15.20, 17.47] | +51.10 [49.47, 52.74] | +28.53 [26.98, 30.10] | yes |
| Llama-2-7B | Confirmatory 0–9 | +14.95 [13.92, 16.00] | +52.36 [50.74, 53.98] | +15.29 [13.74, 16.81] | yes |
| Llama-2-7B | Hold-out 100–109 | +14.35 [13.29, 15.39] | +53.59 [51.98, 55.18] | +16.62 [15.15, 18.09] | yes |
| Llama-3-8B | Confirmatory 0–9 | +12.03 [11.07, 12.99] | +53.12 [51.53, 54.75] | +13.63 [12.20, 15.10] | yes |
| Llama-3-8B | Hold-out 100–109 | +12.86 [11.88, 13.90] | +51.38 [49.74, 52.99] | +12.25 [10.88, 13.71] | yes |

**Against the paper's Table 2.** Accuracies in %, seed means with 95% CIs. The paper reports one number per model (the upstream default split is seed 42). "Within 5 pp" is the v2 P4 tolerance; it is reported, not a rule.

| Model | Split | Full (raw): ours / paper | H⁰ 20D (authors' edge 128): ours / paper | LEACE-full: ours / paper | Δ H⁰ − LEACE: ours / paper | Within 5 pp |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | Confirmatory | 55.41 [53.91, 56.90] / 54.4 | 77.44 [76.16, 78.68] / 77.9 | 55.44 [53.98, 56.93] / 54.4 | +22.03 [20.45, 23.59] / +23.5 | all three |
| Gemma-2-9B | Hold-out | 54.19 [52.73, 55.64] / 54.4 | 78.69 [77.46, 79.84] / 77.9 | 54.17 [52.70, 55.65] / 54.4 | +24.50 [22.93, 26.09] / +23.5 | all three |
| Llama-2-7B | Confirmatory | 69.33 [67.97, 70.69] / 68.2 | 82.16 [81.04, 83.27] / 80.4 | 69.33 [67.99, 70.74] / 68.2 | +12.79 [11.26, 14.31] / +12.2 | all three |
| Llama-2-7B | Hold-out | 68.77 [67.40, 70.11] / 68.2 | 82.44 [81.25, 83.58] / 80.4 | 68.76 [67.40, 70.11] / 68.2 | +13.70 [12.16, 15.20] / +12.2 | all three |
| Llama-3-8B | Confirmatory | 74.02 [72.69, 75.32] / 72.7 | 86.28 [85.27, 87.27] / 88.0 | 74.04 [72.79, 75.34] / 72.7 | +12.24 [10.83, 13.68] / +15.3 | all three |
| Llama-3-8B | Hold-out | 74.71 [73.46, 75.95] / 72.7 | 86.75 [85.70, 87.75] / 88.0 | 74.70 [73.40, 75.95] / 72.7 | +12.09 [10.71, 13.51] / +15.3 | all three |

**Seed 42 (the paper's split), one seed, no CI.** Not an input to any rule.

| Model | n | Raw | Sheaf (authors) | LEACE-full | Full ZCA | Full ZCA − sheaf (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | 443 | 56.21 | 79.01 | 56.21 | 98.42 | +16.25 |
| Llama-2-7B | 443 | 71.78 | 82.39 | 71.78 | 99.55 | +17.16 |
| Llama-3-8B | 443 | 77.88 | 88.49 | 77.88 | 99.32 | +10.84 |

**Controls and run facts.**

- Pipeline parity: not repeated for v3b (same code, image and GPU as v3, where GPT-2 seed 0 matched the stored v2 accuracies on all five arms).
- Gemma-2-9B: layer 28 of 42, hidden size 3584, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 5, 256 × 5. Paper LEACE call fit dtype (confirmatory / hold-out): float64 × 10 / float64 × 10.
- Llama-2-7B: layer 21 of 32, hidden size 4096, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 4, 256 × 6. Paper LEACE call fit dtype (confirmatory / hold-out): float64 × 10 / float64 × 10.
- Llama-3-8B: layer 21 of 32, hidden size 4096, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 2, 256 × 8. Paper LEACE call fit dtype (confirmatory / hold-out): float64 × 10 / float64 × 10.

**fp32-weight check.**

- Not run.

**Notes.**

- Every arm in a seed is scored on the same queries in the same process, so the contrasts are paired item by item. Accuracy intervals for raw and LEACE-full can differ in the second decimal although the item-level predictions are identical, because each arm's accuracy bootstrap has its own RNG offset.
- The paper's LEACE call fits in float32. On the 7B models torch 2.5.1's CPU `linalg.eigh` fails for that call ("Argument 8 has illegal value"; the float32 workspace size is not exactly representable once the hidden size passes about 2,900). For those seeds the same call is repeated in float64; the dtype used is stored per seed (`leace_diag.fit_dtype`). The fit dtype counts are in each model's controls line below. The eraser is the identity either way.
- The hidden size (2,560–4,096) is larger than the number of train rows, so the ZCA covariance is rank-deficient; the pre-registered shrinkage was not changed for that (stated in the addendum before the runs).
- Weights are fp16 as pre-registered. The upstream `HeldOutData` default is `quantize='4bit'`; if the paper's 7B rows used that default, it could account for part of the gap between our accuracies and the paper's. This was not tested.
- Wall-clock estimate of the finished containers: $2.73 at published rates; the Modal billing report is authoritative. Gemma-2 ran with the attention implementation recorded per seed (`attn_implementation`).

Detail: `docs/V3B_GATED.md`.
<!-- v3b:end -->

## Claim (row 883)

GPT-2: sheaf \(H^0\) 20D **85.3%** vs full state **43.1%** (hard same-relation CounterFact, \(n_{\text{test}}=150\)).