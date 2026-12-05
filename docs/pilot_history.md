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

Outcome: not yet run. To be filled in from results/summary/stage2_pilot2/ once it has run.
