# STATUS.md

Updated: 2026-12-05

**Current stage:** Stage 2 pilot COMPLETE (138/138 runs, 12:21–16:15 on 2026-12-05). Analysis run (scripts/stage2/analyse_pilot.py → results/summary/stage2/, log data/logs/analyse_pilot.log). **Pre-declared outcome: KILL** on both criteria (E < 0.10 for all three models; floor τ < 0.6 for all three). Per the kickoff instruction, no fallback started; waiting for the user's design decision. Not run: the ≥ 60-min sustained Shapley timing and the Chronos-2 fine-tuning timing (stopped because of competing workloads and internal disk < 20 GB; now 15 GB free). Stage 2 code not yet committed.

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
