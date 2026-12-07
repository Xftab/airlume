"""Town-wise table (spec section G): pure function returning an HTML string for `st.html`.

Accepts the frames `insights.station_table` already produces, without modifying it:
- `town_table(...)`: columns station, aqi, level, pm25, updated, status, at_ceiling (one row per station;
  the Town column shows the station name and Stations shows 1);
- `city_summary(...)`: columns city, worst, level, reporting, expected, stations_at_ceiling (one row per
  town; AQI is the worst station; PM2.5 and Updated are dashes unless optional `pm25` / `updated`
  columns are added by the caller).

Rows: reporting first, AQI descending (ties by name); not-reporting rows last with a dash and a
hollow "Not reporting" pill. Header is not coloured. Level names are written in full. No `style=`,
no script; the PM2.5 bar reuses `station_card.mini_bar_html` against the same UNVERIFIED limit.

Every class used here is defined in airlume/app/assets/airlume.css, the single stylesheet the
app loads with `st.html(Path(...)/"assets"/"airlume.css")`; this module exports no CSS.

The `.al-tt-wrap` div is the table's scroll container, which is what lets the header stick:
`position: sticky` has no effect unless some ancestor actually scrolls, so the wrapper carries
the frame and a max height in CSS, and is given `tabindex="0"` with a `role="region"` label so
the table can also be scrolled from the keyboard.
"""

from __future__ import annotations

import html

import pandas as pd

from airlume.viz.station_card import (
    LIMITS_UNVERIFIED, _finite, _num, hollow_pill_html, mini_bar_html, pill_html,
)
from airlume.viz.station_map import CEILING

_E = html.escape

def _row_model(r: dict, summary: bool) -> dict:
    if summary:
        rep = int(r.get("reporting") or 0)
        exp = r.get("expected")
        aqi = _finite(r.get("worst"))
        ok = rep > 0 and aqi is not None
        return {"town": str(r.get("city") or ""), "stations": f"{rep} of {int(exp)}" if _finite(exp) is not None else str(rep),
                "aqi": aqi if ok else None, "ok": ok, "pm25": _finite(r.get("pm25")) if ok else None,
                "updated": str(r.get("updated") or "")}
    ok = str(r.get("status") or "") == "reporting" and _finite(r.get("aqi")) is not None
    return {"town": str(r.get("station") or r.get("name") or ""), "stations": "1",
            "aqi": _finite(r.get("aqi")) if ok else None, "ok": ok,
            "pm25": _finite(r.get("pm25")) if ok else None, "updated": str(r.get("updated") or "")}


def table_html(df: pd.DataFrame) -> str:
    cols = ["Town", "Stations", "AQI", "Level", "PM2.5", "Updated"]
    if df is None or len(df) == 0:
        return '<p class="al-muted">No stations to show.</p>'
    summary = "worst" in df.columns and "city" in df.columns
    rows = [_row_model(r, summary) for r in df.to_dict("records")]
    rows.sort(key=lambda m: (not m["ok"], -(m["aqi"] or 0), m["town"].lower()))
    head = "".join(f'<th scope="col" class="al-tt-r">{c}</th>' if c == "AQI" else f'<th scope="col">{c}</th>'
                   for c in cols)
    body = []
    for m in rows:
        dash = '<span class="al-num al-tt-off" aria-label="no value">&ndash;</span>'
        if m["ok"]:
            a = m["aqi"]
            aqi_txt = f"{CEILING}+" if a >= CEILING else f"{int(round(a))}"
            aqi_cell = f'<span class="al-tt-aqi al-num">{aqi_txt}</span>'
            level = pill_html(a)
            if m["pm25"] is not None and m["pm25"] >= 0:
                lim = LIMITS_UNVERIFIED["pm25"]
                # The bar tops out at 3 x the limit, and in winter most Punjab readings are
                # past that, so the multiplier is printed too: otherwise a column of full
                # bars would say the same thing for 50 and for 450.
                over = (f'<span class="al-sc-x"><span aria-hidden="true">!</span> '
                        f'x{m["pm25"] / lim:.1f} limit</span>' if m["pm25"] > lim else "")
                pm = (f'<span class="al-sc-pv"><span class="al-num">'
                      f'{_E(_num(m["pm25"], "pm25"))}</span>{over}</span>'
                      f'{mini_bar_html(m["pm25"], lim, "PM2.5", "µg/m³")}')
            else:
                pm = dash
        else:
            aqi_cell, level, pm = dash, hollow_pill_html(), dash
        upd = _E(m["updated"]) if m["updated"] else dash
        body.append(
            f'<tr class="al-tt-row"><th scope="row" dir="auto">{_E(m["town"])}</th>'
            f'<td class="al-num">{_E(m["stations"])}</td><td class="al-tt-r">{aqi_cell}</td>'
            f'<td>{level}</td><td class="al-tt-pm">{pm}</td><td class="al-muted">{upd}</td></tr>')
    return ('<div class="al-tt-wrap" tabindex="0" role="region" '
            'aria-label="Town-wise air quality table, scrollable"'
            '><table class="al-table al-tt">'
            '<caption class="al-sr-only">Town-wise air quality, worst first; towns not reporting are listed last</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
