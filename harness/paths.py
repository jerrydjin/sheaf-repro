"""Repository paths for the whitening falsification harness."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "gluing-lc"
EXPERIMENTS = VENDOR / "experiments"
UPSTREAM_COMMIT = "3b5f5b613c469ca54efb5a871ae8f3bf03a162d8"