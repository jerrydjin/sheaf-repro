---
license: mit
tags:
  - reproducibility
  - evaluation-harness
  - neurips-2026-ml-intern-repro
  - sheaf-repro
---

# reprokit

Open-artifact CPU replay and shared reproduction/evaluation harness built for the
[sheaf-repro](https://github.com/jerrydjin/sheaf-repro) reproduction of Grant and Wang
([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), NeurIPS 2026 ML Intern Repro
hackathon).

## What `reprokit` does

- **CPU summary replay (`reprokit run sheaf --backend cpu --mode ...`)**: loads stored
  runtime summary JSON files for four modes:
  - `v2` (`runtime/v2/summary.json`, 4 models: GPT-2, GPT-2 Medium, Pythia-160M,
    Pythia-410M; prints stored paired `B3_full - M` 95% CIs).
  - `table2` (`runtime/v2/summary.json`, `runtime/v3_table2/summary.json`, and
    `runtime/v3b_gated/summary.json`; prints stored `B3_full - M` 95% CIs for all 8
    Table 2 models).
  - `pretrained` (`runtime/results/whitening_harness_20261130T090037Z.json`; replays the
    v1 GPT-2 5-seed result).
  - `random_weights` (`runtime/results/whitening_harness_20261130T091420Z.json`; replays
    the v1 random-init control).
- **Shared harness primitives (`reprokit/`)**:
  - YAML config and pre-registered rule evaluation (`reprokit.config`, `reprokit.verdict`).
  - Vectorized bootstrap and exact McNemar statistics (`reprokit.stats`), with an
    optional PyO3/Rust acceleration crate (`reprokit_hot/`, fallback to NumPy when not
    compiled).
  - Content-addressed activation cache (`reprokit.cache.activations`).
  - Modal GPU cost estimator and spend-cap ledger (`reprokit.backends.cost`,
    `reprokit.backends.modal_backend`).
  - Structured JSONL run tracing, manifests, and `py-spy` profiling wrapper
    (`reprokit.trace`, `reprokit.manifest`, `reprokit.profile_cli`).

## What `reprokit` does NOT do

- It does **not** refit models or run transformer forward passes in CPU replay mode.
- It does **not** launch Modal or GPU jobs automatically (`--live` is a placeholder
  that exits non-zero rather than fabricating metrics).
- It does **not** recompute bootstrap CIs from per-item arrays; the CPU replay prints
  the stored summary intervals.
- It does **not** invent missing diagnostics: the v1 and v2 files replayed by `v2` and
  `pretrained` do not store a LEACE accuracy (so `LEACE_preserved_diagnostic_not_run`
  remains explicit) and do not store a leakage-audit record (so `leakage_audit_passed`
  remains unset).

> **Note on bundled summaries:** This staging repo bundles the small summary JSON
> files under `runtime/` because `experiments/sheaf/config.yaml`, `reprokit run sheaf`,
> and `tests/test_sheaf_adapters.py` require them at run time (plus the v4 working-LEACE
> and PC-baseline summaries and `VERDICT.md`). The v2/v3/v3b summaries record historical
> **pre-registered full-state-ZCA P2 rule** outcomes; the repository-wide entry verdict
> (`falsified`, scoped strictly to the paper's Table-2 headline comparison; official-code
> bug [identity-map LEACE] + weak baseline) lives in `VERDICT.md` (`docs/VERDICT.md` in
> the main repository). Large per-seed runtime JSON files (hundreds of MB) are not copied
> here and live under `runtime/` in
> [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## Install and usage

Requires Python 3.11+ (tested on 3.11 in CI).

```bash
uv sync --all-extras --dev

# CPU replay modes
uv run reprokit run sheaf --backend cpu --mode v2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode table2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode pretrained --seeds 0

# Direct module entrypoint
uv run python -m experiments.sheaf.run --mode table2

# Modal cost estimate (offline calculation, does not launch anything)
uv run reprokit estimate --minutes-per-seed 12 --n-seeds 5 --spend-cap 60

# CPU test suite
uv run pytest -q --benchmark-disable \
  tests/test_bootstrap.py tests/test_cache.py tests/test_modal_cost.py \
  tests/test_sheaf_adapters.py tests/test_verdict.py
```

Optional Rust extension (`reprokit_hot/`):

```bash
uv pip install -e .
uv run maturin develop --release -m reprokit_hot/Cargo.toml
uv run python -c "import reprokit_hot; print('rust ok')"
```

## Limits

- Live GPU forward-pass wiring via `gluing-lc` is marked TODO in
  `reprokit/experiment.py`; full GPU runs live in `scripts/` and `modal_v3/` in the
  main repository.
- Additional science-stack tests (`test_v2_stats.py`, `test_v3_aggregate.py`,
  `test_leace_v2.py`) require `transformers` and `concept-erasure` and live in the
  main repository.
- See `REPROKIT.md` (copied from `docs/REPROKIT.md`) and `MANIFEST.json` for the exact
  file inventory and SHA-256 hashes.

## Source

Full repository, pre-registrations, GPU scripts, and per-seed artifacts:
[github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

License: MIT (`LICENSE`).

## Author's note

*(Empty. Jerry writes this section in his own words.)*
