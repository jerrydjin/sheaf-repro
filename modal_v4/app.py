"""Modal runner for v4 (docs/PREREG_v4_real_leace.md): Table 2 against a LEACE that erases.

One A10G container per model; the model is loaded once and all 20 seeds (confirmatory 0-9, hold-out
100-109) run in order. Each seed JSON is written to the volume ``sheaf-v4-artifacts`` as soon as it
finishes (reruns skip finished seeds).

    modal run modal_v4/app.py --stage smoke             # GPT-2 seed 0
    modal run --detach modal_v4/app.py --stage small    # GPT-2 and Phi-2, all seeds
    modal run --detach modal_v4/app.py --stage large    # the six 7-9B models, all seeds

The gated models need HF_TOKEN in the local environment; it reaches the container only as an
in-memory secret and is never printed. Uses only its own app name and volume.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

import modal

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
GPU = "A10G"
CPU, MEM_MB = 4.0, 32768
# Published Modal rates (5 Dec 2026): A10G $0.99/h, CPU $0.0473/core/h, memory $0.008/GiB/h.
USD_PER_HOUR = 0.99 + CPU * 0.0473 + (MEM_MB / 1024) * 0.008
MAX_HOURS_PER_CONTAINER = 1.25  # hard wall-clock stop, about $1.8 per container

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch==2.5.1", "numpy<2.2", "scipy", "scikit-learn", "tqdm", "transformers==4.47.1",
        "datasets==3.1.0", "accelerate==1.1.1", "concept-erasure==0.2.4", "tyro", "hf_transfer",
    )
    .env({
        "HF_HOME": "/tmp/hf",
        "HF_HUB_ENABLE_HF_TRANSFER": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "OMP_NUM_THREADS": "4",
    })
    .add_local_dir(ROOT / "harness", "/repo/harness")
    .add_local_dir(ROOT / "vendor" / "gluing-lc", "/repo/vendor/gluing-lc", ignore=["**/.git", "**/assets"])
)
_SECRETS = [modal.Secret.from_dict({"HF_TOKEN": os.environ["HF_TOKEN"]})] if os.environ.get("HF_TOKEN") else []
vol = modal.Volume.from_name("sheaf-v4-artifacts", create_if_missing=True)
app = modal.App("sheaf-v4-real-leace", image=image)


def _log(path: pathlib.Path, msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        fh.write(line + "\n")


@app.function(gpu=GPU, cpu=CPU, memory=MEM_MB, timeout=int(MAX_HOURS_PER_CONTAINER * 3600) + 600,
              volumes={"/out": vol}, retries=0, secrets=_SECRETS)
def run_model(model: str, plan: list[list]) -> dict:
    import traceback

    sys.path.insert(0, "/repo")
    sys.path.insert(0, "/repo/vendor/gluing-lc")
    sys.path.insert(0, "/repo/vendor/gluing-lc/experiments")
    import importlib.metadata as md

    import torch

    from harness.v3_run import NonFiniteActivations, load_model
    from harness.v4_config import REVISIONS
    from harness.v4_run import run_v4_seed

    t_start = time.time()
    tag = model.replace("/", "_")
    log = pathlib.Path(f"/out/v4/logs/{tag}.log")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    _log(log, f"start model={model} revision={REVISIONS.get(model)} gpu={gpu_name} plan={plan}")
    lm, tok = load_model(model, REVISIONS.get(model), torch.float16)
    _log(log, f"loaded in {time.time() - t_start:.0f}s")
    versions = {p: md.version(p) for p in ("torch", "transformers", "datasets", "concept-erasure", "numpy", "scikit-learn")}
    done, failed = [], []
    for seed, phase in plan:
        if (time.time() - t_start) / 3600 > MAX_HOURS_PER_CONTAINER:
            _log(log, f"STOP wall-clock cap {MAX_HOURS_PER_CONTAINER}h reached before seed {seed}")
            break
        dest = pathlib.Path(f"/out/v4/{phase}/{tag}__seed{seed}.json")
        if dest.exists():
            done.append(seed)
            continue
        t0 = time.time()
        try:
            row = run_v4_seed(lm, tok, model=model, seed=seed)
        except NonFiniteActivations as exc:
            _log(log, f"NONFINITE seed {seed}: {exc}")
            failed.append({"seed": seed, "error": f"nonfinite: {exc}"})
            break
        except Exception:
            err = traceback.format_exc()
            _log(log, f"FAIL seed {seed}\n{err}")
            failed.append({"seed": seed, "error": err})
            continue
        row.update(elapsed_s=time.time() - t0, phase=phase, gpu=gpu_name, versions=versions)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(row))
        vol.commit()
        a, e = row["accuracies"], row["erasure"]["pair"]
        _log(log, (
            f"ok {phase} seed {seed} n_eval={row['n_eval']} "
            + " ".join(f"{k}={a[k]:.4f}" for k in a)
            + f" gap_after={e['class_mean_gap_rel_after']:.2e} probe_loss={e['probe_train_logloss_after']:.4f}/{e['probe_const_logloss']:.4f}"
            + f" {row['elapsed_s']:.0f}s"
        ))
        done.append(seed)
    wall = time.time() - t_start
    summary = {"model": model, "gpu": gpu_name, "done": done, "n_failed": len(failed), "wall_s": wall,
               "est_cost_usd": wall / 3600 * USD_PER_HOUR}
    _log(log, "summary " + json.dumps(summary))
    with pathlib.Path("/out/v4/jobs.jsonl").open("a") as fh:
        fh.write(json.dumps(summary) + "\n")
    vol.commit()
    return summary | {"failed": failed}


def _plan():
    from harness.v4_config import SEEDS

    return [[s, "confirmatory"] for s in SEEDS["confirmatory"]] + [[s, "holdout"] for s in SEEDS["holdout"]]


@app.local_entrypoint()
def main(stage: str = "smoke"):
    from harness.v4_config import MODELS_V4

    if stage == "smoke":
        jobs = [("gpt2", [[0, "confirmatory"]])]
    elif stage == "small":
        jobs = [(m, _plan()) for m in MODELS_V4[:2]]
    elif stage == "large":
        jobs = [(m, _plan()) for m in MODELS_V4[2:]]
    elif stage.startswith("model:"):
        jobs = [(stage.split(":", 1)[1], _plan())]
    else:
        raise SystemExit(f"unknown stage {stage}")
    for r in run_model.starmap(jobs, return_exceptions=True, order_outputs=False):
        print(json.dumps(r, default=str)[:4000], flush=True)
