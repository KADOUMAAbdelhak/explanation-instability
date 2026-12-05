"""Pilot dataset for Bitbrains development VMs (DESIGN.md §2, §3, §5, §11; AMD-1…8, AMD-11, AMD-13).

Everything is indexed by (vm, K) with K = origin hour from day 1 00:00 Europe/Amsterdam (no DST change in the trace).
Raw input layout: see ei.explain.shapley. Baselines (IMP-15):
- persistence: p95 of the last 288 slots (t−24 h, t];
- seasonal-naive: p95 of the 288 slots one week earlier, (t−168 h, t−144 h] (same weekday);
- EWMA: exponentially weighted mean (α = 0.3, oldest to newest) of the 7 trailing daily p95 values (t−24k h, t−24(k−1) h].
Each baseline value needs ≥ 200 observed slots in its window, else NaN.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ei.data import prep, probes
from ei.data.bitbrains import read_vm, to_grid, window_bounds
from ei.data.buckets import CORE_LABELS, KB_PER_GB, MEM_LABELS, code, core_bucket, mem_bucket_gb, static_mode
from ei.data.calendar import bitbrains_calendar, bitbrains_origin_unix
from ei.data.cleaning import EAAI_RULE

N_BACKGROUND = 64
K_DRAWS = 16
EWMA_ALPHA = 0.3
LAST_K = 91 * 24 - 24  # last origin whose horizon ends at the end of day 91


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def _p95(w: np.ndarray) -> float:
    return float(np.nanpercentile(w, 95)) if np.sum(~np.isnan(w)) >= prep.MIN_HORIZON_SLOTS else np.nan


def build(dev: list[str], root: Path) -> dict:
    s, e = window_bounds()
    t0 = bitbrains_origin_unix(1, 0)
    cal = bitbrains_calendar(t0 + np.arange(LAST_K + 1) * 3600)
    X, Y, H, meta, base, excl = [], [], [], [], [], []
    for vm in dev:
        raw = read_vm(root, vm)
        g = to_grid(raw[~EAAI_RULE(raw)], s, e, ["cpu_pct"])[0]["cpu_pct"].to_numpy(dtype=float)
        w = raw[(raw.ts >= s) & (raw.ts < s + 7 * 86400) & (raw.cpu_cores > 0) & (raw.mem_cap_kb > 0)]
        st = [code(static_mode(pd.Series(core_bucket(w.cpu_cores)), CORE_LABELS), CORE_LABELS),
              code(static_mode(pd.Series(mem_bucket_gb(w.mem_cap_kb / KB_PER_GB)), MEM_LABELS), MEM_LABELS)]
        hr = prep.hourly(g)
        for K in range(prep.CONTEXT_H, LAST_K + 1):
            x = prep.origin_inputs(hr, K)
            y = prep.horizon_p95(g, K)
            if x is None or np.isnan(y):
                excl.append({"vm": vm, "K": K, "day": K // 24 + 1,
                             "reason": "inputs" if x is None else "horizon"})
                continue
            o = 12 * K
            X.append(np.r_[x["mean"], x["p95"], cal.hour[K], cal.weekday[K], st])
            Y.append(y)
            H.append(g[o + 1:o + 289])
            ew = [_p95(g[o - 288 * k + 1:o - 288 * (k - 1) + 1]) for k in range(7, 0, -1)]
            ew = [v for v in ew if not np.isnan(v)]
            m = np.nan
            for v in ew:
                m = v if np.isnan(m) else EWMA_ALPHA * v + (1 - EWMA_ALPHA) * m
            base.append([_p95(g[o - 287:o + 1]), _p95(g[o - 2015:o - 1727]), m])
            meta.append((vm, K, K // 24 + 1, int(cal.hour[K]), x["imputed_hours"]))
    M = pd.DataFrame(meta, columns=["vm", "K", "day", "hour", "imputed_hours"])
    return {"X": np.asarray(X, dtype=np.float64), "y": np.asarray(Y), "H": np.asarray(H, dtype=np.float32),
            "meta": M, "baselines": pd.DataFrame(base, columns=["persistence", "seasonal_naive", "ewma"]),
            "excluded": pd.DataFrame(excl)}


def probes_and_background(meta: pd.DataFrame, dev: list[str]) -> tuple[np.ndarray, np.ndarray, list, np.ndarray]:
    """Primary probes (IMP-10) and background B (IMP-13): row indices into meta, plus per-probe K-draw indices into B."""
    key = {(r.vm, r.K): i for i, r in enumerate(meta.itertuples())}
    imp = meta.imputed_hours.to_numpy()
    P, log = [], []
    for vm in dev:
        sel, lg = probes.select_probes("bitbrains", vm, lambda d, h, vm=vm: (vm, (d - 1) * 24 + h) in key
                                       and imp[key[(vm, (d - 1) * 24 + h)]] == 0)
        P += [key[(vm, (d - 1) * 24 + h)] for d, h in sel]; log += lg
    P = np.array(P)
    cand = meta[(meta.day >= 8) & (meta.day <= 13)].index.difference(P)
    B = np.array(sorted(cand, key=lambda i: _h(f"bitbrains:background:{meta.vm[i]}:{meta.K[i]}"))[:N_BACKGROUND])
    draws = np.stack([np.random.default_rng(_h(f"bitbrains:kdraw:{meta.vm[i]}:{meta.K[i]}") % 2**32)
                      .choice(N_BACKGROUND, K_DRAWS, replace=False) for i in P])
    return P, B, log, draws


def load_or_build(out: Path) -> dict:
    f = out / "pilot_data.npz"
    if not f.exists():
        dev = json.loads(Path("cohorts/bitbrains_cohorts.json").read_text())["development"]
        d = build(dev, Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted")
        P, B, log, draws = probes_and_background(d["meta"], dev)
        out.mkdir(parents=True, exist_ok=True)
        np.savez(f, X=d["X"], y=d["y"], H=d["H"], P=P, B=B, draws=draws)
        d["meta"].to_parquet(out / "pilot_meta.parquet")
        d["baselines"].to_parquet(out / "pilot_baselines.parquet")
        d["excluded"].to_parquet(out / "pilot_excluded.parquet")
        pd.DataFrame(log).to_csv(out / "probe_replacements.csv", index=False)
    z = np.load(f)
    return {**{k: z[k] for k in z.files}, "meta": pd.read_parquet(out / "pilot_meta.parquet"),
            "baselines": pd.read_parquet(out / "pilot_baselines.parquet"),
            "excluded": pd.read_parquet(out / "pilot_excluded.parquet")}
