"""Design v4.1 §5.3 tuning (IMP-19): candidates from configs/phase0_search_spaces.json and rolling-origin fold rows.

candidates(model) -> [candidate 0 = default, candidates 1..20 drawn once from default_rng(seed_base + model_index)].
fold_rows(meta, d) -> (train, validation) row indices for fold cutoff day d: train = origins whose horizon ends by the end
of day d (K + 24 <= 24 d); validation = origins whose horizon lies in (d, min(d + 14, 84)] days.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SPEC_PATH = Path(__file__).resolve().parents[3] / "configs" / "phase0_search_spaces.json"


def spec() -> dict:
    return json.loads(SPEC_PATH.read_text())


def _draw(rng, kind, args):
    if kind == "logu":
        lo, hi = args
        return float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
    if kind == "u":
        lo, hi = args
        return float(rng.uniform(lo, hi))
    if kind == "fixed":  # constant, consumes no draw (AMD-19)
        (val,) = args
        return val
    if kind == "choice":
        (opts,) = args
        return opts[int(rng.integers(len(opts)))]
    raise ValueError(kind)


def candidates(model: str) -> list[dict]:
    s = spec()
    m = s["models"][model]
    rng = np.random.default_rng(s["seed_base"] + m["model_index"])
    out = [dict(m["default"])]
    for _ in range(s["n_random"]):
        c = {}
        for name, kind, *args in m["space"]:
            c[name] = _draw(rng, kind, args)
        if "patch_stride" in c:
            ps = c.pop("patch_stride")
            c = {"patch": ps[0], "stride": ps[1], **c}
        if model == "lightgbm":
            c["bagging_freq"] = 1 if c["bagging_fraction"] < 1.0 else 0
        out.append(c)
    return out


def fold_rows(meta, d: int) -> tuple[np.ndarray, np.ndarray]:
    f = spec()["folds"]
    K = meta.K.to_numpy()
    hi = min(d + f["val_days"], f["last_val_day"])
    tr = np.flatnonzero(K + 24 <= d * 24)
    va = np.flatnonzero((K >= d * 24) & (K + 24 <= hi * 24))
    return tr, va


def cutoffs() -> list[int]:
    return list(spec()["folds"]["cutoff_days"])
