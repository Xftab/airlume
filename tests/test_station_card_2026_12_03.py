import re

from airlume.viz import station_card as sc

BAND_HEX = ["#7FB069", "#C7D66D", "#E8A33D", "#EE9D52", "#E0736A", "#C98FDB", "#8B3A62",
            "#248606", "#44E508", "#E9CF3C", "#C98800", "#EA0A08", "#9008DC", "#910003"]
BASE = {"name": "Shahdara", "city": "Lahore", "ts": "2026-12-03T01:00", "aqi": 180, "pm25": 62.0,
        "pm10": 120.0, "co": 2.0, "so2": 10.0, "no2": 30.0, "o3": 40.0, "status": "reporting"}


def card(**kw):
    return sc.card_html({**BASE, **kw})


def test_escaping():
    h = card(name="<img src=x onerror=alert(1)>", city='"><script>x</script>')
    assert "<img" not in h and "<script" not in h.lower()
    assert "&lt;img src=x onerror=alert(1)&gt;" in h


def test_no_script_style_or_handlers_or_band_hex():
    for h in (card(), card(aqi=500, aqi_est=613), card(status="stale"), card(history=[10, None, 30])):
        low = h.lower()
        assert "<script" not in low and "<style" not in low and "style=" not in low
        assert not re.search(r"<[^>]*\son\w+\s*=", low)
        assert not any(x.lower() in low for x in BAND_HEX)


def test_missing_pollutant_is_dash_not_zero():
    h = card(pm10=None, o3=float("nan"))
    rows = h.split('class="al-sc-rows"')[1]
    assert rows.count("&ndash;") == 2
    assert ">0 " not in rows and ">0.0 " not in rows


def test_ceiling_shows_500_plus_and_estimate():
    h = card(aqi=500, aqi_est=613)
    assert "500+" in h
    assert "~613 estimated, past 500" in h
    assert "613+" not in h


def test_no_estimate_when_absent():
    assert "estimated" not in card(aqi=500)


def test_not_reporting_shows_no_values():
    h = card(status="stale", aqi=180)
    assert "Not reporting since 06:00 PKT" in h
    assert "180" not in h and "62" not in h and "al-sc-rows" not in h and "<svg" not in h
    assert "al-b-" not in h
    # never reported
    h2 = sc.card_html({"name": "X", "city": "Y", "ts": None, "aqi": None})
    assert "Not reporting" in h2 and "since" not in h2


def test_exceedance_not_colour_only():
    h = card(pm25=31.5)       # 2.1 x 15
    assert "x2.1 limit" in h and ">!<" in h
    assert "al-sc-fill-hi" in h and "al-sc-tick" in h
    low = card(pm25=5.0)
    assert "x0.3 limit" not in low and "limit</span>" not in low.split("PM10")[0]


def test_limits_flagged_unverified_and_caption():
    assert hasattr(sc, "LIMITS_UNVERIFIED")
    assert "Guideline values to be checked against the project's limits table" in card().replace("&#x27;", "'")


def test_header_time_and_advice():
    h = card()
    assert "Reporting" in h and "Updated 06:00 PKT" in h
    assert "Adapted from the health advisory" in h
    assert "Unhealthy for sensitive groups" in h and "al-b-usg" in h


def test_sparkline_gaps_and_no_interpolation():
    s = sc.sparkline_html([10, 20, None, 40, 50, None, 70])
    assert s.count("<polyline") == 2 and s.count("<circle") == 1
    assert 'role="img"' in s and "aria-label=" in s and "2 missing hours" in s
    full = sc.sparkline_html([10, 20, 30])
    assert full.count("<polyline") == 1 and "missing" not in full


def test_sparkline_points_come_from_data_only():
    s = sc.sparkline_html([None, 5, None])
    assert "<polyline" not in s and s.count("<circle") == 1
    assert "No 24 hour history" in sc.sparkline_html([None, None])


def test_accessibility_attributes():
    h = card(history=[10, 20, 30], pm25=40)
    assert 'role="img"' in h and h.count("aria-label=") >= 4
    assert 'aria-hidden="true"' in h and 'lang="en"' in h


def test_all_seven_pips_and_filled_count():
    for aqi, n in [(30, 1), (120, 3), (180, 4), (450, 7)]:
        assert sc.pips_html(aqi).count("al-sc-on") == n
        assert sc.pips_html(aqi).count('class="al-sc-pip') == 7
