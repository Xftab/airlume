"""A named place with no station: the registry finds it, the app may estimate the air there."""
from pathlib import Path

import pandas as pd
import pytest

from airlume.pipeline.registry import Registry
from airlume.spatial import field

APP = (Path(__file__).resolve().parents[1] / "airlume" / "app" / "streamlit_app.py").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def reg():
    return Registry.load()


def test_a_neighbourhood_without_a_station_gives_its_coordinates(reg):
    for name in ("Johar Town", "Model Town", "Bahria Town"):
        pt = reg.area_point(name, "PB-LHE")
        assert pt is not None, name
        _, lat, lon = pt
        assert 31.2 < lat < 31.8 and 74.0 < lon < 74.7, name


def test_a_place_that_is_itself_a_station_asks_for_no_estimate(reg):
    """Gulberg III and DHA Phase 6 are stations; estimating between stations would be absurd."""
    assert reg.area_point("Gulberg", "PB-LHE") is None
    assert reg.area_point("DHA Phase 6", "PB-LHE") is None


def test_an_unknown_place_gives_nothing(reg):
    assert reg.area_point("nowhere at all", "PB-LHE") is None


def test_a_misspelling_still_finds_the_place(reg):
    pt = reg.area_point("Mulghalpura", "PB-LHE")
    assert pt is not None and pt[0].lower().startswith("mughalpura")


def test_only_lahore_has_the_neighbourhood_list(reg):
    assert reg.area_point("Johar Town", "PB-MUX") is None


def test_the_app_shows_the_estimate_before_the_station_answer():
    """The question was about the place, so the place must be the first thing on the page."""
    assert APP.index("spatial.headline(") < APP.index("answer_card(text, headline_slug")
    assert "ESTIMATED, NO STATION IN" in APP
    assert '"Nearest measured station" if _replaced_note' in APP


def test_the_app_drops_the_note_the_estimate_replaces():
    assert '"has no station of its own" in n' in APP and "_replaced_note" in APP


def test_the_app_shows_the_estimate_from_the_displayed_value():
    """aqi_shown carries the above-ceiling estimate, so the two estimates agree."""
    assert 'value_col="aqi_shown"' in APP


def test_the_estimate_is_never_written_to_the_archive():
    src = (Path(__file__).resolve().parents[1] / "airlume" / "spatial" / "field.py").read_text(encoding="utf-8")
    for forbidden in ("to_csv", "upsert", "to_parquet", "append_rows", "store."):
        assert forbidden not in src, forbidden


def test_an_estimate_lies_between_the_stations_it_came_from():
    st = pd.DataFrame([{"name": "A", "lat": 31.40, "lon": 74.20, "aqi": 100.0},
                       {"name": "B", "lat": 31.60, "lon": 74.40, "aqi": 400.0},
                       {"name": "C", "lat": 31.50, "lon": 74.30, "aqi": 250.0}])
    e = field.estimate_at(st, 31.47, 74.27, "Somewhere")
    assert e.refused is None and 100 <= e.value <= 400
    assert e.low < e.value < e.high


def test_the_sentence_never_calls_an_estimate_a_measurement():
    st = pd.DataFrame([{"name": "A", "lat": 31.40, "lon": 74.20, "aqi": 100.0},
                       {"name": "B", "lat": 31.60, "lon": 74.40, "aqi": 400.0},
                       {"name": "C", "lat": 31.50, "lon": 74.30, "aqi": 250.0}])
    s = field.sentence(field.estimate_at(st, 31.47, 74.27, "Somewhere"))
    assert "estimated" in s.lower() and "give or take" in s
    assert "measured reading" not in s


def test_the_quoted_error_more_than_triples_in_the_worst_air():
    """Measured: about 35 AQI points below 200, about 113 above 400. A single fixed band
    would understate the error exactly when someone most needs it (4 Dec 2026 study)."""
    clean = pd.DataFrame([{"name": "A", "lat": 31.40, "lon": 74.20, "aqi": 110.0},
                          {"name": "B", "lat": 31.60, "lon": 74.40, "aqi": 130.0},
                          {"name": "C", "lat": 31.50, "lon": 74.30, "aqi": 120.0}])
    foul = clean.assign(aqi=[450.0, 470.0, 460.0])
    e_clean = field.estimate_at(clean, 31.47, 74.27, "Somewhere")
    e_foul = field.estimate_at(foul, 31.47, 74.27, "Somewhere")
    assert e_foul.mae > 3 * e_clean.mae
    assert (e_foul.high - e_foul.low) > (e_clean.high - e_clean.low)


def test_the_method_note_admits_where_it_stops_being_better():
    note = field.method_note(460)
    assert "above AQI 400" in note and "nearest station is as good" in note
    assert "at its weakest" in note
    assert "plain average" in note, "the study found averaging, not distance, carries the gain"


def test_the_city_surface_covers_the_grid_and_stops_where_the_evidence_does():
    from airlume.viz import station_map as sm
    st = pd.DataFrame([{"name": "A", "lat": 31.45, "lon": 24.25, "aqi": 300.0}])  # far away
    near = pd.DataFrame([{"name": "A", "lat": 31.45, "lon": 74.25, "aqi": 300.0},
                         {"name": "B", "lat": 31.52, "lon": 74.33, "aqi": 220.0},
                         {"name": "C", "lat": 31.40, "lon": 74.21, "aqi": 410.0}])
    cells = Registry.load().grid_cells("PB-LHE")
    assert cells is not None and len(cells) > 500
    painted = field.grid(near, cells)
    assert 0 < len(painted) < len(cells), "the surface must stop where no station is near"
    assert field.grid(st, cells).empty, "one distant station must paint nothing"
    layers = sm.surface_layers(painted)
    assert len(layers) == 1


def test_surface_squares_meet_exactly_so_there_are_no_seams():
    """Assuming a round 1 km made the squares overlap and every shared edge drew dark."""
    from airlume.viz import station_map as sm
    cells = Registry.load().grid_cells("PB-LHE")
    lat_step, lon_step = sm._cell_steps(cells)
    assert abs(lat_step - 0.008333) < 1e-5 and abs(lon_step - 0.008333) < 1e-5


def test_every_named_place_can_be_estimated_not_just_a_handful():
    places = Registry.load().all_area_points("PB-LHE")
    assert len(places) > 900, "the city has over a thousand named places; all should be covered"
    assert all(isinstance(n, str) and 31.0 < la < 32.0 and 74.0 < lo < 75.0
               for n, la, lo in places[:50])
