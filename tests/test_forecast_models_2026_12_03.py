"""Leakage, interval and gap tests for airlume/forecast/models.py and scoring.py."""
import numpy as np
import pandas as pd

from airlume.forecast.models import (DiurnalBlend, GBMLead, Persistence, RidgeLead,
                                     SameHourYesterday, all_models, as_grid, features)
from airlume.forecast.scoring import day_of, folds, paired, rolling_origin


def synth(n_days=40, seed=0, noise=10.0, gaps=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-10-01", periods=24 * n_days, freq="h", tz="UTC")
    h = (idx.tz_convert("Asia/Karachi").hour.to_numpy())
    v = 200 + 80 * np.sin(2 * np.pi * (h - 8) / 24) + rng.normal(0, noise, len(idx))
    s = pd.Series(v, index=idx)
    if gaps:
        s[rng.random(len(s)) < gaps] = np.nan
    return s


def wind_for(s, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"wind_speed": rng.random(len(s)) * 3, "wind_direction": rng.random(len(s)) * 360}, index=s.index)


def test_no_feature_or_prediction_uses_data_after_origin():
    s = synth(30); aux = wind_for(s)
    train_end = s.index[24 * 20]
    models = all_models()
    for m in models:
        m.fit(s, train_end, [1, 6, 24], aux)
    origin = s.index[24 * 22 + 5]
    for lead in (1, 6, 24):
        for m in models:
            a = m.predict(s, [origin], lead, aux)
            s2 = s.copy(); a2 = aux.copy()
            s2[s2.index > origin] = 9999.0          # rewrite the entire future
            a2.loc[a2.index > origin, :] = 123.0
            b = m.predict(s2, [origin], lead, a2)
            assert np.allclose(a, b, equal_nan=True), (m.name, lead)


def test_feature_matrix_unchanged_by_future_rewrite():
    s = synth(10); g = as_grid(s); aux = wind_for(s)
    pos = np.array([100, 150])
    X1, _ = features(g, pos, 12, aux)
    g2 = g.copy(); g2.iloc[151:] = -1e6
    a2 = aux.copy(); a2.iloc[151:] = 5.0
    X2, _ = features(g2, pos, 12, a2)
    assert np.allclose(X1, X2, equal_nan=True)


def test_fit_ignores_data_after_train_end():
    s = synth(30)
    train_end = s.index[24 * 20]
    a = DiurnalBlend().fit(s, train_end, [3, 12]); b_series = s.copy()
    b_series[b_series.index > train_end] = 5000.0
    b = DiurnalBlend().fit(b_series, train_end, [3, 12])
    assert np.allclose(a.profile, b.profile) and a.phi == b.phi
    r1 = RidgeLead().fit(s, train_end, [6]); r2 = RidgeLead().fit(b_series, train_end, [6])
    o = [s.index[24 * 22]]
    assert np.allclose(r1.predict(s, o, 6), r2.predict(s, o, 6))


def test_training_targets_respect_embargo():
    from airlume.forecast.models import _train_rows
    s = synth(10); g = as_grid(s); te = g.index[100]
    pos, _ = _train_rows(g, te, 12)
    assert (g.index[pos + 12] <= te).all()


def test_persistence_yesterday_values_and_missing_not_filled():
    s = synth(5, gaps=0.0)
    s.iloc[50] = np.nan
    o = [s.index[50], s.index[51]]
    assert np.isnan(Persistence().predict(s, [o[0]], 1)[0])           # missing origin stays missing
    assert Persistence().predict(s, [o[1]], 1)[0] == s.iloc[51]
    y = SameHourYesterday().predict(s, [s.index[60]], 6)[0]
    assert y == s.iloc[60 + 6 - 24]


def test_models_handle_gappy_series_and_rolling_origin_keeps_gaps_missing():
    s = synth(45, gaps=0.15); aux = wind_for(s)
    aux.iloc[::3] = np.nan
    rows = rolling_origin(s, all_models(), [1, 6, 24], aux, min_train_days=21, block_days=7)
    assert len(rows) > 100
    g = as_grid(s)
    tgt = g.reindex(rows["origin"] + pd.to_timedelta(rows["lead"], unit="h")).to_numpy()
    assert not np.isnan(tgt).any()                                   # every scored target was observed
    assert np.allclose(tgt, rows["actual"].to_numpy())
    assert not np.isnan(rows["persistence"]).any()
    assert np.isfinite(rows["ridge"].dropna()).all()


def test_folds_are_chronological_whole_days_with_training_before():
    idx = pd.date_range("2026-10-01", periods=24 * 40, freq="h", tz="UTC")
    f = folds(idx, 21, 7)
    assert f and all(a < b for a, b in f)
    assert all(f[i][1] == f[i + 1][0] for i in range(len(f) - 1))
    assert all(a.tz_convert("Asia/Karachi").hour == 0 for a, _ in f)


def test_bootstrap_interval_correctness_on_synthetic():
    rng = np.random.default_rng(3)
    days = np.repeat(np.arange(60), 24)
    actual = np.full(len(days), 100.0)
    rows = pd.DataFrame({"day": days, "actual": actual,
                         "a": actual + rng.normal(0, 5, len(days)),   # smaller error
                         "b": actual + rng.normal(0, 20, len(days))})
    r = paired(rows, "a", "b", n_boot=1000, seed=1)
    assert r["diff"] < 0 and r["diff_hi"] < 0 and r["diff_lo"] <= r["diff"] <= r["diff_hi"]
    assert r["skill_lo"] <= r["skill"] <= r["skill_hi"] and r["skill_lo"] > 0.5
    # identical models: interval contains zero (exactly zero here)
    z = paired(rows, "a", "a", n_boot=500)
    assert z["diff"] == 0 and z["diff_lo"] == 0 and z["diff_hi"] == 0


def test_bootstrap_coverage_under_null():
    """Two equally good noisy forecasters: the 95% interval for the MAE difference should contain 0 most of the time."""
    hits, trials = 0, 60
    for t in range(trials):
        rng = np.random.default_rng(100 + t)
        days = np.repeat(np.arange(30), 12)
        day_eff = np.repeat(rng.normal(0, 3, 30), 12)
        rows = pd.DataFrame({"day": days, "actual": 0.0,
                             "a": day_eff + rng.normal(0, 10, len(days)),
                             "b": day_eff + rng.normal(0, 10, len(days))})
        r = paired(rows, "a", "b", n_boot=300, seed=t)
        hits += r["diff_lo"] <= 0 <= r["diff_hi"]
    assert hits / trials >= 0.85


def test_too_few_days_gives_no_interval():
    rows = pd.DataFrame({"day": [1, 1, 2, 2], "actual": [1.0] * 4, "a": [2.0] * 4, "b": [3.0] * 4})
    r = paired(rows, "a", "b")
    assert np.isnan(r["diff_lo"]) and r["days"] == 2


def test_day_of_uses_karachi_days():
    t = pd.DatetimeIndex(["2026-10-01T18:59:00Z", "2026-10-01T19:00:00Z"])
    d = day_of(t)
    assert d[0] != d[1]
