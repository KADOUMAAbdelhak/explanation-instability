"""Cluster bootstrap (DESIGN.md §10; AMD-14).

Azure: primary clusters = subscriptions (all VMs of a subscription resample together); sensitivity = VMs.
Bitbrains: clusters = VMs (no subscription information). Each VM's probes always resample together.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

N_BOOT = 2000


def cluster_bootstrap(stat: Callable[[np.ndarray], float], clusters, n_boot: int = N_BOOT, seed: int = 0,
                      alpha: float = 0.05) -> dict:
    """`stat(idx)` computes the statistic on the unit rows `idx` (with repeats). `clusters[i]` is unit i's cluster.
    Returns the point estimate, percentile CI and the bootstrap draws."""
    clusters = np.asarray(clusters)
    labels, inv = np.unique(clusters, return_inverse=True)
    members = [np.flatnonzero(inv == j) for j in range(len(labels))]
    rng = np.random.default_rng(seed)
    draws = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(labels), len(labels))
        draws[b] = stat(np.concatenate([members[j] for j in pick]))
    lo, hi = np.percentile(draws, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"estimate": float(stat(np.arange(len(clusters)))), "ci": (float(lo), float(hi)),
            "n_clusters": len(labels), "draws": draws}
