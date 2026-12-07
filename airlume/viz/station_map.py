"""Portal-style station map: halo, numbered bubble, wind arrow, popup, on a real basemap.

What the Punjab portal does (read from its page on 3 Dec 2026): a Leaflet map on OpenStreetMap
tiles; per station a 30 px circle in the band colour with a 2 px white ring, a bold 12 px white
AQI number and a soft shadow, under a 5 km translucent halo (30% alpha, no border); a popup
with the name, district, AQI, band and PM2.5 only; an animated wind-particle layer; and a
province outline.

What this module keeps, and what it does better:

KEEPS    the numbered bubble, the white ring, the halo, the soft shadow, the wind arrows, the popup.
FIXES    1. Readable numbers: white on dark bands, ink on the light ones, chosen by WCAG contrast
            (white on the portal's yellow is 1.7:1; here it is ink at 9:1).
         2. Honest ceiling: a reading at the portal's 500 cap is drawn as "500+" with a heavier ring,
            so a row of 500s is not read as a measured tie.
         3. Honest gaps: a station that is not reporting is a hollow grey ring with a dash, never a
            band colour and never a stale value.
         4. A fuller popup: all six pollutants with units (a blank stays a dash, never a zero), wind,
            local time, and the band written out as well as coloured.
         5. Wind arrows are measured at the stations. Nothing is interpolated between them.
         6. The halo is a visibility aid, not a claim: it has a fixed on-screen size and the legend
            says so. The portal's 5 km halo suggests a spread nobody measured.

The pure functions (`prepare`, `legend_items`, `view_for`) are tested without pydeck. Text that
reaches the popup is HTML-escaped here, because station names come from an outside website.

Palette. `PORTAL` is the colour set the portal itself publishes (its `aqiRanges`, read 3 Dec
2026). `PROJECT` is the softer set in `airlume.aqi.PUNJAB_BANDS`. The default is `PROJECT`, so one page never shows two
colour systems at once: the ranked bars, the KPI tiles and the answer card all read `aqi.py`.
`PORTAL` is one argument away for a side-by-side comparison, and nothing in `aqi.py` changes.
The project set puts Moderate and Unhealthy-for-sensitive-groups about 1.1:1 apart, which would
be a real problem on the portal's map; here the AQI number is written on every marker and the
band name is in the popup, so the colour is never the only thing carrying the reading.
"""

from __future__ import annotations

import html
import math

import pandas as pd
import pydeck as pdk

from airlume.aqi import PUNJAB_BANDS, band_for, hex_to_rgb
from airlume.config import load_settings

PORTAL = ["#248606", "#44E508", "#E9CF3C", "#C98800", "#EA0A08", "#9008DC", "#910003"]
PROJECT = [b.colour for b in PUNJAB_BANDS]
PALETTES = {"portal": PORTAL, "project": PROJECT}

INK = "#0F1B2D"
WHITE = "#FFFFFF"
GREY = "#98A2B3"          # no reading: cool grey, never a band colour
STALE_HOURS = 3
CEILING = 500
FONT = "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
POLLUTANTS = [("pm25", "PM2.5", "µg/m³"), ("pm10", "PM10", "µg/m³"), ("co", "CO", "mg/m³"),
              ("so2", "SO₂", "µg/m³"), ("no2", "NO₂", "µg/m³"), ("o3", "O₃", "µg/m³")]
_COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


# ------------------------------------------------------------------ colour
def _lum(hex_: str) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(hex_)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_on(fill_hex: str) -> str:
    """White or ink, whichever has the higher contrast on `fill_hex`."""
    return WHITE if contrast(WHITE, fill_hex) >= contrast(INK, fill_hex) else INK


def band_index(aqi: float) -> int:
    label = band_for(int(round(float(aqi)))).label
    return [b.label for b in PUNJAB_BANDS].index(label)


def band_hex(aqi: float, palette: str = "project") -> str:
    return PALETTES[palette][band_index(aqi)]


def _rgba(hex_: str, a: int = 255) -> list[int]:
    return [*hex_to_rgb(hex_), a]


# ------------------------------------------------------------------ popup
def _num(v, nd=0):
    return "–" if v is None or pd.isna(v) else f"{float(v):.{nd}f}"


def _compass(deg) -> str:
    return _COMPASS[int((float(deg) % 360) / 22.5 + 0.5) % 16]


def _local(ts) -> str:
    if ts is None or pd.isna(ts):
        return "no reading"
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    t = t.tz_convert("Asia/Karachi")
    return f"{t.strftime('%d %b')}, {t.strftime('%I:%M %p').lstrip('0')}"


def popup_html(r: dict, status: str, fill_hex: str, band_label: str, text_hex: str, ceiling: bool) -> str:
    e = html.escape
    name, city = e(str(r.get("name") or "Station")), e(str(r.get("city") or ""))
    rows = "".join(
        f'<div style="display:flex;justify-content:space-between;gap:14px;padding:2px 0;">'
        f'<span style="color:#475467">{lab}</span>'
        f'<span style="font-variant-numeric:tabular-nums;font-weight:600">{_num(r.get(k), 1 if k == "co" else 0)}'
        f' <span style="font-weight:400;color:#667085;font-size:11px">{unit}</span></span></div>'
        for k, lab, unit in POLLUTANTS)
    wind = ""
    if pd.notna(r.get("wind_speed")) and pd.notna(r.get("wind_direction")):
        wind = (f'<div style="margin-top:8px;color:#475467">Wind {float(r["wind_speed"]):.1f} m/s '
                f'from {_compass(r["wind_direction"])}</div>')
    if status != "reporting":
        head = ('<div style="margin:10px 0 2px;padding:8px 10px;border-radius:10px;background:#F2F4F7;color:#344054;'
                'font-weight:600">Not reporting' + (f' since {e(_local(r.get("ts")))}' if pd.notna(r.get("ts")) else "") + "</div>")
        return (f'<div style="min-width:220px;font-family:{FONT};font-size:13px;color:{INK}">'
                f'<div style="font-size:15px;font-weight:700">{name}</div>'
                f'<div style="color:#667085;margin-top:1px">{city}</div>{head}'
                '<div style="margin-top:6px;color:#667085;font-size:12px">No value is shown for a station that has not reported.</div></div>')
    aqi = int(r["aqi"])
    est = r.get("aqi_est")
    est_ok = ceiling and est is not None and not pd.isna(est)
    big = f"~{int(est)}" if est_ok else (f"{aqi}+" if ceiling else f"{aqi}")
    note = (f'<div style="margin-top:8px;color:#475467;font-size:12px">Estimated by continuing the top band from the measured '
            f"concentration. The portal publishes {CEILING} here; the estimate is not a published reading.</div>") if est_ok else ('<div style="margin-top:8px;color:#475467;font-size:12px">At the portal\'s 500 ceiling: the concentrations '
            "are higher than the index can show.</div>") if ceiling else ""
    return (
        f'<div style="min-width:230px;font-family:{FONT};font-size:13px;color:{INK}">'
        f'<div style="font-size:15px;font-weight:700;line-height:1.25">{name}</div>'
        f'<div style="color:#667085;margin-top:1px">{city}</div>'
        f'<div style="display:flex;align-items:center;gap:12px;margin:10px 0 8px">'
        f'<div style="font-size:34px;font-weight:800;letter-spacing:-0.02em;line-height:1;'
        f'font-variant-numeric:tabular-nums">{big}</div>'
        f'<div><div style="display:inline-block;padding:3px 10px;border-radius:999px;background:{fill_hex};'
        f'color:{text_hex};font-weight:700;font-size:12px">{e(band_label)}</div>'
        f'<div style="color:#667085;font-size:11px;margin-top:3px">AQI · {e(_local(r.get("ts")))}</div></div></div>'
        f'{rows}{wind}{note}</div>')


# ------------------------------------------------------------------ frame
def prepare(df: pd.DataFrame, now, palette: str = "project", selected: str | None = None,
            size: str = "auto") -> pd.DataFrame:
    """One row per station with everything the layers need. `df` columns: station_id, name,
    city, lat, lon, ts (UTC), aqi, six pollutants, optionally wind_speed and wind_direction.
    Rows without coordinates are dropped (they cannot be placed)."""
    if df is None or df.empty:
        return pd.DataFrame()
    d = df.dropna(subset=["lat", "lon"]).copy()
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    n = len(d)
    px = {"large": 15, "small": 13}.get(size, 13 if n > 40 else 15)
    dense = n > 40
    rows = []
    for r in d.to_dict("records"):
        ts = pd.to_datetime(r.get("ts"), utc=True) if pd.notna(r.get("ts")) else pd.NaT
        fresh = pd.notna(ts) and (now - ts).total_seconds() / 3600 <= STALE_HOURS
        has_aqi = pd.notna(r.get("aqi"))
        status = "reporting" if (fresh and has_aqi) else ("stale" if pd.notna(ts) else "none")
        ceiling = status == "reporting" and float(r["aqi"]) >= CEILING
        if status == "reporting":
            fill = band_hex(r["aqi"], palette)
            label_txt, text_hex = (f"{int(r['aqi'])}+" if ceiling else f"{int(r['aqi'])}"), text_on(fill)
            band_label = band_for(int(r["aqi"])).label
        else:
            fill, label_txt, text_hex, band_label = GREY, "–", INK, ""
        sel = selected is not None and r.get("station_id") == selected
        rec = dict(r)
        rec.update({
            "status": status, "ceiling": ceiling, "band": band_label, "label": label_txt,
            "fill": _rgba(fill, 255) if status == "reporting" else _rgba("#FFFFFF", 235),
            "halo": _rgba(fill, 52 if dense else 72) if status == "reporting" else _rgba(GREY, 0),
            "text_rgb": _rgba(text_hex), "ring": _rgba(WHITE if status == "reporting" else GREY, 255),
            "ring_px": 3 if ceiling else (2 if status == "reporting" else 2),
            "px": px + (3 if sel else 0), "selected": sel,
            "txt_px": (9 if len(label_txt) >= 4 else 11) if dense else (11 if len(label_txt) >= 4 else 13),
            "tip_html": popup_html(r, status, fill, band_label, text_hex, ceiling),
        })
        rows.append(rec)
    out = pd.DataFrame(rows)
    # Reporting stations on top; within them the worst on top so a pile-up shows the worst, not the first.
    out["_z"] = out["status"].map({"none": 0, "stale": 0, "reporting": 1}) * 1000 + out["aqi"].fillna(0).astype(float)
    return out.sort_values("_z").drop(columns="_z").reset_index(drop=True)


def legend_items(palette: str = "project") -> list[dict]:
    cols = PALETTES[palette]
    return [{"label": b.label, "range": f"{b.lo}-{b.hi}", "hex": c, "text": text_on(c)}
            for b, c in zip(PUNJAB_BANDS, cols)]


def view_for(df: pd.DataFrame, width_px: int = 900, height_px: int = 560, pad: float = 1.35) -> dict:
    """Centre and zoom that fit all stations; Web-Mercator maths, one decimal of zoom."""
    d = df.dropna(subset=["lat", "lon"])
    if d.empty:
        return {"latitude": 30.8, "longitude": 72.5, "zoom": 6.0}
    lat0, lat1, lon0, lon1 = d["lat"].min(), d["lat"].max(), d["lon"].min(), d["lon"].max()
    lat_c, lon_c = (lat0 + lat1) / 2, (lon0 + lon1) / 2

    def y(lat):
        return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    span_x = max((lon1 - lon0) * pad, 0.02) / 360
    span_y = max((y(lat1) - y(lat0)) * pad, 0.0004) / (2 * math.pi)
    zoom = min(math.log2(width_px / 256 / span_x), math.log2(height_px / 256 / span_y))
    return {"latitude": float(lat_c), "longitude": float(lon_c), "zoom": float(round(max(3.0, min(15.0, zoom)), 1))}


# ------------------------------------------------------------------ deck
def _basemap() -> dict:
    """Same basemap rule as viz/views.py, which is proven to draw on the project laptop:
    a configured CARTO key is used, otherwise Streamlit's own default basemap."""
    key = load_settings().carto_api_key
    if key:
        return {"map_provider": "carto", "map_style": "light", "api_keys": {"carto": key}}
    return {"map_provider": None, "map_style": None}


TOOLTIP = {
    "html": "{tip_html}",
    "style": {"backgroundColor": "#FFFFFF", "color": INK, "padding": "14px 16px", "borderRadius": "14px",
              "boxShadow": "0 2px 4px rgba(15,27,45,.10), 0 14px 32px rgba(15,27,45,.18)",
              "border": "1px solid #E4E7EC", "fontFamily": FONT, "maxWidth": "300px"},
}


def layers_for(frame: pd.DataFrame, wind: bool = True, halo_px: int | None = None) -> list[pdk.Layer]:
    """Build the layer stack.

    Sizes are pinned with the numeric radius_min_pixels / radius_max_pixels props, NOT with
    radius_units="pixels". pydeck 0.9 rewrites a plain string prop into a data accessor
    (radiusUnits became "@@=pixels"), deck.gl then falls back to world-relative units and every
    circle grows to fill the screen. Found on the laptop, 3 Dec 2026; test_no_string_unit_props
    guards it. Numeric min/max are per layer, so the selected station is drawn in its own layer.
    """
    from airlume.viz import layers as L

    rep = frame[frame["status"] == "reporting"]
    px = int(frame["px"].min())
    halo_px = halo_px or (22 if len(frame) > 40 else 34)
    sel = frame[frame["selected"]]
    plain = frame[~frame["selected"]]
    sel_px = px + 3

    def dot(data, radius_px, *, fill, line=None, line_px=0, pickable=False):
        kw = dict(data=data, get_position=["lon", "lat"], get_radius=1,
                  radius_min_pixels=radius_px, radius_max_pixels=radius_px, stroked=line is not None,
                  filled=True, pickable=pickable)
        if isinstance(fill, str):
            kw["get_fill_color"] = fill
        else:
            kw["get_fill_color"] = fill
        if line is not None:
            kw.update(get_line_color=line, get_line_width=1,
                      line_width_min_pixels=line_px, line_width_max_pixels=line_px)
        if pickable:
            kw.update(auto_highlight=True, highlight_color=[36, 87, 197, 60])
        return pdk.Layer("ScatterplotLayer", **kw)

    stack: list[pdk.Layer] = []
    if not rep.empty:   # halo: a visibility aid at a fixed on-screen size, not a measured area
        stack.append(dot(rep, halo_px, fill="halo"))
    if wind:
        arrows = L.wind_arrows(rep)
        if arrows is not None:
            stack.append(arrows)
    stack.append(dot(frame, px + 3, fill=[15, 27, 45, 56]))                    # soft shadow
    if not sel.empty:                                                          # selected station
        stack.append(dot(sel, sel_px + 4, fill=[36, 87, 197, 70]))
        stack.append(dot(sel, sel_px, fill="fill", line="ring", line_px=3, pickable=True))
    if not plain.empty:
        stack.append(dot(plain, px, fill="fill", line="ring", line_px=2, pickable=True))
    stack.append(pdk.Layer(                                                    # the number
        "TextLayer", data=frame, get_position=["lon", "lat"], get_text="label", get_color="text_rgb",
        get_size="txt_px", font_family="'Inter, Segoe UI, sans-serif'", font_weight=700,
        get_text_anchor="'middle'", get_alignment_baseline="'center'", pickable=False))
    return stack


def deck(frame: pd.DataFrame, wind: bool = True, width_px: int = 900, height_px: int = 560,
         center: tuple[float, float] | None = None, zoom: float | None = None) -> pdk.Deck:
    v = view_for(frame, width_px, height_px)
    if center:
        v["latitude"], v["longitude"] = center
    if zoom:
        v["zoom"] = zoom
    return pdk.Deck(layers=layers_for(frame, wind=wind), initial_view_state=pdk.ViewState(pitch=0, bearing=0, **v),
                    tooltip=TOOLTIP, **_basemap())


def legend_html(palette: str = "project") -> str:
    """Legend chips for st.html: swatch fills only, text is ink or white by contrast, never a band colour.
    Written beside the map so the colour is never the only carrier of meaning."""
    e = html.escape
    chips = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin:2px 10px 2px 0;font:600 12px {FONT};color:{INK}">'
        f'<span style="display:inline-block;min-width:34px;padding:2px 6px;border-radius:999px;background:{i["hex"]};'
        f'color:{i["text"]};text-align:center;font-variant-numeric:tabular-nums">{e(i["range"])}</span>{e(i["label"])}</span>'
        for i in legend_items(palette))
    ext = (f'<span style="display:inline-flex;align-items:center;gap:6px;margin:2px 10px 2px 0;font:600 12px {FONT};color:{INK}">'
           f'<span style="display:inline-block;min-width:34px;padding:2px 6px;border-radius:999px;background:#fff;'
           f'border:2px dashed {GREY};text-align:center;color:#344054">–</span>Not reporting</span>')
    note = (f'<div style="margin-top:4px;font:400 12px {FONT};color:#475467">Number = AQI at that station. 500+ means at the '
            "portal's ceiling. Faint ring = a visibility aid, not a measured area. Arrows show measured wind.</div>")
    return f'<div role="group" aria-label="Map legend" style="margin:8px 0 0">{chips}{ext}{note}</div>'


def legend_chart(palette: str = "project", width: int = 640):
    """The legend as a small Altair chart, so the app needs no HTML for it (the project allows
    st.html only for its own stylesheet). Swatch fill = band; the text on it is ink or white by
    contrast; the band name and range are written out, so colour is never the only carrier."""
    import altair as alt
    items = legend_items(palette) + [{"label": "Not reporting", "range": "–", "hex": "#FFFFFF", "text": INK}]
    d = pd.DataFrame([{"i": k, "label": it["label"], "range": it["range"], "hex": it["hex"], "text": it["text"]}
                      for k, it in enumerate(items)])
    base = alt.Chart(d).encode(x=alt.X("i:O", axis=None, scale=alt.Scale(paddingInner=0.08, paddingOuter=0)))
    rect = base.mark_rect(cornerRadius=8, stroke="#98A2B3", strokeWidth=1).encode(
        y=alt.value(0), y2=alt.value(30), fill=alt.Fill("hex:N", scale=None),
        tooltip=[alt.Tooltip("label:N", title="Level"), alt.Tooltip("range:N", title="AQI")])
    num = base.mark_text(fontSize=12, fontWeight=700, dy=0, baseline="middle").encode(
        y=alt.value(15), text="range:N", color=alt.Color("text:N", scale=None))
    name = base.mark_text(fontSize=11, fontWeight=600, color=INK, baseline="top", lineBreak=" ").encode(
        y=alt.value(36), text="label:N")
    return (alt.layer(rect, num, name).properties(width=width, height=64)
            .configure(font="Inter, 'Segoe UI', sans-serif").configure_view(stroke=None))


def _cell_steps(d: pd.DataFrame) -> tuple[float, float]:
    """The grid's own spacing in degrees, so squares meet exactly instead of overlapping.

    Assuming a round 1 km made adjacent translucent squares overlap, and every shared edge
    drew as a dark seam - the surface looked like graph paper (seen on screen, 4 Dec 2026)."""
    out = []
    for col in ("lat", "lon"):
        u = pd.Series(sorted(set(d[col].round(6))))
        diffs = u.diff().dropna()
        out.append(float(diffs.median()) if len(diffs) else 0.00833)
    return out[0], out[1]


def surface_layers(cells: pd.DataFrame, palette: str = "project", opacity: int = 110,
                   cell_km: float | None = None) -> list[pdk.Layer]:
    """A filled 1 km grid of estimated AQI, drawn under the stations.

    `cells` comes from `airlume.spatial.field.grid`: lat, lon, aqi, nearest_km, mae. Each cell
    is a square polygon in the band colour of its estimate. Cells with no station near enough
    are not in the frame at all, so the painted area stops where the evidence does instead of
    fading smoothly into country nobody measures.

    This is an interpolation between sparse monitors, not a measurement. The map legend and the
    caption beside it say so; the surface is deliberately translucent so the measured stations
    stay the brightest thing on the map.
    """
    if cells is None or cells.empty:
        return []
    d = cells.dropna(subset=["lat", "lon", "aqi"]).copy()
    if d.empty:
        return []
    if cell_km is None:
        step_lat, step_lon = _cell_steps(d)
        half_lat, half_lon_fixed = step_lat / 2, step_lon / 2
    else:
        half_lat, half_lon_fixed = cell_km / 111.32 / 2, None
    d["half_lon"] = ([half_lon_fixed] * len(d) if half_lon_fixed is not None
                     else [half_lat / max(math.cos(math.radians(la)), 1e-6) for la in d["lat"]])
    d["polygon"] = [
        [[lo - hl, la - half_lat], [lo + hl, la - half_lat],
         [lo + hl, la + half_lat], [lo - hl, la + half_lat]]
        for la, lo, hl in zip(d["lat"], d["lon"], d["half_lon"])]
    d["colour"] = [_rgba(band_hex(v, palette), opacity) for v in d["aqi"]]
    d["tip_html"] = [
        f'<div style="font-family:{FONT};font-size:13px;color:{INK}">'
        f'<div style="font-weight:700">Estimated here</div>'
        f'<div style="font-size:22px;font-weight:800;margin:2px 0">{int(round(v))}'
        f'<span style="font-size:12px;font-weight:600;color:#475467"> &plusmn;{int(round(m))}</span></div>'
        f'<div style="color:#475467">{html.escape(band_for(int(min(round(v), 500))).label)}</div>'
        f'<div style="color:#667085;font-size:11px;margin-top:4px">No station here. Nearest '
        f'{k:.1f} km away.</div></div>'
        for v, m, k in zip(d["aqi"], d["mae"], d["nearest_km"])]
    return [pdk.Layer("PolygonLayer", data=d[["polygon", "colour", "tip_html"]],
                      get_polygon="polygon", get_fill_color="colour", stroked=False,
                      filled=True, pickable=True, auto_highlight=True,
                      highlight_color=[36, 87, 197, 50])]


def deck_with_surface(frame: pd.DataFrame, cells: pd.DataFrame | None = None, wind: bool = True,
                      width_px: int = 900, height_px: int = 560,
                      center: tuple[float, float] | None = None, zoom: float | None = None,
                      palette: str = "project") -> pdk.Deck:
    """The station map with the estimated surface underneath it."""
    v = view_for(frame, width_px, height_px)
    if center:
        v["latitude"], v["longitude"] = center
    if zoom:
        v["zoom"] = zoom
    layers = surface_layers(cells, palette) if cells is not None else []
    layers += layers_for(frame, wind=wind)
    return pdk.Deck(layers=layers, initial_view_state=pdk.ViewState(pitch=0, bearing=0, **v),
                    tooltip=TOOLTIP, **_basemap())
