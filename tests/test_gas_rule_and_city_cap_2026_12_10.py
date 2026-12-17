"""The gas rule and the city-level 500 cap: the two decisions taken on 10 December 2026.

Both were found by reconstruction and left undecided because K was unreachable
(`claude/30` section 4, `claude/31` section 4). Both are settled the same way as the
2 December ceiling decision, and that shape is the thing these tests pin:

    the canonical value follows the portal, and the display says what it hides.

1. **The gas rule.** From about 12 November 2026 the portal publishes the PM
   sub-index whenever PM is reported, even where a gas is higher on EPA Punjab's own
   published table. `aqi_from_concentrations` reproduces that when given the hour, so
   the number the app shows is the number the portal shows and W1 still scores what
   the public sees. `gas_on_published_table` recovers what is left out, and the
   answer sentence names it.

2. **The city cap.** The published city figure is the mean of the published station
   indices, each already truncated at 500, so on about half of all Lahore hours the
   headline is held down -- median 13 points, up to 113. The canonical city value
   stays the portal's; a labelled line says what the mean is hiding, and says nothing
   at all unless the hour can be reconstructed exactly.

The numbers in the fixtures are real archived rows, not invented ones, so a change
in the table or in the aggregation rule breaks a test rather than passing quietly.
"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from airlume.aqi import (PK_GAS_IGNORED_FROM, CityCapEstimate, aqi_from_concentrations,
                         city_cap_estimate, city_index, gas_on_published_table,
                         gases_count_at, round_half_up, sub_index)
from airlume.nl.answer import answer
from airlume.nl.resolve import resolve
from airlume.nl.stub_router import route
from airlume.pipeline.store import Store

PKT = ZoneInfo("Asia/Karachi")


# --- 1. the dated gas rule ---------------------------------------------------
# Three archived rows, named in claude/30 section 4, plus the out-of-sample hour that
# claude/31 section 2 said might not arrive before spring and arrived on 8 December.

def test_the_portal_prints_pm_and_so_do_we_when_given_the_hour():
    """13 Nov 2026 19:00 PKT, LHR-GT. CO 21.48 mg/m3 is 277 on the published table;
    the portal published 212, the PM10 sub-index, and named PM10 as dominant."""
    kw = dict(pm25=126.2, pm10=361.13, co=21.48, so2=54.62, no2=58.42, o3=1.43)
    ts = datetime(2026, 11, 13, 14, tzinfo=timezone.utc)      # 19:00 PKT
    assert aqi_from_concentrations(**kw, ts=ts) == (212, "pm10")
    assert aqi_from_concentrations(**kw) == (277, "co")        # the published table


def test_gases_still_count_when_pm_is_missing():
    """12 Nov 2026 23:00 PKT, LHR-EG: no PM reported, and the portal published 61 --
    exactly the hourly CO sub-index. The only PM-missing hour in the archive, and the
    evidence that the gas monitors are alive and only the combination changed."""
    ts = datetime(2026, 11, 12, 18, tzinfo=timezone.utc)      # 23:00 PKT
    assert aqi_from_concentrations(pm25=None, pm10=None, co=3.07, so2=4.25,
                                   no2=45.22, o3=11.72, ts=ts) == (61, "co")


def test_earlier_hours_are_untouched():
    """7 Nov 2026 20:00 PKT, LHR-GT: CO 24.1 mg/m3, portal 294, gas-set and still so.
    The Annexure IV CO bands are not what changed, and the rule must not rewrite
    history: 19.28 mg/m3 is 262 on that table, as claude/30 records."""
    ts = datetime(2026, 11, 7, 15, tzinfo=timezone.utc)       # 20:00 PKT
    kw = dict(pm25=182.32, pm10=309.95, co=24.1, so2=60.81, no2=61.95, o3=0.85)
    assert aqi_from_concentrations(**kw, ts=ts) == (294, "co")
    assert aqi_from_concentrations(**kw) == (294, "co")
    assert sub_index("co", 19.28) == 262


def test_the_first_out_of_sample_decisive_hour():
    """8 Dec 2026 17:00 PKT, LHR-GB3 -- archived after the 7 Dec 18:00 hold-out line.

    NO2 132.94 ug/m3 is 154 on the published table and PM10 244.23 is 147. The portal
    published 147 and named PM10. The rule was fitted on 27 decisive hours to 1 Dec
    and had no out-of-sample decisive hour at all on 8 Dec; this is the first, and it
    went the rule's way. Counting gases is wrong here by 7 points.
    """
    kw = dict(pm25=44.3, pm10=244.23, co=4.26, so2=19.62, no2=132.94, o3=8.25)
    ts = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)       # 17:00 PKT
    assert aqi_from_concentrations(**kw, ts=ts) == (147, "pm10")
    assert aqi_from_concentrations(**kw) == (154, "no2")


def test_the_rule_is_dated_not_permanent():
    assert gases_count_at(pd.Timestamp("2026-11-11 18:00", tz=PKT))
    assert not gases_count_at(pd.Timestamp("2026-11-12 00:00", tz=PKT))
    assert PK_GAS_IGNORED_FROM == datetime(2026, 11, 11, 19, tzinfo=timezone.utc)


def test_without_an_hour_the_published_table_is_used():
    """Every existing caller passes no `ts` and must keep the table's own answer:
    the maximum over all six pollutants, which is what Annexure IV says to do."""
    assert aqi_from_concentrations(pm25=126.2, pm10=361.13, co=21.48) == (277, "co")


def test_the_display_path_reports_the_gas_only_when_it_out_reads_pm():
    assert gas_on_published_table(pm25=126.2, pm10=361.13, co=21.48) == (277, "co")
    # PM well above every gas: nothing worth a sentence
    assert gas_on_published_table(pm25=594.0, pm10=987.61, co=1.0) == (None, None)
    # a gas past its last fitted band is refused upstream and cannot appear here
    assert gas_on_published_table(pm25=10.0, pm10=10.0, co=45.0) == (None, None)


def test_a_gas_is_never_estimated_into_the_city_or_station_ceiling():
    """Only PM is estimated above 500 (claude/23 section 3.4); this stays true."""
    assert gas_on_published_table(pm25=None, pm10=None, so2=1700.0) == (None, None)


# --- 2. the published city index and its ceiling -----------------------------

_22NOV = [("LHR-BR", 365.11, 607.83, 458), ("LHR-DHA6", 328.0, 535.98, 386),
          ("LHR-EG", 381.22, 604.91, 455), ("LHR-GB3", 78.19, 680.83, 500),
          ("LHR-GT", 594.0, 987.61, 500), ("LHR-KN", 471.7, 884.0, 500),
          ("LHR-MR", 480.63, 958.83, 500), ("LHR-PU", 243.82, 526.89, 377),
          ("LHR-SHD", 527.16, 988.06, 500), ("LHR-SP", 458.47, 660.69, 500),
          ("LHR-WB", 154.4, 251.83, 205)]
_22NOV_TS = datetime(2026, 11, 21, 20, tzinfo=timezone.utc)      # 22 Nov 01:00 PKT
_22NOV_CITY = 444

_7DEC = [("LHR-BR", 76.02, 191.75, 152), ("LHR-DHA6", 79.06, 197.73, 154),
         ("LHR-EG", 53.58, 306.85, 179), ("LHR-GB3", 43.38, 312.59, 182),
         ("LHR-GT", 83.92, 198.0, 157), ("LHR-KN", 102.55, 287.0, 169),
         ("LHR-MR", 111.93, 373.73, 224), ("LHR-PU", 61.86, 207.11, 134),
         ("LHR-SHD", 109.39, 234.36, 173), ("LHR-SP", 93.39, 193.47, 163),
         ("LHR-WB", 87.25, 156.18, 159)]
_7DEC_TS = datetime(2026, 12, 7, 14, tzinfo=timezone.utc)        # 7 Dec 19:00 PKT
_7DEC_CITY = 168


def _rows(fixture):
    return [(aqi, pm25, pm10) for _, pm25, pm10, aqi in fixture]


def test_the_city_index_is_the_rounded_mean_of_the_published_station_indices():
    """251 of 251 exact on the hours where our archive holds the portal's own count."""
    assert city_index([a for a, _, _ in _rows(_22NOV)]) == _22NOV_CITY
    assert city_index([a for a, _, _ in _rows(_7DEC)]) == _7DEC_CITY


def test_a_tie_rounds_up_which_is_what_separates_it_from_bankers_rounding():
    """27 Nov 2026 19:00 PKT: ten stations, mean exactly 220.5, portal published 221.
    The one tie in 251 hours, and the whole of the difference between 100% and 99.6%."""
    ten = [165, 162, 219, 269, 309, 197, 290, 180, 273, 141]
    assert sum(ten) / len(ten) == 220.5
    assert city_index(ten) == 221
    assert round_half_up(220.5) == 221 and round(220.5) == 220


def test_the_ceiling_in_the_city_mean_is_named_and_quantified():
    """22 Nov 01:00: six of eleven stations published at 500, city published 444.
    Averaging the above-ceiling estimates instead puts it at 557 -- 113 points."""
    est = city_cap_estimate(_rows(_22NOV), 11, _22NOV_CITY)
    assert est == CityCapEstimate(published=444, estimate=557, capped=6, n_stations=11)


def test_nothing_is_said_when_nothing_is_hidden():
    """7 Dec 19:00: eleven stations, none at the ceiling, so no extra line."""
    assert city_cap_estimate(_rows(_7DEC), 11, _7DEC_CITY) is None


def test_nothing_is_said_when_our_station_set_is_not_the_portals():
    """At 45% capture this is the common case: on 10 Dec only 251 of 542 matched
    Lahore city-hours held the full set. A mean over a subset is not the portal's."""
    short = _rows(_22NOV)[:-1]
    assert city_cap_estimate(short, 11, _22NOV_CITY) is None
    assert city_cap_estimate(_rows(_22NOV), None, _22NOV_CITY) is None
    assert city_cap_estimate(_rows(_22NOV), 12, _22NOV_CITY) is None


def test_nothing_is_said_when_the_rule_does_not_reproduce_the_published_figure():
    """The portal has changed its arithmetic unannounced three times in five weeks.
    If it changes a fourth time this line disappears instead of printing a number."""
    assert city_cap_estimate(_rows(_22NOV), 11, 400) is None


def test_nothing_is_said_when_a_capped_station_is_past_the_plausibility_bound():
    """A PM10 of 1821 is a suspected sensor spike and `aqi_estimate` refuses it; the
    mean then has no honest estimate either, so the figure is withheld rather than
    computed from ten good stations and one refusal."""
    rows = _rows(_22NOV)[:-1] + [(500.0, 154.4, 1821.0)]
    assert city_cap_estimate(rows, 11, city_index([a for a, _, _ in rows])) is None


def test_a_missing_station_count_is_not_a_crash():
    """`n_stations` comes back as pandas NA for the 35 cities that store an index with
    no station count, and NA is neither None nor a float: it reached int() and raised
    while this line was being wired in. Every input is converted or refused."""
    rows = _rows(_22NOV)
    assert city_cap_estimate(rows, pd.NA, _22NOV_CITY) is None
    assert city_cap_estimate(rows, float("nan"), _22NOV_CITY) is None
    assert city_cap_estimate(rows, 11, pd.NA) is None
    assert city_cap_estimate([(pd.NA, 594.0, 987.61)], 1, 500) is None
    assert city_index([pd.NA, 100, 200]) == 150          # NA skipped, not fatal
    assert city_index([pd.NA]) is None


def test_a_blank_station_count_falls_back_to_the_registered_network(tmp_path, registry):
    """The portal leaves `n_stations` blank on 211 of 542 matched Lahore city-hours.
    Requiring it silenced the line on 184 hours where we hold all eleven stations and
    the rule is exact (184 of 184), so a blank count falls back to the registry's own
    count. The reproduction check stays the real guard."""
    s = _store(tmp_path, "blank.duckdb", _22NOV, _22NOV_TS, _22NOV_CITY, None)
    now = _22NOV_TS.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("How is the air in Lahore right now?"), registry, now),
               s, registry, now=now)
    assert "444" in a and "557" in a


def test_a_blank_station_count_still_needs_the_whole_network(tmp_path, registry):
    """Ten of eleven stored and no count published: the fallback must not pretend."""
    s = _store(tmp_path, "blankshort.duckdb", _22NOV[:-1], _22NOV_TS, _22NOV_CITY, None)
    now = _22NOV_TS.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("How is the air in Lahore right now?"), registry, now),
               s, registry, now=now)
    assert "444" in a and "nearer" not in a


def test_a_city_with_no_stations_of_ours_says_nothing(tmp_path, registry):
    """35 of the 36 mapped cities have no station rows at all, so there is no mean to
    reconstruct and nothing may be claimed about their ceiling."""
    ts = datetime(2026, 12, 7, 14, tzinfo=timezone.utc)
    s = Store(tmp_path / "other.duckdb")
    s.upsert_city_hourly(pd.DataFrame([
        {"city_id": "PB-MUX", "ts": ts, "pm25": None, "pm10": None, "aqi": 500,
         "n_stations": None, "source": "punjab_epa"}]))
    now = ts.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("What is the AQI in Multan right now?"), registry, now),
               s, registry, now=now)
    assert "500" in a and "nearer" not in a


# --- 3. what the app actually says -------------------------------------------

def _store(tmp_path, name, fixture, ts, city_aqi, n_stations) -> Store:
    s = Store(tmp_path / name)
    s.upsert_readings(pd.DataFrame([
        {"station_id": sid, "ts": ts, "pm25": pm25, "pm10": pm10, "aqi": aqi,
         "aqi_computed": aqi, "source": "punjab_epa"}
        for sid, pm25, pm10, aqi in fixture]))
    s.upsert_city_hourly(pd.DataFrame([
        {"city_id": "PB-LHE", "ts": ts, "pm25": None, "pm10": None, "aqi": city_aqi,
         "n_stations": n_stations, "source": "punjab_epa"}]))
    return s


def test_the_city_answer_keeps_the_portals_figure_and_adds_the_line(tmp_path, registry):
    """Both numbers on one screen, and the published one is still the answer."""
    s = _store(tmp_path, "cap.duckdb", _22NOV, _22NOV_TS, _22NOV_CITY, 11)
    now = _22NOV_TS.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("How is the air in Lahore right now?"), registry, now),
               s, registry, now=now)
    assert "444" in a                      # the portal's figure, unchanged
    assert "557" in a and "500 ceiling" in a
    assert a.index("444") < a.index("557")  # the published number leads
    assert "6 of Lahore's 11 stations" in a


def test_the_city_answer_says_nothing_extra_on_a_clean_hour(tmp_path, registry):
    s = _store(tmp_path, "clean.duckdb", _7DEC, _7DEC_TS, _7DEC_CITY, 11)
    now = _7DEC_TS.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("How is the air in Lahore right now?"), registry, now),
               s, registry, now=now)
    assert "168" in a
    assert "ceiling" not in a and "nearer" not in a


def test_the_city_answer_is_silent_when_the_hour_cannot_be_reconstructed(tmp_path, registry):
    """Ten of the eleven stations stored, portal counted eleven: no line."""
    s = _store(tmp_path, "short.duckdb", _22NOV[:-1], _22NOV_TS, _22NOV_CITY, 11)
    now = _22NOV_TS.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("How is the air in Lahore right now?"), registry, now),
               s, registry, now=now)
    assert "444" in a
    assert "nearer" not in a


def test_a_station_answer_names_the_gas_the_portal_leaves_out(tmp_path, registry):
    """13 Nov 19:00 at GT Road: the portal says 212, its own table says CO is 277."""
    ts = datetime(2026, 11, 13, 14, tzinfo=timezone.utc)
    s = Store(tmp_path / "gas.duckdb")
    s.upsert_readings(pd.DataFrame([
        {"station_id": "LHR-GT", "ts": ts, "pm25": 126.2, "pm10": 361.13, "co": 21.48,
         "so2": 54.62, "no2": 58.42, "o3": 1.43, "aqi": 212, "aqi_computed": 212,
         "source": "punjab_epa"}]))
    now = ts.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("What is the AQI at GT Road right now?"), registry, now),
               s, registry, now=now)
    assert "212" in a                       # still the published figure
    assert "277" in a and "Carbon monoxide" in a
    assert "published breakpoint table" in a


def test_a_station_answer_stays_quiet_when_pm_leads(tmp_path, registry):
    ts = datetime(2026, 12, 7, 14, tzinfo=timezone.utc)
    s = Store(tmp_path / "quiet.duckdb")
    s.upsert_readings(pd.DataFrame([
        {"station_id": "LHR-GT", "ts": ts, "pm25": 83.92, "pm10": 198.0, "co": 1.2,
         "so2": 9.0, "no2": 30.0, "o3": 5.0, "aqi": 157, "aqi_computed": 157,
         "source": "punjab_epa"}]))
    now = ts.astimezone(PKT) + pd.Timedelta(minutes=20)
    a = answer(resolve(route("What is the AQI at GT Road right now?"), registry, now),
               s, registry, now=now)
    assert "157" in a
    assert "published breakpoint table" not in a
