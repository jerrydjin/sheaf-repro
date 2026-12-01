"""Modal CPU fan-out for harness/leace_v2.py. T4 (the v2 loader puts fp16 weights on the first CUDA device via device_map="auto"). One container per (phase, model, seed).

    modal run --detach modal_leace/app.py            # all 80 jobs
    modal run modal_leace/app.py --smoke             # gpt2 seed 0 only
Per-seed JSON goes to volume ``sheaf-leace-artifacts`` at /out/<phase>/<model>__seed<k>.json.
"""
import json
import pathlib

import modal

ROOT = pathlib.Path(__file__).resolve().parents[1]
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch==2.5.1", "numpy<2.2", "scipy", "scikit-learn", "tqdm", "transformers==4.46.3",
        "datasets==3.1.0", "accelerate==1.1.1", "concept-erasure==0.2.4", "tyro",
    )
    .env({"HF_HOME": "/out/hf", "TOKENIZERS_PARALLELISM": "false", "OMP_NUM_THREADS": "2"})
    .add_local_dir(ROOT / "harness", "/repo/harness")
    .add_local_dir(ROOT / "vendor" / "gluing-lc", "/repo/vendor/gluing-lc", ignore=["**/.git", "**/assets"])
    .add_local_dir(ROOT / "runtime" / "v2", "/repo/runtime/v2", ignore=["**/random/**"])
)
vol = modal.Volume.from_name("sheaf-leace-artifacts", create_if_missing=True)
app = modal.App("sheaf-leace-baseline", image=image)
MODELS = ["gpt2", "gpt2-medium", "EleutherAI/pythia-160m", "EleutherAI/pythia-410m"]


@app.function(gpu="T4", cpu=2, memory=12288, timeout=3600, volumes={"/out": vol}, retries=1)
def one(phase: str, model: str, seed: int) -> dict:
    import sys, time, traceback
    sys.path.insert(0, "/repo")
    sys.path.insert(0, "/repo/vendor/gluing-lc")
    tag = f"{model.replace('/', '_')}__seed{seed}"
    dest = pathlib.Path(f"/out/{phase}/{tag}.json")
    if dest.exists():
        return {"tag": tag, "status": "cached"}
    stored = json.loads(pathlib.Path(f"/repo/runtime/v2/{phase}/{tag}.json").read_text())
    from harness.leace_v2 import run_leace_seed
    t0 = time.time()
    try:
        row = run_leace_seed(model=model, seed=seed, edge_dim=int(stored["chosen_edge_dim"]), device="cuda")
    except Exception:
        err = traceback.format_exc()
        dest.parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(f"/out/{phase}/FAIL_{tag}.json").write_text(json.dumps({"error": err}))
        vol.commit()
        raise
    row["phase"] = phase
    row["elapsed_s"] = time.time() - t0
    row["v2_stored_accuracies"] = stored["accuracies"]
    row["v2_match"] = {k: abs(row["accuracies"][k] - v) for k, v in stored["accuracies"].items()}
    import importlib.metadata as md
    row["versions"] = {p: md.version(p) for p in ("torch", "transformers", "datasets", "concept-erasure", "numpy")}
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(row))
    vol.commit()
    return {"tag": tag, "status": "ok", "acc": row["accuracies"], "v2_match_max": max(row["v2_match"].values()), "s": row["elapsed_s"]}


@app.local_entrypoint()
def main(smoke: bool = False):
    if smoke:
        jobs = [("confirmatory", "gpt2", 0)]
    else:
        jobs = [(ph, m, s) for ph, seeds in (("confirmatory", range(10)), ("holdout", range(100, 110)))
                for m in MODELS for s in seeds]
    for r in one.starmap(jobs, return_exceptions=True, order_outputs=False):
        print(json.dumps(r, default=str), flush=True)
