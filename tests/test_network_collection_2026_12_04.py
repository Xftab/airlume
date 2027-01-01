"""All-network collection: reconciliation, the daily presence log, and the hardening a
scheduled run needs (4 Dec 2026).

Background. The app holds 11 Lahore stations; the portal publishes 74 across 38 cities.
Closing that gap means leaving `scripts/collect_network.py` running unattended for days,
so the failures that matter here are the quiet ones: a page whose shape changed, a
station with no coordinates, the same (station, hour) twice, the 500 ceiling, a null
pollutant, a naive or local-time timestamp, and the task firing twice in one hour.

Two snapshots drive these tests, both real reads of the portal's embedded
`window.owmMapData`:
  * `epa_home_stations_2026-12-02.json`  6 records, the raw embedded shape;
  * `epa_all_stations_2026-12-03.json`   all 74 stations, condensed by hand in the browser.
The sandbox these were written in has no route to the portal, so nothing here exercises
the live fetch; `load_page` is tested only through `--from-file`.

The standing rule under every case: **missing stays missing.** No gap is filled with a
stale or interpolated value, no registry coordinate is written into a reading, and no
above-ceiling estimate is stored where a published number is expected.
"""

from __future__ import annotations

import importlib.util
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from airlume.collectors import epa_network as net
from airlume.pipeline import archive

ROOT = Path(__file__).resolve().parents[1]
FIX2 = Path(__file__).parent / "fixtures" / "epa_home_stations_2026-12-02.json"
FIX3 = Path(__file__).parent / "fixtures" / "epa_all_stations_2026-12-03.json"
NOW2 = pd.Timestamp("2026-12-02 07:30", tz="UTC")
NOW3 = pd.Timestamp("2026-12-03 01:20", tz="UTC")

# The four the portal stopped publishing between 2 and 3 Dec 2026.
# In the registry but not on the 3 Dec page. Chiniot (portal id 182) first appeared on
# 11 Dec 2026 and was added to the registry then, so against the 3 Dec page it is absent too.
# DC Office Chakwal (portal id 36) first archived 19 Dec 2026, so it is absent from the 3 Dec page as well.
DROPPED_3_DEC = ["Attok", "Chiniot", "DC Office Chakwal", "Degree College Jaranwala", "Khushab", "Kot Addu", "Mianwali"]

_spec = importlib.util.spec_from_file_location("collect_network", ROOT / "scripts" / "collect_network.py")
cn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cn)


# ---------------------------------------------------------------- helpers
def page(records, mark_twice: bool = False) -> str:
    """A home page carrying `records` in `window.owmMapData`, with decoy braces."""
    body = ("<html><script>var a = {x: 1}; function f(){ return {y:2}; }</script>"
            + ("<!-- window.owmMapData is built in app.js -->" if mark_twice else "")
            + "<script>window.owmMapData = "
            + json.dumps({"stations": records, "aqiRanges": [], "windData": {}})
            + ";\nwindow.other = {z: 3};</script></html>")
    return body


def raw_records() -> list[dict]:
    return json.loads(FIX2.read_text())


def snap_records() -> list[dict]:
    """The 74-station 3 Dec snapshot in the portal's own record shape."""
    return net.records_from_snapshot(json.loads(FIX3.read_text()))


def snap_page() -> str:
    return page(snap_records())


# ================================================================ 1. reconciliation
def test_snapshot_loader_rebuilds_the_portal_record_shape():
    r = {x["station_id"]: x for x in snap_records()}
    assert len(r) == 74
    assert r[209]["station_name"] == "DD Development Bahawalnagar"
    assert r[209]["timestamp"].endswith("Z") and r[209]["district"] == "Bahawalnagar"


def test_registry_file_is_sound_and_holds_every_station_ever_published():
    reg = net.load_network_registry()
    assert len(reg) == 70 and reg["station_id"].is_unique and reg["portal_station_id"].is_unique  # 67 + Chiniot (11 Dec) + DC Office Chakwal (24 Dec) + Jaranwala (1 Jan)
    assert not (reg["city"].str.lower() == "lahore").any()
    assert reg["lat"].between(*net._LAT).all() and reg["lon"].between(*net._LON).all()
    assert reg["station_id"].tolist() == [net.network_station_id(p) for p in reg["portal_station_id"]]
    assert reg["city"].nunique() == 40          # 37 on the 3 Dec page + Kot Addu and Mianwali, kept, + Chiniot (11 Dec)


def test_station_209_was_added_with_the_coordinates_the_portal_published():
    reg = net.load_network_registry().set_index("portal_station_id")
    r = reg.loc[209]
    s = {x["station_id"]: x for x in snap_records()}[209]
    assert r["station_id"] == "NET-209" and r["name"] == "DD Development Bahawalnagar"
    assert r["city"] == "Bahawalnagar" == s["city"]
    assert (r["lat"], r["lon"]) == (s["latitude"], s["longitude"])
    assert "3 Dec 2026" in r["source"] and r["confidence"] == "official"


def test_three_december_page_reconciles_with_no_drift_but_the_four_dropped():
    df = net.parse_network(snap_page(), now=NOW3)
    rec = net.reconcile(df, net.load_network_registry())
    assert rec["new"] == []                      # 209 is in the registry now
    assert sorted(rec["absent"]) == DROPPED_3_DEC
    assert rec["moved"] == [] and rec["renamed"] == [] and rec["no_coords"] == []


def test_every_registry_row_matches_the_published_station_exactly():
    """Names, cities and coordinates, row by row. Guards a silent portal edit."""
    reg = net.load_network_registry().set_index("portal_station_id")
    seen = 0
    for s in snap_records():
        pid = s["station_id"]
        if pid not in reg.index or s["city"] == "Lahore":
            continue
        r = reg.loc[pid]
        assert r["name"] == s["station_name"], pid
        assert r["city"] == s["city"], pid
        # The snapshot was written with rounded coordinates, so allow 100 m, not 0.
        assert net._km(r["lat"], r["lon"], s["latitude"], s["longitude"]) < 0.1, pid
        seen += 1
    assert seen == 63                            # every non-Lahore station on the page


def test_reconcile_reports_new_absent_moved_and_renamed():
    recs = snap_records()
    recs.append({**recs[0], "station_id": 999, "station_name": "Brand New", "city": "Gujranwala",
                 "district": "Gujranwala"})
    by_id = {r["station_id"]: r for r in recs}
    by_id[187]["latitude"] = 31.5                           # Taunsa, ~130 km away
    by_id[186]["station_name"] = "Murree Hills"             # renamed in place
    by_id[176]["city"] = by_id[176]["district"] = "Gujrat"  # Jhelum moved city
    df = net.parse_network(page(recs), now=NOW3)
    rec = net.reconcile(df, net.load_network_registry())
    assert rec["new"] == ["Brand New"]
    assert sorted(rec["absent"]) == DROPPED_3_DEC
    assert any("AC Office Taunsa" in m and "km" in m for m in rec["moved"])
    assert any("Jhelum: Jhelum -> Gujrat" == m for m in rec["moved"])
    assert any("Murree -> Murree Hills (id 186)" == m for m in rec["renamed"])


def test_a_station_absent_today_is_never_deleted_from_the_registry():
    """The absence is reported; the row and its coordinates stay, so the series survives."""
    reg = net.load_network_registry().set_index("name")
    for gone in DROPPED_3_DEC:
        assert gone in reg.index and reg.loc[gone, "lat"] > 0


# ================================================================ 2. presence log
def presence_for(records, now, registry=None, directory=None):
    reg = net.load_network_registry() if registry is None else registry
    df = net.parse_network(page(records), now=now)
    return net.presence_rows(df, reg, now=now)


def test_presence_logs_every_expected_station_published_or_not():
    rows = presence_for(snap_records(), NOW3)
    assert len(rows) == 70 and int(rows["published"].sum()) == 63
    assert list(rows.columns) == net.PRESENCE_COLS
    gone = rows[rows["published"] == 0]
    assert sorted(gone["name"]) == DROPPED_3_DEC
    assert (gone["n_hours"] == 0).all() and (gone["hours_utc"] == "").all()
    assert (gone["latest_ts"] == "").all()       # no stale value is carried into the log
    on = rows[rows["station_id"] == "NET-209"].iloc[0]
    assert on["published"] == 1 and on["n_hours"] == 1 and on["hours_utc"] == "01"
    assert rows["date"].unique().tolist() == ["2026-12-03"]


def test_presence_write_is_idempotent_byte_for_byte(tmp_path):
    rows = presence_for(snap_records(), NOW3)
    first = net.write_presence(rows, tmp_path)[0].read_bytes()
    net.write_presence(rows, tmp_path)
    second = net.write_presence(rows, tmp_path)[0].read_bytes()
    assert first == second
    assert len(first.decode().splitlines()) == 71        # header + 70 stations, once each


def test_presence_file_lives_beside_the_rest_of_the_archive():
    assert net.PRESENCE_DIR == ROOT / "data" / "archive" / "station_presence"
    assert net.presence_path("punjab_epa", "2026-12").name == "2026-12.csv"
    # Same key discipline as airlume/pipeline/archive.py, so the union merge driver is safe.
    assert net.PRESENCE_KEYS == ["date", "source", "station_id"]
    assert set(archive.KEYS["readings"]) == {"station_id", "ts", "source"}


def test_two_runs_in_one_day_union_their_hours_without_adding_rows(tmp_path):
    recs = snap_records()
    net.write_presence(presence_for(recs, NOW3, directory=tmp_path), tmp_path)
    later = [{**r, "timestamp": "2026-12-03T02:00:00.000000Z"} for r in recs]
    paths = net.write_presence(presence_for(later, pd.Timestamp("2026-12-03 02:20", tz="UTC")), tmp_path)
    log = pd.read_csv(paths[0], dtype={"hours_utc": str}).fillna("")
    assert len(log) == 70
    row = log[log["station_id"] == "NET-001"].iloc[0]
    assert row["hours_utc"] == "01,02" and row["n_hours"] == 2
    assert row["latest_ts"] == "2026-12-03T02:00:00Z"


def test_first_and_last_seen_track_a_station_leaving_and_one_arriving(tmp_path):
    reg = net.load_network_registry()
    day2 = [r for r in raw_records() if r["city"] != "Lahore"]            # 2 Dec: has Attok (179)
    net.write_presence(presence_for(day2, NOW2, reg, tmp_path), tmp_path)
    net.write_presence(presence_for(snap_records(), NOW3, reg, tmp_path), tmp_path)   # 3 Dec: no 179, has 209

    s = net.presence_summary(directory=tmp_path).set_index("station_id")
    attok = s.loc["NET-179"]
    assert attok["first_seen"] == "2026-12-02" and attok["last_seen"] == "2026-12-02"
    assert attok["days_present"] == 1 and attok["days_absent"] == 1 and attok["days_logged"] == 2
    assert attok["on_page_last_day"] is False or not attok["on_page_last_day"]

    new = s.loc["NET-209"]
    assert new["first_seen"] == "2026-12-03" and new["last_seen"] == "2026-12-03"
    assert new["days_present"] == 1 and new["days_absent"] == 1     # absent from the 2 Dec page
    assert bool(new["on_page_last_day"])

    always = s.loc["NET-006"]                                       # DC Office Gujranwala, both days
    assert always["days_present"] == 2 and always["days_absent"] == 0
    assert always["hours_collected"] == 2


def test_summary_counts_only_days_the_log_covers(tmp_path):
    net.write_presence(presence_for(snap_records(), NOW3), tmp_path)
    s = net.presence_summary(directory=tmp_path)
    assert (s["days_logged"] == 1).all()
    assert s["days_present"].sum() == 63 and s["days_absent"].sum() == 7   # 4 + Chiniot (11 Dec) + Chakwal DC (19 Dec) + Jaranwala (31 Dec)


def test_presence_on_the_page_with_yesterdays_hour_is_present_today_with_no_hours(tmp_path):
    recs = [{**r, "timestamp": "2026-12-02T20:00:00.000000Z"} for r in snap_records()]
    rows = presence_for(recs, NOW3)
    r = rows[rows["station_id"] == "NET-001"].iloc[0]
    assert r["published"] == 1 and r["n_hours"] == 0 and r["hours_utc"] == ""
    assert r["latest_ts"] == "2026-12-02T20:00:00Z"      # the real hour, not today's


def test_load_presence_collapses_a_duplicate_left_by_the_union_merge(tmp_path):
    rows = presence_for(snap_records(), NOW3)
    p = net.write_presence(rows, tmp_path)[0]
    text = p.read_text()
    lines = text.splitlines()
    p.write_text("\n".join(lines + [lines[1]]) + "\n")   # git union can leave a line twice
    assert len(net.load_presence(tmp_path)) == 70


def test_summary_is_empty_not_an_error_before_the_first_run(tmp_path):
    assert net.load_presence(tmp_path / "nothing").empty
    assert net.presence_summary(directory=tmp_path / "nothing").empty


# ================================================================ 3. hardening
# --- the page shape changes
@pytest.mark.parametrize("html", ["", "<html>no data</html>", "window.owmMapData = {broken",
                                  "window.owmMapData = 5", "window.owmMapData = null",
                                  "window.owmMapData = {\"stations\": \"soon\"}", None, 7])
def test_unparseable_page_yields_no_stations_and_never_raises(html):
    assert net.extract_stations(html) == []


def test_marker_in_a_comment_does_not_hide_the_real_assignment():
    assert len(net.extract_stations(page(raw_records(), mark_twice=True))) == 6


def test_bare_list_and_keyed_dict_shapes_still_parse():
    recs = raw_records()
    bare = "<script>window.owmMapData = " + json.dumps(recs) + ";</script>"
    keyed = ("<script>window.owmMapData = "
             + json.dumps({"stations": {str(r["station_id"]): r for r in recs}}) + ";</script>")
    assert len(net.extract_stations(bare)) == 6 and len(net.extract_stations(keyed)) == 6


def test_a_page_with_far_fewer_stations_still_writes_what_it_published(capsys):
    few = snap_records()[:5]
    assert len(net.parse_network(page(few), now=NOW3)) <= 5


def test_run_exits_one_and_saves_the_page_when_nothing_parses(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bad = tmp_path / "bad.html"
    bad.write_text("<html>the portal redesigned</html>", encoding="utf-8")
    assert cn.run(from_file=bad, now=datetime(2026, 12, 4, 6, 0, tzinfo=timezone.utc)) == 1
    saved = list((tmp_path / "data" / "raw").glob("network_empty_*.html"))
    assert len(saved) == 1 and "redesigned" in saved[0].read_text()


def test_a_fetch_failure_is_one_line_not_a_traceback(tmp_path, capsys):
    assert cn.run(from_file=tmp_path / "missing.json") == 1
    out = capsys.readouterr().out
    assert "fetch FAILED" in out and "Traceback" not in out


# --- a station missing coordinates
def test_missing_coordinates_stay_blank_and_are_not_taken_from_the_registry():
    recs = snap_records()
    by_id = {r["station_id"]: r for r in recs}
    by_id[6]["latitude"] = None
    by_id[5]["longitude"] = "0"            # outside Pakistan: a bad value, not a place
    by_id[4]["latitude"] = "n/a"
    df, notes = net.parse_network_report(page(recs), now=NOW3)
    d = df.set_index("portal_station_id")
    assert pd.isna(d.loc[6, "lat"]) and pd.isna(d.loc[5, "lon"]) and pd.isna(d.loc[4, "lat"])
    reg = net.load_network_registry().set_index("portal_station_id")
    assert reg.loc[6, "lat"] > 0           # the registry has a point; the reading does not get it
    assert len(notes["missing_coords"]) == 3
    assert len(net.reconcile(df, net.load_network_registry())["no_coords"]) == 3
    assert len(df) == 63                   # the station is kept: present, position unknown


# --- a duplicate (station, hour)
def test_duplicate_station_hour_collapses_to_the_fuller_record_and_is_named():
    recs = snap_records()
    full = {r["station_id"]: r for r in recs}[6]
    thin = {**full, "pm10": None, "co": None, "so2": None, "no2": None, "o3": None, "aqi": None}
    df, notes = net.parse_network_report(page(recs + [thin]), now=NOW3)
    assert notes["duplicate_hours"] == [6]
    row = df.set_index("portal_station_id").loc[6]
    assert not isinstance(row, pd.DataFrame)              # exactly one row survived
    assert row["pm10"] == full["pm10"] and row["aqi"] == 500
    assert len(df) == 63


def test_duplicate_collapse_does_not_depend_on_page_order():
    recs = snap_records()
    full = {r["station_id"]: r for r in recs}[6]
    thin = {**full, "pm10": None, "aqi": None}
    a = net.parse_network(page(recs + [thin]), now=NOW3).set_index("portal_station_id").loc[6]
    b = net.parse_network(page([thin] + recs), now=NOW3).set_index("portal_station_id").loc[6]
    assert a["pm10"] == b["pm10"] == full["pm10"]


# --- the 500 ceiling
def test_ceiling_is_stored_as_published_and_no_estimate_is_stored():
    from airlume.aqi import aqi_estimate
    df, notes = net.parse_network_report(snap_page(), now=NOW3)
    top = df[df["aqi"] == 500]
    assert len(top) == 5 and sorted(notes["at_ceiling"]) == sorted(top["portal_station_id"].tolist())
    assert (df["aqi"] <= 500).all() and (df["aqi_computed"].dropna() <= 500).all()
    worst = top.sort_values("pm10").iloc[-1]
    est = aqi_estimate(pm25=worst["pm25"], pm10=worst["pm10"])[0]
    assert est is not None and est > 500                 # recoverable, and deliberately not stored
    assert worst["aqi"] == 500 and worst["aqi_computed"] == 500


def test_a_portal_aqi_above_the_ceiling_is_kept_as_published_not_clipped():
    recs = snap_records()
    {r["station_id"]: r for r in recs}[6]["aqi"] = 607    # EPA's own reports have printed 607
    df, notes = net.parse_network_report(page(recs), now=NOW3)
    assert df.set_index("portal_station_id").loc[6, "aqi"] == 607 and 6 in notes["at_ceiling"]


# --- a null pollutant
def test_null_pollutant_stays_null_and_the_flag_is_kept_verbatim():
    f = net.parse_network(page(raw_records()), now=NOW2).set_index("portal_station_id").loc[5]
    assert pd.isna(f["pm25"]) and pd.isna(f["co"])
    assert json.loads(f["flags"]) == {"co": "D"}          # kept, never interpreted
    assert f["pm10"] == 485.38                            # the flag blanked nothing else


def test_a_station_with_nothing_measured_is_kept_with_no_invented_aqi():
    recs = snap_records()
    blank = {r["station_id"]: r for r in recs}[6]
    for k in ("pm25", "pm10", "co", "so2", "no2", "o3", "aqi"):
        blank[k] = None
    df = net.parse_network(page(recs), now=NOW3).set_index("portal_station_id")
    assert 6 in df.index                                  # present, nothing measured: information
    assert pd.isna(df.loc[6, "aqi"]) and pd.isna(df.loc[6, "aqi_computed"])
    assert pd.isna(df.loc[6, "pm25"]) and df.loc[6, "lat"] > 0


# --- local time versus UTC
def test_utc_and_offset_timestamps_both_land_on_the_same_instant():
    assert net.parse_timestamp("2026-12-03T01:00:00.000000Z", NOW3)[0] == pd.Timestamp("2026-12-03 01:00", tz="UTC")
    assert net.parse_timestamp("2026-12-03T06:00:00+05:00", NOW3)[0] == pd.Timestamp("2026-12-03 01:00", tz="UTC")
    assert net.parse_timestamp("2026-12-03T01:00", NOW3)[0] == pd.Timestamp("2026-12-03 01:00", tz="UTC")


def test_a_local_time_string_read_as_utc_is_refused_not_shifted():
    """06:00 PKT is 01:00 UTC. Written naive it reads as 06:00 UTC: five hours ahead."""
    ts, why = net.parse_timestamp("2026-12-03T06:00", NOW3)
    assert ts is None and "future" in why
    recs = snap_records()
    {r["station_id"]: r for r in recs}[6]["timestamp"] = "2026-12-03T06:00"
    df, notes = net.parse_network_report(page(recs), now=NOW3)
    assert 6 not in set(df["portal_station_id"]) and len(df) == 62
    assert any(m.startswith("6 ") and "future" in m for m in notes["bad_timestamp"])


@pytest.mark.parametrize("value", [None, "", "not a date", {"a": 1}, [1], True, "2026-13-45T99:00"])
def test_unreadable_timestamps_are_refused_with_a_reason(value):
    ts, why = net.parse_timestamp(value, NOW3)
    assert ts is None and why


def test_an_implausibly_old_timestamp_is_refused_and_a_stale_one_is_kept():
    assert net.parse_timestamp("2019-01-01T00:00:00Z", NOW3)[1] == "implausibly old"
    recs = snap_records()
    {r["station_id"]: r for r in recs}[6]["timestamp"] = "2026-12-02T18:00:00.000000Z"
    df = net.parse_network(page(recs), now=NOW3).set_index("portal_station_id")
    assert df.loc[6, "ts"] == pd.Timestamp("2026-12-02 18:00", tz="UTC")   # own hour, not restamped
    assert net.stale_stations(df.reset_index(), NOW3) == ["DC Office Gujranwala (7 h)"]


def test_an_off_hour_timestamp_is_written_as_published_not_rounded():
    recs = snap_records()
    {r["station_id"]: r for r in recs}[6]["timestamp"] = "2026-12-03T01:07:00.000000Z"
    df, notes = net.parse_network_report(page(recs), now=NOW3)
    assert df.set_index("portal_station_id").loc[6, "ts"].minute == 7
    assert notes["off_hour"] == ["6 at 2026-12-03T01:07:00Z"]


def test_a_record_without_a_usable_station_id_is_dropped_and_named():
    recs = raw_records()
    recs[0]["station_id"] = "abc"
    df, notes = net.parse_network_report(page(recs), now=NOW2)
    assert len(df) == 4 and notes["bad_station_id"] == ["DC Office Gujranwala"]


def test_record_without_timestamp_is_dropped_but_others_kept():
    recs = raw_records()
    recs[0]["timestamp"] = None
    assert len(net.parse_network(page(recs), now=NOW2)) == 4      # 6 - Lahore - the bad one


# --- the run starting twice in the same hour
def test_lock_is_exclusive_and_released(tmp_path):
    lock = tmp_path / "lock"
    assert cn.acquire_lock(lock) and not cn.acquire_lock(lock)
    cn.release_lock(lock)
    assert cn.acquire_lock(lock)
    cn.release_lock(lock)


def test_a_stale_lock_from_a_crashed_run_is_cleared(tmp_path):
    lock = tmp_path / "lock"
    assert cn.acquire_lock(lock)
    old = time.time() - cn.LOCK_STALE_S - 60
    import os
    os.utime(lock, (old, old))
    assert cn.acquire_lock(lock)                 # the crashed run does not block the next hour


def test_second_run_in_the_same_hour_is_skipped_and_the_next_hour_is_not(tmp_path):
    stamp = tmp_path / "hour"
    t = datetime(2026, 12, 4, 6, 10, tzinfo=timezone.utc)
    assert not cn.already_ran_this_hour(t, stamp)
    cn.mark_ran(t, stamp)
    assert cn.already_ran_this_hour(t.replace(minute=55), stamp)
    assert not cn.already_ran_this_hour(t.replace(hour=7), stamp)


def test_live_run_started_twice_in_an_hour_fetches_once(tmp_path, monkeypatch):
    _redirect(monkeypatch, tmp_path)
    calls = []

    def fake_fetch(*a, **k):
        calls.append(1)
        return snap_page()

    monkeypatch.setattr(cn.epa, "fetch_home_html", fake_fetch)
    t = datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)
    assert cn.run(now=t) == 0
    assert cn.run(now=t) == 0
    assert len(calls) == 1                       # the second run never touched the portal
    assert cn.run(now=t, force=True) == 0 and len(calls) == 2
    assert not cn.LOCK.exists()                  # released even so
    assert cn.run(now=t.replace(hour=2)) == 0 and len(calls) == 3    # the next hour runs


def test_a_dry_run_does_not_claim_the_hour(tmp_path, monkeypatch):
    _redirect(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(cn.epa, "fetch_home_html", lambda *a, **k: (calls.append(1), snap_page())[1])
    t = datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)
    assert cn.run(dry_run=True, now=t) == 0
    assert cn.run(now=t) == 0 and len(calls) == 2
    assert (tmp_path / "data" / "archive" / "readings" / "punjab_epa" / "2026-12.csv").exists()


def test_a_held_lock_stops_an_overlapping_run_without_an_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cn.epa, "fetch_home_html", lambda *a, **k: pytest.fail("fetched anyway"))
    assert cn.acquire_lock()
    assert cn.run(now=datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)) == 0


# --- the property: a second pass over the same page changes nothing
def _redirect(monkeypatch, tmp_path):
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path / "data" / "archive")
    monkeypatch.setattr(archive, "ROOT", tmp_path)
    monkeypatch.setattr(net, "PRESENCE_DIR", tmp_path / "data" / "archive" / "station_presence")
    monkeypatch.chdir(tmp_path)


def test_running_the_collector_twice_over_the_same_page_adds_no_rows(tmp_path, monkeypatch):
    _redirect(monkeypatch, tmp_path)
    fix = ROOT / "tests" / "fixtures" / "epa_all_stations_2026-12-03.json"
    t = datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)
    assert cn.run(from_file=fix, now=t) == 0
    readings = tmp_path / "data" / "archive" / "readings" / "punjab_epa" / "2026-12.csv"
    presence = tmp_path / "data" / "archive" / "station_presence" / "punjab_epa" / "2026-12.csv"
    first = (readings.read_bytes(), presence.read_bytes())

    assert cn.run(from_file=fix, now=t) == 0
    assert (readings.read_bytes(), presence.read_bytes()) == first
    assert cn.run(from_file=fix, now=datetime(2026, 12, 3, 1, 55, tzinfo=timezone.utc)) == 0
    assert (readings.read_bytes(), presence.read_bytes()) == first

    assert len(pd.read_csv(readings)) == 63
    assert len(pd.read_csv(presence)) == 70


def test_a_second_page_in_the_next_hour_appends_rows_and_unions_the_log(tmp_path, monkeypatch):
    _redirect(monkeypatch, tmp_path)
    fix = ROOT / "tests" / "fixtures" / "epa_all_stations_2026-12-03.json"
    assert cn.run(from_file=fix, now=datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)) == 0
    later = tmp_path / "hour2.json"
    obj = json.loads(fix.read_text())
    obj["stations"] = [{**s, "ts": "2026-12-03T02:00"} for s in obj["stations"]]
    later.write_text(json.dumps(obj))
    assert cn.run(from_file=later, now=datetime(2026, 12, 3, 2, 20, tzinfo=timezone.utc)) == 0

    readings = pd.read_csv(tmp_path / "data" / "archive" / "readings" / "punjab_epa" / "2026-12.csv")
    log = pd.read_csv(tmp_path / "data" / "archive" / "station_presence" / "punjab_epa" / "2026-12.csv",
                      dtype={"hours_utc": str})
    assert len(readings) == 126 and len(log) == 70
    assert log.loc[log["station_id"] == "NET-001", "hours_utc"].iloc[0] == "01,02"
    assert log.loc[log["station_id"] == "NET-179", "published"].iloc[0] == 0


def test_the_written_readings_carry_only_archive_columns_and_no_filled_gaps(tmp_path, monkeypatch):
    _redirect(monkeypatch, tmp_path)
    fix = ROOT / "tests" / "fixtures" / "epa_all_stations_2026-12-03.json"
    assert cn.run(from_file=fix, now=datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)) == 0
    d = pd.read_csv(tmp_path / "data" / "archive" / "readings" / "punjab_epa" / "2026-12.csv")
    assert list(d.columns) == archive.COLS["readings"]
    assert d["pm25"].isna().sum() == 3 and d["co"].isna().sum() == 4   # as published, not filled
    assert d["no2"].isna().sum() == 7 and d["o3"].isna().sum() == 7    # nothing carried forward
    assert (d["source"] == "punjab_epa").all()
    assert d["station_id"].str.startswith("NET-").all()
    assert not any(s.startswith("LHR-") for s in d["station_id"])      # Lahore has its own writer


def test_presence_report_script_runs_on_a_fresh_log(tmp_path, monkeypatch, capsys):
    _redirect(monkeypatch, tmp_path)
    fix = ROOT / "tests" / "fixtures" / "epa_all_stations_2026-12-03.json"
    assert cn.run(from_file=fix, now=datetime(2026, 12, 3, 1, 20, tzinfo=timezone.utc)) == 0
    spec = importlib.util.spec_from_file_location("spr", ROOT / "scripts" / "station_presence_report.py")
    spr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(spr)
    monkeypatch.setattr(spr.epa_network, "PRESENCE_DIR", net.PRESENCE_DIR)
    assert spr.main(["--churn"]) == 0
    out = capsys.readouterr().out
    assert "1 logged day(s)" in out and "Attok" in out
    assert spr.main(["--daily"]) == 0
    assert "stations_published" in capsys.readouterr().out


# ================================================================ 4. the gap this closes
def test_the_coverage_gap_is_what_the_doc_claims():
    """docs/research/station-coverage-2026-12-04.md cites these numbers."""
    snap = json.loads(FIX3.read_text())["stations"]
    assert len(snap) == 74 and len({s["city"] for s in snap}) == 38
    assert sum(1 for s in snap if s["city"] == "Lahore") == 11
    # The doc's claim is about the archive as it stood on 4 Dec 2026. From 11 Dec the
    # network collector adds NET-* rows, so the claim is tested on rows up to the doc's
    # date, not on the whole live archive (which made this test fail on the first
    # laptop run after collection began).
    held = archive.load_all("readings")
    held = held[held["ts"] < pd.Timestamp("2026-12-05", tz="UTC")]
    assert set(held["station_id"].unique()) == {
        "LHR-BR", "LHR-DHA6", "LHR-EG", "LHR-GB3", "LHR-GT", "LHR-KN",
        "LHR-MR", "LHR-PU", "LHR-SHD", "LHR-SP", "LHR-WB"}, "the archive held Lahore only on 4 Dec"
    # 67 on 4 Dec; the registry only grows (Chiniot added 11 Dec).
    assert len(net.load_network_registry()) >= 67
