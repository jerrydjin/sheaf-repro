# Pre-registration addendum v3b: the three gated Table 2 models

Written and committed **before** any v3b GPU job. It extends `docs/PREREG_v3_table2.md` (v3, committed at `99407f9ee45c5f68cd59c74db1ca7b29cf951113`), which extends `docs/PREREG_v2.md` (`e538e902e8ede4a576880632dab4c8306b904f01`), to the last three of the paper's eight Table 2 architectures. v1, v2 and v3 and their verdicts are unchanged and stay on record. Nothing in them is re-scored. No v3b number has been seen when this file is committed.

## Why

v3 ran Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B. Gemma-2-9B, Llama-2-7B and Llama-3-8B are gated on Hugging Face. The account `jerrydjin` has since requested access to all three.

## Access state when this file was written (5 Dec 2026, UTC, authenticated `HEAD` of `config.json` and the model API)

| Model | Access |
| --- | --- |
| `google/gemma-2-9b` | granted (HTTP 200) |
| `meta-llama/Llama-2-7b-hf` | **pending** (HTTP 403, "awaiting a review from the repo authors") |
| `meta-llama/Meta-Llama-3-8B` | **pending** (HTTP 403, "awaiting a review from the repo authors") |

The rules below cover all three. Only models whose access is granted are run. A model that is not run is reported as `not_run_no_access`, never as a result. The run command for the pending models is the same code with the same pins (see "Rerun").

## Models, pinned revisions

| Model | Hugging Face id | Revision (commit) | Paper Table 2: Full / H⁰ 20D / LEACE-full / Δ |
| --- | --- | --- | --- |
| Gemma-2-9B | `google/gemma-2-9b` | `33c193028431c2fde6c6e51f29e6f17b60cbfac6` | 54.4 / 77.9 / 54.4 / +23.5 |
| Llama-2-7B | `meta-llama/Llama-2-7b-hf` | `01c7f73d771dfac7d292323805ebc428287df4f9` | 68.2 / 80.4 / 68.2 / +12.2 |
| Llama-3-8B | `meta-llama/Meta-Llama-3-8B` | `8cde5ca8380496c9a6cc7ef3a8b46a0372a1d920` | 72.7 / 88.0 / 72.7 / +15.3 |

Revisions are the `sha` returned by the Hugging Face model API on 5 Dec 2026 (the Gemma commit was last modified 2024-08-07, Llama-2 2024-04-17, Llama-3 2024-09-27). Δ is the paper's H⁰ 20D − LEACE-full.

**Stated assumption.** The Full and H⁰ 20D values were supplied to this run; a separate LEACE-full value for these three models was not. The paper's LEACE-full column equals its Full column on the four models of v3, and the authors' eraser is the identity (`docs/LEACE.md`), so LEACE-full is taken equal to Full here and Δ = H⁰ 20D − Full. This has not been checked against the paper's table for these three rows. It only affects the descriptive paper comparison, not any decision rule.

## Protocol

Identical to v3 (`docs/PREREG_v3_table2.md`, "Protocol"): CounterFact 500 facts at `azhx/counterfact` `c01c413f856ee38f5c080c9fc5e87aff478e2ff9`, 70/30 split by fact, hard same-relation cosine retrieval, mean pool over non-pad tokens in fp32, `max_length=64`, batch size 8, layer ⌊0.67 L⌋ indexed as `hidden_states[layer]`, k = 20. Arms M, M_authors, B0, B3_full, B3_20, LEACE_full, LEACE_20, all paired in one process, with the same edge-dim rule and the same bootstrap RNG offsets. Same software pins: `torch==2.5.1`, `transformers==4.47.1`, `accelerate==1.1.1`, `datasets==3.1.0`, `concept-erasure==0.2.4`. Same hardware: one A10G (24 GB) per container.

**Precision.** fp16 weights, fp32 pooling, as v3. If any pooled activation is non-finite, that model is re-run with **bf16** weights and labelled bf16 everywhere. No other fallback. Gemma-2 is known to be fragile in fp16; the bf16 rule above is the pre-registered response, and it is triggered only by non-finite values, not by low accuracy.

**Gemma-2 attention.** `transformers==4.47.1` swaps the default `sdpa` for `eager` attention on Gemma-2 (attention-logit softcapping), so the loader is unchanged and the resolved attention implementation is logged.

**LEACE float64 fallback.** The paper's `fit_leace_eraser` is called in float32. If torch's CPU `eigh` fails (as it did for hidden size ≥ 3584 in v3), the same call is repeated in float64 and the dtype is recorded per seed (`leace_diag.fit_dtype`). Gemma-2-9B (hidden size 3584) and Llama-3-8B and Llama-2-7B (4096) are expected to need it.

**Known difference, stated in advance.** Gemma, Llama-2 and Llama-3 tokenizers prepend a BOS token, and mean pooling includes it (as in v2 and v3 for the other models that add one). The pooling rule is not changed.

## Seeds

- **Confirmatory:** 0–9.
- **Hold-out:** 100–109.
- **Paper split:** seed 42, one seed per model, reported against the paper, **not** an input to any rule.

## Statistics and decision rules (identical to v3)

Paired item scores, 2000 item-level bootstrap replicates per seed, two-level CI across seeds (5000 outer draws, RNG 2026), exact McNemar pooled over seeds, Holm over 3 contrasts × the number of v3b models actually run (reported, does not replace the CI rule), Cohen's h.

Per model:

- **P2 fails** if B3_full − M has 95% CI lower bound **> 0**.
- **P1 holds** if M − B3_20 has 95% CI lower bound **> 0**.
- **Falsified on this model:** P2 fails on confirmatory seeds 0–9 **and** on hold-out seeds 100–109. **Not falsified:** P2 fails on neither. **Split / inconclusive:** P2 fails on one split only.

**v3b verdict.** It is a *descriptive extension* of v3, and v3's verdict is not re-opened by it. For the models actually run: **consistent with v3** if every one is falsified; **mixed** if at least one is falsified and at least one is not falsified or is inconclusive; **contradicts v3** if none is falsified and at least one is not falsified. A model that does not finish is reported as inconclusive. The combined reading across v2 (GPT-2), v3 and v3b is stated as "falsified on k of the n Table 2 models run", with the models not run named. "Supported" is not reachable (no random-init control; out of scope).

**Paper comparison (reported, not a rule).** As in v3: our B0, M_authors and LEACE_full with 95% CIs (confirmatory and hold-out) against the paper's numbers, CI coverage, a 5-point window (`not_reproduced` if outside), and our M_authors − LEACE_full against the paper's Δ.

## Controls (logged; they can force a label)

- **Shuffled-label control**, every v3b model, seeds 0–4. Any arm's CI entirely above analytic chance forces **inconclusive**.
- **Leakage audit**, every seed. A failure forces **inconclusive**.
- **Smoke test first:** Gemma-2-9B seed 0 on the A10G, checking that the model fits in 24 GB, activations are finite, layer index and hidden size are as expected, and every arm scores, before the full run.
- The v3 pipeline-parity check (GPT-2 seed 0 vs the stored v2 accuracies, 0 items different) used the same code and image and is not repeated.
- Optional fp32-weight check: not run (a 9B model in fp32 does not fit on one A10G).

## Compute and budget

Modal workspace `jerrydjin`, app `sheaf-v3` (separate function, same volume `sheaf-v3-artifacts`, per-model file names so nothing from v3 is touched). This batch is capped at **$12**; jobs are stopped before that. The Hugging Face token reaches the container only as an in-memory Modal secret built at launch; it is never printed or written to a file.

## Rerun for the pending models

`modal run --detach modal_v3/app.py --stage gated` runs every v3b model whose access check passes at launch (finished seeds on the volume are skipped). Then `python scripts/aggregate_v3.py --protocol v3b` and `python scripts/report_v3.py --protocol v3b`.

## Config hash

Every v3b JSON stores `config_sha256` of its frozen config (sorted keys, no results) and both the v3 and v3b prereg commits.

> Note (added after the original run, text above unchanged): the current verdict for the paper's Table-2 headline is in docs/VERDICT.md; the label above is the historical label of this pre-registration.
