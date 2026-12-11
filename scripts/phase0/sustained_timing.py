"""Phase 0 (design v4.1 §10): grouped-Shapley timing under sustained load, Phase 0 tuned configuration.
Fits the version-11 model (seed 0, full development window), then recomputes exact grouped Shapley for the 200 primary
probes in repeated passes for MINUTES minutes (>= 60 for each deep model). One model per process.
Output: results/summary/phase0/sustained_<model>.csv (pass, start, seconds per 200 probes) + fit seconds.
Usage: python scripts/phase0/sustained_timing.py MODEL MINUTES
"""
import json, os, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain.shapley import grouped_shapley
from ei.models.ladder import make
from ei.pilot.data import load_or_build

MODEL, MINUTES = sys.argv[1], float(sys.argv[2])
OUT = Path("results/summary/phase0")
cfg = json.loads((OUT / "tuning_selected.json").read_text())[MODEL]["config"]
d = load_or_build(Path(os.environ["EI_ARTIFACTS"]) / "pilot")
meta, X, y, P, B, draws = d["meta"], d["X"], d["y"], d["P"], d["B"], d["draws"]
tr = np.flatnonzero(((meta.K + 24) <= REFIT[-1] * 24).to_numpy())
t0 = time.time()
mod = make(MODEL, cfg).fit(X[tr], y[tr], 0)
fit_s = time.time() - t0
print(f"{time.strftime('%H:%M:%S')} {MODEL} v11 fit {fit_s:.0f}s on {len(tr)} rows, steps {getattr(mod, 'steps', -1)}", flush=True)
rows, t_end, k = [], time.time() + 60 * MINUTES, 0
while time.time() < t_end:
    t1 = time.time()
    for j, p in enumerate(P):
        grouped_shapley(mod.predict, X[p], X[B][draws[j]], mod.groups)
    rows.append({"model": MODEL, "pass": k, "start_unix": t1, "seconds_200_probes": time.time() - t1,
                 "fit_s_v11": fit_s, "n_train_v11": len(tr)})
    print(f"{time.strftime('%H:%M:%S')} {MODEL} pass {k}: {rows[-1]['seconds_200_probes']:.1f}s", flush=True)
    k += 1
tmp = OUT / f"sustained_{MODEL}.tmp.csv"
pd.DataFrame(rows).to_csv(tmp, index=False)
os.replace(tmp, OUT / f"sustained_{MODEL}.csv")
print(f"{MODEL} SUSTAINED DONE", flush=True)
