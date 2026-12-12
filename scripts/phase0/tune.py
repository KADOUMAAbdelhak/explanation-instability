"""Phase 0 tuning (design v4.1 §5.3; IMP-19). Development VMs only; the hold-out week (days 85-91) is never used.

For one model: candidate 0 (default) + 20 drawn configurations (configs/phase0_search_spaces.json), 5 rolling-origin
folds (cutoffs 21, 35, 49, 63, 77; validation (d, min(d + 14, 84)]); one fit per configuration and fold, seed 0.
Objective = the S2 metric: p95 MAE in pp, pooled and row-weighted over all validation origins of all folds (same
admissible rows, same clipping as evaluation). Lowest objective wins; ties go to candidate 0. Candidate-0 wins are logged.

Each (configuration, fold) result is written atomically to artifacts/phase0/tuning/<model>/cNN_fDD.json (resumable).
Outputs: results/summary/phase0/tuning_<model>.csv and the model's entry in results/summary/phase0/tuning_selected.json.

Usage: python scripts/phase0/tune.py <model>   (lasso l1q ebm lightgbm dlinear patchtst nbeats tft itransformer ewma)
"""
import gc
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build
from ei.tuning.spaces import candidates, cutoffs, fold_rows

MODEL = sys.argv[1]
A = Path(os.environ["EI_ARTIFACTS"])
T = A / "phase0" / "tuning" / MODEL; T.mkdir(parents=True, exist_ok=True)
OUT = Path("results/summary/phase0"); OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A / "pilot")
meta, X, y = d["meta"], d["X"], d["y"]
day = meta.day.to_numpy()
cands = candidates(MODEL)
folds = {c: fold_rows(meta, c) for c in cutoffs()}
for c, (tr, va) in folds.items():
    assert len(va) == 0 or day[va].max() <= 84
    assert (meta.K.to_numpy()[tr] + 24).max() <= c * 24
print(f"{MODEL}: {len(cands)} candidates; folds " + ", ".join(f"d{c}: train {len(tr)} val {len(va)}"
                                                              for c, (tr, va) in folds.items()), flush=True)
if MODEL == "ewma":
    D7 = p2.daily7(A / "pilot")
else:
    from ei.models.ladder import make


def atomic_write(f: Path, obj):
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    os.replace(tmp, f)


for i, cfg in enumerate(cands):
    for c, (tr, va) in folds.items():
        f = T / f"c{i:02d}_f{c:02d}.json"
        if f.exists() or len(va) == 0:
            continue
        t0 = time.time()
        if MODEL == "ewma":
            q = p2.ewma(D7[va], cfg["alpha"]); ok = ~np.isnan(q)
            err, n, steps = np.abs(q[ok] - y[va][ok]), int(ok.sum()), -1
        else:
            m = make(MODEL, cfg).fit(X[tr], y[tr], 0)
            err, n, steps = np.abs(m.predict(X[va]) - y[va]), len(va), int(getattr(m, "steps", -1))
            del m  # release the fitted model and the MPS cache before the next fit (IMP-20)
            gc.collect()
            if "torch" in sys.modules and sys.modules["torch"].backends.mps.is_available():
                sys.modules["torch"].mps.empty_cache()
        atomic_write(f, {"index": i, "fold": c, "sum_abs": float(err.sum()), "n": n, "mae": float(err.mean()),
                         "n_train": int(len(tr)), "steps": steps, "fit_s": time.time() - t0, "config": cfg})
        print(f"{time.strftime('%H:%M:%S')} {MODEL} c{i:02d} f{c}: MAE {err.mean():.4f} n={n} ({time.time() - t0:.0f}s)",
              flush=True)

rows = []
for i, cfg in enumerate(cands):
    rs = [json.loads((T / f"c{i:02d}_f{c:02d}.json").read_text()) for c, (_, va) in folds.items() if len(va)]
    sa, n = sum(r["sum_abs"] for r in rs), sum(r["n"] for r in rs)
    rows.append({"index": i, "objective_p95_mae": sa / n, "n_val": n, "fit_s_total": sum(r["fit_s"] for r in rs),
                 **{f"mae_f{r['fold']}": r["mae"] for r in rs}, "config": json.dumps(cfg)})
df = pd.DataFrame(rows)
df.to_csv(OUT / f"tuning_{MODEL}.csv", index=False)
best = df.sort_values(["objective_p95_mae", "index"]).iloc[0]  # exact ties -> lower index, i.e. candidate 0 first
i = int(best["index"])
sel_f = OUT / "tuning_selected.json"
sel = json.loads(sel_f.read_text()) if sel_f.exists() else {}
sel[MODEL] = {"index": i, "default_won": i == 0, "objective_p95_mae": float(best["objective_p95_mae"]),
              "default_objective_p95_mae": float(df.loc[df["index"] == 0, "objective_p95_mae"].iloc[0]),
              "config": cands[i]}
atomic_write(sel_f, sel)
print(f"{MODEL} SELECTED c{i:02d} objective {best['objective_p95_mae']:.4f}"
      f"{' (DEFAULT WON)' if i == 0 else ''}: {cands[i]}", flush=True)
