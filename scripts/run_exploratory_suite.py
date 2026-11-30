#!/usr/bin/env python3
"""Generalization sweep, B3 ablations, layer curve (exploratory; CPU OK)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.layer_curve import run_layer_curve
from harness.run_seed import run_one_seed
from harness.stats import summarize_seeds

MODELS = [
    "gpt2",
    "gpt2-medium",
    "EleutherAI/pythia-160m",
    "EleutherAI/pythia-410m",
]
SEEDS = [0, 1, 2, 3, 4]
WHITEN_FRACS = [0.10, 0.25, 0.50, 1.0]


def run_model(model: str, n_facts: int, random_weights: bool, seeds, out_dir: Path) -> dict:
    per_seed = []
    failures = []
    for seed in seeds:
        t0 = time.time()
        try:
            row = run_one_seed(
                model=model,
                seed=seed,
                n_facts=n_facts,
                random_weights=random_weights,
                bootstrap_samples=500,
            )
            row["elapsed_s"] = time.time() - t0
            per_seed.append(row)
        except Exception:
            failures.append({"seed": seed, "error": traceback.format_exc()})
    acc = summarize_seeds([{a: r[a]["accuracy"] for a in "M,B0,B1,B2,B3".split(",")} for r in per_seed]) if per_seed else {}
    tag = "random" if random_weights else "pretrained"
    slug = model.replace("/", "_")
    path = out_dir / f"generalization_{slug}_{tag}.json"
    payload = {
        "model": model,
        "random_weights": random_weights,
        "n_facts": n_facts,
        "seeds": seeds,
        "per_seed": per_seed,
        "accuracy_mean_sd": acc,
        "failures": failures,
        "compute_note": "CPU; n_facts=500",
    }
    path.write_text(json.dumps(payload, indent=2, default=_json))
    return payload


def run_ablations_gpt2(n_facts: int, out_dir: Path) -> dict:
    seed = 0
    ablations = {"model": "gpt2", "seed": seed, "n_facts": n_facts}
    # (b) train fraction
    frac_rows = []
    for frac in WHITEN_FRACS:
        row = run_one_seed(
            model="gpt2",
            seed=seed,
            n_facts=n_facts,
            whitening_train_frac=frac,
            include_eps_test_grid=True,
            include_wpca20=True,
            bootstrap_samples=500,
        )
        frac_rows.append(
            {
                "whitening_train_frac": frac,
                "B3": row["B3"]["accuracy"],
                "M": row["M"]["accuracy"],
                "B3_WPCA20": row.get("B3_WPCA20", {}).get("accuracy"),
                "eps_test_grid": row.get("B3_eps_test_grid"),
            }
        )
    ablations["whitening_train_frac_sweep"] = frac_rows
    path = out_dir / "ablations_b3_gpt2.json"
    path.write_text(json.dumps(ablations, indent=2, default=_json))
    return ablations


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n-facts", type=int, default=500)
    p.add_argument("--out-dir", type=Path, default=ROOT / "runtime" / "exploratory")
    p.add_argument("--skip-random", action="store_true")
    p.add_argument("--only", default=None, help="comma model ids to run")
    args = p.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = {"started_utc": ts, "n_facts": args.n_facts, "models": {}}

    models = MODELS
    if args.only:
        models = [m.strip() for m in args.only.split(",")]

    for model in models:
        summary["models"][model] = {
            "pretrained": run_model(model, args.n_facts, False, SEEDS, args.out_dir),
        }
        if not args.skip_random:
            summary["models"][model]["random_weights"] = run_model(
                model, args.n_facts, True, SEEDS, args.out_dir
            )

    summary["ablations_b3"] = run_ablations_gpt2(args.n_facts, args.out_dir)
    summary["layer_curve_gpt2"] = run_layer_curve("gpt2", seed=0, n_facts=args.n_facts, bootstrap_samples=200)

    out = args.out_dir / f"exploratory_summary_{ts}.json"
    out.write_text(json.dumps(summary, indent=2, default=_json))
    print(json.dumps({"written": str(out)}, indent=2))
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_figures.py"), str(out)], check=False)


def _json(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    raise TypeError(type(o))


if __name__ == "__main__":
    main()