# Phase 0 report (design v4.1 §10; development VMs only)

Phase 0 runs on the 50 Bitbrains development VMs only. No confirmatory VM is fitted, attributed or inspected.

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
