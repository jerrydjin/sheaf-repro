# sheaf-repro

Independent **whitening-baseline falsification** harness for Sheaf cohomology retrieval ([arXiv:2610.17117](https://arxiv.org/abs/2610.17117)), built on the shared **`reprokit`** library for the [HF NeurIPS 2026 ML Intern Repro hackathon](https://huggingface.co/blog/ml-intern-repro).

Vendored upstream: [`CWRU-AISM/gluing-lc`](vendor/gluing-lc) @ `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`.

## Claim under test

Does **main sheaf \(H^0\) retrieval** (arm **M**) beat simple whitening / PCA baselines (**B0–B3**) on held-out fact recall under **pretrained** weights—and collapse under **random weights** (leakage / trivial structure check)?

## Pre-registered verdict

Rules in [`experiments/sheaf/verdict_prereg.yaml`](experiments/sheaf/verdict_prereg.yaml). **Published verdict: `inconclusive`** — pre-registered success criteria are not met (and/or LEACE arm **B2** / leakage checks are not fully wired); **B3 > M** is **exploratory only** ([`experiments/sheaf/exploratory.yaml`](experiments/sheaf/exploratory.yaml)).

## Results (copied from source artifacts — not re-invented)

| Arm | Pretrained (fact recall %) | Random weights (%) |
|-----|---------------------------|-------------------|
| **M** | 86.5 ± 2.7 | 49.0 ± 2.3 |
| **B0** | 44.7 ± 6.3 | 46.5 ± 1.5 |
| **B1** | 27.3 ± 3.3 | 48.1 ± 1.7 |
| **B2** | 72.4 ± 4.5 | 48.9 ± 2.2 |
| **B3** (whitened PCA) | 98.1 ± 1.3 | 80.9 ± 2.6 |

Exploratory: **B3 − M ≈ 11.7 pp** (pretrained), not part of the pre-registered success definition.

Raw JSON: [`artifacts/results_pretrained.json`](artifacts/results_pretrained.json), [`artifacts/results_random_weights.json`](artifacts/results_random_weights.json).

## One-command repro (CPU smoke — verdict + manifests)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync --dev
uv run reprokit run sheaf --backend cpu --mode pretrained
uv run reprokit run sheaf --backend cpu --mode random_weights
```

Equivalent experiment entrypoint:

```bash
uv run python experiments/sheaf/run.py --mode pretrained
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
- [ ] Full **LEACE** arm **B2** (currently placeholder → inconclusive rule).
- [ ] Implement `experiments/sheaf/leakage_audit.py`.
- [ ] Modal launch with volume-cached weights (estimates + spend cap are implemented; no paid runs in CI).
- [ ] Import remaining harness files from Origin draft `bc-3623d795` (unavailable at build time).

## License

MIT (see `LICENSE`). Upstream `gluing-lc` carries its own license in `vendor/gluing-lc/`.