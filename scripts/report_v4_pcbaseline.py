#!/usr/bin/env python3
"""Render runtime/v4_pcbaseline/summary.json as Markdown tables to stdout."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUMMARY = ROOT / "runtime" / "v4_pcbaseline" / "summary.json"
PHASES = ("confirmatory", "holdout")
PARITY_ARMS = ("M_authors", "B0", "LEACE_pair_full")
PRIMARY_CONTRAST = "M_authors_minus_B0_rm_top1"
SECONDARY_CONTRAST = "M_authors_minus_B0_rm_top2"


def _is_finite(val: Any) -> bool:
    try:
        return val is not None and math.isfinite(float(val))
    except (TypeError, ValueError):
        return False


def _fmt(val: Any, spec: str = ".2f") -> str:
    if not _is_finite(val):
        return "—"
    return format(float(val), spec)


def _fmt_acc(entry: Any) -> str:
    if isinstance(entry, dict):
        return _fmt(entry.get("mean"), ".2f")
    return _fmt(entry, ".2f")


def _fmt_item_ci(stat: dict[str, Any] | None) -> str:
    if not stat:
        return "—"
    est = stat.get("estimate")
    ci = stat.get("ci95")
    if not _is_finite(est) or not ci or len(ci) != 2 or not (_is_finite(ci[0]) and _is_finite(ci[1])):
        return "—"
    return f"{float(est):+.2f} [{float(ci[0]):+.2f}, {float(ci[1]):+.2f}]"


def _fmt_seed_ci(stat: dict[str, Any] | None, n_denom: int | None = None) -> str:
    if not stat:
        return "—"
    sci = stat.get("seed_ci95")
    if not sci or len(sci) != 2 or not (_is_finite(sci[0]) and _is_finite(sci[1])):
        base = "—"
    else:
        base = f"[{float(sci[0]):+.2f}, {float(sci[1]):+.2f}]"
    nonpos = stat.get("n_seeds_nonpositive")
    if nonpos is not None and n_denom is not None:
        return f"{base} ({int(nonpos)}/{int(n_denom)})"
    if nonpos is not None:
        return f"{base} ({int(nonpos)})"
    return base


def _fmt_ci_pair(ci: Any) -> str:
    if not ci or len(ci) != 2 or not (_is_finite(ci[0]) and _is_finite(ci[1])):
        return "—"
    return f"[{float(ci[0]):+.2f}, {float(ci[1]):+.2f}]"


def _fmt_frac(val: Any) -> str:
    if not _is_finite(val):
        return "—"
    v = float(val)
    return f"{100.0 * v:.1f}% ({v:.3f})"


def _section_verdict(summary: dict[str, Any]) -> str:
    sec_note = summary.get(
        "secondary_verdict_rm_top2_note",
        "descriptive_only: the pre-registration assigns no label to this contrast; "
        "the label is the same function applied for convenience",
    )
    lines = [
        "## Verdict",
        "",
        f"- **Primary contrast**: `{summary.get('primary_contrast', PRIMARY_CONTRAST)}` (threshold `T = {_fmt(summary.get('threshold_pp', 8.55), '.2f')} pp`)",
        f"- **Primary verdict**: `{summary.get('verdict', 'inconclusive')}` (complete=`{summary.get('complete', False)}`)",
        f"- **Rule basis**: {summary.get('verdict_reason', '—')}",
        f"- **Secondary (`{SECONDARY_CONTRAST}`)**: `{summary.get('secondary_verdict_rm_top2', 'inconclusive')}` ({sec_note})",
    ]
    for phase in PHASES:
        blk = summary.get(phase, {})
        m8 = blk.get("mean_8model")
        m6 = blk.get("mean_6model")
        p8 = m8["contrasts_pp"].get(PRIMARY_CONTRAST) if m8 else None
        p6 = m6["contrasts_pp"].get(PRIMARY_CONTRAST) if m6 else None
        h0_b0 = blk.get("mean_h0_minus_b0_pp") or (m8["contrasts_pp"].get("M_authors_minus_B0") if m8 else None)
        n8 = m8.get("n_models", 0) if m8 else 0
        n6 = m6.get("n_models", 0) if m6 else 0
        c8_denom = p8.get("n_common_seeds") if p8 else None
        c6_denom = p6.get("n_common_seeds") if p6 else None
        aci = blk.get("arch_level_t_ci95")
        df_arch = max(n8 - 1, 0)
        frac = blk.get("frac_h0_minus_b0_removed") or {}
        lines.append(
            f"- **{phase.capitalize()} 8-model mean** ({n8}/8): "
            f"item {_fmt_item_ci(p8)}, seed t-CI {_fmt_seed_ci(p8, c8_denom)}, "
            f"arch-level t-CI (df={df_arch}) {_fmt_ci_pair(aci)}"
        )
        lines.append(
            f"- **{phase.capitalize()} observed H0 − B0 & fraction removed** ({n8}/8): "
            f"H0 − B0 {_fmt_item_ci(h0_b0)} (seed t-CI {_fmt_seed_ci(h0_b0, c8_denom)}); "
            f"fraction removed: `B0_rm_top1` {_fmt_frac(frac.get('B0_rm_top1'))}, "
            f"`LEACE_pair_full` {_fmt_frac(frac.get('LEACE_pair_full'))}"
        )
        lines.append(
            f"- **{phase.capitalize()} 6-model mean** ({n6}/6): "
            f"item {_fmt_item_ci(p6)}, seed t-CI {_fmt_seed_ci(p6, c6_denom)}"
        )

    pml = summary.get("per_model_labels", {})
    for cname in (PRIMARY_CONTRAST, SECONDARY_CONTRAST):
        entry = pml.get(cname)
        if not entry:
            continue
        cnt = entry.get("counts", {})
        lines.append(
            f"- **Per-model seed-t-CI counts (`{cname}`)**: "
            f"confirmatory `h0_better`={cnt.get('confirmatory_h0_better', 0)}/8, "
            f"holdout `h0_better`={cnt.get('holdout_h0_better', 0)}/8, "
            f"`h0_better_both_splits`={cnt.get('h0_better_both_splits', 0)}/8, "
            f"`h0_not_better_in_at_least_one_split`={cnt.get('h0_not_better_in_at_least_one_split', 0)}/8, "
            f"`inconclusive`={cnt.get('inconclusive', 0)}/8"
        )

    leak = summary.get("leakage_audit_totals", {})
    if leak:
        lines.append(
            "- **Leakage audit totals**: "
            f"train_test_fact_overlap={leak.get('train_test_fact_overlap', 0)}, "
            f"fit_eval_prompt_text_overlap={leak.get('fit_eval_prompt_text_overlap', 0)}, "
            f"fit_eval_row_hash_overlap={leak.get('fit_eval_row_hash_overlap', 0)}"
        )
    return "\n".join(lines)


def _section_gap_decomposition(summary: dict[str, Any]) -> str:
    lines = [
        "## Gap decomposition (8-model mean)",
        "",
        "| Split | Contrast | Remaining H0 − arm (pp, item 95% CI) | Seed t-CI (df=9) | Lift over B0 (arm − B0, pp) | Fraction of H0 − B0 removed |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    row_specs = [
        ("H0 − B0 (raw cosine / identity LEACE)", "M_authors_minus_B0", None, None),
        ("H0 − LEACE_pair_full (working LEACE)", "M_authors_minus_LEACE_pair_full", "LEACE_pair_full_minus_B0", "LEACE_pair_full"),
        ("H0 − B0_rm_top1 (top-1 PC removed)", "M_authors_minus_B0_rm_top1", "B0_rm_top1_minus_B0", "B0_rm_top1"),
        ("H0 − B0_rm_top2 (top-2 PCs removed, secondary)", "M_authors_minus_B0_rm_top2", "B0_rm_top2_minus_B0", "B0_rm_top2"),
    ]
    for phase in PHASES:
        blk = summary.get(phase, {})
        m8 = blk.get("mean_8model")
        c8 = m8.get("contrasts_pp", {}) if m8 else {}
        frac = blk.get("frac_h0_minus_b0_removed") or {}
        for label, rem_key, lift_key, frac_key in row_specs:
            rem_stat = c8.get(rem_key)
            lift_stat = c8.get(lift_key) if lift_key else None
            lift_str = f"{float(lift_stat['estimate']):+.2f}" if (lift_stat and _is_finite(lift_stat.get("estimate"))) else "—"
            frac_str = _fmt_frac(frac.get(frac_key)) if frac_key else "0.0% (0.000)"
            denom = rem_stat.get("n_common_seeds") if rem_stat else None
            lines.append(
                f"| {phase.capitalize()} | {label} | {_fmt_item_ci(rem_stat)} | "
                f"{_fmt_seed_ci(rem_stat, denom)} | {lift_str} | {frac_str} |"
            )
    return "\n".join(lines)


def _section_primary_tables(summary: dict[str, Any]) -> str:
    models = summary.get("models", [])
    pml_top1 = summary.get("per_model_labels", {}).get(PRIMARY_CONTRAST, {}).get("models", {})
    lines = ["## Primary results (per-model, per-split)"]
    for phase in PHASES:
        blk = summary.get(phase, {})
        lines.extend(
            [
                "",
                f"### {phase.capitalize()} seeds",
                "",
                "| Model | Valid | H0 (%) | B0 (%) | Real LEACE (%) | rm_top1 (%) | rm_top2 (%) | "
                "H0 − rm_top1 (item 95% CI) | H0 − rm_top1 seed t-CI (≤0 seeds) | "
                "H0 − rm_top2 (item 95% CI) | H0 − rm_top2 seed t-CI (≤0 seeds) | Split label |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for m in models:
            mb = blk.get("models", {}).get(m, {})
            n_val = mb.get("n_seeds_valid", 0)
            n_run = mb.get("n_seeds_run", 0)
            split_lbl = pml_top1.get(m, {}).get(phase, "—")
            if "accuracy_pct" not in mb or n_val == 0:
                lines.append(f"| {m} | {n_val}/{n_run} | — | — | — | — | — | — | — | — | — | `{split_lbl}` |")
                continue
            a = mb["accuracy_pct"]
            c = mb["contrasts_pp"]
            p1 = c.get(PRIMARY_CONTRAST)
            p2 = c.get(SECONDARY_CONTRAST)
            lines.append(
                f"| {m} | {n_val}/{n_run} | "
                f"{_fmt_acc(a.get('M_authors'))} | {_fmt_acc(a.get('B0'))} | "
                f"{_fmt_acc(a.get('LEACE_pair_full'))} | {_fmt_acc(a.get('B0_rm_top1'))} | "
                f"{_fmt_acc(a.get('B0_rm_top2'))} | "
                f"{_fmt_item_ci(p1)} | {_fmt_seed_ci(p1, n_val)} | "
                f"{_fmt_item_ci(p2)} | {_fmt_seed_ci(p2, n_val)} | `{split_lbl}` |"
            )

        for label, key in (
            ("**8-model mean**", "mean_8model"),
            ("**6-model mean (excl. GPT-2, Llama-2-7B)**", "mean_6model"),
        ):
            sub = blk.get(key)
            if not sub:
                continue
            a = sub.get("accuracy_pct", {})
            c = sub.get("contrasts_pp", {})
            p1 = c.get(PRIMARY_CONTRAST)
            p2 = c.get(SECONDARY_CONTRAST)
            d1 = p1.get("n_common_seeds") if p1 else None
            d2 = p2.get("n_common_seeds") if p2 else None
            lines.append(
                f"| {label} | {sub.get('n_models', 0)}/{sub.get('n_models_expected', 0)} | "
                f"{_fmt_acc(a.get('M_authors'))} | {_fmt_acc(a.get('B0'))} | "
                f"{_fmt_acc(a.get('LEACE_pair_full'))} | {_fmt_acc(a.get('B0_rm_top1'))} | "
                f"{_fmt_acc(a.get('B0_rm_top2'))} | "
                f"**{_fmt_item_ci(p1)}** | **{_fmt_seed_ci(p1, d1)}** | "
                f"{_fmt_item_ci(p2)} | {_fmt_seed_ci(p2, d2)} | |"
            )
    return "\n".join(lines)


def _section_secondary_tables(summary: dict[str, Any]) -> str:
    models = summary.get("models", [])
    lines = ["## Secondary arms and contrasts (Ha variants, H0 − LEACE, LEACE − rm_top1)"]
    for phase in PHASES:
        blk = summary.get(phase, {})
        lines.extend(
            [
                "",
                f"### {phase.capitalize()} seeds",
                "",
                "| Model | rm_top1_Ha (%) | rm_top2_Ha (%) | H0 − rm_top1_Ha | H0 − rm_top2_Ha | "
                "H0 − LEACE | LEACE − rm_top1 | LEACE − B0 | rm_top1 − B0 | H0 − B0 |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for m in models:
            mb = blk.get("models", {}).get(m, {})
            if "accuracy_pct" not in mb or mb.get("n_seeds_valid", 0) == 0:
                lines.append(f"| {m} | — | — | — | — | — | — | — | — | — |")
                continue
            a = mb["accuracy_pct"]
            c = mb["contrasts_pp"]
            lines.append(
                f"| {m} | {_fmt_acc(a.get('B0_rm_top1_Ha'))} | {_fmt_acc(a.get('B0_rm_top2_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0_rm_top1_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0_rm_top2_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_LEACE_pair_full'))} | "
                f"{_fmt_item_ci(c.get('LEACE_pair_full_minus_B0_rm_top1'))} | "
                f"{_fmt_item_ci(c.get('LEACE_pair_full_minus_B0'))} | "
                f"{_fmt_item_ci(c.get('B0_rm_top1_minus_B0'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0'))} |"
            )

        for label, key in (
            ("**8-model mean**", "mean_8model"),
            ("**6-model mean**", "mean_6model"),
        ):
            sub = blk.get(key)
            if not sub:
                continue
            a = sub.get("accuracy_pct", {})
            c = sub.get("contrasts_pp", {})
            lines.append(
                f"| {label} | {_fmt_acc(a.get('B0_rm_top1_Ha'))} | {_fmt_acc(a.get('B0_rm_top2_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0_rm_top1_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0_rm_top2_Ha'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_LEACE_pair_full'))} | "
                f"{_fmt_item_ci(c.get('LEACE_pair_full_minus_B0_rm_top1'))} | "
                f"{_fmt_item_ci(c.get('LEACE_pair_full_minus_B0'))} | "
                f"{_fmt_item_ci(c.get('B0_rm_top1_minus_B0'))} | "
                f"{_fmt_item_ci(c.get('M_authors_minus_B0'))} |"
            )
    return "\n".join(lines)


def _section_diagnostics(summary: dict[str, Any]) -> str:
    models = summary.get("models", [])
    lines = ["## Diagnostics (mean over valid seeds)"]
    for phase in PHASES:
        blk = summary.get(phase, {})
        lines.extend(
            [
                "",
                f"### {phase.capitalize()} seeds",
                "",
                r"| Model | \|cos(PC1_Xp, mean_Xp)\| | \|cos(PC1_Xp, PC1_Ha)\| | PC1_Xp var | PC2_Xp var | PC1_Ha var | PC2_Ha var | "
                "Rel Δq LEACE | Rel Δq rm_top1 | Rel Δq rm_top2 | Max LEACE gap after | Fit dtype |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for m in models:
            mb = blk.get("models", {}).get(m, {})
            d = mb.get("diagnostics_mean")
            e = mb.get("erasure_pair")
            if not d or not e:
                lines.append(f"| {m} | — | — | — | — | — | — | — | — | — | — | — |")
                continue
            rc = d.get("rel_change_queries", {})
            dtypes = ",".join(e.get("fit_dtypes", [])) or "—"
            lines.append(
                f"| {m} | {_fmt(d.get('abs_cos_pc1_xp_mean_dir_xp'), '.4f')} | "
                f"{_fmt(d.get('abs_cos_pc1_xp_pc1_ha'), '.4f')} | "
                f"{_fmt(d.get('pc1_xp_var_share'), '.4f')} | "
                f"{_fmt(d.get('pc2_xp_var_share'), '.4f')} | "
                f"{_fmt(d.get('pc1_ha_var_share'), '.4f')} | "
                f"{_fmt(d.get('pc2_ha_var_share'), '.4f')} | "
                f"{_fmt(rc.get('LEACE_pair_full'), '.4f')} | "
                f"{_fmt(rc.get('B0_rm_top1'), '.4f')} | "
                f"{_fmt(rc.get('B0_rm_top2'), '.4f')} | "
                f"{_fmt(e.get('max_class_mean_gap_rel_after'), '.2e')} | {dtypes} |"
            )
    return "\n".join(lines)


def _section_parity(summary: dict[str, Any]) -> str:
    models = summary.get("models", [])
    rows: list[tuple[str, str, dict[str, Any]]] = []
    for phase in PHASES:
        blk = summary.get(phase, {})
        for m in models:
            mb = blk.get("models", {}).get(m, {})
            par = mb.get("parity_vs_v4")
            if par and par.get("n_seeds_compared", 0) > 0:
                rows.append((m, phase, par))

    lines = ["## Parity vs stored v4 files"]
    if not rows:
        lines.extend(["", "No overlapping stored v4 files found."])
        return "\n".join(lines)

    lines.extend(
        [
            "",
            "| Model | Split | Seeds exact / compared | Max item diff | "
            "M_authors (exact, max item, max pp) | B0 (exact, max item, max pp) | "
            "LEACE_pair_full (exact, max item, max pp) |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for m, phase, par in rows:
        n_comp = par["n_seeds_compared"]
        by_arm = par.get("by_arm", {})
        cells = []
        for arm in PARITY_ARMS:
            a = by_arm.get(arm, {})
            cells.append(
                f"{a.get('n_seeds_exact', 0)}/{n_comp}, "
                f"{a.get('max_item_diff', '—')}, "
                f"{_fmt(a.get('max_acc_diff_pp'), '.3f')} pp"
            )
        lines.append(
            f"| {m} | {phase} | {par.get('n_seeds_exact', 0)}/{n_comp} | "
            f"{par.get('max_item_diff', '—')} | " + " | ".join(cells) + " |"
        )
    return "\n".join(lines)


def render_report(summary: dict[str, Any]) -> str:
    """Render all Markdown report sections from a v4 PC-baseline summary dict."""
    sections = [
        _section_verdict(summary),
        _section_gap_decomposition(summary),
        _section_primary_tables(summary),
        _section_secondary_tables(summary),
        _section_diagnostics(summary),
        _section_parity(summary),
    ]
    return "# v4 PC-baseline report\n\n" + "\n\n".join(sections) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Print v4 PC-baseline Markdown tables from summary.json.")
    parser.add_argument(
        "--summary",
        type=Path,
        default=DEFAULT_SUMMARY,
        help="Path to runtime/v4_pcbaseline/summary.json",
    )
    args = parser.parse_args()
    summary = json.loads(args.summary.read_text())
    print(render_report(summary), end="")


if __name__ == "__main__":
    main()
