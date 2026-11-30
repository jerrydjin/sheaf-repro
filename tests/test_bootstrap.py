import numpy as np
import pytest

from reprokit._hot import bootstrap_means
from reprokit.stats.bootstrap import bootstrap_ci, vectorized_bootstrap_means


def test_bootstrap_ci_matches_mean():
    x = np.linspace(0.0, 1.0, 50)
    mean, lo, hi = bootstrap_ci(x, n_boot=500, seed=0)
    assert lo <= mean <= hi
    assert abs(mean - x.mean()) < 1e-9


def test_vectorized_bootstrap_shape():
    x = np.arange(100.0)
    boot = vectorized_bootstrap_means(x, n_boot=256, seed=1)
    assert boot.shape == (256,)


@pytest.mark.benchmark(group="bootstrap")
def test_bootstrap_throughput(benchmark):
    rng = np.random.default_rng(0)
    x = rng.normal(size=2048)
    benchmark(vectorized_bootstrap_means, x, 2000, 42)


def test_rust_fallback_or_extension():
    x = np.arange(64.0)
    boot = bootstrap_means(x, 128, 7)
    assert boot.shape == (128,)
