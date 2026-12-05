"""Pluggable invalid-row cleaning for Bitbrains (DESIGN.md §1; AMD-P3 pending).

A rule is a predicate `df -> boolean Series` that is True for rows to treat as invalid. `apply_rule` drops those
rows before gridding, so an invalid reading becomes a missing 5-minute slot (never imputed at this stage).

The authoritative rule is the EAAI manuscript's published rule, which the user will supply verbatim (AMD-P3).
Until then `EAAI_RULE` raises, so nothing downstream can silently finalise eligibility or cohorts with a guess.
The candidate predicates below are only for profiling (they reproduce the Stage 1 counts).
"""
from __future__ import annotations

from collections.abc import Callable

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


def EAAI_RULE(df: pd.DataFrame) -> pd.Series:
    raise NotImplementedError("AMD-P3 pending: the EAAI invalid-row rule has not been supplied yet")


def apply_rule(df: pd.DataFrame, rule: Rule) -> tuple[pd.DataFrame, dict]:
    """Drop rows the rule marks invalid. Returns the kept rows and a report."""
    m = rule(df)
    if not isinstance(m, pd.Series) or m.dtype != bool or not m.index.equals(df.index):
        raise TypeError("a cleaning rule must return a boolean Series aligned with df")
    return df.loc[~m].copy(), {"rule": getattr(rule, "__name__", str(rule)), "rows": len(df), "invalid": int(m.sum())}
