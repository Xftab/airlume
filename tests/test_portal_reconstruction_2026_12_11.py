"""Three reconstructions of the Punjab portal, tested outside the data they came from.

Fixtures read from aqi.punjab.gov.pk through the laptop's browser on 11 Dec 2026,
page "Last updated: 12:00 PM, Dec 11" (07:00 UTC), and the portal's daily calendar
(`claude/34`):

* tests/fixtures/epa_all_stations_2026-12-11T07Z.csv - all 78 stations on the home
  page, 11 in Lahore and 67 in 39 other cities (concentrations and published AQI).
* tests/fixtures/epa_cities_2026-12-11T07Z.json - the 39 published city AQIs.
* tests/fixtures/epa_calendar_lahore_2026-12-11.csv - the Lahore daily calendar,
  1 Dec 2025 to 10 Dec 2026, with the portal's station count per day.

The AQI table was fitted on the eleven Lahore stations, and the city rule on Lahore
alone, so the non-Lahore rows are out of sample for both. One hour is a first look,
not a result: these tests pin the code to what that hour showed.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from airlume.aqi import aqi_from_concentrations, city_index, portal_scale_at
from airlume.collectors import epa_calendar
from airlume.pipeline import archive

FIX = Path(__file__).resolve().parent / "fixtures"


def _stations() -> pd.DataFrame:
    d = pd.read_csv(FIX / "epa_all_stations_2026-12-11T07Z.csv")
    d["ts"] = pd.to_datetime(d.ts_utc_hour + ":00:00", utc=True)
    return d


def _f(v):
    return None if pd.isna(v) else float(v)


def _ours(r) -> int | None:
    a, _ = aqi_from_concentrations(_f(r.pm25), _f(r.pm10), portal_scale_at(r.ts),
                                   _f(r.o3), _f(r.no2), _f(r.so2), _f(r.co), ts=r.ts)
    return a


def test_the_station_table_reproduces_outside_lahore():
    d = _stations()
    d["ours"] = [_ours(r) for r in d.itertuples()]
    out = d[d.city != "Lahore"]
    assert len(out) == 67 and out.city.nunique() == 39
    err = (out.aqi - out.ours).abs()
    assert int((err == 0).sum()) >= 66        # 66 of 67 exact on 11 Dec 2026
    assert int(err.max()) <= 1                # and all 67 within one point
    lahore = d[d.city == "Lahore"]
    assert (lahore.aqi == lahore.ours).all()  # 11 of 11


def test_the_city_index_averages_the_citys_own_latest_published_hour():
    """Not a single clock hour across the province: each city's own newest hour.

    Corrected 11 Dec 2026 after review. A strict "stations at the province's newest
    hour" rule reproduces only 37 of 39, because Gujrat and Rahim Yar Khan had no
    station at that hour and the portal published their hour-old value.
    """
    d = _stations()
    pub = json.loads((FIX / "epa_cities_2026-12-11T07Z.json").read_text())["cities"]
    newest = d.ts.max()
    own_hour_ok, province_hour_ok, all_listed_ok, mixed_cities = 0, 0, 0, 0
    no_station_at_newest = []
    for city, value in pub.items():
        s = d[d.city == city]
        assert not s.empty, city
        at_newest = s[s.ts == newest]
        own = s[s.ts == s.ts.max()]
        own_hour_ok += city_index(list(own.aqi)) == value
        province_hour_ok += (not at_newest.empty) and city_index(list(at_newest.aqi)) == value
        all_listed_ok += city_index(list(s.aqi)) == value
        if at_newest.empty:
            no_station_at_newest.append(city)
        mixed_cities += len(s) > 1 and 0 < len(at_newest) < len(s)
    assert own_hour_ok == 39                       # the rule that holds
    assert province_hour_ok == 37                  # the stricter rule misses two
    assert sorted(no_station_at_newest) == ["Gujrat", "Rahim Yar Khan"]
    assert mixed_cities == 5
    assert all_listed_ok == 39 - mixed_cities      # averaging every listed station fails all five


def test_a_city_whose_only_station_is_three_hours_stale_is_left_out_of_the_ranking():
    """The freshness limit, bracketed by one observation each side.

    Nankana Sahib's only station was three hours old; it is on the station list and
    absent from the published city ranking, while two cities an hour behind are in it.
    """
    d = _stations()
    pub = json.loads((FIX / "epa_cities_2026-12-11T07Z.json").read_text())["cities"]
    missing = sorted(set(d.city) - set(pub))
    assert missing == ["Nankana Sahib"]
    stale = d[d.city == "Nankana Sahib"]
    assert len(stale) == 1
    assert (d.ts.max() - stale.ts.iloc[0]) == pd.Timedelta(hours=3)
    assert set(pub) - set(d.city) == set()         # no city published without a station


def test_the_daily_calendar_is_well_formed_and_records_the_may_2026_network_change():
    cal = pd.read_csv(FIX / "epa_calendar_lahore_2026-12-11.csv")
    assert len(cal) == 375 and cal.date.min() == "2025-12-01" and cal.date.max() == "2026-12-10"
    assert set(cal[cal.date < "2026-05-11"].n) == {29}
    assert set(cal[cal.date >= "2026-05-11"].n) <= {10, 11}


def test_the_daily_figure_is_the_rounded_mean_of_the_days_hourly_city_aqis():
    """Against the archive's own hourly Lahore series, on Pakistan calendar days.

    62 of 63 days exact on 11 Dec 2026; the miss (17 Nov) is the one day the calendar
    reports ten stations. Skips if the archive holds fewer than 30 complete days.
    """
    cal = pd.read_csv(FIX / "epa_calendar_lahore_2026-12-11.csv")
    cal["date"] = pd.to_datetime(cal.date).dt.date
    c = archive.load_all("city_hourly")
    c = c[(c.source == "punjab_epa") & (c.city_id == "PB-LHE") & c.aqi.notna()].drop_duplicates("ts")
    if c.empty:
        import pytest
        pytest.skip("no Lahore city series in this checkout")
    c = c.assign(d=c.ts.dt.tz_convert("Asia/Karachi").dt.date)
    g = c.groupby("d").aqi.agg(["size", list])
    m = cal.merge(g, left_on="date", right_index=True)
    m = m[m["size"] == 24]
    if len(m) < 30:
        import pytest
        pytest.skip("fewer than 30 complete days")
    m = m.assign(pred=[city_index(v) for v in m["list"]])
    full = m[m.n == 11]
    assert (full.aqi == full.pred).mean() >= 0.98


# --- the calendar collector ---------------------------------------------------

_SAMPLE = {"success": True, "data": {"2026": {"12": {"days": {
    "1": {"aqi": 384, "stationCount": 11, "stations": "A, B", "date": "2026-12-01"},
    "2": {"aqi": None, "stationCount": 0, "stations": "", "date": "2026-12-02"},
    "3": {"aqi": "418", "stationCount": "11", "stations": "A, B", "date": "2026-12-03"},
    "11": {"aqi": 150, "stationCount": 11, "stations": "A", "date": "2026-12-11"}}}},
    "2025": {"9": {"days": {"30": {"aqi": 99, "stationCount": 3, "date": "2025-09-30"}}}}}}


def test_parse_calendar_keeps_published_past_days_only():
    df = epa_calendar.parse_calendar(_SAMPLE, "DG Khan", {"dera ghazi khan": "PB-DGK"},
                                     today=pd.Timestamp("2026-12-11").date())
    assert list(df.aqi) == [384, 418]               # null day, today and pre-launch dropped
    assert set(df.city_id) == {"PB-DGK"}            # alias resolved
    assert list(df.n_stations) == [11, 11]
    assert set(df.source) == {"punjab_epa_calendar"}


def test_parse_calendar_survives_junk():
    for junk in (None, [], {"success": False}, {"success": True, "data": []},
                 {"success": True, "data": {"2026": {"12": {"days": {"1": "x"}}}}}):
        assert epa_calendar.parse_calendar(junk, "Lahore").empty


def test_district_names_are_checked_before_they_reach_a_query_string():
    names = epa_calendar.parse_districts({"districts": ["Lahore", "DG Khan", "x;rm -rf", "<b>", "Lahore", 5]})
    assert names == ["Lahore", "DG Khan"]
    import pytest
    with pytest.raises(ValueError):
        epa_calendar.fetch_calendar("Lahore&year=1", 2026, 12)
    with pytest.raises(ValueError):
        epa_calendar.fetch_calendar("Lahore", 1999, 12)


def test_city_daily_round_trips_through_the_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    df = epa_calendar.parse_calendar(_SAMPLE, "Lahore", {"lahore": "PB-LHE"},
                                     today=pd.Timestamp("2026-12-11").date())
    archive.export("city_daily", df)
    archive.export("city_daily", df)                 # a second read adds nothing
    back = archive.load_all("city_daily")
    assert len(back) == 2 and list(back.aqi) == [384, 418]


def test_a_revised_day_is_reported():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "collect_calendar", Path(__file__).resolve().parents[1] / "scripts" / "collect_calendar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    old = pd.DataFrame({"district": ["Lahore", "Lahore"], "date": ["2026-12-01", "2026-12-03"], "aqi": [384, 418]})
    new = epa_calendar.parse_calendar(_SAMPLE, "Lahore", today=pd.Timestamp("2026-12-11").date())
    new.loc[new.aqi == 418, "aqi"] = 420
    assert mod.changed_days(old, new) == ["Lahore 2026-12-03: 418 -> 420"]


# --- the fixes made after review on 11 Dec 2026 -------------------------------

def test_the_calendar_run_stops_at_its_time_budget():
    """It runs inside the hourly push, so a hanging endpoint must not hold up the data."""
    clock = {"t": 0.0}

    def slow(district, year, month, session=None, timeout=15):
        clock["t"] += 30.0                       # every request takes its full timeout
        raise TimeoutError("hung")

    import airlume.collectors.epa_calendar as ec
    real, ec.fetch_calendar = ec.fetch_calendar, slow
    try:
        rows, attempted, failures = ec.collect(
            [f"D{i}" for i in range(41)], {}, [(2026, 12)], pause_s=0,
            deadline_s=120, now=lambda: clock["t"], log=lambda *_: None)
    finally:
        ec.fetch_calendar = real
    assert rows.empty and attempted <= 6 and len(failures) == attempted


def test_a_mostly_failed_calendar_run_is_not_marked_as_collected(tmp_path, monkeypatch):
    """The stamp blocks retries for the day, so it must mean "most of it came back"."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "collect_calendar", Path(__file__).resolve().parents[1] / "scripts" / "collect_calendar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod.archive, "ARCHIVE", tmp_path / "arch")
    monkeypatch.setattr(mod, "STAMP", tmp_path / "stamp")
    monkeypatch.setattr(mod.epa_calendar, "fetch_districts", lambda: [f"D{i}" for i in range(10)])
    good = epa_calendar.parse_calendar(_SAMPLE, "D0", today=pd.Timestamp("2026-12-11").date())

    monkeypatch.setattr(mod.epa_calendar, "collect",
                        lambda *a, **k: (good, 10, [f"D{i}: TimeoutError" for i in range(8)]))
    assert mod.main([]) == 0
    assert not (tmp_path / "stamp").exists()      # 8 of 10 failed: retry next hour

    monkeypatch.setattr(mod.epa_calendar, "collect", lambda *a, **k: (good, 10, ["D9: TimeoutError"]))
    assert mod.main([]) == 0
    assert (tmp_path / "stamp").exists()          # 1 of 10 failed: the day is done


def test_the_launch_months_are_requested_until_the_archive_holds_them():
    """A half-failed first run used to leave October and November 2025 missing for good."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "collect_calendar", Path(__file__).resolve().parents[1] / "scripts" / "collect_calendar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod._holds_launch_months(pd.DataFrame()) is False
    after_partial = pd.DataFrame({"date": ["2026-12-01", "2026-12-02"]})
    assert mod._holds_launch_months(after_partial) is False     # still asks for the backfill
    with_launch = pd.DataFrame({"date": ["2025-10-05", "2026-12-01"]})
    assert mod._holds_launch_months(with_launch) is True
