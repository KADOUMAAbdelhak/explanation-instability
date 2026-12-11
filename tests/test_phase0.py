"""Tests for Phase 0 (design v4.1 §5; IMP-19): search spaces, folds, ladder models."""
import numpy as np
import pandas as pd
import pytest

from ei.pilot import pilot2 as p2
from ei.tuning.spaces import candidates, cutoffs, fold_rows, spec


@pytest.mark.parametrize("model", ["lightgbm", "dlinear", "patchtst", "ewma"])
def test_design_spaces_reproduce_pilot2_draws(model):
    c = candidates(model)
    assert c[1:] == p2.sample_configs(model)  # same seed, same draw order -> identical candidates 1..20


def test_candidate0_is_default_and_counts():
    s = spec()
    for model in s["models"]:
        c = candidates(model)
        assert len(c) == 21 and c[0] == s["models"][model]["default"]
        assert c == candidates(model)  # reproducible
    lg = candidates("lightgbm")[0]
    assert (lg["learning_rate"], lg["num_leaves"], lg["min_data_in_leaf"], lg["n_estimators"], lg["lambda_l2"]) == \
        (0.05, 31, 50, 500, 0.0)


def test_new_spaces_valid():
    for c in candidates("tft"):
        assert c["hidden"] % c["n_head"] == 0
    for c in candidates("itransformer"):
        assert c["hidden"] % c["heads"] == 0
    assert all(1e-3 <= c["alpha"] <= 10 for c in candidates("lasso")[1:])


def test_folds_cover_days_22_84_and_never_holdout():
    K = np.arange(168, 91 * 24 - 24)
    meta = pd.DataFrame({"K": K})
    assert cutoffs() == [21, 35, 49, 63, 77]
    seen = set()
    for d in cutoffs():
        tr, va = fold_rows(meta, d)
        assert (K[tr] + 24).max() == d * 24 and K[va].min() == d * 24
        assert (K[va] + 24).max() == min(d + 14, 84) * 24 and not set(tr) & set(va)
        seen |= set(va)
    hz_end = (K[sorted(seen)] + 24) // 24
    assert hz_end.max() == 84 and (K[sorted(seen)] // 24 + 1).min() == 22


def test_linear_models_fit_predict_clip():
    from ei.models.ladder import make
    rng = np.random.default_rng(0)
    X = rng.uniform(0, 50, (300, 340)); X[:, 336] = rng.integers(0, 24, 300); X[:, 337] = rng.integers(0, 7, 300)
    y = X[:, 335] * 0.8 + rng.normal(0, 1, 300)
    for name, cfg in (("lasso", {"alpha": 0.01}), ("l1q", {"alpha": 1e-4})):
        m = make(name, cfg).fit(X, y, 0)
        p = m.predict(X)
        assert p.shape == (300,) and p.min() >= 0 and p.max() <= 100 and m.deterministic


def test_ebm_amd19_features_and_space():
    from ei.models.features import ebm_features, lgbm_features
    rng = np.random.default_rng(1)
    X = rng.uniform(0, 50, (20, 340))
    F = ebm_features(X)
    assert F.shape == (20, 38)
    assert np.allclose(F[:, :32], lgbm_features(X)[:, 340:])  # group mean/max G1-G8 per channel
    assert np.allclose(F[:, 32], X[:, 167]) and np.allclose(F[:, 33], X[:, 335])  # last hour mean, p95
    assert np.allclose(F[:, 34:], X[:, 336:340])  # hour, weekday, core, memory
    # mean and p95 of G1 (last 6 h) per channel
    assert np.allclose(F[:, 0], X[:, 162:168].mean(1), atol=1e-4) and np.allclose(F[:, 16], X[:, 330:336].mean(1), atol=1e-4)
    c = candidates("ebm")
    assert c[0] == {"interactions": 10, "outer_bags": 7}
    assert all(x["outer_bags"] == 7 and x["interactions"] in (0, 5, 10) for x in c[1:])
    assert len({x["learning_rate"] for x in c[1:]}) == 20


def test_deep4_nets_run_and_calendar_series():
    torch = pytest.importorskip("torch")
    from ei.models.deep4 import DeepX, _calendar_series
    ex = torch.tensor([[23.0, 6.0, 1.0, 2.0]])
    hr, dw = _calendar_series(ex, 169)
    assert hr[0, 0] * 23 == pytest.approx(23) and hr[0, 168] * 23 == pytest.approx(23)  # 168 h = 7 days
    assert dw[0, 168] * 6 == pytest.approx(6) and dw[0, 0] * 6 == pytest.approx(6)
    assert dw[0, 1] * 6 == pytest.approx(0)  # hour 23 -> next hour is midnight of the next weekday (6 -> 0)
    x = torch.rand(3, 340) * 40
    x[:, 336] = torch.tensor([0.0, 5, 23]); x[:, 337] = torch.tensor([0.0, 3, 6]); x[:, 338:] = 2.0
    for kind in ("nbeats", "tft", "itransformer"):
        for c in candidates(kind)[:2]:
            m = DeepX(kind, c)
            from ei.models.deep4 import NormX
            net = NormX(m._net())
            assert net(x).shape == (3,)
