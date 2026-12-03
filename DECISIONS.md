# DECISIONS.md — dated decisions and amendments

Format: date · ID · decision · reason · approved by.
Design amendments (changes to design/DESIGN.md content) are labelled AMD-n and require the user's explicit approval. Implementation decisions that do not change the design are labelled IMP-n.

## Design baseline
- 2026-12-03 · BASE · design/DESIGN.md = v3.1 freeze candidate, committed unchanged. SHA-256 `df01e8d83232bdf66d15079fce1cf770c89e561f5ad6e2e62720cf47f0f24aae` (identical to the user-supplied ~/Downloads/DESIGN.md). Not yet frozen; the freeze hash is recorded in Stage 3.

## Implementation decisions
- 2026-12-03 · IMP-1 · Repository root = project folder (/Volumes/SAMSUNG/explanation-instability). Large dirs (data/, artifacts/, .venv/, .python/, .cache/) live inside it but are gitignored and blocked by a pre-commit hook. Reason: one root for Claude Code sessions and CLAUDE.md; relative paths stay simple; the hook guards against accidental data commits. · approved by user 2026-12-03 (Stage 0 gate)
- 2026-12-03 · IMP-2 · Python 3.12.16, uv-managed, installed on the SSD (.python/); venv .venv/; dependencies locked in uv.lock and exported to requirements.lock.txt. Reason: reproducible exact pins; 3.12 is supported by every library in the stack. · approved by user 2026-12-03 (Stage 0 gate)
- 2026-12-03 · IMP-3 · Forecasting framework, Chronos-2 package and local LLM runtime are not installed yet; they are chosen in Stage 1 under DESIGN.md §14 item 8 (pinned versions and MPS support). · pending
- 2026-12-03 · IMP-4 · Licences: MIT for code (LICENSE); CC BY 4.0 for documentation, design/pre-registration files, figures and tables (LICENSE-CC-BY-4.0.txt, official legal code text fetched from creativecommons.org/licenses/by/4.0/legalcode.txt on 2026-12-03). Datasets excluded. · approved by user 2026-12-03
- 2026-12-03 · GATE-0 · Stage 0 approved by user.
- 2026-12-03 · IMP-5 · Bitbrains source: https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip (original gwa.ewi.tudelft.nl host no longer resolves). SHA-256 in docs/data_sources.md. Only Rnd downloaded (fastStorage not used by the design).
- 2026-12-03 · IMP-6 · Cohort hash: int(SHA-256("<corpus>:<vm_id>")), ascending, among eligible VMs. Tested (tests/test_data.py). Bitbrains assignment in cohorts/bitbrains_cohorts.json is PROVISIONAL until AMD-P2/P3 are decided. Azure assignment (178,163 eligible; 20 dev / 500 conf) in cohorts/azure_cohorts.json, PROVISIONAL until the Stage 1 gate.
- 2026-12-03 · IMP-7 · 5-minute grid: nearest-slot assignment, exact duplicates dropped, conflicting duplicates keep first, no interpolation (so any interval > 450 s leaves empty slots). Tested.
- 2026-12-03 · IMP-8 · Azure lifetime eligibility: "created at or before trace start" = vmcreated = 0; "not deleted before trace end" = vmdeleted = max(vmdeleted) = 2,591,400 s (end-of-trace marker shared by 224,509 VMs). 179,241 candidates.
- 2026-12-03 · IMP-9 · Azure download with 8 parallel resumable streams; total throughput ~10 MB/s (connection-limited), ETA ~4.5 h.

## Amendments
Proposed in Stage 1 (2026-12-03), awaiting decision. None applied.

- AMD-P1 · Bitbrains span is 1 Jul – 29 Sep 2013 local (91 days), not Aug–Sep. Use all of it: day 1 = 1 Jul; hold-out = days 85–91 (23–29 Sep); R1 refits at end of days 14, 21, …, 84 = 11 versions (first refit at day 14, as for Azure). Floor versions: 1st, 6th, 11th.
- AMD-P2 · Bitbrains eligibility is undefined in §1. Proposal: mirror Azure — present from day 1 to day 91 and ≥ 95% of 5-min slots observed; development = 50 lowest-hash ELIGIBLE VMs. Count: 403 eligible (raw).
- AMD-P3 · Cleaning rule: the EAAI rule text is needed (this project may not read the EAAI manuscript). Options for zero-capacity rows and CPU% > 100 rows depend on it; eligibility becomes 403 / 359 / 340.
- AMD-P4 · Time zone: Bitbrains calendar features, days and probe hours in Europe/Amsterdam local time (data are aligned to local midnight). Azure: reference fixed after download (§14.3).
- AMD-P5 · Target vs sequence models: the target is a scalar (p95 of next 288 five-minute values); DLinear/PatchTST/N-BEATS/TFT/iTransformer/Chronos-2 are sequence forecasters. Proposal: each deep model keeps its backbone with a direct scalar head trained on the target; Chronos-2 fine-tuned on the hourly p95 series, prediction = max of its 24 hourly median forecasts — needs a decision.
- AMD-P6 · Static attributes change within VMs (cores: 99 VMs; memory: 340 VMs). Proposal: per-VM mode over days 1–7, frozen.
- AMD-P7 · Class-target warm-up undefined. Proposal: days 1–7.
- AMD-P8 · Missing inputs undefined. Proposal: an hourly aggregate needs ≥ 6 of 12 slots; origins with > 10% missing input hours excluded; remaining missing hours forward-filled (backward at the window start).
- AMD-P9 · Memory target unit. Proposal: usage as % of provisioned memory.
- AMD-P10 · Memorisation probe definition. Proposal: Chronos-2 zero-shot, 24 h hourly-mean forecasts at the primary probe origins of development VMs; perturbed copy = context with a random circular time-shift within the 168 h window plus N(0, 0.05·sd) noise; scored against the original future; flag if (MAE_perturbed − MAE_original)/MAE_perturbed ≥ 0.10.
- AMD-P12 · Azure has no absolute timestamps. Proposal: calendar on the trace clock — hour = (t mod 86,400)/3,600, weekday = day index mod 7 (day 1 = first 24 h); probe hours 02/08/14/20 on that clock. State as a limitation (true local hour and weekday unknown).
- AMD-P13 · Azure bucket definitions are not published. Proposal: map Bitbrains exact values to the smallest Azure bucket label ≥ the value (cores 2/4/8/24/>24; memory GB 2/4/8/32/64/>64).
- AMD-P11 · Pilot only: background B comes from development VMs, which are also the pilot's evaluated VMs (B is disjoint only in the confirmatory run). Proposal: accept and note it.
- AMD-P14 · Azure VMs within a subscription are not independent. The 500 confirmatory VMs come from 304 subscriptions (max 9 VMs per subscription); §8's VM-cluster bootstrap treats them as independent. Proposal: keep the cohort and the primary VM-cluster bootstrap as designed; add a pre-registered sensitivity analysis that resamples Azure subscriptions (all VMs of a subscription together). Alternative: cap at 1 VM per subscription during hash selection (changes the cohort).
- AMD-P15 · Azure coverage denominator. Readings exist for slots 0–8,638 only (8,639 of 8,640). Implemented: ≥ 95% of 8,640 slots (slightly stricter; difference ≤ 1 slot). Proposal: accept.
