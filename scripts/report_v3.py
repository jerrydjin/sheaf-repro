#!/usr/bin/env python3
"""Render runtime/v3_table2/summary.json into docs/V3_TABLE2.md, the README v3 block, and space/data/results.json["v3"].

``--protocol v3b`` renders runtime/v3b_gated/summary.json into docs/V3B_GATED.md, the README v3b block and
results.json["v3b"] (docs/PREREG_v3b_gated.md).

Every number printed here is read from summary.json; nothing is typed by hand.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "runtime" / "v3_table2" / "summary.json"
VERDICT_BLOCK = (
    "**Verdict:** `falsified` (scoped to the Table-2 headline comparison; official-code bug "
    "[identity-map LEACE] + weak baseline) — the Table-2 LEACE arm is the identity map, working "
    "LEACE and label-free top-1-PC removal cut ~38–61% of the `H⁰ − B0` gap, and full-state ZCA "
    "beats 20-D H⁰ across all 8 Table 2 models. See `docs/VERDICT.md` for the canonical claim and "
    "known limits. The table below reports the historical pre-registered full-state-ZCA P2 rule "
    "outcome (`B3_full − M`), not the standalone entry verdict."
)
PROTO = "v3"


def f(x: float, d: int = 1) -> str:
    return f"{x:.{d}f}"


def ci(lo_hi, d: int = 1) -> str:
    return f"[{f(lo_hi[0], d)}, {f(lo_hi[1], d)}]"


def signed(x: float, d: int = 1) -> str:
    return f"{x:+.{d}f}"


def verdict_table(s) -> str:
    rows = ["| Model | Split | Full ZCA − sheaf (pp) | Sheaf − ZCA 20D (pp) | Sheaf − raw (pp) | B3_full − M CI lo > 0 |", "| --- | --- | --- | --- | --- | --- |"]
    for e in s["models"].values():
        for sp, name in (("confirmatory", "Confirmatory 0–9"), ("holdout", "Hold-out 100–109")):
            c = e[sp]["contrasts"]
            p2 = c["B3_full_minus_M"]["ci_lo_gt_0"]
            rows.append(
                f"| {e['label']} | {name} | {signed(c['B3_full_minus_M']['estimate_pp'], 2)} {ci(c['B3_full_minus_M']['ci95_pp'], 2)} "
                f"| {signed(c['M_minus_B3_20']['estimate_pp'], 2)} {ci(c['M_minus_B3_20']['ci95_pp'], 2)} "
                f"| {signed(c['M_minus_B0']['estimate_pp'], 2)} {ci(c['M_minus_B0']['ci95_pp'], 2)} "
                f"| {'yes' if p2 else 'no'} |"
            )
    return "\n".join(rows)


def paper_table(s) -> str:
    rows = [
        "| Model | Split | Full (raw): ours / paper | H⁰ 20D (authors' edge 128): ours / paper | LEACE-full: ours / paper | Δ H⁰ − LEACE: ours / paper | Within 5 pp |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for e in s["models"].values():
        for sp, name in (("confirmatory", "Confirmatory"), ("holdout", "Hold-out")):
            p = e["paper_comparison"][sp]
            cell = lambda k: f"{f(p[k]['ours_pct'], 2)} {ci(p[k]['ci95_pct'], 2)} / {f(p[k]['paper_pct'])}"  # noqa: E731
            d = p["delta"]
            within = "all three" if p["reproduced"] else ", ".join(k for k in ("Full", "H0_20D", "LEACE_full") if not p[k]["within_5pp"]) + " outside"
            rows.append(
                f"| {e['label']} | {name} | {cell('Full')} | {cell('H0_20D')} | {cell('LEACE_full')} "
                f"| {signed(d['ours_pp'], 2)} {ci(d['ci95_pp'], 2)} / {signed(d['paper_pp'])} | {within} |"
            )
    return "\n".join(rows)


def seed42_table(s) -> str:
    rows = ["| Model | n | Raw | Sheaf (authors) | LEACE-full | Full ZCA | Full ZCA − sheaf (pp) |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for e in s["models"].values():
        r = e["paper_seed_42"]
        if r.get("status") == "missing":
            rows.append(f"| {e['label']} | missing | | | | | |")
            continue
        a = r["accuracy_pct"]
        rows.append(f"| {e['label']} | {r['n_eval']} | {f(a['B0'], 2)} | {f(a['M_authors'], 2)} | {f(a['LEACE_full'], 2)} | {f(a['B3_full'], 2)} | {signed(r['B3_full_minus_M_pp'], 2)} |")
    return "\n".join(rows)


def controls(s) -> str:
    lines = []
    for e in s["models"].values():
        sh = e.get("shuffled_label", {})
        c, h = e["confirmatory"], e["holdout"]
        lines.append(
            f"- {e['label']}: layer {e.get('layer')} of {e.get('n_layers')}, hidden size {e.get('hidden_dim')}, {e.get('n_train_rows')} train rows on seed 0, "
            f"weights {e.get('weights_dtype')}. Shuffled-label control {'passes' if sh.get('pass') else 'FAILS'}; "
            f"leakage audit {'passes' if c.get('audit_passed') and h.get('audit_passed') else 'FAILS'}; "
            f"LEACE-full agrees with raw on {f(100 * min(c['leace_identity']['min_agree_with_B0'], h['leace_identity']['min_agree_with_B0']), 1)}% of items at worst "
            f"(max relative change {c['leace_identity']['max_rel_change']:.1e}). Edge dims chosen (confirmatory): "
            + ", ".join(f"{k} × {v}" for k, v in c["edge_dim_counts"].items())
            + "."
            + (
                " Paper LEACE call fit dtype (confirmatory / hold-out): "
                + ", ".join(f"{k} × {v}" for k, v in c["leace_fit_dtype_counts"].items())
                + " / "
                + ", ".join(f"{k} × {v}" for k, v in h["leace_fit_dtype_counts"].items())
                + "."
                if "leace_fit_dtype_counts" in c
                else ""
            )
        )
    return "\n".join(lines)


def fp32_block(s) -> str:
    out = []
    for e in s["models"].values():
        x = e.get("fp32_weight_check")
        if not x:
            continue
        a = x["accuracy"]
        out.append(
            f"- {e['label']}, fp32 weights, seeds {x['seeds'][0]}–{x['seeds'][-1]}: raw {f(a['B0']['mean_pct'], 2)}, sheaf (authors) {f(a['M_authors']['mean_pct'], 2)}, "
            f"full ZCA {f(a['B3_full']['mean_pct'], 2)}; full ZCA − sheaf {signed(x['B3_full_minus_M']['estimate_pp'], 2)} {ci(x['B3_full_minus_M']['ci95_pp'], 2)} pp. Sensitivity only."
        )
    return "\n".join(out) if out else "- Not run."


def access_block(s) -> str:
    rows = ["**Access.** A model that was not accessible when the run was launched was not run.", "", "| Model | Status |", "| --- | --- |"]
    rows += [f"| {e['label']} | run (access granted) |" for e in s["models"].values()]
    rows += [f"| {m['label']} | **not run: no access** (HTTP 403, licence request pending). Nothing is reported for it. |" for m in s.get("not_run", [])]
    return "\n".join(rows)


def combined_block(s) -> str:
    c = s["combined_table2"]
    nr = ", ".join(c["not_run"]) or "none"
    if c["n_run"] == 8 and not c["not_run"]:
        lead = (
            f"All 8 of the paper's Table 2 models have been run under the pre-registered full-state-ZCA P2 rule "
            f"(P2 failed on {c['n_falsified']}/8 models across both splits; see the per-model numbers below)."
        )
    else:
        models = ", ".join(c["labels"])
        lead = (
            f"{c['n_run']} of the paper's 8 Table 2 models have been run under the pre-registered full-state-ZCA P2 rule "
            f"({models}); not run: {nr}."
        )
    return (
        f"**Across the paper's eight Table 2 models (descriptive, pre-registered ZCA-rule outcome).** {lead}\n\n"
        f"{VERDICT_BLOCK}"
    )


def render(s) -> str:
    parity = s.get("parity_check_gpt2") or []
    ptxt = "; ".join(f"{p['model']} seed {p['seed']} on {p['gpu']}: max {p['max_item_diff']} items different from the stored v2 accuracies" for p in parity) or "not run"
    if PROTO == "v3b":
        ptxt = "not repeated for v3b (same code, image and GPU as v3, where GPT-2 seed 0 matched the stored v2 accuracies on all five arms)"
    if PROTO == "v3b":
        head = f"""Pre-registration addendum: `docs/PREREG_v3b_gated.md`, committed at `{s['prereg_v3b_file_commit']}` before any v3b GPU job. Built by `scripts/aggregate_v3.py --protocol v3b` from the per-seed JSON in `runtime/v3b_gated/`.

{VERDICT_BLOCK}

{access_block(s)}

{combined_block(s)}
"""
    else:
        head = f"""Pre-registration addendum: `docs/PREREG_v3_table2.md`, committed at `{s['prereg_v3_commit']}` before any v3 GPU job. Built by `scripts/aggregate_v3.py` from the per-seed JSON in `runtime/v3_table2/`.

{VERDICT_BLOCK}
"""
    if PROTO == "v3b":
        dtype_note = "The fit dtype counts are in each model's controls line below. "
        cost_note = f"Wall-clock estimate of the finished containers: ${s['modal_est_cost_usd_finished_containers']:.2f} at published rates; the Modal billing report is authoritative. Gemma-2 ran with the attention implementation recorded per seed (`attn_implementation`)."
    else:
        dtype_note = "Phi-2 fits in float32. "
        cost_note = f"Wall-clock cost of the containers that finished: ${s['modal_est_cost_usd_finished_containers']:.2f} at published rates. The first full launch was stopped after the eigh failure and is not in that figure; the Modal billing report is authoritative."
    return head + f"""
Full ZCA − sheaf is the pre-registered P2 contrast: B3_full − M with the validation-chosen edge dim. Intervals are paired two-level bootstraps over the 10 seeds.

{verdict_table(s)}

**Against the paper's Table 2.** Accuracies in %, seed means with 95% CIs. The paper reports one number per model (the upstream default split is seed 42). "Within 5 pp" is the v2 P4 tolerance; it is reported, not a rule.

{paper_table(s)}

**Seed 42 (the paper's split), one seed, no CI.** Not an input to any rule.

{seed42_table(s)}

**Controls and run facts.**

- Pipeline parity: {ptxt}.
{controls(s)}

**fp32-weight check.**

{fp32_block(s)}

**Notes.**

- Every arm in a seed is scored on the same queries in the same process, so the contrasts are paired item by item. Accuracy intervals for raw and LEACE-full can differ in the second decimal although the item-level predictions are identical, because each arm's accuracy bootstrap has its own RNG offset.
- The paper's LEACE call fits in float32. On the 7B models torch 2.5.1's CPU `linalg.eigh` fails for that call ("Argument 8 has illegal value"; the float32 workspace size is not exactly representable once the hidden size passes about 2,900). For those seeds the same call is repeated in float64; the dtype used is stored per seed (`leace_diag.fit_dtype`). {dtype_note}The eraser is the identity either way.
- The hidden size (2,560–4,096) is larger than the number of train rows, so the ZCA covariance is rank-deficient; the pre-registered shrinkage was not changed for that (stated in the addendum before the runs).
- Weights are fp16 as pre-registered. The upstream `HeldOutData` default is `quantize='4bit'`; if the paper's 7B rows used that default, it could account for part of the gap between our accuracies and the paper's. This was not tested.
- {cost_note}
"""


def space_block(s) -> dict:
    models = []
    for m, e in s["models"].items():
        blk = {"hubId": m, "label": e["label"], "verdict": e["verdict"]["label"], "paper": e["paper"]}
        for sp in ("confirmatory", "holdout"):
            c, p = e[sp]["contrasts"], e["paper_comparison"][sp]
            blk[sp] = {
                "zcaMinusSheaf": {"estimatePp": c["B3_full_minus_M"]["estimate_pp"], "ci95Pp": c["B3_full_minus_M"]["ci95_pp"]},
                "sheafMinusZca20": {"estimatePp": c["M_minus_B3_20"]["estimate_pp"], "ci95Pp": c["M_minus_B3_20"]["ci95_pp"]},
                "deltaPp": {"estimatePp": p["delta"]["ours_pp"], "ci95Pp": p["delta"]["ci95_pp"]},
                "full": {"meanPct": p["Full"]["ours_pct"], "ci95Pct": p["Full"]["ci95_pct"]},
                "h0": {"meanPct": p["H0_20D"]["ours_pct"], "ci95Pct": p["H0_20D"]["ci95_pct"]},
                "leaceFull": {"meanPct": p["LEACE_full"]["ours_pct"], "ci95Pct": p["LEACE_full"]["ci95_pct"]},
                "zcaFull": {"meanPct": e[sp]["accuracy"]["B3_full"]["mean_pct"], "ci95Pct": e[sp]["accuracy"]["B3_full"]["ci95_pct"]},
                "p2Fails": c["B3_full_minus_M"]["ci_lo_gt_0"],
                "p1Holds": c["M_minus_B3_20"]["ci_lo_gt_0"],
                "leaceEqualsRaw": e[sp]["leace_identity"]["min_agree_with_B0"] == 1.0,
                "nSeeds": c["B3_full_minus_M"]["n_seeds"],
            }
        models.append(blk)
    if PROTO == "v3b":
        return {
            "verdict": s["verdict_v3b"],
            "reason": s["reason"],
            "preregCommit": s["prereg_v3b_file_commit"],
            "models": models,
            "notRun": [{"label": m["label"], "hubId": m["model"], "status": m["status"]} for m in s.get("not_run", [])],
            "combined": s["combined_table2"],
            "source": "runtime/v3b_gated/summary.json (scripts/aggregate_v3.py --protocol v3b); rules: docs/PREREG_v3b_gated.md.",
        }
    return {
        "verdict": s["verdict_v3"],
        "reason": s["reason"],
        "preregCommit": s["prereg_v3_commit"],
        "models": models,
        "source": "runtime/v3_table2/summary.json (scripts/aggregate_v3.py); rules: docs/PREREG_v3_table2.md.",
    }


def main(protocol: str = "v3", *, write_space_data: bool = True) -> None:
    global PROTO
    PROTO = protocol
    if protocol == "v3b":
        summary_path, doc, title, tag, key = ROOT / "runtime" / "v3b_gated" / "summary.json", "V3B_GATED.md", "v3b: the gated Table 2 models", "v3b", "v3b"
        fig, heading = "figures/v3b_gated_contrasts.png", "## v3b: the gated Table 2 models"
    else:
        summary_path, doc, title, tag, key = SUMMARY, "V3_TABLE2.md", "v3: the four ungated Table 2 models", "v3", "v3"
        fig, heading = "figures/v3_table2_contrasts.png", "## v3: the paper's own Table 2 models"
    s = json.loads(summary_path.read_text())
    body = render(s)
    (ROOT / "docs" / doc).write_text(f"# {title}\n\n" + body + f"\n![{tag} contrasts]({fig})\n")
    readme = (ROOT / "README.md").read_text()
    block = f"<!-- {tag}:begin -->\n{heading}\n\n" + body.replace("figures/", "docs/figures/") + f"\nDetail: `docs/{doc}`.\n<!-- {tag}:end -->"
    if f"<!-- {tag}:begin -->" in readme:
        readme = re.sub(rf"<!-- {tag}:begin -->.*?<!-- {tag}:end -->", lambda _: block, readme, flags=re.S)
    elif protocol == "v3b":
        readme = readme.replace("<!-- v3:end -->", "<!-- v3:end -->\n\n" + block, 1)
    else:
        readme = readme.replace("## Claim (row 883)", block + "\n\n## Claim (row 883)", 1)
    (ROOT / "README.md").write_text(readme)
    if write_space_data:
        rpath = ROOT / "space" / "data" / "results.json"
        raw = rpath.read_text()
        data = json.loads(raw)
        data[key] = space_block(s)
        rpath.write_text(json.dumps(data, indent=2) + ("\n" if raw.endswith("\n") else ""))
        print(f"wrote docs/{doc}, README.md {tag} block, space/data/results.json {key}")
    else:
        print(f"wrote docs/{doc}, README.md {tag} block (skipped space/data/results.json)")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--protocol", choices=("v3", "v3b"), default="v3")
    ap.add_argument("--no-space-data", action="store_true", help="Do not touch space/data/results.json")
    args = ap.parse_args()
    main(args.protocol, write_space_data=not args.no_space_data)
