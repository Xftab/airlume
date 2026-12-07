"""Contracts against the two libraries that fail silently (3 Dec 2026).

Both faults this file guards shipped and broke a view without raising anything:

1. pydeck 0.9.3 rewrites a plain string prop into a data accessor. `radius_units="pixels"`
   became `"radiusUnits": "@@=pixels"`, deck.gl looked for a `pixels` field, found none, fell
   back to world-relative units, and every circle grew to fill the screen. The same rewrite hit
   `get_alignment_baseline="bottom"` in `viz/layers.py` (-> `"@@=bottom"`). The general rule,
   checked here for every layer in `airlume/viz`, is that an accessor must name a field the
   layer's own data actually carries; a literal must be quoted (`"'bottom'"`) so pydeck emits it
   as a literal.

2. Altair 6.3 / Vega-Lite accepts an unknown mark or axis option at `.to_dict()` time and then
   renders blank (`paintOrder`, a dict `tickCount`). `.to_dict()` is therefore not proof. Every
   chart here is pushed through `vl_convert`, the same Vega-Lite build the app renders with, so
   a spec that cannot draw fails the test.

No Streamlit import: the app module is not importable without streamlit installed, and these are
contracts with pydeck and Vega-Lite, not with the app.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from airlume.aqi import PUNJAB_BANDS
from airlume.pipeline.registry import Registry
from airlume.viz import coverage as cov_mod
from airlume.viz import forecast_chart as fc_mod
from airlume.viz import layers as layers_mod
from airlume.viz import station_map as sm
from airlume.viz import trend_chart as tc_mod
from airlume.viz import views as views_mod

# Same fixture and clock as tests/test_station_map_2026_12_03.py (tests/ is not a package, so
# the loader is repeated rather than imported).
FIX = Path(__file__).parent / "fixtures" / "epa_all_stations_2026-12-03.json"
NOW = pd.Timestamp("2026-12-03 01:20", tz="UTC")


def frame() -> pd.DataFrame:
    d = pd.DataFrame(json.loads(FIX.read_text())["stations"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d["station_id"] = d["station_id"].astype(str)
    return d


# Coarse grid: this file is about the JSON pydeck emits, not about coverage numbers.
COV_STEP = 0.06

# Props that are a literal value in deck.gl, never a per-row lookup. An accessor here is the
# exact fault that shipped. The field-existence check below is the general guard; this list
# makes the common cases fail with a clearer message.
LITERAL_ONLY = {
    "radiusUnits", "lineWidthUnits", "widthUnits", "sizeUnits", "elevationUnits",
    "fontFamily", "fontWeight", "characterSet", "billboard", "wordBreak",
}


# ------------------------------------------------------------------ fixtures
@pytest.fixture(scope="module")
def prepared() -> pd.DataFrame:
    return sm.prepare(frame(), NOW)


@pytest.fixture(scope="module")
def stations() -> pd.DataFrame:
    d = frame()[["station_id", "name", "lat", "lon", "aqi"]].copy()
    d["stale"] = False
    d["wind_speed"] = 2.0
    d["wind_direction"] = 90.0
    return d


@pytest.fixture(scope="module")
def cities() -> pd.DataFrame:
    return pd.DataFrame([
        {"city_id": "PB-LHE", "name": "Lahore", "lat": 31.52, "lon": 74.33, "aqi": 320.0},
        {"city_id": "PB-FSD", "name": "Faisalabad", "lat": 31.42, "lon": 73.08, "aqi": None},
    ])


@pytest.fixture(scope="module")
def cov_frame(registry: Registry) -> pd.DataFrame:
    return cov_mod.coverage(registry, step_deg=COV_STEP)


def _all_layers(prepared, stations, cities, cov_frame, registry) -> dict:
    """Every pdk.Layer and every layer inside every pdk.Deck that airlume/viz builds."""
    rec = cov_mod.recommend_station(cov_frame, registry.stations_in("PB-LHE"), candidates=20)
    out = {
        "layers.station_columns": layers_mod.station_columns(stations),
        "layers.city_dots": layers_mod.city_dots(cities),
        "layers.wind_arrows": layers_mod.wind_arrows(stations),
        "layers.labels": layers_mod.labels(stations),
        "layers.labels(size=11)": layers_mod.labels(cities, size=11),
        "coverage.coverage_layer": cov_mod.coverage_layer(cov_frame),
        "coverage.recommendation_layer": cov_mod.recommendation_layer(rec),
    }
    for i, lay in enumerate(sm.layers_for(prepared)):
        out[f"station_map.layers_for[{i}]"] = lay
    for i, lay in enumerate(sm.layers_for(prepared, wind=False)):
        out[f"station_map.layers_for(no wind)[{i}]"] = lay
    sel = sm.prepare(frame(), NOW, selected=str(frame().iloc[0]["station_id"]))
    for i, lay in enumerate(sm.layers_for(sel)):
        out[f"station_map.layers_for(selected)[{i}]"] = lay
    decks = {
        "views.deck_stations_3d": views_mod.deck_stations_3d(stations, wind=True),
        "views.deck_stations_3d(no wind)": views_mod.deck_stations_3d(stations),
        "views.deck_city_overview": views_mod.deck_city_overview(cities),
        "station_map.deck": sm.deck(prepared),
    }
    for name, deck in decks.items():
        for i, spec in enumerate(json.loads(deck.to_json())["layers"]):
            out[f"{name}[{i}]"] = spec
    return {k: v for k, v in out.items() if v is not None}


def _spec(layer) -> dict:
    return layer if isinstance(layer, dict) else json.loads(layer.to_json())


# ------------------------------------------------------------------ pydeck
def test_every_accessor_names_a_field_the_data_carries(prepared, stations, cities, cov_frame, registry):
    """The shipped bug, generalised: a literal string pydeck turned into a lookup on a field
    that does not exist. deck.gl raises nothing; it silently uses its own default."""
    bad = []
    for name, layer in _all_layers(prepared, stations, cities, cov_frame, registry).items():
        spec = _spec(layer)
        rows = spec.get("data") or []
        cols = set(rows[0]) if isinstance(rows, list) and rows and isinstance(rows[0], dict) else set()
        for key, value in spec.items():
            if not (isinstance(value, str) and value.startswith("@@=")):
                continue
            missing = [f for f in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", value[3:]) if f not in cols]
            if missing:
                bad.append(f"{name} [{spec.get('@@type')}] {key}={value!r} -> no field {missing}")
    assert not bad, "string literal silently became a data accessor:\n  " + "\n  ".join(bad)


def test_literal_only_props_are_never_accessors(prepared, stations, cities, cov_frame, registry):
    bad = []
    for name, layer in _all_layers(prepared, stations, cities, cov_frame, registry).items():
        spec = _spec(layer)
        for key in LITERAL_ONLY & set(spec):
            if isinstance(spec[key], str) and spec[key].startswith("@@="):
                bad.append(f"{name} {key}={spec[key]!r}")
    assert not bad, "unit/font props must be literals, not accessors: " + ", ".join(bad)


def test_station_map_circles_are_pinned_to_a_pixel_size(prepared):
    """Every circle on the portal-style map has a fixed on-screen size, so no zoom can turn a
    station bubble into a screen-filling disc. Pinned with the numeric min/max props, never with
    radius_units."""
    spec = json.loads(sm.deck(prepared).to_json())
    dots = [l for l in spec["layers"] if l["@@type"] == "ScatterplotLayer"]
    assert dots, "no ScatterplotLayer in the station map"
    for l in dots:
        lo, hi = l.get("radiusMinPixels"), l.get("radiusMaxPixels")
        assert isinstance(lo, (int, float)) and isinstance(hi, (int, float)), l
        assert lo == hi > 0, f"circle not pinned: min={lo} max={hi}"
        assert 3 <= hi <= 60, f"pinned radius {hi}px is off-screen-scale"
        if l.get("stroked"):
            assert l.get("lineWidthMinPixels") == l.get("lineWidthMaxPixels") > 0, l


def test_station_map_text_and_lines_have_pixel_sizes(prepared):
    spec = json.loads(sm.deck(prepared).to_json())
    for l in spec["layers"]:
        if l["@@type"] == "TextLayer":
            # size in pixels (deck.gl's default sizeUnits), either a number or a per-row field
            assert "getSize" in l and l.get("sizeUnits", "pixels") == "pixels"
        if l["@@type"] == "LineLayer":
            assert isinstance(l.get("widthMinPixels"), (int, float)) and l["widthMinPixels"] > 0


def test_world_sized_layers_are_declared_on_purpose(stations, cities, cov_frame, registry):
    """The 3D view and the coverage grid are deliberately in metres (a column, a 1 km cell, a
    geographic marker). This records which layers those are, so a new world-sized layer has to
    be added here consciously rather than slipping in as a regression."""
    rec = cov_mod.recommend_station(cov_frame, registry.stations_in("PB-LHE"), candidates=20)
    world = {
        "ColumnLayer": json.loads(layers_mod.station_columns(stations).to_json())["radius"],
        "GridCellLayer": json.loads(cov_mod.coverage_layer(cov_frame).to_json())["cellSize"],
        "recommendation": json.loads(cov_mod.recommendation_layer(rec).to_json())["getRadius"],
    }
    assert world == {"ColumnLayer": 350, "GridCellLayer": 1000, "recommendation": 700}
    # city_dots encodes AQI in a metre radius; it must stay an accessor on a real field.
    dots = json.loads(layers_mod.city_dots(cities).to_json())
    assert dots["getRadius"] == "@@=radius" and "radius" in dots["data"][0]


def test_deck_json_never_leaks_a_key(prepared, stations, cities):
    for deck in (sm.deck(prepared), views_mod.deck_stations_3d(stations),
                 views_mod.deck_city_overview(cities)):
        text = deck.to_json().lower()
        assert "api_key" not in text and "carto_api_key" not in text


# ------------------------------------------------------------------ Vega-Lite
CHART_NAMES = (
    "forecast_chart (observed + forecast + yesterday + MAE band)",
    "forecast_chart (observed only)",
    "forecast_chart (full 0-500 scale)",
    "forecast_chart (empty)",
    "trend_chart.heat_grid",
    "station_map.legend_chart (portal)",
    "station_map.legend_chart (project)",
)


def _charts() -> dict:
    """Built lazily and inside the tests: Altair 6.3 raises on some bad options at build time,
    and a build error at collection would hide every other test in this file."""
    t0 = pd.Timestamp("2026-12-03 00:00", tz="UTC")
    obs = pd.DataFrame({"t": [t0 + pd.Timedelta(hours=i) for i in range(12)],
                        "aqi": [120, 180, None, 260, 310, 420, 505, 480, 390, 300, 250, 210]})
    fc = pd.DataFrame({"t": [t0 + pd.Timedelta(hours=12 + i) for i in range(6)],
                       "aqi": [200, 190, 185, 210, 240, 260]})
    yday = pd.DataFrame({"t": [t0 + pd.Timedelta(hours=i) for i in range(12)],
                         "aqi": [100 + 5 * i for i in range(12)]})
    grid = pd.DataFrame([{"day_label": f"Day {d}", "hour": h,
                          "value": None if h % 7 == 0 else 50 + 9 * h + 11 * d,
                          "observed": h % 7 != 0}
                         for d in range(3) for h in range(24)])
    return {
        "forecast_chart (observed + forecast + yesterday + MAE band)":
            fc_mod.forecast_chart(obs, fc, yday, mae=35.0),
        "forecast_chart (observed only)": fc_mod.forecast_chart(obs),
        "forecast_chart (full 0-500 scale)": fc_mod.forecast_chart(obs, fc, yday, mae=35.0, full_scale=True),
        "forecast_chart (empty)": fc_mod.forecast_chart(pd.DataFrame({"t": [], "aqi": []})),
        "trend_chart.heat_grid": tc_mod.heat_grid(grid),
        "station_map.legend_chart (portal)": sm.legend_chart("portal"),
        "station_map.legend_chart (project)": sm.legend_chart("project"),
    }


def test_chart_list_is_complete():
    assert tuple(_charts()) == CHART_NAMES


# Colours that only a drawn mark can put in the SVG. vl_convert returns a valid ~3 KB SVG of
# bare axes for a spec whose marks all fail, so "it rendered" is not on its own enough.
# Band hexes are deliberately NOT used for the heat grid: its colour legend draws all seven
# swatches from the scale's own range even when no cell is drawn, so they prove nothing there.
ACCENT = "#1b3f94"            # forecast_chart.ACCENT, the observed and forecast lines
GHOST = "#7a8599"             # forecast_chart.GHOST, yesterday's line
MARK_COLOURS = {
    "forecast_chart (observed + forecast + yesterday + MAE band)": (ACCENT, GHOST),
    "forecast_chart (observed only)": (ACCENT,),
    "forecast_chart (full 0-500 scale)": (ACCENT, GHOST),
    "forecast_chart (empty)": (),                 # band stripes only: there is no data to draw
    "trend_chart.heat_grid": (tuple(b.colour.lower() for b in PUNJAB_BANDS)[0],),
    "station_map.legend_chart (portal)": tuple(h.lower() for h in sm.PORTAL),
    "station_map.legend_chart (project)": tuple(h.lower() for h in sm.PROJECT),
}


@pytest.mark.parametrize("name", CHART_NAMES)
def test_every_altair_chart_actually_renders(name):
    """`.to_dict()` passing proves nothing: Altair 6.3 happily emitted `paintOrder` and a dict
    `tickCount`, which Vega-Lite ignored or choked on at draw time. Rendering through vl_convert
    uses the real Vega-Lite build, so a spec that cannot draw raises here, and the mark colours
    are then looked for in the SVG, because a chart whose marks all fail still comes back as a
    valid SVG of empty axes."""
    vlc = pytest.importorskip("vl_convert")
    svg = vlc.vegalite_to_svg(_charts()[name].to_dict())
    assert svg.lstrip().startswith("<svg"), f"{name}: not an SVG"
    low = svg.lower()
    for colour in MARK_COLOURS[name]:
        assert colour in low, f"{name}: nothing drawn in {colour}"
    assert low.count("<text") >= 5, f"{name}: {low.count('<text')} text marks, chart looks empty"


@pytest.mark.parametrize("name", CHART_NAMES)
def test_no_chart_layer_is_silently_empty(name):
    """The other half of the Altair fault: a chart that renders perfectly well with nothing in
    it. Every layer of a chart built from non-empty input must point at a non-empty dataset."""
    spec = _charts()[name].to_dict()
    if name.endswith("(empty)"):
        return
    datasets = {k: len(v) for k, v in spec.get("datasets", {}).items()}
    layers = spec.get("layer") or [spec]
    assert layers, f"{name}: no layers"
    for i, layer in enumerate(layers):
        ref = (layer.get("data") or {}).get("name")
        if ref is None:                      # inline values, or a dataset shared with the parent
            continue
        assert datasets.get(ref), f"{name}: layer {i} draws from an empty dataset"


def test_chart_specs_carry_no_unknown_mark_or_axis_option():
    """Belt and braces for the Altair 6.3 fault: the options the charts do set are the ones the
    installed Vega-Lite knows. vl_convert validates against the bundled schema when it draws, so
    this only has to prove the bad names from that incident are gone for good."""
    gone = ("paintOrder", "strokeAlign", "fontVariant")
    for name, chart in _charts().items():
        text = json.dumps(chart.to_dict())
        for key in gone:
            assert key not in text, f"{name} sets {key}, which Vega-Lite ignores"
        for spec in json.loads(text).get("layer", []):
            tc = (spec.get("encoding", {}).get("y", {}).get("axis") or {}).get("tickCount")
            assert not isinstance(tc, dict), f"{name} passes a dict tickCount"
