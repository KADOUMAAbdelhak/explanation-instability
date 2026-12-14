# STATUS.md

Updated: 2026-12-11

**Current stage: Phase 0 (development VMs only) under v4.1 — runs complete, report delivered, waiting for the user (compute plan > 14 d after all fallbacks)** (2026-12-11; DECISIONS.md BASE-3; design/DESIGN_v4.1.md). Confirmatory data (Bitbrains 279, Azure 500) stay untouched: no fitting, attribution or result inspection until the freeze commit and the OSF registration exist. Phase 0 order: LightGBM diagnosis → tuning of all rungs + L* → Chronos-2 timing / rung-6 → sustained Shapley timing → positive control → compute plan. No freeze until the user confirms the literature screening.
- 2026-12-11 Phase 0 progress: (1) LightGBM diagnosis DONE (docs/phase0_report.md §1; results/summary/phase0/lgbm_diagnosis.json). (2) Search spaces committed (74a5507, IMP-19) before tuning; tuning RUNNING since 10:13 for ewma, lasso, lightgbm, l1q, dlinear, patchtst, nbeats, tft, itransformer (log data/logs/phase0_tuning.log; resumable: scripts/phase0/run_tuning.sh). EWMA done: α 0.8747, objective 1.3174. Lasso done (α 0.0252, 1.8346); LightGBM done (c09, 1.6403); l1q running (slow small-α fits, ~15–20 min per config-fold on large folds). EBM: AMD-19 approved and committed (876df17, compact 38 features, candidate 0 interactions 10 / outer_bags 7); EBM tuning queued to start automatically after itransformer. Not yet run: L*, Chronos-2 timing, sustained timing, positive control, compute plan.
- Confirmatory-cohort data (Bitbrains confirmatory 279; Azure confirmatory 500) stay untouched: no modelling, attribution or result inspection until the v4 pre-registration is committed.
- Already in the repository from the superseded CLOSE (commit 90cf2f2, pushed): docs/final_report.md, the README rewrite and the annotated tag study-a-closed. Kept as is by the user's decision (2026-12-07); nothing was deleted.
- Reproducibility check (2026-12-07, fresh `env -i` shell with env.sh): 45 tests pass, and `analyse_pilot2.py` rerun on the saved raw outputs reproduced pilot2_summary.json byte for byte (SHA-256 a512bcc2…4e96a6), with all five pilot-2 output files identical to the commit. Log: data/logs/repro_check_close.log.
- Storage: nothing deleted; sizes reported to the user for a later decision.

Pilot 2 (2026-12-06), outcome KILL:
- Runs: 183 (61 per model), 18:22–22:43 on a quiet machine (free space 25 GB, AC power, caffeinate). Analysis reproduced byte-identically.
- E (TV; 95% VM-cluster CI): LightGBM 0.069 (0.051 to 0.091), F 0.051; DLinear −0.012 (−0.025 to −0.007), F 0.073; PatchTST −0.017 (−0.022 to 0.002), F 0.109. All floors usable (≤ 0.25). No model reaches E ≥ 0.10.
- Accuracy (p95 MAE): persistence 1.344 < tuned EWMA 1.380 < PatchTST 1.542 < seasonal naive 1.862 < DLinear 2.052 < LightGBM 2.149.
- Not run (after-KILL rule): sustained timing, Chronos-2 timing, compute plan, K / probe-count fallback.
- Full record: docs/pilot_history.md; outputs: results/summary/stage2_pilot2/.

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
Wait for the user. Study (a) is paused while design v4 is prepared in THESIS. Data, artifacts and the venv remain on the SSD.
- 2026-12-05 16:20: one `uv run` was launched without sourcing env.sh. uv rebuilt .venv against a Python it downloaded to ~/.local/share/uv/python/cpython-3.12.16 and wrote package archives to ~/.cache/uv (internal free space went from 15 to 14 GB). The venv was rebuilt on the SSD (`uv sync --frozen` with env.sh, which uses the SSD Python), and all 34 tests pass. With the user's OK, the stray files were deleted (113 cache archives, 1.5 GB, plus the Python 3.12.16 install and its symlink); pre-existing uv files were left alone. Internal free space afterwards: 22 GB. The SSD venv is intact and 34 tests pass.
- 2026-12-13 Phase 0: L* = Lasso (α 0.0252; 9092184). Positive-control calibration on L*: no β in {0.5,1,2,4,8} reaches TV(v6,v7) ≥ 0.20 (max 0.180 at β 8) → by §7.7 the control fails for every model. Checked (scripts/phase0/pc_calibration_check.py): placement correct; β = 0 baseline TV 0.102; G3 share 0.030 → 0.161 at β 8. User accepted the failure and skipped the remaining PC runs (DECISIONS PC-1). TFT tuning running (75/105 at 01:26).
- 2026-12-13 10:05 PAUSED by the user. Done: all ten tuning selections (9e02a19; no default won; TFT best 1.2223), L* = Lasso, positive control failed at calibration (PC-1). Sustained timing done for DLinear (median 0.8 s / 200 probes) and PatchTST (57.4 s); N-BEATS stopped mid-run (no file). To resume: start the SSD keep-alive (write artifacts/.ssd_keepalive every 60 s; disk sleep is 10 min and sudo is unavailable), then `EXTRA="ebm 5" caffeinate -dimsu zsh scripts/phase0/run_timing.sh` (skips finished models), then scripts/phase0/chronos_timing.py, then compute plan and Phase 0 report. No freeze.
- 2026-12-14 session (3-hour limit, 08:10–10:55): Chronos-2 timing → rung 6 dropped (RUNG6-1: fine-tune 45.2 min, Shapley 21,050 s/version). Sustained timings done for Lasso, L1q, LightGBM, EBM, N-BEATS (9.76 s). Compute plan script written; PROVISIONAL projection 14.35 d base, 13.85 d with fallback 1 (TFT/iTransformer Shapley assumed 2× PatchTST). NEXT: start the SSD keep-alive, then `EXTRA="ebm 5" caffeinate -dimsu zsh scripts/phase0/run_timing.sh` (only tft and itransformer remain; ≈ 1 h fit + 60 min for TFT, ≈ 61 min for iTransformer), rerun scripts/phase0/compute_plan.py, apply fallbacks in order if > 14 d (log as amendments), finish docs/phase0_report.md (sections 1–7 drafted), final report to the user, STOP. No freeze.
- 2026-12-14 session (1.5 h, 10:40–): iTransformer sustained timing done (median 21.9 s / 200 probes; upward drift 17→25 s, likely throttling). Compute plan base 13.62 d (< 14, no fallback; TFT Shapley still assumed 2× PatchTST). SSD dropped ≈ 12:57 while idle (after the run; no damage). Session was cut off by an interruption and wrapped up at 16:05. NEXT (needs ≥ 2 h): keep-alive, `caffeinate -dimsu zsh scripts/phase0/run_timing.sh` (only tft remains: ≈ 55 min fit + 60 min), rerun compute_plan.py, finish the report, final Phase 0 report to the user, STOP. No freeze.
- 2026-12-14 session (2.5 h, 16:06–): TFT timed (fit 3,445 s; one Shapley pass 2,750 s; IMP-21). Compute plan 34.38 d base; fallbacks applied in §10 order (AMD-20 hold-out floor, AMD-21 stride 2 h, AMD-22 K = 8) → 15.47 d, still > 14; 2-probes step not triggered (Shapley alone 9.48 d ≤ 10). PHASE 0 RUNS COMPLETE; report docs/phase0_report.md. WAITING for the user: decision on the remaining > 14-day projection. STOPPED. No freeze until the user confirms the literature screening.
