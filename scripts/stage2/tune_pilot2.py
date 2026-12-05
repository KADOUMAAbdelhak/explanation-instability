"""Pilot-2 tuning (design v3.2 §11, AMD-18 (4), IMP-17). Development cohort only; hold-out week never used.

Random search over 20 configurations (fixed RNG); one fit per configuration, seed 0, on origins whose horizon ends by
the end of day 21; score = p95 MAE on origins whose horizon lies in days 22–35. Lowest MAE wins (ties -> lower index).
Resumable: each configuration's result is saved to artifacts/pilot2/tuning/<model>/c<i>.json.

Usage: python scripts/stage2/tune_pilot2.py {lightgbm|dlinear|patchtst|ewma}
Writes results/summary/stage2_pilot2/tuning_<model>.csv and merges the winner into tuning_selected.json.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build

MODEL = sys.argv[1]
A = Path(os.environ["EI_ARTIFACTS"])
T = A / "pilot2" / "tuning" / MODEL; T.mkdir(parents=True, exist_ok=True)
OUT = Path("results/summary/stage2_pilot2"); OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A / "pilot")
meta, X, y = d["meta"], d["X"], d["y"]
tr, va = p2.tuning_rows(meta)
assert meta.day.to_numpy()[va].max() <= 35 and (meta.K.to_numpy()[tr] + 24).max() <= 21 * 24
cfgs = p2.sample_configs(MODEL)
print(f"{MODEL}: {len(cfgs)} configs, train rows {len(tr)}, validation rows {len(va)}", flush=True)
if MODEL == "ewma":
    D7 = p2.daily7(A / "pilot")
    # check: alpha = 0.3 reproduces the pilot-1 EWMA baseline exactly
    ref = d["baselines"]["ewma"].to_numpy()
    assert np.allclose(p2.ewma(D7, 0.3), ref, equal_nan=True)
else:
    from ei.models.pilot_models import make

for i, c in enumerate(cfgs):
    f = T / f"c{i:02d}.json"
    if f.exists():
        continue
    t0 = time.time()
    if MODEL == "ewma":
        q = p2.ewma(D7[va], c["alpha"]); ok = ~np.isnan(q)
        res = {"mae": float(np.mean(np.abs(q[ok] - y[va][ok]))), "n_val": int(ok.sum()), "steps": -1}
    else:
        m = make(MODEL, c).fit(X[tr], y[tr], 0)
        pr = m.predict(X[va])
        res = {"mae": float(np.mean(np.abs(pr - y[va]))), "n_val": int(len(va)), "steps": int(getattr(m, "steps", -1))}
    res.update(config=c, index=i, fit_s=time.time() - t0)
    f.write_text(json.dumps(res))
    print(f"{time.strftime('%H:%M:%S')} {MODEL} c{i:02d}: val MAE {res['mae']:.4f} ({res['fit_s']:.0f}s) {c}", flush=True)

rows = [json.loads((T / f"c{i:02d}.json").read_text()) for i in range(len(cfgs))]
df = pd.DataFrame([{"index": r["index"], "val_p95_mae": r["mae"], "n_val": r["n_val"], "fit_s": r["fit_s"],
                    "steps": r["steps"], **r["config"]} for r in rows])
df.to_csv(OUT / f"tuning_{MODEL}.csv", index=False)
best = df.sort_values(["val_p95_mae", "index"]).iloc[0]
sel_f = OUT / "tuning_selected.json"
sel = json.loads(sel_f.read_text()) if sel_f.exists() else {}
sel[MODEL] = {"index": int(best["index"]), "val_p95_mae": float(best["val_p95_mae"]), "config": cfgs[int(best["index"])]}
sel_f.write_text(json.dumps(sel, indent=1))
print(f"{MODEL} SELECTED c{int(best['index']):02d} val MAE {best['val_p95_mae']:.4f}: {cfgs[int(best['index'])]}", flush=True)
