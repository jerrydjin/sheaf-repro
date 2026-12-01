"""The paper's LEACE labels (train rows vs a row permutation of themselves) carry no linear concept,
so concept-erasure's eraser is the identity; a real mean-shift concept is erased."""
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("concept_erasure")

from harness.paths import EXPERIMENTS, VENDOR  # noqa: E402

sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(EXPERIMENTS))
from concept_erasure import LeaceFitter  # noqa: E402
from utils.leace import fit_leace_eraser  # noqa: E402


def test_paper_leace_labels_give_identity_eraser():
    rng = np.random.default_rng(0)
    X = torch.from_numpy(rng.normal(size=(600, 64)).astype(np.float32) * 3 + 1)
    eraser = fit_leace_eraser(X, seed=3)
    Y = rng.normal(size=(50, 64)).astype(np.float32)
    out = eraser(torch.from_numpy(Y)).numpy()
    assert np.allclose(out, Y, atol=1e-6)


def test_real_concept_is_erased():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(600, 64)).astype(np.float32)
    z = np.repeat([0, 1], 300)
    X[z == 1, 5] += 4.0
    eraser = LeaceFitter.fit(torch.from_numpy(X), torch.from_numpy(z).long()).eraser
    out = eraser(torch.from_numpy(X)).numpy()
    gap = out[z == 1].mean(0) - out[z == 0].mean(0)
    assert np.abs(gap).max() < 1e-3
    assert np.abs(out - X).max() > 1.0
