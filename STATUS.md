# STATUS.md

Updated: 2026-12-03

**Current stage:** Stage 0 — Setup. Complete, awaiting the user's "approved".

## Done
- SSD checked: /Volumes/SAMSUNG mounted, APFS, writable, ~690 GiB free.
- Git repo initialised in the project folder, remote = github.com/KADOUMAAbdelhak/explanation-instability.
- env.sh (SSD caches, refuses to run if SSD absent), .gitignore, pre-commit size/data guard.
- Python 3.12.16 + venv on SSD, deps locked (uv.lock, requirements.lock.txt). tests/test_env.py: 3 passed.
- CLAUDE.md, STATUS.md, DECISIONS.md, AI_USE_LOG.md created; design/DESIGN.md committed unchanged.

## Blocked / risks
- Internal disk: only ~2.3 GiB free, and swap is already 5.5 GB. Swap lives on the internal disk and grows under memory pressure; long runs could fill the disk. User action suggested before Stage 2.
- Licence: not added; awaiting the user's choice.

## Next action
After approval: Stage 1 — pre-freeze checks (DESIGN.md §14), starting with the Bitbrains download.
