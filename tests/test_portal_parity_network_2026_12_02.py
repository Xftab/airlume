"""All-city network, Town-wise table, near-me, share, FAQ, labels, export gate, forecast head-to-head."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airlume import export as export_mod
from airlume.app.labels import LABELS, t
from airlume.collectors import epa_network as net
from airlume.forecast.head_to_head import CAMS, EPA, compare
from airlume.insights.faq import faq_items
from airlume.insights.near_me import near_me_sentence, nearest_stations, valid_point
from airlume.insights.share import read_params, share_params, share_text, share_url
from airlume.insights.station_table import city_summary, reporting_count, town_table

FIX = Path(__file__).parent / "fixtures" / "epa_home_stations_2026-12-02.json"
NOW = datetime(2026, 12, 2, 7, 30, tzinfo=timezone.utc)


def page(records=None) -> str:
    recs = records if records is not None else json.loads(FIX.read_text())
    return ("<html><script>var a = {x: 1}; function f(){ return {y:2}; }</script>"
            "<script>window.owmMapData = " + json.dumps({"stations": recs, "aqiRanges": [], "windData": {}})
            + ";\nwindow.other = {z: 3};</script></html>")


# ---------------------------------------------------------------- parser
def test_extract_finds_all_records_despite_other_braces():
    assert len(net.extract_stations(page())) == 6


@pytest.mark.parametrize("html", ["", "<html>no data</html>", "window.owmMapData = {broken", "window.owmMapData = 5"])
def test_extract_returns_empty_on_anything_else(html):
    assert net.extract_stations(html) == []


def test_lahore_excluded_by_default_included_on_request():
    assert "Lahore" not in set(net.parse_network(page())["city"])
    assert "Lahore" in set(net.parse_network(page(), include_lahore=True)["city"])


def test_values_ids_and_timestamps():
    df = net.parse_network(page()).set_index("portal_station_id")
    g = df.loc[6]
    assert g["station_id"] == "NET-006" and g["pm10"] == 767.0 and g["aqi"] == 500
    assert str(g["ts"]) == "2026-12-02 07:00:00+00:00" and g["city"] == "Gujranwala"
    assert g["portal_dominant"] == "PM10" and g["source"] == "punjab_epa"


def test_missing_values_stay_missing_and_flag_is_kept_verbatim():
    f = net.parse_network(page()).set_index("portal_station_id").loc[5]
    assert pd.isna(f["pm25"]) and pd.isna(f["co"])
    assert json.loads(f["flags"]) == {"co": "D"}          # kept, never interpreted
    assert f["pm10"] == 485.38                             # flag did not blank anything else


def test_bad_coordinates_become_blank_not_clamped():
    recs = json.loads(FIX.read_text())
    recs[0]["latitude"] = "0.0"
    recs[1]["longitude"] = "abc"
    df = net.parse_network(page(recs)).set_index("portal_station_id")
    assert pd.isna(df.loc[6, "lat"]) and pd.isna(df.loc[5, "lon"])


def test_record_without_timestamp_is_dropped_but_others_kept():
    recs = json.loads(FIX.read_text())
    recs[0]["timestamp"] = None
    assert len(net.parse_network(page(recs))) == 4          # 6 - Lahore - the bad one


def test_columns_fit_the_archive_schema():
    from airlume.pipeline.archive import COLS
    assert set(COLS["readings"]) <= set(net.parse_network(page()).columns)


# ---------------------------------------------------------------- registry
def test_registry_file_is_sound():
    # 66 on 2 Dec 2026; DD Development Bahawalnagar (209) appeared on the page on 3 Dec and
    # was added. The four the portal dropped the same day are kept, not deleted: see
    # tests/test_network_collection_2026_12_04.py and docs/research/station-coverage-2026-12-04.md.
    reg = net.load_network_registry()
    assert len(reg) == 69 and reg["station_id"].is_unique and reg["portal_station_id"].is_unique  # + Chiniot (11 Dec), Chakwal DC (24 Dec)
    assert not (reg["city"].str.lower() == "lahore").any()
    assert reg["lat"].between(*net._LAT).all() and reg["lon"].between(*net._LON).all()
    assert reg["station_id"].tolist() == [net.network_station_id(p) for p in reg["portal_station_id"]]
    assert reg["city"].nunique() == 40


def test_reconcile_reports_new_absent_and_moved():
    reg = net.load_network_registry()
    recs = json.loads(FIX.read_text())
    recs.append({**recs[0], "station_id": 999, "station_name": "Brand New", "city": "Gujranwala"})
    recs[2]["latitude"] = "31.5"                           # Taunsa moved ~130 km
    df = net.parse_network(page(recs))
    rec = net.reconcile(df, reg)
    assert rec["new"] == ["Brand New"]
    assert "AC Office Taunsa" not in rec["absent"] and "DC Office Kasur" in rec["absent"]
    assert any("Taunsa" in m and "km" in m for m in rec["moved"])


# ---------------------------------------------------------------- town table
def latest():
    df = net.parse_network(page(), include_lahore=True)
    return df


def test_town_table_ranks_reporting_first_and_flags_ceiling():
    tt = town_table(latest(), "Gujranwala", NOW)
    assert tt.iloc[0]["station"] == "DC Office Gujranwala" and tt.iloc[0]["rank"] == 1
    assert bool(tt.iloc[0]["at_ceiling"]) and tt.iloc[0]["level"] == "Hazardous"


def test_stale_station_is_not_reporting_and_shows_no_stale_values():
    tt = town_table(latest(), "Attock", datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc))   # 6 h after its 06:00 reading
    r = tt.iloc[0]
    assert r["status"].startswith("not reporting since") and pd.isna(r["aqi"]) and pd.isna(r["pm10"]) and r["rank"] is None


def test_expected_station_with_no_reading_is_listed():
    exp = pd.DataFrame({"station_id": ["NET-179", "NET-204"], "name": ["Attok", "Suthra Punjab Office Fateh Jang"]})
    tt = town_table(latest(), "Attock", NOW, expected=exp)
    assert len(tt) == 2 and (tt["status"] == "never reported").sum() == 1
    assert reporting_count(latest(), "Attock", NOW, expected_n=2) == (1, 2)


def test_city_summary_orders_by_worst_and_counts_ceiling():
    cs = city_summary(latest(), NOW, net.load_network_registry())
    assert cs.iloc[0]["city"] == "Gujranwala" and cs.iloc[0]["stations_at_ceiling"] == 1
    kasur = cs[cs["city"] == "Kasur"].iloc[0]
    assert kasur["reporting"] == 0 and pd.isna(kasur["worst"]) and kasur["expected"] == 2


# ---------------------------------------------------------------- near me
STN = pd.DataFrame({"station_id": ["a", "b"], "name": ["A", "B"], "city": ["Lahore", "Lahore"],
                    "lat": [31.55, 31.60], "lon": [74.34, 74.50], "aqi": [300.0, None]})


def test_nearest_sorted_with_distance_and_no_value_invented():
    f = nearest_stations(31.56, 74.35, STN, k=2)
    assert [n.station_id for n in f] == ["a", "b"] and f[0].km < f[1].km and f[1].aqi is None
    assert "no current reading" in near_me_sentence([f[1]])


def test_far_point_gets_no_reading():
    f = nearest_stations(34.0, 71.0, STN)
    assert f == [] and "does not estimate" in near_me_sentence(f)


@pytest.mark.parametrize("lat,lon", [(0, 0), (91, 74), ("x", 74), (None, None), (float("nan"), 74), (31.5, 200)])
def test_invalid_points_rejected(lat, lon):
    assert not valid_point(lat, lon) and nearest_stations(lat, lon, STN) == []


# ---------------------------------------------------------------- share
def test_share_whitelists_and_limits():
    p = share_params(question="x" * 500, city="Lahore", view="evil", lang="fr")
    assert set(p) == {"q", "city"} and len(p["q"]) == 200


def test_share_url_encodes_and_strips_control_chars():
    u = share_url("https://app.example/", question="lahore & <script>\n1=1", city="Lahore", view="week")
    assert "<script>" not in u and "%3Cscript%3E" in u and "\n" not in u and "view=week" in u


def test_read_params_handles_lists_and_junk():
    assert read_params({"q": ["hello"], "view": ["nope"], "lang": ["ur"], "evil": ["x"]}) == {"q": "hello", "lang": "ur"}
    assert read_params({}) == {}


def test_share_text_has_number_band_time_and_source():
    s = share_text("Lahore", 409, "Hazardous", "12:00 PM, 2 Dec")
    assert "409" in s and "Hazardous" in s and "Punjab EPA" in s
    assert "no current reading" in share_text("Lahore", None, "", "")


# ---------------------------------------------------------------- faq
def test_faq_names_worst_and_warns_about_ceiling_ties():
    d = latest().copy()
    d.loc[d["city"] == "Gujranwala", "aqi"] = 500
    extra = d[d["city"] == "Gujranwala"].copy(); extra["station_id"] = "NET-X"; extra["name"] = "Second"
    tt = town_table(pd.concat([d, extra], ignore_index=True), "Gujranwala", NOW)
    q = dict(faq_items("Gujranwala", tt, "12:00 PM"))
    assert "2 stations are at the 500 ceiling" in q["Which area is worst?"]
    assert q["How many stations are reporting?"] == "2 of 2 stations in Gujranwala."
    assert "Good 0-50" in q["What do the colours and bands mean?"]


def test_faq_when_nothing_reports():
    tt = town_table(latest(), "Attock", datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc))
    q = dict(faq_items("Attock", tt, "-"))
    assert "no station is reporting" in q["What is the air quality in Attock now?"]


# ---------------------------------------------------------------- labels
def test_every_english_label_has_urdu_and_fallback_works():
    assert set(LABELS["en"]) == set(LABELS["ur"])
    assert t("Hazardous", "ur") != "Hazardous" and t("Hazardous", "xx") == "Hazardous" and t("nonsense", "ur") == "nonsense"


# ---------------------------------------------------------------- export gate
def test_export_is_off_by_default():
    assert export_mod.export_allowed() is False
    with pytest.raises(PermissionError):
        export_mod.to_csv(pd.DataFrame({"a": [1]}))


def test_export_when_allowed_has_attribution_and_neutralises_formulas(monkeypatch):
    monkeypatch.setattr(export_mod, "REDISTRIBUTION_CONFIRMED", True)
    out = export_mod.to_csv(pd.DataFrame({"name": ["=HYPERLINK(\"x\")", "ok"], "v": [1, 2]}))
    assert out.startswith("# " + export_mod.ATTRIBUTION) and "'=HYPERLINK" in out and ",1" in out


# ---------------------------------------------------------------- head to head
def _err(n_days=12, epa_bias=5, cams_bias=60, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    base = pd.Timestamp("2026-11-10", tz="UTC")
    for d in range(n_days):
        for h in range(24):
            tgt = base + pd.Timedelta(days=d, hours=h)
            actual = 200 + 50 * rng.standard_normal()
            for src, bias in ((EPA, epa_bias), (CAMS, cams_bias)):
                for lead in (3, 9):
                    rows.append({"issued_at": tgt - pd.Timedelta(hours=lead), "target_ts": tgt, "horizon_h": lead,
                                 "forecast": actual + bias + 10 * rng.standard_normal(), "actual": actual,
                                 "source": src, "persist_24h": actual + 60 * rng.standard_normal(), "persist_last": actual})
    return pd.DataFrame(rows)


def test_compare_finds_the_better_source_with_an_interval():
    out = compare(_err(), n_boot=300)
    row = out[out["lead time"] == "all"].iloc[0]
    assert row["EPA minus CAMS"] < -40 and row["ci high"] < 0 and row["days"] in (12, 13)   # Karachi day boundaries split the last UTC day
    assert row["EPA skill vs yesterday"] > row["CAMS skill vs yesterday"]
    assert set(out["lead time"]) == {"all", "1-6 h", "7-12 h"}      # no 13-24 rows, so no 13-24 line


def test_compare_pairs_on_same_target_and_lead_only():
    e = _err()
    e = e[~((e["source"] == CAMS) & (e["horizon_h"] == 9))]          # CAMS has no 9 h forecasts
    out = compare(e, n_boot=100)
    assert "7-12 h" not in set(out["lead time"])


def test_compare_empty_or_one_source_is_empty():
    assert compare(pd.DataFrame()).empty
    assert compare(_err()[lambda d: d["source"] == EPA]).empty


# ---------------------------------------------------------------- store join and alerts
def test_network_latest_joins_registry():
    from airlume.insights.station_table import network_latest
    from airlume.pipeline.store import Store
    s = Store(":memory:")
    s.upsert_readings(net.parse_network(page()))
    out = network_latest(s, net.load_network_registry())
    assert set(out["station_id"]) == {"NET-006", "NET-005", "NET-187", "NET-179", "NET-186"}
    row = out[out["station_id"] == "NET-187"].iloc[0]
    assert row["city"] == "Taunsa" and row["name"] == "AC Office Taunsa" and row["aqi"] == 256
    tt = town_table(out, "Taunsa", NOW, expected=net.load_network_registry().query("city == 'Taunsa'"))
    assert tt.iloc[0]["status"] == "reporting" and tt.iloc[0]["level"] == "Unhealthy"


def test_alert_fires_once_and_rearms_with_hysteresis():
    from airlume.insights.alerts import AlertState, step
    st, fired = AlertState(), []
    for a in [150, 210, 250, 260, 195, 205, 150, 210]:     # threshold 200
        st, f = step(st, a, 200)
        fired.append(f)
    # fires at 210; 195 is not 10 below 200, so no re-arm and 205 is silent; 150 re-arms; 210 fires again
    assert fired == [False, True, False, False, False, False, False, True]


def test_alert_ignores_gaps_stale_and_bad_thresholds():
    from airlume.insights.alerts import AlertState, step, valid_threshold, alert_text
    s = AlertState()
    assert step(s, None, 200) == (s, False)
    assert step(s, float("nan"), 200) == (s, False)
    assert step(s, 400, 200, stale=True) == (s, False)
    assert step(s, 400, 5) == (s, False) and step(s, 400, "abc") == (s, False)
    assert valid_threshold(200) and not valid_threshold(49) and not valid_threshold(501) and not valid_threshold(200.5)
    assert "not medical advice" in alert_text("Lahore", 409, "Hazardous", 200, "12:00 PM")
