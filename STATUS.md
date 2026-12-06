# STATUS.md

Updated: 2026-12-05

**Current stage:** Stage 2, pilot 2 (design v3.2, AMD-18). Pilot 1 = KILL (stands). Pilot 2 pre-registered (8f5b0f6). Tuning DONE 2026-12-06 14:55–15:24 on a quiet machine (log data/logs/pilot2_tune.log); selections frozen in results/summary/stage2_pilot2/tuning_selected.json (committed). Validation p95 MAE (days 22–30): EWMA α 0.875 → 0.728; LightGBM c06 → 2.060; DLinear c13 → 1.994; PatchTST c11 → 2.003; persistence 0.684 on the same rows. Pilot-2 runs NOT STARTED: machine check failed at 15:25 (VM ~530% CPU, Python 3.11 ~93%). Waiting for the user to say the machine is free.
To run (after the machine is quiet; re-check free space ≥ 20 GB): `caffeinate -dimsu scripts/stage2/run_pilot2.sh tune` → commit results/summary/stage2_pilot2/tuning_selected.json (freeze) → `caffeinate -dimsu scripts/stage2/run_pilot2.sh runs` (refuses to start until the selection is committed) → `scripts/stage2/analyse_pilot2.py` → report go/kill and STOP. After KILL: stop permanently. After GO only: sustained timing + Chronos-2 timing, compute plan, then STOP for Stage 3.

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
- 2026-12-05 16:20: one `uv run` was launched without sourcing env.sh. uv rebuilt .venv against a Python it downloaded to ~/.local/share/uv/python/cpython-3.12.16 and wrote package archives to ~/.cache/uv (internal free space went from 15 to 14 GB). The venv was rebuilt on the SSD (`uv sync --frozen` with env.sh, which uses the SSD Python), and all 34 tests pass. With the user's OK, the stray files were deleted (113 cache archives, 1.5 GB, plus the Python 3.12.16 install and its symlink); pre-existing uv files were left alone. Internal free space afterwards: 22 GB. The SSD venv is intact and 34 tests pass.
