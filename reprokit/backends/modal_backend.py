"""Modal backend: estimates, spend cap, volume cache hooks (no launch without token)."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from reprokit.backends.cost import CostEstimate, SpendLedger, pick_gpu_by_cost


@dataclass
class ModalBackend:
    spend_cap_usd: float = 60.0
    ledger: SpendLedger = field(default_factory=lambda: SpendLedger(cap_usd=60.0))
    volume_name: str = "reprokit-weights"

    def __post_init__(self) -> None:
        self.ledger.cap_usd = self.spend_cap_usd

    def estimate(self, minutes_per_seed: float, n_seeds: int) -> CostEstimate:
        remaining = self.spend_cap_usd - self.ledger.spent_usd
        est = pick_gpu_by_cost(minutes_per_seed * n_seeds, remaining)
        est.jobs = n_seeds
        est.estimated_hours = (minutes_per_seed / 60.0) * n_seeds
        return est

    def run(
        self,
        fn: Callable[[], dict[str, Any]],
        *,
        minutes_per_seed: float = 15.0,
        n_seeds: int = 1,
    ) -> dict[str, Any]:
        estimate = self.estimate(minutes_per_seed, n_seeds)
        self.ledger.assert_can_launch(estimate)
        if not os.environ.get("MODAL_TOKEN_ID"):
            return {
                "skipped": True,
                "reason": "MODAL_TOKEN_ID not set — dry plan only",
                "estimate_usd": estimate.total_usd,
                "gpu": estimate.gpu_type,
                "volume": self.volume_name,
            }
        # TODO: warm container + volume-mounted HF weights
        payload = fn()
        self.ledger.record("modal-job", estimate.total_usd, estimate.gpu_type)
        return payload
