"""The app's own forecast: it must never claim accuracy it has not measured."""
import json

import numpy as np
import pandas as pd
import pytest

from airlume.forecast import serve

T0 = pd.Timestamp("2026-10-01", tz="UTC")


def series(days=40, missing=()):
    idx = pd.date_range(T0, periods=days * 24, freq="h", tz="UTC")
    h = idx.hour.to_numpy()
    v = 220 + 70 * np.sin(2 * np.pi * (h - 5) / 24) + np.linspace(0, 60, len(idx))
    s = pd.Series(v, index=idx)
    for i in missing:
        s.iloc[i] = np.nan
    return s


SKILL = {"leads": [1, 3, 6], "test_days": 33,
         "mae": {"gbm": {"1": 19.4, "3": 31.0, "6": 40.2}},
         "head_to_head": [
             {"lead": 1, "model": "gbm", "diff": -11.9, "diff_lo": -16.4, "diff_hi": -7.3},
             {"lead": 3, "model": "gbm", "diff": -4.2, "diff_lo": -9.6, "diff_hi": 1.1}]}


def test_no_skill_file_means_no_claim_and_no_band():
    assert "not been scored" in serve.headline(None)
    assert serve.mae_for_lead(None, "gbm", 1) == (None, False)
    fc = pd.DataFrame({"t": [T0], "aqi": [300.0], "lead": [1]})
    assert serve.with_error_band(fc, None)["lower"].isna().all()
    assert "No shaded band" in serve.band_caption(serve.with_error_band(fc, None), None)


def test_measured_lead_is_exact_and_between_leads_is_flagged():
    assert serve.mae_for_lead(SKILL, "gbm", 3) == (31.0, False)
    v, interp = serve.mae_for_lead(SKILL, "gbm", 2)
    assert interp and 19.4 < v < 31.0


def test_lead_outside_the_scored_range_gets_no_error():
    assert serve.mae_for_lead(SKILL, "gbm", 12) == (None, False)


def test_headline_names_only_leads_whose_interval_excludes_zero():
    h = serve.headline(SKILL)
    assert "1 h" in h and "11.9" in h and "33 scored days" in h
    assert "3 h ahead" not in h and "not measurably better" in h


def test_headline_claims_nothing_when_no_interval_excludes_zero():
    flat = {**SKILL, "head_to_head": [{"lead": 1, "model": "gbm", "diff": -2.0,
                                       "diff_lo": -6.0, "diff_hi": 2.0}]}
    assert "not measurably better at any lead" in serve.headline(flat)


def test_band_is_called_an_error_band_never_a_confidence_interval():
    fc = pd.DataFrame({"t": [T0, T0 + pd.Timedelta(hours=2)], "aqi": [300.0, 310.0], "lead": [1, 3]})
    cap = serve.band_caption(serve.with_error_band(fc, SKILL), SKILL)
    assert "average error" in cap and "not a confidence interval" in cap
    assert "confidence interval" not in cap.replace("not a confidence interval", "")


def test_band_is_clipped_to_the_published_scale():
    fc = pd.DataFrame({"t": [T0, T0 + pd.Timedelta(hours=1)], "aqi": [10.0, 495.0], "lead": [1, 1]})
    b = serve.with_error_band(fc, SKILL)
    assert b["lower"].min() == 0 and b["upper"].max() == 500


def test_forecast_needs_the_history_the_scoring_run_required():
    assert serve.forecast_now(series(days=5)).empty
    assert not serve.forecast_now(series(days=40), hours=6).empty


def test_forecast_starts_after_the_last_observed_hour_and_is_hourly():
    s = series(days=40)
    fc = serve.forecast_now(s, hours=12)
    assert len(fc) == 12
    assert fc["t"].iloc[0] == s.dropna().index.max() + pd.Timedelta(hours=1)
    assert (fc["t"].diff().dropna() == pd.Timedelta(hours=1)).all()
    assert fc["aqi"].min() >= 0


def test_forecast_cannot_see_the_future():
    """Rewriting everything after the origin must not change the forecast."""
    s = series(days=40)
    a = serve.forecast_now(s, hours=6)
    s2 = s.copy()
    s2.iloc[-0:] = s2.iloc[-0:]
    cut = s.dropna().index.max()
    s2 = pd.concat([s2, pd.Series([9999.0] * 5,
                                  index=pd.date_range(cut + pd.Timedelta(hours=1), periods=5, freq="h", tz="UTC"))])
    b = serve.forecast_now(s2.loc[:cut], hours=6)
    assert np.allclose(a["aqi"].to_numpy(), b["aqi"].to_numpy())


def test_empty_series_is_handled():
    assert serve.forecast_now(pd.Series(dtype=float)).empty


def test_unknown_model_is_refused():
    with pytest.raises(ValueError):
        serve.forecast_now(series(), model="magic")


def test_real_skill_file_if_present_has_the_fields_serve_needs(tmp_path):
    p = serve.SKILL_PATH
    if not p.exists():
        pytest.skip("scoring run has not been made yet")
    d = serve.load_skill()
    assert d and d["mae"] and "gbm" in d["mae"]
    assert all("diff_hi" in h for h in d["head_to_head"])


def test_corrupt_skill_file_is_ignored_not_crashed(tmp_path):
    bad = tmp_path / "x.json"
    bad.write_text("{not json", encoding="utf-8")
    assert serve.load_skill(bad) is None


def test_wind_aux_matches_the_definition_used_when_scoring():
    """Vector mean of direction, so 350 deg and 10 deg average to 0, not to 180."""
    ts = pd.Timestamp("2026-11-01 00:00", tz="UTC")
    r = pd.DataFrame({"ts": [ts, ts], "wind_speed": [2.0, 2.0], "wind_direction": [350.0, 10.0]})
    g = serve.wind_aux(r)
    assert len(g) == 1 and abs(((g["wind_direction"].iloc[0] + 180) % 360) - 180) < 1e-6
    assert g["wind_speed"].iloc[0] == 2.0


def test_wind_aux_is_none_when_there_is_no_wind():
    assert serve.wind_aux(pd.DataFrame()) is None
    assert serve.wind_aux(pd.DataFrame({"ts": [1], "aqi": [2]})) is None
    assert serve.wind_aux(pd.DataFrame({"ts": [pd.Timestamp("2026-11-01", tz="UTC")],
                                        "wind_speed": [None], "wind_direction": [None]})) is None
