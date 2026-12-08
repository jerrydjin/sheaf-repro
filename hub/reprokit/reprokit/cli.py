"""Typer CLI: reprokit run / profile / cache / estimate."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from reprokit.backends.modal_backend import ModalBackend
from reprokit.config import load_config
from reprokit.experiment import resolve_repo_path, run_named_experiment
from reprokit.profile_cli import profile_app
from reprokit.verdict import evaluate_verdict

app = typer.Typer(no_args_is_help=True, help="reprokit — shared ML repro harness")
app.add_typer(profile_app, name="profile")


@app.command("run")
def run_cmd(
    experiment: str = typer.Argument(..., help="Experiment name (e.g. sheaf)"),
    seeds: Annotated[
        list[int] | None,
        typer.Option("--seeds", help="Random seeds (repeatable)"),
    ] = None,
    backend: Annotated[
        str,
        typer.Option("--backend", help="cpu or modal"),
    ] = "cpu",
    mode: Annotated[
        str,
        typer.Option(
            "--mode",
            help="v2, table2 (eight stored Table 2 contrasts), pretrained (v1), or random_weights",
        ),
    ] = "v2",
    live: Annotated[
        bool,
        typer.Option("--live", help="Run live GPU path instead of published artifacts"),
    ] = False,
    spend_cap: Annotated[
        float,
        typer.Option("--spend-cap", help="Modal USD cap"),
    ] = 60.0,
) -> None:
    """Run an experiment and print verdict summary."""
    seed_list = seeds or [0, 1, 2, 3, 4]
    use_artifacts = backend == "cpu" and not live

    if backend == "modal":
        mb = ModalBackend(spend_cap_usd=spend_cap)
        est = mb.estimate(minutes_per_seed=12.0, n_seeds=len(seed_list))
        typer.echo(
            f"Modal plan: gpu={est.gpu_type} est=${est.total_usd:.2f} "
            f"(cap=${spend_cap:.2f}, not launching without credentials)"
        )
        mb.ledger.assert_can_launch(est)

    result = run_named_experiment(
        experiment,
        mode=mode,
        backend=backend,
        seeds=seed_list,
        use_artifacts=use_artifacts,
    )
    cfg_path = resolve_repo_path(Path("experiments") / experiment / "config.yaml")
    cfg = load_config(cfg_path)
    verdict = evaluate_verdict(resolve_repo_path(cfg["reprokit"]["verdict"]), result)
    typer.echo(verdict.summary)
    # A stored falsified label is a successful replay, not a harness failure.
    if result.get("stored_verdict_label"):
        return
    if verdict.label not in ("succeed", "inconclusive"):
        raise typer.Exit(code=1)


@app.command("estimate")
def estimate_modal(
    minutes_per_seed: float = typer.Option(12.0),
    n_seeds: int = typer.Option(5),
    spend_cap: float = typer.Option(60.0),
) -> None:
    mb = ModalBackend(spend_cap_usd=spend_cap)
    est = mb.estimate(minutes_per_seed, n_seeds)
    typer.echo(f"GPU={est.gpu_type} total≈${est.total_usd:.2f} for {n_seeds} seeds")
