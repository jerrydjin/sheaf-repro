# v3b: the gated Table 2 models

Pre-registration addendum: `docs/PREREG_v3b_gated.md`, committed at `4b04eb0dced1077040fefefedf1767e65e19d4ff` before any v3b GPU job. Built by `scripts/aggregate_v3.py --protocol v3b` from the per-seed JSON in `runtime/v3b_gated/`.

**v3b verdict: consistent with v3.** Rule outcome: falsified on 1/1 gated models run (confirmatory and hold-out). Per model: Gemma-2-9B **falsified**. v3b is a descriptive extension of v3 and does not re-open its verdict. "Supported" was not reachable (no random-init control).

**Access.** A model that was not accessible when the run was launched was not run.

| Model | Status |
| --- | --- |
| Gemma-2-9B | run (access granted) |
| Llama-2-7B | **not run: no access** (HTTP 403, licence request pending). Nothing is reported for it. |
| Llama-3-8B | **not run: no access** (HTTP 403, licence request pending). Nothing is reported for it. |

**Across the paper's eight Table 2 models (descriptive).** 6 of the 6 run are falsified (GPT-2 **falsified**, Phi-2 **falsified**, Mistral-7B **falsified**, OLMo-2-7B **falsified**, Qwen-2.5-7B **falsified**, Gemma-2-9B **falsified**). Not run: Llama-2-7B, Llama-3-8B.

Full ZCA − sheaf is the pre-registered P2 contrast: B3_full − M with the validation-chosen edge dim. P2 fails when its 95% CI lower bound is above 0. Intervals are paired two-level bootstraps over the 10 seeds.

| Model | Split | Full ZCA − sheaf (pp) | Sheaf − ZCA 20D (pp) | Sheaf − raw (pp) | P2 fails | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | Confirmatory 0–9 | +18.02 [16.85, 19.19] | +50.42 [48.77, 52.12] | +25.44 [23.84, 27.07] | yes | **falsified** |
| Gemma-2-9B | Hold-out 100–109 | +16.32 [15.20, 17.47] | +51.10 [49.47, 52.74] | +28.53 [26.98, 30.10] | yes |  |

**Against the paper's Table 2.** Accuracies in %, seed means with 95% CIs. The paper reports one number per model (the upstream default split is seed 42). "Within 5 pp" is the v2 P4 tolerance; it is reported, not a rule.

| Model | Split | Full (raw): ours / paper | H⁰ 20D (authors' edge 128): ours / paper | LEACE-full: ours / paper | Δ H⁰ − LEACE: ours / paper | Within 5 pp |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | Confirmatory | 55.41 [53.91, 56.90] / 54.4 | 77.44 [76.16, 78.68] / 77.9 | 55.44 [53.98, 56.93] / 54.4 | +22.03 [20.45, 23.59] / +23.5 | all three |
| Gemma-2-9B | Hold-out | 54.19 [52.73, 55.64] / 54.4 | 78.69 [77.46, 79.84] / 77.9 | 54.17 [52.70, 55.65] / 54.4 | +24.50 [22.93, 26.09] / +23.5 | all three |

**Seed 42 (the paper's split), one seed, no CI.** Not an input to any rule.

| Model | n | Raw | Sheaf (authors) | LEACE-full | Full ZCA | Full ZCA − sheaf (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-2-9B | 443 | 56.21 | 79.01 | 56.21 | 98.42 | +16.25 |

**Controls and run facts.**

- Pipeline parity: not repeated for v3b (same code, image and GPU as v3, where GPT-2 seed 0 matched the stored v2 accuracies on all five arms).
- Gemma-2-9B: layer 28 of 42, hidden size 3584, 2013 train rows on seed 0, weights fp16. Shuffled-label control passes; leakage audit passes; LEACE-full agrees with raw on 100.0% of items at worst (max relative change 0.0e+00). Edge dims chosen (confirmatory): 128 × 5, 256 × 5. Paper LEACE call fit dtype (confirmatory / hold-out): float64 × 10 / float64 × 10.

**fp32-weight check.**

- Not run.

**Notes.**

- Every arm in a seed is scored on the same queries in the same process, so the contrasts are paired item by item. Accuracy intervals for raw and LEACE-full can differ in the second decimal although the item-level predictions are identical, because each arm's accuracy bootstrap has its own RNG offset.
- The paper's LEACE call fits in float32. On the 7B models torch 2.5.1's CPU `linalg.eigh` fails for that call ("Argument 8 has illegal value"; the float32 workspace size is not exactly representable once the hidden size passes about 2,900). For those seeds the same call is repeated in float64; the dtype used is stored per seed (`leace_diag.fit_dtype`). The fit dtype counts are in each model's controls line below. The eraser is the identity either way.
- The hidden size (2,560–4,096) is larger than the number of train rows, so the ZCA covariance is rank-deficient; the pre-registered shrinkage was not changed for that (stated in the addendum before the runs).
- Weights are fp16 as pre-registered. The upstream `HeldOutData` default is `quantize='4bit'`; if the paper's 7B rows used that default, it could account for part of the gap between our accuracies and the paper's. This was not tested.
- Wall-clock estimate of the finished containers: $1.04 at published rates; the Modal billing report is authoritative. Gemma-2 ran with the attention implementation recorded per seed (`attn_implementation`).

![v3b contrasts](figures/v3b_gated_contrasts.png)
