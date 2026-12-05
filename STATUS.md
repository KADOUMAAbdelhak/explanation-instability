# STATUS.md

Updated: 2026-12-05

**Current stage:** Stage 1 complete. AMD-3 applied; Bitbrains cohorts final (329 eligible: 50 dev / 279 conf). **Waiting for the user's approval of the Bitbrains cohort, a decision on AMD-P17, and the Stage 2 go-ahead.** Stage 2 not started.

## Done
- SSD checked: /Volumes/SAMSUNG mounted, APFS, writable, ~690 GiB free.
- Git repo initialised in the project folder, remote = github.com/KADOUMAAbdelhak/explanation-instability.
- env.sh (SSD caches, refuses to run if SSD absent), .gitignore, pre-commit size/data guard.
- Python 3.12.16 + venv on SSD, deps locked (uv.lock, requirements.lock.txt). tests/test_env.py: 3 passed.
- Licences added (MIT code, CC BY 4.0 docs/figures/tables).
- CLAUDE.md, STATUS.md, DECISIONS.md, AI_USE_LOG.md created; design/DESIGN.md committed unchanged.

- Stage 1: Bitbrains downloaded (SHA-256 recorded) and profiled; provisional cohorts (50 dev / 353 conf); Azure downloaded (206 files, SHA-256 recorded), 178,163 eligible, provisional cohorts 20 dev / 500 conf, 520 VMs' readings extracted; Chronos-2 Table 6 checked; LLM candidates; MPS checks. Details: docs/stage1_report.md.
- 2026-12-05: AMD-1…15 recorded (P3 pending); neuralforecast locked; cleaning predicate, calendars, buckets, hourly prep, probe rule, cluster bootstrap implemented and tested (25 tests pass); GWA citation verified; Azure memorisation probe run: not flagged (Chronos-2 − L* = 0.18 pp, CI −1.02 to 1.29).

- 2026-12-05: AMD-3 recorded and applied (EAAI rule + lenient sensitivity rule, tested; 27 tests pass); final Bitbrains eligibility and cohorts; Bitbrains memorisation probe: not flagged (−8.76 pp; Chronos-2 zero-shot unstable on 3/200 spiky contexts).

## Blocked / risks
- Internal disk (re-checked 2026-12-05, after the Bitbrains work): 19 GiB = 20.9 GB free; swap 4.0 of 5.1 GB used. Unchanged since the morning check; just above the 20 GB minimum. Re-check before any long run.

## Next action
After approval: Stage 2 pilot (DESIGN §11) on the 50 Bitbrains development VMs — LightGBM, DLinear, PatchTST; R0, R0b, R1; timings under sustained load.
