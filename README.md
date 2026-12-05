# sheaf-repro

Independent **whitening-baseline falsification** harness for Sheaf cohomology retrieval ([arXiv:2610.17117](https://arxiv.org/abs/2610.17117)), built on the shared **`reprokit`** library for the [HF NeurIPS 2026 ML Intern Repro hackathon](https://huggingface.co/blog/ml-intern-repro).

Vendored upstream: [`CWRU-AISM/gluing-lc`](vendor/gluing-lc) @ `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`.

## Claim under test

Does **main sheaf \(H^0\) retrieval** (arm **M**) beat simple whitening / PCA baselines (**B0–B3**) on held-out fact recall under **pretrained** weights—and collapse under **random weights** (leakage / trivial structure check)?

## Pre-registered verdict

**Headline (v2): `falsified`**, the label stored in [`runtime/v2/summary.json`](runtime/v2/summary.json) under frozen config `12956d382d43`. That file holds the confirmatory contrasts (`models`) and the hold-out contrasts (`holdout`). It has no leakage-audit record, so replay leaves `leakage_audit_passed` unset. **LEACE** still has no stored accuracy (`LEACE_preserved_diagnostic_not_run`).

**v1** stays on record as **`inconclusive`** ([`runtime/results/whitening_harness_20261130T090037Z.json`](runtime/results/whitening_harness_20261130T090037Z.json)). **B2** there is per-dimension z-score, not LEACE.

## Results (v1, labelled v1)

Numbers below are one-decimal display of `accuracy_mean_sd` in the runtime JSON (fraction × 100). They are not a new run. **B2** is per-dimension z-score. There is no LEACE row: no result file stores one.

| Arm | Pretrained (fact recall %) | Random weights (%) |
|-----|---------------------------|-------------------|
| **M** | 86.5 ± 2.7 | 49.0 ± 2.3 |
| **B0** | 44.7 ± 6.3 | 46.5 ± 1.5 |
| **B1** | 27.3 ± 3.3 | 48.1 ± 1.7 |
| **B2** (z-score) | 72.4 ± 4.5 | 48.9 ± 2.2 |
| **B3** (ZCA full) | 98.1 ± 1.3 | 80.9 ± 2.6 |

The pretrained file's own `results_table` rounds M / B0 / B3 to 86.5 / 44.7 / 98.1 and records verdict `inconclusive`.

Raw JSON: [`runtime/results/whitening_harness_20261130T090037Z.json`](runtime/results/whitening_harness_20261130T090037Z.json), [`runtime/results/whitening_harness_20261130T091420Z.json`](runtime/results/whitening_harness_20261130T091420Z.json).

## One-command repro (CPU smoke — verdict + manifests)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync --dev
uv run reprokit run sheaf --backend cpu --mode v2
uv run reprokit run sheaf --backend cpu --mode pretrained
uv run reprokit run sheaf --backend cpu --mode random_weights
```

`v2` prints `falsified` and the stored B3 full − M paired CIs. `pretrained` and `random_weights` are the v1 replays.

Equivalent experiment entrypoint:

```bash
uv run python experiments/sheaf/run.py --mode v2
```

## Install `reprokit` from Git (for `leela-repro` etc.)

```bash
uv add "reprokit @ git+https://github.com/jerrydjin/sheaf-repro.git@main#subdirectory=."
# or pip:
pip install "git+https://github.com/jerrydjin/sheaf-repro.git"
```

## CLI

```bash
uv run reprokit run <experiment> --seeds 0 1 2 3 4 --backend cpu|modal
uv run reprokit estimate --n-seeds 5 --spend-cap 60
uv run reprokit profile py-spy experiments/sheaf/run.py
```

## Logs & manifests

Each run writes `runs/<experiment>/<mode>/manifest.json` (git SHA, config hash, stage timings) and `trace.jsonl`.

## Performance

See [`docs/PERF.md`](docs/PERF.md) for measured bootstrap throughput (NumPy vs optional Rust).

## TODO (not blocking CPU smoke)

- [ ] Wire live forward-pass path through `vendor/gluing-lc` + content-addressed activation cache (GPU).
- [ ] **LEACE** (`LEACE_preserved_diagnostic_not_run`): `harness/leace_arm.py` is vendored, but no runtime JSON stores an accuracy. Do not fill one in.
- [x] `experiments/sheaf/leakage_audit.py` calls `harness.leakage_audit.audit_train_stats_source`. The published JSON does not record the audit.
- [ ] Modal launch with volume-cached weights (estimates + spend cap are implemented; no paid runs in CI).

## License

MIT (see `LICENSE`). Upstream `gluing-lc` carries its own license in `vendor/gluing-lc/`.

# Sheaf whitening falsification harness

Reproduction and **whitened full-state falsification** for [Sheaf-Theoretic Decomposition of Transformer Representations](https://arxiv.org/abs/2610.17117) (NeurIPS 2026 ML Intern Repro hackathon).

**Targets:** Best falsification, explainer Space (notes only here), open artifact (this repo).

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
| `modal_v3/app.py` | Modal A10G runner for v3 (`--stage parity|smoke|smoke7b|full|fp32`) |
| `scripts/aggregate_v3.py`, `scripts/report_v3.py` | v3 rules → `runtime/v3_table2/summary.json` → docs, README block, Space data |
| `traces/v3_table2/` | v3 run logs (Modal CLI and per-container), redacted |

## Scope

The v2 pre-registration ran 4 models: `gpt2`, `gpt2-medium`, `EleutherAI/pythia-160m` and `EleutherAI/pythia-410m`. Only GPT-2 is one of the paper's 8 Table 2 architectures; the other three are smaller models the paper does not report.

**v3 (the paper's own models).** A pre-registration addendum (`docs/PREREG_v3_table2.md`, committed at `99407f9` before any run) applied the same rule to four more Table 2 models: Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B. Full-state ZCA beats the sheaf on 4 of 4 on both seed splits, by 11.82–21.20 pp; at matched 20D the sheaf wins by 35.16–54.02 pp. v3 verdict: **falsified**. Detail: `docs/V3_TABLE2.md`. With GPT-2 from v2, 5 of the paper's 8 Table 2 models are now covered. The other 3 (Gemma-2-9B, Llama-2-7B, Llama-3-8B) are gated on Hugging Face and have not been run.

<!-- v3:begin -->
## v3: the paper's own Table 2 models

Pre-registration addendum: `docs/PREREG_v3_table2.md`, committed at `99407f9ee45c5f68cd59c74db1ca7b29cf951113` before any v3 GPU job. Built by `scripts/aggregate_v3.py` from the per-seed JSON in `runtime/v3_table2/`.

**v3 verdict: falsified.** Rule outcome: falsified on 4/4 models (confirmatory and hold-out). Per model: Phi-2 **falsified**, Mistral-7B **falsified**, OLMo-2-7B **falsified**, Qwen-2.5-7B **falsified**. "Supported" was not reachable in v3 (no random-init control for these models).

Full ZCA − sheaf is the pre-registered P2 contrast: B3_full − M with the validation-chosen edge dim. P2 fails when its 95% CI lower bound is above 0. Intervals are paired two-level bootstraps over the 10 seeds.

| Model | Split | Full ZCA − sheaf (pp) | Sheaf − ZCA 20D (pp) | Sheaf − raw (pp) | P2 fails | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Phi-2 | Confirmatory 0–9 | +14.51 [13.43, 15.57] | +49.00 [47.35, 50.61] | +14.91 [13.44, 16.40] | yes | **falsified** |
| Phi-2 | Hold-out 100–109 | +14.70 [13.63, 15.75] | +48.23 [46.61, 49.84] | +13.99 [12.45, 15.48] | yes |  |
| Mistral-7B | Confirmatory 0–9 | +12.82 [11.81, 13.85] | +48.57 [46.88, 50.21] | +8.46 [7.08, 9.83] | yes | **falsified** |
| Mistral-7B | Hold-out 100–109 | +12.21 [11.27, 13.18] | +48.33 [46.66, 49.95] | +8.69 [7.30, 10.13] | yes |  |
| OLMo-2-7B | Confirmatory 0–9 | +12.43 [11.47, 13.43] | +52.10 [50.46, 53.75] | +5.27 [3.94, 6.56] | yes | **falsified** |
| OLMo-2-7B | Hold-out 100–109 | +11.82 [10.84, 12.77] | +54.02 [52.38, 55.58] | +4.66 [3.39, 5.91] | yes |  |
| Qwen-2.5-7B | Confirmatory 0–9 | +19.94 [18.63, 21.25] | +37.70 [36.02, 39.38] | +22.96 [21.39, 24.52] | yes | **falsified** |
| Qwen-2.5-7B | Hold-out 100–109 | +21.20 [19.86, 22.57] | +35.16 [33.56, 36.79] | +20.18 [18.63, 21.70] | yes |  |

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

## Claim (row 883)

GPT-2: sheaf \(H^0\) 20D **85.3%** vs full state **43.1%** (hard same-relation CounterFact, \(n_{\text{test}}=150\)).
