from pathlib import Path

from reprokit.verdict import evaluate_verdict

REPO = Path(__file__).resolve().parents[1]


def test_pretrained_verdict_inconclusive_from_artifacts():
    import json

    cfg_art = json.loads((REPO / "artifacts/results_pretrained.json").read_text())
    result = {
        "mode": "pretrained",
        "seeds": [0, 1, 2, 3, 4],
        "n_completed_runs": 5,
        "arms": cfg_art["arms"],
        "config_arms": {"B2": {"method": "leace"}},
        "leace_implemented": False,
        "leakage_audit_passed": None,
    }
    v = evaluate_verdict(REPO / "experiments/sheaf/verdict_prereg.yaml", result)
    assert v.label == "inconclusive"
