"""Leakage and interface checks for the v3 forecast candidate (2026-12-25)."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")

from airlume.forecast.models_met import MET_COLS, Exo  # noqa: E402
from airlume.forecast.models_v3 import EXTRA, EnsV3, features_v3  # noqa: E402

IDX = pd.date_range("2026-10-08", periods=24 * 30, freq="h", tz="UTC")


def _series(seed=0):
    r = np.random.default_rng(seed)
    h = IDX.hour.to_numpy()
    return pd.Series(220 + 60 * np.cos(2 * np.pi * h / 24) + r.normal(0, 12, len(IDX)), index=IDX)


def _exo(seed=1):
    r = np.random.default_rng(seed)
    return Exo(met=pd.DataFrame(r.normal(10, 3, (len(IDX), len(MET_COLS))), index=IDX, columns=MET_COLS))


END = IDX[24 * 26]


def test_a_forecast_does_not_change_when_everything_after_the_origin_changes():
    s, exo = _series(), _exo()
    m = EnsV3(exo).fit(s, END, [1, 6, 24])
    origins = IDX[24 * 26 + 1: 24 * 26 + 4]
    t = s.copy(); t[t.index > origins[-1]] = 9999.0
    for lead in (1, 6, 24):
        np.testing.assert_allclose(m.predict(s, origins, lead), m.predict(t, origins, lead))


def test_fitting_ignores_every_target_after_the_training_end():
    s, exo = _series(), _exo()
    t = s.copy(); t[t.index > END] = 0.0
    o = IDX[24 * 20: 24 * 20 + 5]
    np.testing.assert_allclose(EnsV3(exo).fit(s, END, [3]).predict(s, o, 3), EnsV3(exo).fit(t, END, [3]).predict(s, o, 3))


def test_weather_after_the_target_hour_is_never_read():
    s, exo = _series(), _exo()
    pos, lead = np.array([400, 401]), 6
    a = features_v3(s, pos, lead, None, exo)
    late = exo.met.copy(); late.iloc[401 + lead + 1:] = 1e6
    np.testing.assert_allclose(a, features_v3(s, pos, lead, None, Exo(met=late)), equal_nan=True)


def test_mean_weather_covers_the_hours_between_origin_and_target():
    s, exo = _series(), _exo()
    X = features_v3(s, np.array([300]), 3, None, exo)
    assert X[0, X.shape[1] - len(EXTRA)] == pytest.approx(exo.met["ws10"].iloc[301:304].mean())


def test_no_value_at_the_origin_gives_no_forecast():
    s, exo = _series(), _exo()
    m = EnsV3(exo).fit(s, END, [1])
    t = s.copy(); t.iloc[24 * 27] = np.nan
    assert np.isnan(m.predict(t, [IDX[24 * 27]], 1)[0])


def test_too_little_history_gives_no_forecast():
    s = _series()
    assert np.isnan(EnsV3(_exo()).fit(s, IDX[20], [1]).predict(s, [IDX[30]], 1)[0])


def _rows(shift):
    from scripts.forecast_v3_2026_12_25 import DAILY, LEADS, NEW
    r = np.random.default_rng(3)
    out = []
    for lead in LEADS:
        for d in pd.date_range("2026-12-26", periods=28):
            a = r.normal(300, 50, 20)
            e = r.normal(0, 20, 20)
            out.append(pd.DataFrame({"day": d, "lead": lead, "actual": a, DAILY: a + e, NEW: a + e * shift.get(lead, 0.7)}))
    return pd.concat(out)


def test_the_planned_rule_adopts_only_an_overall_gain_with_no_lead_made_worse():
    from scripts.forecast_v3_2026_12_25 import decide
    assert decide(_rows({}))["adopt"] is True
    assert decide(_rows({k: 1.0 for k in (1, 3, 6, 12, 24)}))["adopt"] is False
    assert decide(_rows({1: 1.5, 3: .3, 6: .3, 12: .3, 24: .3}))["adopt"] is False
