# STATUS.md

Updated: 2026-12-03

**Current stage:** Stage 1 — pre-freeze checks, partial. Azure download running (started 2026-12-03 ~16:38 UTC, ~4.5 h; log data/logs/azure_download.log; pipeline log data/logs/azure_pipeline.log; both resumable — rerun scripts/stage1/download_azure.sh then scripts/stage1/azure_pipeline.sh). Waiting on: EAAI cleaning rule text, amendment decisions AMD-P1…P13.

## Done
- SSD checked: /Volumes/SAMSUNG mounted, APFS, writable, ~690 GiB free.
- Git repo initialised in the project folder, remote = github.com/KADOUMAAbdelhak/explanation-instability.
- env.sh (SSD caches, refuses to run if SSD absent), .gitignore, pre-commit size/data guard.
- Python 3.12.16 + venv on SSD, deps locked (uv.lock, requirements.lock.txt). tests/test_env.py: 3 passed.
- Licences added (MIT code, CC BY 4.0 docs/figures/tables).
- CLAUDE.md, STATUS.md, DECISIONS.md, AI_USE_LOG.md created; design/DESIGN.md committed unchanged.

- Stage 1: Bitbrains downloaded (SHA-256 recorded) and profiled; provisional cohorts (50 dev / 353 conf); Azure sized (167 GB); Chronos-2 Table 6 checked; LLM candidates; MPS checks. Details: docs/stage1_report.md.

## Blocked / risks
- Internal disk: only ~2.3 GiB free, and swap is already 5.5 GB. Swap lives on the internal disk and grows under memory pressure; long runs could fill the disk. User action suggested before Stage 2.

## Next action
After decisions: download Azure, profile eligibility/timestamps/buckets, run memorisation probe, finalise cohorts and data-prep (cleaning) code. Then Stage 1 report and gate.
