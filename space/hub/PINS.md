# Environment and Upstream Pins

## Python and Script Runtime

- Python version: `3.11` (matches `.github/workflows/ci.yml` and `pyproject.toml`)
- `run_contrasts.py`: Python 3.11 standard library only (`json`, `math`, `pathlib`, `sys`; see `requirements.txt`).

## Upstream Paper Code (Pinned)

- Repository: `https://github.com/CWRU-AISM/gluing-lc`
- Commit: `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8` (from `README.md`)

## Recorded GPU Run Package Versions

Copied directly from the bundled summary JSONs (`data/v2_leace_summary.json` and `data/v3_table2_summary.json`):

### v2 LEACE diagnostic (`data/v2_leace_summary.json`)

- `torch==2.5.1`
- `transformers==4.46.3`
- `datasets==3.1.0`
- `concept-erasure==0.2.4`
- `numpy==2.1.3`

### v3 / v3b Table 2 runs (`data/v3_table2_summary.json`)

- `torch==2.5.1`
- `transformers==4.47.1`
- `datasets==3.1.0`
- `concept-erasure==0.2.4`
- `numpy==2.1.3`
- `accelerate==1.1.1`

## Local CPU Harness Pins (`uv.lock`)

Exact versions resolved in the repository's `uv.lock`:

- `datasets==5.2.0`
- `numpy==2.4.6`
- `pydantic==2.14.4`
- `pytest==9.2.0`
- `pyyaml==6.0.4`
- `rich==15.0.0`
- `scikit-learn==1.9.1`
- `scipy==1.17.1`
- `typer==0.29.3`
