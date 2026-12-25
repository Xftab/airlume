"""Unit tests for three modules that only the whole-page test covered, and for two page fixes (25 Dec 2026)."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from airlume.insights import accuracy
from airlume.insights.graded_response import full_advisory, response_for_aqi
from airlume.insights.priority import score_station
from airlume.insights.scenario import SmogGunAssumptions, calculate_coverage
from airlume.insights.station_table import town_table

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize("aqi,band", [(50, "Good"), (51, "Satisfactory"), (150, "Moderate"),
                                      (151, "Unhealthy for sensitive groups"), (200, "Unhealthy for sensitive groups"),
                                      (201, "Unhealthy"), (300, "Unhealthy"), (301, "Very unhealthy"),
                                      (400, "Very unhealthy"), (401, "Hazardous")])
def test_advice_changes_exactly_at_the_band_edges(aqi, band):
    assert response_for_aqi(aqi).band_label == band


def test_no_reading_gives_no_advice():
    assert response_for_aqi(None) is None and full_advisory(None) is None


def _series(values, start=T0):
    return pd.DataFrame({"ts": pd.to_datetime([start + timedelta(hours=i) for i in range(len(values))], utc=True),
                         "value": values})


def test_priority_score_is_the_stated_weighted_sum():
    p = score_station("X", "X", _series([350] * 48), T0, T0 + timedelta(hours=48))
    from airlume.insights.priority import _BAND_WEIGHT
    want = 100 * (0.5 * _BAND_WEIGHT["Very unhealthy"] + 0.3 * 1.0 + 0.2 * 0.5)   # 48 h run is full marks, no trend is half
    assert p.score == pytest.approx(want, abs=0.05)
    assert p.longest_bad_run_hours == 48 and p.data_confidence == 1.0


def test_priority_trend_gets_full_marks_at_twenty_points_a_day():
    flat = score_station("X", "X", _series([350.0] * 24), T0, T0 + timedelta(hours=24))
    up = score_station("X", "X", _series([350 + 20 * h / 24 for h in range(24)]), T0, T0 + timedelta(hours=24))
    assert up.trend_aqi_per_day == pytest.approx(20)
    assert up.score - flat.score == pytest.approx(10, abs=0.05)


def test_priority_reports_the_share_of_hours_present():
    assert score_station("X", "X", _series([120] * 12), T0, T0 + timedelta(hours=48)).data_confidence == 0.25


def test_scenario_arithmetic_follows_the_assumptions():
    r = calculate_coverage("Test", 1.0, SmogGunAssumptions(spray_radius_m=100, overlap_factor=0.5, cost_per_unit_pkr=10,
                                                           water_litres_per_hour=2, operating_hours_per_day=3))
    assert r.guns_needed == 64                               # 1,000,000 / (pi x 100^2 x 0.5) = 63.7, rounded up
    assert r.total_cost_pkr == 640 and r.daily_water_litres == 384
    assert "not an effectiveness prediction" in r.sentence()


def test_table_and_answer_agree_on_the_worst_station_when_two_are_capped():
    now = pd.Timestamp("2026-12-25T08:00Z")
    d = pd.DataFrame({"station_id": ["A", "B"], "name": ["A", "B"], "city": "Lahore", "ts": now, "aqi": [500, 500],
                      "aqi_shown": [510, 568]})
    assert list(town_table(d, "Lahore", now)["station"]) == ["B", "A"]
    assert len(town_table(d.drop(columns="aqi_shown"), "Lahore", now)) == 2


def test_accuracy_page_scores_the_served_model():
    row = {"lead": 1, "issue_age_h": 0, "n": 9, "days": 3, "model_mae": 18.0, "portal_mae": 28.0,
           "diff": -10.0, "diff_lo": -15.7, "diff_hi": -5.5}
    d = {"served_model": "new", "head_to_head": [{**row, "model": "gbm", "diff": -9.5}, {**row, "model": "new"}]}
    assert "10.0 points lower" in accuracy.forecast_rows(d, "f")[0].figure


def test_accuracy_page_names_the_holdout_not_the_whole_series():
    d = {"series_range": "2026-10-08 19:00 to 2026-12-17 20:00 UTC", "head_to_head": [
        {"model": "gbm", "lead": 1, "issue_age_h": 0, "n": 9, "days": 3, "model_mae": 18.0, "portal_mae": 28.0,
         "diff": -10.0, "diff_lo": -15.7, "diff_hi": -5.5}]}
    row = accuracy.forecast_rows(d, "f")[0]
    assert "hold-out days only, up to 2026-12-17" in vars(row).values()
