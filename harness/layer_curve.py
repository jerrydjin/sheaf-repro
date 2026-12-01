"""Per-layer M vs B3 curve (exploratory, memory-frugal)."""
from __future__ import annotations

import gc
from typing import Any, Dict, List

import numpy as np
import torch

from harness.arms import fit_train_stats, score_full_state, score_sheaf_m
from harness.encode_model import model_depth
from harness.arms import subsample_train_matrix
from harness.paths import EXPERIMENTS, VENDOR
from harness.run_seed import HarnessConfig, _text_lists, _train_split_for_eps
import sys

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from sheafint import fit_h0_pca  # noqa: E402
from utils.model_io import load_causal_model, pooled_hidden_states  # noqa: E402
from utils.retrieval import HeldOutRetrieval  # noqa: E402


def run_layer_curve(
    model: str = "gpt2",
    seed: int = 0,
    n_facts: int = 300,
) -> Dict[str, Any]:
    cfg = HarnessConfig(model=model, n_facts=n_facts, seed=seed, quantize="none")
    data = HeldOutRetrieval.from_args(cfg)
    lists, train_exprs = _text_lists(data)
    q_fact = data.split["query_fact_id"]
    c_fact = data.split["centroid_fact_id"]
    hard = data.hard_restrict

    lm, tok = load_causal_model(model, quantize="none")
    nL = model_depth(lm)
    default = int(0.67 * nL)

    layers_out: List[Dict[str, Any]] = []
    for layer in range(nL):
        pair_a = pooled_hidden_states(
            lm, tok, lists[0], layer, batch_size=4, max_length=64, fp32_pool=True
        ).numpy()
        pair_b = pooled_hidden_states(
            lm, tok, lists[1], layer, batch_size=4, max_length=64, fp32_pool=True
        ).numpy()
        h0 = fit_h0_pca(torch.from_numpy(pair_a), torch.from_numpy(pair_b), k=20, edge_dim=128)
        outs = [
            pooled_hidden_states(lm, tok, t, layer, batch_size=4, max_length=64, fp32_pool=True).numpy()
            for t in lists[2:5]
        ]
        stacked = np.concatenate(outs, axis=0)
        prompts = train_exprs + data.centroid_prompts + data.query_prompts
        prompt_to_row = {p: stacked[i] for i, p in enumerate(prompts)}
        cent, qry = outs[1], outs[2]
        H_tr = subsample_train_matrix(data.facts, data.train_ids, prompt_to_row, 1.0, seed)
        eps_ctx = _train_split_for_eps(data.facts, data.train_ids, prompt_to_row, seed)
        stats = fit_train_stats(H_tr, select_eps_on=eps_ctx)
        m_acc, _ = score_sheaf_m(qry, cent, q_fact, c_fact, hard, h0)
        b3_acc, _ = score_full_state(qry, cent, q_fact, c_fact, hard, "B3", stats)
        layers_out.append({"layer": layer, "M": float(m_acc), "B3": float(b3_acc), "paper_default_layer": default})
        del outs, H_tr, prompt_to_row
        gc.collect()

    del lm
    torch.cuda.empty_cache()
    return {"model": model, "seed": seed, "n_layers": nL, "layers": layers_out}