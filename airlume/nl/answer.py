"""Turn a ResolvedQuery plus store results into one honest sentence.

Code writes the sentence from numbers; the language model is not involved,
so the text can never contradict the data (weakness W4).
"""

from __future__ import annotations

import pandas as pd

from airlume.aqi import (GAS_NAMES, aqi_estimate, band_for, city_cap_estimate,
                        gas_on_published_table, portal_scale_at)
from airlume.insights.graded_response import response_for_aqi
from airlume.nl.resolve import ResolvedQuery, window_coverage
from airlume.pipeline.registry import Registry
from airlume.pipeline.store import Store


def pick_extreme(df: pd.DataFrame, value_col: str, labels: pd.Series, *, worst: bool):
    """The highest (or lowest) row, with ties broken by label.

    Added 2 Dec 2026. Whenever the index saturates, several stations carry exactly
    the same value -- on 2 Dec seven of the eleven Lahore stations read 500 -- and
    the winner was then decided by whichever sort each caller happened to use.
    `answer.py` used `sort_values`, whose default kind is not stable, and the app's
    KPI card used `idxmax`, which takes the first row in frame order, so the card
    said "Worst right now: GT Road, 500" while the sentence below it said "worst:
    DHA Phase 6 at 500". Both were true and the pair looked like a bug in the data.

    Sorting on (value, label) makes the choice deterministic and identical in every
    caller: among equal values the alphabetically first name wins. It does not make
    the tie meaningful -- only the top-band refit can do that -- but the app now
    tells one story about it.
    """
    order = pd.DataFrame(
        {"_v": df[value_col].astype(float).to_numpy(), "_k": labels.astype(str).to_numpy()}
    ).sort_values(["_v", "_k"], ascending=[not worst, True], kind="mergesort")
    return df.iloc[int(order.index[0])]   # positional: safe if the frame's index repeats

_METRIC_NAME = {"aqi": "AQI", "pm25": "PM2.5 (ug/m3)", "pm10": "PM10 (ug/m3)"}


def _fmt(v: float, metric: str) -> str:
    return f"{v:.0f}" if metric == "aqi" else f"{v:.1f}"


def _advice(q: ResolvedQuery, aqi: float | None, where: str | None = None) -> str:
    """The published advisory for a current AQI reading, or "" when none applies.

    Added 30 Oct 2026. The classmate questions showed about one in five asks what
    to *do* at the current level -- mask, walk, children outside -- and prompt v3
    refused every one of them. Prompt v4 accepts them as the ordinary
    current-reading form and the guidance is attached here rather than by the
    model: the wording comes from `insights.graded_response`, which carries the
    Punjab Smog Policy 2023 and WHO bands verbatim, so the sentence is still
    written by code from a number (design rule 2).

    Deliberately narrow:

    * Only on a current reading. An advisory about a window that has already
      closed would be telling someone what they should have done.
    * Only for AQI; a raw PM2.5 figure has no band to advise on.
    * Never on a forecast. `_forecast_answer` keeps "a prediction, never advice",
      which is the older rule and still the right one.
    * `where` names which reading the advice belongs to, because a city-wide
      answer quotes its worst station and the advice follows that station rather
      than the city as a whole.
    """
    current = q.aggregation == "latest" or (q.time_label == "now" and q.aggregation in ("max", "min"))
    if not current or q.metric != "aqi" or aqi is None or pd.isna(aqi):
        return ""
    r = response_for_aqi(int(round(float(aqi))))
    if r is None:
        return ""
    return f" Advice for {where}: {r.outdoor_activity}" if where else f" Advice: {r.outdoor_activity}"


def _published_table_note(r, published: float | None) -> str:
    """What EPA Punjab's own published table gives, when the portal's figure is lower.

    Added 10 Dec 2026 (claude/30 section 4, claude/31 section 2). From about 12 Nov the
    portal prints the PM sub-index whenever PM is reported, even in the hours when a
    gas is higher on its own Annexure IV table: 28 archived hours read 4 to 69 points
    below it, in the afternoon and evening hours when traffic and photochemistry
    rather than dust drive exposure.

    The portal's number stays the answer -- it is what the public sees and what W1 is
    scored against. This adds one labelled line saying what is left out, the same
    shape as the above-ceiling estimate: never a substitution, and always named as
    the published table rather than as the reading.

    Compared against the figure actually shown, not against a date, so an hour the
    portal did count the gas for stays silent (the two agree), and a fourth
    unannounced portal change cannot make this line lie.
    """
    if published is None or pd.isna(published):
        return ""
    g, gas = gas_on_published_table(
        getattr(r, "pm25", None), getattr(r, "pm10", None), portal_scale_at(r.ts),
        o3=getattr(r, "o3", None), no2=getattr(r, "no2", None),
        so2=getattr(r, "so2", None), co=getattr(r, "co", None))
    if g is None or g <= float(published):
        return ""
    return (f" {GAS_NAMES[gas]} here is {g} on EPA Punjab's published breakpoint table; "
            "the portal's figure counts particulates only.")


def _city_cap_note(store: Store, reg: Registry, city_id: str, ts,
                   published: float | None, n_stations=None) -> str:
    """One labelled line when the published city figure averages in capped stations.

    Added 10 Dec 2026 (claude/31 section 4). The city headline is the mean of the
    published station indices, and the portal truncates each of those at 500, so on
    about half of all Lahore hours the city number is held down -- by a median of 13
    points and up to 113. Since 2 Dec the app has shown a station through the ceiling
    as a labelled estimate while the city card showed the capped mean, so the two
    could disagree on one screen.

    `aqi.city_cap_estimate` says nothing unless our station set is exactly the set the
    portal averaged and the rule reproduces the published figure for that hour, so a
    thin hour or a changed portal rule is silent rather than wrong.
    """
    if published is None or pd.isna(published):
        return ""
    ids = [st.station_id for st in reg.stations_in(city_id)]
    if not ids:
        return ""
    if n_stations is None:
        row = store.city_row_at(city_id, ts)
        if row.empty:
            return ""
        n_stations = row["n_stations"].iloc[0]
    if pd.isna(n_stations):
        # The portal leaves `n_stations` blank on a large minority of hours -- 211 of
        # 542 matched Lahore city-hours to 10 Dec. Requiring it would have silenced
        # this line on 184 hours where we hold the whole registered network and the
        # rule is exact (184 of 184). Fall back to the registry's own count, which
        # means the line still demands a complete station set; the reproduction check
        # inside `city_cap_estimate` remains the real guard, and it is what refuses
        # the hour if the portal averaged a set we do not hold.
        n_stations = len(ids)
    rows = store.station_values_at(ids, ts)
    if rows.empty:
        return ""
    est = city_cap_estimate(
        [(r.aqi, r.pm25, r.pm10) for r in rows.itertuples()], n_stations, published)
    if est is None:
        return ""
    name = reg.city(city_id).name
    return (f" {est.capped} of {name}'s {est.n_stations} stations are published at the 500 "
            f"ceiling and the city figure is their mean, so averaging the estimates past "
            f"the ceiling puts it nearer {est.estimate}.")


_FC_SOURCES = (("punjab_epa_forecast", "EPA Punjab"), ("open_meteo_cams_forecast", "CAMS model"))


def _when(ts: pd.Timestamp, now: pd.Timestamp, tz: str = "Asia/Karachi") -> str:
    """'16:00' today, '10:00 tomorrow' otherwise -- a 24-hour horizon crosses midnight."""
    local, today = ts.tz_convert(tz), now.tz_convert(tz).date()
    if local.date() == today:
        return f"{local:%H:%M}"
    if (local.date() - today).days == 1:
        return f"{local:%H:%M} tomorrow"
    return f"{local:%H:%M} on {local:%d %b}"


def _forecast_answer(q: ResolvedQuery, store: Store, reg: Registry,
                     now: pd.Timestamp | None = None) -> str:
    """Answer a question about the future from the stored relayed forecasts.

    Before 16 Oct a forecast question fell through to the station path and was
    answered with current readings -- the present given as an answer about the
    future. Rules kept here:

    * A prediction, never advice. "Will it be safe to go out?" gets the predicted
      AQI and the portal's own band label, never "safe" or "go out".
    * City-level only. Neither source forecasts a station, so a named station or
      neighbourhood is answered for Lahore and the sentence says so.
    * Every number carries its source and that source's measured error, or says
      plainly that there is not yet enough history to know it.
    """
    from airlume.forecast.skill import scorecard
    from airlume.forecast.window import lowest_window, outlook

    city = reg.city(q.city_id)
    fc = store.all_forecasts(q.city_id)
    if fc.empty:
        if q.city_id != "PB-LHE":
            return (f"No forecast is published for {city.name}; the EPA Punjab portal "
                    "publishes one for Lahore only.")
        return "No forecast is stored yet. Each hourly round captures the next 24 hours."

    sc = scorecard(store.forecast_errors_with_baselines(q.city_id))
    tz = "Asia/Karachi"
    ref = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now).tz_convert("UTC")
    parts = []
    for src, label in _FC_SOURCES:
        o = outlook(fc, src, now)
        if o is None:
            continue
        mae = None
        key = {"punjab_epa_forecast": "EPA Punjab", "open_meteo_cams_forecast": "CAMS"}[src]
        if not sc.empty and key in sc.index and pd.notna(sc.loc[key, "mae"]):
            mae = float(sc.loc[key, "mae"])
        w = lowest_window(fc, hours=2, source=src, now=now)
        band = band_for(int(round(o.mean_aqi)))
        text = (f"{label} forecasts {city.name}'s AQI over the next {o.n_hours} hours at around "
                f"{o.mean_aqi:.0f} ({band.label.lower() if band else 'unbanded'}), highest about "
                f"{o.max_aqi:.0f} at {_when(o.max_at, ref, tz)}")
        if w is not None:
            end = w.end + pd.Timedelta(hours=1)
            text += (f" and lowest around {w.mean_aqi:.0f} between "
                     f"{_when(w.start, ref, tz)} and {_when(end, ref, tz)}")
        text += "."
        text += (f" It has been out by about {mae:.0f} points on average so far."
                 if mae is not None else " Not enough scored history yet to say how accurate it is.")
        parts.append(text)

    if not parts:
        return "No forecast hours remain ahead in the stored issues; the next hourly round will add some."

    lead = ""
    if q.station_id:
        st = {s.station_id: s.name for s in reg.stations_in(q.city_id)}.get(q.station_id, q.station_id)
        lead = f"Forecasts are published for {city.name} as a whole, not for {st}. "
    return lead + " ".join(parts)


def _city_window_value(store: Store, reg: Registry, city_id: str, start, end, metric: str,
                       aggregation: str, threshold: int | None):
    """One city's aggregate over [start, end) from the stored city-level hourly series.

    Returns (value, n_hours) or None when the city has no rows in the window. Rows
    from the city's primary source are preferred; if it has none, whatever rows exist.
    """
    ser = store.city_series(city_id, start, end, metric)
    if ser.empty:
        return None
    primary = reg.city(city_id).primary_source
    pri = ser[ser["source"] == primary]
    ser = pri if not pri.empty else ser
    vals = ser["value"].dropna()
    if vals.empty:
        return None
    if aggregation == "count_hours_above":
        return float((vals > threshold).sum()), int(len(vals))
    func = {"mean": "mean", "latest": "mean", "max": "max", "min": "min"}[aggregation]
    return float(getattr(vals, func)()), int(len(vals))


def _city_window_answer(q: ResolvedQuery, store: Store, reg: Registry) -> str:
    """City-level answer over a window, for questions that are not about "right now".

    Added 1 Nov 2026. Before this, any non-Lahore or city-overview question went to
    `latest_city_values`, so "how was Faisalabad in October?" was answered with
    today's number and the window was silently ignored. Here the window is honoured,
    the sentence says which window and how many hours it rests on, and a city with
    no rows in it is named rather than skipped.
    """
    from zoneinfo import ZoneInfo

    tz = ZoneInfo("Asia/Karachi")
    window = f"{q.start.astimezone(tz):%d %b %H:%M} to {q.end.astimezone(tz):%d %b %H:%M}"
    names = {c.city_id: c.name for c in reg.cities}
    metric_name = _METRIC_NAME[q.metric]

    def val(cid, start=q.start, end=q.end):
        return _city_window_value(store, reg, cid, start, end, q.metric, q.aggregation, q.threshold)

    def show(v: float) -> str:
        return f"{v:.0f}" if q.aggregation == "count_hours_above" else _fmt(v, q.metric)

    if q.aggregation == "count_hours_above":
        what = f"hours with {metric_name} above {q.threshold}"
    else:
        what = f"{q.aggregation} {metric_name}"

    def band(v: float) -> str:
        if q.metric != "aqi" or q.aggregation == "count_hours_above":
            return ""
        b = band_for(int(round(v)))
        return f" ({b.label.lower()})" if b else ""

    if q.compare_city_id:
        a, b = val(q.city_id), val(q.compare_city_id)
        if a is None or b is None:
            missing = [names[c] for c, r in ((q.city_id, a), (q.compare_city_id, b)) if r is None]
            return f"No city data for {' and '.join(missing)} in {window}."
        (va, na), (vb, nb) = a, b
        if q.aggregation == "min":
            worse = names[q.compare_city_id] if vb <= va else names[q.city_id]
            tail = f"{worse} is cleaner."
        else:
            worse = names[q.city_id] if va >= vb else names[q.compare_city_id]
            tail = f"{worse} is worse."
        return (f"{names[q.city_id]}: {what} {show(va)} over {na} h · "
                f"{names[q.compare_city_id]}: {show(vb)} over {nb} h ({window}). {tail}")

    if q.view == "city_overview" and not q.compare_start and not q.city_named:
        res = {c.city_id: val(c.city_id) for c in reg.cities}
        res = {k: v for k, v in res.items() if v is not None}
        if not res:
            return f"No city data in {window}."
        order = sorted(res.items(), key=lambda kv: kv[1][0], reverse=(q.aggregation != "min"))
        top_id, (tv, tn) = order[0]
        word = "cleanest" if q.aggregation == "min" else "worst"
        own = ""
        if q.city_id in res and q.city_id != top_id:
            own = f" {names[q.city_id]}: {show(res[q.city_id][0])}."
        bl = band(tv).replace(" (", ", ").rstrip(")")
        return (f"{names[top_id]} had the {word} air over {window} ({what} {show(tv)}{bl}; "
                f"{tn} h of data; {len(res)} cities have data).{own}")

    r = val(q.city_id)
    if r is None:
        return f"No {names[q.city_id]} city data in {window}."
    v, n = r
    text = f"{names[q.city_id]}: {what} {show(v)}{band(v)} over {n} h of data ({window})."
    if q.compare_start is not None and q.compare_end is not None:
        prev = val(q.city_id, q.compare_start, q.compare_end)
        if prev is None:
            text += " No data for the comparison window."
        else:
            pv, pn = prev
            word = "worse" if v > pv else "better" if v < pv else "the same"
            diff = f" by {abs(v - pv):.0f}" if word != "the same" else ""
            text += f" Comparison window: {show(pv)} over {pn} h, so {word}{diff}."
    return text


def _rank_now(q: ResolvedQuery) -> bool:
    """A "where is it worst / cleanest right now?" question (prompt v5: max or min with time now)."""
    return q.time_label == "now" and q.aggregation in ("max", "min")


def _latest_city_value(store: Store, reg: Registry, q: ResolvedQuery) -> tuple[float, pd.Timestamp] | None:
    """The city's own latest figure (portal city AQI for Lahore) within the question's window.

    Prefers the city's primary source; falls back to whatever rows exist (test data).
    """
    ser = store.city_series(q.city_id, q.start - pd.Timedelta(hours=3), q.end, q.metric)
    if ser.empty:
        return None
    primary = reg.city(q.city_id).primary_source
    pri = ser[ser["source"] == primary]
    ser = (pri if not pri.empty else ser).dropna(subset=["value"])
    if ser.empty:
        return None
    last = ser.sort_values("ts").iloc[-1]
    return float(last["value"]), pd.Timestamp(last["ts"])


_DAY_PARTS = (("night (00-06)", 0, 6), ("morning (06-12)", 6, 12),
              ("afternoon (12-18)", 12, 18), ("evening (18-24)", 18, 24))


def _hour_of_day_answer(q: ResolvedQuery, store: Store, reg: Registry) -> str:
    """Average by hour of the day (Asia/Karachi) over the window: "is smog lower at night?".

    Added 6 Nov 2026 (prompt v5, group 5 of the 2 Nov classmate run): these questions
    were answered with a weekly worst/cleanest station ranking. For a whole city the
    city-level series is used, because it has no night gaps; the station series has
    them (the laptop collector sleeps), and a profile built from it would leave the
    night out. Every number is computed here; the sentence says how many hours it
    rests on and which hours are thin.
    """
    from zoneinfo import ZoneInfo

    tz = ZoneInfo("Asia/Karachi")
    city = reg.city(q.city_id)
    if q.station_id:
        ser = store.station_series([q.station_id], q.start, q.end, q.metric)
        where = {s.station_id: s.name for s in reg.stations_in(q.city_id)}.get(q.station_id, q.station_id)
    else:
        ser = store.city_series(q.city_id, q.start, q.end, q.metric)
        pri = ser[ser["source"] == city.primary_source] if not ser.empty else ser
        ser = pri if not pri.empty else ser
        where = f"{city.name} (city level)"
    ser = ser.dropna(subset=["value"]) if not ser.empty else ser
    if ser.empty:
        return f"No hourly {_METRIC_NAME[q.metric]} data for {where} in that window."
    local = pd.to_datetime(ser["ts"], utc=True).dt.tz_convert(tz)
    by_hour = ser.groupby(local.dt.hour)["value"].agg(["mean", "size"])
    lo_h, hi_h = int(by_hour["mean"].idxmin()), int(by_hour["mean"].idxmax())
    parts = []
    for label, a, b in _DAY_PARTS:
        sel = by_hour.loc[[h for h in by_hour.index if a <= h < b]]
        if not sel.empty:
            mean = float((sel["mean"] * sel["size"]).sum() / sel["size"].sum())
            parts.append(f"{label} {_fmt(mean, q.metric)}")
    thin = int((by_hour["size"] < 3).sum()) + (24 - len(by_hour))
    window = f"{q.start.astimezone(tz):%d %b} to {q.end.astimezone(tz):%d %b}"
    text = (f"{where}, average {_METRIC_NAME[q.metric]} by time of day, {window} ({len(ser)} h of data, Asia/Karachi): "
            f"lowest around {lo_h:02d}:00 ({_fmt(float(by_hour.loc[lo_h, 'mean']), q.metric)}), "
            f"highest around {hi_h:02d}:00 ({_fmt(float(by_hour.loc[hi_h, 'mean']), q.metric)}). "
            + "; ".join(parts) + ".")
    if thin:
        text += f" {thin} of the 24 hours have fewer than 3 days of data, so treat those as rough."
    return text


def answer(q: ResolvedQuery, store: Store, reg: Registry,
           now: pd.Timestamp | None = None) -> str:
    """Answer one resolved question, after checking the window against the archive.

    Added 1 Nov 2026. A question about a period the hourly archive does not reach
    (the q024 type: a hallucinated 2023 date) used to fall through to "No data for
    that place and time", or worse, to a city-level figure for another window. Now:

    * no overlap at all -> one sentence saying what the archive covers, nothing else;
    * window starts before the archive -> the answer, plus a note that it covers
      only the later part;
    * a comparison window outside the archive -> a note after the answer.

    Skipped for forecasts and for "latest" (the window is then the last three hours,
    and the existing no-recent-data wording already covers a stale store).
    """
    if q.view == "forecast" or q.aggregation == "latest":
        return _answer_body(q, store, reg, now)
    lo, hi = store.archive_bounds()
    cov = window_coverage(q.start, q.end, lo, hi)
    if cov.kind == "outside":
        return cov.message
    text = _answer_body(q, store, reg, now)
    if cov.kind == "partial":
        text += " " + cov.message
    if q.compare_start is not None and q.compare_end is not None and not q.compare_city_id:
        ccov = window_coverage(q.compare_start, q.compare_end, lo, hi, "the comparison window")
        if ccov.kind != "inside":
            text += " " + ccov.message
    return text


def _answer_body(q: ResolvedQuery, store: Store, reg: Registry,
                 now: pd.Timestamp | None = None) -> str:
    """`now` overrides the clock, and exists so a test can be deterministic.

    Added 30 Oct 2026. `_forecast_answer` already took `now`, but `answer` did
    not pass one through, so the single test that checked the dispatch had to
    run against the wall clock while every other test in that file pinned the
    date. Its fixture forecasts are anchored to 16 Oct, so the test passed when
    it was written and has failed every day since those hours fell into the
    past -- a red suite that says nothing about the code. Production callers
    leave this None and get the real clock.
    """
    city = reg.city(q.city_id)
    if q.view == "forecast":
        return _forecast_answer(q, store, reg, now)
    if q.aggregation == "hour_of_day":
        return _hour_of_day_answer(q, store, reg)
    if q.city_id != "PB-LHE" or q.view == "city_overview" or q.compare_city_id:
        if q.aggregation != "latest" and not _rank_now(q):
            return _city_window_answer(q, store, reg)
        cf = store.latest_city_values().dropna(subset=[q.metric])
        if cf.empty:
            return "No city data is available yet."
        names = {c.city_id: c.name for c in reg.cities}
        if q.compare_city_id:
            a = cf[cf.city_id == q.city_id]
            b = cf[cf.city_id == q.compare_city_id]
            if a.empty or b.empty:
                # Name the city (17 Nov 2026). The old reply, "One of the two cities has no recent
                # data.", left the person guessing which one; a run of the classmate questions
                # showed it for Lahore-versus-Karachi and Peshawar-versus-Quetta.
                missing = [n for n, d in ((city.name, a), (names[q.compare_city_id], b)) if d.empty]
                return (f"I have no recent {_METRIC_NAME[q.metric]} reading for {' or '.join(missing)}, "
                        "so I cannot compare them right now.")
            va, vb = float(a[q.metric].iloc[0]), float(b[q.metric].iloc[0])
            worse = city.name if va >= vb else names[q.compare_city_id]
            return (f"{city.name}: {_METRIC_NAME[q.metric]} {_fmt(va, q.metric)} · "
                    f"{names[q.compare_city_id]}: {_fmt(vb, q.metric)}. {worse} is worse right now.")
        row = cf[cf.city_id == q.city_id]
        if q.city_named and q.aggregation == "latest" and row.empty:
            # 20 Nov 2026: a named city with no reading fell through to the ranking below, so
            # "What is the AQI in Karachi right now?" was answered "Muzaffargarh has the worst
            # air right now", and "PM2.5 in Multan?" with Lahore's PM2.5. Say so instead.
            return f"I have no recent {_METRIC_NAME[q.metric]} reading for {city.name}."
        if q.city_named and q.aggregation == "latest" and not row.empty:
            # "Is the air clean in Lahore?" names one city: answer for it first (6 Nov 2026,
            # group 3 of the 2 Nov run, which got "Gujranwala has the worst air" instead).
            v = float(row[q.metric].iloc[0])
            worst = cf.sort_values(q.metric, ascending=False).iloc[0]
            tail = f" ({band_for(int(round(v))).label.lower()})" if q.metric == "aqi" else ""
            ctx = ("" if worst.city_id == q.city_id else
                   f" Worst monitored city right now: {names[worst.city_id]} at {_fmt(float(worst[q.metric]), q.metric)}.")
            cap = (_city_cap_note(store, reg, q.city_id, row["ts"].iloc[0], v,
                                  row["n_stations"].iloc[0])
                   if q.metric == "aqi" and "n_stations" in row.columns else "")
            return (f"{city.name} right now: {_METRIC_NAME[q.metric]} {_fmt(v, q.metric)}{tail}.{ctx}{cap}"
                    + _advice(q, v if q.metric == "aqi" else None))
        if q.aggregation == "min":
            r = cf.sort_values(q.metric).iloc[0]
        else:
            r = cf.sort_values(q.metric, ascending=False).iloc[0]
        own = f" {city.name} is at {_fmt(float(row[q.metric].iloc[0]), q.metric)}." if not row.empty else ""
        word = "cleanest" if q.aggregation == "min" else "worst"
        return (f"{names[r.city_id]} has the {word} air right now "
                f"({_METRIC_NAME[q.metric]} {_fmt(float(r[q.metric]), q.metric)}, "
                f"{band_for(int(r.aqi)).label.lower()}).{own}"
                + _advice(q, r.aqi, names[r.city_id]))

    stations = reg.stations_in(q.city_id)
    ids = [q.station_id] if q.station_id else [s.station_id for s in stations]
    name_of = {s.station_id: s.name for s in stations}
    agg = "latest" if _rank_now(q) else q.aggregation  # "worst right now" ranks the latest values
    df = store.aggregate(ids, q.start, q.end, q.metric, agg, q.threshold)
    if df.empty and q.metric == "aqi" and not q.station_id:
        # Station-level rows start when our own collection started; the city-level hourly
        # series (from the portal's 7-day trend) reaches further back. Use it, and say so.
        cur = store.city_series(q.city_id, q.start, q.end, "aqi")
        cur = cur[cur["source"] == "punjab_epa"]
        if not cur.empty:
            if q.aggregation == "count_hours_above" and q.threshold is not None:
                total = int((q.end - q.start).total_seconds() // 3600)
                return (f"City-level AQI (no station rows for that window yet): {int((cur['value'] > q.threshold).sum())} of "
                        f"{total} hours above {q.threshold}.")
            func = {"mean": "mean", "max": "max", "min": "min", "latest": "mean"}[q.aggregation]
            v = float(getattr(cur["value"], func)())
            text = f"{city.name} city-level AQI ({q.aggregation if q.aggregation != 'latest' else 'mean'} over the window): {v:.0f} ({band_for(int(v)).label.lower()})."
            if q.compare_start is not None:
                prev = store.city_series(q.city_id, q.compare_start, q.compare_end, "aqi")
                prev = prev[prev["source"] == "punjab_epa"]
                if not prev.empty:
                    pv = float(getattr(prev["value"], func)())
                    word = "worse" if v > pv else "better"
                    text += f" Compared window: {pv:.0f}. {word.capitalize()} by {abs(v - pv):.0f} points."
            return text + " Station-level detail starts from when hourly collection began."
        return "No data for that place and time."

    window = f"{q.start.astimezone():%d %b %H:%M} to {q.end.astimezone():%d %b %H:%M}"
    if q.aggregation == "count_hours_above":
        total_hours = int((q.end - q.start).total_seconds() // 3600)
        parts = [f"{name_of[r.station_id]}: {int(r.value)} of {total_hours} h" for r in df.itertuples()]
        return (f"Hours with {_METRIC_NAME[q.metric]} above {q.threshold} ({window}): "
                + "; ".join(parts) + ".")

    col = q.metric if agg == "latest" else "value"
    df = df.dropna(subset=[col])
    if df.empty:
        return "No recent data for that place."
    if q.station_id:
        v = float(df[col].iloc[0])
        tail = f" ({band_for(int(v)).label.lower()})" if q.metric == "aqi" else ""
        when = "right now" if agg == "latest" else f"{q.aggregation}, {window}"
        shown = _fmt(v, q.metric)
        gas_note = ""
        if q.metric == "aqi" and agg == "latest":
            lv = store.latest_station_values([q.station_id])
            if not lv.empty:
                e, _ = aqi_estimate(lv["pm25"].iloc[0], lv["pm10"].iloc[0])
                if e is not None:
                    shown = f"~{e}"
                    tail = (f" ({band_for(500).label.lower()}), an estimate past the 500 "
                            "ceiling the portal stops at")
                else:
                    gas_note = _published_table_note(next(lv.itertuples()), v)
        return (f"{name_of[q.station_id]}: {_METRIC_NAME[q.metric]} {shown}{tail}, {when}."
                + gas_note + _advice(q, v, name_of[q.station_id]))
    # Past the 500 ceiling every saturated station reads the same number, so both
    # the ranking and the sentence would be arbitrary among them (2 Dec 2026: six
    # stations at 500, truly between about 506 and 705, and the app named the
    # cleanest of the six as worst). Where a station is past the ceiling, rank and
    # report the estimate instead, marked as an estimate. Only for "right now":
    # an estimate built on an average of capped values would mean nothing.
    est_of: dict[str, int] = {}
    if q.metric == "aqi" and agg == "latest":
        for r in store.latest_station_values(ids).itertuples():
            e, _ = aqi_estimate(getattr(r, "pm25", None), getattr(r, "pm10", None))
            if e is not None:
                est_of[r.station_id] = e

    def _val(sid: str, v: float) -> str:
        """The number as the user should read it: an estimate is labelled as one."""
        e = est_of.get(sid)
        return f"an estimated {e}" if e is not None else _fmt(v, q.metric)

    _labels = df["station_id"].map(name_of)
    _rank = "_rank_value"
    df = df.assign(**{_rank: [est_of.get(sid, v) for sid, v in zip(df["station_id"], df[col])]})
    worst = pick_extreme(df, _rank, _labels, worst=True)
    best = pick_extreme(df, _rank, _labels, worst=False)
    missing = len(ids) - len(df)
    miss = f" {missing} station(s) have no data." if missing else ""
    over = sum(1 for sid in df["station_id"] if sid in est_of)
    ceiling = (f" {over} station{'s are' if over > 1 else ' is'} past the 500 ceiling the "
               f"portal stops at; figures above it are estimated from the concentrations.") if over else ""
    if q.aggregation == "latest":
        # "How is the air?" / "should I go out?" with no place: the city's own level first,
        # then the spread, and the advice for the city level (6 Nov 2026, group 2 of the
        # 2 Nov run: ten such questions got only "Worst right now" and the worst station's
        # advice). A ranking question now arrives as max or min and is answered below.
        cv = _latest_city_value(store, reg, q)
        spread = (f"Across {len(df)} stations it ranges from {_val(best.station_id, float(best[col]))} at "
                  f"{name_of[best.station_id]} to {_val(worst.station_id, float(worst[col]))} at "
                  f"{name_of[worst.station_id]}.{miss}{ceiling}")
        if cv is not None:
            v, ts = cv
            from zoneinfo import ZoneInfo
            at = ts.tz_convert(ZoneInfo("Asia/Karachi")).strftime("%H:%M")
            tail = f" ({band_for(int(round(v))).label.lower()})" if q.metric == "aqi" else ""
            cap = _city_cap_note(store, reg, q.city_id, ts, v) if q.metric == "aqi" else ""
            return (f"{city.name} right now: {_METRIC_NAME[q.metric]} {_fmt(v, q.metric)}{tail}, the city figure for {at}. "
                    + spread + cap
                    + _advice(q, v if q.metric == "aqi" else None, f"{city.name} as a whole"))
        return ("Right now: " + spread[0].lower() + spread[1:]
                + _advice(q, worst[col], name_of[worst.station_id]))
    when = "right now" if agg == "latest" else f"({q.aggregation}, {window})"
    if q.aggregation == "min":
        return (f"Cleanest {when}: {name_of[best.station_id]} at {_val(best.station_id, float(best[col]))}; "
                f"worst: {name_of[worst.station_id]} at {_val(worst.station_id, float(worst[col]))}.{miss}{ceiling}"
                + _advice(q, best[col], name_of[best.station_id]))
    return (f"Worst {when}: {name_of[worst.station_id]} at {_val(worst.station_id, float(worst[col]))}; "
            f"cleanest: {name_of[best.station_id]} at {_val(best.station_id, float(best[col]))}.{miss}{ceiling}"
            + _advice(q, worst[col], name_of[worst.station_id]))
