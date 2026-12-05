# Ladder notes (DESIGN.md §4, with approved amendments)

- All forecasting rungs predict the same scalar: CPU p95 over the next 288 five-minute values (AMD-5a).
- DLinear, PatchTST, N-BEATS-interpretable, TFT, iTransformer: native backbone + direct scalar head, L1 loss (AMD-5a).
- L1 linear: OPEN — "L1" can mean the penalty (Lasso, squared loss) or the loss (least absolute deviations, as for the deep rungs). The Stage 1 probe control used Lasso. To be confirmed by the user before the pilot. L1-quantile regression keeps its pinball loss (τ = 0.95) (AMD-5a).
- **N-BEATS-interpretable: native-attribution robustness layer = "not available".** With a scalar head, its trend/seasonality decomposition no longer explains the target. The headline grouped Shapley is unaffected (AMD-5b).
- Chronos-2 (rung 6, fine-tuned per version): forecasts the hourly-p95 series 24 steps ahead; s = max of the 24 median forecasts; prediction = a + b·s, (a, b) fitted with L1 loss on each version's training window (AMD-5c).
- Chronos-2 zero-shot anchor: raw s, uncalibrated; accuracy reported descriptively with this caveat; used only for explanation change in the drift analysis (AMD-5c).
- Memorisation probe (AMD-10): Azure not flagged (docs/stage1_report.md). Bitbrains pending AMD-P3.
