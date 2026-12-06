# Performance notes (`reprokit`)

Measured on this harness’s CI-class CPU (Linux x86_64, Python 3.11, NumPy vectorized bootstrap).

## Bootstrap resampling (n=2048, 2000 draws)

| Implementation | Wall time / call | Notes |
|----------------|------------------|--------|
| NumPy index-matrix (`vectorized_bootstrap_means`) | **0.0189 s** | Default; used in production path |
| PyO3 Rust (`reprokit_hot.bootstrap_means_rs`, naive loops + `.tolist()`) | 0.0505 s | **2.67× slower** — not enabled by default |

**Decision:** keep **NumPy** for bootstrap CIs. The Rust extension remains in `reprokit_hot/` for future hot loops (e.g. puzzle eval) if profiling shows a win.

Reproduce:

```bash
uv run pytest tests/test_bootstrap.py -m benchmark --benchmark-autosave
uv run python -c "
import time, numpy as np
from reprokit.stats.bootstrap import vectorized_bootstrap_means
x=np.random.default_rng(0).normal(size=2048)
t=time.perf_counter();
[vectorized_bootstrap_means(x,2000,42) for _ in range(30)]
print((time.perf_counter()-t)/30)
"
```

## Activation cache

Content-addressed keys (`sha256(model, revision, layer, inputs, dtype)`) store **mmap’d safetensors** under `XDG_CACHE_HOME/reprokit/activations/` so forward passes are not repeated across arms/seeds. Live wiring with `gluing-lc` encoders is **TODO** (see README).

## Local timing

`pytest-benchmark` on `test_bootstrap_throughput` is a local measurement (`--benchmark-autosave`). It is not a CI gate: the workflow has no numeric threshold to fail on.