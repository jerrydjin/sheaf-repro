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

## Claim (row 883)

GPT-2: sheaf \(H^0\) 20D **85.3%** vs full state **43.1%** (hard same-relation CounterFact, \(n_{\text{test}}=150\)).
