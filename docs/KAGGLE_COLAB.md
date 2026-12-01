# Free GPU runbook (Kaggle T4×2 or Colab)

**Do not** use paid Colab or Modal for this entry (reserved for Leela).

## Environment

```bash
git clone <this-repo-url> sheaf-repro && cd sheaf-repro
pip install -r requirements.txt
# Optional: Hugging Face cache
export HF_HOME=$PWD/.cache/huggingface
huggingface-cli login   # Jerry's existing HF account
```

## Full protocol (pre-registered)

```bash
python scripts/run_whitening_harness.py \
  --model gpt2 \
  --seeds 0,1,2,3,4 \
  --n-facts 500 \
  --bootstrap 1000
```

Expect **&lt;1 GPU-hour** on T4 (five seeds × five arms, GPT-2 124M fp32 pooling).

## Random-weights control (after main run)

```bash
python scripts/run_whitening_harness.py \
  --model gpt2 --seeds 0 --n-facts 500 --random-weights
```

## Smoke test (CI / CPU)

```bash
python scripts/run_whitening_harness.py --smoke
```

## Kaggle notebook snippet

```python
!pip install -q -r requirements.txt
!python scripts/run_whitening_harness.py --model gpt2 --seeds 0,1,2,3,4
```

Enable **GPU** in notebook settings (T4). Upload or `git clone` the repo into `/kaggle/working`.

## Upstream sanity check (Table 2 entry point)

From vendored tree:

```bash
cd vendor/gluing-lc
PYTHONPATH=experiments:. python experiments/retrieval.py leace --model gpt2
```

Compare `hard_lookup_held_out.Full` and `H0_sheaf_20d` to 43.1 / 85.3 (single seed 42 in upstream default).

**Pinned commit:** `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`