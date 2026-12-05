"""AMD-2 + AMD-3: final Bitbrains eligibility and cohorts; lenient-rule sensitivity eligibility; CPU > 100 report.

Outputs: cohorts/bitbrains_cohorts.json; results/summary/stage1/bitbrains_eligibility.json,
bitbrains_cpu_gt100_eligible.csv; data/interim/bitbrains/eligibility_final.parquet.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.data.bitbrains import (
    EXCLUSION_ORDER,
    eligibility,
    read_vm,
    vm_ids,
    window_bounds,
)
from ei.data.cleaning import EAAI_RULE, LENIENT_RULE
from ei.data.cohorts import assign

D = Path(os.environ["EI_DATA"]); root = D / "raw/bitbrains/extracted"
OUT = Path("results/summary/stage1"); OUT.mkdir(parents=True, exist_ok=True)
s, e = window_bounds(); N_SLOTS = (e - s) // 300
rows, gt = [], []
for v in vm_ids(root):
    raw = read_vm(root, v)
    a, b = eligibility(raw, EAAI_RULE), eligibility(raw, LENIENT_RULE)
    d_raw = np.diff(raw["ts"].drop_duplicates().to_numpy())
    rows.append({"vm_id": v, **{f"eaai_{k}": x for k, x in a.items()}, **{f"len_{k}": x for k, x in b.items()},
                 "dt_median_raw": float(np.median(d_raw))})
    if a["reason"] is None:
        w = raw.loc[(raw.ts >= s) & (raw.ts < e), "cpu_pct"].astype(float)
        w = w[np.isfinite(w) & (w >= 0)]
        k = int(np.ceil(0.05 * len(w)))
        top = np.sort(w.to_numpy())[::-1][:k]
        n = int((w > 100).sum())
        gt.append({"vm_id": v, "n_gt100_removed": n, "share_of_slots": n / N_SLOTS,
                   "share_of_top5pct": float((top > 100).mean()), "max_cpu_pct": float(w.max())})
P = pd.DataFrame(rows); G = pd.DataFrame(gt)
P.to_parquet(D / "interim/bitbrains/eligibility_final.parquet")

summ = {}
for pre in ("eaai", "len"):
    r = P[f"{pre}_reason"]
    summ[pre] = {"n_total": len(P), "eligible": int(r.isna().sum()),
                 "excluded_sequential": {k: int((r == k).sum()) for k in EXCLUSION_ORDER}}
elig = P.loc[P.eaai_reason.isna(), "vm_id"].tolist()
elig_len = P.loc[P.len_reason.isna(), "vm_id"].tolist()
c = assign("bitbrains", elig, 50, None)
summ["cohorts"] = {k: len(v) for k, v in c.items()}
summ["lenient_vs_primary"] = {"both": len(set(elig) & set(elig_len)), "primary_only": len(set(elig) - set(elig_len)),
                              "lenient_only": len(set(elig_len) - set(elig)),
                              "confirmatory_also_lenient_eligible": len(set(c["confirmatory"]) & set(elig_len))}
summ["interval_check_raw_vs_cleaned_disagree"] = int(((P.dt_median_raw - 300).abs().le(1) != (P.eaai_dt_median - 300).abs().le(1)).sum())
summ["cpu_gt100_in_eligible"] = {
    "vms_with_any": int((G.n_gt100_removed > 0).sum()), "rows_total": int(G.n_gt100_removed.sum()),
    "share_of_slots_quantiles_among_affected": G.loc[G.n_gt100_removed > 0, "share_of_slots"].quantile([0, .5, .9, 1]).round(5).to_dict(),
    "share_of_top5pct_quantiles_among_affected": G.loc[G.n_gt100_removed > 0, "share_of_top5pct"].quantile([0, .5, .9, 1]).round(4).to_dict(),
    "by_cohort_vms_with_any": {k: int(G[G.vm_id.isin(v)].n_gt100_removed.gt(0).sum()) for k, v in c.items()}}
print(json.dumps(summ, indent=1))
(OUT / "bitbrains_eligibility.json").write_text(json.dumps(summ, indent=1))
G.sort_values("n_gt100_removed", ascending=False).to_csv(OUT / "bitbrains_cpu_gt100_eligible.csv", index=False)
if len(c["confirmatory"]) < 200:
    raise SystemExit(f"STOP: confirmatory cohort has {len(c['confirmatory'])} < 200 VMs; cohort file NOT written")
Path("cohorts/bitbrains_cohorts.json").write_text(json.dumps({
    "corpus": "bitbrains", "status": "FINAL pending user approval (AMD-2, AMD-3 applied)",
    "rule": "rank eligible VMs by int(sha256('bitbrains:'+vm_id)); lowest 50 = development; rest = confirmatory",
    "cleaning": "AMD-3 primary (EAAI rule restricted to CPU and memory): row invalid if CPU% non-finite, <0 or >100, or memory usage non-finite or <0; removed without repair",
    "eligibility": "no duplicate timestamps; first valid reading < day1 01:00 and last >= day91 23:00 Europe/Amsterdam; >=95% of 26,208 5-min slots with valid CPU; median sampling interval 300 +/- 1 s; CPU non-constant over days 1-7",
    "n_total": len(P), "n_eligible": len(elig), **{k: sorted(v, key=int) for k, v in c.items()}}, indent=1))
print("cohorts written")
