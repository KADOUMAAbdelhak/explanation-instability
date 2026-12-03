"""Azure Public Dataset V2 (VM traces, 2019): vmtable, eligibility counting, extraction (DESIGN.md §1, §14.3).

Files have no header. Column order per the dataset's schema.csv (checked at load time by `check_schema`).
Timestamps are seconds from trace start (0). 30 days = 8,640 five-minute slots.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv

VMTABLE_COLS = ["vmid", "subscriptionid", "deploymentid", "vmcreated", "vmdeleted",
                "maxcpu", "avgcpu", "p95maxcpu", "vmcategory", "vmcorecountbucket", "vmmemorybucket"]
READING_COLS = ["timestamp", "vmid", "mincpu", "maxcpu", "avgcpu"]
TRACE_S = 30 * 86400
SLOT_S = 300
N_SLOTS = TRACE_S // SLOT_S


def read_vmtable(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, header=None, names=VMTABLE_COLS)


def candidates(vmt: pd.DataFrame, t_first: int, t_last: int) -> pd.DataFrame:
    """§1 lifetime part of eligibility: created at or before trace start, not deleted before trace end."""
    return vmt[(vmt.vmcreated <= t_first) & (vmt.vmdeleted >= t_last)]


def reading_files(root: Path) -> list[Path]:
    fs = sorted(root.glob("trace_data_vm_cpu_readings_vm_cpu_readings-file-*-of-195.csv.gz"),
                key=lambda p: int(p.name.split("-file-")[1].split("-of-")[0]))
    return fs


def _stream(path: Path, block_mb: int = 64):
    ro = pacsv.ReadOptions(column_names=READING_COLS, block_size=block_mb << 20)
    co = pacsv.ConvertOptions(column_types={"timestamp": pa.int64(), "vmid": pa.string(),
                                            "mincpu": pa.float64(), "maxcpu": pa.float64(), "avgcpu": pa.float64()})
    return pacsv.open_csv(str(path), read_options=ro, convert_options=co)


def count_readings(path: Path, cand: pa.Array) -> tuple[pd.DataFrame, dict]:
    """Per candidate VM in one file: number of distinct 5-min slots, first and last slot. Plus file timestamp stats.
    Files are time slices; a slot can straddle two consecutive files only at their boundary, so the caller merges
    per-file counts with `merge_counts` (subtracts 1 when file k's last slot == file k+1's first slot)."""
    parts = []
    tmin, tmax, nrows = np.iinfo(np.int64).max, np.iinfo(np.int64).min, 0
    for batch in _stream(path):
        nrows += batch.num_rows
        ts = batch.column("timestamp")
        tmin = min(tmin, pc.min(ts).as_py()); tmax = max(tmax, pc.max(ts).as_py())
        m = pc.is_in(batch.column("vmid"), value_set=cand)
        if pc.any(m).as_py():
            sub = batch.filter(m)
            parts.append(pd.DataFrame({"vmid": sub.column("vmid").to_numpy(zero_copy_only=False),
                                       "slot": (sub.column("timestamp").to_numpy() // SLOT_S)}))
    if parts:
        df = pd.concat(parts, ignore_index=True).drop_duplicates()
        agg = df.groupby("vmid")["slot"].agg(n="size", smin="min", smax="max")
    else:
        agg = pd.DataFrame(columns=["n", "smin", "smax"])
    return agg, {"file": path.name, "rows": nrows, "ts_min": tmin, "ts_max": tmax}


def merge_counts(per_file: list[pd.DataFrame]) -> pd.Series:
    """Combine per-file (n, smin, smax) in file order into distinct-slot counts per VM."""
    total: dict = {}
    last: dict = {}
    for agg in per_file:
        for vm, n, smin, smax in agg[["n", "smin", "smax"]].itertuples(name=None):
            dup = 1 if last.get(vm) == smin else 0
            total[vm] = total.get(vm, 0) + int(n) - dup
            last[vm] = smax
    return pd.Series(total, name="n_slots", dtype=int)


def extract(path: Path, keep: pa.Array) -> pa.Table | None:
    tabs = []
    for batch in _stream(path):
        m = pc.is_in(batch.column("vmid"), value_set=keep)
        if pc.any(m).as_py():
            tabs.append(pa.Table.from_batches([batch.filter(m)]))
    return pa.concat_tables(tabs) if tabs else None
