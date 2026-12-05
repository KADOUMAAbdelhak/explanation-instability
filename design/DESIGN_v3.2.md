# DESIGN — Retraining-induced explanation instability in cloud resource forecasters

Version: v3.2, 2026-12-05. v3.1 plus one disclosed post-pilot amendment (DECISIONS.md AMD-18) changing sections 7, 9, 10 and 11, marked **[v3.2]**. v3.1 is kept unchanged in design/DESIGN.md (SHA-256 df01e8d8…0f24aae) and in git history; pilot 1 was run under v3.1.
Status: approved by the author. The re-pilot (pilot 2) is pre-registered by the commit that adds this file (hash in DECISIONS.md). Becomes frozen for the confirmatory runs only when Stage 3 records its hash. Any later change is a dated amendment.

Working title: "Same model, new explanation? Retraining-induced explanation instability in cloud resource forecasters."
Type: measurement study (no new forecasting method).
Thesis link: RQ1 (accuracy–explainability trade-off) × RQ2 (retraining).

---

## 1. Data and cohorts

**Primary corpus: Bitbrains GWA-T-12, Rnd subset.** About 500 VMs, about 3 months (Aug–Sep 2013 collection; exact span checked in pre-freeze checks), 5-minute sampling.
- Development cohort: 50 VMs selected by an identity-hash rule (hash of VM ID, lowest 50). Used for the pilot and all tuning.
- Confirmatory cohort: all remaining eligible VMs. No model fitting, attribution or result inspection on these VMs before the freeze. Data cleaning and eligibility profiling are allowed.
- Cleaning: reuse the published cleaning rule from the authors' EAAI manuscript (physically invalid rows; gaps over 450 s) and cite it.

**Replication corpus: Azure Public Dataset V2 (VM traces).** 30 consecutive days (2019), 5-minute min/max/avg CPU per VM, VM table with core-count and memory buckets. About 156 GB compressed. Cite Resource Central (SOSP'17) and check the licence.
- Eligible VMs: created at or before trace start, not deleted before trace end, at least 95% of 5-minute readings present.
- Development cohort: 20 eligible VMs by hash. Confirmatory cohort: next 500 eligible VMs by hash (all eligible if fewer than 500; record the number).
- Direct replication of H1 and H2 only, with reduced transitions (3 versions, 2 transitions).

**Not used:** Alibaba 2018 (used by the authors' M1 rebuild), Materna and Google 2019 (used by DynAPM), TimeTrack.

## 2. Targets

At each hourly origin t, per VM, over the horizon (t, t+24h]:
- **Headline:** CPU p95 (95th percentile of the 288 five-minute values).
- Secondary, descriptive, Bitbrains only: CPU class and memory class (5 classes of the horizon mean, boundaries = the VM's own warm-up quintiles), and memory p95.
- A horizon is scored only if at least 200 of its 288 slots are observed.
- For memory targets, models use memory history in place of CPU history, with the same groups. No cross-resource inputs anywhere.

## 3. Inputs and attribution groups

Common raw input per origin: hourly mean and hourly p95 of the target resource over the last 168 h; hour of day and day of week at the origin; static VM attributes (core count, memory size; Bitbrains exact values mapped to Azure's buckets). Engineered features (linear, EBM, LightGBM) are computed inside each model's pipeline from this raw input.

10 groups (2¹⁰ = 1,024 coalitions):
G1 last 6 h · G2 hours 7–24 · G3–G8 days 2–7 (one group per day) · G9 calendar · G10 static VM attributes.

**Attribution (headline):** exact grouped Shapley over the 10 groups. Absent groups are filled with a sampled interventional baseline of K = 16 draws from a frozen background set B, with a fixed RNG seed per probe.
Robustness: (i) training-window mean replacement; (ii) approximately conditional baseline (16 nearest neighbours matched on the present groups); (iii) native attributions (coefficients, EBM terms, TreeSHAP, Integrated Gradients).

## 4. Model ladder

The ladder is descriptive; no hypothesis tests the ordering. Placement criteria, in order: explanation exact by construction; additive in inputs; effective size.

| Rung | Model | Groups consumed |
|---|---|---|
| 0 (anchor) | Persistence (last 24 h), seasonal-naive (same weekday), EWMA | — |
| 1 | L1 linear; L1 quantile regression (τ = 0.95) | G1–G10 |
| 1b | DLinear | G1–G8 |
| 2 | EBM | G1–G10 |
| 3 | LightGBM (global) | G1–G10 |
| 4 | N-BEATS-interpretable | G1–G8 |
| 4 | TFT | G1–G10 |
| 5 | PatchTST | G1–G8 |
| 5 | iTransformer | G1–G10 (calendar and static as variate tokens) |
| 6 (conditional) | Chronos-2, fine-tuned per version | G1–G9 (calendar as covariates) |
| anchor | Chronos-2, zero-shot | drift analysis only |

- Anchors (rung 0, zero-shot Chronos-2) are excluded from every across-rung statistic.
- L* = whichever rung-1 model has the lower development p95 MAE; frozen before the confirmatory run.
- Rung-6 rule (decided in the pilot): keep fine-tuned Chronos-2 only if fine-tuning takes ≤ 30 min per version on MPS and its grouped-Shapley time per version is ≤ 2× PatchTST's. Otherwise drop it and report the drop.
- Hyperparameters: tuned once on the development cohort with an equal budget per rung, then fixed. The budget is reported.
- Chronos-2 contamination: check its pretraining data list (paper appendix Table 6; GIFT-Eval pretraining list) for Bitbrains and Azure, and run a memorisation probe (zero-shot error on original vs time-shifted/perturbed copies; a gap of ≥ 10% flags memorisation). If flagged, report Chronos-2 separately as an upper bound.

## 5. Probe and background sets

**Primary fixed probes:** origins in days 8–13 of each trace, 4 per VM, picked by hash: 4 different weekdays at 02:00, 08:00, 14:00 and 20:00.
- Bitbrains development (pilot): 50 × 4 = 200 probes. Bitbrains confirmatory: 4 per confirmatory VM. Azure confirmatory: 4 × up to 500 VMs.
- Background B (64 inputs): Bitbrains development VMs, days 8–13, origins not used as probes (B is disjoint from evaluated VMs); Azure: its 20 development VMs, days 8–13.
- Probes, B and the K draws are frozen across all versions.

**[v3.1] Hold-out probe robustness (Bitbrains only).** The primary probes lie inside every version's training window, so explanations are computed on inputs the models have seen. A second fixed probe set uses the same rule but with origins in a final hold-out week: the last 7 full days of the Bitbrains trace are excluded from all training in every regime. H1 and H2 are recomputed on this set. If a classification differs between the two probe sets, it is reported as "depends on probe set". Azure is too short for a hold-out week; this limitation is stated.

## 6. Retraining regimes

| Regime | Definition | Rungs |
|---|---|---|
| R0 | Seed-only: 5 seeds on the same window | all retrained rungs |
| R0b | Data-resample: 5 VM-bootstrap replicates on the same window, fixed seed | all retrained rungs |
| R1 (headline) | Periodic weekly refit from scratch on an expanding window | all retrained rungs |
| R2 | Periodic daily refit | rungs 1–3 |
| R3 | Error-triggered: ADWIN (δ = 0.05) on the model's own absolute p95 error, 24 h minimum gap | rungs 1–3 |
| R4 | Input drift: Page-Hinkley on the cohort's daily mean CPU | rungs 1–3 |

- Rungs 1–3 = L1, L1-quantile, DLinear, EBM, LightGBM (5 models).
- Retraining chains run with 2 seeds; τ_retrain is the median over the 2.
- Seed and resample floors are computed on 3 pre-declared versions (first, middle, last).
- Bitbrains R1: about 10 versions after excluding the hold-out week (exact count fixed by the pre-freeze duration check).
- Azure R1: refits at days 14, 21, 28 (3 versions); floors computed on all 3.
- R3 and R4 are generic detectors and deliberately differ from DynAPM's skill-relative trigger.

## 7. Metrics

**Accuracy:** p95 MAE in percentage points (headline); pinball loss at τ = 0.95 against the 288 realised values; class correctness (secondary). Azure horizons use the 5-minute average CPU readings.

**Stability (headline):**
- Per explanation pair (v vs v+1, seed pairs, or perturbation pairs): use only the groups the model consumes, then drop groups that are exactly 0 in both explanations. A group that is 0 in one and non-zero in the other stays in.
- **[v3.2]** Headline metric, on the retained groups: total-variation distance between attribution-share vectors, TV = ½ Σ_g |s_a,g − s_b,g|, where s = mean |φ| over the probe set, renormalised to sum to 1 over the retained groups. TV ranges from 0 to 1 and is the share of attribution mass that moves between groups.
- Secondary measures (still reported): Kendall τ_b of the mean-|φ| ranks; top-3 Jaccard (k = number retained if fewer than 3); instance-level versions of TV, τ and Jaccard.
- **[v3.2]** Floors, on the same window as the version, at the 3 floor versions:
  - Seed floor (R0, stochastic models): median TV over the pairs among 5 seeds. A deterministic fit gives 0.
  - Data-perturbation floor (R0p, replaces R0b in the floor): 5 replicates with a fixed model seed; replicate r drops a random fraction 1/w of the training origins within each VM (fixed RNG seed per replicate; w = window length in weeks), so the dropped share equals the share one weekly refit adds at that version and every VM stays in. Floor = median TV over the pairs among the 5 replicates.
  - F_m = max(seed floor, perturbation floor), per model, per floor version, then the median across floor versions.
- **[v3.2]** Excess instability: E_m = median over consecutive version pairs of TV_retrain − F_m, where TV_retrain is the median over the 2 chains.
- **[v3.2]** Floor quality: the floor is usable if F_m ≤ 0.25 TV. If not, the model is reported descriptively only and drops out of the confirmatory families.
- **[v3.2]** The VM bootstrap (R0b, §6) is kept as a descriptive "training-population sensitivity" diagnostic: reported, not used in E or in floor quality.
- Every stability table reports TV, Kendall τ and top-3 Jaccard side by side, the floor that applied, and the mean number of compared groups n̄.
- Fairness check for every H2 contrast: recompute E for r and L* on the intersection of groups both consume; if the classification changes, label it "inconclusive (depends on group set)".
- Rolling-probe variant (drift analysis only): probes from the newest window, so change includes input and model change; zero-shot Chronos-2 gives the input-only reference.

**Faithfulness:** deletion AOPC (remove groups in attribution order using the same sampled baseline; adapted from Ozyegen et al.'s AOPCR/APT); Spearman correlation with injected effects on semi-synthetic data (Zhao & Ma's injection design).

**Simplicity:** effective number of groups = exp(entropy of attribution shares); groups needed for 80% of attribution mass; non-zero parameters/leaves/weights.

**Simulatability (supporting, LLM stand-in):** given an anonymised explanation (top groups and signs) and a one-group counterfactual edit, predict the model's p95 class. Conditions: true, none, random, shuffled, each with history shown and hidden; plus a stale condition (explanation from v, model v+1). Score: gain of the true explanation over the best null condition, in pp.
- Validity gate on semi-synthetic data with known injected effects: true > shuffled ≥ random ≈ none, gain ≥ 10 pp with CI above 0, in at least 2 of 3 data seeds.
- Models: two pinned open-weight families of about 8B parameters, 4-bit, run locally. If none passes, ONE pinned commercial API model (record exact model ID, version and dates; anonymised public-trace inputs; logged for AI-use disclosure). If that also fails, drop simulatability and report the failed gate as a result.

## 8. Separating legitimate change from instability

1. Fixed probes remove input change; only model change remains.
2. Ensemble reference: per window, average attributions over 5 seeds × 5 resamples (resamples only for deterministic models). The change in this ensemble mean between windows estimates legitimate change. A single model's change = projection onto the ensemble-mean change (legitimate) + residual (instability).
   **[v3.1]** For R1, the reference is computed at the 3 floor versions and interpolated between them (descriptive use only). For H3, the reference is computed at every actual R3/R4/R1 refit point for rungs 1–3 (cheap models), with no interpolation.
3. Drift regression on rolling probes: change ~ drift + rung + regime + (1 | VM), drift = Wasserstein distance between successive windows on inputs and target. Legitimate change should scale with drift; the intercept at zero drift estimates instability.
4. Semi-synthetic ground truth: a lag-24h effect injected into real Bitbrains series, switching on at a known date. Explanations should change at the switch and nowhere else. The same data serve faithfulness and the LLM gate.

## 9. Research questions, hypotheses and decision rules

Confirmatory cohorts, R1, CPU p95, primary probe set, unless stated otherwise. **[v3.2]** E, ΔE and their thresholds are in TV units (§7).

**RQ-A1 / H1.** E_m ≥ 0.10 TV for at least one retrained, non-anchor rung with a usable floor (F_m ≤ 0.25 TV).
Support: Holm-adjusted lower CI bound > 0.10 TV for at least one rung. Refutation: every rung's CI lies within ±0.10 TV. Otherwise inconclusive. Replicated on Azure.

**RQ-A2 / H2.** Rung r beats L* if the Holm-adjusted upper CI bound of its relative p95 MAE difference is ≤ −2%. Each rung that beats L* is classified on ΔE_r = E_r − E_L*:
- Costly: lower CI bound ≥ 0.10 TV. Free: upper CI bound < 0.10 TV. Inconclusive: anything else, including "depends on group set" or "depends on probe set".
- Rungs that don't beat L* are labelled "no accuracy gain"; their ΔE_r is descriptive.
- H2 supported: at least one rung beats L* and every such rung is Costly. Refuted: at least one rung that beats L* is Free. Inconclusive: none Free, at least one Inconclusive. Collapse: no rung beats L*; reported as a finding.
- Pareto-front non-dominance probabilities on (p95 MAE, E) are descriptive. Replicated on Azure.

**RQ-A3 / H3 (Bitbrains only, rungs 1–3).** Per refit, R3 and R4 produce larger raw change than R1, and a larger legitimate share.
Support: CIs of both differences above 0. Refutation: CI of the legitimate-share difference includes 0 or lies below it. No accuracy comparison between regimes is made or reported as a finding.

**RQ-A4 / H4 (supporting).** H4a: loss of simulatability gain under stale explanations increases with E (mixed-model slope, CI above 0; conditional on the gate). H4b: deletion AOPC on injected-effect data decreases with E (slope, CI below 0).

## 10. Statistics

- Unit: the VM; all comparisons paired on the same VMs, origins and probes.
- Intervals: VM-cluster bootstrap, 2,000 resamples, percentile CIs; each VM's 4 probes resample together.
- Holm correction within each family, α = 0.05.

| Family | Tests | Count |
|---|---|---|
| F1 | H1 (E in TV), per non-anchor rung with usable floor, F_m ≤ 0.25 TV (Bitbrains) | ≤ 10 |
| F1-Az | H1 (E in TV) on Azure | ≤ 10 |
| F2a | H2 accuracy, rung beats L* | ≤ 9 |
| F2b | H2 stability classification (ΔE in TV) | ≤ 9 |
| F2-Az | F2a + F2b on Azure | ≤ 18 |
| F3 | H3: {R3, R4} vs R1 × {raw change, legitimate share} × 5 models | 20 |
| F4 | H4a, H4b slopes | 2 |

Minimum relevant effects: p95 MAE 2% relative; pinball loss 2% relative; class correctness 1 pp; E and ΔE 0.10 TV, i.e. 10% of attribution mass shifting between groups **[v3.2]**; top-3 Jaccard 0.15 (secondary); AOPC 10% relative; simulatability 10 pp.
Replication agreement: each H1 and H2 decision falls in the same outcome class on Azure as on Bitbrains.
Pre-registration: the analysis plan (this document plus the code commit that implements it) is hashed before any confirmatory run. Amendments after the pilot are logged with dates before confirmatory data are used. **[v3.2]** The post-pilot amendment AMD-18 and the outcome of pilot 1 are disclosed in the paper (docs/pilot_history.md).

## 11. Pilot and go/kill

**Pilot 1 (run under v3.1, 2026-12-05; reported in the paper).** Scope: 50 Bitbrains development VMs; CPU p95; LightGBM, DLinear, PatchTST (untuned defaults); regimes R0, R0b, R1; 5 seeds and 5 resamples; 200 primary probes; K = 16. Rule: go if, for at least one model, median E ≥ 0.10 (Kendall τ units) and CI above 0; kill if E < 0.10 for all three models, or the floor used has τ < 0.6 for all three. Outcome: KILL on both criteria. Outputs kept unchanged in results/summary/stage2/.

**[v3.2] Pilot 2 (re-pilot under AMD-18).** Same scope as pilot 1 except:
- Tuning first, on the development cohort only (the equal-budget tuning of §4): for LightGBM, DLinear and PatchTST, random search over 20 configurations each; train on days 1–21, validate on days 22–35 by CPU p95 MAE; EWMA α is tuned the same way. The hold-out week (days 85–91) is never used. The selected configurations are frozen and recorded.
- Regimes R0 (5 seeds), R0p (5 data-perturbation replicates, §7) and R1; R0b is run as the descriptive VM-bootstrap diagnostic.
- Headline metric TV (§7).

Outputs of pilot 2 (results/summary/stage2_pilot2/):
1. E (TV) per model with the 95% VM-cluster CI, the floor that applied and its TV, and n̄; Kendall τ and top-3 Jaccard as secondary measures; the VM-bootstrap diagnostic.
2. Tuned accuracy against persistence, seasonal-naive and EWMA. Accuracy is not part of go/kill (H2 "collapse" is a valid outcome) but is reported plainly.

Go/kill for pilot 2 (pre-declared, final):
- Go: for at least one model, median E ≥ 0.10 TV with the CI above 0, AND that model's floor is usable (F_m ≤ 0.25 TV).
- Kill: otherwise. Study (a) then stops permanently; the result is reported, and no further fixes are proposed. The fallback is not run without the author's new decision.
The pilot rule (CI above 0) is deliberately looser than H1's confirmatory rule (CI above 0.10): the pilot asks whether the effect is worth studying; H1 is the claim. The pilots use development VMs only.

After GO only:
3. **[v3.1]** Grouped-Shapley timing per version under sustained load: at least 60 minutes of continuous computation, with the Mac plugged in and prevented from sleeping. Recompute the compute estimate from these timings and apply the K / probe-count fallback rule (§12).
4. Chronos-2 fine-tuning and Shapley timing, applying the rung-6 rule.
Then stop for the Stage 3 decision.

Fallback if killed (within RQ1): a static accuracy–explainability front across the ladder (faithfulness, simplicity, simulatability) plus a short stability note. Requires a new design approval.

## 12. Compute plan and fallbacks

Estimates, to be replaced by pilot timings. Shapley costs probes × 1,024 × 16 forward passes per version. Bitbrains: about 52 runs per deep model; Azure: about 36. Rough totals: 6–7 days of unattended Shapley compute; 2–3 weeks including training and the LLM gate. The MacBook Air M3 is fanless, so sustained throughput may be lower than short benchmarks.
Pre-declared fallback if pilot timings project more than 10 days of Shapley compute: first K = 8, then 2 probes per VM, in that order, each logged as an amendment before the confirmatory run.

## 13. Overlap boundaries

- DynAPM (M3, FGCS): (a) makes no accuracy or operational claim about any retraining regime; no static-profile comparison, no gate, no lifecycle outcome; disjoint corpora; generic triggers. Cite DynAPM for the profile-field definitions and for regime effects on accuracy. No DynAPM code is reused.
- EAAI manuscript (M2): shares Bitbrains and its cleaning rule (cited). (a) makes no multi-resource or parameter-sharing claims; different targets.
- M1 rebuild (TimeTrack, Alibaba 2018): no shared dataset; no explanation or retraining content.
- P1 cited for the profile model; P2 no overlap.
- Rejection history of any paper is never mentioned.

## 14. Pre-freeze checks (implementation phase)

1. Bitbrains Rnd: actual duration and VM count from timestamps; gap and invalid-row profile; number of R1 versions after the hold-out week.
2. Bitbrains: citation required by the GWA-T-12 archive.
3. Azure: number of VMs eligible under §1; timestamp reference; files holding CPU readings; bucket definitions.
4. Azure: LICENSE text and citation wording.
5. Azure download (about 156 GB compressed) to the SSD; keep only selected VMs' readings in processed form.
6. Chronos-2 pretraining data and memorisation probe (§4).
7. Current releases and licences of two local ~8B open-weight LLM families.
8. Pinned library versions (forecasting framework, shap, interpret, Captum, LightGBM, PyTorch) and MPS support for every deep model.
9. Pilot timings (§11), then the decisions on K, probes per VM and rung 6.
