"""Engineered features shared by LightGBM, the linear rungs and EBM (no lightgbm or torch import here)."""
from __future__ import annotations

import numpy as np

from ei.explain.shapley import CONTEXT_H, GROUP_OF


def lgbm_features(X: np.ndarray) -> np.ndarray:
    """Raw input + mean and max of each history group (G1-G8) per channel."""
    hist = X[:, : 2 * CONTEXT_H]
    extra = []
    for ch in range(2):
        block = hist[:, ch * CONTEXT_H:(ch + 1) * CONTEXT_H]
        gof = GROUP_OF[:CONTEXT_H]
        for g in range(8):
            cols = block[:, gof == g]
            extra += [cols.mean(1), cols.max(1)]
    return np.column_stack([X, *extra]).astype(np.float32)
