"""Semicircular AQI gauge (Altair), the portal's signature dial done honestly (4 Dec 2026).

What aqi.punjab.gov.pk draws (measured from its live page): a half-circle arc of seven
coloured segments from 0 to 500, tick labels every 50, a needle, the number below in 46 px
at weight 800 **in the band colour**, and the band name under it in a pill.

What this draws instead, and why each difference is a correction and not a style choice:

| Portal                                       | Here                                                      |
|----------------------------------------------|-----------------------------------------------------------|
| Seven *equal* slices for seven unequal bands | Segment width is proportional to the band's real width    |
| Number painted in the band colour            | A darkened derivative of it, >= 4.5:1 on white            |
| A hub-to-rim needle over the readout         | An index needle crossing the track, clear of the readout, |
|                                              | haloed in white so it reads on the dark bands too         |
| 500 is a number like any other               | 500 and above reads "500+"; the needle pins at 500        |
| Nothing above the ceiling                    | `estimated=True` shows "~N", labelled an estimate         |
| A silent station would read as a low number  | `value=None` draws a faded arc, a dash, and no needle     |

**The proportional arc is the point.** Punjab's bands are 0-50, 51-100, 101-150, 151-200,
201-300, 301-400 and 401-500: the last three are twice as wide as the first four. Drawn as
seven equal slices, as the portal draws them, a 60-point move inside "Unhealthy" sweeps the
same angle as a 60-point move that crosses three bands near zero, and the dial overstates
how far a reading is from clean air. Here one degree is one AQI point everywhere on the
scale (180 degrees / 500 points), so the angle is readable as a quantity and the tick labels
sit at even 18-degree steps.

Geometry is computed here in pixels, not left to a scale, so every position in the chart is
a value a test can assert: see `theta_for`, `polar`, `needle_segment`, `layout`.

Render with `ink_chart` like the other charts in this package.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import altair as alt
import pandas as pd

from airlume.aqi import PUNJAB_BANDS, band_for, hex_to_rgb

CEILING = 500
INK = "#0F1B2D"
INK_SOFT = "#475467"
GREY = "#6B7280"            # no reading: cool grey, never a band colour (4.83:1 on white)
LINE = "#C3CEDD"
WHITE = "#FFFFFF"
FONT = "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
TICKS = [0, 50, 100, 150, 200, 250, 300, 350, 400, 450, 500]
DASH = "–"             # en dash: a station that is not reporting, never a zero

# Text contrast on white. 4.5:1 is WCAG AA for body text; the extra 0.1 is slack for the
# rounding to 8-bit channels.
TEXT_CONTRAST_MIN = 4.5
_CONTRAST_TARGET = 4.6
PILL_ALPHA = 0.22           # the band colour behind the band name, as a tint
# Even a band colour that already clears 4.5:1 (Hazardous, 7.29:1) is darkened, so that no
# text in this chart is ever painted in a colour the arc itself uses. tests/
# test_components_render_2026_12_04.py enforces the same rule for the stylesheet.
_MAX_TEXT_LIGHTNESS = 0.92


# --------------------------------------------------------------------- colour
def _lum(hex_: str) -> float:
    def ch(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(hex_)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two hexes (same formula as viz/station_map.py)."""
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _scaled(hex_: str, k: float) -> str:
    return "#%02X%02X%02X" % tuple(round(c * k) for c in hex_to_rgb(hex_))


def text_ink(hex_: str, on: str | tuple[str, ...] = WHITE) -> str:
    """The darkest-but-least-changed derivative of `hex_` that reads as text on `on`.

    Multiplies the channels by the largest k that still clears 4.6:1 against every background
    in `on`, so the hue is kept and only the lightness moves. Capped at 0.92, so the result is
    never the band colour itself even where the band colour would already have passed.
    """
    grounds = (on,) if isinstance(on, str) else tuple(on)

    def ok(k: float) -> bool:
        c = _scaled(hex_, k)
        return all(contrast(c, bg) >= _CONTRAST_TARGET for bg in grounds)

    lo, hi, best = 0.0, _MAX_TEXT_LIGHTNESS, 0.0
    if ok(hi):
        return _scaled(hex_, hi)
    for _ in range(40):
        k = (lo + hi) / 2
        if ok(k):
            best, lo = k, k
        else:
            hi = k
    return _scaled(hex_, best)


def blend(hex_: str, alpha: float, over: str = WHITE) -> str:
    """The flat colour of `hex_` at `alpha` over `over`; used to check text on the pill."""
    f, b = hex_to_rgb(hex_), hex_to_rgb(over)
    return "#%02X%02X%02X" % tuple(round(alpha * x + (1 - alpha) * y) for x, y in zip(f, b))


# ------------------------------------------------------------------- geometry
def theta_for(value: float) -> float:
    """Needle angle in radians, 0 = straight up, clockwise positive (Vega's arc convention).

    0 -> -pi/2 (9 o'clock), 250 -> 0 (12 o'clock), 500 -> +pi/2 (3 o'clock). Clamped, so a
    reading past the ceiling pins at the end of the arc and never sweeps past it.
    """
    v = min(max(float(value), 0.0), float(CEILING))
    return -math.pi / 2 + math.pi * v / CEILING


@dataclass(frozen=True)
class Layout:
    width: int
    height: int
    cx: float
    cy: float
    r_out: float          # outer edge of the coloured track
    r_in: float           # inner edge of the coloured track
    num_size: int         # font size of the big number
    num_y: float          # its vertical centre
    num_half: float       # half its width, estimated from the glyph count
    r_needle: float       # inner end of the index needle: clear of the number
    pill_y: float         # the band pill sits below the arc, never under the needle


def layout(width: int = 360, height: int = 220, glyphs: int = 5) -> Layout:
    """Pixel geometry. Everything downstream is derived from here, so a position is always
    a number a test can check rather than a guess inside a spec.

    The readout lives inside the arc and the needle is an index that crosses the track and
    stops short of the number. The alternative -- a hub-to-rim needle, as the portal draws --
    sweeps straight through a 46 px number twice a scale; the portal pays for it by pushing
    the number out under the dial, which is the space this uses for the band pill.
    """
    cx = width / 2
    cy = height - max(46.0, height * 0.25)              # room below for pill and caption
    r_out = max(40.0, min(cx - 26.0, cy - 19.0))
    r_in = max(18.0, r_out * 0.83)
    num_size = int(min(46, r_in * 0.40))
    num_y = cy - r_out * 0.34
    num_half = glyphs * num_size * 0.30
    corner = math.hypot(num_half, abs(cy - num_y) + num_size * 0.5)
    r_needle = min(r_out - 6.0, max(r_in * 0.70, corner + 7.0))
    return Layout(width, height, cx, cy, r_out, r_in, num_size, num_y, num_half,
                  r_needle, cy + max(16.0, height * 0.075))


def polar(lay: Layout, theta: float, radius: float) -> tuple[float, float]:
    """Pixel (x, y) at `theta` and `radius` from the gauge centre; y grows downwards."""
    return lay.cx + radius * math.sin(theta), lay.cy - radius * math.cos(theta)


def band_segments() -> list[dict]:
    """The seven arcs, each as wide as its band really is (`PUNJAB_BANDS`, exact hexes).

    A band's span runs from its own `lo` to the next band's `lo` (the published ranges are
    inclusive integers with a one-point step between them), so the seven segments tile 0-500
    with no gap: 50, 50, 50, 50, 100, 100, 100 points wide.
    """
    out = []
    for i, b in enumerate(PUNJAB_BANDS):
        lo = b.lo if i == 0 else PUNJAB_BANDS[i - 1].hi
        hi = b.hi if i == len(PUNJAB_BANDS) - 1 else b.hi
        out.append({"lo": float(lo), "hi": float(hi), "label": b.label, "hex": b.colour,
                    "t0": theta_for(lo), "t1": theta_for(hi)})
    return out


def needle_segment(lay: Layout, value: float) -> tuple[float, float, float, float]:
    """(x1, y1, x2, y2) of the index needle: inner end clear of the number, tip on the rim."""
    th = theta_for(value)
    x1, y1 = polar(lay, th, lay.r_needle)
    x2, y2 = polar(lay, th, lay.r_out + 2)
    return x1, y1, x2, y2


def number_box(lay: Layout) -> tuple[float, float, float, float]:
    """(x1, y1, x2, y2) of the big number's bounding box, as the needle must not enter it."""
    return (lay.cx - lay.num_half, lay.num_y - lay.num_size * 0.5,
            lay.cx + lay.num_half, lay.num_y + lay.num_size * 0.5)


# -------------------------------------------------------------------- readout
def display_number(value: float | None, estimated: bool = False) -> str:
    """What the big number says. "500+" at the ceiling, "~N" for an estimate, a dash for
    no reading -- never a bare number that a reader could take for a measurement it is not."""
    if value is None:
        return DASH
    v = float(value)
    if estimated:
        return f"~{int(round(v))}"
    if v >= CEILING:
        return f"{CEILING}+"
    return f"{int(round(max(v, 0)))}"


def readout(value: float | None, band_label: str | None = None,
            estimated: bool = False) -> dict:
    """Everything the text layers need: number, band name, pill wording, caption, colours."""
    if value is None:
        return {"number": DASH, "band": None, "pill": "not reporting", "caption":
                "no reading in this hour", "hex": GREY, "ink": GREY, "muted": True}
    v = max(float(value), 0.0)
    band = band_for(int(round(min(v, CEILING))))
    name = band_label or band.label
    if estimated:
        caption = (f"estimated, above the {CEILING} ceiling – not a measurement"
                   if v > CEILING else "estimated – not a measurement")
        pill = f"{name} · estimated"
    elif v >= CEILING:
        caption = f"at or above {CEILING}, the highest value the scale publishes"
        pill = name
    else:
        caption = ""
        pill = name
    # One ink for the number (on white) and the pill text (on the band tint): the darker of
    # what the two backgrounds need, so neither falls under 4.5:1.
    ink = text_ink(band.colour, (WHITE, blend(band.colour, PILL_ALPHA)))
    return {"number": display_number(v, estimated), "band": name, "pill": pill,
            "caption": caption, "hex": band.colour, "ink": ink, "muted": False}


def _text(rows: list[dict], **mark) -> alt.Chart:
    return (alt.Chart(pd.DataFrame(rows))
            .mark_text(font=FONT, **mark)
            .encode(x=alt.X("x:Q", scale=None), y=alt.Y("y:Q", scale=None),
                    text="t:N", color=alt.Color("c:N", scale=None, legend=None)))


# ----------------------------------------------------------------------- chart
def gauge(value: float | None, *, band_label: str | None = None, estimated: bool = False,
          width: int = 360, height: int = 220) -> alt.Chart:
    """The gauge. `value` is an AQI, or None for a station that is not reporting.

    `band_label` overrides the band name under the number (the band colour is always the one
    `aqi.band_for` gives). `estimated=True` marks the reading as an estimate in the label and
    in the caption, which is what `aqi.aqi_estimate` returns above the 500 ceiling.
    """
    r = readout(value, band_label, estimated)
    lay = layout(width, height, glyphs=max(3, len(r["number"])))
    faded = value is None
    layers: list[alt.Chart] = []

    segs = pd.DataFrame(band_segments())
    layers.append(
        alt.Chart(segs)
        .mark_arc(x=lay.cx, y=lay.cy, opacity=0.28 if faded else 1.0,
                  stroke=WHITE, strokeWidth=1)
        .encode(theta=alt.Theta("t0:Q", scale=None), theta2="t1:Q",
                radius=alt.Radius(datum=lay.r_out, scale=None),
                radius2=alt.datum(lay.r_in),
                color=alt.Color("hex:N", scale=None, legend=None),
                tooltip=[alt.Tooltip("label:N", title="Band"),
                         alt.Tooltip("lo:Q", title="From", format=".0f"),
                         alt.Tooltip("hi:Q", title="To", format=".0f")]))

    ticks = pd.DataFrame([{"t0": theta_for(t) - 0.004, "t1": theta_for(t) + 0.004}
                          for t in TICKS])
    layers.append(
        alt.Chart(ticks)
        .mark_arc(x=lay.cx, y=lay.cy, color=LINE)
        .encode(theta=alt.Theta("t0:Q", scale=None), theta2="t1:Q",
                radius=alt.Radius(datum=lay.r_out + 5, scale=None),
                radius2=alt.datum(lay.r_out + 1)))

    tick_rows = []
    for t in TICKS:
        x, y = polar(lay, theta_for(t), lay.r_out + 14)
        tick_rows.append({"x": x, "y": y, "t": str(t), "c": INK_SOFT})
    layers.append(_text(tick_rows, fontSize=10, baseline="middle"))

    if value is not None:
        # The index needle: a straight pointer across the track, inner end short of the
        # number (see `layout`), tip 2 px past the rim so the reading is unambiguous. It is
        # drawn twice: a white halo first, so the ink reads on the dark Hazardous band too
        # (ink on #8B3A62 is 2.4:1, which a 4 px line would lose).
        needle = pd.DataFrame([dict(zip(("x", "y", "x2", "y2"),
                                        needle_segment(lay, value)))])
        for colour, w in ((WHITE, 7.5), (INK, 4)):
            layers.append(
                alt.Chart(needle)
                .mark_rule(color=colour, strokeWidth=w, strokeCap="round")
                .encode(x=alt.X("x:Q", scale=None), y=alt.Y("y:Q", scale=None),
                        x2="x2:Q", y2="y2:Q"))

    # Readout, inside the arc. The number is the darkened derivative of the band colour,
    # never the band colour: on white the lightest band is 1.58:1, which is unreadable.
    layers.append(_text([{"x": lay.cx, "y": lay.num_y - lay.num_size * 0.62, "t": "AQI",
                          "c": INK_SOFT}], fontSize=11, baseline="middle", fontWeight=600))
    layers.append(_text([{"x": lay.cx, "y": lay.num_y, "t": r["number"], "c": r["ink"]}],
                        fontSize=lay.num_size, fontWeight=800, baseline="middle"))

    pill_font = 12 if len(r["pill"]) <= 34 else 11
    half = min(lay.cx - 4, max(34.0, len(r["pill"]) * pill_font * 0.30 + 12))
    layers.append(
        alt.Chart(pd.DataFrame([{"x": lay.cx - half, "x2": lay.cx + half,
                                 "y": lay.pill_y - 11, "y2": lay.pill_y + 11}]))
        .mark_rect(cornerRadius=11, fill=GREY if r["muted"] else r["hex"],
                   fillOpacity=0.10 if r["muted"] else PILL_ALPHA,
                   stroke=r["ink"], strokeOpacity=0.35, strokeWidth=1)
        .encode(x=alt.X("x:Q", scale=None), x2="x2:Q",
                y=alt.Y("y:Q", scale=None), y2="y2:Q"))
    layers.append(_text([{"x": lay.cx, "y": lay.pill_y, "t": r["pill"], "c": r["ink"]}],
                        fontSize=pill_font, fontWeight=600, baseline="middle"))
    if r["caption"]:
        layers.append(_text([{"x": lay.cx, "y": lay.pill_y + 21, "t": r["caption"],
                              "c": GREY}], fontSize=10, baseline="middle"))

    return (alt.layer(*layers)
            .properties(width=width, height=height)
            .configure(font=FONT).configure_view(stroke=None))
