"""Pilot-2 analysis (design v3.2 §7, §11; AMD-18; IMP-18). Reads artifacts/pilot2/runs/*/*.npz only.

Outputs in results/summary/stage2_pilot2/: pilot2_summary.json, pilot2_accuracy.csv, pilot2_stability_pairs.csv,
pilot2_floors.csv, pilot2_timings.csv.
E_m (TV) = median over consecutive version pairs of TV_retrain − F_m; F_m = median over floor versions 1, 6, 11 of
max(seed floor, perturbation floor). CI: VM-cluster bootstrap, 2,000 resamples, percentile 95% (each VM's 4 probes
together). Go (pre-declared, final): for at least one model, E ≥ 0.10 TV, CI lower bound > 0 AND F_m ≤ 0.25 TV.
Kill otherwise. The VM bootstrap (R0b) is a descriptive diagnostic only. Accuracy is reported, not used in go/kill.
"""
import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain import stability as st
from ei.pilot import pilot2 as p2
from ei.pilot.data import load_or_build
from ei.stats.bootstrap import cluster_bootstrap

A = Path(os.environ["EI_ARTIFACTS"])
OUT = Path("results/summary/stage2_pilot2"); OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A / "pilot")
meta, y, H, P = d["meta"], d["y"], d["H"], d["P"]
probe_vm = meta.vm.to_numpy()[P]
MODELS = {"lightgbm": tuple(range(10)), "dlinear": tuple(range(8)), "patchtst": tuple(range(8))}
FLOOR = (1, 6, 11)
SEL = json.loads((OUT / "tuning_selected.json").read_text())
MRE, FLOOR_MAX = 0.10, st.FLOOR_TV_MAX


def pinball(q, h, tau=0.95):
    diff = h - q[:, None]
    return np.nanmean(np.maximum(tau * diff, (tau - 1) * diff), axis=1)


def pairwise(Phis, groups, key):
    return float(np.median([st.pair_metrics(a, b, groups)[key] for a, b in combinations(Phis, 2)]))


summary, acc_rows, pair_rows, floor_rows, time_rows = {"models": {}}, [], [], [], []
for model, groups in MODELS.items():
    runs = {f.stem: np.load(f) for f in sorted((A / "pilot2" / "runs" / model).glob("*.npz"))}
    if len(runs) != 61:
        raise SystemExit(f"{model}: only {len(runs)}/61 runs")
    chains = [[runs[f"r1_s{c}_v{v}"]["phi"] for v in range(1, 12)] for c in (0, 1)]
    seeds = [[runs[f"r1_s{s}_v{v}"]["phi"] for s in range(5)] for v in FLOOR]
    pert = [[runs[f"r0p_r{r}_v{v}"]["phi"] for r in range(5)] for v in FLOOR]
    vmb = [[runs[f"r0b_r{r}_v{v}"]["phi"] for r in range(5)] for v in FLOOR]
    base = st.excess_instability_tv(seeds, pert, chains, groups)
    boot = cluster_bootstrap(lambda idx: st.excess_instability_tv(seeds, pert, chains, groups, idx)["E"], probe_vm,
                             seed=20261205)
    for i, v in enumerate(FLOOR):
        for name, S in (("seed", seeds[i]), ("perturbation", pert[i]), ("vm_bootstrap_diagnostic", vmb[i])):
            floor_rows.append({"model": model, "version": v, "set": name, **{k: pairwise(S, groups, k)
                               for k in ("tv", "tau", "jaccard3")}})
    for v in range(10):
        for c in (0, 1):
            m = st.pair_metrics(chains[c][v], chains[c][v + 1], groups, instance=True)
            pair_rows.append({"model": model, "chain": c, "pair": f"v{v + 1}-v{v + 2}", **m})
    lo, hi = boot["ci"]
    E = base["E"]
    fr = pd.DataFrame([r for r in floor_rows if r["model"] == model])
    summary["models"][model] = {
        "E_tv": E, "E_ci95": [lo, hi], "F_floor_tv": base["F"], "floor_usable(F<=0.25)": base["floor_usable"],
        "floor_by_version": dict(zip(FLOOR, base["floor_by_version"])),
        "floor_source_by_version": dict(zip(FLOOR, base["floor_source_by_version"])),
        "tv_seed_by_floor_version": base["tv_seed"], "tv_perturbation_by_floor_version": base["tv_pert"],
        "tv_retrain_pairs_median_over_chains": base["tv_retrain_pairs"],
        "median_tv_retrain": float(np.median(base["tv_retrain_pairs"])), "n_bar": base["n_bar"],
        "secondary": {"tau_retrain_pairs": base["tau_retrain_pairs"], "jaccard3_retrain_pairs": base["jaccard3_retrain_pairs"],
                      "median_tau_retrain": float(np.median(base["tau_retrain_pairs"])),
                      "median_jaccard3_retrain": float(np.median(base["jaccard3_retrain_pairs"])),
                      "tau_seed_by_floor_version": fr[fr.set == "seed"].tau.tolist(),
                      "tau_perturbation_by_floor_version": fr[fr.set == "perturbation"].tau.tolist(),
                      "jaccard3_seed_by_floor_version": fr[fr.set == "seed"].jaccard3.tolist(),
                      "jaccard3_perturbation_by_floor_version": fr[fr.set == "perturbation"].jaccard3.tolist()},
        "vm_bootstrap_diagnostic": {"tv_by_floor_version": fr[fr.set == "vm_bootstrap_diagnostic"].tv.tolist(),
                                    "tau_by_floor_version": fr[fr.set == "vm_bootstrap_diagnostic"].tau.tolist(),
                                    "jaccard3_by_floor_version": fr[fr.set == "vm_bootstrap_diagnostic"].jaccard3.tolist(),
                                    "median_tv": float(fr[fr.set == "vm_bootstrap_diagnostic"].tv.median())},
        "mean_abs_phi_by_group_v1_chain0": np.abs(chains[0][0]).mean(0).round(4).tolist(),
        "mean_abs_phi_by_group_v11_chain0": np.abs(chains[0][10]).mean(0).round(4).tolist(),
        "efficiency_max_abs_error": float(max(np.abs(r["phi"].sum(1) - (r["v_full"] - r["v_empty"])).max() for r in runs.values())),
        "tuned_config": SEL[model],
    }
    for tag, r in runs.items():
        time_rows.append({"model": model, "tag": tag, "version": int(r["version"]), "n_train": int(r["n_train"]),
                          "fit_s": float(r["fit_s"]), "shap_s": float(r["shap_s"]), "steps": int(r["steps"])})
    for v in range(1, 12):
        ev = runs[f"r1_s0_v{v}"]["eval_idx"]
        for c in (0, 1):
            pr = runs[f"r1_s{c}_v{v}"]["pred_eval"]
            acc_rows.append({"model": model, "chain": c, "version": v, "n": len(ev),
                             "p95_mae": float(np.mean(np.abs(pr - y[ev]))), "pinball95": float(np.mean(pinball(pr, H[ev])))})

# baselines on the same evaluation rows; EWMA with the tuned alpha
bl = d["baselines"][["persistence", "seasonal_naive"]].copy()
bl["ewma_tuned"] = p2.ewma(p2.daily7(A / "pilot"), SEL["ewma"]["config"]["alpha"])
for v in range(1, 12):
    ev = np.flatnonzero(((meta.K >= REFIT[v - 1] * 24) & (meta.K + 24 <= (REFIT[v - 1] + 7) * 24)).to_numpy())
    for b in bl.columns:
        q = bl[b].to_numpy()[ev]; ok = ~np.isnan(q)
        acc_rows.append({"model": b, "chain": -1, "version": v, "n": int(ok.sum()),
                         "p95_mae": float(np.mean(np.abs(q[ok] - y[ev][ok]))), "pinball95": float(np.mean(pinball(q[ok], H[ev][ok])))})
ACC = pd.DataFrame(acc_rows)
w = ACC.groupby("model").apply(lambda g: pd.Series({"p95_mae": np.average(g.p95_mae, weights=g.n),
                                                    "pinball95": np.average(g.pinball95, weights=g.n)}), include_groups=False)
summary["accuracy_row_weighted_over_versions"] = w.round(4).to_dict("index")
summary["ewma_alpha_tuned"] = SEL["ewma"]["config"]["alpha"]

m = summary["models"]
go = [k for k, s in m.items() if s["E_tv"] >= MRE and s["E_ci95"][0] > 0 and s["floor_usable(F<=0.25)"]]
summary["go_models"] = go
summary["outcome"] = "GO" if go else "KILL"
summary["rule"] = "GO: some model with median E >= 0.10 TV, CI lower bound > 0 and F_m <= 0.25 TV; else KILL"

ACC.to_csv(OUT / "pilot2_accuracy.csv", index=False)
pd.DataFrame(pair_rows).to_csv(OUT / "pilot2_stability_pairs.csv", index=False)
pd.DataFrame(floor_rows).to_csv(OUT / "pilot2_floors.csv", index=False)
pd.DataFrame(time_rows).to_csv(OUT / "pilot2_timings.csv", index=False)
(OUT / "pilot2_summary.json").write_text(json.dumps(summary, indent=1, default=float))
print(json.dumps({k: {kk: m[k][kk] for kk in ("E_tv", "E_ci95", "F_floor_tv", "floor_usable(F<=0.25)",
                                              "floor_source_by_version", "median_tv_retrain", "n_bar")} for k in m},
                 indent=1, default=float))
print(json.dumps(summary["accuracy_row_weighted_over_versions"], indent=1))
print("OUTCOME:", summary["outcome"], "go:", go)
