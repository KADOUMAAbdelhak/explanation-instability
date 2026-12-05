# Ladder notes (DESIGN.md §4, with approved amendments)

- All forecasting rungs predict the same scalar: CPU p95 over the next 288 five-minute values (AMD-5a).
- DLinear, PatchTST, N-BEATS-interpretable, TFT, iTransformer: native backbone + direct scalar head, L1 loss (AMD-5a).
- L1 linear: L1-penalised linear regression (Lasso: squared loss + L1 penalty) (AMD-16). L1-quantile regression: pinball loss τ = 0.95 with L1 penalty (AMD-5a).
- **N-BEATS-interpretable: native-attribution robustness layer = "not available".** With a scalar head, its trend/seasonality decomposition no longer explains the target. The headline grouped Shapley is unaffected (AMD-5b).
- Chronos-2 (rung 6, fine-tuned per version): forecasts the hourly-p95 series 24 steps ahead; s = max of the 24 median forecasts; prediction = a + b·s, (a, b) fitted with L1 loss on each version's training window (AMD-5c).
- Chronos-2 zero-shot anchor: raw s, uncalibrated; accuracy reported descriptively with this caveat; used only for explanation change in the drift analysis (AMD-5c).
- Memorisation probe (AMD-10): not flagged on Azure (+0.18 pp) or Bitbrains (−8.76 pp) (docs/stage1_report.md).
- Chronos-2 zero-shot: s swings by up to 42 pp under 5%-sd noise on 3/200 Bitbrains probes with spiky contexts. Relevant to its role as the drift-analysis reference.
