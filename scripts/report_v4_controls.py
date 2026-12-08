#!/usr/bin/env python3
"""Render runtime/v4_controls/summary.json as Markdown tables to stdout."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUMMARY = ROOT / "runtime" / "v4_controls" / "summary.json"
PHASES = ("confirmatory", "holdout")
PARITY_ARMS = ("M_authors", "B0", "LEACE_pair_full")


def _fmt(val: float | int | None, spec: str = ".2f") -> str:
    if val is None:
        return "—"
    return format(float(val), spec)


def _fmt_ci_pp(entry: dict[str, Any] | None) -> str:
    if not entry:
        return "—"
    est = entry.get("estimate_pp")
    ci = entry.get("ci95_pp")
    if est is None or not ci or len(ci) != 2:
        return "—"
    return f"{float(est):+.2f} [{float(ci[0]):+.2f}, {float(ci[1]):+.2f}]"


def _fmt_val_ci(val: float | None, ci: list[float] | None) -> str:
    if val is None:
        return "—"
    if ci and len(ci) == 2 and ci[0] is not None and ci[1] is not None:
        return f"{float(val):+.2f} [{float(ci[0]):+.2f}, {float(ci[1]):+.2f}]"
    return f"{float(val):+.2f}"


def _active_splits(summary: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    models = summary.get("models", [])
    rows: list[tuple[str, str, dict[str, Any]]] = []
    for model in models:
        for phase in PHASES:
            blk = summary.get(phase, {}).get("models", {}).get(model)
            if blk and blk.get("n_seeds_run", 0) > 0:
                rows.append((model, phase, blk))
    return rows


def _section_accuracies(summary: dict[str, Any]) -> str | None:
    arms = summary.get("arms", [])
    active = [(m, p, b) for m, p, b in _active_splits(summary) if "accuracy_pct" in b]
    if not active or not arms:
        return None
    lines = [
        "## (a) Per-arm accuracy (%)",
        "",
        "| Model | Split | Seeds | " + " | ".join(arms) + " |",
        "| --- | --- | --- | " + " | ".join("---" for _ in arms) + " |",
    ]
    for model, phase, blk in active:
        accs = blk["accuracy_pct"]
        seeds_str = f"{blk['n_seeds_run']}/{blk.get('n_seeds_expected', blk['n_seeds_run'])}"
        vals = [_fmt(accs.get(arm, {}).get("mean"), ".2f") for arm in arms]
        lines.append(f"| {model} | {phase} | {seeds_str} | " + " | ".join(vals) + " |")
    return "\n".join(lines)


def _section_contrasts(summary: dict[str, Any]) -> str | None:
    arms = summary.get("arms", [])
    active = [(m, p, b) for m, p, b in _active_splits(summary) if "contrasts_pp" in b]
    if not active or not arms:
        return None
    lines = ["## (b) Lift over B0 and H0 gap (pp, item-bootstrap 95% CI)"]
    for model, phase, blk in active:
        seeds_str = f"{blk['n_seeds_run']}/{blk.get('n_seeds_expected', blk['n_seeds_run'])}"
        contrasts = blk["contrasts_pp"]
        lines.extend(
            [
                "",
                f"### {model} — {phase} ({seeds_str} seeds)",
                "",
                "| Arm | Lift over B0 (arm - B0, pp) | H0 gap (M_authors - arm, pp) |",
                "| --- | --- | --- |",
            ]
        )
        for arm in arms:
            lift = "— (ref)" if arm == "B0" else _fmt_ci_pp(contrasts.get(f"{arm}_minus_B0"))
            gap = "— (ref)" if arm == "M_authors" else _fmt_ci_pp(contrasts.get(f"M_authors_minus_{arm}"))
            lines.append(f"| {arm} | {lift} | {gap} |")
    return "\n".join(lines)


def _section_edit_diag(summary: dict[str, Any]) -> str | None:
    arms = summary.get("arms", [])
    active = [(m, p, b) for m, p, b in _active_splits(summary) if b.get("edit_summary")]
    if not active:
        return None
    lines = ["## (c) Edit diagnostics (mean over seeds)"]
    for model, phase, blk in active:
        seeds_str = f"{blk['n_seeds_run']}/{blk.get('n_seeds_expected', blk['n_seeds_run'])}"
        edit_summary = blk["edit_summary"]
        ordered_arms = [a for a in arms if a in edit_summary]
        for extra in edit_summary:
            if extra not in ordered_arms:
                ordered_arms.append(extra)
        lines.extend(
            [
                "",
                f"### {model} — {phase} ({seeds_str} seeds)",
                "",
                r"| Arm | Mean rel. query change | sv2/sv1 | \|cos(edit, mean dir)\| | \|cos(edit, PC1)\| |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for arm in ordered_arms:
            d = edit_summary[arm]
            lines.append(
                f"| {arm} | {_fmt(d.get('rel_change_mean'), '.4f')} | "
                f"{_fmt(d.get('sv2_over_sv1'), '.2e')} | "
                f"{_fmt(d.get('abs_cos_mean_dir'), '.4f')} | "
                f"{_fmt(d.get('abs_cos_pc1'), '.4f')} |"
            )
    return "\n".join(lines)


def _section_heldout_erasure(summary: dict[str, Any]) -> str | None:
    models = summary.get("models", [])
    model_blocks: list[tuple[str, list[tuple[str, dict[str, Any]]]]] = []
    for model in models:
        splits_ho: list[tuple[str, dict[str, Any]]] = []
        for phase in PHASES:
            blk = summary.get(phase, {}).get("models", {}).get(model)
            ho = blk.get("heldout_erasure_summary") if blk else None
            if ho:
                splits_ho.append((phase, ho))
        if splits_ho:
            model_blocks.append((model, splits_ho))
    if not model_blocks:
        return None
    lines = ["## (d) Held-out erasure diagnostics (mean over seeds)"]
    for model, splits_ho in model_blocks:
        lines.extend(
            [
                "",
                f"### {model}",
                "",
                "| Split | Eraser | Class-mean gap before | Class-mean gap after | Gap ratio | CV AUC before | CV AUC after |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for phase, ho in splits_ho:
            for eraser, vals in ho.items():
                lines.append(
                    f"| {phase} | {eraser} | "
                    f"{_fmt(vals.get('class_mean_gap_before'), '.4f')} | "
                    f"{_fmt(vals.get('class_mean_gap_after'), '.4f')} | "
                    f"{_fmt(vals.get('gap_ratio'), '.4f')} | "
                    f"{_fmt(vals.get('cv_auc_before'), '.4f')} | "
                    f"{_fmt(vals.get('cv_auc_after'), '.4f')} |"
                )
    return "\n".join(lines)


def _section_templated(summary: dict[str, Any]) -> str | None:
    templated = summary.get("templated") or {}
    models = summary.get("models", [])
    readings = summary.get("readings") or {}
    present_models = [m for m in models if m in templated]
    for extra in templated:
        if extra not in present_models:
            present_models.append(extra)
    if not present_models:
        return None

    lines = [
        "## (e) Table-6 templated lookup (%)",
        "",
        "| Model / Source | Lookup | Full (%) | H0_sheaf_20d (%) | LEACE_preserved (%) | LEACE - Full (pp) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for model in present_models:
        trow = templated[model]
        for lookup_label, key in (("easy", "easy_lookup"), ("hard", "hard_lookup")):
            d = trow.get(key) or {}
            full_pct = 100.0 * float(d["Full"]) if "Full" in d else None
            h0_pct = 100.0 * float(d["H0_sheaf_20d"]) if "H0_sheaf_20d" in d else None
            leace_pct = 100.0 * float(d["LEACE_preserved"]) if "LEACE_preserved" in d else None
            diff_pp = (
                leace_pct - full_pct if leace_pct is not None and full_pct is not None else None
            )
            lines.append(
                f"| {model} | {lookup_label} | {_fmt(full_pct, '.2f')} | "
                f"{_fmt(h0_pct, '.2f')} | {_fmt(leace_pct, '.2f')} | {_fmt(diff_pp, '+.2f')} |"
            )

    for model in models:
        ref = (readings.get(model) or {}).get("R6", {}).get("paper_reference_pct")
        if ref:
            full_ref = ref.get("Full")
            h0_ref = ref.get("H0_sheaf_20d")
            leace_ref = ref.get("LEACE_preserved")
            diff_ref = (
                float(leace_ref) - float(full_ref)
                if leace_ref is not None and full_ref is not None
                else None
            )
            lines.append(
                f"| Paper Table 6 ({model}) | paper ref | {_fmt(full_ref, '.1f')} | "
                f"{_fmt(h0_ref, '.1f')} | {_fmt(leace_ref, '.1f')} | {_fmt(diff_ref, '+.1f')} |"
            )
    return "\n".join(lines)


def _section_parity(summary: dict[str, Any]) -> str | None:
    rows: list[tuple[str, str, dict[str, Any]]] = []
    for model in summary.get("models", []):
        for phase in PHASES:
            blk = summary.get(phase, {}).get("models", {}).get(model)
            par = blk.get("parity_vs_v4") if blk else None
            if par and par.get("n_seeds_compared", 0) > 0:
                rows.append((model, phase, par))
    if not rows:
        return None
    lines = [
        "## (f) Parity vs stored v4 files",
        "",
        "| Model | Split | Seeds exact / compared | Max item diff | "
        "M_authors (exact, max item, max pp) | B0 (exact, max item, max pp) | "
        "LEACE_pair_full (exact, max item, max pp) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for model, phase, par in rows:
        n_comp = par["n_seeds_compared"]
        by_arm = par.get("by_arm", {})
        arm_cells = []
        for arm in PARITY_ARMS:
            a = by_arm.get(arm, {})
            arm_cells.append(
                f"{a.get('n_seeds_exact', 0)}/{n_comp}, "
                f"{a.get('max_item_diff', '—')}, "
                f"{_fmt(a.get('max_acc_diff_pp'), '.3f')} pp"
            )
        lines.append(
            f"| {model} | {phase} | {par.get('n_seeds_exact', 0)}/{n_comp} | "
            f"{par.get('max_item_diff', '—')} | " + " | ".join(arm_cells) + " |"
        )
    return "\n".join(lines)


def _fmt_r1_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    return (
        f"`{blk['label']}` "
        f"(L={_fmt(blk.get('L_pp'), '+.2f')} pp; "
        f"best={blk.get('best_no_concept_arm')} "
        f"{_fmt(blk.get('best_diff_vs_pair_pp'), '+.2f')} pp vs pair)"
    )


def _fmt_r2_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    return (
        f"`{blk['label']}` "
        f"(orth-pair={_fmt_val_ci(blk.get('orth_minus_pair_pp'), blk.get('ci95_pp'))} pp)"
    )


def _fmt_r3_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    return (
        f"`{blk['label']}` "
        f"(noaffine-pair={_fmt_val_ci(blk.get('noaffine_minus_pair_pp'), blk.get('ci95_pp'))} pp)"
    )


def _fmt_r4_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    p_pair = _fmt_val_ci(blk.get("para_only_minus_pair_pp"), blk.get("para_only_minus_pair_ci95_pp"))
    p_canon = _fmt_val_ci(blk.get("para_only_minus_canon_pp"), blk.get("para_only_minus_canon_ci95_pp"))
    return f"`{blk['label']}` (para-pair={p_pair} pp; para-canon={p_canon} pp)"


def _fmt_r5_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    diff = _fmt_val_ci(blk.get("authors_n200_minus_pair_pp"), blk.get("ci95_pp"))
    dtypes = ",".join(blk.get("n200_fit_dtypes") or []) or "—"
    return f"n200-pair={diff} pp (n_pair={_fmt(blk.get('n_pair_rows_mean'), '.0f')}, dtype={dtypes})"


def _fmt_r7_split(blk: dict[str, Any] | None) -> str:
    if not blk:
        return "—"
    parts = []
    for arm, d in blk.items():
        lbl = d.get("label", "missing")
        if lbl == "missing":
            parts.append(f"{arm}: `missing`")
        else:
            parts.append(
                f"{arm}: `{lbl}` "
                f"(ratio={_fmt(d.get('gap_ratio'), '.3f')}, "
                f"AUC {_fmt(d.get('cv_auc_before'), '.3f')}->{_fmt(d.get('cv_auc_after'), '.3f')})"
            )
    return "; ".join(parts)


def _section_readings(summary: dict[str, Any]) -> str | None:
    readings = summary.get("readings") or {}
    models = [m for m in summary.get("models", []) if m in readings]
    if not models:
        return None
    lines = ["## (g) Mechanical readings (R1-R7)"]
    for model in models:
        rd = readings[model]
        r1 = rd.get("R1") or {}
        r2 = rd.get("R2") or {}
        r3 = rd.get("R3") or {}
        r4 = rd.get("R4") or {}
        r5 = rd.get("R5") or {}
        r6 = rd.get("R6") or {}
        r7 = rd.get("R7") or {}

        r1_overall = f"`{r1.get('both_splits', '—')}`"
        arms_both = r1.get("arms_within_1pp_both_splits") or []
        if arms_both:
            r1_overall += f" (within 1 pp both: {', '.join(arms_both)})"

        r6_label = r6.get("label", "not_run")
        if r6_label == "not_run":
            r6_conf = "—"
            r6_hold = "—"
        else:
            cf = r6.get("counterfact_lift_pp") or {}
            r6_conf = (
                f"easy LEACE-Full={_fmt(r6.get('easy_leace_minus_full_pp'), '+.2f')} pp, "
                f"hard LEACE-Full={_fmt(r6.get('hard_leace_minus_full_pp'), '+.2f')} pp; "
                f"CF lift conf={_fmt(cf.get('confirmatory'), '+.2f')} pp"
            )
            r6_hold = f"CF lift hold={_fmt(cf.get('holdout'), '+.2f')} pp"
            ref = r6.get("paper_reference_pct")
            if ref and ref.get("LEACE_preserved") is not None and ref.get("Full") is not None:
                ref_diff = float(ref["LEACE_preserved"]) - float(ref["Full"])
                r6_hold += f"; paper ref LEACE-Full={ref_diff:+.1f} pp"

        r7_both = r7.get("both_splits") or {}
        r7_overall = "; ".join(f"{arm}: `{lbl}`" for arm, lbl in r7_both.items()) or "—"

        lines.extend(
            [
                "",
                f"### {model}",
                "",
                "| Reading | Combined / Overall | Confirmatory | Holdout |",
                "| --- | --- | --- | --- |",
                f"| R1 (Concept-specific?) | {r1_overall} | {_fmt_r1_split(r1.get('confirmatory'))} | {_fmt_r1_split(r1.get('holdout'))} |",
                f"| R2 (Oblique vs orth) | `{r2.get('both_splits', '—')}` | {_fmt_r2_split(r2.get('confirmatory'))} | {_fmt_r2_split(r2.get('holdout'))} |",
                f"| R3 (Origin shift) | `{r3.get('both_splits', '—')}` | {_fmt_r3_split(r3.get('confirmatory'))} | {_fmt_r3_split(r3.get('holdout'))} |",
                f"| R4 (Concept dependence) | `{r4.get('both_splits', '—')}` | {_fmt_r4_split(r4.get('confirmatory'))} | {_fmt_r4_split(r4.get('holdout'))} |",
                f"| R5 (Fit size n=200) | `{r5.get('label', '—')}` | {_fmt_r5_split(r5.get('confirmatory'))} | {_fmt_r5_split(r5.get('holdout'))} |",
                f"| R6 (Table 6 templated) | `{r6_label}` | {r6_conf} | {r6_hold} |",
                f"| R7 (Held-out erasure) | {r7_overall} | {_fmt_r7_split(r7.get('confirmatory'))} | {_fmt_r7_split(r7.get('holdout'))} |",
            ]
        )
    return "\n".join(lines)


def render_report(summary: dict[str, Any]) -> str:
    """Render all available sections (a)-(g) from a v4 controls summary dict."""
    sections = [
        _section_accuracies(summary),
        _section_contrasts(summary),
        _section_edit_diag(summary),
        _section_heldout_erasure(summary),
        _section_templated(summary),
        _section_parity(summary),
        _section_readings(summary),
    ]
    present = [s for s in sections if s]
    if not present:
        return "# v4 controls report\n\nNo data present in summary.\n"
    return "# v4 controls report\n\n" + "\n\n".join(present) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Print v4 controls Markdown tables from summary.json.")
    parser.add_argument(
        "--summary",
        type=Path,
        default=DEFAULT_SUMMARY,
        help="Path to runtime/v4_controls/summary.json",
    )
    args = parser.parse_args()
    summary = json.loads(args.summary.read_text())
    print(render_report(summary), end="")


if __name__ == "__main__":
    main()
