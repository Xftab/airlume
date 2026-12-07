"""Observed and forecast AQI line chart (design spec section F, 3 Dec 2026).

Against the portal's chart (every point a big hollow marker, a blue area fill, no scale):
band stripes carry the scale, so the axis can fit the data without exaggerating it; observed is a
solid line and forecast a dashed one that starts at "now"; the forecast error band is the model's
own past MAE and is labelled as that, never as a confidence interval; markers only at max, min and
now; missing hours break the line and are marked on the baseline, never interpolated; no legend,
the lines are labelled directly.

Inputs are plain frames. observed: t (tz-aware), aqi. forecast: t, aqi (and optional lower, upper).
yesterday: t (already shifted to today's clock), aqi. All times are shown in Asia/Karachi.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from airlume.aqi import PUNJAB_BANDS, band_for

TZ = "Asia/Karachi"
INK, INK_SOFT, ACCENT, GHOST = "#0F1B2D", "#475467", "#1B3F94", "#7A8599"
EDGES = [0, 50, 100, 150, 200, 300, 400, 500]


def snapped_max(values, minimum_span: int = 100) -> int:
    """Next band edge above 1.1 x the largest value; never below `minimum_span`; capped at 500."""
    vals = [float(v) for v in values if v is not None and v == v]
    top = 1.1 * max(vals) if vals else minimum_span
    top = max(top, minimum_span)
    for e in EDGES:
        if e >= top:
            return e
    return 500


def _local(s: pd.Series) -> pd.Series:
    s = pd.to_datetime(s, utc=True)
    return s.dt.tz_convert(TZ).dt.tz_localize(None)


def _prep(df: pd.DataFrame | None, kind: str) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame({"t": pd.to_datetime([]), "aqi": [], "kind": []})
    d = df.copy()
    d["t"] = _local(d["t"])
    d["kind"] = kind
    d["band"] = [None if pd.isna(v) else band_for(int(round(min(float(v), 500)))).label for v in d["aqi"]]
    return d.sort_values("t").reset_index(drop=True)


def stripes(ymax: int) -> pd.DataFrame:
    rows = []
    for b, hx in zip(PUNJAB_BANDS, [b.colour for b in PUNJAB_BANDS]):
        lo, hi = b.lo, min(b.hi + 1, 500)
        if lo >= ymax:
            break
        rows.append({"lo": lo, "hi": min(hi, ymax), "label": b.label, "hex": hx})
    return pd.DataFrame(rows)


def extremes(observed: pd.DataFrame) -> pd.DataFrame:
    d = observed.dropna(subset=["aqi"])
    if d.empty:
        return pd.DataFrame(columns=["t", "aqi", "tag", "text", "band"])
    pts = [("Max", d.loc[d["aqi"].idxmax()]), ("Min", d.loc[d["aqi"].idxmin()]), ("Now", d.iloc[-1])]
    seen, out = set(), []
    for tag, r in pts:
        key = (r["t"], tag if tag == "Now" else "x")
        if tag != "Now" and r["t"] in seen:
            continue
        seen.add(r["t"])
        v = float(r["aqi"])
        out.append({"t": r["t"], "aqi": v, "tag": tag, "band": band_for(int(round(min(v, 500)))).label,
                    "text": f"{tag} {int(round(v))}{'+' if v >= 500 else ''}, {r['t']:%H:%M}"})
    return pd.DataFrame(out)


def missing_hours(observed: pd.DataFrame, freq: str = "1h") -> pd.DataFrame:
    """Hours between the first and last reading with no value, for the baseline ticks."""
    d = observed.dropna(subset=["aqi"])
    if d.empty:
        return pd.DataFrame({"t": pd.to_datetime([])})
    full = pd.date_range(d["t"].min().floor("h"), d["t"].max().ceil("h"), freq=freq)
    return pd.DataFrame({"t": full.difference(pd.DatetimeIndex(d["t"].dt.floor("h")))})


def forecast_band(forecast: pd.DataFrame, mae: float | None) -> pd.DataFrame:
    """The shaded band. If the caller already worked out lower/upper per hour (the measured
    error varies by lead time, see airlume/forecast/serve.py) those are used as given; a single
    `mae` is the simpler case. Hours with no measured error get no band."""
    if forecast is None or forecast.empty:
        return pd.DataFrame(columns=["t", "lower", "upper"])
    if {"lower", "upper"}.issubset(forecast.columns):
        f = forecast.dropna(subset=["lower", "upper"])
        return f[["t", "lower", "upper"]].copy()
    if mae is None or mae != mae:
        return pd.DataFrame(columns=["t", "lower", "upper"])
    f = forecast.dropna(subset=["aqi"]).copy()
    f["lower"] = (f["aqi"] - mae).clip(lower=0)
    f["upper"] = (f["aqi"] + mae).clip(upper=500)
    return f[["t", "lower", "upper"]]


def forecast_chart(observed: pd.DataFrame, forecast: pd.DataFrame | None = None,
                   yesterday: pd.DataFrame | None = None, mae: float | None = None,
                   mae_days: int = 30, full_scale: bool = False, height: int = 340,
                   others: dict[str, pd.DataFrame] | None = None) -> alt.Chart:
    obs = _prep(observed, "Observed")
    fc = _prep(forecast, "Forecast")
    ghost = _prep(yesterday, "Yesterday")
    if not obs.empty and not fc.empty:
        # start the forecast at the last observation so the dashed line has no visual break
        last = obs.dropna(subset=["aqi"]).iloc[[-1]].copy()
        last["kind"] = "Forecast"
        fc = pd.concat([last, fc], ignore_index=True)
    keep = [c for c in ("t", "aqi", "lower", "upper") if c in fc.columns]
    band = forecast_band(fc[fc["kind"] == "Forecast"][keep], mae) if not fc.empty else forecast_band(None, None)
    extra = {name: _prep(d, name) for name, d in (others or {}).items()}
    extra = {k: v for k, v in extra.items() if not v.empty}
    ymax = 500 if full_scale else snapped_max(pd.concat(
        [obs["aqi"], fc["aqi"], band.get("upper", pd.Series(dtype=float))] + [d["aqi"] for d in extra.values()]))
    now = obs.dropna(subset=["aqi"])["t"].max() if not obs.empty else None
    x = alt.X("t:T", axis=alt.Axis(format="%H:%M", grid=False,
                                   domain=False, ticks=False, labelPadding=8, labelFontSize=12, title=None))
    y = alt.Y("aqi:Q", scale=alt.Scale(domain=[0, ymax], nice=False, zero=True),
              axis=alt.Axis(values=[e for e in EDGES if e <= ymax], grid=True, gridColor="#E4E9F1", domain=False,
                            ticks=False, labelFontSize=12, title="AQI", titleAngle=0, titleAlign="left",
                            titleY=-8, titleFontSize=12, titleFontWeight=600))
    st = stripes(ymax)
    layers = [alt.Chart(st).mark_rect(opacity=0.18).encode(
        y=alt.Y("lo:Q", scale=alt.Scale(domain=[0, ymax])), y2="hi:Q",
        color=alt.Color("hex:N", scale=None))]
    if not band.empty:
        layers.append(alt.Chart(band).mark_area(color=ACCENT, opacity=0.14).encode(x="t:T", y="lower:Q", y2="upper:Q"))
    if not ghost.empty:
        layers.append(alt.Chart(ghost).mark_line(color=GHOST, strokeWidth=1.5, strokeDash=[2, 3], invalid="break-paths-filter-domains")
                      .encode(x=x, y=y, tooltip=[alt.Tooltip("t:T", format="%a %d %b, %H:%M", title="Yesterday"), alt.Tooltip("aqi:Q", title="AQI", format=".0f")]))
    if not obs.empty:
        layers.append(alt.Chart(obs).mark_line(color=ACCENT, strokeWidth=2.5, strokeCap="round", interpolate="linear",
                                               invalid="break-paths-filter-domains").encode(
            x=x, y=y, tooltip=[alt.Tooltip("t:T", format="%a %d %b, %H:%M", title="Observed (PKT)"),
                               alt.Tooltip("aqi:Q", title="AQI", format=".0f"), alt.Tooltip("band:N", title="Level")]))
    for i, (name, d) in enumerate(extra.items()):   # other people's forecasts, thin and quiet
        layers.append(alt.Chart(d).mark_line(color=GHOST, strokeWidth=1.5,
                                             strokeDash=[1, 3] if i else [4, 3],
                                             invalid="break-paths-filter-domains")
                      .encode(x=x, y=y, tooltip=[alt.Tooltip("t:T", format="%a %d %b, %H:%M", title=name),
                                                 alt.Tooltip("aqi:Q", title="AQI", format=".0f")]))
    if not fc.empty:
        layers.append(alt.Chart(fc).mark_line(color=ACCENT, strokeWidth=2.5, strokeDash=[6, 4], invalid="break-paths-filter-domains")
                      .encode(x=x, y=y, tooltip=[alt.Tooltip("t:T", format="%a %d %b, %H:%M", title="Forecast (PKT)"),
                                                alt.Tooltip("aqi:Q", title="AQI", format=".0f"), alt.Tooltip("band:N", title="Level")]))
    if now is not None:
        layers.append(alt.Chart(pd.DataFrame({"t": [now]})).mark_rule(color=INK_SOFT, strokeWidth=1).encode(x="t:T"))
    ex = extremes(obs)
    if not ex.empty:
        hex_by = {b.label: b.colour for b in PUNJAB_BANDS}
        ex = ex.assign(hex=ex["band"].map(hex_by))
        layers.append(alt.Chart(ex).mark_point(filled=True, size=113, stroke=INK, strokeWidth=1.5, opacity=1)
                      .encode(x="t:T", y="aqi:Q", fill=alt.Fill("hex:N", scale=None)))
        layers.append(alt.Chart(ex).mark_text(dy=-14, fontSize=12, fontWeight=600, color=INK)
                      .encode(x="t:T", y="aqi:Q", text="text:N"))
    mh = missing_hours(obs)
    if not mh.empty:
        layers.append(alt.Chart(mh.assign(y=0.0)).mark_tick(color="#98A2B3", thickness=2, size=6)
                      .encode(x="t:T", y=alt.Y("y:Q", scale=alt.Scale(domain=[0, ymax])), tooltip=[alt.Tooltip("t:T", title="No data", format="%a %d %b, %H:%M")]))
    ends = []
    for d_, name, colour in ([(obs, "Observed", ACCENT), (fc, "Forecast", ACCENT), (ghost, "Yesterday", GHOST)]
                             + [(d, n, GHOST) for n, d in extra.items()]):
        dd = d_.dropna(subset=["aqi"])
        if not dd.empty:
            r = dd.iloc[-1]
            ends.append({"t": r["t"], "aqi": float(r["aqi"]), "name": name, "colour": colour})
    if ends:   # direct labels at the right end of each line; no legend
        layers.append(alt.Chart(pd.DataFrame(ends)).mark_text(align="left", dx=8, fontSize=12, fontWeight=600)
                      .encode(x="t:T", y="aqi:Q", text="name:N", color=alt.Color("colour:N", scale=None)))
    chart = alt.layer(*layers).resolve_scale(color="independent", fill="independent").properties(width="container", height=height, padding={"top": 26, "right": 84, "left": 8, "bottom": 8})
    return chart.configure(font="Inter, 'Segoe UI', sans-serif").configure_view(stroke=None)
