"""v4 constants (docs/PREREG_v4_real_leace.md). No heavy imports."""
from __future__ import annotations

from harness.v3_config import ALL_MODELS, CONFIRMATORY, HOLDOUT

# Paper Table 2 (H0 20D - LEACE-full), GPT-2 from docs/PREREG_v2.md; the other seven from harness/v3_config.py.
PAPER_DELTA = {
    "gpt2": 85.3 - 43.1,
    **{m: v["paper"]["delta"] for m, v in ALL_MODELS.items()},
}
PAPER_MEAN_DELTA_PP = 17.1
MARGIN_PP = 5.0
MODELS_V4 = [
    "gpt2",
    "microsoft/phi-2",
    "mistralai/Mistral-7B-v0.1",
    "allenai/OLMo-2-1124-7B",
    "Qwen/Qwen2.5-7B",
    "google/gemma-2-9b",
    "meta-llama/Llama-2-7b-hf",
    "meta-llama/Meta-Llama-3-8B",
]
REVISIONS = {"gpt2": None, **{m: v["revision"] for m, v in ALL_MODELS.items()}}
SEEDS = {"confirmatory": CONFIRMATORY, "holdout": HOLDOUT}
ARMS_V4 = (
    "M_authors", "B0", "LEACE_full",
    "LEACE_pair_full", "LEACE_pair_20", "LEACE_canon_full", "LEACE_rel_full",
)
# New offsets, disjoint from v2/v3 (harness/v3_config.BOOT_OFFSETS).
BOOT_OFFSETS_V4 = {
    "M_authors_minus_LEACE_pair_full": 101,  # primary
    "M_authors_minus_LEACE_full": 43,  # same offset as v3, for parity with the paper's (identity) arm
    "LEACE_pair_full_minus_B0": 107,
    "M_authors_minus_LEACE_pair_20": 109,
    "M_authors_minus_LEACE_canon_full": 113,
    "M_authors_minus_LEACE_rel_full": 127,
}
PRIMARY = "M_authors_minus_LEACE_pair_full"
# Erasure validity thresholds (pre-registered).
MAX_CLASS_MEAN_GAP_AFTER = 1e-3
MAX_PROBE_ACC_AFTER = 0.55  # out-of-sample probe, unit tests only
# Fit-row probe: training log-loss after erasure >= constant log-loss - this tolerance (pre-registered, amendment A1).
PROBE_LOGLOSS_TOL = 1e-3
