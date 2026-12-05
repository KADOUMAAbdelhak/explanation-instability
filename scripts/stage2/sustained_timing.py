"""DESIGN §11 output 3: grouped-Shapley timing under sustained load. One model per process.
Fits the version-11 model (seed 0, full window), then recomputes Shapley for the 200 probes in repeated passes for
MINUTES minutes, logging each pass. Output: results/summary/stage2/sustained_<model>.csv (pass, start, seconds).
Usage: python scripts/stage2/sustained_timing.py MODEL MINUTES
"""
import os, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain.shapley import grouped_shapley
from ei.models.pilot_models import make
from ei.pilot.data import load_or_build

MODEL, MINUTES = sys.argv[1], float(sys.argv[2])
d = load_or_build(Path(os.environ["EI_ARTIFACTS"]) / "pilot")
meta, X, y, P, B, draws = d["meta"], d["X"], d["y"], d["P"], d["B"], d["draws"]
tr = np.flatnonzero(((meta.K + 24) <= REFIT[-1] * 24).to_numpy())
mod = make(MODEL).fit(X[tr], y[tr], 0)
rows, t_end, k = [], time.time() + 60 * MINUTES, 0
while time.time() < t_end:
    t0 = time.time()
    for j, p in enumerate(P):
        grouped_shapley(mod.predict, X[p], X[B][draws[j]], mod.groups)
    rows.append({"model": MODEL, "pass": k, "start_unix": t0, "seconds_200_probes": time.time() - t0})
    print(f"{time.strftime('%H:%M:%S')} {MODEL} pass {k}: {rows[-1]['seconds_200_probes']:.1f}s", flush=True)
    k += 1
out = Path("results/summary/stage2"); out.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(out / f"sustained_{MODEL}.csv", index=False)
print(f"{MODEL} SUSTAINED DONE", flush=True)
