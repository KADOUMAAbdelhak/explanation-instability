"""Phase 0, step 1 (design v4.1 §5.3): diagnosis of the pilot-2 LightGBM tuning. Development VMs only.

Checks:
(a) tuning objective vs evaluation metric (code inspection; reported in docs/phase0_report.md);
(b) was the default configuration among the 20 candidates (checked here against the candidate list);
(c) train/validation mismatch: fits the default (pilot-1 settings) and the selected c06 on the pilot-2 tuning split, plus a
    training-median constant predictor, and scores all on the tuning validation rows with the tuning metric.
Writes results/summary/phase0/lgbm_diagnosis.json. LightGBM only (no torch in this process).
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.models.lgbm import LGBM, LGBM_PARAMS
from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build

A = Path(os.environ["EI_ARTIFACTS"])
OUT = Path("results/summary/phase0"); OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A / "pilot")
meta, X, y = d["meta"], d["X"], d["y"]
tr, va = p2.tuning_rows(meta)
cands = p2.sample_configs("lightgbm")
sel = json.loads(Path("results/summary/stage2_pilot2/tuning_selected.json").read_text())["lightgbm"]

DEFAULT = {"learning_rate": 0.05, "num_leaves": 31, "min_data_in_leaf": 50, "n_estimators": 500, "lambda_l2": 0.0,
           "feature_fraction": 1.0, "bagging_fraction": 1.0}
in_list = [i for i, c in enumerate(cands) if all(np.isclose(c[k], v) for k, v in DEFAULT.items())]
l2_lo = min(c["lambda_l2"] for c in cands)


def mae(p, rows):
    return float(np.mean(np.abs(p - y[rows])))


res = {"n_train": int(len(tr)), "n_val": int(len(va)),
       "val_days_observed": [int(meta.day.to_numpy()[va].min()), int(meta.day.to_numpy()[va].max())],
       "default_params_in_code": {k: LGBM_PARAMS.get(k) for k in ("learning_rate", "num_leaves", "min_data_in_leaf",
                                                                    "n_estimators")} | {"lambda_l2": "library default 0.0"},
       "default_among_candidates": bool(in_list), "min_candidate_lambda_l2": l2_lo,
       "selected": sel}
fits = {"default": DEFAULT, "selected_c%02d" % sel["index"]: sel["config"]}
for name, cfg in fits.items():
    m = LGBM({k: v for k, v in cfg.items()}).fit(X[tr], y[tr], 0)
    res[f"val_mae_{name}"] = mae(m.predict(X[va]), va)
    res[f"train_mae_{name}"] = mae(m.predict(X[tr]), tr)
    res[f"val_pred_sd_{name}"] = float(np.std(m.predict(X[va])))
res["val_mae_constant_train_median"] = mae(np.full(len(va), np.median(y[tr])), va)
res["val_mae_persistence"] = float(np.nanmean(np.abs(d["baselines"]["persistence"].to_numpy()[va] - y[va])))
res["target_sd_val"] = float(np.std(y[va]))
res["target"] = {"train_mean": float(y[tr].mean()), "train_median": float(np.median(y[tr])),
                 "val_mean": float(y[va].mean()), "val_median": float(np.median(y[va]))}
res["learning_budget_lr_x_trees"] = {"default": 0.05 * 500,
                                     "selected": sel["config"]["learning_rate"] * sel["config"]["n_estimators"]}
(OUT / "lgbm_diagnosis.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
