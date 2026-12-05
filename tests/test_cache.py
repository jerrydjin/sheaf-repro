import numpy as np

from reprokit.cache.activations import ActivationCache, cache_key, inputs_digest


def test_cache_roundtrip(tmp_path):
    cache = ActivationCache(root=tmp_path)
    texts = ["a", "b"]
    key = cache_key(
        model="dummy",
        revision="main",
        layer=10,
        inputs_digest=inputs_digest(texts),
        dtype="float32",
    )
    arr = np.arange(12, dtype=np.float32).reshape(3, 4)
    cache.store_numpy(key, arr)
    loaded = cache.load_numpy(key)
    assert np.allclose(arr, loaded)
