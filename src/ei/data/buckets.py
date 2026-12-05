"""Static VM attributes (DESIGN.md §3 G10; AMD-6, AMD-13).

Azure publishes bucket labels only: cores {2, 4, 8, 24, >24}, memory GB {2, 4, 8, 32, 64, >64}.
AMD-13: a Bitbrains exact value maps to the smallest label >= the value (above the largest edge -> ">…").
AMD-6: Bitbrains static attributes = per-VM mode over days 1–7 (ties -> smaller bucket), then frozen.
Models use the ordinal code (position in the label list).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CORE_EDGES = (2, 4, 8, 24)
CORE_LABELS = ("2", "4", "8", "24", ">24")
MEM_EDGES_GB = (2, 4, 8, 32, 64)
MEM_LABELS = ("2", "4", "8", "32", "64", ">64")
KB_PER_GB = 1024**2


def _bucket(x, edges, labels) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    idx = np.searchsorted(np.asarray(edges, dtype=float), x, side="left")  # first edge >= x
    out = np.asarray(labels, dtype=object)[np.minimum(idx, len(labels) - 1)]
    out[np.isnan(x)] = None
    return out


def core_bucket(cores) -> np.ndarray:
    return _bucket(cores, CORE_EDGES, CORE_LABELS)


def mem_bucket_gb(gb) -> np.ndarray:
    return _bucket(gb, MEM_EDGES_GB, MEM_LABELS)


def code(label: str, labels) -> int:
    return list(labels).index(str(label))


def static_mode(labels: pd.Series, order) -> str:
    """Most frequent label; ties broken toward the smaller bucket."""
    vc = labels.dropna().value_counts()
    if vc.empty:
        raise ValueError("no valid rows to take a mode from")
    top = vc[vc == vc.max()].index
    return min(top, key=lambda s: list(order).index(s))
