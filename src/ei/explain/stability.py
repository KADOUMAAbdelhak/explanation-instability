"""Stability metrics, floors and excess instability (DESIGN.md §7).

Explanations are arrays Φ (n_probes, 10). For a pair (A, B):
- keep the groups the model consumes; drop groups that are exactly 0 in both explanations (all probes);
- global: importance I_g = mean over probes of |φ_g|; Kendall τ_b of I_A vs I_B; top-3 Jaccard (k = min(3, retained));
  L1 distance between shares I/ΣI;
- instance-level: the same per probe (on |φ|), averaged over probes (a probe where a group is 0 in both is dropped
  for that probe only).
Floor F_m (per floor version) = max(1 − τ_seed, 1 − τ_resample), τ_seed/τ_resample = median over the pairs among the
5 seeds / 5 resamples (IMP-14); F = median over floor versions. Floor τ used = min(τ_seed, τ_resample), median over
floor versions. E_m = median over consecutive version pairs of (1 − τ_retrain) − F, τ_retrain = median over chains.

Design v3.2 (AMD-18, IMP-18): headline metric TV = ½ Σ |s_a − s_b| on the retained groups (shares of mean |φ|,
renormalised; 0–1). Floor per floor version = max(seed floor, perturbation floor), each the median pairwise TV over
5 explanations on the same window; F_m = median over floor versions; E_m = median over version pairs of TV_retrain − F_m
(TV_retrain = median over chains). Floor usable if F_m ≤ 0.25. τ_b and top-3 Jaccard are secondary.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
from scipy.stats import kendalltau


def _retained(a: np.ndarray, b: np.ndarray, groups) -> np.ndarray:
    g = np.asarray(groups)
    return g[~((a[g] == 0) & (b[g] == 0))]


def _topk(v: np.ndarray, k: int) -> set:
    order = sorted(range(len(v)), key=lambda i: (-v[i], i))  # ties -> lower group index
    return set(order[:k])


def pair_metrics_vec(Ia: np.ndarray, Ib: np.ndarray, groups) -> dict:
    r = _retained(Ia, Ib, groups)
    a, b = Ia[r], Ib[r]
    n = len(r)
    if n < 2:
        tau = 1.0 if n == 1 else np.nan
    else:
        tau = kendalltau(a, b, variant="b").statistic
        if np.isnan(tau):  # a constant vector: no ranking information
            tau = 1.0 if np.allclose(a, b) else 0.0
    k = min(3, n)
    jac = len(_topk(a, k) & _topk(b, k)) / len(_topk(a, k) | _topk(b, k)) if k else np.nan
    sa, sb = a / a.sum() if a.sum() else a, b / b.sum() if b.sum() else b
    l1 = float(np.abs(sa - sb).sum())
    tv = 0.5 * l1 if (a.sum() and b.sum()) else (0.0 if n and not (a.sum() or b.sum()) else np.nan)
    return {"tau": float(tau), "jaccard3": float(jac), "l1": l1, "tv": float(tv), "n": int(n)}


def importance(Phi: np.ndarray, idx=None) -> np.ndarray:
    P = Phi if idx is None else Phi[idx]
    return np.abs(P).mean(axis=0)


def pair_metrics(PhiA: np.ndarray, PhiB: np.ndarray, groups, idx=None, instance: bool = False) -> dict:
    out = pair_metrics_vec(importance(PhiA, idx), importance(PhiB, idx), groups)
    if instance:
        rows = range(len(PhiA)) if idx is None else idx
        inst = [pair_metrics_vec(np.abs(PhiA[i]), np.abs(PhiB[i]), groups) for i in rows]
        for k in ("tau", "jaccard3", "l1", "tv"):
            out[f"inst_{k}"] = float(np.nanmean([d[k] for d in inst]))
    return out


def median_pairwise(Phis: list, groups, idx=None, key: str = "tau") -> tuple[float, float]:
    """Median over all pairs of the metric, and the mean n of compared groups."""
    ms = [pair_metrics(a, b, groups, idx) for a, b in combinations(Phis, 2)]
    return float(np.median([m[key] for m in ms])), float(np.mean([m["n"] for m in ms]))


def excess_instability(seed_sets: list, resample_sets: list, chains: list, groups, idx=None) -> dict:
    """seed_sets / resample_sets: per floor version, a list of Φ (5 each). chains: list over chains of lists of Φ per
    version (consecutive). Returns E, F, floor τ, retrain τ per pair, and n̄."""
    taus_seed, taus_res, ns = [], [], []
    for S, R in zip(seed_sets, resample_sets):
        ts, n1 = median_pairwise(S, groups, idx)
        tr, n2 = median_pairwise(R, groups, idx)
        taus_seed.append(ts); taus_res.append(tr); ns += [n1, n2]
    Fv = [max(1 - a, 1 - b) for a, b in zip(taus_seed, taus_res)]
    F = float(np.median(Fv))
    floor_tau = float(np.median([min(a, b) for a, b in zip(taus_seed, taus_res)]))
    n_versions = len(chains[0])
    tau_pairs, jac_pairs = [], []
    for v in range(n_versions - 1):
        ms = [pair_metrics(c[v], c[v + 1], groups, idx) for c in chains]
        tau_pairs.append(float(np.median([m["tau"] for m in ms])))
        jac_pairs.append(float(np.median([m["jaccard3"] for m in ms])))
        ns += [m["n"] for m in ms]
    E = float(np.median([1 - t for t in tau_pairs]) - F)
    return {"E": E, "F": F, "floor_tau": floor_tau, "tau_seed": taus_seed, "tau_resample": taus_res,
            "tau_retrain_pairs": tau_pairs, "jaccard3_retrain_pairs": jac_pairs, "n_bar": float(np.mean(ns))}


FLOOR_TV_MAX = 0.25  # AMD-18: floor usable if F_m <= 0.25 TV


def excess_instability_tv(seed_sets: list, pert_sets: list, chains: list, groups, idx=None) -> dict:
    """Design v3.2 (AMD-18). seed_sets / pert_sets: per floor version, a list of 5 Φ (same window). chains: list over
    chains of lists of Φ per version (consecutive). Returns E (TV), F, per-version floors, retrain TV per pair,
    secondary τ / Jaccard per pair, and n̄."""
    tv_seed, tv_pert, ns = [], [], []
    for S, R in zip(seed_sets, pert_sets):
        a, n1 = median_pairwise(S, groups, idx, key="tv")
        b, n2 = median_pairwise(R, groups, idx, key="tv")
        tv_seed.append(a); tv_pert.append(b); ns += [n1, n2]
    Fv = [max(a, b) for a, b in zip(tv_seed, tv_pert)]
    F = float(np.median(Fv))
    tv_pairs, tau_pairs, jac_pairs = [], [], []
    for v in range(len(chains[0]) - 1):
        ms = [pair_metrics(c[v], c[v + 1], groups, idx) for c in chains]
        tv_pairs.append(float(np.median([m["tv"] for m in ms])))
        tau_pairs.append(float(np.median([m["tau"] for m in ms])))
        jac_pairs.append(float(np.median([m["jaccard3"] for m in ms])))
        ns += [m["n"] for m in ms]
    E = float(np.median(tv_pairs) - F)
    return {"E": E, "F": F, "floor_usable": bool(F <= FLOOR_TV_MAX), "floor_by_version": Fv,
            "tv_seed": tv_seed, "tv_pert": tv_pert, "floor_source_by_version":
            ["seed" if a > b else "perturbation" for a, b in zip(tv_seed, tv_pert)],
            "tv_retrain_pairs": tv_pairs, "tau_retrain_pairs": tau_pairs, "jaccard3_retrain_pairs": jac_pairs,
            "n_bar": float(np.mean(ns))}
