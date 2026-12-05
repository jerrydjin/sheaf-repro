"""v3 constants with no heavy imports (shared by harness/v3_run.py, modal_v3/app.py, scripts/aggregate_v3.py)."""
from __future__ import annotations

from typing import Any, Dict

PREREG_V3_COMMIT = "99407f9ee45c5f68cd59c74db1ca7b29cf951113"

MODELS: Dict[str, Dict[str, Any]] = {
    "microsoft/phi-2": {
        "label": "Phi-2",
        "revision": "810d367871c1d460086d9f82db8696f2e0a0fcd0",
        "paper": {"Full": 69.1, "H0_20D": 87.1, "LEACE_full": 69.1, "delta": 18.0},
    },
    "mistralai/Mistral-7B-v0.1": {
        "label": "Mistral-7B",
        "revision": "27d67f1b5f57dc0953326b2601d68371d40ea8da",
        "paper": {"Full": 77.7, "H0_20D": 87.1, "LEACE_full": 77.7, "delta": 9.4},
    },
    "allenai/OLMo-2-1124-7B": {
        "label": "OLMo-2-7B",
        "revision": "7df9a82518afdecae4e8c026b27adccc8c1f0032",
        "paper": {"Full": 81.3, "H0_20D": 82.8, "LEACE_full": 81.3, "delta": 1.5},
    },
    "Qwen/Qwen2.5-7B": {
        "label": "Qwen-2.5-7B",
        "revision": "d149729398750b98c0af14eb82c78cfe92750796",
        "paper": {"Full": 49.4, "H0_20D": 64.1, "LEACE_full": 49.4, "delta": 14.7},
    },
}
# v3b (docs/PREREG_v3b_gated.md): the three gated Table 2 models. Kept out of MODELS so the v3 config hash is unchanged.
PREREG_V3B_FILE_COMMIT = "4b04eb0dced1077040fefefedf1767e65e19d4ff"
# The paper's LEACE-full is taken equal to Full (stated assumption in the addendum); delta = H0_20D - Full.
MODELS_V3B: Dict[str, Dict[str, Any]] = {
    "google/gemma-2-9b": {
        "label": "Gemma-2-9B",
        "revision": "33c193028431c2fde6c6e51f29e6f17b60cbfac6",
        "paper": {"Full": 54.4, "H0_20D": 77.9, "LEACE_full": 54.4, "delta": 23.5},
    },
    "meta-llama/Llama-2-7b-hf": {
        "label": "Llama-2-7B",
        "revision": "01c7f73d771dfac7d292323805ebc428287df4f9",
        "paper": {"Full": 68.2, "H0_20D": 80.4, "LEACE_full": 68.2, "delta": 12.2},
    },
    "meta-llama/Meta-Llama-3-8B": {
        "label": "Llama-3-8B",
        "revision": "8cde5ca8380496c9a6cc7ef3a8b46a0372a1d920",
        "paper": {"Full": 72.7, "H0_20D": 88.0, "LEACE_full": 72.7, "delta": 15.3},
    },
}
ALL_MODELS: Dict[str, Dict[str, Any]] = {**MODELS, **MODELS_V3B}

CONFIRMATORY = list(range(10))
HOLDOUT = list(range(100, 110))
PAPER_SEED = 42
SHUFFLE_SEEDS = frozenset(range(5))

# v2 offsets for the three rule contrasts, then the LEACE contrasts as in harness/leace_v2.py.
BOOT_OFFSETS = {
    "M_minus_B3_20": 0,
    "B3_full_minus_M": 17,
    "M_minus_B0": 29,
    "M_minus_LEACE_full": 41,
    "M_authors_minus_LEACE_full": 43,
    "B3_full_minus_LEACE_full": 53,
    "LEACE_full_minus_B0": 67,
    "M_minus_LEACE_20": 89,
}
ARMS = ("M", "M_authors", "B0", "B3_full", "B3_20", "LEACE_full", "LEACE_20")
