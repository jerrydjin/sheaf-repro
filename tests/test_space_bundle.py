"""CPU checks for the self-contained Space overlay and Hub staging bundles."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
# Stricter email check for raw JSONL session transcripts: EMAIL_RE matches
# non-email technical strings in JSON-escaped code/logs such as escaped-newline
# Python decorator joins (\n@torch.no_grad, \n@pytest.mark..., \n@app.function),
# Go module version paths (@v0.0.1-go1.26.11.linux, @v0.8.1), npm/semver strings
# (@0.1.0, @9.39.5), systemd units (modprobe@fuse.service), and truncated handles
# (user...). Require a dotted domain with a real alphabetic TLD and exclude those
# false positives.
TRANSCRIPT_EMAIL_RE = re.compile(
    r"(?<![\w.+-])[\w.+-]+(?<!\\n)@"
    r"(?!v\d+\.)"
    r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?!service\b)[A-Za-z]{2,}\b"
)
PATH_RE = re.compile(r"/home/|/workspace|/Users/|/cursor/stores")
AGENT_NAME_RE = re.compile(r"\b(Michael|Jeff|Andrej|Grok)\b", re.IGNORECASE)
ORG_RE = re.compile(r"Interpretable Intelligence", re.IGNORECASE)
MODAL_TOKEN_RE = re.compile(r"MODAL_TOKEN\w*\s*=")

EXPECTED_AGENT_SESSIONS = (
    "session-01-sheaf-harness-build.jsonl.gz",
    "session-02-sheaf-explainer-site.jsonl.gz",
    "session-03-sheaf-code-import-and-v3.jsonl.gz",
)
FORBIDDEN_TRANSCRIPT_SUBSTRINGS = (
    "canvasId",
    "E-COA",
    "Physical AI interp",
    "Personal / Opportunities",
)

TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".json",
    ".txt",
    ".log",
    ".yaml",
    ".yml",
    ".toml",
    ".rs",
    ".lock",
    ".cfg",
    ".ini",
    "",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_sync_hub_bundles_check_passes() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "sync_hub_bundles.py"), "--check"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"sync --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_run_contrasts_in_temp_copy_matches_v2_summary(tmp_path: Path) -> None:
    space_copy = tmp_path / "space_hub"
    space_copy.mkdir()
    shutil.copyfile(REPO / "space" / "hub" / "run_contrasts.py", space_copy / "run_contrasts.py")
    shutil.copytree(REPO / "space" / "hub" / "data", space_copy / "data")

    proc = subprocess.run(
        [sys.executable, "run_contrasts.py"],
        cwd=space_copy,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"run_contrasts.py failed:\n{proc.stdout}\n{proc.stderr}"

    v2 = json.loads((REPO / "runtime" / "v2" / "summary.json").read_text(encoding="utf-8"))
    gpt2_acc = v2["models"]["gpt2"]["accuracies_mean"]
    gpt2_c = v2["models"]["gpt2"]["contrasts"]["B3_full_minus_M"]
    gpt2_h = v2["holdout"]["gpt2"]["B3_full_minus_M"]

    expected_fragments = (
        f"{gpt2_acc['M_authors'] * 100:.2f}",
        f"{gpt2_acc['B0'] * 100:.2f}",
        f"{gpt2_acc['B3_full'] * 100:.2f}",
        f"{gpt2_c['estimate'] * 100:+.2f}",
        f"{gpt2_h['estimate'] * 100:+.2f}",
    )
    for fragment in expected_fragments:
        assert fragment in proc.stdout, f"Expected {fragment!r} in run_contrasts.py output"

    low = proc.stdout.lower()
    assert "falsified" not in low
    assert "supported" not in low

    # Tampering with an exact derived value must cause non-zero exit
    v3_path = space_copy / "data" / "v3_table2_summary.json"
    v3_data = json.loads(v3_path.read_text(encoding="utf-8"))
    v3_data["models"]["microsoft/phi-2"]["paper_seed_42"]["B3_full_minus_M_pp"] += 1.0
    v3_path.write_text(json.dumps(v3_data), encoding="utf-8")
    tampered = subprocess.run(
        [sys.executable, "run_contrasts.py"],
        cwd=space_copy,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tampered.returncode != 0


def test_run_v4_contrasts_in_temp_copy_matches_summaries(tmp_path: Path) -> None:
    space_copy = tmp_path / "space_hub"
    space_copy.mkdir()
    shutil.copyfile(
        REPO / "space" / "hub" / "run_v4_contrasts.py",
        space_copy / "run_v4_contrasts.py",
    )
    shutil.copytree(REPO / "space" / "hub" / "data", space_copy / "data")

    proc = subprocess.run(
        [sys.executable, "run_v4_contrasts.py"],
        cwd=space_copy,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"run_v4_contrasts.py failed:\n{proc.stdout}\n{proc.stderr}"

    pc = json.loads(
        (REPO / "runtime" / "v4_pcbaseline" / "summary.json").read_text(encoding="utf-8")
    )
    rl = json.loads(
        (REPO / "runtime" / "v4_real_leace" / "summary.json").read_text(encoding="utf-8")
    )

    c_rm1 = pc["confirmatory"]["mean_primary_pp"]["estimate"]
    h_rm1 = pc["holdout"]["mean_primary_pp"]["estimate"]
    c_rl = rl["confirmatory"]["mean_primary_pp"]["estimate"]
    h_rl = rl["holdout"]["mean_primary_pp"]["estimate"]
    c_arch = pc["confirmatory"]["arch_level_t_ci95"]

    expected_fragments = (
        f"{c_rm1:+.2f}",
        f"{h_rm1:+.2f}",
        f"{c_rl:+.2f}",
        f"{h_rl:+.2f}",
        f"[{c_arch[0]:+.2f}, {c_arch[1]:+.2f}]",
        "largely_explained",
        "docs/VERDICT.md",
        "falsified (scoped to the Table-2 headline comparison)",
        "not recomputable from per-seed accuracy tables",
    )
    for fragment in expected_fragments:
        assert fragment in proc.stdout, f"Expected {fragment!r} in run_v4_contrasts.py output"

    low = proc.stdout.lower()
    assert "all falsified" not in low
    assert "8 of 8 falsified" not in low
    assert "8/8 falsified" not in low

    # Tampering with a summary statistic must cause non-zero exit
    pc_path = space_copy / "data" / "v4_pcbaseline_summary.json"
    pc_orig = pc_path.read_text(encoding="utf-8")
    pc_bad = json.loads(pc_orig)
    pc_bad["confirmatory"]["arch_level_t_ci95"][0] += 0.25
    pc_path.write_text(json.dumps(pc_bad), encoding="utf-8")
    tampered_sum = subprocess.run(
        [sys.executable, "run_v4_contrasts.py"],
        cwd=space_copy,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tampered_sum.returncode != 0
    pc_path.write_text(pc_orig, encoding="utf-8")

    # Tampering with a seed accuracy must also cause non-zero exit
    seed_path = space_copy / "data" / "v4_pcbaseline_seed_accuracies.json"
    seed_bad = json.loads(seed_path.read_text(encoding="utf-8"))
    seed_bad["gpt2"]["confirmatory"]["0"]["B0_rm_top1"] += 0.01
    seed_path.write_text(json.dumps(seed_bad), encoding="utf-8")
    tampered_seed = subprocess.run(
        [sys.executable, "run_v4_contrasts.py"],
        cwd=space_copy,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tampered_seed.returncode != 0


def test_v4_seed_accuracy_tables_compact_and_valid() -> None:
    for fname in ("v4_pcbaseline_seed_accuracies.json", "v4_real_leace_seed_accuracies.json"):
        path = REPO / "space" / "hub" / "data" / fname
        assert path.is_file(), f"Missing compact seed table: {path}"
        assert path.stat().st_size < 300_000, (
            f"{fname} exceeds 300 KB ({path.stat().st_size} bytes)"
        )
        data = json.loads(path.read_text(encoding="utf-8"))
        assert len(data) == 8
        for model, splits in data.items():
            assert set(splits.keys()) == {"confirmatory", "holdout"}, f"Bad splits for {model}"
            for split, seeds in splits.items():
                assert len(seeds) == 10, f"Expected 10 seeds for {model}/{split}"
                for seed, arms in seeds.items():
                    assert isinstance(arms, dict) and arms
                    for arm, val in arms.items():
                        assert isinstance(val, (int, float)), (
                            f"Non-numeric {model}/{split}/{seed}/{arm}"
                        )


def test_report_v4_space_data_is_in_sync() -> None:
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from scripts.report_v4 import build_space_v4

    real_leace = json.loads(
        (REPO / "runtime" / "v4_real_leace" / "summary.json").read_text(encoding="utf-8")
    )
    pcbaseline = json.loads(
        (REPO / "runtime" / "v4_pcbaseline" / "summary.json").read_text(encoding="utf-8")
    )
    results = json.loads((REPO / "space" / "data" / "results.json").read_text(encoding="utf-8"))
    assert "v4" in results
    assert build_space_v4(real_leace, pcbaseline) == results["v4"]


def test_space_card_structure_and_verdict_hygiene() -> None:
    card = (REPO / "space" / "hub" / "README.md").read_text(encoding="utf-8")

    assert "sdk: static" in card
    assert "app_file: index.html" in card
    assert "Build category" in card
    assert "hub/reprokit/" in card
    assert "hub/sheaf-repro-agent-traces/" in card
    assert "run_v4_contrasts.py" in card
    assert "python run_v4_contrasts.py" in card

    for required_item in (
        "Code",
        "Environment",
        "Results",
        "Logs",
        "Verdict + short reason",
        "Agent trace",
    ):
        assert required_item in card, f"Missing required item {required_item!r} in Space card"

    assert "TODO(verdict)" not in card
    assert "_TODO (pending review)_" not in card
    assert "docs/VERDICT.md" in card
    assert "scoped" in card.lower()
    assert "*(Empty. Jerry writes this section in his own words.)*" in card

    bare_falsified_phrases = ("all falsified", "8 of 8 falsified", "8/8 falsified")

    # Verify every public Verdict document references docs/VERDICT.md, uses scoped wording,
    # has no verdict TODOs, and avoids bare aggregate falsified claims.
    public_verdict_files = (
        "README.md",
        "docs/V3_TABLE2.md",
        "docs/V3B_GATED.md",
        "docs/space_explainer.md",
        "space/hub/README.md",
        "hub/sheaf-repro-agent-traces/README.md",
    )
    for rel in public_verdict_files:
        txt = (REPO / rel).read_text(encoding="utf-8")
        assert "TODO(verdict)" not in txt, f"TODO(verdict) remains in {rel}"
        assert "_TODO (pending review)_" not in txt, f"Pending review TODO remains in {rel}"
        assert "docs/VERDICT.md" in txt, f"Missing docs/VERDICT.md pointer in {rel}"
        assert "scoped" in txt.lower(), f"Missing scoped verdict wording in {rel}"
        low = txt.lower()
        for phrase in bare_falsified_phrases:
            assert phrase not in low, f"Bare phrase {phrase!r} found in {rel}"

    # Verify NO TODO(verdict) anywhere across README.md, docs/, hub/, space/
    skip_dirs = {"node_modules", ".next", "out"}
    for root in (REPO / "docs", REPO / "hub", REPO / "space"):
        for path in sorted(root.rglob("*")):
            if not path.is_file() or any(part in skip_dirs for part in path.parts):
                continue
            allowed_suffixes = TEXT_SUFFIXES | {".ts", ".tsx"}
            if path.suffix.lower() not in allowed_suffixes:
                continue
            txt = path.read_text(encoding="utf-8", errors="ignore")
            assert "TODO(verdict)" not in txt, f"TODO(verdict) found in {path.relative_to(REPO)}"

    # Verify staged Hub cards obey Author's note and verdict rules
    for rel in ("hub/reprokit/README.md", "hub/sheaf-repro-agent-traces/README.md"):
        txt = (REPO / rel).read_text(encoding="utf-8")
        assert "*(Empty. Jerry writes this section in his own words.)*" in txt
        assert "VERDICT.md" in txt
        low = txt.lower()
        for phrase in bare_falsified_phrases:
            assert phrase not in low, f"Bare phrase {phrase!r} found in {rel}"

    traces_card = (REPO / "hub" / "sheaf-repro-agent-traces" / "README.md").read_text(
        encoding="utf-8"
    )
    assert "TODO(transcripts)" not in traces_card
    assert "## Agent session transcripts" in traces_card

    # Verify historical and v4 prereg copies under hub/sheaf-repro-agent-traces/prereg/
    prereg_dir = REPO / "hub" / "sheaf-repro-agent-traces" / "prereg"
    for name in (
        "PREREGISTRATION.md",
        "PREREG_v2.md",
        "PREREG_v3_table2.md",
        "PREREG_v3b_gated.md",
    ):
        bundled = (prereg_dir / name).read_text(encoding="utf-8")
        canonical = (REPO / "docs" / name).read_text(encoding="utf-8")
        assert bundled == canonical, f"Bundled {name} out of sync with docs/{name}"
        assert "docs/VERDICT.md" in bundled, f"Missing PR#14 pointer note in bundled {name}"
    for name in ("PREREG_v4_real_leace.md", "PREREG_v4_controls.md", "PREREG_v4_pcbaseline.md"):
        assert (prereg_dir / name).read_bytes() == (REPO / "docs" / name).read_bytes()


def test_agent_session_transcripts_valid_and_scrubbed() -> None:
    sessions_dir = REPO / "hub" / "sheaf-repro-agent-traces" / "agent_sessions"
    assert sessions_dir.is_dir(), f"Missing agent_sessions directory: {sessions_dir}"

    actual_files = sorted(p.name for p in sessions_dir.glob("*.gz"))
    assert actual_files == list(EXPECTED_AGENT_SESSIONS), (
        f"Expected {EXPECTED_AGENT_SESSIONS}, got {actual_files}"
    )

    violations: list[str] = []
    for name in EXPECTED_AGENT_SESSIONS:
        path = sessions_dir / name
        raw = gzip.decompress(path.read_bytes()).decode("utf-8")
        lines = raw.splitlines()
        assert lines, f"Empty transcript: {name}"
        for idx, line in enumerate(lines, start=1):
            obj = json.loads(line)
            assert isinstance(obj, dict), f"{name}:{idx} is not a JSON object"
            assert obj.get("role") in {"user", "assistant", "tool"}, (
                f"{name}:{idx} unexpected role: {obj.get('role')!r}"
            )

        for label, pattern in (
            ("email", TRANSCRIPT_EMAIL_RE),
            ("path", PATH_RE),
            ("agent_name", AGENT_NAME_RE),
            ("org_name", ORG_RE),
            ("modal_token", MODAL_TOKEN_RE),
        ):
            m = pattern.search(raw)
            if m:
                violations.append(f"{name}: matched {label} ({m.group(0)!r})")

        for forbidden in FORBIDDEN_TRANSCRIPT_SUBSTRINGS:
            if forbidden in raw:
                violations.append(f"{name}: contains forbidden substring {forbidden!r}")

    assert not violations, "Transcript hygiene violations:\n" + "\n".join(violations)


def test_hub_manifests_match_files() -> None:
    manifests = sorted((REPO / "hub").glob("*/MANIFEST.json"))
    assert len(manifests) >= 2, "Expected MANIFEST.json in hub/reprokit and hub/agent-traces"

    for manifest_path in manifests:
        bundle_dir = manifest_path.parent
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest["files"]
        expected_paths = {e["path"] for e in entries}
        actual_paths = {
            p.relative_to(bundle_dir).as_posix()
            for p in bundle_dir.rglob("*")
            if p.is_file() and p.name != "MANIFEST.json"
        }
        assert actual_paths == expected_paths, (
            f"Manifest path mismatch in {bundle_dir}: "
            f"extra={actual_paths - expected_paths}, missing={expected_paths - actual_paths}"
        )
        for entry in entries:
            fp = bundle_dir / entry["path"]
            assert fp.stat().st_size == entry["size"], f"Size mismatch for {fp}"
            assert _sha256(fp) == entry["sha256"], f"SHA256 mismatch for {fp}"


def test_no_pii_paths_names_or_tokens_in_bundles() -> None:
    roots = (REPO / "space" / "hub", REPO / "hub")
    violations: list[str] = []

    for root in roots:
        assert root.is_dir(), f"Missing bundle directory: {root}"
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            rel = path.relative_to(REPO).as_posix()
            text = path.read_text(encoding="utf-8", errors="ignore")
            for label, pattern in (
                ("email", EMAIL_RE),
                ("path", PATH_RE),
                ("agent_name", AGENT_NAME_RE),
                ("org_name", ORG_RE),
                ("modal_token", MODAL_TOKEN_RE),
            ):
                m = pattern.search(text)
                if m:
                    violations.append(f"{rel}: matched {label} ({m.group(0)!r})")

    assert not violations, "Hygiene violations in bundles:\n" + "\n".join(violations)
