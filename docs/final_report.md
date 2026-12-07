# Final report: study (a), closed after pilot 2

**Study:** "Same model, new explanation? Retraining-induced explanation instability in cloud resource forecasters." University of Vaasa (thesis RQ1 × RQ2).

**Status:** closed on 2026-12-07 after the pilot-2 KILL (DECISIONS.md, CLOSE). No confirmatory runs were made. The fallback was not run and no further amendments were made.

All numbers below come from the committed pilot summaries:
- pilot 1: `results/summary/stage2/pilot_summary.json`;
- pilot 2: `results/summary/stage2_pilot2/pilot2_summary.json` and the CSV files beside it.

Stability numbers are rounded to three decimals; accuracy numbers are given to four decimals, exactly as stored in the summaries. The per-run raw outputs (`artifacts/pilot/runs/`, `artifacts/pilot2/runs/`) are on the project SSD and are not committed.

## 1. Research question and design

**Question.** When a cloud resource forecaster is retrained on schedule (weekly refits on an expanding window), do its feature attributions change more than they change under refits that should not matter? Those are refits with a new random seed, or on an equally sized perturbation of the same training data. If they do, the follow-up question was whether that instability is the price of accuracy across a model ladder (RQ-A1/H1 and RQ-A2/H2 in the design).

**Target and data.**
- Target: CPU p95 over the next 24 h, forecast from 168 h of hourly mean and hourly p95 inputs plus calendar and static VM attributes. That is 340 raw inputs in 10 attribution groups.
- Primary corpus: Bitbrains GWA-T-12 Rnd, with 50 development VMs and 279 confirmatory VMs (`cohorts/bitbrains_cohorts.json`).
- Replication corpus: Azure Public Dataset V2 (`cohorts/azure_cohorts.json`).

**Measurement.**
- Exact grouped Shapley values on 200 fixed probe origins (4 per development VM), with K = 16 background draws from a fixed set of 64 origins.
- R1: two retraining chains (seeds 0 and 1) of 11 weekly versions.
- Floors at versions 1, 6 and 11.
- Excess instability E = median over consecutive version pairs of (retraining change − floor).
- 95% CIs from a VM-cluster bootstrap (2,000 resamples, each VM's probes kept together).

**Design versions.**
- **v3.1** (`design/DESIGN.md`, SHA-256 `df01e8d8…0f24aae`): instability measured as 1 − Kendall τ on group rankings. The floor was the larger of a seed floor and a VM-bootstrap floor. A floor was usable only if its τ ≥ 0.6.
- **v3.2** (`design/DESIGN_v3.2.md`, SHA-256 `b77e331c…c408e88`; AMD-18, approved 2026-12-05 after pilot 1, disclosed in `docs/pilot_history.md`). It made four changes:
  - Change is measured by the total-variation distance between attribution-share vectors, TV = ½ Σ|s_a − s_b|.
  - The VM-bootstrap floor is replaced by an equal-size data-perturbation floor. Each replicate drops 1/w of training origins within each VM, where w is the window length in weeks.
  - A floor is usable if F_m ≤ 0.25 TV.
  - The models are tuned (20-configuration random search per model, development VMs only, train days 1–21, validate days 22–35).

  Pilot 2 was pre-registered in commit `8f5b0f61` before any pilot-2 tuning or run.

**Why the study stopped.** Both pilots met their pre-declared kill rule. Before pilot 2, the author decided that a pilot-2 KILL would end study (a) permanently, without further fixes.

## 2. Pilot 1 (design v3.1, 2026-12-05)

**Scope:**
- 50 Bitbrains development VMs; 71,189 admissible origins (28,461 further origins were excluded: 23,620 with incomplete inputs and 4,841 with an incomplete horizon).
- LightGBM, DLinear and PatchTST with untuned default settings (IMP-16).
- Regimes R0 (5 seeds), R0b (5 VM-bootstrap replicates) and R1, with 46 fits per model.

**Rule:**
- GO if, for at least one model, E ≥ 0.10 (in 1 − τ units) with the CI above 0.
- KILL if E < 0.10 for all three models, or the floor τ < 0.6 for all three.

**Outcome: KILL, on both criteria.**

| Model | E (1 − τ) | 95% CI | Floor F | Floor τ used | Median 1 − τ (retrain) | n̄ |
|---|---|---|---|---|---|---|
| LightGBM | −0.178 | −0.311 to −0.133 | 0.422 | 0.578 | 0.244 | 10 |
| DLinear | −0.036 | −0.143 to 0.089 | 0.571 | 0.429 | 0.536 | 8 |
| PatchTST | −0.161 | −0.268 to −0.036 | 0.500 | 0.500 | 0.339 | 8 |

Accuracy, as p95 MAE row-weighted over the 11 weekly evaluation windows (pinball₀.₉₅ in brackets):

| Method | p95 MAE (pinball₀.₉₅) |
|---|---|
| Persistence | 1.3435 (0.3766) |
| EWMA, α 0.3 | 1.5637 (0.4495) |
| PatchTST | 1.5805 (0.4339) |
| LightGBM | 1.5904 (0.4455) |
| Seasonal naive | 1.8616 (0.5600) |
| DLinear | 2.0693 (0.5539) |

## 3. Pilot 2 (design v3.2, 2026-12-06)

**Scope:**
- The same 50 VMs, probes and background set as pilot 1.
- Tuned configurations, frozen in commit `ab12282` before any run (`results/summary/stage2_pilot2/tuning_selected.json`).
- Regimes R1, R0 (seeds), R0p (5 perturbation replicates) and R0b (5 VM-bootstrap replicates, a diagnostic only), with 61 fits per model.

**Rule (pre-declared, final):**
- GO if, for at least one model, E ≥ 0.10 TV, the CI is above 0, and F_m ≤ 0.25 TV.
- KILL otherwise.

**Outcome: KILL.** Every floor was usable, so the KILL comes from the effect size: no model reached E ≥ 0.10 TV.

| Model | E (TV) | 95% CI | Median TV (retrain) | Floor F_m (TV) | Floor source (v1 / v6 / v11) | n̄ |
|---|---|---|---|---|---|---|
| LightGBM | 0.069 | 0.051 to 0.091 | 0.120 | 0.051 | perturbation / perturbation / perturbation | 10 |
| DLinear | −0.012 | −0.025 to −0.007 | 0.061 | 0.073 | perturbation / seed / seed | 8 |
| PatchTST | −0.017 | −0.022 to 0.002 | 0.092 | 0.109 | perturbation / perturbation / seed | 8 |

Floors by version (TV), seed floor / perturbation floor:

| Model | v1 | v6 | v11 |
|---|---|---|---|
| LightGBM | 0.000 / 0.134 | 0.000 / 0.051 | 0.000 / 0.038 |
| DLinear | 0.062 / 0.171 | 0.073 / 0.032 | 0.060 / 0.037 |
| PatchTST | 0.084 / 0.110 | 0.087 / 0.109 | 0.090 / 0.087 |

The tuned LightGBM uses no subsampling, so its seed floor is 0 by construction.

Secondary measures, as medians over version pairs:
- Kendall τ between versions: LightGBM 0.844, DLinear 0.643, PatchTST 0.625.
- Top-3 Jaccard: LightGBM 1.000, DLinear 0.625, PatchTST 0.750.

The per-version floors for τ and Jaccard are in `pilot2_summary.json` and `pilot2_floors.csv`.

Accuracy, as p95 MAE row-weighted over the 11 weekly evaluation windows (pinball₀.₉₅ in brackets); accuracy is not part of go/kill:

| Method | p95 MAE (pinball₀.₉₅) |
|---|---|
| Persistence | 1.3435 (0.3766) |
| EWMA, tuned α 0.875 | 1.3802 (0.3904) |
| PatchTST (tuned) | 1.5419 (0.4011) |
| Seasonal naive | 1.8616 (0.5600) |
| DLinear (tuned) | 2.0524 (0.5486) |
| LightGBM (tuned) | 2.1487 (0.6803) |

**Checks:**
- The largest Shapley efficiency error on any run was 2.8e-14.
- Running the analysis again from the raw run outputs reproduced `pilot2_summary.json` byte for byte (section 6).

## 4. Exploratory findings

These findings are **exploratory**. They come from the 50 Bitbrains development VMs only, one target (CPU p95, 24 h) and three models. They are not confirmatory results, and they are not tests of H1 or H2.

**(a) Retraining-induced explanation change.**
- For DLinear and PatchTST it is within the noise floor: E = −0.012 TV (CI −0.025 to −0.007) and −0.017 TV (CI −0.022 to 0.002).
- For tuned LightGBM it is reliably but only slightly above the floor: E = 0.069 TV (CI 0.051 to 0.091). That is below the pre-declared minimum relevant effect of 0.10 TV.

**(b) Persistence is the most accurate method for 24 h CPU p95.**
- Its p95 MAE was 1.3435 in both pilots, ahead of every tuned model and the tuned EWMA (1.3802).
- Tuning improved PatchTST (1.5805 → 1.5419) and DLinear (2.0693 → 2.0524). LightGBM got worse on the evaluation windows (1.5904 → 2.1487), even though it was selected on the tuning validation window.

**(c) Explanations are more sensitive to which VMs are in the training set than to weekly retraining.**
- In pilot 2, the median pairwise TV across VM-bootstrap replicates at versions 1 / 6 / 11 was:
  - LightGBM: 0.372 / 0.239 / 0.205;
  - DLinear: 0.198 / 0.205 / 0.154;
  - PatchTST: 0.168 / 0.131 / 0.109.
- These values are larger than the median TV between consecutive weekly versions (0.120, 0.061 and 0.092) and larger than the perturbation floors.
- This diagnostic was descriptive only and was not used in E.

## 5. Limitations

- **Development cohort only.** All results come from the 50 Bitbrains development VMs. The confirmatory cohorts were never used for modelling.
- **Bitbrains only.** The Azure Public Dataset V2 was downloaded, cleaned and profiled, and its 20 development VMs were used only for the Stage 1 memorisation probe. No Azure VM was used in either pilot.
- **Three models.** LightGBM, DLinear and PatchTST only. The rest of the design's model ladder, including Chronos-2 fine-tuning, was not run, and no timing runs were made.
- **One target.** Only CPU p95 over 24 h was modelled. Memory and the secondary targets were not.
- **Small pilot scale:**
  - 2 retraining chains, 5 seeds and 5 perturbation replicates per floor version, and 200 probes.
  - There is a gap in the trace around day 31: no origin with origin day 31–38 is admissible (IMP-17).
  - The primary probes lie inside every version's training window. The hold-out probe set of design §5 was not used in the pilots.
- **Instrument choices** (TV on attribution shares, the perturbation floor, the 0.10 TV threshold) were set by the v3.2 amendment after pilot 1. That is disclosed in `docs/pilot_history.md`.

## 6. Confirmatory data statement

No confirmatory-cohort data (279 Bitbrains confirmatory VMs; 500 Azure confirmatory VMs) were modelled, attributed or inspected for results at any stage. Contact with confirmatory VMs was limited to the cleaning and eligibility profiling the design allows (Stage 1).

## 7. Record and reproducibility

- Code at the closing commit (tag `study-a-closed`).
- Decisions and amendments: `DECISIONS.md`.
- Disclosure of both pilots: `docs/pilot_history.md`.
- AI assistance: `AI_USE_LOG.md`.
- How to reproduce: `README.md`.

The closing reproducibility check ran in a fresh shell on 2026-12-07:
- `source env.sh`, then the test suite;
- `scripts/stage2/analyse_pilot2.py` on the saved raw outputs, compared byte for byte with the committed `pilot2_summary.json`.

Result: 45 tests passed, and the rerun rewrote `pilot2_summary.json` byte-identical to the committed file (SHA-256 `a512bcc221b2c6c8960ef223864fe319ae0676e16e6f6cbc49e01174fe4e96a6`). All five pilot-2 output files matched the commit.
