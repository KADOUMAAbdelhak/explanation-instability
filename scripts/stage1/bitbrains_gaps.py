"""§14.1 supplement: cohort-wide gaps (fraction of VMs observed per hour) and duplicate-timestamp origin."""
import os
from pathlib import Path
import numpy as np, pandas as pd
from ei.data.bitbrains import read_vm, vm_ids
root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
ids = vm_ids(root)
t0 = 1372629600  # 2013-06-30 22:00 UTC (floor of global first ts to hour)
H = 92 * 24
obs = np.zeros(H); dup_month = {}; dup_same = 0; dup_conflict = 0
for v in ids:
    df = read_vm(root, v)
    h = np.unique((df.ts.values - t0) // 3600); h = h[(h >= 0) & (h < H)]
    obs[h] += 1
    d = df[df.ts.duplicated(keep=False)]
    if len(d):
        for k, g in d.groupby("ts"):
            key = tuple(sorted(g.src_month)); dup_month[key] = dup_month.get(key, 0) + 1
            same = g.drop(columns="src_month").drop_duplicates()
            dup_same += len(same) == 1; dup_conflict += len(same) > 1
frac = obs / len(ids)
s = pd.Series(frac, index=pd.to_datetime(t0 + np.arange(H) * 3600, unit="s", utc=True))
low = s[s < 0.5]
print("hours with <50% of VMs observed:", len(low))
if len(low):
    runs = (low.index.to_series().diff() != pd.Timedelta("1h")).cumsum()
    for _, r in low.groupby(runs): print("  ", r.index[0], "->", r.index[-1], f"({len(r)} h, min frac {r.min():.2f})")
print("daily mean fraction observed (first/last days):"); dm = s.resample("D").mean(); print(dm.head(3).round(3).to_string()); print(dm.tail(3).round(3).to_string())
print("duplicate-ts groups by source months:", dup_month)
print("dup groups identical rows:", dup_same, " conflicting rows:", dup_conflict)
