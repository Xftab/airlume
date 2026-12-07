"""Station card (spec section G): pure function returning an HTML string for `st.html`.

No Streamlit import, no JavaScript, no inline event handlers, no <script>/<style>, and no
`style=` attributes at all: everything is drawn through CSS classes. Every class used here
(`.al-card`, `.al-pill`, `.al-pips`, `.al-b-<band>`, `.al-sc-*`) is defined in
airlume/app/assets/airlume.css, which the app loads once with
`st.html(Path(...)/"assets"/"airlume.css")`. This module exports no CSS of its own: there is
one stylesheet, and it is a file in the repo. Bar widths are quantised to 2% steps and
expressed as classes (`al-sc-w0` ... `al-sc-w100`) because `style=` would be stripped.

Every SVG presentation attribute is also written on the element, so a sparkline is still a
line and not a filled blob if the stylesheet fails to load; CSS wins where both are present.

Rules kept: every string from data or the portal is `html.escape`d; a band colour only ever
fills a shape, never colours text; a missing pollutant is a dash, never zero; a reading at the
portal's 500 ceiling is "500+"; a not-reporting station shows no number at all; the sparkline
breaks at missing hours and never interpolates.

Band class slugs (for the `.al-b-<slug>` rules): good, satisfactory, moderate, usg, unhealthy,
very-unhealthy, hazardous (same order as `airlume.aqi.PUNJAB_BANDS`).

Row (dict) keys: name, city, ts (UTC), aqi, pm25, pm10, co, so2, no2, o3; optional `status`
('reporting' or anything else, as `station_map.prepare` writes it; when absent a station with
an AQI is reporting), `aqi_est` (display-only estimate past 500, from `aqi.aqi_estimate`) and
`history` (up to 24 hourly AQI values, oldest first, None for a missing hour).
Only English strings exist; `lang` sets the lang attribute of the card.
"""

from __future__ import annotations

import html
import math

import pandas as pd

from airlume.aqi import PUNJAB_BANDS, band_for
from airlume.insights.portal_advisory import SOURCE_LINE, advisory_for_aqi
from airlume.viz.station_map import CEILING, POLLUTANTS  # reuse: (key, label, unit)

TZ = "Asia/Karachi"
BAND_SLUGS = ["good", "satisfactory", "moderate", "usg", "unhealthy", "very-unhealthy", "hazardous"]

# UNVERIFIED. These guideline values were written from memory (WHO 2021 air quality guidelines,
# 24-hour values; O3 is the 8-hour peak-season value) and have NOT been checked against the
# project's own limits table. Replace with the verified table before any publication.
# Units: ug/m3, except CO in mg/m3.
LIMITS_UNVERIFIED = {"pm25": 15.0, "pm10": 45.0, "no2": 25.0, "so2": 40.0, "co": 4.0, "o3": 100.0}
LIMIT_CAPTION = "Guideline values to be checked against the project's limits table"

BAR_SCALE = 3.0           # the bar spans 0 to 3 x the limit, so the tick sits at one third
# SVG presentation attributes cannot read a CSS variable, so the two tokens the sparkline
# needs are repeated here as literals and kept in step with airlume.css by tests. Neither
# is a band colour: a sparkline is not an AQI band.
SPARK_STROKE = "#1B3F94"  # --accent-deep
SPARK_RULE = "#C3CEDD"    # --line-strong
SPARK_W, SPARK_H, SPARK_PAD = 120, 32, 3

_E = html.escape


# ------------------------------------------------------------------ helpers
def _finite(v) -> float | None:
    try:
        if v is None or pd.isna(v):
            return None
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _num(v: float, key: str) -> str:
    if 0 < v < 0.1:
        return "<0.1"
    if key == "co":
        return f"{v:.1f}"
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}"


def band_slug(aqi: float) -> str:
    label = band_for(int(round(float(aqi)))).label
    return BAND_SLUGS[[b.label for b in PUNJAB_BANDS].index(label)]


def pips_html(aqi: float) -> str:
    """Seven pips with `n` filled: the level read without colour (Good 1, Hazardous 7).

    The pips are seven real spans, styled by `.al-sc-pip`, because a background gradient
    is dropped when printing and in forced-colours mode. `.al-n<n>` is still set, so the
    `.al-pips::before` glyph in airlume.css draws the same seven steps if the `.al-sc-pips`
    rules are ever removed; the two mechanisms share the 6 px pip and 2 px gap geometry.
    """
    n = [b.label for b in PUNJAB_BANDS].index(band_for(int(round(float(aqi)))).label) + 1
    cells = "".join(f'<span class="al-sc-pip{" al-sc-on" if i < n else ""}"></span>' for i in range(7))
    return f'<span class="al-pips al-sc-pips al-n{n}" aria-hidden="true">{cells}</span>'


def pill_html(aqi: float) -> str:
    """Filled band pill with pips and the band name written out in full."""
    label = band_for(int(round(float(aqi)))).label
    return (f'<span class="al-pill al-b-{band_slug(aqi)}">{pips_html(aqi)}'
            f'<span class="al-sc-pilltxt">{_E(label)}</span></span>')


def hollow_pill_html(text: str = "Not reporting") -> str:
    return f'<span class="al-pill al-sc-hollow">{_E(text)}</span>'


def _pkt(ts) -> str | None:
    if ts is None or pd.isna(ts):
        return None
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    return t.tz_convert(TZ).strftime("%H:%M")


def _w(pct: float) -> int:
    """Width as one of the 2% steps of the class ladder, rounded DOWN.

    Down, not nearest: a bar must never claim more of the limit than the reading, and at
    exactly the limit the fill must stop short of the tick rather than cross it.
    """
    return int(max(0, min(100, (max(0.0, pct) // 2) * 2)))


def mini_bar_html(value: float, limit: float, label: str, unit: str) -> str:
    """CSS-drawn bar against the limit; the tick marks the limit; ink fill above it.

    Two rules of the markup matter. The fill is the only `span` child, so the
    `.al-bar > span` rule in airlume.css styles the fill and nothing else; the tick is an
    `i`, which that rule cannot reach, so it can no longer be stretched across the whole
    track (which made every bar read as 100% of the limit). And an exceedance sets
    `.al-over` on the wrapper, the stylesheet's own hook for "above the limit", alongside
    the darker `.al-sc-fill-hi` fill and the "!" glyph in the row.
    """
    ratio = value / limit
    hi = value > limit
    pct = _w(ratio / BAR_SCALE * 100)
    desc = f"{_E(label)} {_E(_num(value, 'x'))} {_E(unit)}, " + (
        f"{ratio:.1f} times the guideline value" if hi else "within the guideline value")
    return (f'<span class="al-bar al-sc-bar{" al-over" if hi else ""}" role="img" aria-label="{desc}">'
            f'<span class="al-sc-fill{" al-sc-fill-hi" if hi else ""} al-sc-w{pct}"></span>'
            f'<i class="al-sc-tick"></i></span>')


def sparkline_html(history, aria_prefix: str = "Last 24 hours AQI") -> str:
    """Inline SVG polyline; None/NaN breaks the line, nothing is interpolated.

    `fill`, `stroke` and `stroke-width` are written on every element: an SVG shape with
    no fill set defaults to black fill and no stroke, which drew the line as a blob.
    """
    vals = [_finite(v) for v in (history or [])][-24:]
    real = [v for v in vals if v is not None]
    if not real:
        return '<p class="al-muted al-sc-upd">No 24 hour history.</p>'
    top = max(max(real), 1.0)
    n = len(vals)
    x0, x1, y0, y1 = SPARK_PAD, SPARK_W - SPARK_PAD, SPARK_PAD, SPARK_H - SPARK_PAD

    def xy(i, v):
        x = x0 + (x1 - x0) * (i / (24 - 1))
        return x, y1 - (y1 - y0) * (v / top)

    runs, cur = [], []
    for i, v in enumerate(vals):
        if v is None:
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append(xy(i, v))
    if cur:
        runs.append(cur)
    parts = [f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" fill="none" '
             f'stroke="{SPARK_RULE}" stroke-width="1"/>']
    for r in runs:
        if len(r) == 1:
            parts.append(f'<circle cx="{r[0][0]:.1f}" cy="{r[0][1]:.1f}" r="1.5" '
                         f'fill="{SPARK_STROKE}" stroke="none"/>')
        else:
            parts.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in r)
                         + f'" fill="none" stroke="{SPARK_STROKE}" stroke-width="1.5" '
                         'stroke-linejoin="round" stroke-linecap="round"/>')
    missing = n - len(real)
    label = (f"{aria_prefix}: from {real[0]:.0f} to {real[-1]:.0f}, lowest {min(real):.0f}, "
             f"highest {max(real):.0f}; {len(real)} hourly readings"
             + (f", {missing} missing hours left as gaps" if missing else ""))
    return (f'<svg class="al-sc-spark" role="img" aria-label="{_E(label)}" width="{SPARK_W}" height="{SPARK_H}" '
            f'viewBox="0 0 {SPARK_W} {SPARK_H}" focusable="false">{"".join(parts)}</svg>')


def _pollutant_rows(row: dict) -> str:
    out = []
    for key, label, unit in POLLUTANTS:
        v = _finite(row.get(key))
        if v is None or v < 0:
            # dash and unit in one child, or the row's space-between would push the unit
            # to the far edge where it reads as a heading rather than as "no value"
            out.append(f'<span class="al-sc-pn">{_E(label)}</span>'
                       f'<span class="al-sc-pv"><span class="al-num">&ndash; '
                       f'<span class="al-sc-unit">{_E(unit)}</span></span></span>')
            continue
        lim = LIMITS_UNVERIFIED[key]
        hi = v > lim
        extra = (f'<span class="al-sc-x"><span aria-hidden="true">!</span> x{v / lim:.1f} limit</span>'
                 if hi else "")
        out.append(
            f'<span class="al-sc-pn">{_E(label)}</span>'
            f'<span><span class="al-sc-pv"><span class="al-num">{_E(_num(v, key))} '
            f'<span class="al-sc-unit">{_E(unit)}</span></span>{extra}</span>'
            f'{mini_bar_html(v, lim, label, unit)}</span>')
    return "".join(out)


def _advice(aqi: float) -> str:
    a = advisory_for_aqi(aqi)
    if a is None:
        return ""
    gp = "".join(f"<p>{_E(s)}</p>" for s in a.general_public)
    vg = "".join(f"<p>{_E(s)}</p>" for s in a.vulnerable_groups)
    note = f"<p>{_E(a.mask_note)}</p>" if a.mask_note else ""
    return (f'<div class="al-sc-advice"><h4>General public</h4>{gp}<h4>Vulnerable groups</h4>{vg}{note}'
            f'<p class="al-sc-src">{_E(SOURCE_LINE)}</p></div>')


# ------------------------------------------------------------------ card
def card_html(row: dict, lang: str = "en") -> str:
    name = _E(str(row.get("name") or "Station"))
    city = _E(str(row.get("city") or ""))
    aqi = _finite(row.get("aqi"))
    status = row.get("status")
    reporting = aqi is not None and (status is None or status == "reporting")
    hhmm = _pkt(row.get("ts"))
    head_l = (f'<div><h3 class="al-sc-name" dir="auto">{name}</h3>'
              f'<div class="al-sc-city" dir="auto">{city}</div></div>')
    wrap_open = f'<section class="al-card al-sc" lang="{_E(lang, quote=True)}" aria-label="Station {name}">'

    if not reporting:
        since = f" since {hhmm} PKT" if hhmm else ""
        st = (f'<div class="al-sc-status"><span class="al-sc-dot al-sc-dot-off" aria-hidden="true"></span>'
              f'Not reporting{_E(since)}</div>')
        return (f'{wrap_open}<div class="al-sc-head">{head_l}{st}</div>'
                f'<div class="al-sc-off">{hollow_pill_html()} No value is shown for a station that has not '
                f'reported. Reading is for this station only.</div></section>')

    st = ('<div class="al-sc-status"><span class="al-sc-dot" aria-hidden="true"></span>Reporting</div>')
    ceiling = aqi >= CEILING
    shown = min(int(round(aqi)), CEILING) if ceiling else int(round(aqi))
    big = f"{shown}+" if ceiling else f"{shown}"
    est = _finite(row.get("aqi_est"))
    est_html = (f'<div class="al-sc-est">~{est:.0f} estimated, past 500</div>'
                if est is not None and est > CEILING else "")
    upd = f"Updated {hhmm} PKT" if hhmm else "Update time not available"
    main = (f'<div class="al-sc-main"><div><div class="al-sc-big al-num" aria-label="AQI {big}">{big}</div>{est_html}</div>'
            f'<div>{pill_html(aqi)}<div class="al-sc-upd">{_E(upd)}</div></div></div>')
    spark = sparkline_html(row.get("history")) if row.get("history") is not None else ""
    return (f'{wrap_open}<div class="al-sc-head">{head_l}{st}</div>{main}{_advice(aqi)}'
            f'<div class="al-sc-rows">{_pollutant_rows(row)}</div>'
            f'<p class="al-sc-src">{_E(LIMIT_CAPTION)}.</p>{spark}'
            f'<p class="al-sc-src">Source: EPA Punjab. Reading is for this station only.</p></section>')
