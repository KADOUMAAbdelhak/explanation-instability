# Data sources

Machine-readable manifest (path, URL, UTC download time, bytes, SHA-256): `data/MANIFEST.tsv` (on SSD, not committed). Mirrored here.

## Bitbrains GWA-T-12, Rnd subset

| File | URL | Downloaded (UTC) | Bytes | SHA-256 |
|---|---|---|---|---|
| gwa_t_12_rnd.zip | https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip | 2026-12-03T16:07:07Z | 163,099,172 | d3d9ddebb689c0b5463f2e4cfd8956e84bdcdf138b4476320855393e2b229a06 |

- The original archive host (gwa.ewi.tudelft.nl) no longer resolves (DNS failure, checked 2026-12-03). The file was taken from the AtLarge Research group's server (the TU Delft group that maintains the Grid Workloads Archive). Size matches the 156 MB listed by the archive.
- Contents: `rnd/2013-{7,8,9}/<vm>.csv`, 500 VMs × 3 months = 1,500 CSVs (1.47 GB extracted), extracted read-only to `data/raw/bitbrains/extracted/`.
- Header says `Timestamp [ms]`, values are Unix seconds.
- Citation (verified via Crossref): S. Shen, V. van Beek, A. Iosup, "Statistical Characterization of Business-Critical Workloads Hosted in Cloud Datacenters", 15th IEEE/ACM CCGrid 2015, pp. 465–474, doi:10.1109/CCGrid.2015.60. Plus, as the TU Delft trace-archives page asks (per the user, 2026-12-05), the archive reference: A. Iosup, H. Li, M. Jan, S. Anoep, C. Dumitrescu, L. Wolters, D.H.J. Epema, "The Grid Workloads Archive", Future Generation Computer Systems 24(7):672–686, 2008, doi:10.1016/j.future.2008.02.003 (Crossref-verified 2026-12-05: title, all 7 authors, journal, volume, issue, pages, year match). Cite both.

### Cleaning (AMD-3) — citation wording for the paper
"Following the cleaning rule of [EAAI manuscript], restricted to the resources modelled here, physically invalid rows (CPU usage outside [0, 100]% or non-finite/negative memory usage) are removed without repair, and VMs with duplicate timestamps are excluded."
Rule source: the EAAI implementation (TimeTrack-Forecasting-Framework, branch paper/fgcs-validation, head 4fd09a6b11bb, `independent_validation/05_bitbrains_factorial/src/cleaning.py`, `validity_reasons()` and `clean_and_segment()`, last changed b162b8907f5f), as stated by the user; not read by this project. Disk-write and network conditions not applied; EAAI segment logic not adopted (DECISIONS.md AMD-3).

## Azure Public Dataset V2 (VM traces, 2019) — downloaded 2026-12-03 (16:3x–20:30 UTC), 206/206 files, sizes match, SHA-256 per file in data/MANIFEST.tsv

- Link list: https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetLinksV2.txt (206 files, GitHub release `dataset-v2`).
- Sizes from HTTP HEAD (2026-12-03): total 167.01 GB (155.54 GiB); 195 CPU-reading files `trace_data_vm_cpu_readings_vm_cpu_readings-file-{1..195}-of-195.csv.gz` = 166.57 GB (238 MB–858 MB each); `trace_data_vmtable_vmtable.csv.gz` 437.6 MB; remaining 10 files ≈ 3 MB.
- Licence: CC BY 4.0 (repository LICENSE is the CC BY 4.0 legal code).
- Citation required by the repository README: E. Cortez, A. Bonde, A. Muzio, M. Russinovich, M. Fontoura, R. Bianchini, "Resource Central: Understanding and Predicting Workloads for Improved Resource Management in Large Cloud Platforms", SOSP 2017, pp. 153–167, doi:10.1145/3132747.3132772 (verified via Crossref).

### Azure facts checked so far (§14.3)
- SHA-256 per file is appended to data/MANIFEST.tsv as each file completes (script: scripts/stage1/download_azure.sh; file list with expected sizes: docs/azure_v2_files.tsv).
- vmtable: 2,695,548 VMs (unique IDs). Columns per schema.csv. Timestamps are seconds from trace start (0); **no absolute date or time zone is given** in the documentation, schema or analysis notebook.
- End-of-trace marker: max(vmdeleted) = 2,591,400 s, shared by 224,509 VMs (VMs still running at trace end). No VM has vmdeleted ≥ 2,591,700.
- Lifetime candidates (vmcreated = 0 and vmdeleted = 2,591,400): 179,241. Readings span 0–2,591,400 s. Eligible (≥ 95% of 8,640 slots): 178,163.
- CPU readings: files `vm_cpu_readings-file-*-of-195` with timestamp, vm id, min, max, avg CPU (5-min).
- Buckets in vmtable: cores {2, 4, 8, 24, >24}; memory GB {2, 4, 8, 32, 64, >64}. The `azure2019_data_cores.txt` / `_memory.txt` files give only the % share per bucket; the bucket-definition files named in schema.csv (vm_virtual_core_bucket_definition.csv, vm_memory_bucket_definition.csv) are **not in the published file list**.
