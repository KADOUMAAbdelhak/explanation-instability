# STATUS.md

Updated: 2026-12-05

**Current stage:** Stage 1 gate approved 2026-12-05 with one exception: Bitbrains cohorts stay provisional. **Waiting for the user's AMD-P3 message** (EAAI invalid-row rule). Then: apply it, finalise Bitbrains eligibility/cohorts, run the Bitbrains memorisation probe, and get the user's approval of the final Bitbrains cohort. Stage 2 not started.

## Done
- SSD checked: /Volumes/SAMSUNG mounted, APFS, writable, ~690 GiB free.
- Git repo initialised in the project folder, remote = github.com/KADOUMAAbdelhak/explanation-instability.
- env.sh (SSD caches, refuses to run if SSD absent), .gitignore, pre-commit size/data guard.
- Python 3.12.16 + venv on SSD, deps locked (uv.lock, requirements.lock.txt). tests/test_env.py: 3 passed.
- Licences added (MIT code, CC BY 4.0 docs/figures/tables).
- CLAUDE.md, STATUS.md, DECISIONS.md, AI_USE_LOG.md created; design/DESIGN.md committed unchanged.

- Stage 1: Bitbrains downloaded (SHA-256 recorded) and profiled; provisional cohorts (50 dev / 353 conf); Azure downloaded (206 files, SHA-256 recorded), 178,163 eligible, provisional cohorts 20 dev / 500 conf, 520 VMs' readings extracted; Chronos-2 Table 6 checked; LLM candidates; MPS checks. Details: docs/stage1_report.md.
- 2026-12-05: AMD-1…15 recorded (P3 pending); neuralforecast locked; cleaning predicate, calendars, buckets, hourly prep, probe rule, cluster bootstrap implemented and tested (25 tests pass); GWA citation verified; Azure memorisation probe run: not flagged (Chronos-2 − L* = 0.18 pp, CI −1.02 to 1.29).

## Blocked / risks
- Internal disk (checked 2026-12-05): 19 GiB = 20.9 GB free; swap 4.0 of 5.1 GB used. Just above the user's 20 GB minimum; re-check before any long run.
- Open question for the user: meaning of "L1 linear" (L1 penalty vs L1 loss) — docs/ladder_notes.md.

## Next action
On receipt of the AMD-P3 rule: implement it as EAAI_RULE in src/ei/data/cleaning.py with tests, re-run Bitbrains eligibility and cohort assignment, run `memorisation_probe.py bitbrains` (to be written on the same pattern), report, and wait for cohort approval.
