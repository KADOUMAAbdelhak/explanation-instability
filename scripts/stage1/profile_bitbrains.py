"""§14.1: Bitbrains Rnd duration, VM count, gap and invalid-row profile. Aggregate + per-VM timing only."""
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
from ei.data.bitbrains import read_vm, vm_ids, profile_vm

root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
out = Path(os.environ["EI_DATA"]) / "interim/bitbrains"; out.mkdir(parents=True, exist_ok=True)
ids = vm_ids(root)
firsts, lasts, frames = [], [], {}
for v in ids:
    df = read_vm(root, v); frames[v] = df
    firsts.append(df.ts.iloc[0]); lasts.append(df.ts.iloc[-1])
t0 = int(np.min(firsts)); t1 = int(np.max(lasts))
rows = [{"vm_id": v, **profile_vm(frames[v], t0, t1)} for v in ids]
prof = pd.DataFrame(rows); prof.to_parquet(out / "profile.parquet")
f = lambda s: pd.Timestamp(s, unit="s", tz="UTC").isoformat()
summ = {
  "n_vms": len(ids), "global_first": f(t0), "global_last": f(t1),
  "span_days": (t1 - t0) / 86400,
  "first_ts_quantiles": {q: f(prof.first_ts.quantile(q)) for q in (0, .5, 1)},
  "last_ts_quantiles": {q: f(prof.last_ts.quantile(q)) for q in (0, .5, 1)},
  "rows_total": int(prof.n_rows.sum()),
  "dt_median_quantiles": prof.dt_median.quantile([0, .5, 1]).to_dict(),
  "slot_coverage_quantiles": prof.slot_coverage.quantile([0, .05, .25, .5, 1]).to_dict(),
  "vms_coverage_ge_95": int((prof.slot_coverage >= .95).sum()),
  "vms_with_gap_gt_450": int((prof.n_gaps_gt_450 > 0).sum()),
  "gaps_gt_450_total": int(prof.n_gaps_gt_450.sum()),
  "max_gap_days_quantiles": (prof.max_gap_s / 86400).quantile([.5, .9, 1]).to_dict(),
  "vms_cores_change": int((prof.cpu_cores_nunique > 1).sum()),
  "vms_memcap_change": int((prof.mem_cap_nunique > 1).sum()),
  "invalid_rows_total": {c: int(prof[c].sum()) for c in prof if c.startswith("inv_")},
  "invalid_vms": {c: int((prof[c] > 0).sum()) for c in prof if c.startswith("inv_")},
}
print(json.dumps(summ, indent=1, default=str))
(out / "profile_summary.json").write_text(json.dumps(summ, indent=1, default=str))
