"""W-PCA 20D (paper Table 12 style) for fair-dimension comparison with M."""
import numpy as np


def wpca20_basis(train_X: np.ndarray, k: int = 20) -> np.ndarray:
    """Mean-centered train data; top-k PCs each scaled by 1/sqrt(lambda). Returns (d, k)."""
    mean = train_X.mean(axis=0)
    centered = train_X - mean
    _, s, vt = np.linalg.svd(centered, full_matrices=False)
    n = max(train_X.shape[0] - 1, 1)
    lambdas = (s[:k] ** 2) / n
    components = vt[:k].T.astype(np.float32)
    scale = (1.0 / np.sqrt(lambdas + 1e-12)).astype(np.float32)
    return components * scale, mean.astype(np.float32)