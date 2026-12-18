"""Leakage, range and collector tests for the weather-input forecast (18 Dec 2026).

airlume/forecast/models_met.py, airlume/collectors/openmeteo_weather.py, the new archive table.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airlume.collectors import openmeteo_weather as omw
from airlume.forecast.models_met import (MET_COLS, EnsMet, Exo, GBMMet, GBMMetSrc, QuantileRange, features_met,
                                         load_met, published_change, published_value)
from airlume.forecast.models import as_grid
from airlume.pipeline import archive

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "open_meteo_previous_runs_2026-12-15.json"
SCORED = ROOT / "data" / "features" / "lahore_met_previous_day2_2026-12-18.csv"


def synth(n_days=40, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-10-01", periods=24 * n_days, freq="h", tz="UTC")
    h = idx.tz_convert("Asia/Karachi").hour.to_numpy()
    met = pd.DataFrame({"t2m": 20 + 5 * np.sin(2 * np.pi * h / 24), "rh": 60 + rng.normal(0, 5, len(idx)),
                        "ws10": rng.random(len(idx)) * 8, "wd": rng.random(len(idx)) * 360, "precip": 0.0,
                        "cloud": rng.random(len(idx)) * 100, "ws80": rng.random(len(idx)) * 15,
                        "sw": np.clip(500 * np.sin(2 * np.pi * (h - 6) / 24), 0, None)}, index=idx)
    # AQI that depends on the weather: low wind -> high AQI
    v = 250 + 60 * np.sin(2 * np.pi * (h - 8) / 24) - 10 * met.ws10.to_numpy() + rng.normal(0, 8, len(idx))
    return pd.Series(v, index=idx), met


def published(s, every=3, lead_max=8, bias=0.0):
    lut, iss = {}, []
    for t in s.index[::every]:
        iss.append(t)
        for k in range(1, lead_max + 1):
            tt = t + pd.Timedelta(hours=k)
            if tt in s.index:
                lut[(t, tt)] = float(s[tt]) + bias
    return lut, np.array([t.tz_convert(None) for t in iss], dtype="datetime64[ns]")


def exo_for(s, met):
    pl, pi = published(s); cl, ci = published(s, every=6, lead_max=24, bias=-50)
    return Exo(met=met, portal=pl, portal_issues=pi, cams=cl, cams_issues=ci)


@pytest.mark.parametrize("cls", [GBMMet, GBMMetSrc, EnsMet])
def test_prediction_does_not_read_aqi_after_origin_or_late_issues(cls):
    s, met = synth(30); exo = exo_for(s, met)
    train_end = s.index[24 * 20]
    m = cls(exo).fit(s, train_end, [1, 6, 24])
    origin = s.index[24 * 22 + 5]
    for lead in (1, 6, 24):
        a = m.predict(s, [origin], lead)
        s2 = s.copy(); s2[s2.index > origin] = 9999.0           # rewrite the whole AQI future
        # issues made after the origin are not usable either: rewrite them too
        for d in (exo.portal, exo.cams):
            for (i, t) in list(d):
                if i > origin:
                    d[(i, t)] = -777.0
        b = m.predict(s2, [origin], lead)
        assert np.allclose(a, b, equal_nan=True), (cls.name, lead)


def test_fit_ignores_rows_after_train_end():
    s, met = synth(30); exo = exo_for(s, met)
    te = s.index[24 * 20]
    o = s.index[24 * 25:24 * 25 + 10]
    a = GBMMet(exo).fit(s, te, [6]).predict(s, o, 6)
    s2 = s.copy(); s2[s2.index > te] = 5000.0
    b = GBMMet(exo).fit(s2, te, [6]).predict(s, o, 6)
    assert np.allclose(a, b, equal_nan=True)


def test_weather_is_read_at_the_target_hour_and_not_beyond_24h():
    s, met = synth(10); g = as_grid(s)
    pos = np.array([100]); exo = Exo(met=met)
    X, names = features_met(g, pos, 6, None, exo)
    i = names.index("m_t2m")
    assert X[0, i] == pytest.approx(met.t2m.iloc[106])
    X48, _ = features_met(g, pos, 48, None, exo)          # beyond what a day-2 forecast covers: no weather
    assert np.isnan(X48[0, i])


def test_published_value_uses_latest_issue_at_or_before_origin_and_age_limit():
    t0 = pd.Timestamp("2026-12-01T00:00Z")
    lut = {(t0, t0 + pd.Timedelta(hours=4)): 100.0, (t0 + pd.Timedelta(hours=2), t0 + pd.Timedelta(hours=4)): 200.0}
    iss = np.array([t0.tz_convert(None), (t0 + pd.Timedelta(hours=2)).tz_convert(None)], dtype="datetime64[ns]")
    o = pd.DatetimeIndex([t0 + pd.Timedelta(hours=1), t0 + pd.Timedelta(hours=3)])
    v = published_value(lut, iss, o, 3 - 0, 3)            # origin+3 = 04:00 for the first, 06:00 for the second
    assert v[0] == 100.0 and np.isnan(v[1])
    v2 = published_value(lut, iss, pd.DatetimeIndex([t0 + pd.Timedelta(hours=2)]), 2, 3)
    assert v2[0] == 200.0                                   # the 02:00 issue, not the 00:00 one
    old = published_value(lut, iss, pd.DatetimeIndex([t0 + pd.Timedelta(hours=1)]), 3, 0)
    assert np.isnan(old[0])                                 # a 1-hour-old issue is refused at age limit 0
    ch = published_change({(t0, t0 + pd.Timedelta(hours=1)): 10.0, (t0, t0 + pd.Timedelta(hours=5)): 25.0},
                          iss[:1], pd.DatetimeIndex([t0]), 5, 12)
    assert ch[0] == 15.0                                    # origin hour falls back to issue + 1 h


def test_weather_helps_when_aqi_depends_on_it():
    s, met = synth(40); exo = Exo(met=met)
    te = s.index[24 * 30]
    o = s.index[24 * 31:24 * 39]
    from airlume.forecast.models import GBMLead
    y = s.reindex(o + pd.Timedelta(hours=12)).to_numpy()
    e0 = np.nanmean(np.abs(GBMLead().fit(s, te, [12]).predict(s, o, 12) - y))
    e1 = np.nanmean(np.abs(GBMMet(exo).fit(s, te, [12]).predict(s, o, 12) - y))
    assert e1 < e0


def test_range80_is_ordered_nonnegative_and_roughly_calibrated():
    s, met = synth(40); exo = Exo(met=met)
    te = s.index[24 * 30]
    o = s.index[24 * 31:24 * 39]
    m = QuantileRange(exo).fit(s, te, [6])
    lo, hi = m.predict_range(s, o, 6)
    y = s.reindex(o + pd.Timedelta(hours=6)).to_numpy()
    ok = ~np.isnan(lo)
    assert ok.all() and (lo <= hi).all() and (lo >= 0).all()
    cov = np.mean((y >= lo) & (y <= hi))
    assert 0.65 <= cov <= 0.97


def test_missing_weather_degrades_to_missing_inputs_not_errors():
    s, _ = synth(30)
    m = GBMMetSrc(Exo()).fit(s, s.index[24 * 20], [3])
    v = m.predict(s, s.index[24 * 22:24 * 22 + 3], 3)
    assert np.isfinite(v).all()


# --------------------------------------------------------------- collector and archive
def test_collector_parse_reproduces_the_scored_file_exactly():
    d = omw.parse(json.loads(FIX.read_text(encoding="utf-8")))
    f = load_met(SCORED)
    m = d.set_index("ts")[MET_COLS].join(f, rsuffix="_f", how="inner")
    assert len(m) == 24
    for c in MET_COLS:
        assert (m[c] - m[c + "_f"]).abs().max() == 0, c
    assert set(d.source) == {omw.SOURCE} and set(d.city_id) == {"PB-LHE"}


def test_collector_asks_for_day2_variables_only():
    p = omw.params(pd.Timestamp("2026-12-10").date(), pd.Timestamp("2026-12-19").date())
    assert all(v.endswith("_previous_day2") for v in p["hourly"].split(","))
    assert (p["latitude"], p["longitude"]) == omw.POINT and p["models"] == "best_match"


def test_rounding_is_half_up_like_the_scored_file():
    assert omw._q(np.array([2.25, -2.25, 2.35]), 0.1).tolist() == [2.3, -2.2, 2.4]
    assert omw._q(np.array([345.0, 355.0]), 10).tolist() == [350.0, 360.0]


def test_weather_table_round_trips_through_the_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    d = omw.parse(json.loads(FIX.read_text(encoding="utf-8")))
    archive.export("weather_forecast", d)
    archive.export("weather_forecast", d)                    # idempotent
    back = archive.load_all("weather_forecast")
    assert len(back) == 24 and list(back.columns) == archive.COLS["weather_forecast"]
    assert (tmp_path / "weather_forecast" / omw.SOURCE / "2026-12.csv").exists()


def test_scored_weather_file_is_complete_and_hourly():
    f = load_met(SCORED)
    assert len(f) == 1728 and f.index.is_monotonic_increasing
    assert (f.index[1:] - f.index[:-1] == pd.Timedelta(hours=1)).all()
    assert not f.isna().any().any()


# --------------------------------------------------------------- serving (airlume/forecast/serve.py)
from airlume.forecast import serve  # noqa: E402


def _exo_live(s, met):
    e = exo_for(s, met)
    return e


def test_serve_uses_weather_model_when_weather_is_complete():
    s, met = synth(30)
    obs = s[s.index <= s.index[-30]]                      # origin well before the end of the weather
    fc, model, skill, cap = serve.own_forecast_best(obs, None, _exo_live(s, met), hours=6)
    assert model == "gbm_met_src" and len(fc) == 6
    assert fc["lower"].notna().all() and (fc["lower"] <= fc["upper"]).all() and (fc["upper"] <= 500).all()
    assert "8 times in 10" in cap and skill is not None and skill.get("served_model") == "gbm_met_src"


def test_serve_falls_back_and_says_so_when_weather_has_a_gap():
    s, met = synth(30)
    obs = s[s.index <= s.index[-30]]
    met2 = met.copy(); met2.loc[obs.index.max() + pd.Timedelta(hours=3)] = np.nan
    fc, model, skill, cap = serve.own_forecast_best(obs, None, Exo(met=met2), hours=6)
    assert model == "gbm" and "not complete" in cap


def test_weather_covers_needs_every_hour():
    s, met = synth(5)
    o = s.index[10]
    assert serve.weather_covers(Exo(met=met), o, 24)
    assert not serve.weather_covers(Exo(met=met.drop(o + pd.Timedelta(hours=24))), o, 24)
    assert not serve.weather_covers(None, o, 24) and not serve.weather_covers(Exo(), o, 24)


def test_headline_for_served_model_claims_only_holdout_wins():
    sk = serve.load_skill(serve.SKILL_MET_PATH)
    h = serve.headline(sk, "gbm_met_src")
    wins = serve.beats_portal(sk, "gbm_met_src")
    assert all(w["diff_hi"] < 0 for w in wins)
    assert [w["lead"] for w in wins] == [1]                # 3 h and 6 h intervals include zero on the hold-out
    assert "1 h" in h and "15 scored days" in h


def test_range_caption_reports_measured_holdout_coverage():
    sk = serve.load_skill(serve.SKILL_MET_PATH)
    cap = serve.range_caption(sk)
    assert "67% to 82%" in cap and "somewhat wider" in cap and "15 scored days" in cap
    assert "not been checked" in serve.range_caption(None)


def test_exo_from_archive_reads_the_three_inputs():
    from airlume.pipeline import archive as A
    e = serve.exo_from_archive(A.load_all)
    assert e.met is not None and len(e.met) >= 1728
    assert len(e.portal) > 1000 and len(e.cams) > 1000
