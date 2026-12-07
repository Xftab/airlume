"""The spatial estimate: what it must refuse, what it must bound, and what it may claim.

Companion to scripts/score_spatial.py and docs/research/spatial-estimate-2026-12-04.md.
These tests use a hand-built station frame, not the archive, so they stay fast and stay
true when the archive grows.
"""

from __future__ import annotations

import math

import pandas as pd
import pytest

from airlume.spatial import field

# Four real Lahore stations, with made-up readings chosen to be far apart so that any
# weighting error shows up as a value outside the min-max bracket.
STATIONS = pd.DataFrame([
    {"station_id": "LHR-GB3", "name": "Gulberg III", "lat": 31.507172, "lon": 74.338461, "aqi": 300.0},
    {"station_id": "LHR-PU", "name": "Punjab University", "lat": 31.479659, "lon": 74.266087, "aqi": 180.0},
    {"station_id": "LHR-KN", "name": "Kahna Nau", "lat": 31.370969, "lon": 74.365098, "aqi": 120.0},
    {"station_id": "LHR-SHD", "name": "Shahdara", "lat": 31.638126, "lon": 74.285182, "aqi": 420.0},
])
JOHAR_TOWN = (31.4697, 74.2728)       # no station of its own, ~1 km from Punjab University
KARACHI = (24.8607, 67.0011)          # 1000 km away: nothing in Lahore says anything about it


def test_a_point_on_a_station_reports_the_measurement_not_an_estimate():
    gb = STATIONS.iloc[0]
    est = field.estimate_at(STATIONS, gb["lat"], gb["lon"], "Gulberg III")
    assert est.measured is True
    assert est.value == 300
    assert est.mae is None and est.mae_ci is None      # a measurement carries no interpolation error
    assert est.low is None and est.high is None
    assert est.refused is None


def test_a_point_inside_the_at_station_radius_still_counts_as_measured():
    gb = STATIONS.iloc[0]
    near = gb["lat"] + (field.AT_STATION_KM * 0.5) / 111.32      # half the radius, due north
    est = field.estimate_at(STATIONS, near, gb["lon"], "almost Gulberg")
    assert est.measured is True and est.value == 300
    further = gb["lat"] + (field.AT_STATION_KM * 3) / 111.32
    assert field.estimate_at(STATIONS, further, gb["lon"], "further out").measured is False


def test_too_few_reporting_stations_refuses_rather_than_guessing():
    for n in (0, 1, 2):
        est = field.estimate_at(STATIONS.head(n), *JOHAR_TOWN, "Johar Town")
        assert est.value is None
        assert est.refused
        assert est.n_stations == n
    assert field.MIN_STATIONS == 3
    assert str(field.MIN_STATIONS) in field.estimate_at(STATIONS.head(2), *JOHAR_TOWN).refused
    # an empty or missing frame refuses too, without raising
    assert field.estimate_at(STATIONS.head(0), *JOHAR_TOWN).refused
    assert field.estimate_at(None, *JOHAR_TOWN).refused


def test_a_point_beyond_max_nearest_km_refuses_and_names_no_number():
    est = field.estimate_at(STATIONS, *KARACHI, "Karachi")
    assert est.value is None and est.low is None and est.high is None
    assert est.refused and "too far" in est.refused
    assert est.nearest_km is not None and est.nearest_km > field.MAX_NEAREST_KM


def test_stations_with_no_reading_are_ignored_entirely():
    d = pd.concat([STATIONS, pd.DataFrame([
        # a dead station sitting exactly on the query point: it must not be mistaken for
        # a measurement, and must not be counted among the stations used
        {"station_id": "LHR-DEAD", "name": "Broken Sensor", "lat": JOHAR_TOWN[0],
         "lon": JOHAR_TOWN[1], "aqi": float("nan")},
    ])], ignore_index=True)
    est = field.estimate_at(d, *JOHAR_TOWN, "Johar Town")
    assert est.measured is False
    assert est.nearest_name != "Broken Sensor"
    assert est.n_stations == len(STATIONS)
    same = field.estimate_at(STATIONS, *JOHAR_TOWN, "Johar Town")
    assert est.value == same.value and est.nearest_name == same.nearest_name

    # with the dead station the frame still has four readings; drop two more and it refuses
    thin = d[d["station_id"].isin(["LHR-GB3", "LHR-DEAD", "LHR-PU"])]
    assert field.estimate_at(thin, 31.45, 74.30, "somewhere").refused


@pytest.mark.parametrize("lat,lon", [
    JOHAR_TOWN, (31.52, 74.30), (31.45, 74.35), (31.60, 74.32), (31.43, 74.28),
])
def test_the_estimate_lies_between_the_stations_that_made_it(lat, lon):
    est = field.estimate_at(STATIONS, lat, lon, "a place")
    assert est.value is not None, est.refused
    lo, hi = STATIONS["aqi"].min(), STATIONS["aqi"].max()
    assert lo - 0.5 <= est.value <= hi + 0.5          # half a point of slack for the rounding
    # a weighted mean of positive weights can never leave the bracket, measured or not
    assert est.n_stations == 4


def test_the_error_band_comes_from_the_measured_table_and_widens_with_distance():
    # the table itself: every band returns its own measured pair
    for lo, hi, mae, mae_ci in field.MEASURED_MAE:
        probe = (lo + 1.0) if hi > 900 else (lo + hi) / 2
        assert field.mae_at(probe) == (mae, mae_ci)

    # and every estimate carries the band of its own nearest station, whichever that turns
    # out to be once the geometry is worked out
    gb = STATIONS.iloc[0]
    seen = set()
    for offset_km in (2.0, 4.0, 6.0, 9.0, 13.0):
        est = field.estimate_at(STATIONS, gb["lat"] + offset_km / 111.32, gb["lon"], "a place")
        if est.measured or est.refused:
            continue
        # The quoted error bands by the LEVEL being estimated, not the distance: the study
        # found the level moves it from about 35 to 113 while distance moves it by about
        # a third, so the level table is what the app shows (4 Dec 2026).
        mae, mae_ci = field.mae_for_level(est.value)
        assert est.mae == pytest.approx(mae)
        assert est.mae_ci == mae_ci
        assert est.high - est.low == pytest.approx(2 * mae, abs=1.0)
        seen.add(mae)
    assert len(seen) > 1, "the probes should land in more than one distance band"

    # the band is wider at the edge of the network than one band in: the study measured the
    # error rising past 12 km. (It is not monotone across every band - between 5 and 12 km the
    # held-out stations happen to sit among denser neighbours - so the test checks the
    # lookup and the outermost band, not a monotone curve.)
    assert field.mae_at(field.MAX_NEAREST_KM - 0.1)[0] > field.mae_at(10.0)[0]
    assert field.mae_at(999.0)[0] == field.MEASURED_MAE[-1][2]


def test_the_measured_table_is_self_consistent():
    bands = field.MEASURED_MAE
    assert bands[0][0] == 0.0 and bands[-1][1] > 900          # covers every distance
    for (a_lo, a_hi, mae, (c_lo, c_hi)), nxt in zip(bands, bands[1:] + ((None,),)):
        assert a_hi > a_lo
        assert c_lo <= mae <= c_hi                            # the interval brackets its own value
        if nxt[0] is not None:
            assert nxt[0] == a_hi                             # contiguous, no gap and no overlap
    assert field.OVERALL_MAE < field.BASELINE_MAE             # the point of the feature
    assert "station-hours" in field.VALIDATION


def test_low_and_high_bracket_the_value_by_the_measured_error():
    est = field.estimate_at(STATIONS, *JOHAR_TOWN, "Johar Town")
    assert est.low == max(0, round(est.value - est.mae))
    assert est.high == round(est.value + est.mae)
    assert est.low <= est.value <= est.high
    assert est.low >= 0                                       # an AQI is never negative


def test_grid_drops_cells_with_no_station_near_them():
    cells = pd.DataFrame([
        {"lat": 31.50, "lon": 74.30},                         # inside the network
        {"lat": JOHAR_TOWN[0], "lon": JOHAR_TOWN[1]},         # inside the network
        {"lat": KARACHI[0], "lon": KARACHI[1]},               # 1000 km away
        {"lat": 32.60, "lon": 74.30},                         # ~110 km north, still too far
    ])
    g = field.grid(STATIONS, cells)
    assert len(g) == 2
    assert (g["nearest_km"] <= field.MAX_NEAREST_KM).all()
    assert g["aqi"].between(STATIONS["aqi"].min(), STATIONS["aqi"].max()).all()
    for _, row in g.iterrows():
        assert row["mae"] == field.mae_for_level(row["aqi"])[0]
    # too few reporting stations: no surface at all rather than a painted guess
    assert field.grid(STATIONS.head(2), cells).empty
    assert field.grid(STATIONS, cells.head(0)).empty
    assert "mae" in field.grid(STATIONS, cells.head(0)).columns


def test_the_sentence_never_calls_an_estimate_a_measurement_and_always_names_the_error():
    est = field.estimate_at(STATIONS, *JOHAR_TOWN, "Johar Town")
    s = field.sentence(est)
    assert "estimated" in s.lower()
    assert "measured" not in s.lower() and "measurement" not in s.lower()
    assert f"{est.mae:.0f}" in s                               # the error is always on screen
    assert "Johar Town" in s and est.nearest_name in s
    assert str(est.value) in s

    gb = STATIONS.iloc[0]
    m = field.sentence(field.estimate_at(STATIONS, gb["lat"], gb["lon"], "Gulberg III"))
    assert "measured" in m.lower() and "not an estimate" in m.lower()

    r = field.sentence(field.estimate_at(STATIONS, *KARACHI, "Karachi"))
    assert r.startswith("No estimate")
    assert "estimated AQI" not in r

    note = field.method_note()
    assert f"{field.OVERALL_MAE:.1f}" in note and f"{field.BASELINE_MAE:.1f}" in note
    assert "not a measurement" in note


def test_km_is_accurate_enough_over_the_city():
    # Gulberg III to Punjab University, by the haversine formula, is ~7.4 km; the flat-earth
    # version must agree to well under a percent or the distance bands mean nothing.
    a, b = STATIONS.iloc[0], STATIONS.iloc[1]
    lat1, lon1, lat2, lon2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = 2 * 6371.0088 * math.asin(math.sqrt(
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2))
    flat = field.km(a["lat"], a["lon"], b["lat"], b["lon"])
    assert flat == pytest.approx(h, rel=0.01)
