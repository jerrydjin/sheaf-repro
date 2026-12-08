#!/usr/bin/env python3
"""End-to-end CPU replay and verification of bundled v4 working-LEACE and PC-baseline summaries.

Reads only the four v4 files bundled under ``data/`` (no GPU, no network,
Python 3.11 standard library only):

- ``data/v4_real_leace_summary.json`` (copy of ``runtime/v4_real_leace/summary.json``)
- ``data/v4_pcbaseline_summary.json`` (copy of ``runtime/v4_pcbaseline/summary.json``)
- ``data/v4_real_leace_seed_accuracies.json`` (compact per-seed accuracies)
- ``data/v4_pcbaseline_seed_accuracies.json`` (compact per-seed accuracies)

What is recomputed vs. only echoed from the bundled JSONs:

1. **Recomputed from compact per-seed accuracy tables and verified to ``<= 1e-6``:**
   - Per-model, per-split arm mean accuracies (%) across both splits
     (confirmatory seeds 0-9, hold-out seeds 100-109).
   - Observed pairwise contrasts (pp): ``M_authors - B0`` (``H0 - B0``),
     ``M_authors - LEACE_pair_full``, ``M_authors - B0_rm_top1``,
     ``M_authors - B0_rm_top2``, ``LEACE_pair_full - B0_rm_top1``, plus
     ``LEACE_pair_full - B0``, ``B0_rm_top1 - B0``, ``B0_rm_top2 - B0``,
     and v4 real-LEACE sensitivity contrasts.
   - Seed-level 95% Student-t CIs (``df = 9``) per model and for the 8-model
     and 6-model out-of-sample means.
   - 8-model means, architecture-level 95% Student-t CI (``df = 7``),
     paired fraction of ``H0 - B0`` removed, and 6-model out-of-sample subset
     (excluding GPT-2 and Llama-2-7B).
   - Pre-registered decision rules:
     - v4 PC-baseline rule (``largely_explained`` / ``survives`` /
       ``partially_explained`` / ``inconclusive``) at ``T = 8.55 pp`` and
       per-model labels.
     - v4 working-LEACE rule (``fails`` / ``supported`` / ``inconclusive``)
       against ``17.1 pp`` (margin ``5.0 pp``) for primary and sensitivity
       concepts.

2. **Echoed only (not recomputable from accuracy tables):**
   - Two-level item-bootstrap 95% CIs (``ci95``) require the per-item
     correctness arrays in the full repository's ``runtime/`` directory
     (not bundled here). They are echoed and explicitly labelled as such.

Exits non-zero if any required file or field is missing, if any recomputed
value disagrees with the bundled summary beyond ``1e-6``, or if any
pre-registered rule label disagrees with the stored label.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

TOL = 1e-6

# Exact two-sided 95% Student-t quantiles t_{0.975, df} (verified against scipy.stats.t.ppf).
T_QUANTILE_975: dict[int, float] = {
    7: 2.364624251592784,
    9: 2.262157162798205,
}

MODEL_LABELS: dict[str, str] = {
    "gpt2": "GPT-2",
    "microsoft/phi-2": "Phi-2",
    "mistralai/Mistral-7B-v0.1": "Mistral-7B",
    "allenai/OLMo-2-1124-7B": "OLMo-2-7B",
    "Qwen/Qwen2.5-7B": "Qwen-2.5-7B",
    "google/gemma-2-9b": "Gemma-2-9B",
    "meta-llama/Llama-2-7b-hf": "Llama-2-7B",
    "meta-llama/Meta-Llama-3-8B": "Llama-3-8B",
}

PC_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("M_authors_minus_B0", "M_authors", "B0"),
    ("M_authors_minus_LEACE_pair_full", "M_authors", "LEACE_pair_full"),
    ("M_authors_minus_B0_rm_top1", "M_authors", "B0_rm_top1"),
    ("M_authors_minus_B0_rm_top2", "M_authors", "B0_rm_top2"),
    ("LEACE_pair_full_minus_B0_rm_top1", "LEACE_pair_full", "B0_rm_top1"),
    ("LEACE_pair_full_minus_B0", "LEACE_pair_full", "B0"),
    ("B0_rm_top1_minus_B0", "B0_rm_top1", "B0"),
    ("B0_rm_top2_minus_B0", "B0_rm_top2", "B0"),
)

RL_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("M_authors_minus_LEACE_pair_full", "M_authors", "LEACE_pair_full"),
    ("M_authors_minus_LEACE_full", "M_authors", "LEACE_full"),
    ("LEACE_pair_full_minus_B0", "LEACE_pair_full", "B0"),
    ("M_authors_minus_LEACE_pair_20", "M_authors", "LEACE_pair_20"),
    ("M_authors_minus_LEACE_canon_full", "M_authors", "LEACE_canon_full"),
    ("M_authors_minus_LEACE_rel_full", "M_authors", "LEACE_rel_full"),
)


def _require(mapping: dict[str, Any], key: str, ctx: str) -> Any:
    if key not in mapping:
        raise KeyError(f"Missing required field {key!r} in {ctx}")
    return mapping[key]


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Bundled v4 data file missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return data


def _student_t_cdf_pos(x: float, df: int, steps: int = 2000) -> float:
    """Compute P(T <= x) for x >= 0 via Simpson integration of the Student-t PDF."""
    if x <= 0.0:
        return 0.5
    log_c = math.lgamma((df + 1.0) / 2.0) - math.lgamma(df / 2.0) - 0.5 * math.log(df * math.pi)
    c = math.exp(log_c)

    def pdf(t: float) -> float:
        return c * (1.0 + (t * t) / df) ** (-(df + 1.0) / 2.0)

    n = steps if steps % 2 == 0 else steps + 1
    h = x / n
    total = pdf(0.0) + pdf(x)
    for i in range(1, n):
        total += (4.0 if i % 2 == 1 else 2.0) * pdf(i * h)
    return 0.5 + total * h / 3.0


def _t_quantile_975(df: int) -> float:
    if df in T_QUANTILE_975:
        return T_QUANTILE_975[df]
    lo, hi = 0.0, 20.0
    while _student_t_cdf_pos(hi, df) < 0.975:
        hi *= 2.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _student_t_cdf_pos(mid, df) < 0.975:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _mean(values: list[float]) -> float:
    if not values:
        raise ValueError("Cannot compute mean of empty list")
    return sum(values) / len(values)


def _seed_t_ci(values: list[float]) -> tuple[float, float]:
    n = len(values)
    if n < 2:
        raise ValueError(f"Need at least 2 observations for Student-t CI, got {n}")
    mu = _mean(values)
    var = sum((v - mu) ** 2 for v in values) / (n - 1)
    half = _t_quantile_975(n - 1) * math.sqrt(var) / math.sqrt(n)
    return mu - half, mu + half


def _apply_pc_rule(
    conf_item_ci: list[float],
    conf_seed_ci: tuple[float, float],
    hold_item_ci: list[float],
    hold_seed_ci: tuple[float, float],
    complete: bool,
    threshold: float,
) -> str:
    if not complete:
        return "inconclusive"
    vals = (
        conf_item_ci[0],
        conf_item_ci[1],
        conf_seed_ci[0],
        conf_seed_ci[1],
        hold_item_ci[0],
        hold_item_ci[1],
        hold_seed_ci[0],
        hold_seed_ci[1],
    )
    if not all(math.isfinite(v) for v in vals):
        return "inconclusive"
    if (
        conf_item_ci[1] < threshold
        and conf_seed_ci[1] < threshold
        and hold_item_ci[1] < threshold
        and hold_seed_ci[1] < threshold
    ):
        return "largely_explained"
    if (
        conf_item_ci[0] >= threshold
        and conf_seed_ci[0] >= threshold
        and hold_item_ci[0] >= threshold
        and hold_seed_ci[0] >= threshold
    ):
        return "survives"
    return "partially_explained"


def _apply_rl_rule(
    conf_est: float,
    conf_item_ci: list[float],
    hold_est: float,
    hold_item_ci: list[float],
    complete: bool,
    paper_delta: float,
    margin: float,
) -> str:
    if not complete:
        return "inconclusive"
    thr = paper_delta - margin
    if (
        conf_item_ci[1] < paper_delta
        and conf_est <= thr
        and hold_item_ci[1] < paper_delta
        and hold_est <= thr
    ):
        return "fails"
    if conf_item_ci[0] >= thr and hold_item_ci[0] >= thr:
        return "supported"
    return "inconclusive"


class Verifier:
    """Track numeric and label checks against bundled summaries."""

    def __init__(self) -> None:
        self.num_checks = 0
        self.max_diff = 0.0
        self.label_checks = 0
        self.errors: list[str] = []

    def check_float(self, label: str, recomputed: float, stored: float) -> None:
        diff = abs(recomputed - stored)
        self.num_checks += 1
        if diff > self.max_diff:
            self.max_diff = diff
        if diff > TOL:
            self.errors.append(
                f"MISMATCH {label}: recomputed={recomputed:.8f} stored={stored:.8f} "
                f"diff={diff:.3e} > {TOL:.1e}"
            )

    def check_ci(self, label: str, recomputed: tuple[float, float], stored: list[float]) -> None:
        self.check_float(f"{label}[0]", recomputed[0], float(stored[0]))
        self.check_float(f"{label}[1]", recomputed[1], float(stored[1]))

    def check_label(self, label: str, recomputed: str, stored: str) -> None:
        self.label_checks += 1
        if recomputed != stored:
            self.errors.append(
                f"LABEL MISMATCH {label}: recomputed={recomputed!r} stored={stored!r}"
            )


def _fmt_ci(lo: float, hi: float) -> str:
    return f"[{lo:+.2f}, {hi:+.2f}]"


def _verify_pcbaseline(
    summary: dict[str, Any],
    seed_acc: dict[str, Any],
    ver: Verifier,
) -> list[str]:
    lines: list[str] = []
    models: list[str] = list(_require(summary, "models", "v4_pcbaseline_summary.json"))
    six_models: list[str] = list(_require(summary, "six_models", "v4_pcbaseline_summary.json"))
    arms: list[str] = list(_require(summary, "arms", "v4_pcbaseline_summary.json"))
    threshold = float(_require(summary, "threshold_pp", "v4_pcbaseline_summary.json"))
    complete = bool(_require(summary, "complete", "v4_pcbaseline_summary.json"))

    recomp_m8_primary_seed_ci: dict[str, tuple[float, float]] = {}
    recomp_m8_top2_seed_ci: dict[str, tuple[float, float]] = {}
    recomp_per_model_seed_ci: dict[str, dict[str, tuple[float, float]]] = {
        "confirmatory": {},
        "holdout": {},
    }

    lines.append("## v4 PC-baseline (recomputed from data/v4_pcbaseline_seed_accuracies.json)")
    for split in ("confirmatory", "holdout"):
        sp_sum = _require(summary, split, "v4_pcbaseline_summary.json")
        sp_models = _require(sp_sum, "models", f"v4_pcbaseline.{split}")

        lines.append(f"\n### {split.capitalize()} split (10 seeds per model)")
        lines.append(
            "| Model | H0 (%) | B0 (%) | Working LEACE (%) | rm_top1 (%) | rm_top2 (%) "
            "| H0 - B0 (pp) | H0 - LEACE (pp) | H0 - rm_top1 (pp, seed t-CI df=9; echoed item CI) "
            "| LEACE - rm_top1 (pp) |"
        )
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |")

        per_model_arm_means: dict[str, dict[str, float]] = {}
        per_model_contrast_obs: dict[str, dict[str, list[float]]] = {}
        per_model_contrast_mean: dict[str, dict[str, float]] = {}
        seed_keys_by_model: dict[str, list[str]] = {}

        for m in models:
            m_sum = _require(sp_models, m, f"v4_pcbaseline.{split}.models")
            m_seed_tbl = _require(
                _require(seed_acc, m, "v4_pcbaseline_seed_accuracies.json"),
                split,
                f"v4_pcbaseline_seed_accuracies.{m}",
            )
            seed_keys = sorted(m_seed_tbl.keys(), key=int)
            seed_keys_by_model[m] = seed_keys

            arm_means: dict[str, float] = {}
            for arm in arms:
                vals_pct = [100.0 * float(m_seed_tbl[s][arm]) for s in seed_keys]
                arm_mean = _mean(vals_pct)
                arm_means[arm] = arm_mean
                ver.check_float(
                    f"pc.{split}.{m}.acc.{arm}",
                    arm_mean,
                    float(m_sum["accuracy_pct"][arm]["mean"]),
                )
            per_model_arm_means[m] = arm_means

            c_obs: dict[str, list[float]] = {}
            c_mean: dict[str, float] = {}
            c_sci: dict[str, tuple[float, float]] = {}
            for cname, a, b in PC_CONTRASTS:
                diffs = [
                    100.0 * (float(m_seed_tbl[s][a]) - float(m_seed_tbl[s][b]))
                    for s in seed_keys
                ]
                est = _mean(diffs)
                sci = _seed_t_ci(diffs)
                c_obs[cname] = diffs
                c_mean[cname] = est
                c_sci[cname] = sci
                stored_c = m_sum["contrasts_pp"][cname]
                ver.check_float(f"pc.{split}.{m}.{cname}.est", est, float(stored_c["estimate"]))
                ver.check_ci(f"pc.{split}.{m}.{cname}.seed_ci95", sci, stored_c["seed_ci95"])
            per_model_contrast_obs[m] = c_obs
            per_model_contrast_mean[m] = c_mean
            recomp_per_model_seed_ci[split][m] = c_sci["M_authors_minus_B0_rm_top1"]

            echoed_item_ci = m_sum["contrasts_pp"]["M_authors_minus_B0_rm_top1"]["ci95"]
            lbl = MODEL_LABELS.get(m, m)
            lines.append(
                f"| {lbl} | {arm_means['M_authors']:.2f} | {arm_means['B0']:.2f} "
                f"| {arm_means['LEACE_pair_full']:.2f} | {arm_means['B0_rm_top1']:.2f} "
                f"| {arm_means['B0_rm_top2']:.2f} | {c_mean['M_authors_minus_B0']:+.2f} "
                f"| {c_mean['M_authors_minus_LEACE_pair_full']:+.2f} "
                f"| {c_mean['M_authors_minus_B0_rm_top1']:+.2f} "
                f"seed{_fmt_ci(*c_sci['M_authors_minus_B0_rm_top1'])} "
                f"(echoed item-boot {_fmt_ci(echoed_item_ci[0], echoed_item_ci[1])}) "
                f"| {c_mean['LEACE_pair_full_minus_B0_rm_top1']:+.2f} |"
            )

        # 8-model and 6-model aggregates
        for subset_key, subset_models in (("mean_8model", models), ("mean_6model", six_models)):
            sub_sum = _require(sp_sum, subset_key, f"v4_pcbaseline.{split}")
            for arm in arms:
                recomp_arm = _mean([per_model_arm_means[m][arm] for m in subset_models])
                ver.check_float(
                    f"pc.{split}.{subset_key}.acc.{arm}",
                    recomp_arm,
                    float(sub_sum["accuracy_pct"][arm]),
                )
            common_seeds = seed_keys_by_model[subset_models[0]]
            for cname, _, _ in PC_CONTRASTS:
                recomp_est = _mean([per_model_contrast_mean[m][cname] for m in subset_models])
                per_seed_means = [
                    _mean([per_model_contrast_obs[m][cname][idx] for m in subset_models])
                    for idx in range(len(common_seeds))
                ]
                recomp_sci = _seed_t_ci(per_seed_means)
                stored_c = sub_sum["contrasts_pp"][cname]
                ver.check_float(
                    f"pc.{split}.{subset_key}.{cname}.est",
                    recomp_est,
                    float(stored_c["estimate"]),
                )
                ver.check_ci(
                    f"pc.{split}.{subset_key}.{cname}.seed_ci95",
                    recomp_sci,
                    stored_c["seed_ci95"],
                )
                if subset_key == "mean_8model" and cname == "M_authors_minus_B0_rm_top1":
                    recomp_m8_primary_seed_ci[split] = recomp_sci
                if subset_key == "mean_8model" and cname == "M_authors_minus_B0_rm_top2":
                    recomp_m8_top2_seed_ci[split] = recomp_sci

        # Architecture-level 95% Student-t CI (df = 7)
        arch_vals = [per_model_contrast_mean[m]["M_authors_minus_B0_rm_top1"] for m in models]
        arch_ci = _seed_t_ci(arch_vals)
        ver.check_ci(f"pc.{split}.arch_level_t_ci95", arch_ci, sp_sum["arch_level_t_ci95"])

        # Paired fraction of H0 - B0 removed
        mean_h0_b0 = _mean([per_model_contrast_mean[m]["M_authors_minus_B0"] for m in models])
        frac_recomp = {
            "B0_rm_top1": (
                _mean([per_model_contrast_mean[m]["B0_rm_top1_minus_B0"] for m in models])
                / mean_h0_b0
            ),
            "LEACE_pair_full": (
                _mean([per_model_contrast_mean[m]["LEACE_pair_full_minus_B0"] for m in models])
                / mean_h0_b0
            ),
            "B0_rm_top2": (
                _mean([per_model_contrast_mean[m]["B0_rm_top2_minus_B0"] for m in models])
                / mean_h0_b0
            ),
        }
        stored_frac = _require(sp_sum, "frac_h0_minus_b0_removed", f"v4_pcbaseline.{split}")
        for fk, fv in frac_recomp.items():
            ver.check_float(f"pc.{split}.frac_removed.{fk}", fv, float(stored_frac[fk]))

        m8_acc = {arm: _mean([per_model_arm_means[m][arm] for m in models]) for arm in arms}
        m8_h0_b0 = _mean([per_model_contrast_mean[m]["M_authors_minus_B0"] for m in models])
        m8_h0_leace = _mean(
            [per_model_contrast_mean[m]["M_authors_minus_LEACE_pair_full"] for m in models]
        )
        m8_h0_rm1 = _mean(
            [per_model_contrast_mean[m]["M_authors_minus_B0_rm_top1"] for m in models]
        )
        m8_leace_rm1 = _mean(
            [per_model_contrast_mean[m]["LEACE_pair_full_minus_B0_rm_top1"] for m in models]
        )
        m8_item_ci = sp_sum["mean_primary_pp"]["ci95"]
        lines.append(
            f"| **8-model mean** | **{m8_acc['M_authors']:.2f}** | **{m8_acc['B0']:.2f}** "
            f"| **{m8_acc['LEACE_pair_full']:.2f}** | **{m8_acc['B0_rm_top1']:.2f}** "
            f"| **{m8_acc['B0_rm_top2']:.2f}** | **{m8_h0_b0:+.2f}** | **{m8_h0_leace:+.2f}** "
            f"| **{m8_h0_rm1:+.2f} seed{_fmt_ci(*recomp_m8_primary_seed_ci[split])} "
            f"(echoed item-boot {_fmt_ci(m8_item_ci[0], m8_item_ci[1])})** "
            f"| **{m8_leace_rm1:+.2f}** |"
        )
        m6_h0_rm1 = _mean(
            [per_model_contrast_mean[m]["M_authors_minus_B0_rm_top1"] for m in six_models]
        )
        m6_item_ci = sp_sum["mean_primary_6model_pp"]["ci95"]
        m6_sci = tuple(float(x) for x in sp_sum["mean_primary_6model_pp"]["seed_ci95"])
        lines.append(
            f"- 6-model out-of-sample subset (excl. GPT-2, Llama-2-7B): "
            f"H0 - rm_top1 = {m6_h0_rm1:+.2f} pp, "
            f"seed t-CI (df=9) {_fmt_ci(m6_sci[0], m6_sci[1])}, "
            f"echoed item-boot CI {_fmt_ci(m6_item_ci[0], m6_item_ci[1])}"
        )
        lines.append(
            f"- Architecture-level 95% Student-t CI (df=7) for H0 - rm_top1: {_fmt_ci(*arch_ci)} "
            f"(crosses T={threshold:.2f} pp)"
        )
        lines.append(
            f"- Paired fraction of (H0 - B0) removed: "
            f"rm_top1={frac_recomp['B0_rm_top1'] * 100:.1f}%, "
            f"LEACE_pair_full={frac_recomp['LEACE_pair_full'] * 100:.1f}%, "
            f"rm_top2={frac_recomp['B0_rm_top2'] * 100:.1f}%"
        )

    # Pre-registered PC-baseline rule check (item-bootstrap CIs echoed; seed t-CIs recomputed)
    recomp_pc_verdict = _apply_pc_rule(
        summary["confirmatory"]["mean_primary_pp"]["ci95"],
        recomp_m8_primary_seed_ci["confirmatory"],
        summary["holdout"]["mean_primary_pp"]["ci95"],
        recomp_m8_primary_seed_ci["holdout"],
        complete,
        threshold,
    )
    ver.check_label("pc.verdict", recomp_pc_verdict, str(summary["verdict"]))

    conf_top2_ci = summary["confirmatory"]["mean_8model"]["contrasts_pp"][
        "M_authors_minus_B0_rm_top2"
    ]["ci95"]
    hold_top2_ci = summary["holdout"]["mean_8model"]["contrasts_pp"][
        "M_authors_minus_B0_rm_top2"
    ]["ci95"]
    recomp_sec_verdict = _apply_pc_rule(
        conf_top2_ci,
        recomp_m8_top2_seed_ci["confirmatory"],
        hold_top2_ci,
        recomp_m8_top2_seed_ci["holdout"],
        complete,
        threshold,
    )
    ver.check_label(
        "pc.secondary_verdict_rm_top2",
        recomp_sec_verdict,
        str(summary["secondary_verdict_rm_top2"]),
    )

    # Per-model labels check
    stored_pm = summary["per_model_labels"]["M_authors_minus_B0_rm_top1"]["models"]
    for m in models:
        c_better = recomp_per_model_seed_ci["confirmatory"][m][0] > 0.0
        h_better = recomp_per_model_seed_ci["holdout"][m][0] > 0.0
        recomp_lbl = (
            "h0_better_both_splits"
            if (c_better and h_better)
            else "h0_not_better_in_at_least_one_split"
        )
        ver.check_label(f"pc.per_model_label.{m}", recomp_lbl, str(stored_pm[m]["label"]))

    lines.append(
        f"\n- Pre-registered PC-baseline rule at T = {threshold:.2f} pp "
        f"(recomputed seed t-CI + echoed item CI): `{recomp_pc_verdict}` "
        f"(secondary rm_top2 descriptive: `{recomp_sec_verdict}`)."
    )
    return lines


def _verify_real_leace(
    summary: dict[str, Any],
    seed_acc: dict[str, Any],
    ver: Verifier,
) -> list[str]:
    lines: list[str] = []
    paper_delta = float(_require(summary, "paper_mean_delta_pp", "v4_real_leace_summary.json"))
    margin = float(_require(summary, "margin_pp", "v4_real_leace_summary.json"))
    models = list(seed_acc.keys())

    lines.append("## v4 working LEACE (recomputed from data/v4_real_leace_seed_accuracies.json)")
    recomp_means: dict[str, dict[str, float]] = {"confirmatory": {}, "holdout": {}}

    for split in ("confirmatory", "holdout"):
        sp_sum = _require(summary, split, "v4_real_leace_summary.json")
        sp_models = _require(sp_sum, "models", f"v4_real_leace.{split}")
        per_model_c_obs: dict[str, dict[str, list[float]]] = {}
        per_model_c_mean: dict[str, dict[str, float]] = {}
        seed_keys_ref: list[str] = []

        for m in models:
            m_sum = _require(sp_models, m, f"v4_real_leace.{split}.models")
            m_seed_tbl = _require(seed_acc[m], split, f"v4_real_leace_seed_accuracies.{m}")
            seed_keys = sorted(m_seed_tbl.keys(), key=int)
            seed_keys_ref = seed_keys

            for arm, arm_blk in m_sum["accuracy_pct"].items():
                arm_mean = _mean([100.0 * float(m_seed_tbl[s][arm]) for s in seed_keys])
                ver.check_float(f"rl.{split}.{m}.acc.{arm}", arm_mean, float(arm_blk["mean"]))

            c_obs: dict[str, list[float]] = {}
            c_mean: dict[str, float] = {}
            for cname, a, b in RL_CONTRASTS:
                diffs = [
                    100.0 * (float(m_seed_tbl[s][a]) - float(m_seed_tbl[s][b]))
                    for s in seed_keys
                ]
                est = _mean(diffs)
                sci = _seed_t_ci(diffs)
                c_obs[cname] = diffs
                c_mean[cname] = est
                stored_c = m_sum["contrasts_pp"][cname]
                ver.check_float(f"rl.{split}.{m}.{cname}.est", est, float(stored_c["estimate"]))
                ver.check_ci(f"rl.{split}.{m}.{cname}.seed_ci95", sci, stored_c["seed_ci95"])
            per_model_c_obs[m] = c_obs
            per_model_c_mean[m] = c_mean

        # 8-model means
        desc_sum = sp_sum["mean_descriptive_pp"]
        targets = (
            ("M_authors_minus_LEACE_pair_full", sp_sum["mean_primary_pp"]),
            ("M_authors_minus_LEACE_full", sp_sum["mean_identity_arm_pp"]),
            ("M_authors_minus_LEACE_canon_full", desc_sum["M_authors_minus_LEACE_canon_full"]),
            ("M_authors_minus_LEACE_rel_full", desc_sum["M_authors_minus_LEACE_rel_full"]),
            ("M_authors_minus_LEACE_pair_20", desc_sum["M_authors_minus_LEACE_pair_20"]),
            ("LEACE_pair_full_minus_B0", desc_sum["LEACE_pair_full_minus_B0"]),
        )
        for cname, stored_stat in targets:
            est = _mean([per_model_c_mean[m][cname] for m in models])
            per_seed = [
                _mean([per_model_c_obs[m][cname][idx] for m in models])
                for idx in range(len(seed_keys_ref))
            ]
            sci = _seed_t_ci(per_seed)
            ver.check_float(f"rl.{split}.mean8.{cname}.est", est, float(stored_stat["estimate"]))
            ver.check_ci(f"rl.{split}.mean8.{cname}.seed_ci95", sci, stored_stat["seed_ci95"])
            recomp_means[split][cname] = est

        rm_sp = recomp_means[split]
        lines.append(
            f"- {split}: H0 - LEACE_pair_full = "
            f"{rm_sp['M_authors_minus_LEACE_pair_full']:+.2f} pp "
            f"(echoed item-boot CI {_fmt_ci(*sp_sum['mean_primary_pp']['ci95'])}, "
            f"recomputed seed t-CI {_fmt_ci(*sp_sum['mean_primary_pp']['seed_ci95'])}); "
            f"canonical = {rm_sp['M_authors_minus_LEACE_canon_full']:+.2f} pp; "
            f"relation = {rm_sp['M_authors_minus_LEACE_rel_full']:+.2f} pp; "
            f"matched-20D H0 - LEACE_pair_20 = "
            f"{rm_sp['M_authors_minus_LEACE_pair_20']:+.2f} pp"
        )

    complete = bool(summary["confirmatory"]["complete"] and summary["holdout"]["complete"])
    sens = summary["sensitivity_verdicts"]
    for cname, key_in_sens in (
        ("M_authors_minus_LEACE_pair_full", "M_authors_minus_LEACE_pair_full"),
        ("M_authors_minus_LEACE_canon_full", "M_authors_minus_LEACE_canon_full"),
        ("M_authors_minus_LEACE_rel_full", "M_authors_minus_LEACE_rel_full"),
    ):
        if cname == "M_authors_minus_LEACE_pair_full":
            c_ci = summary["confirmatory"]["mean_primary_pp"]["ci95"]
            h_ci = summary["holdout"]["mean_primary_pp"]["ci95"]
        else:
            c_ci = summary["confirmatory"]["mean_descriptive_pp"][cname]["ci95"]
            h_ci = summary["holdout"]["mean_descriptive_pp"][cname]["ci95"]
        recomp_lbl = _apply_rl_rule(
            recomp_means["confirmatory"][cname],
            c_ci,
            recomp_means["holdout"][cname],
            h_ci,
            complete,
            paper_delta,
            margin,
        )
        ver.check_label(f"rl.rule.{cname}", recomp_lbl, str(sens[key_in_sens]))
        if cname == "M_authors_minus_LEACE_pair_full":
            ver.check_label("rl.verdict", recomp_lbl, str(summary["verdict"]))

    lines.append(
        f"- Pre-registered working-LEACE rule (vs {paper_delta:.1f} pp, margin {margin:.1f} pp): "
        f"pair=`{summary['verdict']}`, "
        f"canonical=`{sens['M_authors_minus_LEACE_canon_full']}`, "
        f"relation=`{sens['M_authors_minus_LEACE_rel_full']}`."
    )
    return lines


def main(data_dir: Path | None = None) -> int:
    base = data_dir if data_dir is not None else Path(__file__).resolve().parent / "data"
    rl_sum = _load_json(base / "v4_real_leace_summary.json")
    pc_sum = _load_json(base / "v4_pcbaseline_summary.json")
    rl_seeds = _load_json(base / "v4_real_leace_seed_accuracies.json")
    pc_seeds = _load_json(base / "v4_pcbaseline_seed_accuracies.json")

    ver = Verifier()
    pc_lines = _verify_pcbaseline(pc_sum, pc_seeds, ver)
    rl_lines = _verify_real_leace(rl_sum, rl_seeds, ver)

    print("# v4 Working-LEACE and PC-Baseline CPU Replay")
    print()
    for line in pc_lines:
        print(line)
    print()
    for line in rl_lines:
        print(line)
    print()
    print("## Verification summary")
    print(
        f"- Numeric checks (arm means, observed contrasts, seed t-CIs df=9, arch t-CI df=7, "
        f"8/6-model means, paired fractions): {ver.num_checks} checked, max abs diff = "
        f"{ver.max_diff:.3e} (tolerance = {TOL:.1e})"
    )
    print(f"- Pre-registered rule label checks: {ver.label_checks} checked")
    print(
        "- Note: item-bootstrap 95% CIs are echoed from the bundled summary JSONs and are not "
        "recomputable from per-seed accuracy tables (per-item arrays live in runtime/ in the "
        "full repo)."
    )
    print()
    print("## Verdict (scoped)")
    print(
        "- Verdict label: falsified (scoped to the Table-2 headline comparison) — official-code "
        "bug (identity-map LEACE in the Table-2 arm) + weak baseline; see docs/VERDICT.md for the "
        "canonical claim, scope, and known limits."
    )

    if ver.errors:
        print("\nVerification errors:", file=sys.stderr)
        for err in ver.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
