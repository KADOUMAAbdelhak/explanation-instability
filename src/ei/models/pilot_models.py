"""Pilot models (DESIGN.md §4, §11; AMD-5a). All predict the headline scalar (CPU p95 over the next 24 h, in %) from the
raw input vector (ei.explain.shapley layout). Pilot hyperparameters are fixed defaults (IMP-16); tuning comes later.

- LightGBM (rung 3, G1–G10): engineered features computed inside the pipeline from the raw input (raw lags, calendar,
  static, plus mean and max of each history group per channel); L1 objective; no row/feature subsampling, so the fit
  is deterministic and the seed has no effect.
- DLinear (rung 1b, G1–G8): neuralforecast's SeriesDecomp (moving average, kernel 25) on each channel (hourly mean,
  hourly p95); per-channel linear maps of the seasonal and trend parts to a scalar, summed (direct scalar head).
- PatchTST (rung 5, G1–G8): neuralforecast's TSTiEncoder (channel-independent patches 16/stride 8 → 20 patches,
  3 layers, d = 64, 4 heads, FFN 128, dropout 0.1); flatten head over both channels → linear → scalar.
Deep models: per-sample instance normalisation (RevIN without affine) on the hourly-p95 history; output mapped back.
All models: predictions clipped to the target domain [0, 100] % (part of the model, so Shapley sees the clip).
Deep models: L1 loss in percentage points, AdamW lr 1e-3, batch 256, max(15 epochs, 1,500 steps), MPS.
"""
from __future__ import annotations


def make(name: str, cfg: dict | None = None):
    """Import lazily so that a LightGBM process never loads torch (OpenMP clash, see ei.models.lgbm).
    cfg = tuned configuration (pilot 2, IMP-17); None = the pilot-1 defaults (IMP-16)."""
    if name == "lightgbm":
        from ei.models.lgbm import LGBM
        return LGBM(cfg)
    from ei.models.deep import Deep
    return Deep(name, cfg)
