"""Phase 0 recomputed compute plan (design v4.1 §10). Development-VM timings only; no confirmatory data are read.

Run counts per model (§10): R1 2 chains x 11 versions; R0 3 extra seeds x 3 floor versions (stochastic only);
R0p, R0b, R0v 5 replicates x 3 floor versions. Shapley: primary probes for every run; hold-out probes for R1, R0, R0p.
Lenient sensitivity (§9): Lasso, L1-quantile, DLinear, EBM, LightGBM, PatchTST on 278 VMs; R1, R0, R0p; primary probes.
Azure (Phase 2): L*, LightGBM, DLinear, PatchTST on 500 VMs; 3 versions (refit days 14, 21, 28); R1 2x3, R0 3x3, R0p,
R0b, R0v 5x3 each; 2,000 primary probes; no hold-out probes.

Cost model (assumptions are written into the output):
- training rows scale with the number of VMs: n = n_dev(v) x N / 50, n_dev(v) counted from the development rows of
  version v (Azure: 24 rows per VM per day of training horizon, from day 8);
- R0p and R0v train on n x (1 - 1/w); R0b on n;
- deep models: steps = max(epochs, ceil(1500 / nb)) x nb, nb = ceil(n / batch) (ei.models.deep training rule);
  seconds per step = fit_s / steps of the selected configuration on the largest tuning fold (fold 77);
- other models: fit seconds linear in rows, from the Phase 0 v11 fit (sustained_<model>.csv);
- Shapley: median seconds per 200-probe pass under sustained load (sustained_<model>.csv), linear in probe count;
  models without a sustained run use the design's assumption (1-2 x PatchTST) and are marked PROVISIONAL;
- fallback scenarios (§10): (1) no hold-out-probe Shapley for R0 and R0p; (2) plus deep-model training rows halved
  (origins every 2 h), all regimes; then the v3.1 Shapley fallback, only if Shapley alone > 10 days:
  (3) K = 8 draws (Shapley x 0.5), (4) 2 probes per VM (Shapley x 0.5 again);
- no throttling factor is applied in the point estimate; the design's 20-50% band is reported separately.
Output: results/summary/phase0/compute_plan.json
"""
import json, math, os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT, AZURE_R1_REFIT_DAYS as AZ_REFIT
from ei.pilot.data import load_or_build

OUT = Path("results/summary/phase0")
SEL = json.loads((OUT / "tuning_selected.json").read_text())
LSTAR = json.loads((OUT / "l_star.json").read_text())["l_star"]
A = Path(os.environ["EI_ARTIFACTS"])
DEEP = ("dlinear", "patchtst", "nbeats", "tft", "itransformer")
BB_MODELS = ("lasso", "l1q", "ebm", "lightgbm") + DEEP
LENIENT = ("lasso", "l1q", "dlinear", "ebm", "lightgbm", "patchtst")
AZ_MODELS = (LSTAR, "lightgbm", "dlinear", "patchtst")
N_BB, N_LEN, N_AZ, N_DEV = 279, 278, 500, 50
FLOOR = (1, 6, 11)

meta = load_or_build(A / "pilot")["meta"]
K = meta.K.to_numpy()
n_dev = {v: int(((K + 24) <= REFIT[v - 1] * 24).sum()) for v in range(1, 12)}


def stochastic(m):
    if m in ("lasso", "l1q"):
        return False
    if m == "lightgbm":
        c = SEL[m]["config"]
        return c.get("bagging_fraction", 1.0) < 1.0 or c.get("feature_fraction", 1.0) < 1.0
    return True


def sustained(m):
    f = OUT / f"sustained_{m}.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f)
    return {"shap_200_s": float(d.seconds_200_probes.median()), "fit_v11_s": float(d.fit_s_v11.iloc[0]),
            "n_v11": int(d.n_train_v11.iloc[0]), "passes": len(d)}


def deep_step_s(m):
    i = SEL[m]["index"]
    r = json.loads((A / "phase0" / "tuning" / m / f"c{i:02d}_f77.json").read_text())
    return r["fit_s"] / r["steps"]


STRIDE = 1  # fallback 2: deep-model training origins every 2 h -> rows / 2


def fit_s(m, n):
    if m in DEEP:
        n = n / STRIDE
        c = SEL[m]["config"]
        nb = math.ceil(n / c.get("batch", 256))
        steps = max(c.get("epochs", 15), math.ceil(1500 / nb)) * nb
        return steps * deep_step_s(m)
    s = sustained(m)
    return s["fit_v11_s"] * n / s["n_v11"]


shap_note = {}


def shap_200(m):
    s = sustained(m)
    if s:
        return s["shap_200_s"], "measured"
    p = sustained("patchtst")["shap_200_s"]
    shap_note[m] = "PROVISIONAL: no sustained run yet; design assumption 1-2 x PatchTST (upper value used)"
    return 2 * p, "provisional_2x_patchtst"


def plan(m, n_of_v, versions, floor, probes_primary, probes_holdout, regimes):
    sto = stochastic(m)
    w = {v: (REFIT[v - 1] if len(versions) == 11 else AZ_REFIT[v - 1]) / 7 for v in versions}
    runs = []  # (regime, n_train, holdout?)
    for _chain in (0, 1):
        runs += [("R1", n_of_v(v), True) for v in versions]
    if sto:
        runs += [("R0", n_of_v(v), True) for v in floor for _ in range(3)]
    for v in floor:
        runs += [("R0p", n_of_v(v) * (1 - 1 / w[v]), True)] * 5
        if "R0b" in regimes:
            runs += [("R0b", n_of_v(v), False)] * 5
        if "R0v" in regimes:
            runs += [("R0v", n_of_v(v) * (1 - 1 / w[v]), False)] * 5
    s200, src = shap_200(m)
    fit = sum(fit_s(m, n) for _, n, _ in runs)
    shap_p = len(runs) * s200 * probes_primary / 200
    n_ho = sum(1 for r in runs if r[2] and r[0] in ("R1", "R0", "R0p"))
    shap_h = n_ho * s200 * probes_holdout / 200
    shap_h_floor = sum(1 for r in runs if r[2] and r[0] in ("R0", "R0p")) * s200 * probes_holdout / 200
    return {"stochastic": sto, "runs": len(runs), "fit_h": fit / 3600, "shap_primary_h": shap_p / 3600,
            "shap_holdout_h": shap_h / 3600, "shap_holdout_floor_runs_h": shap_h_floor / 3600,
            "total_h": (fit + shap_p + shap_h) / 3600, "shap_source": src}


ALL = ("R0b", "R0v")


def scenario(drop_holdout_floor: bool, stride: int, shap_factor: float = 1.0):
    global STRIDE
    STRIDE = stride
    bb = {m: plan(m, lambda v: n_dev[v] * N_BB / N_DEV, range(1, 12), FLOOR, 1116, 1116, ALL) for m in BB_MODELS}
    le = {m: plan(m, lambda v: n_dev[v] * N_LEN / N_DEV, range(1, 12), FLOOR, 1112, 0, ()) for m in LENIENT}
    az = {m: plan(m, lambda v: az_n[v], (1, 2, 3), (1, 2, 3), 2000, 0, ALL) for m in AZ_MODELS}
    if drop_holdout_floor:
        for x in bb.values():
            x["total_h"] -= x["shap_holdout_floor_runs_h"]; x["shap_holdout_h"] -= x["shap_holdout_floor_runs_h"]
    shap_h = 0.0
    for dd in (bb, le, az):  # v3.1 Shapley fallback: K = 8 halves, 2 probes per VM halves again (primary and hold-out)
        for x in dd.values():
            sh = x["shap_primary_h"] + x["shap_holdout_h"]
            x["total_h"] -= sh * (1 - shap_factor); shap_h += sh * shap_factor
    d = {k: sum(x["total_h"] for x in v.values()) / 24 for k, v in (("bitbrains", bb), ("lenient", le), ("azure", az))}
    d["total"] = sum(d.values())
    d["shapley_only"] = shap_h / 24
    return d


az_n = {v: N_AZ * 24 * (AZ_REFIT[v - 1] - 8) for v in (1, 2, 3)}
scen = {"base": scenario(False, 1), "fallback1_drop_holdout_floor": scenario(True, 1),
        "fallback1+2_stride_2h": scenario(True, 2),
        "fallback1+2+K8": scenario(True, 2, 0.5), "fallback1+2+K8+2probes_per_vm": scenario(True, 2, 0.25)}
STRIDE = 1
bb = {m: plan(m, lambda v: n_dev[v] * N_BB / N_DEV, range(1, 12), FLOOR, 1116, 1116, ALL) for m in BB_MODELS}
le = {m: plan(m, lambda v: n_dev[v] * N_LEN / N_DEV, range(1, 12), FLOOR, 1112, 0, ()) for m in LENIENT}
az = {m: plan(m, lambda v: az_n[v], (1, 2, 3), (1, 2, 3), 2000, 0, ALL) for m in AZ_MODELS}

days = lambda d: sum(x["total_h"] for x in d.values()) / 24
res = {
    "assumptions": __doc__.split("Cost model (assumptions are written into the output):")[1].split("Output:")[0].strip(),
    "n_dev_rows_by_version": n_dev, "deep_seconds_per_step": {m: deep_step_s(m) for m in DEEP},
    "shapley_notes": shap_note, "bitbrains": bb, "lenient": le, "azure": az,
    "days": {"bitbrains": days(bb), "lenient": days(le), "azure": days(az)},
}
res["days"]["total"] = sum(res["days"].values())
res["days"]["total_with_throttle_20_50pct"] = [res["days"]["total"] * 1.2, res["days"]["total"] * 1.5]
res["exceeds_14_days"] = res["days"]["total"] > 14
res["scenarios_days"] = scen
(OUT / "compute_plan.json").write_text(json.dumps(res, indent=1))
print(f"{'model':13s} {'runs':>4s} {'fit h':>8s} {'shap h':>8s} {'hold h':>8s} {'total h':>8s}  src")
for name, d in (("BITBRAINS", bb), ("LENIENT", le), ("AZURE", az)):
    print(name)
    for m, x in d.items():
        print(f"{m:13s} {x['runs']:4d} {x['fit_h']:8.1f} {x['shap_primary_h']:8.1f} {x['shap_holdout_h']:8.1f} "
              f"{x['total_h']:8.1f}  {x['shap_source']}")
print(json.dumps(res["days"], indent=1), "\nexceeds 14 days:", res["exceeds_14_days"])
print("scenarios (days total / Shapley only):", json.dumps({k: [round(v["total"], 2), round(v["shapley_only"], 2)] for k, v in scen.items()}))
print("Shapley notes:", json.dumps(shap_note, indent=1))
