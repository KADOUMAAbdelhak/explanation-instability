"""Stage 2 pilot runs (DESIGN.md §11): one model per process (LightGBM must never share a process with torch).

Per model, 46 fits, each followed by exact grouped Shapley on the 200 primary probes (K = 16 draws from B):
- R1 chains: seeds 0 and 1, versions 1–11 (refit at end of days 14, 21, …, 84; expanding window, from scratch);
- R0: seeds 2, 3, 4 at floor versions 1, 6, 11 (seeds 0, 1 come from the chains: same window, same seed);
- R0b: 5 VM-bootstrap replicates (50 dev VMs drawn with replacement; replicate r uses the same draw at every
  version, rng seed 7000 + r), model seed 0, at floor versions 1, 6, 11.
Training rows of version v: admissible origins whose horizon ends by the end of the refit day (AMD-1; hold-out never
used). Accuracy rows of version v: origins whose horizon lies in the 7 days after the refit day.
Resumable: each run is saved to artifacts/pilot/runs/<model>/<tag>.npz and skipped if present.

Usage: python scripts/stage2/run_pilot.py {lightgbm|dlinear|patchtst}
"""
import os
import sys
import time
from pathlib import Path

import numpy as np

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain.shapley import grouped_shapley
from ei.models.pilot_models import make
from ei.pilot.data import load_or_build

MODEL = sys.argv[1]
A = Path(os.environ["EI_ARTIFACTS"]) / "pilot"
OUT = A / "runs" / MODEL
OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A)
meta, X, y, P, B, draws = d["meta"], d["X"], d["y"], d["P"], d["B"], d["draws"]
vms = np.array(sorted(meta.vm.unique(), key=int))
FLOOR = (1, 6, 11)

runs = [(f"r1_s{s}_v{v}", s, v, None) for s in (0, 1) for v in range(1, 12)]
runs += [(f"r1_s{s}_v{v}", s, v, None) for v in FLOOR for s in (2, 3, 4)]
runs += [(f"r0b_r{r}_v{v}", 0, v, r) for v in FLOOR for r in range(5)]


def rows(v: int, resample: int | None) -> np.ndarray:
    tr = np.flatnonzero(((meta.K + 24) <= REFIT[v - 1] * 24).to_numpy())
    if resample is None:
        return tr
    pick = np.random.default_rng(7000 + resample).choice(vms, len(vms), replace=True)
    by_vm = {vm: tr[meta.vm.to_numpy()[tr] == vm] for vm in vms}
    return np.concatenate([by_vm[vm] for vm in pick])


for tag, seed, v, r in runs:
    f = OUT / f"{tag}.npz"
    if f.exists():
        continue
    idx = rows(v, r)
    ev = np.flatnonzero(((meta.K >= REFIT[v - 1] * 24) & (meta.K + 24 <= (REFIT[v - 1] + 7) * 24)).to_numpy())
    t0 = time.time()
    mod = make(MODEL).fit(X[idx], y[idx], seed)
    fit_s = time.time() - t0
    pred_ev = mod.predict(X[ev])
    t1 = time.time()
    phi = np.zeros((len(P), 10)); vfull = np.zeros(len(P)); vempty = np.zeros(len(P))
    for j, p in enumerate(P):
        ph, vv = grouped_shapley(mod.predict, X[p], X[B][draws[j]], mod.groups)
        phi[j], vfull[j], vempty[j] = ph, vv[-1], vv[0]
    shap_s = time.time() - t1
    np.savez(f, phi=phi, v_full=vfull, v_empty=vempty, eval_idx=ev, pred_eval=pred_ev, fit_s=fit_s, shap_s=shap_s,
             n_train=len(idx), seed=seed, version=v, resample=-1 if r is None else r,
             steps=getattr(mod, "steps", -1), finished=time.time())
    print(f"{time.strftime('%H:%M:%S')} {MODEL} {tag}: n={len(idx)} fit {fit_s:.1f}s shap {shap_s:.1f}s "
          f"eval MAE {np.mean(np.abs(pred_ev - y[ev])):.3f}", flush=True)
print(f"{MODEL} DONE", flush=True)
