DESIGN v4.1 (final freeze candidate)

Explanation stability and accuracy of cloud resource forecasters under scheduled retraining: a pre-registered confirmatory study

Version: v4.1, 2026-12-08.
Status: approved by the author as the freeze candidate. It becomes frozen when the freeze commit and the OSF registration both exist (§10, §11).
Supersedes: design/DESIGN.md (v3.1) and design/DESIGN_v3.2.md for all confirmatory work. Both stay byte-identical as the record of pilots 1 and 2.
Type: measurement study, with no new forecasting method.
Thesis link: RQ1 (forecast accuracy and the accuracy–explainability trade-off), with RQ2 (retraining) as the setting, and O1 (profile robustness).
1. Framing and route

Question. Are the explanations of cloud resource forecasters stable across scheduled retraining, and do learned models beat simple ones on 24 h profile fields?

Why every outcome is informative. The study is designed so that every outcome class is a reportable result:

Equivalence. Scheduled refits do not require explanation versioning.
Equivalence after floor correction, with raw change above the margin. Attribution-drift monitoring must be corrected for the refit noise floor.
Non-equivalence. Explanations must be versioned with the model.
Collapse on accuracy. Simple anchors are the defensible choice for these profile fields.
Population sensitivity larger than retraining sensitivity. Explanations do not transfer between fleets, so cohort composition matters more than the refit schedule.

Origin of the hypotheses. Two pilots on the 50 Bitbrains development VMs (design v3.1, 2026-12-05; design v3.2, 2026-12-06) were both stopped under the opposite hypothesis, that retraining causes substantial instability. They are disclosed in full in docs/pilot_history.md and are the source of the hypotheses here. Their exploratory findings were:

Floor-corrected retraining change E (TV) was within the noise floor for DLinear (−0.012) and PatchTST (−0.017). For LightGBM it was above the floor but small (0.069, CI 0.051–0.091).
Persistence was the most accurate method for 24 h CPU p95 (p95 MAE 1.344), ahead of every tuned model.
VM-bootstrap explanation change exceeded weekly retraining change for all three models.

No confirmatory-cohort data have been modelled, attributed or inspected for results.

Route. Self-pre-registration:

v4.1 is frozen by a git commit hash in the implementation repository plus an OSF registration that references it (§11).
Confirmatory runs start only after both exist.
Primary target: Empirical Software Engineering, as a regular article. Alternative: ACM TOSEM.
2. Research questions and thesis mapping
ID	Question	Role	Thesis link
S1	Is floor-corrected explanation change under weekly retraining within ±0.10 TV for each retrained model?	Primary	RQ1 explainability; RQ2 setting
S2	Does any learned model beat all simple anchors on 24 h CPU p95 by at least 2% relative p95 MAE?	Primary	RQ1 / H1
S3	Against L*, is any accuracy gain bought with stability (trade-off)?	Secondary	RQ1 accuracy–explainability
S4	Is explanation change under a change in the training population larger than under retraining?	Secondary	O1

H2 (retraining overhead) and H3 (dynamic vs static profiles in lifecycle management) are not tested by this study.

3. Data and cohorts
3.1 Primary corpus: Bitbrains GWA-T-12 Rnd
Source: https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip. The SHA-256 is in docs/data_sources.md. The citation is as required by the GWA archive.
Span: 1 Jul to 29 Sep 2013, Europe/Amsterdam local time, 91 days (day 1 = 1 Jul), 5-minute sampling.

Cleaning (EAAI rule, restricted to the modelled resources):

A row is invalid if CPU usage [%] is non-finite, below 0 or above 100, or if Memory usage [KB] is non-finite or below 0.
Invalid rows are removed without repair: the slot becomes missing, with no clipping and no imputation.
Any VM with a duplicate timestamp, exact or conflicting, is excluded.
Capacity is never used for validity.
Gaps stay as empty slots on the fixed 5-minute grid.

Eligibility, checked in this order:

no duplicate timestamps;
present from day 1 to day 91;
at least 95% of 26,208 slots with a valid CPU value;
median sampling interval 300 ± 1 s;
CPU not constant over days 1–7.

Cohorts. The cohort hash is int(SHA-256("bitbrains:<vm_id>")), sorted ascending among eligible VMs.

Development: the 50 lowest-hash VMs.
Confirmatory: the remaining 279 VMs (cohorts/bitbrains_cohorts.json).

Lenient-cleaning sensitivity cohort:

Under the lenient rule, CPU > 100 rows are kept as measured, and rows with zero CPU or memory capacity are treated as missing.
The cohort is the 278 primary-confirmatory VMs that are also lenient-eligible. VM 162 is not lenient-eligible.
The 19 VMs eligible only under the lenient rule are not added.
3.2 Replication corpus: Azure Public Dataset V2 (VM traces)
Span: 30 days, 5-minute min/max/avg CPU per VM.
Eligibility:
vmcreated = 0;
vmdeleted = 2,591,400 s (the end-of-trace marker);
at least 95% of 8,640 slots present.
Cohorts. The hash is int(SHA-256("azure:<vm_id>")), ascending.
Development: 20 VMs.
Confirmatory: the next 500 VMs, from 304 subscriptions with at most 9 VMs per subscription (cohorts/azure_cohorts.json).
Calendar: on the trace clock. Hour = (t mod 86,400)/3,600, and weekday = day index mod 7. The true local time is unknown, which is stated as a limitation.
Static attributes: Azure core and memory buckets. Bitbrains exact values are mapped to the smallest Azure bucket label at or above the value (cores 2/4/8/24/>24; memory GB 2/4/8/32/64/>64).
Citation: Resource Central (SOSP'17) and the dataset licence, as recorded in docs/data_sources.md.
3.3 Not used

Alibaba 2018, Materna, Google 2019 and TimeTrack.

3.4 Data-access rule

Until the freeze (§10), confirmatory VMs may only be used for the cleaning and eligibility profiling already done. That means no fitting, attribution or inspection of results.

4. Target, inputs and attribution groups
4.1 Target
At each hourly origin t, per VM, the target is CPU p95 over (t, t + 24 h]: the 95th percentile, by numpy linear interpolation, of the 288 five-minute values.
A horizon is scored only if at least 200 of its 288 slots are observed.
Azure uses the 5-minute average CPU readings.
4.2 Inputs
Hourly mean and hourly p95 of CPU over the last 168 h.
Hour of day and day of week at the origin.
Static VM attributes (core count, memory size) as the per-VM mode over days 1–7, frozen.
Hour k covers slots 12k+1 to 12k+12. An origin at hour K uses hours K−168 to K−1, and its horizon is slots 12K+1 to 12K+288.
An hourly aggregate needs at least 6 of its 12 slots.
Origins with more than 16 of 168 missing input hours are excluded. Remaining missing hours are forward-filled, or backward-filled at the window start.
Excluded origins are reported per VM and over time.
Engineered features for the linear models, EBM and LightGBM are computed inside each model's pipeline from this raw input. For LightGBM these are the raw input plus the mean and max of each history group per channel.
There are no cross-resource inputs.
4.3 Attribution groups (10 groups, 1,024 coalitions)
Group	Content
G1	Last 6 h
G2	Hours 7–24
G3–G8	Days 2–7, one group per day
G9	Calendar
G10	Static VM attributes
5. Models
5.1 Ladder
Rung	Model	Groups consumed
0 (anchor)	Persistence: p95 of the last 288 slots	–
0 (anchor)	Seasonal-naive: p95 of the 288 slots one week before the horizon	–
0 (anchor)	EWMA over the 7 trailing daily p95 values, α tuned (§5.3)	–
1	Lasso (squared loss + L1 penalty)	G1–G10
1	L1-penalised quantile regression, τ = 0.95 (pinball loss)	G1–G10
1b	DLinear	G1–G8
2	EBM	G1–G10
3	LightGBM (global, L1 objective)	G1–G10
4	N-BEATS-interpretable	G1–G8
4	TFT	G1–G10
5	PatchTST	G1–G8
5	iTransformer	G1–G10 (calendar and static as variate tokens)
6 (conditional)	Chronos-2, fine-tuned per version	G1–G9 (calendar as covariates)
anchor	Chronos-2, zero-shot	accuracy only

Rung-0 anchors need at least 200 observed slots.

5.2 Common rules
Every model predicts the same scalar target.
DLinear, PatchTST, N-BEATS-interpretable, TFT and iTransformer use their native backbone plus a direct scalar head, trained with L1 loss in pp.
L1-quantile regression keeps its pinball loss.
Deep models:
per-sample instance normalisation of the hourly-p95 history (RevIN without affine);
AdamW;
at least 1,500 optimiser steps;
run on MPS.
Clipping: all outputs are clipped to [0, 100]%.
N-BEATS-interpretable: with a scalar head, its trend/seasonality decomposition no longer explains the target, so its native attributions are "not available". The grouped Shapley headline is unaffected.
Chronos-2:
It forecasts the hourly-p95 series 24 steps ahead, and s = the maximum of the 24 median (q0.5) forecasts.
Rung 6 adds a linear calibration a + b·s, fitted with L1 loss on each version's training window.
The zero-shot anchor uses raw s, uncalibrated, and its accuracy is descriptive with this caveat.
Rung-6 rule: fine-tuned Chronos-2 is kept only if both hold; otherwise it is dropped and the drop is reported.
fine-tuning takes at most 30 min per version on MPS;
its grouped-Shapley time per version is at most 2× PatchTST's.
Chronos-2 contamination:
Its pretraining list was checked (paper Table 6).
The memorisation probe was not flagged on either corpus: Azure +0.18 pp, Bitbrains −8.76 pp.
Zero-shot Chronos-2 is unstable on 3 of 200 spiky Bitbrains contexts, and this is reported.
Processes and versions:
LightGBM and torch run in separate processes.
Python 3.12.16, with dependencies locked in uv.lock, including neuralforecast 3.4.0 and chronos-forecasting 2.3.2.
L*: the rung-1 model (Lasso or L1-quantile) with the lower tuning objective (§5.3), frozen before the confirmatory runs.
Azure ladder (replication): L*, LightGBM, DLinear and PatchTST, with the Bitbrains-frozen configurations. No Azure-specific tuning.
5.3 Tuning (development VMs only, equal budget)

Diagnosis first. Tuned LightGBM was worse than its untuned defaults on the pilot-2 evaluation windows (p95 MAE 2.149 vs 1.590). Before any retuning, Phase 0 checks and reports the following:

(a) Is the tuning objective identical to the evaluation metric? That means the same target, aggregation, admissibility and clipping.
(b) Was the default configuration among the candidates?
(c) Is there any train/validation mismatch, such as training-set size or validation length?

The records suggest two leading causes, which are inferences to confirm in the code:

The default was not a candidate (its λ_l2 = 0 lies outside the search range).
A low-capacity configuration was selected on 10,019 rows and a 9-day validation window, then refit on up to 62,839 rows.

Folds. Rolling origin with an expanding window, 5 folds.

Fold cutoffs are d = 21, 35, 49, 63 and 77.
Fold d trains on origins whose horizon ends by the end of day d. It validates on origins whose horizon lies in (d, d + 14] days, capped at day 84.
Together, the validation windows cover days 22–84.
Origins with origin day 31–38 are inadmissible and drop out.
The hold-out week (days 85–91) is never used.

Candidates. Candidate 0 is each model's default configuration, followed by 20 configurations drawn once from a fixed RNG (seed 20261205 + model index).

LightGBM defaults: lr 0.05, 31 leaves, min 50 rows per leaf, 500 trees, no subsampling.
Search space: learning_rate log-U[0.01, 0.2]; num_leaves {15, 31, 63, 127}; min_data_in_leaf {20, 50, 100, 200}; n_estimators {200, 500, 1000}; lambda_l2 log-U[1e-3, 10]; feature_fraction {0.6, 0.8, 1.0}; bagging_fraction {0.7, 0.85, 1.0}.
DLinear defaults: kernel 25, lr 1e-3, batch 256, 15 epochs.
Search space: lr log-U[1e-4, 3e-3]; weight_decay log-U[1e-5, 1e-1]; batch {128, 256, 512}; kernel {13, 25, 49}; epochs {15, 30}.
PatchTST defaults: patch 16, stride 8, 3 layers, d 64, 4 heads, FFN 128, dropout 0.1, lr 1e-3, batch 256, 15 epochs.
Search space: lr log-U[1e-4, 3e-3]; weight_decay log-U[1e-5, 1e-1]; batch {128, 256}; (patch, stride) {(12, 6), (16, 8), (24, 12)}; d {32, 64, 128}; layers {2, 3, 4}; heads {4, 8}; FFN 2d; dropout {0.0, 0.1, 0.2}; epochs {15, 30}.
EWMA: default α 0.3, plus 20 values of α ~ U[0.05, 0.95].
Lasso, L1-quantile, EBM, N-BEATS-interpretable, TFT, iTransformer: the library defaults (with the scalar head where applicable) are candidate 0. Their search spaces are written into the freeze commit before any tuning run.

Objective. The objective is identical to the S2 accuracy metric: p95 MAE in pp on the scalar target, pooled and row-weighted over all validation origins of all folds, with the same admissibility and clipping. One fit per configuration and fold, seed 0.

Selection. The lowest objective wins, and ties go to candidate 0.

The selected configuration therefore cannot be worse than the default on development validation.
If candidate 0 is selected, this is logged.
The selections are written to a tuning_selected file and included in the freeze commit.

Disclosure. Hyperparameters are chosen with data up to day 84. That is a temporal look-ahead relative to early R1 versions. It comes only from development VMs, which are disjoint from the confirmatory VMs.

6. Probes, background and retraining regimes
6.1 Probes and background

Primary probes:

4 per VM, with origins in days 8–13.
Days are ranked by SHA-256("<corpus>:<vm>:probe-day:<d>").
The hours {02, 08, 14, 20} are taken in the order of SHA-256("<corpus>:<vm>:probe-hour:<h>"). Each hour takes the lowest-ranked unused admissible day.
A probe must have zero imputed input hours. Otherwise the next origin under the same rule is used, and the replacement is logged.
Totals: Bitbrains 1,116 probes; Azure up to 2,000.

Hold-out probes (Bitbrains only): the same rule on days 85–91, which no regime ever trains on. Azure is too short for a hold-out week, and this is stated as a limitation.

Background B: 64 origins.

Bitbrains: the 64 admissible development-VM origins in days 8–13 that are not probes, with the lowest SHA-256("bitbrains:background:<vm>:<K>").
Azure: the same rule on its 20 development VMs.
B is disjoint from all evaluated VMs.

K draws: 16 per probe, without replacement from B, with RNG seed SHA-256("<corpus>:kdraw:<vm>:<K>") mod 2^32.

Probes, B and the K draws are frozen across all versions and regimes.

6.2 Regimes

R1 (headline): weekly refit from scratch on an expanding window.

Each version trains on all admissible origins whose horizon ends by the refit day.
There are 2 chains, with model seeds 0 and 1.
Bitbrains has 11 versions, with refits at the end of days 14, 21, …, 84. Azure has 3 versions, with refits at days 14, 21 and 28.
Each version is evaluated on the origins whose horizon lies in the week after its refit; for Azure, up to day 30.

Floor versions: Bitbrains v1, v6 and v11; Azure all 3 versions. The window length is w = refit day / 7 weeks, so w = 2, 7 and 12 for Bitbrains.

Regimes at the floor versions, all on the same training window:

Regime	Definition	Use
R0 (seeds)	5 model seeds, 0–4; seeds 0 and 1 come from the R1 chains. Stochastic models only; a deterministic fit gives 0.	Seed floor
R0p (perturbation)	5 replicates, model seed 0. Replicate r at version v drops round(n_vm / w) of each VM's training origins, uniformly without replacement, RNG seed 8000 + 100·v + r. Every VM stays in.	Perturbation floor
R0b (VM bootstrap)	5 replicates, model seed 0. Replicate r draws a bootstrap sample of the cohort's VMs, with RNG seed 7000 + r, the same at every floor version.	S4
R0v (dose-matched VM drop)	5 replicates, model seed 0. Replicate r at version v drops round(N / w) whole VMs, uniformly, RNG seed 9000 + 100·v + r. N is the number of cohort VMs.	S4d

Retraining regimes other than R1 (daily, error-triggered and drift-triggered refits) are not part of this study.

7. Measurement
7.1 Attribution
Attributions are exact grouped Shapley values over the 10 groups.
An absent group is filled with the probe's K = 16 interventional draws from B.
φ is computed from marginal differences, so a group a model ignores gets exactly 0.
A group a model does not consume is a dummy (φ = 0).
The explainer is deterministic given the model. Any measured change is therefore a change in the model.
A Shapley efficiency error above 1e-9 on any run is logged and investigated before analysis.
7.2 Explanation change

For each explanation pair (versions v and v+1, two seeds, or two replicates):

Only the groups the model consumes are used.
Groups that are exactly 0 in both explanations are dropped.
A group that is 0 in one explanation and non-zero in the other stays in.

Headline measure:

TV = ½ Σ_g |s_a,g − s_b,g|, where s is the mean |φ| over the probe set, renormalised to sum to 1 over the retained groups.
TV runs from 0 to 1 and is the share of attribution mass that moves between groups.

Secondary measures:

Kendall τ_b of the mean-|φ| ranks. If τ_b is undefined because a vector is constant, it is 1 when both vectors are equal and 0 otherwise.
Top-3 Jaccard, with ties broken by the lower group index. If fewer than 3 groups are retained, k = the number retained.
Instance-level TV: the mean over probes of TV between the per-probe |φ| shares. A probe is skipped when its shares are undefined.
7.3 Floors and excess change
Seed floor: the median TV over the 10 pairs among the 5 seeds.
Perturbation floor: the median TV over the 10 pairs among the 5 R0p replicates.
F_m: at each floor version, take the larger of the two floors, then the median across floor versions.
The floor is usable if F_m ≤ 0.25 TV. A model with an unusable floor is "not assessable" in P1 and is reported descriptively.
TV_retrain for a consecutive pair is the median over the 2 chains.
E_m = the median over consecutive version pairs of TV_retrain, minus F_m.
Raw change = the median over consecutive pairs of TV_retrain.
7.4 Margins

0.10 TV for E, ΔE and raw change.

With 8–10 retained groups, an average group holds about 0.10 of the attribution mass. A change of 0.10 TV therefore moves about one average group's whole share, which is roughly the smallest change an operator reading a share chart or a top-k list would act on.
In pilot 2, a raw retraining TV of 0.12 for LightGBM left top-3 Jaccard at 1.0. That is an exploratory observation.
The margin was fixed in amendment AMD-18 (approved 2026-12-05) and pre-registered in commit 8f5b0f6 before any pilot-2 run.
Using it as an equivalence margin was decided after pilot 2. This is disclosed, and δ* (§8.6) is reported.

2% relative p95 MAE for accuracy.

7.5 Accuracy
Headline metric: p95 MAE in pp, pooled and row-weighted over all evaluation origins of all R1 versions (chain seed 0; chain seed 1 is reported descriptively). Anchors are scored on the same origins.
Relative difference = (MAE_r − MAE_ref) / MAE_ref.
Secondary, descriptive: pinball loss at τ = 0.95 against the realised target.
7.6 Statistics
Unit: the VM, with all comparisons paired on the same VMs, origins and probes.
Intervals: cluster bootstrap with 2,000 resamples (seed 20261205) and percentile intervals.
Bitbrains resamples VMs, each with all its probes and evaluation origins.
Azure resamples subscriptions as the primary analysis, and VMs as a pre-registered sensitivity check.
Fitted models are held fixed. Shares, TVs, floors and errors are recomputed per resample.
p-values: one-sided bootstrap p-values by inversion of the percentile interval. For H0: θ ≥ δ, p = (1 + #{θ*_b ≥ δ}) / (B + 1), and symmetrically for the other direction.
Multiplicity: Holm step-down within each family at α = 0.05.
A "Holm bound" is the one-sided bound at the Holm-adjusted level for that test's rank.
Equivalence (TOST): "Equivalent" means both Holm-adjusted one-sided 95% bounds lie inside (−margin, +margin). That is the same as a two-sided 90% interval inside the margin.
p_TOST = the larger of the two one-sided p-values, and Holm is applied to p_TOST.
Intersection–union test (S2): p = the largest of the three one-sided p-values against the three anchors, and Holm is applied across models.
Limitation: the bootstrap holds fitted models fixed, so it does not capture refit randomness. Per-chain robustness labels (§8.4) partly address this.
7.7 Validity checks

Deletion AOPC (all models, both corpora):

At each floor version, on the primary probes, groups are removed in attribution order using the same sampled baseline.
AOPC_true is compared with the mean AOPC over 10 fixed random orders.
A model passes if AOPC_true − AOPC_random has a cluster-bootstrap 95% CI above 0 at every floor version.
A model that fails has its P1 class reported with "attributions not shown faithful".

Positive control (Bitbrains development VMs only):

Data: the 50 development VMs, CPU p95 target, the frozen tuned configurations, and the same probes and background as the development set (the IMP-13 B and the K draws).
Models: L*, LightGBM and PatchTST.
Injected effect:
For every origin whose horizon starts after the end of day 49, the target becomes y′ = clip(y + β·(g3 − μ), 0, 100).
g3 is the mean hourly p95 over input hours 25–48 before the origin, which is group G3.
μ is the VM's mean hourly p95 over days 1–7.
Inputs are unchanged.
G3 is consumed by all three control models.
Location:
The effect first enters training data at version 7 (refit at the end of day 56), so the switch pair is v6 → v7.
Versions 1–6 are unaffected.
Size:
β is the smallest value in {0.5, 1, 2, 4, 8} for which L*'s raw TV between v6 and v7 in the injected chain is at least 0.20. That is twice the margin, mostly as mass moving to G3.
β is calibrated on L* in the exact chain setup, including dilution by the expanding window.
If no β reaches 0.20, the control fails for every model.
Regimes: R1 (2 chains × 11 versions), R0 and R0p at v1, v6 and v11, all on the injected data.
Pass rule, per control model: TV_retrain at the v6 → v7 pair minus F_m ≥ 0.10, with the VM-cluster bootstrap 95% CI above 0.
E at the pre-switch pairs (v1 → v6) is reported as a descriptive specificity check.
For L* the check is partly circular, because β is calibrated on it. It mainly tests the floor and interval machinery, and the paper says so.
Consequence: if a control model fails, every model it covers has its P1 "Equivalent" reported only as "no change detectable by this instrument".

Coverage map:

Control model	Covers
L*	L*, the other rung-1 model, DLinear (linear in its inputs)
LightGBM	LightGBM, EBM
PatchTST	PatchTST, N-BEATS-interpretable, TFT, iTransformer
none	Chronos-2 fine-tuned, if kept: labelled "no control"

The control is run on Bitbrains only. Its coverage map applies unchanged to the Azure replication of the same models.

Part 2 of 2. It continues directly from part 1.

8. Pre-registered outcomes
8.1 Primary outcomes (headline)

P1 (S1, explanation stability).

Scope: each retrained non-anchor model with F_m ≤ 0.25 TV.
Statistic: E_m.
Classes:
Equivalent: TOST within ±0.10 TV.
Not equivalent: Holm lower bound ≥ 0.10.
Inconclusive: anything else.
Not assessable: F_m > 0.25.
Study level:
Stable: every assessable model is Equivalent.
Unstable: any model is Not equivalent.
Partly inconclusive: otherwise.
Conditions: the positive-control consequence and the AOPC label (§7.7).
The lower margin is almost always met because E ≥ −F_m. The paper states that P1 works in practice as a non-superiority test.

P2 (S2, accuracy against simple baselines).

Scope: each learned model (rungs 1 to 6).
Statistic: the relative p95-MAE difference against each anchor.
Classes:
Beats simple baselines: the Holm upper bound is ≤ −2% against persistence, seasonal-naive and tuned EWMA (intersection–union).
Collapse (study level): no learned model beats the simple baselines. This is a valid headline outcome.
8.2 Secondary outcomes

S1-raw (raw explanation change). The median TV_retrain per model, with its interval.

Raw-equivalent: TOST within ±0.10 (the lower bound is automatic because TV ≥ 0).
Raw drift above 0.10: Holm lower bound ≥ 0.10.
Inconclusive: anything else.

How P1 and S1-raw together form the practical message on attribution-drift monitoring:

P1	S1-raw	Message
Equivalent	Raw-equivalent	A 0.10 alert threshold is safe for scheduled refits
Equivalent	Raw drift above 0.10	Alerts will fire on refit noise, so thresholds must be corrected for the floor
Not equivalent	any	Explanations must be versioned with the model
other combinations		Reported as inconclusive for monitoring

S2-p (named comparison with persistence). For each learned model:

Beats: Holm upper bound ≤ −2%.
Equivalent: TOST within ±2%.
Worse: Holm lower bound ≥ +2%.
Inconclusive: anything else.

S3a (accuracy against L*). For each model other than L*, the relative p95-MAE difference against L*, with the same four classes as S2-p.

S3b (stability against L*). For each model other than L*, ΔE_r = E_r − E_L*.

More stable: Holm upper bound ≤ −0.10.
Equivalent: TOST within ±0.10.
Less stable: Holm lower bound ≥ 0.10.
Inconclusive: anything else.
A trade-off is shown only if some model is Beats in S3a and Less stable in S3b.
Fairness check: E is recomputed for r and L* on the intersection of the groups both consume. If the S3b class changes, it is labelled "depends on group set".

S4 (training-population sensitivity). D_m = (the median over floor versions of the median pairwise TV among the 5 R0b replicates) minus the median TV_retrain.

Population-sensitive: Holm lower bound > 0.
Reversed: Holm upper bound < 0.
Inconclusive: otherwise.

S4d (dose-matched). The same rule as S4, using R0v instead of R0b.

Interpretation caveats, stated in the paper:

S4 mixes the amount of data dropped with which VMs are dropped. S4d holds the amount fixed.
In both, some probe VMs lie outside a replicate's training set.
Lyu et al. (2021) found data sampling to be the largest source of interpretation inconsistency in AIOps classifiers. S4 is framed as a test of that pattern in a new setting.
8.3 Families and test counts

Each family is corrected on its own, and Azure families are corrected separately from Bitbrains.

Family	Bitbrains	Azure
P1	9 (10 if rung 6 kept)	4
P2	9 (10)	4
S1-raw	9 (10)	4
S2-p	9 (10)	4
S3a	8 (9)	3
S3b	8 (9)	3
S4	9 (10)	4
S4d	9 (10)	4
Bitbrains models: Lasso, L1-quantile, DLinear, EBM, LightGBM, N-BEATS-interpretable, TFT, PatchTST and iTransformer, plus Chronos-2 fine-tuned if kept.
Azure models: L*, LightGBM, DLinear and PatchTST.
In P1, S1-raw and S4/S4d, models with an unusable floor drop out of the family, so the counts are maxima.
8.4 Robustness labels (no extra tests)

A P1, S1-raw or P2 class that changes under any of the following is labelled:

"depends on chain": recomputed on each R1 chain separately.
"depends on floor": P1 recomputed with the seed floor only and with the perturbation floor only.
"depends on probe set": P1 and S1-raw recomputed on the hold-out probes (Bitbrains).
"depends on cleaning": P1 and P2 recomputed on the lenient-cleaning cohort for rungs 1–3 (Lasso, L1-quantile, DLinear, EBM, LightGBM) plus PatchTST.
"depends on clustering": Azure only, using the VM-cluster bootstrap instead of the subscription bootstrap.
8.5 Replication
P1, S1-raw, P2, S2-p, S3a, S3b, S4 and S4d are recomputed on the Azure ladder.
A model's result is replicated if its Azure class equals its Bitbrains class. Replication is reported per model and outcome.
8.6 Descriptive outputs (not tested)
The Pareto front on (p95 MAE, E), with bootstrap non-dominance probabilities.
Kendall τ_b, top-3 Jaccard and instance-level TV for every comparison, with n̄ (mean number of compared groups) and the floor that applied.
δ*: the smallest margin at which each model would be Equivalent in P1 and S1-raw.
Pinball loss at 0.95.
Zero-shot Chronos-2 accuracy.
Accuracy of the chain with seed 1.
R0v minus R0p TV.
AOPC values.
Positive-control specificity.
Excluded origins and probe replacements.
9. Related work and contribution
9.1 Contribution

This is a pre-registered study of explanation stability and accuracy for forecasters of 24 h cloud resource profile fields. It combines:

a floor-corrected equivalence test of explanation change under scheduled weekly retraining, with a raw-change secondary outcome;
a model ladder from Lasso to a fine-tuned foundation model, tuned with an equal budget;
two public traces: Bitbrains (primary) and Azure (replication);
accuracy tested against three naive anchors;
a test of training-population versus retraining sensitivity, including a dose-matched contrast;
a positive control and a faithfulness check that qualify every equivalence claim.
9.2 Closest work and differences
Lyu, Rajbahadur, Lin, Chen & Jiang, "Towards a consistent interpretation of AIOps models", ACM TOSEM 31(1), 2021, doi 10.1145/3488269.
What it does: internal (seed, tuning, sampling), external and time consistency of AIOps classifiers on Google job-failure and Backblaze disk data, using permutation importance with Kendall τ/W and top-k overlap.
Differences: this study covers forecasting of profile fields, applies a refit noise floor, uses equivalence margins, includes deep and foundation models, and tests accuracy against naive anchors.
Ostrowski & Hryniewicz, "Beyond Static Importance: Quantifying Stability and Distribution Drift", EXPLIMED 2025, CEUR-WS Vol-4059, paper 14.
What it does: per-feature Shapley stability under rolling XGBoost retraining against an EWMA of past importances, weighted by performance, plus a Wasserstein drift score, on simulated medical voice data and Rocket League data.
It already measures Shapley stability under rolling retraining.
Differences: no refit noise floor, no equivalence test, no cloud data, a single model family, no accuracy test against naive anchors.
Szeląg, Popławski & Adamusiński, "Day-Ahead XGBoost Forecasting of Aggregated Residential Load: Accuracy and SHAP Ranking Agreement Across Experimental Configurations", Energies 19(18):4426, 2026, doi 10.3390/en19184426.
What it does: Spearman agreement of SHAP rankings across sliding vs expanding windows and hyperparameter regimes, with persistence accuracy baselines, on electricity load.
Differences: descriptive agreement only, no floor, one model, not cloud.
Rashid, "Explainable and Energy-Aware Workload Forecasting for Proactive Auto-Scaling in Cloud Data Centers: A Hybrid Deep Learning Approach" (XE-CLA), Acta Innovations 64(2s):624–636, 2026, doi 10.62441/actainnovations.vi.3085.
What it does: quantile CPU forecasting on PlanetLab against persistence and ARIMA, explained with Expected Gradients plus a deletion-faithfulness test.
Differences: no stability analysis under retraining.
Zhao & Ma, "Faithful and Interpretable Explanations for Complex Ensemble Time Series Forecasts using Surrogate Models and Forecastability Analysis", arXiv:2510.08739, 2025 (preprint). A LightGBM surrogate with SHAP, plus injected-feature faithfulness checks. It is cited for injected-effect validation; the positive control here does not depend on it.
Pizarroso, "Collinearity-aware Explainability for Time-series Forecasting: Evidence from Synthetic Benchmarks", ACDSA 2026, doi 10.1109/ACDSA67686.2026.11467759. Per-lag SHAP is unstable under refits because of collinearity, and lag-block grouping helps. This supports the grouped design.
Other work cited:
Lyu, Li, Jiang & Hassan, on model-update strategies in AIOps, ACM TOSEM, doi 10.1145/3664599 (performance only).
Poenaru-Olaru et al., arXiv:2510.10320 (retraining a LightGBM capacity forecaster, accuracy only).
Sengupta et al., arXiv:2602.05082 (an explanation reliability index with a model-evolution axiom).
Ozechi, arXiv:2610.05379 (Isolation Forest explanations under drift).
Bawa, Tekchandani & Rana, Cluster Computing 29:801, 2026, doi 10.1007/s10586-026-06599-4 (SHAP for cloud load forecasting, no stability analysis).

Volume and issue details not yet checked on the publisher pages are completed at the freeze.

9.3 Systematic search (to be completed before the freeze)

DBLP, publication search, each line run separately, exported as BibTeX:

explanation stability retrain
attribution stability retraining
explanation consistency model update
SHAP stability forecasting
interpretation consistency AIOps
explanation drift
feature importance stability time series
workload forecasting explainab

Scopus, CSV export with abstracts:
TITLE-ABS-KEY ( ( explanation* OR attribution* OR interpretation* OR "feature importance" OR shap OR shapley ) W/3 ( stabilit* OR consisten* OR robust* OR drift OR agreement ) AND ( retrain* OR "model update*" OR "rolling window" OR "expanding window" OR "concept drift" OR "model version*" ) AND ( forecast* OR "time series" OR aiops OR workload OR cloud ) ) AND PUBYEAR > 2018

Screening:

Records are screened on title and abstract, then full text for candidates. Counts are reported PRISMA-style: identified, deduplicated, screened, assessed, included.
Stop rule: if screening finds a study that tests explanation stability under retraining with a noise floor on cloud or IT-operations data, the freeze does not happen. The finding is reported to the author first.
9.4 Anticipated objections

"Null result, low impact."

Equivalence is a positive claim with a margin fixed in advance.
The positive control shows the instrument detects a 0.10 shift.
S1-raw gives the raw magnitudes practitioners see when monitoring attribution drift.
S4 and S4d show where explanation risk lies.

"Hypotheses from stopped pilots."

Both pilots are fully disclosed.
The confirmatory data are untouched.
All rules are fixed before any confirmatory run.
10. Compute plan and run order

Machine and storage:

MacBook Air M3: fanless, MPS backend.
Project data, venv and caches live on the external SSD (/Volumes/SAMSUNG).
At least 20 GB of internal free space is required before any long run.
Long runs use AC power and caffeinate.

Runs per model on Bitbrains:

R1: 22.
R0 extra seeds: 9 (stochastic models only).
R0p: 15.
R0b: 15.
R0v: 15.
That is 76 runs for a stochastic model and 67 for a deterministic one.

Shapley passes: the primary probes for every run, and the hold-out probes for R1, R0 and R0p.

Azure: about 60 runs per stochastic model.

Estimates. These are scaled from the pilot-2 timings (50 VMs, 200 probes) by 279/50 ≈ 5.6. Linear scaling is an assumption, and fanless throttling may add 20–50%.

PatchTST on Bitbrains: fitting about 76 × 3.2 min × 5.6 ≈ 23 h, and Shapley about 12 h, so about 35 h in total.
N-BEATS-interpretable, iTransformer and TFT: assumed 1–2× PatchTST each.
Lasso, L1-quantile, DLinear and LightGBM together: under 1 day. EBM is timed in Phase 0.
Projected totals:
Phase 0: about 1.5–2.5 days.
Bitbrains: 5.5–8 days.
Azure: about 1 day.
Lenient sensitivity: about 1.5 days.
Overall: about 10–13 machine-days.

Fallback (pre-declared). If the Phase 0 projection exceeds 14 machine-days, apply the following in order until it does not:

drop hold-out-probe Shapley for the floor runs (R0, R0p);
stride deep-model training origins to every 2 h, in every regime.

Each step is logged as a dated amendment before any confirmatory run. The v3.1 Shapley fallback (K = 8, then 2 probes per VM) applies only if the projected Shapley time alone exceeds 10 days.

Run order:

Phase 0 (development VMs only; may start immediately):

LightGBM tuning diagnosis (§5.3), reported.
Tuning of all models, defaults included, and selection of L*.
Chronos-2 fine-tuning timing and Shapley timing, then the rung-6 decision.
Sustained grouped-Shapley timing: at least 60 minutes of continuous computation per deep model.
Positive control (§7.7).
Recomputed compute plan, with any fallback logged as an amendment.

Freeze. The freeze requires all of the following:

(a) Phase 0 complete;
(b) the systematic-search screening complete and reported (§9.3), with no stop-rule hit;
(c) the freeze commit, containing DESIGN_v4.1.md, the code, tuning_selected, the search spaces and the cohort, probe and background hashes;
(d) the OSF registration (§11) referencing that commit hash.

Phase 1 (Bitbrains confirmatory):

First rung 0, Lasso, L1-quantile, LightGBM, DLinear and EBM.
Then PatchTST, iTransformer, N-BEATS-interpretable and TFT, plus Chronos-2 fine-tuned if kept.
Each run writes one atomic output file, and runs can be resumed.
No analysis is run before all Phase 1 runs are complete.

Phase 2: Azure ladder.

Phase 3: lenient-cleaning sensitivity.

Phase 4: a single analysis pass, reproduced byte for byte in a fresh shell, followed by the results commit.

11. OSF registration
Template: OSF Preregistration, for secondary data analysis.
Visibility: embargoed until manuscript submission and made public at submission. Reviewers may receive a view-only link.

Contents:

Title, contributors and description: §1.
Hypotheses: P1, P2, S1-raw, S2-p, S3a, S3b, S4 and S4d, with their margins and classes (§8).
Study type: observational, using existing public traces.
Data status: "Registration prior to analysis of the data".
Confirmatory VMs were accessed only for cleaning and eligibility profiling. No model was fitted or attributed on them.
Both pilots, on development VMs, are disclosed (docs/pilot_history.md).
Sampling plan: the cohort rules, hash rules and sizes (Bitbrains 279; Azure 500 in 304 subscriptions), probes and background (§3, §6).
Variables: the target, inputs, groups, TV, E, floors, raw change, p95 MAE and AOPC (§4, §7).
Analysis plan:
the regimes;
the floor and E definitions;
the bootstrap, p-values, Holm families, and TOST and intersection–union rules;
the robustness labels and replication rule (§6–§8).
Inference criteria: α = 0.05, Holm within families; margins of 0.10 TV and 2% relative p95 MAE; the floor-usability bound of 0.25 TV.
Data exclusion and missing data: §3.1 and §4.2.
Exploratory analyses: §8.6.
Other:
the rung-6 rule;
the compute fallbacks;
the tuning look-ahead disclosure;
the positive-control coverage map;
the AI-use statement (AI assistance in designing this study is logged in AI_USE_LOG.md);
the systematic search strings (§9.3) and the screening result, filled in at the freeze;
deviations after the freeze are reported in a dedicated section of the paper.

Attachments:

DESIGN_v4.1.md;
the freeze commit hash and repository URL;
SHA-256 of the tuning_selected file, the cohort files, and the probe and background files;
docs/pilot_history.md;
the AI_USE_LOG excerpt.
12. Scope and future work

In scope: everything in §3–§11.

Out of scope, as future work and not pre-registered:

daily, error-triggered and drift-triggered retraining regimes;
the simulatability and faithfulness slope hypotheses (former H4a/H4b);
LLM-stand-in simulatability;
X1: memory-p95 accuracy;
X2: daily refits for rungs 1–3;
X3: conditional-baseline Shapley (collinearity robustness);
X4: the full ladder on Azure;
X5: native attributions;
X6: heterogeneity by VM-variability tercile.
13. Overlap boundaries
EAAI manuscript (multi-resource step-ahead forecasting):
This study shares Bitbrains and its cleaning rule, which is cited.
It makes no multi-resource or step-ahead claim.
"Persistence is hard to beat" is claimed only for 24 h profile fields, under equal-budget tuning across this ladder.
DynAPM (drift-aware profile maintenance):
This study makes no claim about a retraining policy, trigger, gate or lifecycle outcome.
The corpora are disjoint, and no DynAPM code is reused.
DynAPM is cited for profile-field definitions.
M1 rebuild (Alibaba 2018 reconciliation): no shared data and no content on explanations or retraining.
Profile model paper (NFV-SDN 2025): cited for the profile model.
Manuscript history: no earlier submission outcome or venue of any manuscript is mentioned.
14. Deviations and amendments
Any change after this document is committed is a dated amendment (AMD-n) in DECISIONS.md, approved by the author.
Before the freeze, amendments are logged before they take effect.
After the freeze, every deviation is reported in the paper's deviations section, with its reason and its effect on any outcome class.
