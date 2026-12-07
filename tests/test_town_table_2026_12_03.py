import re

import pandas as pd

from airlume.insights.station_table import city_summary, town_table
from airlume.viz.town_table import table_html

NOW = pd.Timestamp("2026-12-03T02:00", tz="UTC")


def latest():
    return pd.DataFrame([
        {"station_id": 1, "name": "A", "city": "Lahore", "ts": "2026-12-03T01:00", "aqi": 150, "pm25": 60, "pm10": 90, "co": 1, "so2": 1, "no2": 1, "o3": 1},
        {"station_id": 2, "name": "B <img src=x onerror=alert(1)>", "city": "Lahore", "ts": "2026-12-03T01:00", "aqi": 500, "pm25": 400, "pm10": None, "co": 1, "so2": 1, "no2": 1, "o3": 1},
        {"station_id": 3, "name": "Old", "city": "Lahore", "ts": "2026-12-02T01:00", "aqi": 300, "pm25": 200, "pm10": 1, "co": 1, "so2": 1, "no2": 1, "o3": 1},
        {"station_id": 4, "name": "C", "city": "Kasur", "ts": "2026-12-03T01:00", "aqi": 90, "pm25": 20, "pm10": 1, "co": 1, "so2": 1, "no2": 1, "o3": 1},
        {"station_id": 5, "name": "D", "city": "Okara", "ts": "2026-12-01T01:00", "aqi": 80, "pm25": 20, "pm10": 1, "co": 1, "so2": 1, "no2": 1, "o3": 1},
    ])


def stations_html():
    return table_html(town_table(latest(), "Lahore", NOW))


def test_escaping_and_no_script():
    h = stations_html()
    assert "<img" not in h and "<script" not in h.lower() and "style=" not in h.lower()
    assert not re.search(r"<[^>]*\son\w+\s*=", h.lower())
    assert "&lt;img src=x onerror=alert(1)&gt;" in h


def test_sort_order_reporting_by_aqi_then_not_reporting_last():
    h = stations_html()
    order = re.findall(r'<th scope="row"[^>]*>(.*?)</th>', h)
    assert [o[:3] for o in order] == ["B &", "A", "Old"]


def test_not_reporting_row_is_dash_and_hollow():
    h = stations_html()
    last = h.split('<tr class="al-tt-row">')[-1]
    assert "Not reporting" in last and "al-sc-hollow" in last
    assert "300" not in last and "200" not in last and "al-b-" not in last
    assert last.count("&ndash;") >= 2


def test_ceiling_and_full_level_names():
    h = stations_html()
    assert "500+" in h
    assert "Moderate" in h and "Hazardous" in h


def test_header_plain_and_accessible():
    h = stations_html()
    head = h.split("<tbody>")[0]
    assert head.count('scope="col"') == 6 and "al-b-" not in head
    assert "<caption" in h and "al-tt-row" in h and 'scope="row"' in h
    for c in ["Town", "Stations", "AQI", "Level", "PM2.5", "Updated"]:
        assert f">{c}</th>" in head


def test_missing_pm25_is_dash():
    df = town_table(latest(), "Lahore", NOW)
    df.loc[df["station"] == "A", "pm25"] = None
    h = table_html(df)
    row_a = [r for r in h.split('<tr class="al-tt-row">') if 'row" dir="auto">A<' in r][0]
    assert "&ndash;" in row_a and "al-bar" not in row_a


def test_city_summary_frame():
    cs = city_summary(latest(), NOW, registry=pd.DataFrame({"city": ["Lahore"] * 3 + ["Kasur", "Okara", "Okara"]}))
    h = table_html(cs)
    order = re.findall(r'<th scope="row"[^>]*>(.*?)</th>', h)
    assert order[0] == "Lahore" and order[-1] == "Okara"
    assert "2 of 3" in h and "0 of 2" in h and "500+" in h


def test_empty():
    assert "No stations" in table_html(pd.DataFrame())
