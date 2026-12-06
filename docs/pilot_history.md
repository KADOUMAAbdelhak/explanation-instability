# Pilot history (disclosure)

This file records both pilots of study (a) as they happened. The paper reports pilot 1 and the post-pilot amendment.

## Pilot 1 (design v3.1, 2026-12-05)

**Design:** design/DESIGN.md v3.1, §11 (SHA-256 `df01e8d83232bdf66d15079fce1cf770c89e561f5ad6e2e62720cf47f0f24aae`).

**Scope:**
- 50 Bitbrains development VMs; target CPU p95.
- Models: LightGBM, DLinear and PatchTST, with untuned default settings (IMP-16).
- Regimes: R0 (5 seeds), R0b (5 VM-bootstrap replicates) and R1 (2 chains × 11 weekly versions).
- 200 primary probes; exact grouped Shapley with K = 16.

**Pre-declared rule (v3.1 §11):**
- Go: for at least one model, median E ≥ 0.10 and CI above 0. E = median over consecutive version pairs of (1 − τ_retrain) − F.
- Kill: E < 0.10 for all three models, or the floor used has τ < 0.6 for all three.

**Outcome: KILL, on both criteria.**

| Model | E (95% VM-cluster CI) | Floor F | Floor τ used |
|---|---|---|---|
| LightGBM | −0.178 (−0.311 to −0.133) | 0.422 | 0.578 |
| DLinear | −0.036 (−0.143 to 0.089) | 0.571 | 0.429 |
| PatchTST | −0.161 (−0.268 to −0.036) | 0.500 | 0.500 |

**Where the record is:**
- Outputs, kept unchanged: results/summary/stage2/ (pilot_summary.json, pilot_accuracy.csv, pilot_stability_pairs.csv, pilot_timings.csv).
- Code: commit 419389f.

**Not run:** the sustained Shapley timing and the Chronos-2 timing. Competing workloads were running on the machine and internal free space was below 20 GB. After a kill, both are moot.

## Diagnosis (the author's, recorded as written)

"Why amend: pilot 1 exposed problems with the instrument that are independent of the hypothesis. (1) The VM-bootstrap floor changes the training population far more than a weekly refit does (one extra week of data from the same VMs), so the floor overstates the noise, and it also depends on cohort size, so pilot and confirmatory floors aren't comparable. (2) Ranking 8–10 near-tied groups makes τ noisy, which is why every floor failed the τ ≥ 0.6 quality bar. (3) The models were untuned defaults."

The KILL stands as recorded; it is not overridden. The author approved ONE disclosed post-pilot amendment and ONE re-pilot. If the re-pilot is killed, study (a) stops for good.

## The amendment (AMD-18, design v3.2)

**Design:** design/DESIGN_v3.2.md (sections 7, 9, 10, 11 changed; SHA-256 in DECISIONS.md BASE-2). The full text is in DECISIONS.md, AMD-18.

1. **Floor.** The VM-bootstrap floor is replaced by an equal-size data-perturbation floor (R0p).
   - On the same window there are 5 replicates, each with a fixed seed.
   - Each replicate drops a random fraction 1/w of training origins within each VM, where w is the window length in weeks. That is the share one weekly refit adds, and every VM stays in.
   - The seed floor is kept for stochastic models.
   - F_m = max(seed floor, perturbation floor), computed per floor version; F_m is the median across versions.
   - The VM bootstrap stays as a descriptive diagnostic of training-population sensitivity. It is not used in E.
2. **Headline metric.** Total-variation distance between attribution-share vectors: TV = ½ Σ |s_a − s_b|.
   - E_m = median TV_retrain − F_m.
   - The minimum relevant effect is 0.10 TV.
   - The floor is usable if F_m ≤ 0.25 TV.
   - Kendall τ and top-3 Jaccard become secondary measures.
   - H1/H2 and families F1/F2 are restated in TV.
3. **Tuning.** Random search over 20 configurations per model, on the development cohort only.
   - Train on days 1–21; validate on days 22–35 by p95 MAE.
   - EWMA α is tuned the same way.
   - The hold-out week (days 85–91) is never used.

**Pilot-2 go/kill (pre-declared, final):**
- GO if, for at least one model, median E ≥ 0.10 TV with the CI above 0, and that model's floor TV ≤ 0.25.
- KILL otherwise: stop permanently and report.

**Pre-registration:** the pilot-2 pre-registration commit is 8f5b0f61df6a8bc856ae07909a820d43d243b3c2 (DECISIONS.md PREREG-P2) and precedes every pilot-2 run, tuning included.

## Confirmatory data

No confirmatory-cohort data have been modelled, attributed or inspected for results. Both pilots and the tuning use only the 50 Bitbrains development VMs; the Azure development VMs were used only for the Stage 1 memorisation probe. The only contact with confirmatory VMs has been the cleaning and eligibility profiling the design allows (Stage 1).

## Pilot 2 (design v3.2)

**Run:** 2026-12-06. Tuning ran 14:55–15:24 and the selections were frozen in commit ab12282. The 183 runs (61 per model) ran 18:22–22:43, under caffeinate, on a quiet machine. Logs: data/logs/pilot2_tune.log, data/logs/pilot2_runs.log and data/logs/analyse_pilot2.log. A second run of the analysis reproduced pilot2_summary.json byte for byte.

**Outcome: KILL.** No model reaches E ≥ 0.10 TV. Every floor is usable (F ≤ 0.25), so the kill comes from the effect size alone.

| Model | E (TV; 95% VM-cluster CI) | Median TV_retrain | Floor F_m (TV) | Floor source (v1 / v6 / v11) | n̄ |
|---|---|---|---|---|---|
| LightGBM | 0.069 (0.051 to 0.091) | 0.120 | 0.051 | pert / pert / pert | 10 |
| DLinear | −0.012 (−0.025 to −0.007) | 0.061 | 0.073 | pert / seed / seed | 8 |
| PatchTST | −0.017 (−0.022 to 0.002) | 0.092 | 0.109 | pert / pert / seed | 8 |

LightGBM's retraining instability is reliably above its floor: the CI excludes 0. But the excess, 0.069 TV with an upper CI of 0.091, is below the pre-declared minimum relevant effect of 0.10.

**Secondary measures:**

| Model | Median τ (retrain) | Median top-3 Jaccard (retrain) | τ seed floor (v1/v6/v11) | τ perturbation floor (v1/v6/v11) |
|---|---|---|---|---|
| LightGBM | 0.844 | 1.000 | 1.000 / 1.000 / 1.000 | 0.867 / 0.822 / 0.933 |
| DLinear | 0.643 | 0.625 | 0.929 / 0.393 / 0.679 | 0.500 / 0.714 / 0.821 |
| PatchTST | 0.625 | 0.750 | 0.679 / 0.679 / 0.714 | 0.643 / 0.643 / 0.750 |

**VM-bootstrap diagnostic (descriptive, not used in E):** median pairwise TV at v1 / v6 / v11 was:
- LightGBM: 0.372 / 0.239 / 0.205.
- DLinear: 0.198 / 0.205 / 0.154.
- PatchTST: 0.168 / 0.131 / 0.109.

It is larger than the perturbation floor for every model, which is consistent with the pilot-1 diagnosis that the bootstrap changes the training population more than a weekly refit does.

**Accuracy** (p95 MAE and pinball₀.₉₅, row-weighted over the 11 weekly evaluation windows; not part of go/kill):

| Method | p95 MAE | Pinball₀.₉₅ |
|---|---|---|
| Persistence | 1.344 | 0.377 |
| EWMA (tuned α 0.875) | 1.380 | 0.390 |
| PatchTST | 1.542 | 0.401 |
| Seasonal naive | 1.862 | 0.560 |
| DLinear | 2.052 | 0.549 |
| LightGBM | 2.149 | 0.680 |

Even after tuning, persistence remains the most accurate method.

**Checks:**
- The largest Shapley efficiency error on any run is 2.8e-14.
- Total compute: PatchTST took 3.1 h of fitting and 1.1 h of Shapley; LightGBM and DLinear took under 11 min together.

**Not run, as the after-KILL rule requires:** the sustained Shapley timing, the Chronos-2 fine-tuning timing, the compute plan and the K / probe-count fallback.

**Consequence:** under the author's rule, study (a) stops permanently. No further fixes are proposed.

**Outputs:** results/summary/stage2_pilot2/ (pilot2_summary.json, pilot2_accuracy.csv, pilot2_stability_pairs.csv, pilot2_floors.csv and pilot2_timings.csv). Raw per-run outputs are in artifacts/pilot2/runs/ (not committed).
