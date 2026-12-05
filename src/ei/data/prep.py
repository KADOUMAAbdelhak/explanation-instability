"""Hourly inputs, horizon targets and origin eligibility (DESIGN.md §2, §3; AMD-8).

Conventions (slot = 5 min; slot 0 is at the series start, i.e. local midnight of day 1 for Bitbrains, t = 0 for Azure):
- Hourly series H[k] aggregates slots 12k+1 … 12k+12, i.e. the hour (k·1h, (k+1)·1h]. Slot 0 belongs to no hour.
- An origin at hour boundary K (time K·1h, slot 12K) uses inputs H[K-168 … K-1] (the last 168 h, up to and including
  the origin reading) and its horizon (t, t+24h] is slots 12K+1 … 12K+288 = the hours H[K … K+23].
- Percentiles: numpy linear interpolation on observed values (NaNs ignored).

AMD-8: an hourly aggregate needs >= 6 of its 12 slots; origins with > 10% missing input hours (> 16 of 168) are
excluded; remaining missing hours are forward-filled (backward-filled at the window start).
DESIGN §2: a horizon is scored only if >= 200 of its 288 slots are observed.
"""
from __future__ import annotations

import numpy as np

SLOTS_PER_HOUR = 12
CONTEXT_H = 168
HORIZON_H = 24
HORIZON_SLOTS = 288
MIN_SLOTS_PER_HOUR = 6
MAX_MISSING_INPUT_HOURS = 16  # > 10% of 168 (16.8) excluded
MIN_HORIZON_SLOTS = 200


def _hour_blocks(grid: np.ndarray) -> np.ndarray:
    g = np.asarray(grid, dtype=float)[1:]
    n_h = len(g) // SLOTS_PER_HOUR + (len(g) % SLOTS_PER_HOUR > 0)
    pad = np.full(n_h * SLOTS_PER_HOUR, np.nan)
    pad[: len(g)] = g
    return pad.reshape(n_h, SLOTS_PER_HOUR)


def hourly(grid: np.ndarray) -> dict[str, np.ndarray]:
    """Hourly mean, hourly p95 and observed-slot count; aggregates with < 6 slots are NaN."""
    b = _hour_blocks(grid)
    nobs = np.sum(~np.isnan(b), axis=1)
    ok = nobs >= MIN_SLOTS_PER_HOUR
    mean = np.full(len(b), np.nan)
    p95 = np.full(len(b), np.nan)
    if ok.any():
        mean[ok] = np.nanmean(b[ok], axis=1)
        p95[ok] = np.nanpercentile(b[ok], 95, axis=1)
    return {"mean": mean, "p95": p95, "nobs": nobs}


def horizon_p95(grid: np.ndarray, K: int) -> float:
    """Headline target at origin hour K; NaN if the horizon is incomplete or has < 200 observed slots."""
    g = np.asarray(grid, dtype=float)
    lo, hi = SLOTS_PER_HOUR * K + 1, SLOTS_PER_HOUR * K + HORIZON_SLOTS + 1
    if hi > len(g):
        return np.nan
    w = g[lo:hi]
    if np.sum(~np.isnan(w)) < MIN_HORIZON_SLOTS:
        return np.nan
    return float(np.nanpercentile(w, 95))


def _fill(x: np.ndarray) -> np.ndarray:
    x = x.copy()
    idx = np.where(~np.isnan(x), np.arange(len(x)), -1)
    np.maximum.accumulate(idx, out=idx)
    valid = idx >= 0
    x[valid] = x[idx[valid]]
    if (~valid).any() and valid.any():
        x[~valid] = x[np.argmax(valid)]
    return x


def origin_inputs(h: dict[str, np.ndarray], K: int) -> dict | None:
    """Inputs at origin hour K. None if the window is incomplete or > 16 input hours are missing.
    Returns filled mean/p95 windows (oldest first) and the number of imputed hours."""
    if K < CONTEXT_H or K > len(h["mean"]):
        return None
    m, p = h["mean"][K - CONTEXT_H:K], h["p95"][K - CONTEXT_H:K]
    miss = int(np.sum(np.isnan(m)))
    if miss > MAX_MISSING_INPUT_HOURS:
        return None
    return {"mean": _fill(m), "p95": _fill(p), "imputed_hours": miss}
