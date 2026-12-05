from pathlib import Path

from reprokit.verdict import evaluate_verdict

REPO = Path(__file__).resolve().parents[1]


def test_leace_method_flag_stays_inconclusive_without_stored_verdict():
    """The old B2=leace flag still cannot upgrade a verdict. No measured LEACE number."""
    result = {
        "mode": "pretrained",
        "seeds": [0, 1, 2, 3, 4],
        "n_completed_runs": 5,
        "arms": {
            "M": {"mean": 80.0, "std": 1.0, "ci": [79.0, 81.0]},
            "B0": {"mean": 40.0, "std": 1.0, "ci": [39.0, 41.0]},
            "B1": {"mean": 30.0, "std": 1.0, "ci": [29.0, 31.0]},
            "B2": {"mean": 70.0, "std": 1.0, "ci": [69.0, 71.0]},
            "B3": {"mean": 90.0, "std": 1.0, "ci": [89.0, 91.0]},
        },
        "config_arms": {"B2": {"method": "leace"}},
        "leace_implemented": False,
        "leakage_audit_passed": None,
    }
    v = evaluate_verdict(REPO / "experiments/sheaf/verdict_prereg.yaml", result)
    assert v.label == "inconclusive"
