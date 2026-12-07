"""The semicircular AQI gauge (4 Dec 2026).

Three kinds of check, because a chart can be wrong in three different ways:

1. **Arithmetic** - the needle angle, the segment widths and the readout wording are pure
   functions, asserted directly. The angle of 250 is halfway round, and so on.
2. **Spec** - no text is ever painted in a band colour, and the honesty rules (500+, the
   estimate marker, the dash for a silent station) reach the layers that draw them.
3. **Pixels** - the chart is pushed through vl_convert, the same Vega-Lite build the app
   renders with, and the needle's angle is then *measured in the rendered image*. `.to_dict()`
   passing proves nothing (tests/test_api_contracts_2026_12_03.py explains why), and a needle
   can be drawn at the wrong angle by a spec that renders perfectly.
"""

from __future__ import annotations

import io
import math

import pytest

from airlume.aqi import PUNJAB_BANDS, band_for
from airlume.viz import gauge as g

VALUES = [0, 45, 120, 180, 260, 360, 470, 500]
BAND_HEXES = {b.colour.lower() for b in PUNJAB_BANDS}


# ------------------------------------------------------------------ arithmetic
def test_the_scale_is_a_half_circle_with_one_degree_per_aqi_point():
    assert g.theta_for(0) == pytest.approx(-math.pi / 2)
    assert g.theta_for(250) == pytest.approx(0.0, abs=1e-12)      # halfway round
    assert g.theta_for(500) == pytest.approx(math.pi / 2)
    span = g.theta_for(500) - g.theta_for(0)
    assert math.degrees(span) == pytest.approx(180.0)
    for v in (37, 149, 301):                                      # linear everywhere
        assert math.degrees(g.theta_for(v)) == pytest.approx(-90 + 180 * v / 500)


def test_the_needle_pins_at_the_ends_and_never_sweeps_past_them():
    assert g.theta_for(501) == g.theta_for(500) == pytest.approx(math.pi / 2)
    assert g.theta_for(613) == g.theta_for(500)
    assert g.theta_for(-20) == g.theta_for(0) == pytest.approx(-math.pi / 2)
    lay = g.layout()
    assert g.needle_segment(lay, 613) == g.needle_segment(lay, 500)
    x2, y2 = g.needle_segment(lay, 613)[2:]
    assert x2 == pytest.approx(lay.cx + lay.r_out + 2) and y2 == pytest.approx(lay.cy)


def test_segments_are_proportional_to_the_real_bands_not_seven_equal_slices():
    segs = g.band_segments()
    assert len(segs) == len(PUNJAB_BANDS) == 7
    assert [s["hex"] for s in segs] == [b.colour for b in PUNJAB_BANDS]
    assert [s["label"] for s in segs] == [b.label for b in PUNJAB_BANDS]
    # they tile 0-500 with no gap and no overlap
    assert segs[0]["lo"] == 0 and segs[-1]["hi"] == 500
    assert all(a["hi"] == b["lo"] for a, b in zip(segs, segs[1:]))
    widths = [s["hi"] - s["lo"] for s in segs]
    assert widths == [50, 50, 50, 50, 100, 100, 100]
    # the angle each segment occupies is its width, to scale: the last three are twice the
    # first four. The portal draws all seven the same size, which is the fault being fixed.
    sweeps = [s["t1"] - s["t0"] for s in segs]
    assert len(set(round(s, 9) for s in sweeps)) == 2, "equal slices would be one value"
    for w, sw in zip(widths, sweeps):
        assert sw == pytest.approx(math.pi * w / 500)
    assert sweeps[-1] == pytest.approx(2 * sweeps[0])


def test_the_needle_never_crosses_the_big_number():
    """The portal puts the number under the dial because a hub-to-rim needle would sweep
    through it. This one keeps the number inside, so the needle must start outside its box."""
    for width, height in ((360, 220), (280, 180), (520, 320)):
        lay = g.layout(width, height, glyphs=5)
        bx1, by1, bx2, by2 = g.number_box(lay)
        assert lay.r_needle < lay.r_out, (width, height)
        for v in range(0, 501, 5):
            x1, y1 = g.needle_segment(lay, v)[:2]
            assert not (bx1 - 4 <= x1 <= bx2 + 4 and by1 - 4 <= y1 <= by2 + 4), (v, width)
        assert lay.pill_y - 11 > lay.cy, "the pill must sit below the arc, clear of the sweep"


# --------------------------------------------------------------------- honesty
def test_the_ceiling_reads_as_a_floor_not_as_a_measurement():
    assert g.display_number(500) == "500+"
    assert g.display_number(612) == "500+"            # not estimated: no number is invented
    assert g.display_number(499) == "499"
    assert "500" in g.readout(500)["caption"] and "at or above" in g.readout(500)["caption"]
    assert g.readout(420)["caption"] == ""            # no caption when nothing is qualified


def test_an_estimate_is_never_shown_as_a_measurement():
    r = g.readout(613, estimated=True)
    assert r["number"] == "~613" != "613"
    assert "estimated" in r["pill"] and r["band"] == "Hazardous"
    assert "estimate" in r["caption"] and "not a measurement" in r["caption"]
    assert str(g.CEILING) in r["caption"]
    below = g.readout(240, estimated=True)            # an estimate below the ceiling too
    assert below["number"] == "~240" and "estimate" in below["caption"]


def test_a_station_that_is_not_reporting_shows_a_dash_and_no_needle():
    r = g.readout(None)
    assert r["number"] == g.DASH and "0" not in r["number"]
    assert r["band"] is None and r["pill"] == "not reporting"
    assert r["hex"] == g.GREY and r["hex"].lower() not in BAND_HEXES
    spec = g.gauge(None).to_dict()
    assert not [l for l in spec["layer"] if _mark(l) == "rule"], "a needle was drawn"
    assert g.DASH in _texts(spec)
    arc = [l for l in spec["layer"] if _mark(l) == "arc"][0]
    assert arc["mark"]["opacity"] < 0.5, "the empty arc must not look like a live reading"
    assert [l for l in g.gauge(0).to_dict()["layer"] if _mark(l) == "rule"], "0 has a needle"


def test_the_band_label_can_be_overridden_but_the_colour_cannot():
    r = g.readout(260, band_label="Unhealthy (WHO)")
    assert r["pill"] == "Unhealthy (WHO)"
    assert r["hex"] == band_for(260).colour


# --------------------------------------------------------------------- colour
def test_every_band_ink_clears_4_5_to_1_on_white_and_on_its_own_pill():
    for b in PUNJAB_BANDS:
        ink = g.readout(b.lo + 1)["ink"]               # the ink the chart actually paints
        pill = g.blend(b.colour, g.PILL_ALPHA)         # the pill fill, as the chart draws it
        assert ink.lower() != b.colour.lower(), b.label
        assert g.contrast(ink, "#FFFFFF") >= g.TEXT_CONTRAST_MIN, (b.label, ink)
        assert g.contrast(ink, pill) >= g.TEXT_CONTRAST_MIN, (b.label, ink, pill)
        # and it is a derivative of the band, not an unrelated colour: same hue order
        assert sorted(range(3), key=lambda i: g.hex_to_rgb(ink)[i]) == \
               sorted(range(3), key=lambda i: g.hex_to_rgb(b.colour)[i]), b.label
    assert g.contrast(g.GREY, "#FFFFFF") >= g.TEXT_CONTRAST_MIN
    assert g.contrast(g.INK_SOFT, "#FFFFFF") >= g.TEXT_CONTRAST_MIN


def test_no_text_in_the_chart_is_ever_painted_in_a_band_colour():
    """The rule tests/test_components_render_2026_12_04.py enforces for the stylesheet.
    A band colour may only be a fill: the arc, or the pill behind the words."""
    for v in VALUES + [None, 613]:
        spec = g.gauge(v, estimated=v == 613).to_dict()
        for layer in spec["layer"]:
            if _mark(layer) != "text":
                continue
            used = {str(layer["mark"].get("color", "")).lower()}
            used |= {str(row.get("c", "")).lower()
                     for row in _rows(spec, layer)}
            assert not (used & BAND_HEXES), (v, used & BAND_HEXES)


# ---------------------------------------------------------------------- render
def _mark(layer) -> str:
    m = layer["mark"]
    return m if isinstance(m, str) else m["type"]


def _rows(spec, layer) -> list[dict]:
    name = (layer.get("data") or {}).get("name")
    return spec.get("datasets", {}).get(name, []) if name else []


def _texts(spec) -> list[str]:
    return [str(r.get("t")) for l in spec["layer"] if _mark(l) == "text" for r in _rows(spec, l)]


def test_no_layer_draws_from_an_empty_dataset():
    for v in VALUES + [None, 613]:
        spec = g.gauge(v, estimated=v == 613).to_dict()
        for i, layer in enumerate(spec["layer"]):
            assert _rows(spec, layer), (v, i, _mark(layer))


@pytest.mark.parametrize("value,estimated", [(v, False) for v in VALUES]
                         + [(613, True), (None, False)])
def test_the_gauge_actually_renders_through_vl_convert(value, estimated):
    vlc = pytest.importorskip("vl_convert")
    svg = vlc.vegalite_to_svg(g.gauge(value, estimated=estimated).to_dict())
    assert svg.lstrip().startswith("<svg")
    low = svg.lower()
    for b in PUNJAB_BANDS:                       # all seven segments are drawn, always
        assert b.colour.lower() in low, (value, b.label)
    assert low.count("<text") >= 13, f"{low.count('<text')} text marks: the chart looks empty"
    assert g.readout(value, estimated=estimated)["number"] in svg
    assert low.count("<path") >= 8               # seven segments plus the ticks


def test_the_readout_wording_reaches_the_rendered_image():
    vlc = pytest.importorskip("vl_convert")
    assert "500+" in vlc.vegalite_to_svg(g.gauge(500).to_dict())
    est = vlc.vegalite_to_svg(g.gauge(613, estimated=True).to_dict())
    assert "~613" in est and "estimated" in est and "not a measurement" in est
    assert g.DASH in vlc.vegalite_to_svg(g.gauge(None).to_dict())


# ----------------------------------------------------------- measured in pixels
SCALE = 2
PAD = 5          # Vega's default padding, in chart units, around the plotting area


def _needle_angle(image, lay) -> float | None:
    """The angle of the ink needle, measured from the rendered pixels."""
    cx, cy = (lay.cx + PAD) * SCALE, (lay.cy + PAD) * SCALE
    px = image.load()
    found = []
    for y in range(image.size[1]):
        for x in range(image.size[0]):
            r, gr, b = px[x, y][:3]
            if r < 60 and gr < 70 and b < 90:                  # gauge.INK and its antialiasing
                d = math.hypot(x - cx, y - cy)
                if lay.r_needle * SCALE * 1.1 < d < lay.r_out * SCALE:
                    found.append((d, x, y))
    if not found:
        return None
    found.sort()
    tip = found[-30:]
    ax = sum(p[1] for p in tip) / len(tip)
    ay = sum(p[2] for p in tip) / len(tip)
    return math.atan2(ax - cx, cy - ay)


@pytest.mark.parametrize("value", [0, 45, 120, 250, 360, 470, 500, 613])
def test_the_drawn_needle_lands_where_the_arithmetic_says(value):
    """Measured, not eyeballed: render, find the ink pixels of the needle, take their angle."""
    vlc = pytest.importorskip("vl_convert")
    Image = pytest.importorskip("PIL.Image")
    png = vlc.vegalite_to_png(g.gauge(value, estimated=value > 500).to_dict(), scale=SCALE)
    img = Image.open(io.BytesIO(png)).convert("RGB")
    lay = g.layout(360, 220, glyphs=max(3, len(g.readout(value)["number"])))
    measured = _needle_angle(img, lay)
    assert measured is not None, f"no needle found at {value}"
    assert math.degrees(measured) == pytest.approx(
        math.degrees(g.theta_for(value)), abs=1.0), value
    if value == 250:
        assert abs(math.degrees(measured)) < 1.0, "250 must point straight up"


@pytest.mark.parametrize("value,estimated", [(613, True), (500, False), (4000, False)])
def test_no_needle_ink_is_drawn_below_the_end_of_the_arc(value, estimated):
    """The pinning, measured rather than asserted about the maths: the needle is the only
    thing drawn in `gauge.INK`, and past 500 it would have to dip below the horizontal.
    4 px below the centre line is about 4.5 AQI points of overshoot at this radius."""
    vlc = pytest.importorskip("vl_convert")
    Image = pytest.importorskip("PIL.Image")
    lay = g.layout(360, 220, glyphs=max(3, len(g.readout(value, estimated=estimated)["number"])))
    cx, cy = (lay.cx + PAD) * SCALE, (lay.cy + PAD) * SCALE
    img = Image.open(io.BytesIO(vlc.vegalite_to_png(
        g.gauge(value, estimated=estimated).to_dict(), scale=SCALE))).convert("RGB")
    px = img.load()
    for y in range(int(cy + 4 * SCALE), img.size[1]):
        for x in range(img.size[0]):
            r, gr, b = px[x, y][:3]
            if r < 60 and gr < 70 and b < 90:
                assert math.hypot(x - cx, y - cy) > (lay.r_out + 8) * SCALE, (x, y)
