import pytest

from reprokit.backends.cost import SpendLedger, pick_gpu_by_cost


def test_spend_cap_blocks_launch():
    ledger = SpendLedger(cap_usd=1.0)
    est = pick_gpu_by_cost(120.0, 60.0)
    ledger.spent_usd = 0.5
    with pytest.raises(RuntimeError):
        ledger.assert_can_launch(est)
