"""Hero and Limits read Table 2 numbers from space/data/results.json.

The TypeScript `table2Headline` formula is mirrored here. The displayed
rounding has to match `scripts/headline_contrasts.py` on the runtime summaries.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from headline_contrasts import confirmatory_headline  # noqa: E402

PROSE = (
    "README.md",
    "docs/FRAMING.md",
    "space/hub/README.md",
    "hf/README.md",
)
UI = (
    "space/components/Hero.tsx",
    "space/components/Limits.tsx",
    "space/app/explain/page.tsx",
)


def _from_results_json():
    data = json.loads((ROOT / "space" / "data" / "results.json").read_text())
    roster = {model["hubId"] for model in data["paper"]["table2Models"]}
    gpt = next(model for model in data["v2Models"] if model["hubId"] == "gpt2")
    assert gpt["hubId"] in roster
    later = [*data["v3"]["models"], *data["v3b"]["models"]]
    cells = [(gpt["confirmatory"]["accuracies"]["M_authors"] - gpt["confirmatory"]["accuracies"]["B0"]) * 100]
    zca = [
        gpt["confirmatory"]["contrasts"]["B3_full_minus_M"]["estimate"] * 100,
        gpt["holdout"]["contrasts"]["B3_full_minus_M"]["estimate"] * 100,
    ]
    matched = [
        gpt["confirmatory"]["contrasts"]["M_minus_B3_20"]["estimate"] * 100,
        gpt["holdout"]["contrasts"]["M_minus_B3_20"]["estimate"] * 100,
    ]
    paper = data["paper"]
    leace = data["leace"]["gpt2"]
    worst = ("GPT-2", "confirmatory", "H0_20D", data["p4"]["M_authors"] - paper["M"])
    candidates = [
        worst,
        ("GPT-2", "confirmatory", "Full", data["p4"]["B0"] - paper["B0"]),
        ("GPT-2", "confirmatory", "LEACE_full", leace["paperCheck"]["oursMeanPp"] - leace["paperCheck"]["paperPp"]),
        ("GPT-2", "holdout", "H0_20D", gpt["holdout"]["accuracies"]["M_authors"] * 100 - paper["M"]),
        ("GPT-2", "holdout", "Full", gpt["holdout"]["accuracies"]["B0"] * 100 - paper["B0"]),
        ("GPT-2", "holdout", "LEACE_full", leace["holdoutCi"][0] - leace["paperCheck"]["paperPp"]),
    ]
    for model in later:
        assert model["hubId"] in roster
        cells.append(model["confirmatory"]["deltaPp"]["estimatePp"])
        for split in ("confirmatory", "holdout"):
            block = model[split]
            zca.append(block["zcaMinusSheaf"]["estimatePp"])
            matched.append(block["sheafMinusZca20"]["estimatePp"])
            candidates.append((model["label"], split, "Full", block["full"]["meanPct"] - model["paper"]["Full"]))
            candidates.append((model["label"], split, "H0_20D", block["h0"]["meanPct"] - model["paper"]["H0_20D"]))
            candidates.append(
                (model["label"], split, "LEACE_full", block["leaceFull"]["meanPct"] - model["paper"]["LEACE_full"])
            )
    worst = max(candidates, key=lambda item: abs(item[3]))
    random = [model["random"]["accuracies"]["B3_full"] * 100 for model in data["v2Models"]]
    return {
        "n": len(cells),
        "mean": sum(cells) / len(cells),
        "zca": (min(zca), max(zca)),
        "matched": (min(matched), max(matched)),
        "worst": worst,
        "random": (min(random), max(random)),
        "gpt2_leace": leace["paperCheck"]["oursMeanPp"],
    }


def test_results_json_matches_runtime_summaries():
    report = confirmatory_headline(ROOT)
    derived = _from_results_json()
    assert derived["n"] == report["n_models"] == 8
    assert round(derived["mean"], 2) == round(report["ours_mean_pp"], 2) == 16.48
    assert [round(value, 2) for value in derived["zca"]] == [round(value, 2) for value in report["zca_minus_sheaf_pp"]]
    assert [round(value, 2) for value in derived["matched"]] == [
        round(value, 2) for value in report["sheaf_minus_zca20_pp"]
    ]
    label, split, column, diff = derived["worst"]
    stored = report["worst_paper_gap"]
    assert (label, split, column) == (stored["model"], stored["split"], stored["column"])
    assert round(diff, 2) == round(stored["diff_pp"], 2)
    assert round(derived["gpt2_leace"], 2) == round(report["gpt2_leace_pp"], 2) == 44.03
    assert [round(value, 2) for value in derived["random"]] == [79.16, 94.67]


def test_ui_does_not_hardcode_the_headline():
    derived = _from_results_json()
    banned = (
        f"{derived['mean']:.2f}",
        f"{derived['zca'][0]:.2f}",
        f"{abs(derived['worst'][3]):.2f}",
        "explained by whitening",
        "fully falsified",
    )
    for name in UI:
        text = (ROOT / name).read_text()
        for token in banned:
            assert token not in text, f"{name} hardcodes {token}"
        assert "table2Headline" in text


def test_prose_numbers_match_the_summaries_and_drop_the_old_claim():
    report = confirmatory_headline(ROOT)
    zlo, zhi = report["zca_minus_sheaf_pp"]
    mlo, mhi = report["sheaf_minus_zca20_pp"]
    needed = (
        f"{report['ours_mean_pp']:.2f}",
        f"{zlo:.2f}",
        f"{zhi:.2f}",
        f"{mlo:.2f}",
        f"{mhi:.2f}",
        f"{abs(report['worst_paper_gap']['diff_pp']):.2f}",
        f"{report['gpt2_leace_pp']:.2f}",
        "79.16",
        "94.67",
    )
    for name in PROSE:
        text = (ROOT / name).read_text()
        for token in needed:
            assert token in text, f"{name} is missing {token}"
        assert "explained by whitening" not in text
        assert "fully falsified" not in text
        assert "were not tested" in text
    leace = (ROOT / "docs" / "LEACE.md").read_text()
    assert f"{report['ours_mean_pp']:.2f}" in leace
    assert f"{report['gpt2_leace_pp']:.2f}" in leace
    assert "explained by whitening" not in leace
    assert "were not tested" in leace
