"""Modal runner for v4 controls (docs/PREREG_v4_controls.md).

One A10G container per model; the model is loaded once and confirmatory seeds 0-4 followed by
hold-out seeds 100-104 run in order, then the model is freed and the authors' ``LeaceTemplated``
runs once. Each seed JSON is written to volume ``sheaf-v4-controls-artifacts`` as soon as it
finishes (reruns skip finished seeds).

    modal run modal_v4/controls_app.py --stage smoke             # GPT-2 seed 0 only, no templated
    modal run --detach modal_v4/controls_app.py --stage gpt2     # GPT-2 10 seeds + templated ($0.12 cap)
    modal run --detach modal_v4/controls_app.py --stage llama    # Llama-2-7B 10 seeds + templated ($0.70 cap)

Llama-2-7B needs HF_TOKEN in the local environment; it reaches the container only as an in-memory
secret and is never printed. Uses only its own app name and volume.
"""
from __future__ import annotations

import gc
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

ALLOWED_MODELS = ("gpt2", "meta-llama/Llama-2-7b-hf")
STAGE_SPECS = {
    "smoke": ("gpt2", 0.12, 0.0, False),
    "gpt2": ("gpt2", 0.12, 0.03, True),
    "llama": ("meta-llama/Llama-2-7b-hf", 0.70, 0.10, True),
}
MAX_CAP_USD = max(spec[1] for spec in STAGE_SPECS.values())
SEEDS_CONTROLS = {
    "confirmatory": [0, 1, 2, 3, 4],
    "holdout": [100, 101, 102, 103, 104],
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
vol = modal.Volume.from_name("sheaf-v4-controls-artifacts", create_if_missing=True)
app = modal.App("sheaf-v4-controls", image=image)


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
def run_model(
    model: str,
    plan: list[list],
    cap_usd: float,
    templated_reserve_usd: float,
    do_templated: bool = True,
) -> dict:
    """Run planned control seeds for one model within ``cap_usd``, then run ``LeaceTemplated``."""
    import traceback

    if model not in ALLOWED_MODELS:
        raise ValueError(f"model {model!r} not in allowed models {ALLOWED_MODELS}")

    sys.path.insert(0, "/repo")
    sys.path.insert(0, "/repo/vendor/gluing-lc")
    sys.path.insert(0, "/repo/vendor/gluing-lc/experiments")
    import importlib.metadata as md

    import torch

    from harness.v3_run import NonFiniteActivations, load_model
    from harness.v4_config import REVISIONS
    from harness.v4_controls import run_controls_seed, run_templated

    t_start = time.time()
    tag = model.replace("/", "_")
    log = pathlib.Path(f"/out/v4controls/logs/{tag}.log")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    _log(
        log,
        f"start model={model} revision={REVISIONS.get(model)} gpu={gpu_name} "
        f"cap_usd={cap_usd:.2f} reserve_usd={templated_reserve_usd:.2f} "
        f"do_templated={do_templated} plan={plan}",
    )
    versions = {
        p: md.version(p)
        for p in ("torch", "transformers", "datasets", "concept-erasure", "numpy", "scikit-learn")
    }

    done: list[int] = []
    failed: list[dict] = []
    stopped_budget = False
    seed_budget_usd = cap_usd - templated_reserve_usd

    pending = [
        (seed, phase)
        for seed, phase in plan
        if not pathlib.Path(f"/out/v4controls/{phase}/{tag}__seed{seed}.json").exists()
    ]
    lm, tok = None, None
    if pending:
        lm, tok = load_model(model, REVISIONS.get(model), torch.float16)
        _log(log, f"loaded in {time.time() - t_start:.0f}s")

    for seed, phase in plan:
        dest = pathlib.Path(f"/out/v4controls/{phase}/{tag}__seed{seed}.json")
        if dest.exists():
            _log(log, f"skip {phase} seed {seed} (exists)")
            done.append(seed)
            continue
        est_cost = (time.time() - t_start) / 3600 * USD_PER_HOUR
        if est_cost > seed_budget_usd:
            _log(
                log,
                f"STOP budget cap before {phase} seed {seed}: "
                f"est_cost=${est_cost:.4f} > seed_budget=${seed_budget_usd:.4f} "
                f"(cap=${cap_usd:.2f} - reserve=${templated_reserve_usd:.2f})",
            )
            stopped_budget = True
            break
        t0 = time.time()
        try:
            row = run_controls_seed(lm, tok, model=model, seed=seed)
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
        _log(
            log,
            f"ok {phase} seed {seed} n_eval={row['n_eval']} "
            + " ".join(f"{k}={a[k]:.4f}" for k in a)
            + f" pair_gap_after={ep['class_mean_gap_rel_after']:.2e}"
            + f" {row['elapsed_s']:.0f}s",
        )
        done.append(seed)

    # Free model memory before running LeaceTemplated.
    del lm, tok
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    templated_status = "skipped"
    if do_templated:
        templated_dest = pathlib.Path(f"/out/v4controls/templated/{tag}.json")
        if templated_dest.exists():
            _log(log, f"skip templated ({templated_dest} exists)")
            templated_status = "exists"
        else:
            est_cost = (time.time() - t_start) / 3600 * USD_PER_HOUR
            if est_cost > cap_usd:
                _log(log, f"STOP budget cap before templated: est_cost=${est_cost:.4f} > cap=${cap_usd:.2f}")
                templated_status = "stopped_budget"
            else:
                t_tpl = time.time()
                try:
                    tpl = run_templated(model, "/out/v4controls/templated_raw")
                    tpl["elapsed_s"] = time.time() - t_tpl
                    tpl["gpu"] = gpu_name
                    tpl["versions"] = versions
                    templated_dest.parent.mkdir(parents=True, exist_ok=True)
                    templated_dest.write_text(json.dumps(tpl, indent=2))
                    vol.commit()
                    _log(
                        log,
                        f"ok templated {model} easy={tpl.get('easy_lookup')} "
                        f"hard={tpl.get('hard_lookup')} {tpl['elapsed_s']:.0f}s",
                    )
                    templated_status = "ok"
                except Exception:
                    err = traceback.format_exc()
                    _log(log, f"FAIL templated {model}\n{err}")
                    templated_status = "failed"

    wall = time.time() - t_start
    summary = {
        "model": model,
        "gpu": gpu_name,
        "done": done,
        "n_failed": len(failed),
        "stopped_budget": stopped_budget,
        "templated_status": templated_status,
        "wall_s": wall,
        "est_cost_usd": wall / 3600 * USD_PER_HOUR,
        "cap_usd": cap_usd,
    }
    _log(log, "summary " + json.dumps(summary))
    jobs_path = pathlib.Path("/out/v4controls/jobs.jsonl")
    jobs_path.parent.mkdir(parents=True, exist_ok=True)
    with jobs_path.open("a") as fh:
        fh.write(json.dumps(summary) + "\n")
    vol.commit()
    return summary | {"failed": failed}


def _plan() -> list[list]:
    return (
        [[s, "confirmatory"] for s in SEEDS_CONTROLS["confirmatory"]]
        + [[s, "holdout"] for s in SEEDS_CONTROLS["holdout"]]
    )


@app.local_entrypoint()
def main(stage: str = "smoke"):
    if stage not in STAGE_SPECS:
        raise SystemExit(f"unknown stage {stage!r}; expected one of {sorted(STAGE_SPECS)}")
    model, cap_usd, reserve_usd, do_templated = STAGE_SPECS[stage]
    if model not in ALLOWED_MODELS:
        raise SystemExit(f"refusing disallowed model {model!r}")
    plan = [[0, "confirmatory"]] if stage == "smoke" else _plan()
    timeout_s = _timeout_for_cap(cap_usd)
    fn = run_model.with_options(timeout=timeout_s) if hasattr(run_model, "with_options") else run_model
    result = fn.remote(model, plan, cap_usd, reserve_usd, do_templated=do_templated)
    print(json.dumps(result, default=str)[:4000], flush=True)
