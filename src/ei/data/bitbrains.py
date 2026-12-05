"""Bitbrains GWA-T-12 Rnd: loading and profiling (DESIGN.md §1, §14 item 1).

Raw layout: rnd/2013-{7,8,9}/<vm_id>.csv, ';'-separated, one file per VM per month.
The header says 'Timestamp [ms]' but the values are Unix seconds (verified: 1372629804 -> 2013-06-30 22:03 UTC).

This module only parses and profiles. It does not fit models or compute targets.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

MONTHS = ("2013-7", "2013-8", "2013-9")

COLUMNS = {
    "Timestamp [ms]": "ts",
    "CPU cores": "cpu_cores",
    "CPU capacity provisioned [MHZ]": "cpu_cap_mhz",
    "CPU usage [MHZ]": "cpu_mhz",
    "CPU usage [%]": "cpu_pct",
    "Memory capacity provisioned [KB]": "mem_cap_kb",
    "Memory usage [KB]": "mem_kb",
    "Disk read throughput [KB/s]": "disk_r",
    "Disk write throughput [KB/s]": "disk_w",
    "Network received throughput [KB/s]": "net_rx",
    "Network transmitted throughput [KB/s]": "net_tx",
}

SLOT_S = 300
GAP_S = 450
TZ = "Europe/Amsterdam"  # monthly files start at local midnight (1 Jul 00:03 CEST)
# Trace window in local days: day 1 = 2013-07-01, last full day with data = 2013-09-29 (day 91).
WINDOW_START = "2013-07-01"
WINDOW_END = "2013-09-30"  # exclusive


def window_bounds() -> tuple[int, int]:
    import pandas as _pd

    return (int(_pd.Timestamp(WINDOW_START, tz=TZ).timestamp()), int(_pd.Timestamp(WINDOW_END, tz=TZ).timestamp()))


def is_eligible(prof_row: dict, coverage_min: float = 0.95) -> bool:
    """Bitbrains eligibility (AMD-2, approved 2026-12-05; apply to rows kept by the AMD-P3 cleaning rule):
    first reading within the first hour of day 1, last reading within the last hour of day 91, >= 95% of 5-min slots present."""
    s, e = window_bounds()
    return prof_row["first_ts"] < s + 3600 and prof_row["last_ts"] >= e - 3600 and prof_row["slot_coverage"] >= coverage_min


EXCLUSION_ORDER = ("duplicates", "presence", "coverage", "interval", "constant_cpu")


def eligibility(raw: pd.DataFrame, rule) -> dict:
    """AMD-2 + AMD-3 eligibility of one VM, reasons checked sequentially in EXCLUSION_ORDER.
    raw = all rows of the VM (read_vm); rule = cleaning predicate. Returns {"reason": None | str, ...stats}."""
    from ei.data.cleaning import apply_rule

    s, e = window_bounds()
    out = {"reason": None, "dup_ts": int(raw["ts"].duplicated().sum())}
    kept, rep = apply_rule(raw, rule)
    out["invalid_rows"] = rep["invalid"]
    ts = kept["ts"].to_numpy()
    d = np.diff(ts)
    out.update(first_ts=int(ts[0]) if len(ts) else None, last_ts=int(ts[-1]) if len(ts) else None,
               dt_median=float(np.median(d)) if len(d) else np.nan)
    if len(kept):
        _, c = to_grid(kept, s, e, ["cpu_pct"])
        out["coverage"] = c["observed_slots"] / c["n_slots"]
    else:
        out["coverage"] = 0.0
    w = kept.loc[(kept["ts"] >= s) & (kept["ts"] < s + 7 * 86400), "cpu_pct"]
    out["cpu_nunique_days1_7"] = int(w.nunique())
    checks = {
        "duplicates": out["dup_ts"] == 0,
        "presence": len(ts) > 0 and ts[0] < s + 3600 and ts[-1] >= e - 3600,
        "coverage": out["coverage"] >= 0.95,
        "interval": abs(out["dt_median"] - SLOT_S) <= 1,
        "constant_cpu": out["cpu_nunique_days1_7"] > 1,
    }
    for r in EXCLUSION_ORDER:
        if not checks[r]:
            out["reason"] = r
            break
    return out


def to_grid(df: pd.DataFrame, t_start: int, t_end: int, value_cols: list[str]) -> tuple[pd.DataFrame, dict]:
    """Map raw readings onto the 5-minute grid [t_start, t_end).

    - Exact duplicate rows are dropped; for conflicting rows at the same timestamp the first (file order) is kept.
    - Each reading goes to the nearest slot (round((ts - t_start)/300)); if several readings fall in one slot,
      the one closest to the slot centre-point is kept.
    - No interpolation: a slot without a reading is NaN. Hence any interval > 450 s (1.5 slots) between consecutive
      readings leaves at least one empty slot, which is the §1 gap rule.
    Returns the grid (index = slot number) and counters.
    """
    n = (t_end - t_start) // SLOT_S
    raw = df[["ts", *value_cols]]
    n_exact_dup = int(raw.duplicated().sum())
    raw = raw.drop_duplicates()
    n_conflict = int(raw["ts"].duplicated().sum())
    raw = raw.drop_duplicates("ts", keep="first")
    raw = raw[(raw["ts"] >= t_start - SLOT_S // 2) & (raw["ts"] < t_end - SLOT_S // 2)]
    rel = (raw["ts"].to_numpy() - t_start) / SLOT_S
    slot = np.rint(rel).astype(int)
    dist = np.abs(rel - slot)
    tmp = raw.assign(slot=slot, dist=dist).sort_values(["slot", "dist"], kind="stable")
    n_collide = int(tmp["slot"].duplicated().sum())
    tmp = tmp.drop_duplicates("slot", keep="first")
    grid = pd.DataFrame(index=pd.RangeIndex(n, name="slot"), columns=value_cols, dtype=float)
    grid.loc[tmp["slot"].to_numpy(), value_cols] = tmp[value_cols].to_numpy(dtype=float)
    return grid, {"exact_dup": n_exact_dup, "conflict_dup": n_conflict, "slot_collisions": n_collide,
                  "observed_slots": int(grid[value_cols[0]].notna().sum()), "n_slots": int(n)}


def vm_ids(root: Path) -> list[str]:
    ids = sorted({p.stem for p in (root / "rnd" / MONTHS[0]).glob("*.csv")}, key=int)
    return ids


def read_vm(root: Path, vm_id: str) -> pd.DataFrame:
    """Concatenate the three monthly files of one VM, raw rows, sorted by timestamp (no cleaning)."""
    parts = []
    for m in MONTHS:
        p = root / "rnd" / m / f"{vm_id}.csv"
        if p.exists():
            df = pd.read_csv(p, sep=";", skipinitialspace=True)
            df.columns = [c.strip() for c in df.columns]
            df = df.rename(columns=COLUMNS)
            df["src_month"] = m
            parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df["ts"] = df["ts"].astype("int64")
    return df.sort_values("ts", kind="stable").reset_index(drop=True)


@dataclass
class InvalidCounts:
    nan_any: int
    negative_any: int
    cpu_pct_gt_100: int
    cpu_mhz_gt_cap: int
    mem_gt_cap: int
    zero_cap: int
    dup_ts: int


def invalid_counts(df: pd.DataFrame) -> InvalidCounts:
    """Candidate 'physically invalid' checks, counted only (the authoritative rule is the cited EAAI rule)."""
    num = df[list(COLUMNS.values())]
    return InvalidCounts(
        nan_any=int(num.isna().any(axis=1).sum()),
        negative_any=int((num < 0).any(axis=1).sum()),
        cpu_pct_gt_100=int((df["cpu_pct"] > 100).sum()),
        cpu_mhz_gt_cap=int((df["cpu_mhz"] > df["cpu_cap_mhz"] * (1 + 1e-9)).sum()),
        mem_gt_cap=int((df["mem_kb"] > df["mem_cap_kb"] * (1 + 1e-9)).sum()),
        zero_cap=int(((df["cpu_cap_mhz"] <= 0) | (df["mem_cap_kb"] <= 0)).sum()),
        dup_ts=int(df["ts"].duplicated().sum()),
    )


def profile_vm(df: pd.DataFrame, t0: int, t1: int) -> dict:
    """Timing profile of one VM relative to the global window [t0, t1) in Unix seconds."""
    ts = df["ts"].drop_duplicates().to_numpy()
    d = np.diff(ts)
    n_slots = (t1 - t0) // SLOT_S
    slots = np.unique((ts[(ts >= t0) & (ts < t1)] - t0) // SLOT_S)
    inv = invalid_counts(df)
    return {
        "n_rows": len(df),
        "first_ts": int(ts[0]),
        "last_ts": int(ts[-1]),
        "dt_median": float(np.median(d)) if len(d) else np.nan,
        "n_gaps_gt_450": int((d > GAP_S).sum()),
        "gap_time_gt_450_s": int(d[d > GAP_S].sum()),
        "max_gap_s": int(d.max()) if len(d) else 0,
        "slot_coverage": len(slots) / n_slots,
        "cpu_cores_nunique": int(df["cpu_cores"].nunique()),
        "mem_cap_nunique": int(df["mem_cap_kb"].nunique()),
        **{f"inv_{k}": v for k, v in inv.__dict__.items()},
    }
