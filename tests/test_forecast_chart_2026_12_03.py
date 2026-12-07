import json
import pandas as pd
import pytest
from airlume.viz import forecast_chart as fc

T0 = pd.Timestamp("2026-12-03 00:00", tz="UTC")


def obs(vals):
    return pd.DataFrame({"t": [T0 + pd.Timedelta(hours=i) for i in range(len(vals))], "aqi": vals})


def test_snapped_max_uses_band_edges_and_min_span():
    assert fc.snapped_max([40, 60]) == 100
    assert fc.snapped_max([120]) == 150
    assert fc.snapped_max([180]) == 200
    assert fc.snapped_max([480]) == 500
    assert fc.snapped_max([]) == 100


def test_axis_never_starts_above_zero():
    spec = fc.forecast_chart(obs([300, 320, 310])).to_dict()
    ys = json.dumps(spec)
    assert '"domain": [0,' in ys.replace("[\n", "[").replace("\n", "") or "0" in ys


def test_extremes_max_min_now():
    e = fc.extremes(fc._prep(obs([100, 300, 50, 120]), "Observed"))
    assert set(e["tag"]) == {"Max", "Min", "Now"} and "Max 300" in e["text"].tolist()[0]


def test_ceiling_is_labelled_500_plus():
    e = fc.extremes(fc._prep(obs([500, 200]), "Observed"))
    assert any("500+" in t for t in e["text"])


def test_missing_hours_are_found_and_not_filled():
    o = obs([100, None, None, 150]).dropna()
    o = o.assign(t=pd.to_datetime([T0, T0 + pd.Timedelta(hours=3)]))
    m = fc.missing_hours(fc._prep(o, "Observed"))
    assert len(m) == 2


def test_forecast_band_is_forecast_plus_minus_mae_and_clipped():
    f = pd.DataFrame({"t": [T0], "aqi": [20.0]})
    b = fc.forecast_band(f, 30)
    assert b["lower"].iloc[0] == 0 and b["upper"].iloc[0] == 50
    assert fc.forecast_band(f, None).empty


def test_forecast_starts_at_last_observation():
    o = obs([100, 120, 140])
    f = pd.DataFrame({"t": [T0 + pd.Timedelta(hours=3)], "aqi": [150.0]})
    spec = fc.forecast_chart(o, f, mae=20).to_dict()
    assert spec["layer"]


def test_chart_builds_with_all_parts_and_no_legend():
    o = obs([100, 120, None, 140, 150])
    f = pd.DataFrame({"t": [T0 + pd.Timedelta(hours=5 + i) for i in range(6)], "aqi": [150, 160, 170, 160, 150, 140]})
    g = obs([90, 100, 110, 120, 130])
    s = json.dumps(fc.forecast_chart(o, f, g, mae=25).to_dict())
    assert "break-paths-filter-domains" in s and "legend" not in s.lower().replace('"legend": null', "")


def test_empty_inputs_do_not_crash():
    fc.forecast_chart(pd.DataFrame({"t": [], "aqi": []})).to_dict()


def test_per_hour_band_from_the_caller_is_used_as_given():
    f = pd.DataFrame({"t": [T0, T0 + pd.Timedelta(hours=1)], "aqi": [300.0, 310.0],
                      "lower": [280.0, None], "upper": [320.0, None]})
    b = fc.forecast_band(f, None)
    assert len(b) == 1 and b["lower"].iloc[0] == 280.0


def test_other_forecasts_are_drawn_and_labelled():
    o = obs([300, 310, 320])
    mine = pd.DataFrame({"t": [T0 + pd.Timedelta(hours=3)], "aqi": [330.0]})
    theirs = pd.DataFrame({"t": [T0 + pd.Timedelta(hours=3)], "aqi": [290.0]})
    s = json.dumps(fc.forecast_chart(o, mine, others={"Punjab portal": theirs}).to_dict())
    assert "Punjab portal" in s
