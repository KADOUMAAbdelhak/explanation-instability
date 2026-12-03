"""Identity-hash cohort assignment (DESIGN.md §1).

Rule: h(vm) = int(SHA-256(f"{corpus}:{vm_id}"), 16). VMs are ranked by h ascending among ELIGIBLE VMs.
- Bitbrains: development = lowest 50; confirmatory = all remaining eligible.
- Azure: development = lowest 20; confirmatory = next 500 (all remaining if fewer).
The corpus prefix keeps the two corpora's orderings independent. Pure function of the ID: no data values used.
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterable


def vm_hash(corpus: str, vm_id: str) -> int:
    return int(hashlib.sha256(f"{corpus}:{vm_id}".encode()).hexdigest(), 16)


def rank_by_hash(corpus: str, vm_ids: Iterable[str]) -> list[str]:
    ids = list(vm_ids)
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate VM IDs")
    return sorted(ids, key=lambda v: (vm_hash(corpus, v), v))


def assign(corpus: str, eligible: Iterable[str], n_dev: int, n_conf: int | None) -> dict[str, list[str]]:
    ranked = rank_by_hash(corpus, eligible)
    if len(ranked) < n_dev:
        raise ValueError(f"only {len(ranked)} eligible VMs, need {n_dev} for development")
    dev = ranked[:n_dev]
    rest = ranked[n_dev:]
    conf = rest if n_conf is None else rest[:n_conf]
    return {"development": dev, "confirmatory": conf}
