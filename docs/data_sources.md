# Data sources

Machine-readable manifest (path, URL, UTC download time, bytes, SHA-256): `data/MANIFEST.tsv` (on SSD, not committed). Mirrored here.

## Bitbrains GWA-T-12, Rnd subset

| File | URL | Downloaded (UTC) | Bytes | SHA-256 |
|---|---|---|---|---|
| gwa_t_12_rnd.zip | https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip | 2026-12-03T16:07:07Z | 163,099,172 | d3d9ddebb689c0b5463f2e4cfd8956e84bdcdf138b4476320855393e2b229a06 |

- The original archive host (gwa.ewi.tudelft.nl) no longer resolves (DNS failure, checked 2026-12-03). The file was taken from the AtLarge Research group's server (the TU Delft group that maintains the Grid Workloads Archive). Size matches the 156 MB listed by the archive.
- Contents: `rnd/2013-{7,8,9}/<vm>.csv`, 500 VMs × 3 months = 1,500 CSVs (1.47 GB extracted), extracted read-only to `data/raw/bitbrains/extracted/`.
- Header says `Timestamp [ms]`, values are Unix seconds.
- Citation (verified via Crossref): S. Shen, V. van Beek, A. Iosup, "Statistical Characterization of Business-Critical Workloads Hosted in Cloud Datacenters", 15th IEEE/ACM CCGrid 2015, pp. 465–474, doi:10.1109/CCGrid.2015.60. Plus an acknowledgement of the Grid Workloads Archive. The archive's exact required wording could not be retrieved (host down; Wayback Machine not reachable from this environment) — to be confirmed.

## Azure Public Dataset V2 (VM traces, 2019) — NOT YET DOWNLOADED

- Link list: https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetLinksV2.txt (206 files, GitHub release `dataset-v2`).
- Sizes from HTTP HEAD (2026-12-03): total 167.01 GB (155.54 GiB); 195 CPU-reading files `trace_data_vm_cpu_readings_vm_cpu_readings-file-{1..195}-of-195.csv.gz` = 166.57 GB (238 MB–858 MB each); `trace_data_vmtable_vmtable.csv.gz` 437.6 MB; remaining 10 files ≈ 3 MB.
- Licence: CC BY 4.0 (repository LICENSE is the CC BY 4.0 legal code).
- Citation required by the repository README: E. Cortez, A. Bonde, A. Muzio, M. Russinovich, M. Fontoura, R. Bianchini, "Resource Central: Understanding and Predicting Workloads for Improved Resource Management in Large Cloud Platforms", SOSP 2017, pp. 153–167, doi:10.1145/3132747.3132772 (verified via Crossref).
