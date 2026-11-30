"""Modal cost ledger with hard spend cap (pre-launch gate)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CostEstimate:
    gpu_type: str
    usd_per_hour: float
    estimated_hours: float
    jobs: int = 1

    @property
    def total_usd(self) -> float:
        return self.usd_per_hour * self.estimated_hours * self.jobs


# Rough public list prices for planning (not billing truth).
GPU_HOURLY_USD: dict[str, float] = {
    "T4": 0.59,
    "L4": 0.80,
    "A10G": 1.10,
    "A100-40GB": 2.50,
}


def pick_gpu_by_cost(result_minutes: float, cap_usd: float) -> CostEstimate:
    """Pick cheapest GPU that stays under cap for one job."""
    hours = max(result_minutes / 60.0, 0.05)
    best: CostEstimate | None = None
    for gpu, rate in sorted(GPU_HOURLY_USD.items(), key=lambda x: x[1]):
        est = CostEstimate(gpu_type=gpu, usd_per_hour=rate, estimated_hours=hours, jobs=1)
        if est.total_usd <= cap_usd:
            best = est
            break
    if best is None:
        raise RuntimeError(f"No GPU estimate fits spend cap ${cap_usd:.2f}")
    return best


@dataclass
class SpendLedger:
    cap_usd: float = 60.0
    spent_usd: float = 0.0
    entries: list[dict[str, float | str]] = field(default_factory=list)

    def assert_can_launch(self, estimate: CostEstimate) -> None:
        if self.spent_usd + estimate.total_usd > self.cap_usd:
            raise RuntimeError(
                f"Spend cap ${self.cap_usd:.2f} would be exceeded "
                f"(spent={self.spent_usd:.2f}, estimate={estimate.total_usd:.2f})"
            )

    def record(self, job_id: str, usd: float, gpu: str) -> None:
        self.spent_usd += usd
        self.entries.append({"job_id": job_id, "usd": usd, "gpu": gpu})
        if self.spent_usd > self.cap_usd:
            raise RuntimeError(f"Spend cap exceeded: {self.spent_usd:.2f} > {self.cap_usd:.2f}")

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {"cap_usd": self.cap_usd, "spent_usd": self.spent_usd, "entries": self.entries},
                indent=2,
            ),
            encoding="utf-8",
        )
