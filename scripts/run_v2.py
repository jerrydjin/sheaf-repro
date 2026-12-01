#!/usr/bin/env python3
"""v2 confirmatory runner. Writes one JSON per seed as soon as it finishes."""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.v2_run import positive_control, run_v2_seed

MODELS = [
    "gpt2",
    "gpt2-medium",
    "EleutherAI/pythia-160m",
    "EleutherAI/pythia-410m",
]


def _json(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    raise TypeError(type(o))


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=_json))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--phase", required=True, choices=["positive", "confirmatory", "random", "holdout", "layers", "all"])
    p.add_argument("--models", default=",".join(MODELS))
    p.add_argument("--out", type=Path, default=ROOT / "runtime" / "v2")
    args = p.parse_args()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    log = args.out / "run_v2.log"
    log.parent.mkdir(parents=True, exist_ok=True)

    phases = ["positive", "confirmatory", "random", "holdout", "layers"] if args.phase == "all" else [args.phase]
    with log.open("a") as fh:
        for phase in phases:
            fh.write(f"\n== {phase} ==\n")
            fh.flush()
            if phase == "positive":
                t0 = time.time()
                row = positive_control(0)
                row["elapsed_s"] = time.time() - t0
                _write(args.out / "positive_control.json", row)
                fh.write(f"positive {row['accuracies']}\n")
                continue
            if phase == "layers":
                _layers(models[0] if models else "gpt2", args.out, fh)
                continue
            if phase == "confirmatory":
                seeds, random_weights, sweep = list(range(10)), False, True
            elif phase == "random":
                seeds, random_weights, sweep = list(range(10)), True, False
            else:
                seeds, random_weights, sweep = list(range(100, 110)), False, True
            for model in models:
                for seed in seeds:
                    dest = args.out / phase / f"{model.replace('/', '_')}__seed{seed}.json"
                    if dest.exists():
                        fh.write(f"skip {dest.name}\n")
                        continue
                    t0 = time.time()
                    try:
                        row = run_v2_seed(
                            model=model,
                            seed=seed,
                            random_weights=random_weights,
                            do_sweep=sweep,
                            do_shuffle=(phase == "confirmatory" and seed < 5),
                        )
                        row["elapsed_s"] = time.time() - t0
                        row["phase"] = phase
                        _write(dest, row)
                        fh.write(
                            f"ok {model} seed {seed} M={row['accuracies']['M']:.3f} "
                            f"B3f={row['accuracies']['B3_full']:.3f} edge={row['chosen_edge_dim']} "
                            f"{row['elapsed_s']:.0f}s\n"
                        )
                    except Exception:
                        err = traceback.format_exc()
                        _write(args.out / phase / f"FAIL_{model.replace('/', '_')}__seed{seed}.json", {"error": err})
                        fh.write(f"FAIL {model} seed {seed}\n{err}\n")
                    fh.flush()


def _layers(model: str, out: Path, fh):
    """GPT-2, seed 0, authors' edge dim, every layer. One model load."""
    import gc
    import numpy as np
    import torch
    from harness.encode_model import model_depth
    from harness.v2_run import (
        EPS_FRAC,
        K,
        _apply_zca,
        _h0,
        _rows,
        _score,
        _zca_parts,
        config_sha256,
    )
    from harness.v2_stats import eval_mask, item_bootstrap_diffs, mcnemar_exact
    from utils.model_io import load_causal_model, pooled_hidden_states
    from utils.retrieval import HeldOutConfig, HeldOutRetrieval, make_train_pairs

    cfg = HeldOutConfig(model=model, n_facts=500, seed=0, quantize="none", k=K)
    data = HeldOutRetrieval.from_args(cfg)
    pair_a, pair_b = make_train_pairs(data.facts, data.train_ids)
    train_exprs = [p for i in data.train_ids for p in data.facts[i]["expressions"]]
    lists = [pair_a, pair_b, train_exprs, data.centroid_prompts, data.query_prompts]
    lm, tok = load_causal_model(model, quantize="none")
    nL = model_depth(lm)
    q_ids = data.split["query_fact_id"]
    c_ids = data.split["centroid_fact_id"]
    hard = data.hard_restrict
    ev = eval_mask(len(q_ids), hard)
    layers = []
    pool = dict(max_length=64, fp32_pool=True)
    for layer in range(nL):
        blocks = [
            pooled_hidden_states(lm, tok, t, layer, batch_size=4, **pool).numpy()
            for t in lists
        ]
        stacked = np.concatenate(blocks[2:], axis=0)
        prompts = train_exprs + data.centroid_prompts + data.query_prompts
        # One concatenation. A comprehension that concatenates per prompt retains
        # a full copy per row and OOMs at n_facts=500.
        prompt_to = {p: stacked[i] for i, p in enumerate(prompts)}
        H_a, H_b, cent, qry = blocks[0], blocks[1], blocks[3], blocks[4]
        basis = _h0(H_a, H_b, 128)
        H_tr = _rows(data.facts, data.train_ids, prompt_to)
        mean, W, P, eps = _zca_parts(H_tr, K)
        qz, cz = _apply_zca(qry, mean, W), _apply_zca(cent, mean, W)
        acc_m, cor_m, _ = _score(qry, cent, q_ids, c_ids, hard, basis)
        acc_f, cor_f, _ = _score(qz, cz, q_ids, c_ids, hard, None)
        acc_k, cor_k, _ = _score(qz, cz, q_ids, c_ids, hard, P)
        layers.append({
            "layer": layer,
            "accuracies": {"M_authors": acc_m, "B3_full": acc_f, "B3_20": acc_k},
            "mcnemar_B3_full_vs_M": mcnemar_exact(cor_f, cor_m, ev),
            "mcnemar_M_vs_B3_20": mcnemar_exact(cor_m, cor_k, ev),
            "eps": eps,
        })
        del blocks, H_tr, qz, cz
        gc.collect()
        fh.write(f"layer {layer} M={acc_m:.3f} B3f={acc_f:.3f}\n")
        fh.flush()
    del lm
    torch.cuda.empty_cache()
    payload = {
        "protocol": "v2_layers",
        "model": model,
        "seed": 0,
        "edge_dim": 128,
        "config_sha256": config_sha256({"phase": "layers", "model": model, "seed": 0, "edge_dim": 128}),
        "frozen_sha256": config_sha256(),
        "n_layers": nL,
        "layers": layers,
        "note": "Authors edge dim 128, no validation sweep. Multiplicity family is separate from P1-P3.",
    }
    dest = out / "layers_gpt2_seed0.json"
    dest.write_text(json.dumps(payload, indent=2))
    fh.write(f"wrote {dest}\n")


if __name__ == "__main__":
    main()