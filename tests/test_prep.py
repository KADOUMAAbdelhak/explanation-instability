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


def test_eaai_rule_blocks_until_supplied():
    with pytest.raises(NotImplementedError):
        cleaning.apply_rule(_bb([[0] * 11]), cleaning.EAAI_RULE)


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
