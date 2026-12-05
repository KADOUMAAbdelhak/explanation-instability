"""Pluggable invalid-row cleaning for Bitbrains (DESIGN.md §1; AMD-P3 pending).

A rule is a predicate `df -> boolean Series` that is True for rows to treat as invalid. `apply_rule` drops those
rows before gridding, so an invalid reading becomes a missing 5-minute slot (never imputed at this stage).

AMD-3 (approved 2026-12-05): primary rule = the EAAI rule restricted to the resources this study models.
A row is invalid if CPU usage [%] is non-finite, < 0 or > 100, or Memory usage [KB] is non-finite or < 0.
Capacity is never used for validity. (EAAI's disk-write and network conditions are not applied: those resources are
not modelled.) VMs with any duplicate timestamp are excluded at eligibility (src/ei/data/bitbrains.py), not here.
Zero provisioned memory makes a row missing for the memory target only (`memory_pct`), never for CPU.
Sensitivity rule (descriptive, pre-registered): `LENIENT_RULE` keeps CPU > 100 rows as measured and treats rows with
zero CPU or memory capacity as missing (non-finite/negative CPU or memory usage still invalid).
The candidate predicates are kept for profiling (they reproduce the Stage 1 counts).
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

Rule = Callable[[pd.DataFrame], pd.Series]

NUMERIC = ["cpu_cores", "cpu_cap_mhz", "cpu_mhz", "cpu_pct", "mem_cap_kb", "mem_kb",
           "disk_r", "disk_w", "net_rx", "net_tx"]

CANDIDATES: dict[str, Rule] = {
    "nan_or_negative": lambda df: df[NUMERIC].isna().any(axis=1) | (df[NUMERIC] < 0).any(axis=1),
    "cpu_pct_gt_100": lambda df: df["cpu_pct"] > 100,
    "zero_capacity": lambda df: (df["cpu_cap_mhz"] <= 0) | (df["mem_cap_kb"] <= 0),
    "mem_gt_capacity": lambda df: df["mem_kb"] > df["mem_cap_kb"] * (1 + 1e-9),
}


def any_of(*names: str) -> Rule:
    """Union of named candidate predicates."""
    unknown = set(names) - CANDIDATES.keys()
    if unknown:
        raise KeyError(f"unknown predicates: {sorted(unknown)}")

    def rule(df: pd.DataFrame) -> pd.Series:
        m = pd.Series(False, index=df.index)
        for n in names:
            m |= CANDIDATES[n](df).fillna(True).astype(bool)
        return m

    rule.__name__ = "any_of(" + ",".join(names) + ")"
    return rule


def no_cleaning(df: pd.DataFrame) -> pd.Series:
    return pd.Series(False, index=df.index)


def _nonfinite_or_negative(x: pd.Series) -> pd.Series:
    v = pd.to_numeric(x, errors="coerce").to_numpy(dtype=float)
    return pd.Series(~np.isfinite(v) | (v < 0), index=x.index)


def EAAI_RULE(df: pd.DataFrame) -> pd.Series:
    """AMD-3 primary rule: CPU % non-finite, < 0 or > 100; memory usage non-finite or < 0."""
    cpu = pd.to_numeric(df["cpu_pct"], errors="coerce")
    return _nonfinite_or_negative(df["cpu_pct"]) | (cpu > 100).fillna(False) | _nonfinite_or_negative(df["mem_kb"])


def LENIENT_RULE(df: pd.DataFrame) -> pd.Series:
    """AMD-3 sensitivity rule: CPU > 100 kept; zero CPU or memory capacity -> missing."""
    return (_nonfinite_or_negative(df["cpu_pct"]) | _nonfinite_or_negative(df["mem_kb"])
            | (df["cpu_cap_mhz"] <= 0) | (df["mem_cap_kb"] <= 0))


def memory_pct(df: pd.DataFrame) -> pd.Series:
    """AMD-9: memory usage as % of the concurrently provisioned memory; NaN where provisioned memory is 0 (AMD-3)."""
    cap = df["mem_cap_kb"].where(df["mem_cap_kb"] > 0)
    return 100 * df["mem_kb"] / cap


def apply_rule(df: pd.DataFrame, rule: Rule) -> tuple[pd.DataFrame, dict]:
    """Drop rows the rule marks invalid. Returns the kept rows and a report."""
    m = rule(df)
    if not isinstance(m, pd.Series) or m.dtype != bool or not m.index.equals(df.index):
        raise TypeError("a cleaning rule must return a boolean Series aligned with df")
    return df.loc[~m].copy(), {"rule": getattr(rule, "__name__", str(rule)), "rows": len(df), "invalid": int(m.sum())}
