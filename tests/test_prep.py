import numpy as np
import pandas as pd
import pytest

from ei.config import BITBRAINS_R1_REFIT_DAYS
from ei.data import buckets, calendar, cleaning, prep, probes
from ei.stats.bootstrap import cluster_bootstrap


# --- cleaning (AMD-P3 pluggable) ---
def _bb(rows):
    cols = cleaning.NUMERIC
    return pd.DataFrame(rows, columns=["ts", *cols])


def test_cleaning_predicates_and_apply():
    df = _bb([[0, 2, 100, 50, 50, 10, 5, 0, 0, 0, 0],
              [300, 2, 100, 120, 120, 10, 5, 0, 0, 0, 0],   # cpu% > 100
              [600, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],          # zero capacity
              [900, 2, 100, 50, 50, 10, 11, 0, 0, 0, 0],    # mem > cap
              [1200, 2, 100, -1, 50, 10, 5, 0, 0, 0, 0]])   # negative
    assert cleaning.CANDIDATES["cpu_pct_gt_100"](df).tolist() == [False, True, False, False, False]
    kept, rep = cleaning.apply_rule(df, cleaning.any_of("cpu_pct_gt_100", "zero_capacity"))
    assert kept["ts"].tolist() == [0, 900, 1200] and rep["invalid"] == 2
    kept, _ = cleaning.apply_rule(df, cleaning.any_of(*cleaning.CANDIDATES))
    assert kept["ts"].tolist() == [0]
    kept, rep = cleaning.apply_rule(df, cleaning.no_cleaning)
    assert len(kept) == 5 and rep["invalid"] == 0



def test_cleaning_rejects_bad_predicate():
    with pytest.raises(TypeError):
        cleaning.apply_rule(_bb([[0] * 11]), lambda d: d["ts"])


# --- calendar (AMD-4, AMD-12) ---
def test_bitbrains_calendar_local_time():
    t = calendar.bitbrains_origin_unix(1, 2)
    assert t == 1372636800  # 2013-07-01 02:00 CEST = 00:00 UTC
    c = calendar.bitbrains_calendar([t, calendar.bitbrains_origin_unix(91, 23)])
    assert c["day"].tolist() == [1, 91] and c["hour"].tolist() == [2, 23]
    assert c["weekday"].iloc[0] == 0  # 1 Jul 2013 was a Monday


def test_azure_calendar_trace_clock():
    c = calendar.azure_calendar([0, 3_599, 3_600, 86_400 * 6 + 7_200, 2_591_400])
    assert c["day"].tolist() == [1, 1, 1, 7, 30]
    assert c["hour"].tolist() == [0, 0, 1, 2, 23]
    assert c["weekday"].tolist() == [1, 1, 1, 0, 2]
    assert calendar.azure_origin_t(8, 14) == 7 * 86_400 + 14 * 3_600


# --- buckets (AMD-13, AMD-6) ---
def test_bucket_mapping_smallest_label_ge_value():
    assert buckets.core_bucket([1, 2, 3, 4, 6, 8, 16, 24, 32]).tolist() == ["2", "2", "4", "4", "8", "8", "24", "24", ">24"]
    assert buckets.mem_bucket_gb([0.5, 2, 2.01, 16, 32, 63.9, 64, 128]).tolist() == ["2", "2", "4", "32", "32", "64", "64", ">64"]


def test_static_mode_ties_to_smaller():
    s = pd.Series(["4", "8", "8", "4", None])
    assert buckets.static_mode(s, buckets.CORE_LABELS) == "4"
    assert buckets.code(">24", buckets.CORE_LABELS) == 4


# --- prep (AMD-8, §2) ---
def test_hourly_aggregation_and_min_slots():
    g = np.r_[np.nan, np.arange(12.0), np.r_[np.arange(5.0), [np.nan] * 7]]
    h = prep.hourly(g)
    assert h["nobs"].tolist() == [12, 5]
    assert h["mean"][0] == 5.5 and np.isnan(h["mean"][1])
    assert h["p95"][0] == pytest.approx(np.percentile(np.arange(12.0), 95))


def test_horizon_p95_alignment_and_min_obs():
    n = 12 * 200 + 1
    g = np.arange(n, dtype=float)
    K = 170
    assert prep.horizon_p95(g, K) == pytest.approx(np.percentile(g[12 * K + 1: 12 * K + 289], 95))
    g2 = g.copy()
    g2[12 * K + 1: 12 * K + 90] = np.nan  # 199 observed
    assert np.isnan(prep.horizon_p95(g2, K))
    assert np.isnan(prep.horizon_p95(g, 190))  # horizon runs past the end


def test_origin_inputs_missing_rule_and_fill():
    h = {"mean": np.arange(200.0), "p95": np.arange(200.0)}
    assert prep.origin_inputs(h, 167) is None
    h["mean"][10:26] = np.nan  # 16 missing inside window of K=180 (hours 12..179)
    o = prep.origin_inputs(h, 180)
    assert o["imputed_hours"] == 14 and not np.isnan(o["mean"]).any()
    assert o["mean"][-1] == 179 and o["mean"][0] == 26  # hours 12..25 missing at window start -> back-filled from hour 26
    h["mean"][26:30] = np.nan
    assert prep.origin_inputs(h, 180) is None  # 18 missing > 16


# --- probes (§5, AMD-8 ii) ---
def test_probe_selection_rule():
    p, log = probes.select_probes("azure", "vm1", lambda d, h: True)
    assert len(p) == 4 and len({d for d, _ in p}) == 4 and sorted(h for _, h in p) == [2, 8, 14, 20]
    assert all(8 <= d <= 13 for d, _ in p) and log == []
    assert probes.select_probes("azure", "vm1", lambda d, h: True)[0] == p  # deterministic
    bad = p[0]
    p2, log2 = probes.select_probes("azure", "vm1", lambda d, h: (d, h) != bad)
    assert bad not in p2 and len(p2) == 4 and log2[0]["skipped_day"] == bad[0]
    p3, log3 = probes.select_probes("azure", "vm1", lambda d, h: h != 2)
    assert len(p3) == 3 and any(e.get("no_admissible_day") for e in log3)


# --- bootstrap (AMD-14) and schedule (AMD-1) ---
def test_cluster_bootstrap_resamples_whole_clusters():
    x = np.array([0.0, 0.0, 10.0, 10.0])
    r = cluster_bootstrap(lambda i: x[i].mean(), ["a", "a", "b", "b"], n_boot=500, seed=1)
    assert r["estimate"] == 5.0 and r["n_clusters"] == 2
    assert set(np.round(r["draws"], 6)) <= {0.0, 5.0, 10.0}


def test_bitbrains_schedule():
    assert BITBRAINS_R1_REFIT_DAYS[0] == 14 and BITBRAINS_R1_REFIT_DAYS[-1] == 84


# --- AMD-3 cleaning and eligibility ---
def test_eaai_rule_and_lenient_rule():
    df = _bb([[0, 2, 100, 50, 50, 10, 5, 0, 0, 0, 0],
              [300, 2, 100, 120, 120, 10, 5, 0, 0, 0, 0],      # cpu% > 100: EAAI invalid, lenient kept
              [600, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],             # zero capacity: EAAI kept, lenient invalid
              [900, 2, 100, 50, 50, 10, 11, 0, 0, 0, 0],       # mem > cap: valid under both
              [1200, 2, 100, 50, -1, 10, 5, 0, 0, 0, 0],       # cpu% < 0
              [1500, 2, 100, 50, np.nan, 10, 5, 0, 0, 0, 0],   # cpu% NaN
              [1800, 2, 100, 50, np.inf, 10, 5, 0, 0, 0, 0],   # cpu% inf
              [2100, 2, 100, 50, 50, 10, -5, 0, 0, 0, 0],      # mem < 0
              [2400, 2, 100, 50, 100, 10, 5, -9, 0, 0, 0]])    # cpu% == 100 valid; disk ignored
    assert cleaning.EAAI_RULE(df).tolist() == [False, True, False, False, True, True, True, True, False]
    assert cleaning.LENIENT_RULE(df).tolist() == [False, False, True, False, True, True, True, True, False]
    mp = cleaning.memory_pct(df)
    assert mp.iloc[0] == 50 and np.isnan(mp.iloc[2])


def _vm(n_days=91, dup=False, const=False, step=300, drop=None):
    from ei.data.bitbrains import window_bounds
    s, e = window_bounds()
    ts = np.arange(s, e, step)
    rng = np.random.default_rng(0)
    cpu = np.full(len(ts), 5.0) if const else rng.uniform(0, 50, len(ts))
    df = pd.DataFrame({"ts": ts, "cpu_cores": 2, "cpu_cap_mhz": 100.0, "cpu_mhz": cpu, "cpu_pct": cpu,
                       "mem_cap_kb": 10.0, "mem_kb": 5.0, "disk_r": 0.0, "disk_w": 0.0, "net_rx": 0.0, "net_tx": 0.0})
    if drop is not None:
        df = df.drop(df.index[drop])
    if dup:
        df = pd.concat([df, df.iloc[[5]]]).sort_values("ts", kind="stable").reset_index(drop=True)
    return df


def test_bitbrains_eligibility_sequential_reasons():
    from ei.data.bitbrains import eligibility
    assert eligibility(_vm(), cleaning.EAAI_RULE)["reason"] is None
    assert eligibility(_vm(dup=True), cleaning.EAAI_RULE)["reason"] == "duplicates"
    assert eligibility(_vm(drop=slice(0, 20)), cleaning.EAAI_RULE)["reason"] == "presence"
    assert eligibility(_vm(drop=slice(1000, 3000)), cleaning.EAAI_RULE)["reason"] == "coverage"
    assert eligibility(_vm(const=True), cleaning.EAAI_RULE)["reason"] == "constant_cpu"
    v = _vm(); v.loc[100:1500, "cpu_pct"] = 150.0  # removed by EAAI rule -> coverage loss
    assert eligibility(v, cleaning.EAAI_RULE)["reason"] == "coverage"
    assert eligibility(v, cleaning.LENIENT_RULE)["reason"] is None


def test_bitbrains_eligibility_interval():
    from ei.data.bitbrains import eligibility
    assert eligibility(_vm(step=301), cleaning.EAAI_RULE)["reason"] is None
    r = eligibility(_vm(step=305), cleaning.EAAI_RULE)
    assert r["coverage"] >= 0.95 and r["reason"] == "interval"
