"""Stage 2 pilot analysis (DESIGN.md §11 outputs 1–2, go/kill rule). Reads artifacts/pilot/runs/*/*.npz only.

Outputs: results/summary/stage2/pilot_summary.json, pilot_accuracy.csv, pilot_stability_pairs.csv,
pilot_timings.csv, pilot_excluded_by_vm.csv, pilot_excluded_by_day.csv.
CIs: VM-cluster bootstrap, 2,000 resamples (each VM's 4 probes together), percentile 95%.
Go: for at least one model, E ≥ 0.10 and CI lower bound > 0. Kill: E < 0.10 for all three, or the floor used has
τ < 0.6 for all three. Otherwise neither rule fires (reported as such).
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.explain import stability as st
from ei.pilot.data import load_or_build
from ei.stats.bootstrap import cluster_bootstrap

A = Path(os.environ["EI_ARTIFACTS"]) / "pilot"
OUT = Path("results/summary/stage2"); OUT.mkdir(parents=True, exist_ok=True)
d = load_or_build(A)
meta, y, H, P = d["meta"], d["y"], d["H"], d["P"]
probe_vm = meta.vm.to_numpy()[P]
MODELS = {"lightgbm": tuple(range(10)), "dlinear": tuple(range(8)), "patchtst": tuple(range(8))}
FLOOR = (1, 6, 11)


def load(model, tag):
    return np.load(A / "runs" / model / f"{tag}.npz")


def pinball(q, h, tau=0.95):
    diff = h - q[:, None]
    return np.nanmean(np.maximum(tau * diff, (tau - 1) * diff), axis=1)


summary, acc_rows, pair_rows, time_rows = {"models": {}}, [], [], []
for model, groups in MODELS.items():
    runs = {f.stem: np.load(f) for f in sorted((A / "runs" / model).glob("*.npz"))}
    if len(runs) != 46:
        raise SystemExit(f"{model}: only {len(runs)}/46 runs")
    chains = [[runs[f"r1_s{c}_v{v}"]["phi"] for v in range(1, 12)] for c in (0, 1)]
    seeds = [[runs[f"r1_s{s}_v{v}"]["phi"] for s in range(5)] for v in FLOOR]
    res = [[runs[f"r0b_r{r}_v{v}"]["phi"] for r in range(5)] for v in FLOOR]
    base = st.excess_instability(seeds, res, chains, groups)
    # VM-cluster bootstrap of E
    boot = cluster_bootstrap(lambda idx: st.excess_instability(seeds, res, chains, groups, idx)["E"], probe_vm,
                             seed=20261205)
    # Jaccard side by side (floor and retrain on top-3 Jaccard, descriptive)
    jac_seed = [st.median_pairwise(S, groups, key="jaccard3")[0] for S in seeds]
    jac_res = [st.median_pairwise(R, groups, key="jaccard3")[0] for R in res]
    for v in range(10):
        for c in (0, 1):
            m = st.pair_metrics(chains[c][v], chains[c][v + 1], groups, instance=True)
            pair_rows.append({"model": model, "chain": c, "pair": f"v{v + 1}-v{v + 2}", **m})
    E, lo, hi = base["E"], *boot["ci"]
    summary["models"][model] = {
        "E": E, "E_ci95": [lo, hi], "F_floor": base["F"], "floor_tau_used": base["floor_tau"],
        "floor_usable(tau>=0.6)": base["floor_tau"] >= 0.6, "tau_seed_by_floor_version": base["tau_seed"],
        "tau_resample_by_floor_version": base["tau_resample"], "tau_retrain_pairs_median_over_chains": base["tau_retrain_pairs"],
        "median_1_minus_tau_retrain": float(np.median([1 - t for t in base["tau_retrain_pairs"]])),
        "jaccard3_retrain_pairs": base["jaccard3_retrain_pairs"], "jaccard3_seed_by_floor_version": jac_seed,
        "jaccard3_resample_by_floor_version": jac_res, "n_bar": base["n_bar"],
        "mean_abs_phi_by_group_v1_chain0": np.abs(chains[0][0]).mean(0).round(4).tolist(),
        "mean_abs_phi_by_group_v11_chain0": np.abs(chains[0][10]).mean(0).round(4).tolist(),
        "groups_exactly_zero_all_probes_v11_chain0": [g for g in range(10) if (chains[0][10][:, g] == 0).all()],
        "efficiency_max_abs_error": float(max(np.abs(r["phi"].sum(1) - (r["v_full"] - r["v_empty"])).max() for r in runs.values())),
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

# baselines on the same evaluation rows (chain-independent)
bl = d["baselines"]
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

# go / kill (DESIGN §11)
m = summary["models"]
go = [k for k, s in m.items() if s["E"] >= 0.10 and s["E_ci95"][0] > 0]
kill_E = all(s["E"] < 0.10 for s in m.values())
kill_floor = all(not s["floor_usable(tau>=0.6)"] for s in m.values())
summary["go_models"] = go
summary["outcome"] = "GO" if go else ("KILL" if (kill_E or kill_floor) else "NEITHER (no go, no kill)")
summary["kill_reasons"] = {"E<0.10_all": kill_E, "floor_tau<0.6_all": kill_floor}

# excluded origins (AMD-8 i) over the whole trace
ex = d["excluded"]
ex.groupby(["vm", "reason"]).size().unstack(fill_value=0).to_csv(OUT / "pilot_excluded_by_vm.csv")
ex.groupby(["day", "reason"]).size().unstack(fill_value=0).to_csv(OUT / "pilot_excluded_by_day.csv")
summary["excluded_origins"] = {"admissible": int(len(meta)), "excluded": int(len(ex)),
                               "by_reason": ex.reason.value_counts().to_dict()}

ACC.to_csv(OUT / "pilot_accuracy.csv", index=False)
pd.DataFrame(pair_rows).to_csv(OUT / "pilot_stability_pairs.csv", index=False)
pd.DataFrame(time_rows).to_csv(OUT / "pilot_timings.csv", index=False)
(OUT / "pilot_summary.json").write_text(json.dumps(summary, indent=1, default=float))
print(json.dumps({k: {kk: m[k][kk] for kk in ("E", "E_ci95", "F_floor", "floor_tau_used", "n_bar", "median_1_minus_tau_retrain")}
                  for k in m}, indent=1, default=float))
print(json.dumps(summary["accuracy_row_weighted_over_versions"], indent=1))
print("OUTCOME:", summary["outcome"], "go:", go, summary["kill_reasons"])
