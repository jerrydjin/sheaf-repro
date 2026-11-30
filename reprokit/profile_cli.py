"""reprokit profile — py-spy / torch profiler wrappers."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import typer

profile_app = typer.Typer(help="Profiling helpers", no_args_is_help=True)


@profile_app.command("py-spy")
def py_spy(
    script: Path = typer.Argument(..., help="Python script to profile"),
    output: Path = typer.Option(Path("profile.svg"), "--output", "-o"),
    duration: int = typer.Option(5, help="Seconds to sample"),
) -> None:
    cmd = [
        "py-spy",
        "record",
        "--output",
        str(output),
        "--duration",
        str(duration),
        "--",
        sys.executable,
        str(script),
    ]
    subprocess.run(cmd, check=False)


@profile_app.command("note")
def profile_note() -> None:
    """Torch profiler: enable in experiment with REPROKIT_TORCH_PROFILE=1 (TODO wiring)."""
    typer.echo("Set REPROKIT_TORCH_PROFILE=1 for torch.profiler in live runs (TODO).")
