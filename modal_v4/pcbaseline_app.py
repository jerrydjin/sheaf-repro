"""Modal runner for v4 PC-removal baseline (docs/PREREG_v4_pcbaseline.md).

One A10G container per model; the model is loaded once and confirmatory seeds 0-9 followed by
hold-out seeds 100-109 run in order. Each seed JSON is written to volume
``sheaf-v4-pcbaseline-artifacts`` as soon as it finishes (reruns skip finished seeds).

    modal run modal_v4/pcbaseline_app.py --stage smoke               # GPT-2 seed 0 only
    modal run --detach modal_v4/pcbaseline_app.py --stage all        # all 8 models, 1 container each
    modal run --detach modal_v4/pcbaseline_app.py --stage model:gpt2 # single model from the 8

Gated models need HF_TOKEN in the local environment; it reaches the container only as an in-memory
secret and is never printed. Uses only its own app name and volume.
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

CAPS_USD = {
    "gpt2": 0.08,
    "microsoft/phi-2": 0.25,
    "mistralai/Mistral-7B-v0.1": 0.72,
    "allenai/OLMo-2-1124-7B": 0.72,
    "Qwen/Qwen2.5-7B": 0.72,
    "google/gemma-2-9b": 0.72,
    "meta-llama/Llama-2-7b-hf": 0.72,
    "meta-llama/Meta-Llama-3-8B": 0.72,
}
MAX_CAP_USD = max(CAPS_USD.values())
SEEDS_PC = {
    "confirmatory": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    "holdout": [100, 101, 102, 103, 104, 105, 106, 107, 108, 109],
}


def _timeout_for_cap(cap_usd: float) -> int:
    return int(cap_usd / USD_PER_HOUR * 3600 * 1.25) + 600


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
vol = modal.Volume.from_name("sheaf-v4-pcbaseline-artifacts", create_if_missing=True)
app = modal.App("sheaf-v4-pcbaseline", image=image)


def _log(path: pathlib.Path, msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        fh.write(line + "\n")


@app.function(
    gpu=GPU,
    cpu=CPU,
    memory=MEM_MB,
    timeout=_timeout_for_cap(MAX_CAP_USD),
    volumes={"/out": vol},
    retries=0,
    secrets=_SECRETS,
)
def run_model(model: str, plan: list[list], cap_usd: float) -> dict:
    """Run planned PC-baseline seeds for one model within ``cap_usd``."""
    import traceback

    if model not in CAPS_USD:
        raise ValueError(f"model {model!r} not in allowed v4 models {list(CAPS_USD)}")

    sys.path.insert(0, "/repo")
    sys.path.insert(0, "/repo/vendor/gluing-lc")
    sys.path.insert(0, "/repo/vendor/gluing-lc/experiments")
    import importlib.metadata as md

    import torch

    from harness.v3_run import NonFiniteActivations, load_model
    from harness.v4_config import REVISIONS
    from harness.v4_pcbaseline import run_pcbaseline_seed

    t_start = time.time()
    tag = model.replace("/", "_")
    log = pathlib.Path(f"/out/v4pc/logs/{tag}.log")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    _log(
        log,
        f"start model={model} revision={REVISIONS.get(model)} gpu={gpu_name} "
        f"cap_usd={cap_usd:.2f} plan={plan}",
    )
    versions = {
        p: md.version(p)
        for p in ("torch", "transformers", "datasets", "concept-erasure", "numpy", "scikit-learn")
    }

    done: list[int] = []
    failed: list[dict] = []
    stopped_budget = False

    pending = [
        (seed, phase)
        for seed, phase in plan
        if not pathlib.Path(f"/out/v4pc/{phase}/{tag}__seed{seed}.json").exists()
    ]
    lm, tok = None, None
    if pending:
        lm, tok = load_model(model, REVISIONS.get(model), torch.float16)
        _log(log, f"loaded in {time.time() - t_start:.0f}s")

    for seed, phase in plan:
        dest = pathlib.Path(f"/out/v4pc/{phase}/{tag}__seed{seed}.json")
        if dest.exists():
            _log(log, f"skip {phase} seed {seed} (exists)")
            done.append(seed)
            continue
        est_cost = (time.time() - t_start) / 3600 * USD_PER_HOUR
        if est_cost > cap_usd:
            _log(
                log,
                f"STOP budget cap before {phase} seed {seed}: "
                f"est_cost=${est_cost:.4f} > cap=${cap_usd:.2f}",
            )
            stopped_budget = True
            break
        t0 = time.time()
        try:
            row = run_pcbaseline_seed(lm, tok, model=model, seed=seed)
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
        a = row["accuracies"]
        ep = row["erasure"]["LEACE_pair_full"]
        dg = row["diagnostics"]
        _log(
            log,
            f"ok {phase} seed {seed} n_eval={row['n_eval']} "
            + " ".join(f"{k}={a[k]:.4f}" for k in a)
            + f" pair_gap_after={ep['class_mean_gap_rel_after']:.2e}"
            + f" pc1_var={dg['pc1_xp_var_share']:.3f}"
            + f" {row['elapsed_s']:.0f}s",
        )
        done.append(seed)

    wall = time.time() - t_start
    summary = {
        "model": model,
        "gpu": gpu_name,
        "done": done,
        "n_failed": len(failed),
        "stopped_budget": stopped_budget,
        "wall_s": wall,
        "est_cost_usd": wall / 3600 * USD_PER_HOUR,
        "cap_usd": cap_usd,
    }
    _log(log, "summary " + json.dumps(summary))
    jobs_path = pathlib.Path("/out/v4pc/jobs.jsonl")
    jobs_path.parent.mkdir(parents=True, exist_ok=True)
    with jobs_path.open("a") as fh:
        fh.write(json.dumps(summary) + "\n")
    vol.commit()
    return summary | {"failed": failed}


def _plan() -> list[list]:
    return (
        [[s, "confirmatory"] for s in SEEDS_PC["confirmatory"]]
        + [[s, "holdout"] for s in SEEDS_PC["holdout"]]
    )


@app.local_entrypoint()
def main(stage: str = "smoke"):
    from harness.v4_config import MODELS_V4

    if stage == "smoke":
        jobs = [("gpt2", [[0, "confirmatory"]], CAPS_USD["gpt2"])]
    elif stage == "all":
        jobs = [(m, _plan(), CAPS_USD[m]) for m in MODELS_V4]
    elif stage.startswith("model:"):
        model = stage.split(":", 1)[1]
        if model not in MODELS_V4:
            raise SystemExit(f"unknown model {model!r}; expected one of {MODELS_V4}")
        jobs = [(model, _plan(), CAPS_USD[model])]
    else:
        raise SystemExit(f"unknown stage {stage!r}; expected 'smoke', 'all', or 'model:<name>'")

    for r in run_model.starmap(jobs, return_exceptions=True, order_outputs=False):
        print(json.dumps(r, default=str)[:4000], flush=True)
