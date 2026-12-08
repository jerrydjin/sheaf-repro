#!/usr/bin/env python3
"""End-to-end CPU replay and verification of bundled summary JSONs.

Reads only the four summary JSON files bundled under ``data/`` (no GPU, no
network, Python 3.11 standard library only):

- ``data/v2_summary.json`` (copy of ``runtime/v2/summary.json``)
- ``data/v2_leace_summary.json`` (copy of ``runtime/v2_leace/summary.json``)
- ``data/v3_table2_summary.json`` (copy of ``runtime/v3_table2/summary.json``)
- ``data/v3b_gated_summary.json`` (copy of ``runtime/v3b_gated/summary.json``)

What is recomputed vs. only echoed from the bundled JSONs:

1. **Recomputed and verified to exact tolerance (``<= 1e-6`` in each file's own
   units):**
   - Single-seed (seed 42) pairwise contrasts in ``v3_table2`` and ``v3b_gated``
     (``B3_full_minus_M_pp``, ``M_minus_B3_20_pp``,
     ``M_authors_minus_LEACE_full_pp``) from ``paper_seed_42.accuracy_pct``.
   - Paper-comparison differences ``diff_pp = ours_pct - paper_pct`` and arm
     consistency ``ours_pct == accuracy[arm].mean_pct`` in ``v3_table2`` and
     ``v3b_gated``.
   - ``v2`` GPT-2 headline percentages (``p4_headline_gpt2``) from
     ``accuracies_mean * 100``.
   - ``v2_leace`` ``LEACE_full_minus_paper_43.1_pp.estimate`` from
     ``accuracy_ci95_pp.LEACE_full[0] - 43.1``.
   - Cohen's h across all four summaries from stored per-arm mean accuracies.

2. **Recomputed from stored per-arm mean accuracies and cross-checked against
   stored 10-seed bootstrap contrast point estimates:**
   - For every model and split, this script computes ``acc[A] - acc[B]`` for
     each reported contrast (``B3_full_minus_M``, ``M_minus_B3_20``,
     ``M_minus_B0``, and LEACE contrasts) and compares it to the stored
     ``estimate`` / ``estimate_pp``.
   - In the upstream aggregator (``harness/v2_stats.py:two_level_ci``), each
     stored 10-seed contrast ``estimate`` (and each v3/v3b arm ``mean_pct``) is
     the mean of 2,000 per-seed item-bootstrap draws with an independent RNG
     offset per arm and per contrast, rather than the exact difference of exact
     seed means. Consequently, ``acc[A] - acc[B]`` agrees with the stored
     bootstrap mean up to finite-sample bootstrap Monte Carlo noise (verified
     here to be ``<= 0.001`` in proportion units for ``v2`` and ``<= 0.10 pp``
     in percentage-point units for ``v2_leace``, ``v3_table2``, and
     ``v3b_gated``). Both the recomputed difference and the stored bootstrap
     point estimate are printed.

3. **Echoed only (not recomputed):**
   - Two-level 95% bootstrap confidence intervals (``ci95`` / ``ci95_pp`` /
     ``ci95_pct``) and pooled McNemar counts/p-values require the per-item /
     per-seed bootstrap replicate arrays in the full repository's ``runtime/``
     directory (hundreds of MB, not bundled in this static Space).

This script prints descriptive numbers only and prints no verdict label.
It exits non-zero if any expected file or field is missing or if any check
exceeds its tolerance.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

EXACT_TOL = 1e-6
BOOT_TOL_PROP = 1e-3  # 0.10 pp in proportion units (v2)
BOOT_TOL_PP = 0.10  # 0.10 pp in percentage-point units (v2_leace, v3, v3b)

# GPT-2 Table 2 reference values from arXiv 2610.17117, matching
# v2_leace_summary.json["paper_claim"] ("85.3% vs. 43.1% on GPT-2").
GPT2_PAPER = {"Full": 43.1, "H0_20D": 85.3, "LEACE_full": 43.1, "delta": 42.2}


def _require(mapping: dict[str, Any], key: str, ctx: str) -> Any:
    if key not in mapping:
        raise KeyError(f"Missing required field {key!r} in {ctx}")
    return mapping[key]


def _cohens_h(p_a: float, p_b: float) -> float:
    pa = max(0.0, min(1.0, p_a))
    pb = max(0.0, min(1.0, p_b))
    return 2.0 * math.asin(math.sqrt(pa)) - 2.0 * math.asin(math.sqrt(pb))


class Verifier:
    """Collect exact and bootstrap-tolerance verification statistics."""

    def __init__(self) -> None:
        self.exact_checks = 0
        self.exact_max_diff = 0.0
        self.boot_prop_checks = 0
        self.boot_prop_max_diff = 0.0
        self.boot_pp_checks = 0
        self.boot_pp_max_diff = 0.0
        self.errors: list[str] = []

    def check_exact(self, label: str, recomputed: float, stored: float) -> float:
        diff = abs(recomputed - stored)
        self.exact_checks += 1
        if diff > self.exact_max_diff:
            self.exact_max_diff = diff
        if diff > EXACT_TOL:
            self.errors.append(
                f"EXACT MISMATCH {label}: recomputed={recomputed:.8f} "
                f"stored={stored:.8f} diff={diff:.3e} > {EXACT_TOL:.1e}"
            )
        return diff

    def check_boot_prop(self, label: str, recomputed: float, stored: float) -> float:
        diff = abs(recomputed - stored)
        self.boot_prop_checks += 1
        if diff > self.boot_prop_max_diff:
            self.boot_prop_max_diff = diff
        if diff > BOOT_TOL_PROP:
            self.errors.append(
                f"CONTRAST MISMATCH {label}: recomputed={recomputed:.6f} "
                f"stored={stored:.6f} diff={diff:.3e} > {BOOT_TOL_PROP:.1e}"
            )
        return diff

    def check_boot_pp(self, label: str, recomputed: float, stored: float) -> float:
        diff = abs(recomputed - stored)
        self.boot_pp_checks += 1
        if diff > self.boot_pp_max_diff:
            self.boot_pp_max_diff = diff
        if diff > BOOT_TOL_PP:
            self.errors.append(
                f"CONTRAST MISMATCH {label}: recomputed={recomputed:.6f} "
                f"stored={stored:.6f} diff={diff:.3e} > {BOOT_TOL_PP:.2f}"
            )
        return diff


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Bundled summary file missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return data


def _fmt_ci(lo_hi: list[float], scale: float = 1.0) -> str:
    return f"[{lo_hi[0] * scale:.2f}, {lo_hi[1] * scale:.2f}]"


def _process_v2(
    v2: dict[str, Any], ver: Verifier
) -> tuple[list[str], dict[str, dict[str, float]]]:
    lines: list[str] = []
    gpt2_means: dict[str, dict[str, float]] = {}

    # Check P4 headline exact derivation from confirmatory accuracies_mean
    models = _require(v2, "models", "v2_summary.json")
    holdout = _require(v2, "holdout", "v2_summary.json")
    random_blk = _require(v2, "random_M_minus_B0", "v2_summary.json")
    p4 = _require(v2, "p4_headline_gpt2", "v2_summary.json")

    gpt2_conf_acc = _require(
        _require(models, "gpt2", "v2.models"), "accuracies_mean", "v2.models.gpt2"
    )
    ver.check_exact(
        "v2.p4_headline_gpt2.M_authors",
        float(gpt2_conf_acc["M_authors"]) * 100.0,
        float(_require(p4, "M_authors", "v2.p4_headline_gpt2")),
    )
    ver.check_exact(
        "v2.p4_headline_gpt2.B0",
        float(gpt2_conf_acc["B0"]) * 100.0,
        float(_require(p4, "B0", "v2.p4_headline_gpt2")),
    )

    lines.append("## v2 summary (data/v2_summary.json)")
    lines.append(
        "| Model | Split | B0 (%) | M_authors (%) | M (%) | B3_full (%) | B3_20 (%) "
        "| B3_full - M (recomp / stored, 95% CI pp) | M - B3_20 (recomp / stored, 95% CI pp) "
        "| M - B0 (recomp / stored, 95% CI pp) |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")

    for model_name, blk in models.items():
        acc = _require(blk, "accuracies_mean", f"v2.models.{model_name}")
        contrasts = _require(blk, "contrasts", f"v2.models.{model_name}")
        cohens = _require(blk, "cohens_h", f"v2.models.{model_name}")
        if model_name == "gpt2":
            gpt2_means["confirmatory"] = {k: float(v) * 100.0 for k, v in acc.items()}

        for cname in ("B3_full_minus_M", "M_minus_B3_20", "M_minus_B0"):
            c = _require(contrasts, cname, f"v2.models.{model_name}.contrasts")
            arm_a, arm_b = cname.split("_minus_")
            recomp = float(acc[arm_a]) - float(acc[arm_b])
            ver.check_boot_prop(
                f"v2.{model_name}.confirmatory.{cname}",
                recomp,
                float(_require(c, "estimate", f"v2.{model_name}.{cname}")),
            )
        for ch_name, ch_val in cohens.items():
            arm_a, arm_b = ch_name.split("_vs_")
            ver.check_exact(
                f"v2.{model_name}.confirmatory.cohens_h.{ch_name}",
                _cohens_h(float(acc[arm_a]), float(acc[arm_b])),
                float(ch_val),
            )

        def _cell(c_map: dict[str, Any], key: str, acc_map: dict[str, Any]) -> str:
            a, b = key.split("_minus_")
            recomp_pp = (float(acc_map[a]) - float(acc_map[b])) * 100.0
            st = float(c_map[key]["estimate"]) * 100.0
            ci = _fmt_ci(c_map[key]["ci95"], scale=100.0)
            return f"{recomp_pp:+.2f} / {st:+.2f} {ci}"

        lines.append(
            f"| {model_name} | confirmatory | {acc['B0'] * 100:.2f} | {acc['M_authors'] * 100:.2f} "
            f"| {acc['M'] * 100:.2f} | {acc['B3_full'] * 100:.2f} | {acc['B3_20'] * 100:.2f} "
            f"| {_cell(contrasts, 'B3_full_minus_M', acc)} "
            f"| {_cell(contrasts, 'M_minus_B3_20', acc)} "
            f"| {_cell(contrasts, 'M_minus_B0', acc)} |"
        )

        # Hold-out split for same model
        hblk = _require(holdout, model_name, "v2.holdout")
        hacc = _require(hblk, "accuracies_mean", f"v2.holdout.{model_name}")
        if model_name == "gpt2":
            gpt2_means["holdout"] = {k: float(v) * 100.0 for k, v in hacc.items()}
        for cname in ("B3_full_minus_M", "M_minus_B3_20", "M_minus_B0"):
            c = _require(hblk, cname, f"v2.holdout.{model_name}")
            arm_a, arm_b = cname.split("_minus_")
            recomp = float(hacc[arm_a]) - float(hacc[arm_b])
            ver.check_boot_prop(
                f"v2.{model_name}.holdout.{cname}",
                recomp,
                float(_require(c, "estimate", f"v2.holdout.{model_name}.{cname}")),
            )
        lines.append(
            f"| {model_name} | holdout | {hacc['B0'] * 100:.2f} | {hacc['M_authors'] * 100:.2f} "
            f"| {hacc['M'] * 100:.2f} | {hacc['B3_full'] * 100:.2f} | {hacc['B3_20'] * 100:.2f} "
            f"| {_cell(hblk, 'B3_full_minus_M', hacc)} "
            f"| {_cell(hblk, 'M_minus_B3_20', hacc)} "
            f"| {_cell(hblk, 'M_minus_B0', hacc)} |"
        )

        # Random-init split (stores M_minus_B0)
        rblk = _require(random_blk, model_name, "v2.random_M_minus_B0")
        racc = _require(rblk, "accuracies_mean", f"v2.random.{model_name}")
        rc = _require(rblk, "M_minus_B0", f"v2.random.{model_name}")
        recomp_r = float(racc["M"]) - float(racc["B0"])
        ver.check_boot_prop(
            f"v2.{model_name}.random.M_minus_B0",
            recomp_r,
            float(_require(rc, "estimate", f"v2.random.{model_name}.M_minus_B0")),
        )
        lines.append(
            f"| {model_name} | random | {racc['B0'] * 100:.2f} | {racc['M_authors'] * 100:.2f} "
            f"| {racc['M'] * 100:.2f} | {racc['B3_full'] * 100:.2f} | {racc['B3_20'] * 100:.2f} "
            f"| — | — | {recomp_r * 100:+.2f} / {rc['estimate'] * 100:+.2f} "
            f"{_fmt_ci(rc['ci95'], scale=100.0)} |"
        )

    return lines, gpt2_means


def _process_v2_leace(
    leace: dict[str, Any], ver: Verifier
) -> tuple[list[str], dict[str, dict[str, Any]]]:
    lines: list[str] = []
    gpt2_leace: dict[str, dict[str, Any]] = {}
    models = _require(leace, "models", "v2_leace_summary.json")

    lines.append("## v2 LEACE diagnostic (data/v2_leace_summary.json)")
    lines.append(
        "| Model | Split | B0 (%) | LEACE_full (%) | M_authors (%) | B3_full (%) "
        "| M - LEACE_full (recomp / stored, 95% CI pp) "
        "| B3_full - LEACE_full (recomp / stored, 95% CI pp) | LEACE_full - B0 (pp) |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")

    for model_name, mblk in models.items():
        for split in ("confirmatory", "holdout"):
            blk = _require(mblk, split, f"v2_leace.models.{model_name}")
            acc = _require(blk, "accuracies_mean", f"v2_leace.{model_name}.{split}")
            contrasts = _require(blk, "contrasts", f"v2_leace.{model_name}.{split}")
            acc_ci = _require(blk, "accuracy_ci95_pp", f"v2_leace.{model_name}.{split}")
            ref_diff = _require(
                blk, "LEACE_full_minus_paper_43.1_pp", f"v2_leace.{model_name}.{split}"
            )
            ver.check_exact(
                f"v2_leace.{model_name}.{split}.LEACE_full_minus_paper_43.1_pp",
                float(acc_ci["LEACE_full"][0]) - 43.1,
                float(_require(ref_diff, "estimate", "LEACE_full_minus_paper_43.1_pp")),
            )

            for cname, c in contrasts.items():
                arm_a, arm_b = cname.split("_minus_")
                recomp_pp = (float(acc[arm_a]) - float(acc[arm_b])) * 100.0
                ver.check_boot_pp(
                    f"v2_leace.{model_name}.{split}.{cname}",
                    recomp_pp,
                    float(_require(c, "estimate_pp", f"v2_leace.{model_name}.{split}.{cname}")),
                )
                ver.check_exact(
                    f"v2_leace.{model_name}.{split}.{cname}.cohens_h",
                    _cohens_h(float(acc[arm_a]), float(acc[arm_b])),
                    float(_require(c, "cohens_h", f"v2_leace.{model_name}.{split}.{cname}")),
                )

            if model_name == "gpt2":
                gpt2_leace[split] = {
                    "LEACE_full_pct": float(acc["LEACE_full"]) * 100.0,
                    "M_authors_pct": float(acc["M_authors"]) * 100.0,
                    "B0_pct": float(acc["B0"]) * 100.0,
                    "B3_full_pct": float(acc["B3_full"]) * 100.0,
                    "delta_recomp_pp": (float(acc["M_authors"]) - float(acc["LEACE_full"])) * 100.0,
                }

            c_ml = contrasts["M_minus_LEACE_full"]
            c_bl = contrasts["B3_full_minus_LEACE_full"]
            c_lb = contrasts["LEACE_full_minus_B0"]
            ml_recomp = (float(acc["M"]) - float(acc["LEACE_full"])) * 100.0
            bl_recomp = (float(acc["B3_full"]) - float(acc["LEACE_full"])) * 100.0
            lines.append(
                f"| {model_name} | {split} | {acc['B0'] * 100:.2f} "
                f"| {acc['LEACE_full'] * 100:.2f} | {acc['M_authors'] * 100:.2f} "
                f"| {acc['B3_full'] * 100:.2f} "
                f"| {ml_recomp:+.2f} / {c_ml['estimate_pp']:+.2f} {_fmt_ci(c_ml['ci95_pp'])} "
                f"| {bl_recomp:+.2f} / {c_bl['estimate_pp']:+.2f} {_fmt_ci(c_bl['ci95_pp'])} "
                f"| {c_lb['estimate_pp']:+.2f} |"
            )

    return lines, gpt2_leace


def _process_v3_family(
    tag: str, src_name: str, data: dict[str, Any], ver: Verifier
) -> tuple[list[str], list[str]]:
    contrast_lines: list[str] = []
    paper_rows: list[str] = []
    models = _require(data, "models", src_name)

    contrast_lines.append(f"## {tag} ({src_name})")
    contrast_lines.append(
        "| Model | Split | B0 (%) | M_authors (%) | M (%) | B3_full (%) | B3_20 (%) "
        "| B3_full - M (recomp / stored, 95% CI pp) | M - B3_20 (recomp / stored, 95% CI pp) "
        "| M - B0 (recomp / stored, 95% CI pp) |"
    )
    contrast_lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")

    for model_id, entry in models.items():
        label = str(_require(entry, "label", f"{tag}.{model_id}"))
        paper = _require(entry, "paper", f"{tag}.{model_id}")
        pcomp = _require(entry, "paper_comparison", f"{tag}.{model_id}")

        for split in ("confirmatory", "holdout"):
            blk = _require(entry, split, f"{tag}.{model_id}")
            acc_raw = _require(blk, "accuracy", f"{tag}.{model_id}.{split}")
            acc = {
                arm: float(_require(ab, "mean_pct", f"{tag}.{model_id}.{split}.{arm}"))
                for arm, ab in acc_raw.items()
            }
            contrasts = _require(blk, "contrasts", f"{tag}.{model_id}.{split}")
            cohens = _require(blk, "cohens_h", f"{tag}.{model_id}.{split}")

            for cname, c in contrasts.items():
                arm_a, arm_b = cname.split("_minus_")
                recomp_pp = acc[arm_a] - acc[arm_b]
                ver.check_boot_pp(
                    f"{tag}.{label}.{split}.{cname}",
                    recomp_pp,
                    float(_require(c, "estimate_pp", f"{tag}.{label}.{split}.{cname}")),
                )
            for ch_name, ch_val in cohens.items():
                arm_a, arm_b = ch_name.split("_vs_")
                ver.check_exact(
                    f"{tag}.{label}.{split}.cohens_h.{ch_name}",
                    _cohens_h(acc[arm_a] / 100.0, acc[arm_b] / 100.0),
                    float(ch_val),
                )

            # Verify paper_comparison exact consistency
            pc = _require(pcomp, split, f"{tag}.{label}.paper_comparison")
            for col, arm in (("Full", "B0"), ("H0_20D", "M_authors"), ("LEACE_full", "LEACE_full")):
                node = _require(pc, col, f"{tag}.{label}.paper_comparison.{split}")
                ver.check_exact(
                    f"{tag}.{label}.{split}.paper.{col}.ours_pct",
                    acc[arm],
                    float(_require(node, "ours_pct", f"{tag}.{label}.{split}.paper.{col}")),
                )
                ver.check_exact(
                    f"{tag}.{label}.{split}.paper.{col}.diff_pp",
                    float(node["ours_pct"]) - float(paper[col]),
                    float(_require(node, "diff_pp", f"{tag}.{label}.{split}.paper.{col}")),
                )
            d_node = _require(pc, "delta", f"{tag}.{label}.paper_comparison.{split}")
            ver.check_exact(
                f"{tag}.{label}.{split}.paper.delta.ours_pp",
                float(contrasts["M_authors_minus_LEACE_full"]["estimate_pp"]),
                float(_require(d_node, "ours_pp", f"{tag}.{label}.{split}.paper.delta")),
            )

            def _cell_pp(key: str, cmap: dict[str, Any], amap: dict[str, float]) -> str:
                a, b = key.split("_minus_")
                recomp_pp = amap[a] - amap[b]
                st = float(cmap[key]["estimate_pp"])
                ci = _fmt_ci(cmap[key]["ci95_pp"])
                return f"{recomp_pp:+.2f} / {st:+.2f} {ci}"

            contrast_lines.append(
                f"| {label} | {split} | {acc['B0']:.2f} | {acc['M_authors']:.2f} "
                f"| {acc['M']:.2f} | {acc['B3_full']:.2f} | {acc['B3_20']:.2f} "
                f"| {_cell_pp('B3_full_minus_M', contrasts, acc)} "
                f"| {_cell_pp('M_minus_B3_20', contrasts, acc)} "
                f"| {_cell_pp('M_minus_B0', contrasts, acc)} |"
            )

            paper_rows.append(
                f"| {label} | {split} "
                f"| {paper['Full']:.1f} / {acc['B0']:.2f} "
                f"| {paper['H0_20D']:.1f} / {acc['M_authors']:.2f} "
                f"| {paper['LEACE_full']:.1f} / {acc['LEACE_full']:.2f} "
                f"| {paper['delta']:+.1f} / {d_node['ours_pp']:+.2f} "
                f"| {acc['B3_full']:.2f} "
                f"| {contrasts['B3_full_minus_M']['estimate_pp']:+.2f} "
                f"{_fmt_ci(contrasts['B3_full_minus_M']['ci95_pp'])} |"
            )

        # Single seed 42 (exact arithmetic, no bootstrap jitter)
        s42 = _require(entry, "paper_seed_42", f"{tag}.{label}")
        acc42 = _require(s42, "accuracy_pct", f"{tag}.{label}.paper_seed_42")
        for key in (
            "B3_full_minus_M_pp",
            "M_minus_B3_20_pp",
            "M_authors_minus_LEACE_full_pp",
        ):
            arm_a, arm_b = key[:-3].split("_minus_")
            recomp = float(acc42[arm_a]) - float(acc42[arm_b])
            ver.check_exact(
                f"{tag}.{label}.seed42.{key}",
                recomp,
                float(_require(s42, key, f"{tag}.{label}.paper_seed_42")),
            )
        b3_m_42 = float(acc42["B3_full"]) - float(acc42["M"])
        m_b20_42 = float(acc42["M"]) - float(acc42["B3_20"])
        m_b0_42 = float(acc42["M"]) - float(acc42["B0"])
        contrast_lines.append(
            f"| {label} | seed42 (n={s42['n_eval']}) | {acc42['B0']:.2f} "
            f"| {acc42['M_authors']:.2f} | {acc42['M']:.2f} | {acc42['B3_full']:.2f} "
            f"| {acc42['B3_20']:.2f} "
            f"| {b3_m_42:+.2f} / {s42['B3_full_minus_M_pp']:+.2f} (exact) "
            f"| {m_b20_42:+.2f} / {s42['M_minus_B3_20_pp']:+.2f} (exact) "
            f"| {m_b0_42:+.2f} (exact) |"
        )

    return contrast_lines, paper_rows


def main(data_dir: Path | None = None) -> int:
    base = data_dir if data_dir is not None else Path(__file__).resolve().parent / "data"
    v2 = _load_json(base / "v2_summary.json")
    v2_leace = _load_json(base / "v2_leace_summary.json")
    v3 = _load_json(base / "v3_table2_summary.json")
    v3b = _load_json(base / "v3b_gated_summary.json")

    ver = Verifier()
    v2_lines, gpt2_v2 = _process_v2(v2, ver)
    leace_lines, gpt2_leace = _process_v2_leace(v2_leace, ver)
    v3_lines, v3_paper = _process_v3_family("v3_table2", "data/v3_table2_summary.json", v3, ver)
    v3b_lines, v3b_paper = _process_v3_family("v3b_gated", "data/v3b_gated_summary.json", v3b, ver)

    # Assemble Paper Table 2 vs Ours across all 8 Table 2 models
    gpt2_paper_rows: list[str] = []
    for split in ("confirmatory", "holdout"):
        v2_c = (
            v2["models"]["gpt2"]["contrasts"]["B3_full_minus_M"]
            if split == "confirmatory"
            else v2["holdout"]["gpt2"]["B3_full_minus_M"]
        )
        gl = gpt2_leace[split]
        g2 = gpt2_v2[split]
        gpt2_paper_rows.append(
            f"| GPT-2 | {split} "
            f"| {GPT2_PAPER['Full']:.1f} / {g2['B0']:.2f} "
            f"| {GPT2_PAPER['H0_20D']:.1f} / {g2['M_authors']:.2f} "
            f"| {GPT2_PAPER['LEACE_full']:.1f} / {gl['LEACE_full_pct']:.2f} "
            f"| {GPT2_PAPER['delta']:+.1f} / {gl['delta_recomp_pp']:+.2f} "
            f"| {g2['B3_full']:.2f} "
            f"| {v2_c['estimate'] * 100:+.2f} {_fmt_ci(v2_c['ci95'], scale=100.0)} |"
        )

    print("# Paper Table 2 vs. Ours (all 8 Table 2 models, descriptive numbers only)")
    print(
        "| Model | Split | Full raw: paper / ours (%) | H0 20D (edge 128): paper / ours (%) "
        "| LEACE-full: paper / ours (%) | Delta H0 - LEACE: paper / ours (pp) "
        "| B3_full ZCA (%) | B3_full - M (stored est & 95% CI pp) |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in gpt2_paper_rows + v3_paper + v3b_paper:
        print(row)
    print()

    for block in (v2_lines, v3_lines, v3b_lines, leace_lines):
        for line in block:
            print(line)
        print()

    print("## Verification summary")
    print(
        f"- Exact derived checks (seed-42 contrasts, Cohen's h, paper diffs, P4 headline): "
        f"{ver.exact_checks} checked, max abs diff = {ver.exact_max_diff:.3e} "
        f"(tolerance = {EXACT_TOL:.1e})"
    )
    print(
        f"- 10-seed contrast checks vs. stored bootstrap means (v2 proportion units): "
        f"{ver.boot_prop_checks} checked, max abs diff = {ver.boot_prop_max_diff:.3e} "
        f"(tolerance = {BOOT_TOL_PROP:.1e})"
    )
    print(
        f"- 10-seed contrast checks vs. stored bootstrap means (v2_leace/v3/v3b pp units): "
        f"{ver.boot_pp_checks} checked, max abs diff = {ver.boot_pp_max_diff:.3e} pp "
        f"(tolerance = {BOOT_TOL_PP:.2f} pp)"
    )
    print(
        "- Note: 95% CIs are echoed from the bundled JSONs; recomputing CIs requires the "
        "per-seed bootstrap arrays in runtime/ (not bundled here)."
    )

    if ver.errors:
        print("\nVerification errors:", file=sys.stderr)
        for err in ver.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
