"""Tests for pilot 2 (design v3.2, AMD-18; IMP-17, IMP-18): TV metric, floors and E, perturbation rows, tuned EWMA,
search spaces."""
import numpy as np
import pytest

from ei.explain import stability as st
from ei.pilot import pilot2 as p2

G8 = tuple(range(8))


def test_tv_known_values():
    a = np.array([1.0, 1.0, 0, 0, 0, 0, 0, 0, 0, 0])
    b = np.array([2.0, 0.0, 0, 0, 0, 0, 0, 0, 0, 0])
    m = st.pair_metrics_vec(a, b, G8)
    assert m["n"] == 2 and m["tv"] == pytest.approx(0.5) and m["tv"] == pytest.approx(m["l1"] / 2)
    assert st.pair_metrics_vec(a, 3 * a, G8)["tv"] == pytest.approx(0.0)  # scale-free: shares are renormalised
    c = np.array([0, 0, 5.0, 0, 0, 0, 0, 0, 0, 0])
    assert st.pair_metrics_vec(a, c, G8)["tv"] == pytest.approx(1.0)  # disjoint support -> maximum 1


def test_tv_ignores_unconsumed_and_double_zero_groups():
    a = np.array([1.0, 3.0, 0, 0, 0, 0, 0, 0, 9.0, 9.0])
    b = np.array([3.0, 1.0, 0, 0, 0, 0, 0, 0, 0.0, 7.0])
    # G9, G10 not consumed by an 8-group model; G3-G8 zero in both are dropped
    assert st.pair_metrics_vec(a, b, G8)["tv"] == pytest.approx(0.5)
    assert st.pair_metrics_vec(a, b, G8)["n"] == 2


def test_tv_in_unit_interval_random():
    rng = np.random.default_rng(0)
    for _ in range(200):
        a, b = rng.exponential(size=10) * (rng.random(10) > 0.3), rng.exponential(size=10)
        tv = st.pair_metrics_vec(a, b, tuple(range(10)))["tv"]
        assert 0.0 <= tv <= 1.0 + 1e-12


def _phi(shares, n=8):
    """n probes with |φ| proportional to the given shares (signs alternate; mean |φ| keeps the shares)."""
    s = np.asarray(shares, dtype=float)
    out = np.tile(s, (n, 1))
    out[1::2] *= -1
    return out


def test_excess_instability_tv_bookkeeping():
    s0 = [0.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0]
    s1 = [0.4, 0.6, 0, 0, 0, 0, 0, 0, 0, 0]   # TV(s0, s1) = 0.1
    s2 = [0.2, 0.8, 0, 0, 0, 0, 0, 0, 0, 0]   # TV(s1, s2) = 0.2
    same = [_phi(s0)] * 5                     # seed floor 0 (deterministic)
    pert = [_phi(s0), _phi(s1), _phi(s0), _phi(s0), _phi(s0)]  # 4 of 10 pairs at 0.1 -> median 0
    pert2 = [_phi(s0), _phi(s1), _phi(s1), _phi(s1), _phi(s0)]  # 6 of 10 pairs at 0.1 -> median 0.1
    chains = [[_phi(s0), _phi(s1), _phi(s2)]] * 2
    r = st.excess_instability_tv([same, same, same], [pert, pert2, pert2], chains, G8)
    assert r["tv_seed"] == pytest.approx([0, 0, 0])
    assert r["tv_pert"] == pytest.approx([0.0, 0.1, 0.1])
    assert r["F"] == pytest.approx(0.1) and r["floor_usable"]
    assert r["tv_retrain_pairs"] == pytest.approx([0.1, 0.2])
    assert r["E"] == pytest.approx(0.15 - 0.1)
    assert r["floor_source_by_version"] == ["perturbation"] * 3


def test_floor_takes_max_of_seed_and_perturbation():
    s0 = [0.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0]
    s3 = [0.2, 0.8, 0, 0, 0, 0, 0, 0, 0, 0]   # TV 0.3 from s0
    seeds = [_phi(s0), _phi(s3), _phi(s3), _phi(s0), _phi(s3)]  # 6 of 10 pairs at 0.3 -> median 0.3
    chains = [[_phi(s0), _phi(s0)]] * 2
    r = st.excess_instability_tv([seeds] * 3, [[_phi(s0)] * 5] * 3, chains, G8)
    assert r["F"] == pytest.approx(0.3) and not r["floor_usable"] and r["E"] == pytest.approx(-0.3)
    assert r["floor_source_by_version"] == ["seed"] * 3


def test_perturb_rows_stratified_and_sized():
    rng = np.random.default_rng(1)
    vm_of_row = np.repeat(np.array(["1", "2", "3"]), [70, 33, 12])
    train = np.arange(len(vm_of_row))
    for w in (2, 7, 12):
        keep = p2.perturb_rows(train, vm_of_row, w, seed=5)
        assert set(keep) <= set(train) and len(set(keep)) == len(keep)
        for vm, n in (("1", 70), ("2", 33), ("3", 12)):
            kept = (vm_of_row[keep] == vm).sum()
            assert kept == n - int(np.floor(n / w + 0.5)) and kept > 0  # every VM stays in
        assert np.array_equal(keep, p2.perturb_rows(train, vm_of_row, w, seed=5))  # fixed seed -> same replicate
    assert not np.array_equal(p2.perturb_rows(train, vm_of_row, 2, 5), p2.perturb_rows(train, vm_of_row, 2, 6))
    sub = rng.choice(train, 50, replace=False)  # works on any training subset
    assert set(p2.perturb_rows(sub, vm_of_row, 7, 1)) <= set(sub)


def test_window_weeks_and_seeds():
    assert [p2.window_weeks(v) for v in (1, 6, 11)] == [2, 7, 12]
    assert len({p2.perturb_seed(v, r) for v in (1, 6, 11) for r in range(5)}) == 15


def test_ewma_matches_definition_and_skips_nan():
    D = np.array([[10.0, 20, 30, 40, 50, 60, 70], [np.nan, 20, np.nan, 40, 50, 60, 70], [np.nan] * 7])
    a = 0.3
    m = 10.0
    for v in D[0, 1:]:
        m = a * v + (1 - a) * m
    out = p2.ewma(D, a)
    assert out[0] == pytest.approx(m)
    m = 20.0
    for v in (40, 50, 60, 70):
        m = a * v + (1 - a) * m
    assert out[1] == pytest.approx(m) and np.isnan(out[2])


def test_search_spaces_reproducible_and_valid():
    for model in ("lightgbm", "dlinear", "patchtst", "ewma"):
        c1, c2 = p2.sample_configs(model), p2.sample_configs(model)
        assert c1 == c2 and len(c1) == 20 and len({str(c) for c in c1}) == 20
    for c in p2.sample_configs("patchtst"):
        assert c["d"] % c["heads"] == 0 and (c["patch"], c["stride"]) in {(12, 6), (16, 8), (24, 12)}
        assert 1e-4 <= c["lr"] <= 3e-3
    for c in p2.sample_configs("lightgbm"):
        assert 0.01 <= c["learning_rate"] <= 0.2 and (c["bagging_freq"] == 1) == (c["bagging_fraction"] < 1)
    assert all(0.05 <= c["alpha"] <= 0.95 for c in p2.sample_configs("ewma"))


def test_tuning_rows_respect_windows():
    import pandas as pd
    K = np.arange(168, 91 * 24 - 24)
    meta = pd.DataFrame({"K": K})
    tr, va = p2.tuning_rows(meta)
    assert (K[tr] + 24).max() == 21 * 24 and K[va].min() == 21 * 24 and (K[va] + 24).max() == 35 * 24
    assert not set(tr) & set(va)


def test_deep_configured_nets_run():
    torch = pytest.importorskip("torch")
    from ei.models.deep import Deep
    x = torch.rand(4, 2, 168) * 50
    for c in p2.sample_configs("patchtst")[:3] + p2.sample_configs("dlinear")[:2]:
        kind = "patchtst" if "d" in c else "dlinear"
        net = Deep(kind, c)._net()
        assert net(x).shape == (4,)
