"""Exact grouped Shapley with a sampled interventional baseline (DESIGN.md §3).

Raw input vector per origin (length 340), oldest hour first:
  [0:168]   hourly mean, hours 168 … 1 before the origin
  [168:336] hourly p95, same hours
  [336] hour of day, [337] weekday, [338] core bucket code, [339] memory bucket code
Groups (hours back j = 1 is the most recent hour): G1 j=1–6 · G2 j=7–24 · G3–G8 days 2–7 (j=25–48, …, 145–168) ·
G9 calendar · G10 static VM attributes.

v(S) = mean over the K background draws b_k of f(x_S ∪ b_k,¬S): positions of groups in S come from the probe x, the
rest from b_k (interventional). φ_i = Σ_{S ⊆ N∖{i}} |S|!(n−|S|−1)!/n! · (v(S∪{i}) − v(S)) over the n groups the model
consumes. Groups a model does not consume are dummies with φ = 0 exactly; computing over the consumed groups only gives
the same values for the others (the dummy axiom), at 2^n instead of 2^10 coalitions.
"""
from __future__ import annotations

from math import factorial

import numpy as np

CONTEXT_H = 168
N_RAW = 340
GROUP_NAMES = ("G1_last6h", "G2_h7_24", "G3_day2", "G4_day3", "G5_day4", "G6_day5", "G7_day6", "G8_day7",
               "G9_calendar", "G10_static")
N_GROUPS = 10
HISTORY_GROUPS = tuple(range(8))
ALL_GROUPS = tuple(range(10))
CAL_GROUPS = tuple(range(9))


def _hour_group(j: int) -> int:
    if j <= 6:
        return 0
    if j <= 24:
        return 1
    return 2 + (j - 25) // 24


def group_of_position() -> np.ndarray:
    g = np.empty(N_RAW, dtype=int)
    for i in range(CONTEXT_H):
        j = CONTEXT_H - i
        g[i] = g[CONTEXT_H + i] = _hour_group(j)
    g[336] = g[337] = 8
    g[338] = g[339] = 9
    return g


GROUP_OF = group_of_position()


def coalition_masks(groups) -> np.ndarray:
    """Boolean (2^n, N_RAW): position present in coalition S (bit b of S ↔ groups[b]). Positions of groups outside
    `groups` are always taken from the probe (they do not matter to a model that ignores them)."""
    groups = list(groups)
    n = len(groups)
    S = np.arange(2**n)[:, None]
    bits = (S >> np.arange(n)) & 1  # (2^n, n)
    m = np.ones((2**n, N_RAW), dtype=bool)
    for b, g in enumerate(groups):
        m[:, GROUP_OF == g] = bits[:, [b]].astype(bool)
    return m


def marginal_weights(n: int) -> np.ndarray:
    """w[s] = s!(n−s−1)!/n! for coalitions of size s not containing i."""
    return np.array([factorial(s) * factorial(n - s - 1) / factorial(n) for s in range(n)])


def shapley_from_v(v: np.ndarray, n: int) -> np.ndarray:
    """φ_i = Σ_{S∌i} w(|S|)·(v[S|i] − v[S]). Summing marginal differences (not W @ v) keeps φ exactly 0 for a group
    the model ignores, because then v[S|i] and v[S] are bitwise equal."""
    S = np.arange(2**n)
    size = np.array([bin(s).count("1") for s in S])
    w = marginal_weights(n)
    phi = np.empty(n)
    for i in range(n):
        lo = S[(S >> i & 1) == 0]
        phi[i] = np.sum(w[size[lo]] * (v[lo | 1 << i] - v[lo]))
    return phi


def grouped_shapley(predict, x: np.ndarray, background: np.ndarray, groups) -> tuple[np.ndarray, np.ndarray]:
    """predict: (m, N_RAW) -> (m,). x: (N_RAW,). background: (K, N_RAW) draws for this probe.
    Returns φ over all 10 groups (0 for groups not in `groups`) and v (2^n,)."""
    groups = list(groups)
    M = coalition_masks(groups)
    K = len(background)
    Z = np.where(M[:, None, :], x[None, None, :], background[None, :, :]).reshape(-1, N_RAW)
    v = predict(Z).reshape(2 ** len(groups), K).mean(axis=1)
    phi = np.zeros(N_GROUPS)
    phi[groups] = shapley_from_v(v, len(groups))
    return phi, v
