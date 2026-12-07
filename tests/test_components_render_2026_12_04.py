"""The station card and town table must actually render (4 Dec 2026).

The two modules passed their own tests while being unusable on screen: the classes they
emit did not exist in the stylesheet, both children of a bar matched `.al-bar > span` so
every bar was full width, `.al-over` was never emitted, the level pips were never drawn,
and the sparkline had no stroke, so it painted as a black blob. These tests pin the
things that made it unusable, which string assertions on the markup alone did not catch.
"""
import re
from pathlib import Path

import pandas as pd

from airlume.aqi import PUNJAB_BANDS
from airlume.insights.station_table import town_table
from airlume.viz import station_card as sc
from airlume.viz import town_table as tt

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "airlume" / "app" / "assets" / "airlume.css").read_text(encoding="utf-8")
NOW = pd.Timestamp("2026-12-03T02:00", tz="UTC")
ROW = {"name": "Shahdara", "city": "Lahore", "ts": "2026-12-03T01:00", "aqi": 180, "pm25": 62.0,
       "pm10": 120.0, "co": 2.0, "so2": 10.0, "no2": 30.0, "o3": 40.0, "status": "reporting",
       "history": [10, 20, None, 40, 50]}


def _frame():
    return pd.DataFrame([
        {"station_id": 1, "name": "A", "city": "Lahore", "ts": "2026-12-03T01:00", "aqi": 150,
         "pm25": 60, "pm10": 90, "co": 1, "so2": 1, "no2": 1, "o3": 1},
        {"station_id": 2, "name": "B", "city": "Lahore", "ts": "2026-12-02T01:00", "aqi": 300,
         "pm25": 200, "pm10": 1, "co": 1, "so2": 1, "no2": 1, "o3": 1},
    ])


def _html() -> str:
    return sc.card_html(ROW) + tt.table_html(town_table(_frame(), "Lahore", NOW))


# ------------------------------------------------------- one stylesheet, in the repo
def test_the_modules_export_no_css_of_their_own():
    """One stylesheet, loaded from a repo file. A module-level CSS string had no consumer,
    and appending one would need a second st.html, which tests/test_theme.py forbids."""
    assert not hasattr(sc, "COMPONENT_CSS") and not hasattr(tt, "COMPONENT_CSS")
    assert "COMPONENT_CSS" not in (ROOT / "airlume" / "viz" / "station_card.py").read_text()
    assert "COMPONENT_CSS" not in (ROOT / "airlume" / "viz" / "town_table.py").read_text()


def test_every_class_the_components_emit_exists_in_the_stylesheet():
    classes = {c for attr in re.findall(r'class="([^"]+)"', _html()) for c in attr.split()}
    assert len(classes) >= 30
    missing = sorted(c for c in classes if not re.search(r"\.%s\b" % re.escape(c), CSS))
    assert not missing, missing


def test_band_fills_in_the_stylesheet_match_the_official_table():
    for slug, band in zip(sc.BAND_SLUGS, PUNJAB_BANDS):
        m = re.search(r"\.al-b-%s\s*\{[^}]*--band:\s*(#[0-9A-Fa-f]{6})" % re.escape(slug), CSS)
        assert m, slug
        assert m.group(1).lower() == band.colour.lower(), slug


def test_no_band_colour_is_ever_used_as_text():
    hexes = {b.colour.lower() for b in PUNJAB_BANDS}
    for decl in re.findall(r"([-\w]+)\s*:\s*([^;{}]+)", CSS):
        prop, value = decl[0].strip().lower(), decl[1].strip().lower()
        if any(h in value for h in hexes):
            assert prop in {"background", "background-color", "--band"}, decl


# ------------------------------------------------------------------------- mini bar
def test_a_bar_is_one_fill_span_so_the_al_bar_rule_cannot_stretch_the_tick():
    h = sc.mini_bar_html(10.0, 15.0, "PM2.5", "ug/m3")
    assert h.count("<span") == 2                      # the wrapper and the fill, nothing else
    assert '<i class="al-sc-tick">' in h              # the tick is not a span child
    assert re.search(r"\.al-bar\s*>\s*span", CSS)     # the rule that made both spans full width
    assert re.search(r"\.al-sc-bar\s+\.al-sc-fill\s*\{", CSS)


def test_different_values_give_different_width_classes_and_never_overstate():
    widths = [re.search(r"al-sc-w(\d+)", sc.mini_bar_html(v, 15.0, "PM2.5", "u")).group(1)
              for v in (0.0, 1.5, 3.75, 7.5, 15.0, 22.5, 30.0)]
    assert widths == ["0", "2", "8", "16", "32", "50", "66"]
    assert len(set(widths)) == len(widths)
    # every step of the ladder the function can emit has a rule
    for w in range(0, 101, 2):
        assert ".al-sc-w%d{width:" % w in CSS
    # at exactly the limit the fill stops short of the tick at 33.33%
    assert int(widths[4]) < 33.33


def test_over_the_limit_is_marked_on_the_wrapper_and_the_fill():
    over = sc.mini_bar_html(30.0, 15.0, "PM2.5", "u")
    under = sc.mini_bar_html(7.5, 15.0, "PM2.5", "u")
    assert "al-over" in over and "al-sc-fill-hi" in over
    assert "al-over" not in under and "al-sc-fill-hi" not in under
    assert re.search(r"\.al-sc-bar\.al-over\s*\{", CSS)
    assert "times the guideline value" in over and "within the guideline value" in under


# ----------------------------------------------------------------------- level pips
def test_the_pips_are_drawn_by_rules_that_exist():
    for aqi, n in [(30, 1), (120, 3), (180, 4), (450, 7)]:
        h = sc.pips_html(aqi)
        assert h.count("al-sc-on") == n and h.count('class="al-sc-pip') == 7
        assert "al-n%d" % n in h          # the .al-pips fallback glyph knows the level too
    assert re.search(r"\.al-sc-pip\s*\{[^}]*width:\s*6px", CSS)
    assert re.search(r"\.al-sc-pip\.al-sc-on\s*\{[^}]*background", CSS)
    assert re.search(r"\.al-b-hazardous\s+\.al-sc-pip\.al-sc-on", CSS)   # white on the dark fill


# ------------------------------------------------------------------------ sparkline
def test_every_svg_shape_sets_fill_and_stroke_rather_than_taking_the_default():
    svg = sc.sparkline_html([10, 20, None, 40, 50, None, 70])
    for el in re.findall(r"<(?:polyline|circle|line)\b[^>]*>", svg):
        assert "fill=" in el and "stroke=" in el, el
    assert 'fill="none"' in svg and sc.SPARK_STROKE in svg and sc.SPARK_RULE in svg
    assert "stroke-width=" in svg
    # and the stylesheet says the same thing, so CSS and attributes cannot disagree
    assert re.search(r"\.al-sc-spark polyline\s*\{[^}]*fill:\s*none", CSS)


def test_the_sparkline_colours_are_the_two_tokens_they_claim_to_mirror():
    assert "--accent-deep: %s;" % sc.SPARK_STROKE in CSS
    assert "--line-strong: %s;" % sc.SPARK_RULE in CSS


# ---------------------------------------------------------------- town table header
def test_the_table_header_can_actually_stick():
    h = tt.table_html(town_table(_frame(), "Lahore", NOW))
    assert 'class="al-tt-wrap"' in h and 'tabindex="0"' in h and 'role="region"' in h
    wrap = re.search(r"\.al-tt-wrap\s*\{([^}]*)\}", CSS).group(1)
    assert "overflow: auto" in wrap and "max-height" in wrap      # it is the scroll container
    table = re.search(r"\.al-tt\s*\{([^}]*)\}", CSS).group(1)
    assert "overflow: visible" in table                           # .al-table's clip would trap it
    head = re.search(r"\.al-tt thead th\s*\{([^}]*)\}", CSS).group(1)
    assert "position: sticky" in head and "top: 0" in head and "background" in head


def test_a_row_header_is_a_town_name_not_a_second_column_header():
    """`.al-table th` is sticky, uppercase and 12 px: that must not reach the Town cells."""
    row = re.search(r"\.al-tt \.al-tt-row th, \.al-tt \.al-tt-row td\s*\{([^}]*)\}", CSS).group(1)
    for decl in ("position: static", "text-transform: none", "background: none"):
        assert decl in row, decl


# ------------------------------------------------- the sanitiser rules, on both parts
def test_no_style_attribute_no_script_and_no_handlers_anywhere():
    h = _html() + sc.card_html({**ROW, "status": "stale"})
    low = h.lower()
    assert "style=" not in low and "<script" not in low and "<style" not in low
    assert not re.search(r"<[^>]*\son\w+\s*=", low)


def test_the_stylesheet_still_survives_the_sanitiser_and_fetches_nothing():
    assert "<" not in CSS
    for bad in ("@import", "url(", "javascript:", "expression(", "behavior:"):
        assert bad not in CSS.lower(), bad
