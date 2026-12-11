"""Model ladder of design v4.1 §5 (IMP-19). Every model predicts the scalar target (CPU p95 over the next 24 h, in %)
from the raw input vector (ei.explain.shapley layout, 340 values) and clips its output to [0, 100] %.

Non-torch rungs (this module never imports torch; LightGBM must not share a process with torch):
- lasso (rung 1): sklearn Lasso (squared loss + L1) on standardised engineered features;
- l1q (rung 1): sklearn QuantileRegressor (pinball loss, tau = 0.95, L1 penalty, HiGHS) on the same features;
- ebm (rung 2): interpret ExplainableBoostingRegressor on the compact 38-feature set of AMD-19 (library objective, rmse);
- lightgbm (rung 3): ei.models.lgbm.LGBM.
Engineered features = the LightGBM pipeline features (raw input + mean and max of each history group per channel),
computed inside the model from the raw input (§4.2). Torch rungs are in ei.models.deep4.

make(name, cfg): cfg = a configuration from ei.tuning.spaces (None = candidate 0, the default).
"""
from __future__ import annotations

import numpy as np

from ei.models.features import ebm_features, lgbm_features

TORCH_MODELS = ("dlinear", "patchtst", "nbeats", "tft", "itransformer")
ALL_GROUPS = tuple(range(10))


class _Std:
    def fit(self, F):
        self.mu, self.sd = F.mean(0), F.std(0)
        self.sd[self.sd < 1e-9] = 1.0
        return self

    def __call__(self, F):
        return (F - self.mu) / self.sd


class Linear:
    """kind = 'lasso' (default alpha 1.0, sklearn) or 'l1q' (default alpha 1.0, sklearn; quantile 0.95). Deterministic."""
    groups = ALL_GROUPS
    deterministic = True

    def __init__(self, kind: str, cfg: dict | None = None):
        self.name, self.kind, self.cfg = kind, kind, dict(cfg or {})

    def fit(self, X, y, seed: int = 0):
        from sklearn.linear_model import Lasso, QuantileRegressor
        F = lgbm_features(X).astype(np.float64)
        self.std = _Std().fit(F)
        a = self.cfg.get("alpha", 1.0)
        m = (Lasso(alpha=a, max_iter=20000) if self.kind == "lasso"
             else QuantileRegressor(quantile=0.95, alpha=a, solver="highs"))
        self.m = m.fit(self.std(F), y)
        self.steps = -1
        return self

    def predict(self, Z):
        return np.clip(self.m.predict(self.std(lgbm_features(Z).astype(np.float64))), 0.0, 100.0)


EBM_DEFAULTS = {"interactions": 10, "outer_bags": 7}  # AMD-19 candidate 0: interpret 0.7.8 defaults otherwise


class EBM:
    """interpret ExplainableBoostingRegressor; stochastic (bagging, validation split), so the seed floor applies."""
    name = "ebm"
    groups = ALL_GROUPS
    deterministic = False

    def __init__(self, cfg: dict | None = None):
        self.cfg = {**EBM_DEFAULTS, **(cfg or {})}

    def fit(self, X, y, seed: int = 0):
        from interpret.glassbox import ExplainableBoostingRegressor
        self.m = ExplainableBoostingRegressor(**self.cfg, random_state=seed).fit(ebm_features(X), y)
        self.steps = -1
        return self

    def predict(self, Z):
        return np.clip(self.m.predict(ebm_features(Z)), 0.0, 100.0)


def make(name: str, cfg: dict | None = None):
    """Lazy imports: a LightGBM process never loads torch."""
    if name == "lightgbm":
        from ei.models.lgbm import LGBM
        m = LGBM(cfg)
        m.deterministic = m.params.get("bagging_fraction", 1.0) >= 1.0 and m.params.get("feature_fraction", 1.0) >= 1.0
        return m
    if name in ("lasso", "l1q"):
        return Linear(name, cfg)
    if name == "ebm":
        return EBM(cfg)
    if name in TORCH_MODELS:
        from ei.models.deep4 import make_deep
        return make_deep(name, cfg)
    raise ValueError(name)
