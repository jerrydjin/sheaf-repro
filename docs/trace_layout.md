# Agent trace layout (Hub dataset)

This repo only defines the folder convention. The staged dataset card is `hf/README.md`. Do not upload it until Jerry says so.

```
trace/
  README.md                 # run id, agent (Cursor), model slug, UTC start/end
  transcript/               # export of cloud agent run (if available)
  commands.txt                # exact shell commands executed
  artifacts/
    runtime/results/*.json    # copy of whitening_harness_*.json
    logs/run_*.log            # full stdout/stderr including failures
  env/
    pip-freeze.txt
    upstream_commit.txt       # 3b5f5b613c469ca54efb5a871ae8f3bf03a162d8
```

Dataset name suggestion: `jerrydj/sheaf-repro-trace-<YYYYMMDD>` on Jerry's HF account (no new account).

Strip personal data before upload (per hackathon rules).