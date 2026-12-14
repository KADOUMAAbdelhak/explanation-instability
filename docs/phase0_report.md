# Phase 0 report (design v4.1 §10; development VMs only)

Phase 0 runs on the 50 Bitbrains development VMs only. No confirmatory VM is fitted, attributed or inspected.

## Summary (findings first)

1. **LightGBM diagnosis:** the objective equals the metric; the default was not a candidate but would have lost anyway;
   the cause was a train/validation mismatch (9-day validation window, low-capacity c06). §1.
2. **Tuning:** all ten models tuned (5 folds, default + 20). **The default won for no model.** Best: TFT 1.2223
   (pooled p95 MAE), the only model ahead of EWMA (1.3174). §2.
3. **L\* = Lasso** (1.8346 vs L1-quantile 3.3236). §3.
4. **Rung 6 dropped:** Chronos-2 fine-tuning 45.2 min per version (> 30) and Shapley 21,050 s per version (> 2 × PatchTST). §4.
5. **Timings:** Shapley per 200 probes from 0.78 s (DLinear) to 57.4 s (PatchTST) and 2,750 s (TFT). §5.
6. **Positive control fails at calibration** (max TV 0.180 at β = 8 < 0.20); per §7.7 it fails for every model;
   remaining runs skipped (PC-1). §6.
7. **Compute plan: 34.4 machine-days at base; 15.5 after every fallback that applies (AMD-20–22). Still > 14 days;
   the design has no further rule — decision needed.** TFT causes most of it. §7.

## 1. LightGBM tuning diagnosis (§5.3)

**Question.** Tuned LightGBM (pilot 2, configuration c06) had a worse p95 MAE than the untuned default (pilot 1) on the pilot-2 evaluation windows: 2.1487 vs 1.5904, row-weighted over versions 1–11. Why?

**Sources:**
- Code: `scripts/stage2/tune_pilot2.py`, `src/ei/pilot/pilot2.py`, `src/ei/models/lgbm.py`, `scripts/stage2/run_pilot2.py`, `scripts/stage2/analyse_pilot2.py`.
- New check: `scripts/phase0/lgbm_diagnosis.py`, with output in `results/summary/phase0/lgbm_diagnosis.json`.
- Per-version accuracy: `results/summary/stage2/pilot_accuracy.csv` (default) and `results/summary/stage2_pilot2/pilot2_accuracy.csv` (tuned).

### (a) Is the tuning objective identical to the evaluation metric?

**Yes, apart from the window.**

| Aspect | Tuning (`tune_pilot2.py:49–51`) | Evaluation (`analyse_pilot2.py:93–98, 110–111`) |
|---|---|---|
| Target | `y` from the pilot dataset (CPU p95 over 24 h) | The same `y` |
| Rows | Admissible origins (rows of `pilot_meta`) | The same set of admissible origins |
| Error | mean \|pred − y\| | mean \|pred − y\| per version |
| Aggregation | Pooled over validation rows | Row-weighted over versions, which equals pooling (the version windows are disjoint) |
| Clipping | `LGBM.predict` clips to [0, 100] (`lgbm.py:42`) | The same `predict` |
| Seed | 0 | Chains 0 and 1 (identical, because the fit is deterministic) |

The metric is the same. What differs is the data:
- tuning trains on one fixed window and validates on one short window;
- evaluation refits on 11 expanding windows and scores the week after each refit.

### (b) Was the default among the candidates?

**No. Inference 1 is confirmed as a fact, but it is not why c06 was selected; this part of §5.3 needs correcting.**

- `sample_configs("lightgbm")` (`pilot2.py:38–62`) draws 20 random configurations and does not include candidate 0.
- The default (`LGBM_PARAMS`, `lgbm.py:23`) leaves λ_l2 at LightGBM's default of 0.0. That is below the search range log-U[1e-3, 10], and the smallest λ_l2 drawn was 0.0017. No candidate matched the default's other values either.
- The diagnostic fitted the default on the pilot-2 tuning split. Its validation MAE was **2.5437**, worse than c06's **2.0600**, and it would have ranked 18th of 21.
- So even with the default among the candidates, c06 would still have been selected. Leaving the default out did not change the pilot-2 selection.

### (c) Was there a train/validation mismatch?

**Yes. Inference 2 is confirmed, with one detail corrected: the validation window was 9 days, not 14.**

**Size of the split:**
- Tuning trained on 10,019 rows (horizons ending by day 21).
- It validated on 7,516 rows. The design called for days 22–35, but because of the trace gap only days 22–30 are admissible (IMP-17).
- The evaluation refits trained on 7,250 rows (v1) up to 62,839 rows (v11).

**c06 has low capacity:**

| | Learning budget (lr × trees) | Training MAE | Validation MAE |
|---|---|---|---|
| Default | 0.05 × 500 = 25.0 | 0.393 | 2.544 |
| c06 | 0.0132 × 200 = 2.63 | 1.758 | 2.060 |

- The default fits the training window closely, and its validation error is higher than c06's.
- c06's predictions are less spread out on validation (SD 9.96 vs 15.30; target SD 10.47).
- The tuning window was also atypical. The target mean fell from 6.39 (training) to 4.68 (validation), which favours a strongly regularised model. Persistence scored 0.684 on these rows. A constant training-median prediction scored 4.062.

**The win does not transfer.** Per-version p95 MAE, chain 0:

| Version | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Training rows | 7,250 | 10,019 | 14,877 | 17,627 | 22,047 | 30,447 | 38,847 | 45,197 | 46,039 | 54,439 | 62,839 |
| Default (pilot 1) | 1.367 | 2.418 | 2.683 | 1.633 | 1.667 | 1.319 | 1.412 | 0.766 | 1.553 | 1.357 | 1.518 |
| c06 (pilot 2) | 4.639 | 2.061 | 1.051 | 1.810 | 2.306 | 2.142 | 2.178 | 0.948 | 2.280 | 2.223 | 1.859 |

- c06 is better only at v2 and v3. v2 has exactly the tuning training set (10,019 rows), and its evaluation week (days 22–28) lies inside the tuning validation window. v3 is the next week.
- c06 is worse at the other 9 versions: at v1, which has fewer rows, and at every version from v4 on, which have more.

**Conclusion.** The cause is a single short validation window that does not represent the refit setting. On it, a low-capacity configuration fitted to 10,019 rows looked best, and it did not transfer to the refits on 7,250–62,839 rows. The objective was not the cause: it was the same metric. Leaving the default out was not the cause either, because the default would have lost on that split.

**What v4.1 §5.3 already addresses:**
- Five rolling-origin folds cover validation days 22–84 and training sets of increasing size.
- The default is candidate 0, and ties go to it, so the selection cannot be worse than the default on development validation.

**What it does not address.** The selected configuration is still refit on windows of different sizes, from 2 to 12 weeks. That is inherent to R1.

**Proposed correction to the §5.3 wording, for the author to decide:**
- Inference 1 (the default was not a candidate) is a fact, but it did not cause the pilot-2 result.
- Inference 2 (a low-capacity configuration selected on a single small split, then refit on larger windows) is the cause. Its validation window was 9 days, because of the trace gap, not 14.

## 2. Tuning of all rungs (§5.3)

Rolling origin, 5 folds (cutoffs days 21, 35, 49, 63, 77; validation horizons up to day 84), candidate 0 = default plus 20
random configurations per model (configs/phase0_search_spaces.json, committed before tuning; EBM changed by AMD-19).
Objective = pooled p95 MAE over all folds' validation rows (50,428 rows); exact ties go to the default.
Source: results/summary/phase0/tuning_<model>.csv, tuning_selected.json (scripts/phase0/tune.py).

| Model | Selected | Objective | Default (candidate 0) | Default won? |
|---|---|---|---|---|
| TFT | c09 | 1.2223 | 1.4408 | no |
| EWMA (rung 0) | c01 (α 0.8747) | 1.3174 | 1.5278 | no |
| N-BEATS | c09 | 1.5305 | 1.5620 | no |
| PatchTST | c12 | 1.5324 | 1.5980 | no |
| iTransformer | c17 | 1.5337 | 1.8300 | no |
| LightGBM | c09 | 1.6403 | 1.6640 | no |
| Lasso | c03 (α 0.0252) | 1.8346 | 2.1635 | no |
| DLinear | c02 | 2.0035 | 2.0443 | no |
| EBM | c02 | 2.0479 | 2.2748 | no |
| L1-quantile | c04 (α 0.0491) | 3.3236 | 21.2909 | no |

The default won for no model. Margins are small for LightGBM (0.024), DLinear (0.041) and N-BEATS (0.032).
Only TFT beats the rung-0 EWMA.

Implementation events during tuning (no design change): AMD-19 (approved) compact EBM features and space;
IMP-20: TFT ran out of MPS memory — the CPU queued GPU work ahead of execution (driver memory +0.21 GiB per step);
fixed by synchronising after each optimiser step (verified: driver memory flat at 3.36 GiB, same speed; refitted
folds reproduced earlier MAEs exactly). Two interruptions from SSD dropouts; runs resumed from atomic per-fit files.

## 3. L* (§5.1)

L* = the rung-1 model with the lower tuning objective: **Lasso** (1.8346) over L1-quantile (3.3236).
Source: results/summary/phase0/l_star.json (scripts/phase0/select_lstar.py).

## 6. Positive control (§7.7) — fails at calibration

β calibration on L* (Lasso), chain v6 → v7, raw TV over the 200 primary probes:

| β | 0 (no injection) | 0.5 | 1 | 2 | 4 | 8 |
|---|---|---|---|---|---|---|
| TV(v6, v7) | 0.102 | 0.104 | 0.111 | 0.127 | 0.159 | 0.180 |
| G3 share at v7 (v6: 0.030) | 0.023 | 0.042 | 0.062 | 0.094 | 0.140 | 0.161 |

No β reaches 0.20, so by §7.7 the control fails for every model, and every P1 "Equivalent" is reported only as
"no change detectable by this instrument". The user accepted this and the injected chains and pass-rule analysis were
not run (DECISIONS PC-1). Implementation verified: v6 has no injected training rows and identical attributions across
β; v7 has 7,250 injected rows of 38,847 (19%). Why it falls short: retraining alone already gives TV 0.102; the effect
is diluted by the expanding window; at β = 8 the injected shift (sd 14.0 pp) equals the target's sd and is clipped at 0.
Specificity (pre-switch pairs) was not computed, since the chains were not run.
Source: results/summary/phase0/pc_calibration.json, pc_calibration_check.txt.

## 4. Chronos-2 timing and the rung-6 decision (§5.2)

Fine-tuning on the version-11 window (50 development VMs; library defaults, 1,000 steps), on MPS. The run was stopped
at the 35-minute cap after 776 steps (2,101 s); projected full run 2,709 s = **45.2 min > 30 min**.
Shapley cost: 0.01285 s per forecast (median of 5 batches of 1,024 after one warm-up batch) × 8,192 forecasts per
probe × 200 probes = **21,050 s ≈ 5.8 h per version**, against the limit of 2 × PatchTST's 57.4 s = 114.9 s (183×).
**Both conditions fail; rung 6 (fine-tuned Chronos-2) is dropped.** The zero-shot anchor is unaffected by this rule.
Source: results/summary/phase0/chronos_timing.json (scripts/phase0/chronos_timing.py); PatchTST reference
results/summary/phase0/sustained_patchtst.csv.

## 5. Sustained grouped-Shapley timing (§10)

Version-11 model (development window, 62,839 rows, seed 0, tuned configuration), then exact grouped Shapley for the
200 primary probes in repeated passes: ≥ 60 min per deep model, 5 min for the others. MPS for torch models.
Source: results/summary/phase0/sustained_<model>.csv (scripts/phase0/sustained_timing.py); log data/logs/phase0_timing.log.

| Model | v11 fit (s) | Shapley per 200 probes, median (s) | Range (s) | Passes |
|---|---|---|---|---|
| DLinear | 14 | 0.78 | 0.71–1.12 | 4,654 |
| PatchTST | 334 | 57.43 | 56.6–59.0 | 63 |
| N-BEATS | 79 | 9.76 | 6.1–27.8 | 348 |
| TFT | 3,445 | 2,750 (one pass) | – | 1 |
| iTransformer | 40 | 21.90 | 17.1–32.6 | 163 |
| Lasso | 38 | 4.29 | 4.19–5.96 | 65 |
| L1-quantile | 77 | 5.04 | 4.36–7.39 | 59 |
| LightGBM | 10 | 16.46 | 15.45–17.43 | 19 |
| EBM | 120 | 3.87 | 3.80–4.31 | 78 |

No drift under sustained load (PatchTST first pass 59.0 s, last 57.6 s). N-BEATS passes 3–6 overlapped a CPU job
(compute-plan script); 4 of 348 passes, median unaffected. iTransformer drifted upward over the hour (first pass
17.1 s, last 24.7 s), consistent with fanless thermal throttling; the median covers the full hour. TFT: one complete
pass of 2,750 s (48 × PatchTST); a second pass could not finish within the session limit (IMP-21).

## 7. Compute plan (§10)

scripts/phase0/compute_plan.py → results/summary/phase0/compute_plan.json. Run counts from §10 (76 stochastic /
67 deterministic runs per model on Bitbrains; lenient sensitivity R1+R0+R0p; Azure ≈ 60 runs). Deep-model fit cost =
seconds per training step of the selected configuration (largest tuning fold) × the steps the training rule implies at
279 VMs; other models linear in rows; Shapley linear in probes. All inputs measured; assumptions listed in the JSON.
No throttling allowance in the point projection (§10's 20–50% band would add to every row).

| Step (applied in §10 order) | Total machine-days | Shapley alone | Applied? |
|---|---|---|---|
| Base | 34.38 | 23.40 | – |
| Fallback 1: no hold-out Shapley for R0, R0p | 29.94 | 18.95 | yes (AMD-20) |
| Fallback 2: deep training origins every 2 h | 24.94 | 18.95 | yes (AMD-21) |
| Shapley fallback (a): K = 8 (Shapley alone > 10 d) | 15.47 | 9.48 | yes (AMD-22) |
| Shapley fallback (b): 2 probes per VM | 10.73 | 4.74 | not triggered (Shapley alone ≤ 10 d) |

**The projection stays above 14 days (15.47) after every fallback that applies. The design has no further rule.**
TFT dominates: in the base it needs 192 h of fitting and 520 h of Shapley (712 of 825 h). Its selected
configuration trains 30 epochs at 0.44 s per step, and one grouped-Shapley pass takes 48 × PatchTST's.
