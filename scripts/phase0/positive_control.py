"""Phase 0 positive control (design v4.1 §7.7). Bitbrains development VMs only.

Injected effect: for every origin whose horizon starts after the end of day 49 (K >= 49·24), the target becomes
y' = clip(y + beta·(g3 − mu), 0, 100); g3 = mean hourly p95 over input hours 25–48 before the origin (group G3, raw
positions 288:312), mu = the VM's mean hourly p95 over days 1–7 (hours 0–167 of the trace; NaN hours skipped). Inputs
unchanged. The effect first enters training at version 7 (refit end of day 56): switch pair v6 -> v7.

Modes:
  calibrate          L* only: for beta in {0.5, 1, 2, 4, 8} fit the chain's v6 and v7 (seed 0; L* is deterministic,
                     so chain 1 is identical) and take the smallest beta with raw TV(v6, v7) >= 0.20.
  run MODEL BETA     R1 (2 chains × 11 versions), R0 (seeds 2–4 at v1, v6, v11; stochastic models only) and R0p
                     (5 replicates at v1, v6, v11) on the injected data; exact grouped Shapley on the 200 primary probes.
  analyse BETA       pass rule per control model: TV_retrain(v6 -> v7) − F_m >= 0.10 with VM-cluster bootstrap 95% CI
                     above 0 (2,000 resamples, seed 20261205); specificity = median TV_retrain over pairs v1->v2 …
                     v5->v6 minus F_m (descriptive).
Models use the Phase 0 tuned configurations (results/summary/phase0/tuning_selected.json); L* from l_star.json.
Each run is one atomic file: artifacts/phase0/pc/<model>_b<beta>/<tag>.npz.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build

A = Path(os.environ["EI_ARTIFACTS"])
OUT = Path("results/summary/phase0"); OUT.mkdir(parents=True, exist_ok=True)
SEL = json.loads((OUT / "tuning_selected.json").read_text())
LSTAR = json.loads((OUT / "l_star.json").read_text())["l_star"]
BETAS = (0.5, 1.0, 2.0, 4.0, 8.0)
FLOOR = (1, 6, 11)
SWITCH_K = 49 * 24
d = load_or_build(A / "pilot")
meta, X, y, P, B, draws = d["meta"], d["X"], d["y"], d["P"], d["B"], d["draws"]
vm_of_row = meta.vm.to_numpy()
probe_vm = vm_of_row[P]


def vm_mu() -> dict:
    """Mean hourly p95 over days 1–7 per development VM, from the cleaned 5-minute grid (cached)."""
    f = A / "phase0" / "pc_mu.json"
    if f.exists():
        return json.loads(f.read_text())
    from ei.data import prep
    from ei.data.bitbrains import read_vm, to_grid, window_bounds
    from ei.data.cleaning import EAAI_RULE
    dev = json.loads(Path("cohorts/bitbrains_cohorts.json").read_text())["development"]
    root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
    s, e = window_bounds()
    mu = {}
    for vm in dev:
        raw = read_vm(root, vm)
        g = to_grid(raw[~EAAI_RULE(raw)], s, e, ["cpu_pct"])[0]["cpu_pct"].to_numpy(dtype=float)
        mu[str(vm)] = float(np.nanmean(prep.hourly(g)["p95"][:168]))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(mu))
    return mu


def injected_y(beta: float) -> np.ndarray:
    mu = vm_mu()
    g3 = X[:, 288:312].mean(1)
    m = np.array([mu[str(v)] for v in vm_of_row])
    yi = y.copy()
    on = meta.K.to_numpy() >= SWITCH_K
    yi[on] = np.clip(y[on] + beta * (g3[on] - m[on]), 0.0, 100.0)
    return yi


def train_rows(v: int) -> np.ndarray:
    return np.flatnonzero(((meta.K + 24) <= REFIT[v - 1] * 24).to_numpy())


def fit_and_explain(model: str, yy, idx, seed: int):
    from ei.explain.shapley import grouped_shapley
    from ei.models.ladder import make
    m = make(model, SEL[model]["config"]).fit(X[idx], yy[idx], seed)
    t1 = time.time()
    phi = np.zeros((len(P), 10)); vf = np.zeros(len(P)); ve = np.zeros(len(P))
    for j, p in enumerate(P):
        ph, vv = grouped_shapley(m.predict, X[p], X[B][draws[j]], m.groups)
        phi[j], vf[j], ve[j] = ph, vv[-1], vv[0]
    return m, phi, vf, ve, time.time() - t1


def save(f: Path, **kw):
    tmp = f.with_name(f.stem + ".tmp.npz")
    np.savez(tmp, **kw)
    os.replace(tmp, f)


def run(model: str, beta: float, tags=None):
    out = A / "phase0" / "pc" / f"{model}_b{beta:g}"; out.mkdir(parents=True, exist_ok=True)
    yy = injected_y(beta)
    from ei.models.ladder import make
    det = getattr(make(model, SEL[model]["config"]), "deterministic", False)
    runs = [(f"r1_s{s}_v{v}", s, v, None) for s in (0, 1) for v in range(1, 12)]
    if not det:
        runs += [(f"r1_s{s}_v{v}", s, v, None) for v in FLOOR for s in (2, 3, 4)]
    runs += [(f"r0p_r{r}_v{v}", 0, v, r) for v in FLOOR for r in range(5)]
    if tags is not None:
        runs = [r for r in runs if r[0] in tags]
    for tag, seed, v, r in runs:
        f = out / f"{tag}.npz"
        if f.exists():
            continue
        if det and seed == 1 and (out / f"r1_s0_v{v}.npz").exists():  # deterministic: chain 1 = chain 0
            z = dict(np.load(out / f"r1_s0_v{v}.npz")); z["seed"] = 1; z["copied_from_seed0"] = True
            save(f, **z); continue
        tr = train_rows(v)
        idx = tr if r is None else p2.perturb_rows(tr, vm_of_row, p2.window_weeks(v), p2.perturb_seed(v, r))
        t0 = time.time()
        m, phi, vf, ve, shap_s = fit_and_explain(model, yy, idx, seed)
        save(f, phi=phi, v_full=vf, v_empty=ve, n_train=len(idx), seed=seed, version=v, beta=beta,
             replicate=-1 if r is None else r, fit_s=time.time() - t0 - shap_s, shap_s=shap_s,
             deterministic=det, n_injected_train=int((meta.K.to_numpy()[idx] >= SWITCH_K).sum()))
        print(f"{time.strftime('%H:%M:%S')} pc {model} b{beta:g} {tag}: n={len(idx)} shap {shap_s:.0f}s", flush=True)
    return out


def load_runs(model, beta):
    out = A / "phase0" / "pc" / f"{model}_b{beta:g}"
    return {f.stem: np.load(f)["phi"] for f in out.glob("*.npz") if not f.stem.endswith(".tmp")}


if __name__ == "__main__":
    from ei.explain import stability as st
    mode = sys.argv[1]
    if mode == "calibrate":
        from ei.models.ladder import make
        g = make(LSTAR, SEL[LSTAR]["config"]).groups
        cal = []
        for beta in BETAS:
            run(LSTAR, beta, tags={"r1_s0_v6", "r1_s0_v7"})
            R = load_runs(LSTAR, beta)
            tv = st.pair_metrics(R["r1_s0_v6"], R["r1_s0_v7"], g)["tv"]
            cal.append({"beta": beta, "tv_v6_v7": tv})
            print(f"calibrate {LSTAR} beta {beta}: TV(v6, v7) = {tv:.4f}", flush=True)
            if tv >= 0.20:
                break
        ok = [c for c in cal if c["tv_v6_v7"] >= 0.20]
        res = {"l_star": LSTAR, "steps": cal, "beta": ok[0]["beta"] if ok else None,
               "control_fails_for_all": not ok}
        (OUT / "pc_calibration.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
    elif mode == "run":
        run(sys.argv[2], float(sys.argv[3]))
        print(f"pc {sys.argv[2]} DONE", flush=True)
    elif mode == "analyse":
        from ei.models.ladder import make
        from ei.stats.bootstrap import cluster_bootstrap
        beta = float(sys.argv[2])
        res = {"beta": beta, "models": {}}
        for model in (LSTAR, "lightgbm", "patchtst"):
            R = load_runs(model, beta)
            g = make(model, SEL[model]["config"]).groups
            det = LSTAR == model or getattr(make(model, SEL[model]["config"]), "deterministic", False)
            chains = [[R[f"r1_s{c}_v{v}"] for v in range(1, 12)] for c in (0, 1)]
            seeds = [[R[f"r1_s{s}_v{v}"] for s in ((0, 1) if det else range(5))] for v in FLOOR]
            pert = [[R[f"r0p_r{r}_v{v}"] for r in range(5)] for v in FLOOR]

            def stats(idx):
                base = st.excess_instability_tv(seeds, pert, chains, g, idx)
                tvp = base["tv_retrain_pairs"]
                return base, tvp[5] - base["F"], float(np.median(tvp[:5]) - base["F"])

            base, sw, spec = stats(None)
            boot = cluster_bootstrap(lambda i: stats(i)[1], probe_vm, seed=20261205)
            bsp = cluster_bootstrap(lambda i: stats(i)[2], probe_vm, seed=20261205)
            res["models"][model] = {
                "switch_excess_tv": sw, "switch_ci95": list(boot["ci"]), "F_floor_tv": base["F"],
                "floor_usable": base["floor_usable"], "tv_retrain_pairs": base["tv_retrain_pairs"],
                "pass": bool(sw >= 0.10 and boot["ci"][0] > 0),
                "specificity_pre_switch_E": spec, "specificity_ci95": list(bsp["ci"]),
                "share_G3_v6_chain0": float(st.importance(chains[0][5])[2] / st.importance(chains[0][5]).sum()),
                "share_G3_v7_chain0": float(st.importance(chains[0][6])[2] / st.importance(chains[0][6]).sum()),
                "deterministic": det}
        (OUT / "positive_control.json").write_text(json.dumps(res, indent=1, default=float))
        print(json.dumps(res, indent=1, default=float))
