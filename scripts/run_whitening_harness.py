#!/usr/bin/env python3
"""
End-to-end Sheaf whitened-baseline falsification harness (arXiv 2610.17117).

Pre-registration v1 (29 Nov 2026). Verdict lines are applied in harness/verdict.py.

Upstream: vendor/gluing-lc @ 3b5f5b613c469ca54efb5a871ae8f3bf03a162d8
Paper Table 2 entry: python experiments/retrieval.py leace --model gpt2
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness.paths import UPSTREAM_COMMIT
from harness.run_seed import run_one_seed
from harness.stats import summarize_seeds
from harness.verdict import apply_verdict


def parse_args():
    p = argparse.ArgumentParser(description="Sheaf whitening falsification harness")
    p.add_argument("--model", default="gpt2")
    p.add_argument("--seeds", default="0,1,2,3,4", help="comma-separated split seeds")
    p.add_argument("--n-facts", type=int, default=500)
    p.add_argument("--smoke", action="store_true", help="fast check: seeds=0, n_facts=120")
    p.add_argument("--random-weights", action="store_true", help="GPT-2 random-init control")
    p.add_argument("--device", default=None)
    p.add_argument("--bootstrap", type=int, default=1000)
    p.add_argument("--output-dir", type=Path, default=ROOT / "runtime" / "results")
    p.add_argument("--log-dir", type=Path, default=ROOT / "logs")
    return p.parse_args()


def main():
    args = parse_args()
    if args.smoke:
        args.seeds = "0"
        args.n_facts = min(args.n_facts, 120)
        args.bootstrap = min(args.bootstrap, 200)

    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = args.log_dir / f"run_{ts}.log"
    failures = []

    per_seed = []
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"upstream_commit={UPSTREAM_COMMIT}\n")
        log.write(f"model={args.model} seeds={seeds} n_facts={args.n_facts}\n")
        log.write(f"started_utc={ts}\n\n")

        for seed in seeds:
            log.write(f"=== seed {seed} ===\n")
            log.flush()
            t0 = time.time()
            try:
                row = run_one_seed(
                    model=args.model,
                    seed=seed,
                    n_facts=args.n_facts,
                    random_weights=args.random_weights,
                    device=args.device,
                    bootstrap_samples=args.bootstrap,
                )
                row["elapsed_s"] = time.time() - t0
                per_seed.append(row)
                log.write(json.dumps(row, indent=2, default=_json_default))
                log.write("\n")
            except Exception:
                err = traceback.format_exc()
                failures.append({"seed": seed, "error": err})
                log.write(f"FAILED seed {seed}:\n{err}\n")

    summary_path = args.output_dir / f"whitening_harness_{ts}.json"
    payload = {
        "protocol": "sheaf_whitening_falsification_v1",
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_repo": "https://github.com/CWRU-AISM/gluing-lc",
        "paper": "arXiv 2610.17117",
        "claim_row": "Neurips-2026-MLIntern-Repro/papers #883",
        "model": args.model,
        "seeds": seeds,
        "n_facts": args.n_facts,
        "random_weights_control": args.random_weights,
        "per_seed": per_seed,
        "failures": failures,
    }

    if per_seed:
        acc_summary = summarize_seeds(
            [{a: r[a]["accuracy"] for a in ["M", "B0", "B1", "B2", "B3"]} for r in per_seed],
        )
        payload["accuracy_mean_sd"] = acc_summary

        m_mean = acc_summary.get("M_mean")
        b0_mean = acc_summary.get("B0_mean")
        b3_mean = acc_summary.get("B3_mean")
        if (
            not args.random_weights
            and m_mean is not None
            and b0_mean is not None
            and b3_mean is not None
        ):
            m_ci = _pooled_ci(per_seed, "M")
            b3_ci = _pooled_ci(per_seed, "B3")
            payload["verdict"] = apply_verdict(m_mean, b0_mean, b3_mean, m_ci, b3_ci)
            payload["results_table"] = _results_table(acc_summary, payload["verdict"])
        elif args.random_weights:
            payload["verdict"] = {
                "note": "Random-weights diagnostic only; primary pre-registered verdict is in docs/RESULTS.md (pretrained GPT-2).",
            }

    summary_path.write_text(json.dumps(payload, indent=2, default=_json_default), encoding="utf-8")
    print(json.dumps({"written": str(summary_path), "n_ok": len(per_seed), "n_fail": len(failures)}, indent=2))
    if failures:
        sys.exit(1)


def _pooled_ci(per_seed, arm: str) -> tuple[float, float, float]:
    lows = [r[arm]["ci_95_low"] for r in per_seed]
    highs = [r[arm]["ci_95_high"] for r in per_seed]
    means = [r[arm]["bootstrap_mean"] for r in per_seed]
    return float(sum(means) / len(means)), float(min(lows)), float(max(highs))


def _results_table(acc_summary, verdict):
    paper = verdict["paper_numbers"]
    ours = verdict["ours_means_across_seeds_pct"]
    return [
        {"arm": "M (H0 20D)", "paper_pct": paper["M_H0_20d"], "ours_mean_pct": round(ours["M"], 1)},
        {"arm": "B0 (Full raw)", "paper_pct": paper["B0_Full"], "ours_mean_pct": round(ours["B0"], 1)},
        {"arm": "B3 (ZCA full)", "paper_pct": None, "ours_mean_pct": round(ours["B3"], 1)},
        {"arm": "verdict", "paper_pct": None, "ours_mean_pct": verdict["verdict"]},
    ]


def _json_default(obj):
    if hasattr(obj, "tolist"):
        return obj.tolist()
    if hasattr(obj, "item"):
        return obj.item()
    raise TypeError(type(obj))


if __name__ == "__main__":
    main()