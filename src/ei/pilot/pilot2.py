"""Pilot 2 (design v3.2, AMD-18; IMP-17, IMP-18): tuning spaces and rows, the data-perturbation floor, tuned EWMA.

Development cohort only. Row selections index the pilot dataset (ei.pilot.data); K = origin hour from day 1 00:00.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT

N_CONFIGS = 20
TUNE_TRAIN_LAST_DAY = 21  # train: horizon ends by the end of day 21
TUNE_VAL_DAYS = (22, 35)  # validate: horizon inside days 22–35
SEARCH_SEED = 20261205
MODEL_INDEX = {"lightgbm": 0, "dlinear": 1, "patchtst": 2, "ewma": 3}


def tuning_rows(meta: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    K = meta.K.to_numpy()
    tr = np.flatnonzero(K + 24 <= TUNE_TRAIN_LAST_DAY * 24)
    va = np.flatnonzero((K >= (TUNE_VAL_DAYS[0] - 1) * 24) & (K + 24 <= TUNE_VAL_DAYS[1] * 24))
    return tr, va


def _logu(rng, lo, hi):
    return float(np.exp(rng.uniform(np.log(lo), np.log(hi))))


def _pick(rng, opts):
    return opts[int(rng.integers(len(opts)))]


def sample_configs(model: str, n: int = N_CONFIGS) -> list[dict]:
    """IMP-17 search spaces; drawn once from a fixed RNG, so the list is reproducible."""
    rng = np.random.default_rng(SEARCH_SEED + MODEL_INDEX[model])
    out = []
    for _ in range(n):
        if model == "lightgbm":
            c = {"learning_rate": _logu(rng, 0.01, 0.2), "num_leaves": _pick(rng, [15, 31, 63, 127]),
                 "min_data_in_leaf": _pick(rng, [20, 50, 100, 200]), "n_estimators": _pick(rng, [200, 500, 1000]),
                 "lambda_l2": _logu(rng, 1e-3, 10.0), "feature_fraction": _pick(rng, [0.6, 0.8, 1.0]),
                 "bagging_fraction": _pick(rng, [0.7, 0.85, 1.0])}
            c["bagging_freq"] = 1 if c["bagging_fraction"] < 1.0 else 0
        elif model == "dlinear":
            c = {"lr": _logu(rng, 1e-4, 3e-3), "weight_decay": _logu(rng, 1e-5, 1e-1),
                 "batch": _pick(rng, [128, 256, 512]), "kernel": _pick(rng, [13, 25, 49]), "epochs": _pick(rng, [15, 30])}
        elif model == "patchtst":
            ps = _pick(rng, [(12, 6), (16, 8), (24, 12)])
            c = {"lr": _logu(rng, 1e-4, 3e-3), "weight_decay": _logu(rng, 1e-5, 1e-1), "batch": _pick(rng, [128, 256]),
                 "patch": ps[0], "stride": ps[1], "d": _pick(rng, [32, 64, 128]), "layers": _pick(rng, [2, 3, 4]),
                 "heads": _pick(rng, [4, 8]), "dropout": _pick(rng, [0.0, 0.1, 0.2]), "epochs": _pick(rng, [15, 30])}
        elif model == "ewma":
            c = {"alpha": float(rng.uniform(0.05, 0.95))}
        else:
            raise ValueError(model)
        out.append(c)
    return out


def window_weeks(version: int) -> int:
    """w for a version's expanding window: refit day / 7 (versions 1, 6, 11 -> 2, 7, 12)."""
    return REFIT[version - 1] // 7


def perturb_rows(train_idx: np.ndarray, vm_of_row: np.ndarray, w: int, seed: int) -> np.ndarray:
    """Data-perturbation replicate (AMD-18, IMP-18): within each VM, drop round(n_vm / w) of its training origins,
    uniformly without replacement; every VM keeps the rest. Returns the kept row indices (sorted)."""
    rng = np.random.default_rng(seed)
    vms = vm_of_row[train_idx]
    keep = []
    for vm in sorted(np.unique(vms), key=str):
        rows = train_idx[vms == vm]
        n_drop = int(np.floor(len(rows) / w + 0.5))
        drop = rng.choice(len(rows), n_drop, replace=False) if n_drop else np.array([], dtype=int)
        keep.append(np.delete(rows, drop))
    return np.sort(np.concatenate(keep))


def perturb_seed(version: int, r: int) -> int:
    return 8000 + 100 * version + r


def ewma(D7: np.ndarray, alpha: float) -> np.ndarray:
    """EWMA (oldest to newest) of the 7 trailing daily p95 values, skipping NaN days (IMP-15); NaN if all missing."""
    m = np.full(len(D7), np.nan)
    for k in range(D7.shape[1]):
        v = D7[:, k]
        ok = ~np.isnan(v)
        first = ok & np.isnan(m)
        m = np.where(first, v, np.where(ok, alpha * v + (1 - alpha) * m, m))
    return m


def daily7(out: Path) -> np.ndarray:
    """The 7 trailing daily p95 values per pilot origin (oldest first; NaN if < 200 slots observed), cached."""
    f = out / "pilot_daily7.npy"
    if f.exists():
        return np.load(f)
    from ei.data.bitbrains import read_vm, to_grid, window_bounds
    from ei.data.cleaning import EAAI_RULE
    from ei.pilot.data import _p95
    meta = pd.read_parquet(out / "pilot_meta.parquet")
    dev = json.loads(Path("cohorts/bitbrains_cohorts.json").read_text())["development"]
    root = Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted"
    s, e = window_bounds()
    D = np.full((len(meta), 7), np.nan)
    vm_rows = meta.groupby("vm").indices
    for vm in dev:
        raw = read_vm(root, vm)
        g = to_grid(raw[~EAAI_RULE(raw)], s, e, ["cpu_pct"])[0]["cpu_pct"].to_numpy(dtype=float)
        for i in vm_rows.get(vm, []):
            o = 12 * int(meta.K[i])
            D[i] = [_p95(g[o - 288 * k + 1:o - 288 * (k - 1) + 1]) for k in range(7, 0, -1)]
    np.save(f, D)
    return D
