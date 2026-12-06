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


def test_missing_or_empty_arms_are_an_error_without_a_stored_label():
    verdict = REPO / "experiments/sheaf/verdict_prereg.yaml"
    empty = {"mode": "v2", "seeds": [0], "n_completed_runs": 0, "arms": {}, "source": "live"}
    missing = {"mode": "v2", "seeds": [0], "n_completed_runs": 0, "source": "live"}
    for result in (empty, missing):
        got = evaluate_verdict(verdict, result)
        assert got.label == "error"
        assert got.ok is False


def test_stored_label_with_empty_arms_still_replays():
    result = {
        "arms": {},
        "stored_verdict_label": "falsified",
        "stored_verdict_reason": "stored contrast",
        "source": "runtime/v2/summary.json",
        "protocol": "v2",
    }
    got = evaluate_verdict(REPO / "experiments/sheaf/verdict_prereg.yaml", result)
    assert got.label == "falsified"
    assert got.ok is True
