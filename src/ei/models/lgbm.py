"""LightGBM pilot model (rung 3). Never import torch in the same process: with torch loaded first, LightGBM's
multi-threaded fit segfaults on this machine (two OpenMP runtimes; checked 2026-12-05). See pilot_models docstring."""
from __future__ import annotations

import lightgbm as lgb
import numpy as np

from ei.explain.shapley import CONTEXT_H, GROUP_OF


def lgbm_features(X: np.ndarray) -> np.ndarray:
    hist = X[:, : 2 * CONTEXT_H]
    extra = []
    for ch in range(2):
        block = hist[:, ch * CONTEXT_H:(ch + 1) * CONTEXT_H]
        gof = GROUP_OF[:CONTEXT_H]
        for g in range(8):
            cols = block[:, gof == g]
            extra += [cols.mean(1), cols.max(1)]
    return np.column_stack([X, *extra]).astype(np.float32)


LGBM_PARAMS = {"objective": "l1", "learning_rate": 0.05, "num_leaves": 31, "min_data_in_leaf": 50, "n_estimators": 500,
               "deterministic": True, "force_row_wise": True, "num_threads": 8, "verbose": -1}


class LGBM:
    """cfg overrides LGBM_PARAMS (pilot 2: tuned configuration, IMP-17). bagging_fraction < 1 needs bagging_freq."""
    name = "lightgbm"
    groups = tuple(range(10))

    def __init__(self, cfg: dict | None = None):
        self.params = {**LGBM_PARAMS, **(cfg or {})}
        if self.params.get("bagging_fraction", 1.0) < 1.0:
            self.params.setdefault("bagging_freq", 1)

    def fit(self, X, y, seed: int):
        self.m = lgb.LGBMRegressor(**self.params, random_state=seed).fit(lgbm_features(X), y)
        return self

    def predict(self, Z):
        return np.clip(self.m.predict(lgbm_features(Z)), 0.0, 100.0)  # target domain (IMP-16)


