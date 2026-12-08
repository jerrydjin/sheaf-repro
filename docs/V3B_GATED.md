# v3b: the gated Table 2 models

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

![v3b contrasts](figures/v3b_gated_contrasts.png)
