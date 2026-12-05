"""Modal runner for the v3 pre-registration (docs/PREREG_v3_table2.md).

One A10G (24 GB) container per model. The model is loaded once, then every seed runs in order and its
JSON is written to the volume ``sheaf-v3-artifacts`` as soon as it finishes (reruns skip finished seeds).

    modal run modal_v3/app.py --stage parity      # GPT-2 seed 0 vs the stored v2 accuracies
    modal run modal_v3/app.py --stage smoke       # Phi-2 seed 0
    modal run modal_v3/app.py --stage smoke7b     # Mistral-7B seed 0 (hidden 4096, LEACE float64 path)
    modal run --detach modal_v3/app.py --stage full
    modal run --detach modal_v3/app.py --stage fp32   # optional Phi-2 fp32-weight check, seeds 0-9

v3b (docs/PREREG_v3b_gated.md), the three gated models; needs HF_TOKEN in the local environment and accepted licences:

    modal run modal_v3/app.py --stage smoke_gemma     # Gemma-2-9B seed 0 (counts as confirmatory seed 0)
    modal run --detach modal_v3/app.py --stage gated  # every v3b model whose access check passes at launch

Never prints credentials. Uses only its own app name and volume.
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
# Published Modal rates (modal billing rates, 5 Dec 2026): A10G $0.99/h, CPU $0.0473/core/h, memory $0.008/GiB/h.
USD_PER_HOUR = 0.99 + CPU * 0.0473 + (MEM_MB / 1024) * 0.008
MAX_HOURS_PER_CONTAINER = 3.0  # hard wall-clock stop, about $4.3 per container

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
    .add_local_dir(ROOT / "runtime" / "v2" / "confirmatory", "/repo/runtime/v2/confirmatory")
)
# The HF token reaches the container only as an in-memory secret built at launch; it is never printed or stored.
_SECRETS = [modal.Secret.from_dict({"HF_TOKEN": os.environ["HF_TOKEN"]})] if os.environ.get("HF_TOKEN") else []
vol = modal.Volume.from_name("sheaf-v3-artifacts", create_if_missing=True)
app = modal.App("sheaf-v3", image=image)


def _access(model: str) -> int:
    """HTTP status of an authenticated HEAD of config.json (200 = access granted). Never prints the token."""
    import urllib.error
    import urllib.request

    req = urllib.request.Request(f"https://huggingface.co/{model}/resolve/main/config.json", method="HEAD")
    req.add_header("Authorization", "Bearer " + os.environ.get("HF_TOKEN", ""))
    try:
        return urllib.request.urlopen(req, timeout=30).status
    except urllib.error.HTTPError as exc:
        return exc.code


def _log(path: pathlib.Path, msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        fh.write(line + "\n")


@app.function(gpu=GPU, cpu=CPU, memory=MEM_MB, timeout=int(MAX_HOURS_PER_CONTAINER * 3600) + 600,
              volumes={"/out": vol}, retries=0, secrets=_SECRETS)
def run_model(model: str, plan: list[list], dtype_label: str = "fp16") -> dict:
    """``plan`` is a list of ``[seed, phase_dir]`` pairs, run in order on one model load."""
    import traceback

    sys.path.insert(0, "/repo")
    sys.path.insert(0, "/repo/vendor/gluing-lc")
    sys.path.insert(0, "/repo/vendor/gluing-lc/experiments")
    import importlib.metadata as md

    import torch
    from harness.v3_config import ALL_MODELS
    from harness.v3_run import NonFiniteActivations, load_model, run_v3_seed

    t_start = time.time()
    tag = model.replace("/", "_")
    phases = sorted({p for _, p in plan})
    log = pathlib.Path(f"/out/v3/logs/{tag}__{'+'.join(phases)}__{dtype_label}.log")
    dtype = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[dtype_label]
    revision = ALL_MODELS.get(model, {}).get("revision")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    _log(log, f"start model={model} revision={revision} dtype={dtype_label} gpu={gpu_name} plan={plan}")
    lm, tok = load_model(model, revision, dtype)
    _log(log, f"loaded in {time.time() - t_start:.0f}s")
    versions = {p: md.version(p) for p in ("torch", "transformers", "datasets", "concept-erasure", "numpy", "accelerate")}
    done, failed = [], []
    for seed, phase_dir in plan:
        hours = (time.time() - t_start) / 3600
        if hours > MAX_HOURS_PER_CONTAINER:
            _log(log, f"STOP wall-clock cap {MAX_HOURS_PER_CONTAINER}h reached before seed {seed}")
            break
        dest = pathlib.Path(f"/out/v3/{phase_dir}/{tag}__seed{seed}.json")
        if dest.exists():
            _log(log, f"skip seed {seed} (exists)")
            done.append(seed)
            continue
        t0 = time.time()
        try:
            row = run_v3_seed(lm, tok, model=model, seed=seed, dtype_label=dtype_label)
        except NonFiniteActivations as exc:
            _log(log, f"NONFINITE seed {seed}: {exc}")
            failed.append({"seed": seed, "error": f"nonfinite: {exc}"})
            break
        except Exception:
            err = traceback.format_exc()
            _log(log, f"FAIL seed {seed}\n{err}")
            failed.append({"seed": seed, "error": err})
            continue
        row["elapsed_s"] = time.time() - t0
        row["phase"] = phase_dir
        row["gpu"] = gpu_name
        row["versions"] = versions
        if phase_dir == "parity":
            stored = json.loads(pathlib.Path(f"/repo/runtime/v2/confirmatory/{tag}__seed{seed}.json").read_text())
            row["v2_stored_accuracies"] = stored["accuracies"]
            row["v2_stored_edge"] = stored["chosen_edge_dim"]
            row["v2_match_items"] = {
                k: round(abs(row["accuracies"][k] - v) * row["n_eval"]) for k, v in stored["accuracies"].items()
            }
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(row))
        vol.commit()
        acc = row["accuracies"]
        _log(log, (
            f"ok seed {seed} edge={row['chosen_edge_dim']} n_eval={row['n_eval']} "
            + " ".join(f"{k}={acc[k]:.4f}" for k in ("M", "M_authors", "B0", "B3_full", "B3_20", "LEACE_full"))
            + f" {row['elapsed_s']:.0f}s"
        ))
        done.append(seed)
    wall = time.time() - t_start
    summary = {
        "model": model, "phases": phases, "dtype": dtype_label, "gpu": gpu_name, "done": done, "failed": failed,
        "wall_s": wall, "est_cost_usd": wall / 3600 * USD_PER_HOUR, "usd_per_hour": USD_PER_HOUR,
    }
    _log(log, "summary " + json.dumps({k: v for k, v in summary.items() if k != "failed"} | {"n_failed": len(failed)}))
    jobs = pathlib.Path("/out/v3/jobs.jsonl")
    with jobs.open("a") as fh:
        fh.write(json.dumps(summary) + "\n")
    vol.commit()
    return summary


@app.local_entrypoint()
def main(stage: str = "smoke"):
    from harness.v3_config import CONFIRMATORY, HOLDOUT, MODELS, MODELS_V3B, PAPER_SEED

    if stage == "parity":
        jobs = [("gpt2", [[0, "parity"]], "fp16")]
    elif stage == "smoke":
        jobs = [("microsoft/phi-2", [[0, "confirmatory"]], "fp16")]
    elif stage == "smoke7b":
        jobs = [("mistralai/Mistral-7B-v0.1", [[0, "confirmatory"]], "fp16")]
    elif stage == "full":
        # Two containers per model: confirmatory, then hold-out plus the paper seed.
        jobs = []
        for m in MODELS:
            jobs.append((m, [[s, "confirmatory"] for s in CONFIRMATORY], "fp16"))
            jobs.append((m, [[s, "holdout"] for s in HOLDOUT] + [[PAPER_SEED, "paper_seed"]], "fp16"))
    elif stage == "smoke_gemma":
        jobs = [("google/gemma-2-9b", [[0, "confirmatory"]], "fp16")]
    elif stage == "gated":
        jobs = []
        for m in MODELS_V3B:
            status = _access(m)
            print(f"access {m}: HTTP {status}", flush=True)
            if status != 200:
                print(f"skip {m}: no access (not_run_no_access)", flush=True)
                continue
            jobs.append((m, [[s, "confirmatory"] for s in CONFIRMATORY], "fp16"))
            jobs.append((m, [[s, "holdout"] for s in HOLDOUT] + [[PAPER_SEED, "paper_seed"]], "fp16"))
        if not jobs:
            raise SystemExit("no v3b model is accessible")
    elif stage == "fp32":
        jobs = [("microsoft/phi-2", [[s, "fp32_check"] for s in CONFIRMATORY], "fp32")]
    else:
        raise SystemExit(f"unknown stage {stage}")
    for r in run_model.starmap(jobs, return_exceptions=True, order_outputs=False):
        print(json.dumps(r, default=str), flush=True)
