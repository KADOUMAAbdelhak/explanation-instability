# CLAUDE.md — standing rules for every session

Study: "Same model, new explanation? Retraining-induced explanation instability in cloud resource forecasters."
Owner: PhD researcher, University of Vaasa (thesis RQ1 × RQ2). Planning lives in the separate THESIS project; this repo owns implementation, experiments and later the manuscript for this study only.

## Session protocol
1. `source /Volumes/SAMSUNG/explanation-instability/env.sh` before any Python, uv, pip, HF or torch command. If it reports the SSD is not mounted: STOP and tell the user. Never fall back to the internal disk.
2. Read CLAUDE.md, STATUS.md and DECISIONS.md at the start. Update STATUS.md at the end.
3. Log anything that could affect scientific conclusions in AI_USE_LOG.md (what was done, how it was verified).

## Design authority
- `design/DESIGN_v4.1.md` (v4.1, the confirmatory freeze candidate; SHA-256 in DECISIONS.md BASE-3) is authoritative. `design/DESIGN.md` (v3.1, pilot 1) and `design/DESIGN_v3.2.md` (v3.2, pilot 2) must stay byte-identical as the pilot records (SHA-256 in DECISIONS.md). Never edit any of the three; any further change is a dated amendment approved by the user.
- Anything wrong, impossible or ambiguous → propose an amendment to the user and wait. Approved amendments go in DECISIONS.md, dated, with reasons.
- Stages 0–5 each end at a gate: STOP and wait for the user's explicit "approved".

## Data discipline
- Confirmatory cohorts: before the Stage 3 freeze, only cleaning and eligibility profiling. No model fitting, attribution or result inspection on confirmatory VMs.
- Raw data are read-only (chmod a-w after download). Record source URL, date and SHA-256 for every downloaded file (data/MANIFEST, mirrored to docs/data_manifest.md).
- Every reported number must be traceable to raw outputs plus the script that produced it.

## Storage
- Everything large lives on /Volumes/SAMSUNG: data/, artifacts/, .venv/, .python/, .cache/ (all gitignored). Internal disk has very little free space (~2–3 GB); never write large files there.
- uv manages Python 3.12 and the venv; dependencies pinned by uv.lock (+ requirements.lock.txt export). Add packages with `uv add`, never pip into the system.

## Git
- Repo root = project folder. Commit code, configs, docs, design/pre-registration files, small summary results, figures, tables.
- Never commit raw/processed data, model weights, large artifacts, API keys or tokens. Kaggle token stays in ~/.kaggle; API keys in untracked files only. The pre-commit hook (scripts/hooks, core.hooksPath) rejects files > 5 MB and data/artifact paths.

## Ask the user first before
sudo or system-wide installs; any download > 5 GB; spending money (incl. the single permitted pinned API model for the LLM gate); deleting data; changing anything outside the project folder; adding a licence.

## Out of bounds
Do not use, read or touch DynAPM, the EAAI manuscript, the M1 rebuild (decision-aware), or TimeTrack. No code from them is reused. Never mention any paper's rejection history.

## Long runs
Mac plugged in, `caffeinate -dimsu` around the run; runs resumable and checkpointed; progress in STATUS.md.

## Honesty
Never fabricate results, citations or test outcomes. Report commands actually run and their real output. If something wasn't run, say so. Reports: findings first, then evidence, then the decision needed.
