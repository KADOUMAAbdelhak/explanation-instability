"""§4 / §14.6 memorisation probe under AMD-10 (approved as modified 2026-12-05). Development VMs only.

Per probe (primary probe origins, §5 rule in src/ei/data/probes.py, zero imputed input hours):
- original context = last 168 h; perturbed copy = context + N(0, 0.05·sd) noise per input series (sd = that series'
  sd over the 168 h window); R = 5 noise replicates, fixed seeds; scored against the ORIGINAL future target.
- Chronos-2 zero-shot (AMD-5c): context = hourly-p95 series; s = max of the 24 hourly median forecasts (uncalibrated).
- Control L* (AMD-10): rung-1 model trained in-house on the same development VMs, origins whose horizon starts after
  day 14 (no overlap with any probe horizon, which all end by day 14). L* = the rung-1 model (L1-penalised linear vs
  L1-penalised quantile regression τ = 0.95) with the lower validation p95 MAE. Provisional: untuned except the L1 penalty.
- Relative degradation D = (MAE_pert − MAE_orig) / MAE_orig. Flag if D_chronos − D_L* ≥ 10 pp.
- CI: cluster bootstrap, 2,000 resamples. Azure primary clusters = subscriptions (AMD-14); VM clusters as sensitivity.
  Bitbrains: VM clusters (no subscription information).
- Bitbrains (AMD-3 primary cleaning, AMD-4 local calendar, AMD-6/13 static buckets): L* trained on origins whose
  horizon lies in days 15–84 (hold-out days 85–91 never used), every 4th hour (STRIDE) to keep the quantile LP small;
  validation origins from day 82 on.

Usage: python scripts/stage1/memorisation_probe.py {azure|bitbrains}
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import torch
from sklearn.linear_model import Lasso, QuantileRegressor
from sklearn.preprocessing import StandardScaler

from ei.data import prep, probes
from ei.data.azure import N_SLOTS, SLOT_S, read_vmtable
from ei.data.bitbrains import read_vm, to_grid, window_bounds
from ei.data.buckets import (
    CORE_LABELS,
    KB_PER_GB,
    MEM_LABELS,
    code,
    core_bucket,
    mem_bucket_gb,
    static_mode,
)
from ei.data.calendar import (
    azure_calendar,
    azure_origin_t,
    bitbrains_calendar,
    bitbrains_origin_unix,
)
from ei.data.cleaning import EAAI_RULE
from ei.stats.bootstrap import cluster_bootstrap

CORPUS = sys.argv[1]
assert CORPUS in ("azure", "bitbrains")
D = Path(os.environ["EI_DATA"]); OUT = Path("results/summary/stage1"); OUT.mkdir(parents=True, exist_ok=True)
SIGMA, R, FLAG_PP = 0.05, 5, 10.0
TRAIN_K0 = 14 * 24          # first training origin: day 15 00:00 (horizons never overlap days 8–14)
if CORPUS == "azure":
    VAL_K0, LAST_K, STRIDE = 27 * 24, N_SLOTS // 12 - 24, 1   # validation days 28–29; last full horizon in grid
else:
    VAL_K0, LAST_K, STRIDE = 81 * 24, 84 * 24 - 24, 4          # horizons end by day 84 (hold-out excluded)
t_start = time.time()


def seed_of(*parts) -> int:
    return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:8], 16)


# ---------- data ----------
coh = json.loads(Path(f"cohorts/{CORPUS}_cohorts.json").read_text())
dev = coh["development"]
grids, static, cluster = {}, {}, {}
if CORPUS == "azure":
    vmt = read_vmtable(D / "raw/azure/trace_data_vmtable_vmtable.csv.gz").set_index("vmid").loc[dev]
    tab = ds.dataset(D / "processed/azure/readings").to_table(
        columns=["timestamp", "vmid", "avgcpu"], filter=ds.field("vmid").isin(dev)).to_pandas()
    for vm, g in tab.groupby("vmid"):
        grid = np.full(N_SLOTS, np.nan)
        grid[(g.timestamp.to_numpy() // SLOT_S).astype(int)] = g.avgcpu.to_numpy()
        grids[vm] = grid
        static[vm] = [code(vmt.loc[vm, "vmcorecountbucket"], CORE_LABELS), code(vmt.loc[vm, "vmmemorybucket"], MEM_LABELS)]
        cluster[vm] = vmt.loc[vm, "subscriptionid"]
    cal_of = lambda K: azure_calendar([K * 3600]).iloc[0]
    K_of = lambda d, hr: azure_origin_t(d, hr) // 3600
else:
    s, e = window_bounds()
    for vm in dev:
        raw = read_vm(D / "raw/bitbrains/extracted", vm)
        kept = raw[~EAAI_RULE(raw)]
        grids[vm] = to_grid(kept, s, e, ["cpu_pct"])[0]["cpu_pct"].to_numpy(dtype=float)
        w = raw[(raw.ts >= s) & (raw.ts < s + 7 * 86400) & (raw.cpu_cores > 0) & (raw.mem_cap_kb > 0)]  # AMD-6 window
        static[vm] = [code(static_mode(pd.Series(core_bucket(w.cpu_cores)), CORE_LABELS), CORE_LABELS),
                      code(static_mode(pd.Series(mem_bucket_gb(w.mem_cap_kb / KB_PER_GB)), MEM_LABELS), MEM_LABELS)]
        cluster[vm] = vm
    t0 = bitbrains_origin_unix(1, 0)
    cal_of = lambda K: bitbrains_calendar([t0 + K * 3600]).iloc[0]
    K_of = lambda d, hr: (d - 1) * 24 + hr  # no DST change inside the trace (AMD-4)

rows = []  # one row per (vm, origin)
for vm, grid in grids.items():
    h = prep.hourly(grid)
    for K in range(prep.CONTEXT_H, LAST_K + 1):
        x = prep.origin_inputs(h, K)
        y = prep.horizon_p95(grid, K)
        if x is None or np.isnan(y):
            continue
        rows.append({"vm": vm, "K": K, "y": y, "imp": x["imputed_hours"], "mean": x["mean"], "p95": x["p95"]})
O = pd.DataFrame(rows).set_index(["vm", "K"], drop=False)
print(f"dev VMs {O.vm.nunique()}, admissible origins {len(O)}", flush=True)

# ---------- probes ----------
plist, plog = [], []
for vm in dev:
    ok = lambda d, hr, vm=vm: (vm, K_of(d, hr)) in O.index and O.loc[(vm, K_of(d, hr)), "imp"] == 0
    p, log = probes.select_probes(CORPUS, vm, ok)
    plist += [(vm, d, hr, K_of(d, hr)) for d, hr in p]; plog += log
P = pd.DataFrame(plist, columns=["vm", "day", "hour", "K"])
print(f"probes {len(P)}, replacements logged {len(plog)}", flush=True)


# ---------- features ----------
def feats(mean, p95, K, vm):
    cal = cal_of(K)
    hr = np.eye(24)[int(cal.hour)]; wd = np.eye(7)[int(cal.weekday)]
    return np.r_[mean, p95, hr, wd, static[vm]]


tr = O[(O.K >= TRAIN_K0) & (O.K <= LAST_K) & ((O.K - TRAIN_K0) % STRIDE == 0)]
X = np.stack([feats(r.mean, r.p95, r.K, r.vm) for r in tr.itertuples()]); y = tr.y.to_numpy()
is_val = (tr.K >= VAL_K0).to_numpy()


def fit(kind, alpha, Xa, ya):
    sc = StandardScaler().fit(Xa)
    m = Lasso(alpha=alpha, max_iter=20000) if kind == "l1_linear" else QuantileRegressor(quantile=0.95, alpha=alpha, solver="highs")
    return sc, m.fit(sc.transform(Xa), ya)


sel = []
for kind, grid_a in [("l1_linear", [1e-3, 1e-2, 1e-1, 1.0, 3.0, 10.0]), ("l1_quantile", [1e-3, 1e-2, 1e-1, 1.0])]:
    for a in grid_a:
        sc, m = fit(kind, a, X[~is_val], y[~is_val])
        sel.append({"model": kind, "alpha": a, "val_p95_mae": float(np.mean(np.abs(m.predict(sc.transform(X[is_val])) - y[is_val])))})
        print(sel[-1], flush=True)
S = pd.DataFrame(sel)
best = S.loc[S.groupby("model").val_p95_mae.idxmin()].set_index("model")
lstar = best.val_p95_mae.idxmin()
models = {k: fit(k, best.loc[k, "alpha"], X, y) for k in best.index}
print(f"L* = {lstar} (alpha {best.loc[lstar, 'alpha']}); train rows {len(X)}", flush=True)

# ---------- Chronos-2 ----------
from chronos import Chronos2Pipeline

pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="mps", torch_dtype=torch.float32)


def chronos_s(ctx: np.ndarray) -> np.ndarray:
    q, _ = pipe.predict_quantiles(torch.tensor(ctx[:, None, :], dtype=torch.float32), prediction_length=24, quantile_levels=[0.5])
    return np.array([qi[0, :, 0].max().item() for qi in q])


# ---------- probe evaluation ----------
recs = []
for p in P.itertuples():
    o = O.loc[(p.vm, p.K)]
    sd_m, sd_p = np.std(o["mean"]), np.std(o["p95"])
    variants = [("orig", -1, o["mean"], o["p95"])]
    for r in range(R):
        rng = np.random.default_rng(seed_of(CORPUS, p.vm, p.day, p.hour, r))
        variants.append(("pert", r, o["mean"] + rng.normal(0, SIGMA * sd_m, 168), o["p95"] + rng.normal(0, SIGMA * sd_p, 168)))
    for kind, r, m_, p_ in variants:
        recs.append({"vm": p.vm, "day": p.day, "hour": p.hour, "K": p.K, "y": o["y"], "variant": kind, "rep": r,
                     "ctx_p95": p_, **{f"pred_{k}": float(mod.predict(sc.transform(feats(m_, p_, p.K, p.vm)[None]))[0])
                                       for k, (sc, mod) in models.items()}})
E = pd.DataFrame(recs)
E["pred_chronos2"] = chronos_s(np.stack(E.ctx_p95.to_numpy()))
E = E.drop(columns="ctx_p95")
for k in ["chronos2", *models]:
    E[f"ae_{k}"] = (E[f"pred_{k}"] - E.y).abs()

vms = sorted(P.vm.unique())
sub = np.array([cluster[v] for v in vms])
idx_rows = {v: E.index[E.vm == v].to_numpy() for v in vms}


def degr(model, vm_idx, denom="orig"):
    e = E.loc[np.concatenate([idx_rows[vms[i]] for i in vm_idx])]
    mo = e.loc[e.variant == "orig", f"ae_{model}"].mean(); mp = e.loc[e.variant == "pert", f"ae_{model}"].mean()
    return 100 * (mp - mo) / (mo if denom == "orig" else mp)


res = {"corpus": CORPUS, "train_stride_h": STRIDE, "n_vms": len(vms), "n_probes": len(P), "n_replacements": len(plog), "noise_sigma_factor": SIGMA,
       "replicates": R, "L_star": lstar, "L_star_alpha": float(best.loc[lstar, "alpha"]), "selection": S.to_dict("records"),
       "train_rows": len(X), "mae": {}, "degradation_pct": {}, "degradation_pct_alt_denominator_mae_pert": {}}
allv = np.arange(len(vms))
for k in ["chronos2", *models]:
    res["mae"][k] = {v: float(E.loc[E.variant == v, f"ae_{k}"].mean()) for v in ["orig", "pert"]}
    res["degradation_pct"][k] = degr(k, allv)
    res["degradation_pct_alt_denominator_mae_pert"][k] = degr(k, allv, "pert")
diff = lambda i: degr("chronos2", i) - degr(lstar, i)
boots = [("subscription_primary", sub), ("vm_sensitivity", np.array(vms))] if CORPUS == "azure" else [("vm_primary", np.array(vms))]
for name, cl in boots:
    b = cluster_bootstrap(diff, cl, seed=20261205)
    res[f"diff_pp_{name}"] = {"estimate": b["estimate"], "ci95": b["ci"], "n_clusters": b["n_clusters"]}
res["flag_memorisation"] = bool(res[f"diff_pp_{boots[0][0]}"]["estimate"] >= FLAG_PP)
res["runtime_s"] = round(time.time() - t_start, 1)
print(json.dumps(res, indent=1, default=float))
(OUT / f"memorisation_{CORPUS}.json").write_text(json.dumps(res, indent=1, default=float))
E.to_csv(OUT / f"memorisation_{CORPUS}_probes.csv", index=False)
pd.DataFrame(plog).to_csv(OUT / f"memorisation_{CORPUS}_probe_replacements.csv", index=False)
