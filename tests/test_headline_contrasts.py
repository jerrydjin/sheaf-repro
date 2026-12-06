"""The public headline is the mean stored in the summary JSON, not a rounded slogan."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from headline_contrasts import confirmatory_headline  # noqa: E402


def test_headline_matches_stored_summaries():
    report = confirmatory_headline(ROOT)
    assert report["n_models"] == 8
    assert round(report["ours_mean_pp"], 2) == 16.48
    assert report["paper_mean_pp"] == 17.1
    zlo, zhi = report["zca_minus_sheaf_pp"]
    assert 10.5 < zlo < 11.1
    assert zhi > 21.0
    mlo, mhi = report["sheaf_minus_zca20_pp"]
    assert mlo < 36.0
    assert mhi > 54.0
    worst = abs(report["worst_paper_gap"]["diff_pp"])
    assert 4.5 < worst < 5.1
    assert round(report["gpt2_leace_pp"], 2) == 44.03
    assert report["gpt2_paper_leace_pp"] == 43.1
    assert report["problem_type"].startswith("official-code bug")
    assert "leace.py:17-19" in report["problem_type"]
