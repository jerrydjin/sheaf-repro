"""Model load and activation extraction for any causal LM (+ random init)."""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import numpy as np
import torch

from harness.paths import EXPERIMENTS, VENDOR
import sys

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from utils.model_io import load_causal_model, n_layers, pooled_hidden_states  # noqa: E402

FP32_POOL = dict(max_length=64, fp32_pool=True)


def model_depth(model) -> int:
    try:
        return n_layers(model)
    except ValueError:
        if hasattr(model.config, "num_hidden_layers"):
            return int(model.config.num_hidden_layers)
        raise


def encode_random_model(
    model_name: str,
    text_lists: Sequence[List[str]],
    layer_frac: float = 0.67,
    layer_index: Optional[int] = None,
    batch_size: int = 8,
    device: str = "cpu",
) -> Tuple[List[np.ndarray], int, int]:
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_name)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    config = AutoConfig.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_config(config)
    model.eval().to(device)
    layer = layer_index if layer_index is not None else int(layer_frac * model_depth(model))
    outs = [
        pooled_hidden_states(model, tok, t, layer, batch_size=batch_size, **FP32_POOL).numpy()
        for t in text_lists
    ]
    hidden = int(model.config.hidden_size)
    del model
    torch.cuda.empty_cache()
    return outs, layer, hidden


def encode_pretrained_lists(
    model_name: str,
    text_lists: Sequence[List[str]],
    layer_frac: float = 0.67,
    layer_index: Optional[int] = None,
    batch_size: int = 8,
) -> Tuple[List[np.ndarray], int, int]:
    model, tok = load_causal_model(model_name, quantize="none")
    depth = model_depth(model)
    layer = layer_index if layer_index is not None else int(layer_frac * depth)
    outs = [
        pooled_hidden_states(model, tok, t, layer, batch_size=batch_size, **FP32_POOL).numpy()
        for t in text_lists
    ]
    hidden = int(model.config.hidden_size)
    del model
    torch.cuda.empty_cache()
    return outs, layer, hidden


def pack_prompt_embeddings(
    facts,
    train_ids,
    data,
    outs_train_tr,
    outs_cent,
    outs_qry,
) -> dict:
    train_exprs = [p for i in train_ids for p in facts[i]["expressions"]]
    all_prompts = train_exprs + data.centroid_prompts + data.query_prompts
    H_stack = np.concatenate([outs_train_tr, outs_cent, outs_qry], axis=0)
    return {p: H_stack[i] for i, p in enumerate(all_prompts)}