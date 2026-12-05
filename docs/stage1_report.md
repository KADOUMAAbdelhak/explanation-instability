# Stage 1 — pre-freeze checks (DESIGN.md §14): findings

Date: 2026-12-03. Status: Stage 1 gate approved 2026-12-05. AMD-3 applied; Bitbrains cohorts final, awaiting the user's approval. Memorisation probe run on both corpora. §14.9 in Stage 2. Scripts in `scripts/stage1/`; outputs in `data/interim/` (SSD).
No model fitting, attribution or result inspection on any Bitbrains VM. Chronos-2 and neuralforecast checks used synthetic series only.

## §14.1 Bitbrains Rnd duration, VMs, gaps, invalid rows
Scripts: `profile_bitbrains.py`, `bitbrains_gaps.py`, `assign_bitbrains_cohorts.py`, `bitbrains_invalid_detail.py`.

- 500 VMs, 12,496,728 rows. Same 500 VM IDs in each monthly folder.
- Span: 2013-06-30 22:03:24 UTC → 2013-09-29 21:59:50 UTC = **1 Jul 00:03 – 29 Sep 23:59 Europe/Amsterdam (CEST)**, 91 local days. The design says "Aug–Sep 2013"; the trace is **July–September**.
- Files are aligned to local midnight; timestamps are Unix seconds (header says ms).
- Cohort-wide outages (<50% of VMs reporting): 16 Jul 15:00 – 17 Jul 20:00 local (30 h, min 7%); **31 Jul and 31 Aug missing entirely** (each monthly file stops at day 30); 30 Sep absent (trace ends).
- Median sampling interval 300 s. Every VM has gaps > 450 s (12,237 gaps total), mostly the shared outages above.
- VM presence: 425 start on day 1; 480 report on the last day; 405 both. Of those, 403 have ≥ 95% of the 26,208 five-minute slots observed (coverage max 97.5% because of shared outages).
- Duplicates: 168,359 duplicated timestamps in 49 VMs, all within one monthly file; 167,391 groups are exact duplicate rows, 109 conflict.
- Candidate invalid rows (counted only; the authoritative rule is the EAAI rule, see AMD-P3):
  - CPU% > 100: 221,529 rows, 85 VMs; median 103.4%, p99 105.4%, max 182.1%. CPU% = 100·MHz/capacity exactly in all rows.
  - Zero CPU or memory capacity: 535,550 rows, 95 VMs; 448,458 of them are all-zero (no usage either).
  - Memory usage > provisioned: 50,860 rows, 128 VMs.
  - No NaN, no negative values.
- Static attributes are not static: core count changes in 99 VMs, memory capacity in 340 VMs.
- Eligibility count depends on cleaning: 403 (raw), 359 (zero-capacity rows treated as missing), 340 (all candidate invalid rows treated as missing).
- R1 versions (with AMD-P1): hold-out = last 7 full days (23–29 Sep, days 85–91); weekly refits at end of days 14, 21, …, 84 → **11 versions** (design: "about 10").

### Final Bitbrains eligibility and cohorts (AMD-2, AMD-3) — 2026-12-05
Script `scripts/stage1/finalize_bitbrains_cohorts.py` (15 s); outputs `cohorts/bitbrains_cohorts.json`, `results/summary/stage1/bitbrains_eligibility.json`, `results/summary/stage1/bitbrains_cpu_gt100_eligible.csv`, `data/interim/bitbrains/eligibility_final.parquet`.

| Exclusion (sequential) | Primary (EAAI) | Lenient |
|---|---|---|
| Start | 500 | 500 |
| Duplicate timestamps | −49 | −49 |
| Not present day 1 → day 91 | −91 | −93 |
| Coverage < 95% valid CPU slots | −21 | −2 |
| Median interval ≠ 300 ± 1 s | −0 | −0 |
| Constant CPU, days 1–7 | −10 | −9 |
| **Eligible** | **329** | 347 |

- Cohorts (primary): **50 development, 279 confirmatory** (≥ 200, so no stop). 42 of the 50 development VMs were already in the provisional development cohort. No model has been fitted on any Bitbrains VM before this, so the change affects nothing.
- Lenient vs primary: 328 eligible under both; 1 primary-only (VM 162: under the lenient rule, dropping its zero-capacity rows moves its first valid reading after 01:00 on day 1); 19 lenient-only (all fail coverage under the primary rule). 278 of 279 confirmatory VMs are lenient-eligible → AMD-P17.
- Interval check: computed on cleaned rows. Raw and cleaned medians disagree for 9 VMs, all already excluded for duplicates.
- **CPU > 100 rows removed from eligible VMs: 532 rows in 25 VMs** (2 development, 23 confirmatory). Among those 25: share of the 26,208 slots median 0.019% (max 0.92%). Share of the VM's top-5% CPU values that are > 100: median 0.4%, 90th pct 2.5%, max 18.7% (one VM). Per-VM list in the CSV. Most of the 221,529 over-100 rows profiled in Stage 1 sit in VMs excluded for other reasons.

## §14.2 Bitbrains citation
Shen, van Beek, Iosup, CCGrid 2015, doi:10.1109/CCGrid.2015.60, plus the Grid Workloads Archive reference: Iosup et al., FGCS 24(7):672–686, 2008, doi:10.1016/j.future.2008.02.003 (both Crossref-verified). See docs/data_sources.md.

## §14.3–14.5 Azure V2
Scripts: `download_azure.sh`, `azure_eligibility.py` (count / merge / extract), `azure_pipeline.sh`. Outputs: `data/interim/azure/eligibility_summary.json`, `slot_counts.parquet`; `cohorts/azure_cohorts.json`.

- Download: 206/206 files, 167.01 GB (156 GiB on disk), each size-checked against the published size, SHA-256 in `data/MANIFEST.tsv`, read-only. Finished 2026-12-03 20:30 UTC. Licence CC BY 4.0; citation Resource Central, SOSP 2017 (verified).
- Timestamp reference: seconds from trace start. Readings span 0 … 2,591,400 s (slot 0 … 8,638); vmcreated min 0; vmdeleted max 2,591,400. **No absolute date or time zone anywhere** in the files or documentation → AMD-P12.
- vmtable: 2,695,548 VMs. Lifetime candidates (vmcreated = 0, vmdeleted = 2,591,400): 179,241.
- Coverage of candidates (distinct 5-min slots / 8,640): min 13.9%, 5th pct 99.55%, median 99.93%, max 99.99% (the last slot, 8,639, has no readings in the trace, so 100% is unreachable).
- **Eligible (≥ 95%): 178,163 VMs** (1,078 candidates fail coverage). Selection used timestamps and VM IDs only, no CPU values.
- Cohorts (identity hash `int(sha256("azure:"+vmid))`, ascending): 20 development, next 500 confirmatory. Readings of these 520 VMs extracted to `data/processed/azure/readings/` (136 MB): 8,409–8,639 rows per VM, no duplicate timestamps.
- Bucket definitions: not published (files named in schema.csv are absent); only labels exist: cores {2, 4, 8, 24, >24}, memory GB {2, 4, 8, 32, 64, >64} → AMD-P13.
- Eligible pool metadata: category Delay-insensitive 119,701 / Interactive 58,462 (no Unknown); cores 2: 137,553, 4: 32,093, 8: 7,207, 24: 1,085, >24: 225; memory 2: 79,812, 4: 40,288, 8: 35,955, 32: 20,647, 64: 1,236, >64: 225; 4,837 subscriptions.
- Development cohort metadata: 12 Delay-insensitive / 8 Interactive; cores 2: 18, 4: 1, 8: 1; 20 distinct subscriptions.
- Confirmatory cohort (metadata only, no readings inspected): 304 subscriptions, 304 deployments, up to 9 VMs per subscription → AMD-P14.

## §14.6 Chronos-2 pretraining data
- Verified from the paper PDF (arXiv 2510.15821), Table 6 "Real univariate datasets used for pretraining Chronos-2": contains **Alibaba Cluster Trace (2018), Azure VM Traces (2017), Borg Cluster Data (2011)** (Cloud Ops, 5 min/1 h, 100,000 series each, via Woo et al. 2023). **No Bitbrains entry.**
- §5.1 of the paper: no overlap with GIFT-Eval test portions; "partial overlap with the training portions of some GIFT-Eval datasets". GIFT-Eval uses Bitbrains (Rnd, fastStorage) as evaluation datasets.
- Azure VM Traces 2017 = Azure Public Dataset V1, not V2 (2019) used here, but same provider and trace pipeline. Memorisation probe: see below.
- Package: chronos-forecasting 2.3.2; model amazon/chronos-2 (119,477,664 params, Apache-2.0). Loads and predicts on MPS; `Chronos2Pipeline.fit` (full or LoRA fine-tuning) ran 5 steps on MPS (smoke test, synthetic data).

### Memorisation probe (AMD-10), Azure development VMs — run 2026-12-05
Script `scripts/stage1/memorisation_probe.py azure`; outputs `results/summary/stage1/memorisation_azure.json`, `…_probes.csv` (per-probe predictions), `…_probe_replacements.csv`; log `data/logs/memorisation_azure.log`. Implementation details: IMP-12.
- 20 VMs, 80 probes (4 per VM, all with zero imputed input hours; 3 VMs needed replacement days, 10 skipped (day, hour) pairs logged).
- Control L* = L1-penalised linear (α = 1.0; validation p95 MAE 3.32 vs 15.89 for L1-quantile), 7,200 training origins from days 15–29.
- p95 MAE (CPU pp), original → perturbed: Chronos-2 zero-shot 3.682 → 3.688; L* 3.603 → 3.602; L1-quantile 8.838 → 8.836.
- Relative degradation D: Chronos-2 +0.15%, L* −0.03%. Difference 0.18 pp; 95% CI −1.02 to 1.29 (subscription bootstrap, primary, 20 clusters); −1.06 to 1.42 (VM bootstrap).
- **Not flagged** (threshold 10 pp). Chronos-2 is not reported separately as an upper bound on Azure.
- Caveat: N(0, 0.05·sd) is a small perturbation; neither model's error moved by more than 0.2%. The probe rules out memorisation that this perturbation would expose, nothing stronger.

### Memorisation probe (AMD-10), Bitbrains development VMs — run 2026-12-05
Same script (`… bitbrains`); outputs `results/summary/stage1/memorisation_bitbrains*.{json,csv}`; log `data/logs/memorisation_bitbrains.log`. AMD-3 cleaning, local calendar, static buckets by AMD-6/13.
- 50 VMs, 200 probes, no replacements needed. L* = Lasso (α = 1.0; validation p95 MAE 2.22 vs 6.59 for L1-quantile), 13,612 training origins (horizons in days 15–84, every 4th hour).
- p95 MAE original → perturbed: Chronos-2 zero-shot 4.382 → 3.988; L* 2.877 → 2.871.
- D: Chronos-2 −8.99%, L* −0.22%. Difference −8.76 pp; 95% CI −28.4 to −1.9 (VM bootstrap, 50 clusters). **Not flagged**: memorisation would make the perturbed error larger; here it is smaller.
- The negative value comes from 3 probes (VMs 410, 411, 186) whose 168 h context contains sharp spikes (e.g. hourly p95 at 3–4% with excursions to 91%). There the zero-shot forecast moves by up to 42 pp under the 5%-sd noise (VM 410: 50.7 → 8.8 against a realised 4.1); the top 5 probes account for 71 of the 79 pp of summed error reduction. Typical sensitivity is small: median |Δprediction| 0.017 pp for Chronos-2 vs 0.003 pp for L*; 3/200 Chronos-2 probes change by > 5 pp, 0/200 for L*. On Azure: 0/80 for both.
- Implication (not a design change): the zero-shot anchor's point summary s is unstable on spiky contexts. This matters for its use as the input-only reference in the drift analysis (§7 rolling probes) and is worth noting in the pilot.

## §14.7 Local ~8B LLMs (Hugging Face metadata, 2026-12-03)
| Model | Licence | Created |
|---|---|---|
| Qwen/Qwen3.5-9B | Apache-2.0 | 2026-02-27 |
| ibm-granite/granite-4.2-8b | Apache-2.0 | 2026-08-07 |
| mistralai/Ministral-3-8B-Instruct-2512 | Apache-2.0 | 2025-10-31 |
| allenai/Olmo-3-7B-Instruct | Apache-2.0 | 2025-11-19 |
| meta-llama/Llama-3.1-8B-Instruct | Llama 3.1 Community | 2024-07-18 |
| google/gemma-4-E4B-it | Apache-2.0 | 2026-03-02 (≈8B total, 4.5B effective) |
Recommendation: Qwen3.5-9B and Granite 4.2 8B (two families, permissive, newest). Runtime (mlx-lm vs llama.cpp) chosen in Stage 3; 4-bit downloads are ~5–7 GB each (ask first if > 5 GB).

## §14.8 Libraries and MPS
Locked (uv.lock): torch 2.15.0, lightgbm 4.7.0, interpret 0.7.8, shap 0.54.1, captum 0.9.0, river 0.27.0, chronos-forecasting 2.3.2, transformers 5.25.1, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1.
neuralforecast 3.4.0 (Lightning 2.6.6), tested in a throwaway env: DLinear, PatchTST, N-BEATS (trend+seasonality stacks), TFT and iTransformer each trained 3 steps and predicted on mps:0 with CPU fallback disabled. Not added to the lock pending AMD-P5.

## §14.9 Pilot timings
Stage 2.
