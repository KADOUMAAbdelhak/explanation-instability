"""SUPERSEDED by finalize_bitbrains_cohorts.py (AMD-2/AMD-3). Stage 1 provisional eligibility and cohorts (raw rule). Uses only timestamps/validity flags, no targets."""
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
from ei.data.bitbrains import read_vm, vm_ids, window_bounds, to_grid, SLOT_S
from ei.data.cohorts import assign
root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
s, e = window_bounds()
rows = []
for v in vm_ids(root):
    df = read_vm(root, v)
    bad_cap = (df.cpu_cap_mhz <= 0) | (df.mem_cap_kb <= 0)
    bad_any = bad_cap | (df.cpu_pct > 100) | (df.mem_kb > df.mem_cap_kb)
    cov = {}
    for name, mask in (("raw", None), ("drop_zero_cap", bad_cap), ("drop_all_candidates", bad_any)):
        d = df if mask is None else df[~mask]
        _, c = to_grid(d, s, e, ["cpu_pct"]) if len(d) else (None, {"observed_slots": 0, "n_slots": (e - s)//SLOT_S})
        cov[name] = c["observed_slots"] / c["n_slots"]
    rows.append({"vm_id": v, "first_ts": int(df.ts.min()), "last_ts": int(df.ts.max()), **{f"cov_{k}": x for k, x in cov.items()}})
p = pd.DataFrame(rows)
present = (p.first_ts < s + 3600) & (p.last_ts >= e - 3600)
for k in ("raw", "drop_zero_cap", "drop_all_candidates"):
    print(f"eligible ({k}): {(present & (p[f'cov_{k}'] >= .95)).sum()}")
print("coverage(raw) among present:", p.loc[present, "cov_raw"].describe().round(4).to_dict())
elig = p.loc[present & (p.cov_raw >= .95), "vm_id"].tolist()
c = assign("bitbrains", elig, 50, None)
out = {"corpus": "bitbrains", "status": "PROVISIONAL (eligibility rule and cleaning rule pending approval)",
       "rule": "rank eligible VMs by int(sha256('bitbrains:'+vm_id)); lowest 50 = development; rest = confirmatory",
       "eligibility": "first reading < day1 01:00 local, last reading >= day91 23:00 local (Europe/Amsterdam), >=95% of 26,208 5-min slots observed (raw, before invalid-row removal)",
       "n_total": len(p), "n_eligible": len(elig), **{k: sorted(v, key=int) for k, v in c.items()}}
Path("cohorts/bitbrains_cohorts.json").write_text(json.dumps(out, indent=1))
p.to_parquet(Path(os.environ["EI_DATA"]) / "interim/bitbrains/eligibility.parquet")
print({k: len(v) for k, v in c.items()}, "dev ids:", out["development"][:10], "...")
