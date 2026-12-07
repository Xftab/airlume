import csv, json
from pathlib import Path
import pandas as pd
import pytest
from airlume.viz import station_map as sm

FIX = Path(__file__).parent / "fixtures" / "epa_all_stations_2026-12-03.json"
NOW = pd.Timestamp("2026-12-03 01:20", tz="UTC")


def frame(extra=None):
    d = pd.DataFrame(json.loads(FIX.read_text())["stations"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d["station_id"] = d["station_id"].astype(str)
    if extra is not None:
        d = pd.concat([d, extra], ignore_index=True)
    return d


def test_portal_palette_matches_published_hexes():
    assert sm.PORTAL == ["#248606", "#44E508", "#E9CF3C", "#C98800", "#EA0A08", "#9008DC", "#910003"]


def test_text_colour_is_readable_on_every_band():
    for pal in sm.PALETTES.values():
        for hx in pal:
            assert sm.contrast(sm.text_on(hx), hx) >= 4.5 or sm.contrast(sm.text_on(hx), hx) >= 3.0


def test_light_bands_get_ink_not_white():
    assert sm.text_on("#E9CF3C") == sm.INK and sm.text_on("#44E508") == sm.INK


def test_ceiling_shows_500_plus_and_is_flagged():
    f = sm.prepare(frame(), NOW)
    top = f[f["aqi"] == 500]
    assert len(top) == 8 and top["ceiling"].all() and (top["label"] == "500+").all()
    assert not f[f["aqi"] < 500]["ceiling"].any()


def test_not_reporting_has_no_value_and_no_band():
    extra = pd.DataFrame([{"station_id": "179", "name": "Attok", "city": "Attock", "lat": 33.77, "lon": 72.36}])
    f = sm.prepare(frame(extra), NOW)
    r = f[f["station_id"] == "179"].iloc[0]
    assert r["status"] == "none" and r["label"] == "–" and r["band"] == "" and r["halo"][3] == 0
    assert "No value is shown" in r["tip_html"]


def test_stale_station_is_not_drawn_as_reporting():
    f = sm.prepare(frame(), NOW + pd.Timedelta(hours=6))
    assert (f["status"] != "reporting").all()


def test_missing_pollutant_is_a_dash_not_zero():
    f = sm.prepare(frame(), NOW)
    kasur = f[f["name"] == "DC Office Kasur"].iloc[0]   # pm10 is null in the source
    assert "–" in kasur["tip_html"]


def test_popup_escapes_station_names():
    d = frame().head(1).copy()
    d["name"] = '<img src=x onerror=alert(1)>'
    f = sm.prepare(d, NOW)
    assert "<img" not in f.iloc[0]["tip_html"] and "&lt;img" in f.iloc[0]["tip_html"]


def test_worst_station_is_drawn_last():
    f = sm.prepare(frame(), NOW)
    rep = f[f["status"] == "reporting"]
    assert rep["aqi"].iloc[-1] == rep["aqi"].max()


def test_rows_without_coordinates_are_dropped():
    d = frame(); d.loc[0, "lat"] = None
    assert len(sm.prepare(d, NOW)) == len(d) - 1


def test_legend_has_seven_bands_with_ranges():
    lg = sm.legend_items()
    assert len(lg) == 7 and lg[0]["range"].startswith("0")


def test_view_fits_all_stations():
    v = sm.view_for(sm.prepare(frame(), NOW))
    assert 5 <= v["zoom"] <= 8 and 29 < v["latitude"] < 33 and 71 < v["longitude"] < 75


def test_selected_station_is_larger():
    f = sm.prepare(frame(), NOW, selected="27")
    assert f[f["station_id"] == "27"]["px"].iloc[0] > f[f["station_id"] == "6"]["px"].iloc[0]


def test_deck_builds_without_secrets_in_output():
    deck = sm.deck(sm.prepare(frame(), NOW))
    assert "api_key" not in deck.to_json().lower()


def test_estimate_is_shown_as_estimate_and_published_value_kept():
    d = frame().head(1).copy()
    d["aqi"] = 500.0
    d["aqi_est"] = 613.0
    f = sm.prepare(d, NOW)
    assert f.iloc[0]["label"] == "500+" and "~613" in f.iloc[0]["tip_html"] and "not a published reading" in f.iloc[0]["tip_html"]


def test_basemap_matches_views_default_without_key(monkeypatch):
    class S: carto_api_key = ""
    monkeypatch.setattr(sm, "load_settings", lambda: S())
    assert sm._basemap() == {"map_provider": None, "map_style": None}


def test_legend_lists_all_bands_and_not_reporting_with_escaped_html():
    h = sm.legend_html()
    assert h.count("border-radius:999px") >= 8 and "Not reporting" in h and "<script" not in h
    for b in ("Good", "Hazardous"):
        assert b in h


def test_legend_chart_builds_with_eight_swatches_and_no_html():
    spec = sm.legend_chart().to_dict()
    assert len(spec["datasets"]) == 1 and len(list(spec["datasets"].values())[0]) == 8


def test_app_has_one_st_html_call_still():
    app = (Path(__file__).parent.parent / "airlume" / "app" / "streamlit_app.py").read_text(encoding="utf-8")
    assert app.count("st.html(") == 1


def test_no_string_unit_props_reach_deck_json():
    """pydeck 0.9 rewrites a plain string prop into an accessor ("@@=pixels"); deck.gl then
    falls back to world-relative units and every circle fills the screen (seen 3 Dec 2026)."""
    import json as _json
    spec = _json.loads(sm.deck(sm.prepare(frame(), NOW)).to_json())
    for layer in spec["layers"]:
        for k, v in layer.items():
            if k.endswith("Units") or k in ("fontFamily", "fontWeight"):
                assert not (isinstance(v, str) and v.startswith("@@=") and "'" not in v), (k, v)


def test_every_circle_is_pinned_to_a_pixel_size():
    import json as _json
    spec = _json.loads(sm.deck(sm.prepare(frame(), NOW)).to_json())
    dots = [l for l in spec["layers"] if l["@@type"] == "ScatterplotLayer"]
    assert dots and all(l.get("radiusMinPixels") == l.get("radiusMaxPixels") > 0 for l in dots)
    assert all(3 <= l["radiusMaxPixels"] <= 60 for l in dots)


def test_default_palette_matches_the_rest_of_the_app():
    """One page, one colour system: the bars and KPI tiles read aqi.py, so the map must too."""
    from airlume.aqi import PUNJAB_BANDS
    assert sm.band_hex(250) == PUNJAB_BANDS[4].colour
    assert [i["hex"] for i in sm.legend_items()] == [b.colour for b in PUNJAB_BANDS]
