"""§14.1 detail on candidate invalid rows: magnitude of CPU% > 100 and what zero-capacity rows contain. Aggregates only."""
import os
from pathlib import Path
import numpy as np, pandas as pd
from ei.data.bitbrains import read_vm, vm_ids
root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
over, zc, ratio = [], [], []
for v in vm_ids(root):
    df = read_vm(root, v)
    over.append(df.loc[df.cpu_pct > 100, "cpu_pct"].to_numpy())
    z = df[(df.cpu_cap_mhz <= 0) | (df.mem_cap_kb <= 0)]
    if len(z): zc.append(z[["cpu_cap_mhz", "cpu_mhz", "cpu_pct", "mem_cap_kb", "mem_kb"]])
    ok = df[df.cpu_cap_mhz > 0]; ratio.append((ok.cpu_pct - 100 * ok.cpu_mhz / ok.cpu_cap_mhz).abs().to_numpy())
o = np.concatenate(over); print("cpu_pct>100 rows:", len(o), "quantiles:", np.quantile(o, [.5, .9, .99, 1]).round(1))
z = pd.concat(zc); print("zero-cap rows:", len(z)); print(z.describe().loc[["mean", "max"]].round(2).to_string())
print("all-zero rows among zero-cap:", int((z[["cpu_mhz", "cpu_pct", "mem_kb"]].abs().sum(axis=1) == 0).sum()))
r = np.concatenate(ratio); print("|cpu_pct - 100*mhz/cap| quantiles:", np.quantile(r, [.5, .99, 1]).round(4))
