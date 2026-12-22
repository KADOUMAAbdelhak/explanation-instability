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

## Compute environment (user decision, Dec 2026)
- CSC cPouta (project_2023206, academic project 2023206) is the PRIMARY environment for all computationally demanding work: tuning, confirmatory runs, Shapley/attribution runs, timing runs that feed the compute plan, sensitivity analyses and replications.
- The MacBook Air M3 is for local development and lightweight tasks only: editing code, unit tests, small smoke tests on a handful of development VMs, git, and orchestrating cPouta over SSH. Do not start long or heavy runs on the Mac.
- Code reaches cPouta via git (push from the Mac, pull on the VM). Every VM is bootstrapped from the same uv.lock (Python 3.12); record platform, CPU model, flavor and library versions for every run in its metadata.
- Data: the raw downloads stay on /Volumes/SAMSUNG (read-only). Only the processed inputs a run needs are copied to cPouta (via Allas object storage or scp), with SHA-256 checks on both sides. Run outputs come back the same way, and summaries are committed as before.
- Results produced on the Mac (MPS) and on cPouta (Linux x86, CPU) can differ numerically. Never mix platforms within one pre-registered analysis without recording it; any pilot/tuning result reused on cPouta must be reproduced or re-timed there first, and timings for the compute plan must come from cPouta.
- Billing units (BU) are a finite project budget. Before creating or resizing VMs, show the user the plan (flavors, count, expected hours, expected BU) and wait for approval. Shut down and delete VMs and unneeded volumes after each campaign (stopped VMs and unattached volumes still consume BU). Report BU used after each campaign.
- Auto-shutdown watchdog (user rule, 2026-12-20, restated 2026-12-22, after the C0 idle-VM overrun): every cPouta job runs under the watchdog wrapper, which powers the VM off when the job finishes or fails, plus a hard wall-clock limit.
  - Start with `scripts/cpouta/launch.sh JOBFILE HARD_LIMIT_HOURS [GRACE_MIN]` (supervise.sh, run_jobs.sh, watchdog.sh as a root systemd unit). It refuses to start without a limit, and no job runs if the watchdog fails to start.
  - Every job line carries its own wall-clock limit (`name|limit_min|command`), enforced by `with_limit.py`.
  - The runner stops at the first failed or timed-out job; the watchdog then powers off after the grace period (default 10 min). It also powers off at the hard limit, and if the runner is killed (e.g. OOM).
  - Every VM is created with a boot-time hard-limit shutdown (cloud-init user data) that covers bootstrap and interactive work.
  - Test the wrapper on the Mac with `scripts/cpouta/test_watchdog.sh` (dry run) after any change to it.
  - A shut-off VM still bills: after a power-off, sync, then shelve or delete the VM from the Mac without delay. Never leave a VM running, or shut off and undeleted, unwatched.
- Credentials: OpenStack application credentials, SSH private keys and Allas keys stay outside the repo (e.g. ~/.config, ~/.ssh) and are never printed, committed or written to logs. Never ask for or handle the user's CSC password; the user creates credentials themselves.

## Git
- Repo root = project folder. Commit code, configs, docs, design/pre-registration files, small summary results, figures, tables.
- Never commit raw/processed data, model weights, large artifacts, API keys or tokens. Kaggle token stays in ~/.kaggle; API keys in untracked files only. The pre-commit hook (scripts/hooks, core.hooksPath) rejects files > 5 MB and data/artifact paths.

## Ask the user first before
sudo or system-wide installs on the Mac; creating, resizing or deleting cPouta VMs or volumes; any download > 5 GB; spending money (incl. the single permitted pinned API model for the LLM gate); deleting data; changing anything outside the project folder; adding a licence.

## Out of bounds
Do not use, read or touch DynAPM, the EAAI manuscript, the M1 rebuild (decision-aware), or TimeTrack. No code from them is reused. Never mention any paper's rejection history.

## Long runs
Long runs execute on cPouta, inside tmux or a job runner, so they survive SSH disconnects; runs are resumable, each writes one atomic output file, and progress goes to STATUS.md. Lightweight Mac runs: plugged in, `caffeinate -dimsu`.

## Honesty
Never fabricate results, citations or test outcomes. Report commands actually run and their real output. If something wasn't run, say so. Reports: findings first, then evidence, then the decision needed.
