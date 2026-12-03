# STATUS.md

Updated: 2026-12-03

**Current stage:** Stage 1 — checks complete (except pilot timings → Stage 2; memorisation probe waits on AMD-P10). **At the Stage 1 gate, waiting for the user's "approved"** and decisions on AMD-P1…P15, the EAAI cleaning rule text and the GWA acknowledgement wording.

## Done
- SSD checked: /Volumes/SAMSUNG mounted, APFS, writable, ~690 GiB free.
- Git repo initialised in the project folder, remote = github.com/KADOUMAAbdelhak/explanation-instability.
- env.sh (SSD caches, refuses to run if SSD absent), .gitignore, pre-commit size/data guard.
- Python 3.12.16 + venv on SSD, deps locked (uv.lock, requirements.lock.txt). tests/test_env.py: 3 passed.
- Licences added (MIT code, CC BY 4.0 docs/figures/tables).
- CLAUDE.md, STATUS.md, DECISIONS.md, AI_USE_LOG.md created; design/DESIGN.md committed unchanged.

- Stage 1: Bitbrains downloaded (SHA-256 recorded) and profiled; provisional cohorts (50 dev / 353 conf); Azure downloaded (206 files, SHA-256 recorded), 178,163 eligible, provisional cohorts 20 dev / 500 conf, 520 VMs' readings extracted; Chronos-2 Table 6 checked; LLM candidates; MPS checks. Details: docs/stage1_report.md.

## Blocked / risks
- Internal disk: only ~2.3 GiB free, and swap is already 5.5 GB. Swap lives on the internal disk and grows under memory pressure; long runs could fill the disk. User action suggested before Stage 2.

## Next action
After the gate decisions: run the memorisation probe (AMD-P10) on dev VMs; finalise cleaning (EAAI rule) and data-prep code; re-run Bitbrains eligibility and freeze both cohorts. Then Stage 2 (pilot), after the internal-disk risk is addressed.
