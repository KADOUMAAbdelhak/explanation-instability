from itertools import permutations

import numpy as np
import pytest

from ei.explain import shapley as sh
from ei.explain import stability as st


def _rand(seed, k=None):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(k, sh.N_RAW)) if k else rng.normal(size=sh.N_RAW)


def test_group_layout():
    g = sh.GROUP_OF
    assert (g[162:168] == 0).all() and g[161] == 1 and (g[144:162] == 1).all() and g[143] == 2
    assert g[0] == 7 and g[23] == 7 and g[24] == 6
    assert (g[168:336] == g[:168]).all() and list(g[336:]) == [8, 8, 9, 9]
    assert np.bincount(g).tolist() == [12, 36, 48, 48, 48, 48, 48, 48, 2, 2]


def _nonlinear(Z):
    a = Z[:, sh.GROUP_OF == 0].sum(1); b = Z[:, sh.GROUP_OF == 3].mean(1); c = Z[:, 336]
    return np.tanh(a) * b + 0.5 * c**2 + a * c


def test_efficiency_sum_equals_full_minus_empty():
    x, B = _rand(0), _rand(1, 16)
    phi, v = sh.grouped_shapley(_nonlinear, x, B, sh.ALL_GROUPS)
    assert phi.sum() == pytest.approx(v[-1] - v[0], abs=1e-10)
    assert v[-1] == pytest.approx(_nonlinear(x[None])[0])
    assert v[0] == pytest.approx(_nonlinear(B).mean())


def test_dummy_groups_exactly_zero():
    x, B = _rand(2), _rand(3, 16)
    phi, _ = sh.grouped_shapley(_nonlinear, x, B, sh.ALL_GROUPS)
    unused = [1, 2, 4, 5, 6, 7, 9]
    assert (phi[unused] == 0.0).all()  # exact zeros, not approximately
    # restricting to the consumed groups (dummy axiom) gives the same values for the rest
    phi_sub, _ = sh.grouped_shapley(_nonlinear, x, B, (0, 3, 8))
    assert np.allclose(phi_sub, phi, atol=1e-12)


def test_matches_permutation_definition():
    groups = (0, 3, 8)
    x, B = _rand(4), _rand(5, 4)
    phi, v = sh.grouped_shapley(_nonlinear, x, B, groups)
    perm_phi = np.zeros(3)
    for order in permutations(range(3)):
        S = 0
        for i in order:
            perm_phi[i] += v[S | 1 << i] - v[S]
            S |= 1 << i
    assert np.allclose(phi[list(groups)], perm_phi / 6)


def test_additive_model_gets_its_own_terms():
    w = np.random.default_rng(6).normal(size=sh.N_RAW)
    f = lambda Z: Z @ w
    x, B = _rand(7), _rand(8, 16)
    phi, _ = sh.grouped_shapley(f, x, B, sh.ALL_GROUPS)
    expect = [((x - B.mean(0)) * w)[sh.GROUP_OF == g].sum() for g in range(10)]
    assert np.allclose(phi, expect)


def test_pair_metrics_drop_double_zero_and_keep_single_zero():
    a = np.array([[3.0, 2, 1, 0, 0, 0, 0, 0, 0, 0]])
    b = np.array([[3.0, 2, 0, 1, 0, 0, 0, 0, 0, 0]])
    m = st.pair_metrics(a, b, sh.HISTORY_GROUPS)
    assert m["n"] == 4  # groups 0..3 kept; 4..7 zero in both; 8, 9 not consumed
    assert m["jaccard3"] == pytest.approx(2 / 4)
    same = st.pair_metrics(a, a, sh.ALL_GROUPS)
    assert same["tau"] == 1.0 and same["jaccard3"] == 1.0 and same["l1"] == 0.0 and same["n"] == 3


def test_excess_instability_bookkeeping():
    rng = np.random.default_rng(9)
    base = rng.uniform(1, 2, size=(20, 10)) * np.arange(10, 0, -1)
    same = [base.copy() for _ in range(5)]
    chain = [base, base[:, ::-1], base]  # full reversal between consecutive versions
    r = st.excess_instability([same, same], [same, same], [chain, chain], sh.ALL_GROUPS)
    assert r["F"] == pytest.approx(0.0) and r["floor_tau"] == pytest.approx(1.0)
    assert r["tau_retrain_pairs"] == pytest.approx([-1.0, -1.0]) and r["E"] == pytest.approx(2.0)
