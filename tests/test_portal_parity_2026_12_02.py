"""Portal-parity modules (2 Dec 2026): portal-shaped advisory and the 7-day trend grid."""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pandas as pd
import pytest

from airlume.aqi import PUNJAB_BANDS
from airlume.insights.portal_advisory import (
    SOURCE_LINE, advisory_for_aqi, advisory_sentence, all_advisories,
)
from airlume.insights.trend_grid import build_grid, same_hour_yesterday, summarise
from airlume.viz.trend_chart import heat_grid

# ----------------------------------------------------------------- advisory


def test_seven_bands_match_aqi_module():
    adv = all_advisories()
    assert [a.band_label for a in adv] == [b.label for b in PUNJAB_BANDS]
    assert [a.aqi_range for a in adv] == [f"{b.lo}-{b.hi}" for b in PUNJAB_BANDS]


@pytest.mark.parametrize("aqi,label", [(0, "Good"), (50, "Good"), (51, "Satisfactory"),
                                       (150, "Moderate"), (151, "Unhealthy for sensitive groups"),
                                       (300, "Unhealthy"), (301, "Very unhealthy"),
                                       (400, "Very unhealthy"), (401, "Hazardous"), (500, "Hazardous")])
def test_band_edges(aqi, label):
    assert advisory_for_aqi(aqi).band_label == label


def test_above_ceiling_takes_top_advisory():
    assert advisory_for_aqi(705).band_label == "Hazardous"


@pytest.mark.parametrize("bad", [None, float("nan"), "x"])
def test_no_aqi_no_advisory(bad):
    assert advisory_for_aqi(bad) is None
    assert "no current AQI" in advisory_sentence(bad, "Lahore")


def test_every_band_has_both_audiences():
    for a in all_advisories():
        assert a.general_public and a.vulnerable_groups


def test_mask_lines_follow_the_portal_bands():
    by = {a.band_label: a for a in all_advisories()}
    assert not by["Moderate"].mask_advised
    assert by["Unhealthy for sensitive groups"].mask_advised
    assert not by["Unhealthy for sensitive groups"].n95_advised     # portal says "mask", not N95
    assert by["Unhealthy"].n95_advised
    assert any("N95" in s and "glasses" in s for s in by["Very unhealthy"].vulnerable_groups)
    assert any("N95" in s and "glasses" in s for s in by["Hazardous"].general_public)
    assert any("purifier" in s.lower() for s in by["Hazardous"].vulnerable_groups)


def test_mask_note_only_where_a_mask_is_advised():
    for a in all_advisories():
        assert bool(a.mask_note) == a.mask_advised


def test_source_line_is_honest():
    assert "adapted" in SOURCE_LINE.lower() or "Adapted" in SOURCE_LINE
    assert "not medical advice" in SOURCE_LINE


# ----------------------------------------------------------------- trend grid
# 2 Dec 2026 12:00 PKT == 07:00 UTC.
NOW = datetime(2026, 12, 2, 7, 0, tzinfo=timezone.utc)


def _series(pairs):
    return pd.DataFrame({"ts": [p[0] for p in pairs], "value": [p[1] for p in pairs]})


def _utc(y, m, d, h):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


def test_grid_shape_and_future_hours_omitted():
    g = build_grid(_series([]), NOW, days=7)
    # 6 full days (24 h each) + hours 0..12 on 2 Dec local = 13 cells
    assert len(g) == 6 * 24 + 13
    assert g["day_label"].iloc[0] == "Thu Nov 26"
    assert g["day_label"].iloc[-1] == "Wed Dec 2"
    assert g["hour"].iloc[-1] == 12
    assert not g["observed"].any()


def test_missing_hours_stay_missing():
    g = build_grid(_series([(_utc(2026, 12, 2, 7), 409)]), NOW)
    assert g["observed"].sum() == 1
    assert g["value"].notna().sum() == 1


def test_utc_to_local_conversion():
    # 19:00 UTC on 1 Dec = 00:00 PKT on 2 Dec
    g = build_grid(_series([(_utc(2026, 12, 1, 19), 300)]), NOW)
    row = g[g["observed"]].iloc[0]
    assert row["day_label"] == "Wed Dec 2" and row["hour"] == 0


def test_hourly_mean_within_an_hour():
    s = _series([(datetime(2026, 12, 2, 7, 5, tzinfo=timezone.utc), 400),
                 (datetime(2026, 12, 2, 7, 35, tzinfo=timezone.utc), 420)])
    g = build_grid(s, NOW)
    assert g[g["observed"]]["value"].iloc[0] == 410


def test_summary_matches_the_grid_cells():
    s = _series([(_utc(2026, 11, 27, 12), 164), (_utc(2026, 12, 2, 5), 481), (_utc(2026, 12, 2, 7), 409)])
    g = build_grid(s, NOW)
    sm = summarise(g)
    assert sm.current.value == 409
    assert sm.maximum.value == 481 and sm.maximum.at.hour == 10     # 05:00 UTC = 10:00 PKT
    assert sm.minimum.value == 164 and sm.minimum.at.hour == 17     # 12:00 UTC = 17:00 PKT
    assert "10:00 AM" in sm.maximum.label() and "02 Dec" in sm.maximum.label()
    assert sm.cells_with_data == 3
    assert math.isclose(sm.coverage, 3 / len(g))


def test_summary_of_empty_grid():
    sm = summarise(build_grid(_series([]), NOW))
    assert sm.current is None and sm.maximum is None and sm.minimum is None
    assert sm.cells_with_data == 0 and sm.coverage == 0.0


def test_same_hour_yesterday():
    s = _series([(_utc(2026, 12, 1, 7), 365), (_utc(2026, 12, 2, 7), 409)])
    assert same_hour_yesterday(s, NOW) == (409.0, 365.0)


def test_same_hour_yesterday_absent_is_none_not_zero():
    s = _series([(_utc(2026, 12, 2, 7), 409)])
    assert same_hour_yesterday(s, NOW) == (409.0, None)
    assert same_hour_yesterday(_series([]), NOW) == (None, None)


def test_same_hour_uses_latest_observed_hour():
    s = _series([(_utc(2026, 12, 1, 5), 300), (_utc(2026, 12, 2, 5), 320)])  # nothing at 07:00
    assert same_hour_yesterday(s, NOW) == (320.0, 300.0)


def test_nan_values_are_ignored():
    s = _series([(_utc(2026, 12, 2, 7), float("nan"))])
    assert build_grid(s, NOW)["observed"].sum() == 0


# ----------------------------------------------------------------- chart


def test_heat_grid_builds_and_draws_gaps_separately():
    s = _series([(_utc(2026, 12, 2, 7), 409), (_utc(2026, 12, 2, 6), 555)])
    spec = heat_grid(build_grid(s, NOW)).to_dict()
    assert len(spec["layer"]) == 2
    assert spec["layer"][0]["mark"]["fill"] == "transparent"      # gaps are outlines
    colours = spec["layer"][1]["encoding"]["color"]["scale"]["range"]
    assert colours == [b.colour for b in PUNJAB_BANDS]
