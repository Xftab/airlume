"""Altair heat grid for `insights.trend_grid` (the portal's "Trends" panel).

Cells are coloured by the Punjab AQI band of the hourly value. A cell with no reading
is drawn as an outlined empty square, never as a colour, so a gap in the archive reads
as a gap and not as clean air.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from airlume.aqi import PUNJAB_BANDS

_BAND_DOMAIN = [b.label for b in PUNJAB_BANDS]
_BAND_RANGE = [b.colour for b in PUNJAB_BANDS]


def _band_label(v) -> str | None:
    if v is None or v != v:
        return None
    a = max(0, min(500, int(round(v))))
    for b in PUNJAB_BANDS:
        if b.lo <= a <= b.hi:
            return b.label
    return PUNJAB_BANDS[-1].label


def heat_grid(grid: pd.DataFrame, height: int = 260) -> alt.Chart:
    """Layered chart: empty outlines for missing hours, coloured cells for readings."""
    g = grid.copy()
    g["band"] = g["value"].map(_band_label)
    day_order = list(dict.fromkeys(g["day_label"]))
    x = alt.X("hour:O", title="Hour (Pakistan time)", axis=alt.Axis(labelAngle=0))
    y = alt.Y("day_label:O", title=None, sort=day_order)

    missing = alt.Chart(g[~g["observed"]]).mark_rect(
        fill="transparent", stroke="#B9B2A3", strokeWidth=0.6, strokeDash=[2, 2]
    ).encode(x=x, y=y)

    seen = alt.Chart(g[g["observed"]]).mark_rect(stroke="#FFFFFF", strokeWidth=1).encode(
        x=x, y=y,
        color=alt.Color("band:N", scale=alt.Scale(domain=_BAND_DOMAIN, range=_BAND_RANGE),
                        legend=alt.Legend(title="Band", orient="bottom")),
        tooltip=[alt.Tooltip("day_label:N", title="Day"), alt.Tooltip("hour:O", title="Hour"),
                 alt.Tooltip("value:Q", title="AQI", format=".0f"), alt.Tooltip("band:N", title="Band")],
    )
    return (missing + seen).properties(height=height)
