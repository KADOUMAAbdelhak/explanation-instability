"""Pilot 2 runs (design v3.2 §11, AMD-18; IMP-17, IMP-18): one model per process (LightGBM never shares a process
with torch). Tuned configuration from results/summary/stage2_pilot2/tuning_selected.json (frozen).

Per model, 61 fits, each followed by exact grouped Shapley on the 200 primary probes (K = 16 draws from B):
- R1 chains: seeds 0 and 1, versions 1–11 (refit at end of days 14, 21, …, 84; expanding window, from scratch);
- R0: seeds 2, 3, 4 at floor versions 1, 6, 11 (seeds 0, 1 come from the chains);
- R0p: 5 data-perturbation replicates at floor versions 1, 6, 11 (model seed 0; within each VM drop round(n_vm / w)
  training origins, w = 2, 7, 12 weeks; RNG seed 8000 + 100·v + r);
- R0b (descriptive diagnostic only): 5 VM-bootstrap replicates as in pilot 1 (rng 7000 + r, model seed 0).
Training rows of version v: admissible origins whose horizon ends by the end of the refit day (hold-out never used).
Accuracy rows of version v: origins whose horizon lies in the 7 days after the refit day.
Resumable: artifacts/pilot2/runs/<model>/<tag>.npz, skipped if present.

Usage: python scripts/stage2/run_pilot2.py {lightgbm|dlinear|patchtst}
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain.shapley import grouped_shapley
from ei.models.pilot_models import make
from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build

MODEL = sys.argv[1]
A = Path(os.environ["EI_ARTIFACTS"])
OUT = A / "pilot2" / "runs" / MODEL
OUT.mkdir(parents=True, exist_ok=True)
CFG = json.loads(Path("results/summary/stage2_pilot2/tuning_selected.json").read_text())[MODEL]["config"]
d = load_or_build(A / "pilot")
meta, X, y, P, B, draws = d["meta"], d["X"], d["y"], d["P"], d["B"], d["draws"]
vm_of_row = meta.vm.to_numpy()
vms = np.array(sorted(meta.vm.unique(), key=int))
FLOOR = (1, 6, 11)

runs = [(f"r1_s{s}_v{v}", s, v, None) for s in (0, 1) for v in range(1, 12)]
runs += [(f"r1_s{s}_v{v}", s, v, None) for v in FLOOR for s in (2, 3, 4)]
runs += [(f"r0p_r{r}_v{v}", 0, v, ("p", r)) for v in FLOOR for r in range(5)]
runs += [(f"r0b_r{r}_v{v}", 0, v, ("b", r)) for v in FLOOR for r in range(5)]


def rows(v: int, how) -> np.ndarray:
    tr = np.flatnonzero(((meta.K + 24) <= REFIT[v - 1] * 24).to_numpy())
    if how is None:
        return tr
    kind, r = how
    if kind == "p":
        return p2.perturb_rows(tr, vm_of_row, p2.window_weeks(v), p2.perturb_seed(v, r))
    pick = np.random.default_rng(7000 + r).choice(vms, len(vms), replace=True)
    by_vm = {vm: tr[vm_of_row[tr] == vm] for vm in vms}
    return np.concatenate([by_vm[vm] for vm in pick])


print(f"{MODEL} config: {CFG}", flush=True)
for tag, seed, v, how in runs:
    f = OUT / f"{tag}.npz"
    if f.exists():
        continue
    idx = rows(v, how)
    ev = np.flatnonzero(((meta.K >= REFIT[v - 1] * 24) & (meta.K + 24 <= (REFIT[v - 1] + 7) * 24)).to_numpy())
    t0 = time.time()
    mod = make(MODEL, CFG).fit(X[idx], y[idx], seed)
    fit_s = time.time() - t0
    pred_ev = mod.predict(X[ev])
    t1 = time.time()
    phi = np.zeros((len(P), 10)); vfull = np.zeros(len(P)); vempty = np.zeros(len(P))
    for j, p in enumerate(P):
        ph, vv = grouped_shapley(mod.predict, X[p], X[B][draws[j]], mod.groups)
        phi[j], vfull[j], vempty[j] = ph, vv[-1], vv[0]
    shap_s = time.time() - t1
    np.savez(f, phi=phi, v_full=vfull, v_empty=vempty, eval_idx=ev, pred_eval=pred_ev, fit_s=fit_s, shap_s=shap_s,
             n_train=len(idx), seed=seed, version=v, regime=tag.split("_")[0],
             replicate=-1 if how is None else how[1], steps=getattr(mod, "steps", -1), finished=time.time())
    print(f"{time.strftime('%H:%M:%S')} {MODEL} {tag}: n={len(idx)} fit {fit_s:.1f}s shap {shap_s:.1f}s "
          f"eval MAE {np.mean(np.abs(pred_ev - y[ev])):.3f}", flush=True)
print(f"{MODEL} DONE", flush=True)
