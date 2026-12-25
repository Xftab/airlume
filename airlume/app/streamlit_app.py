"""Airlume - Streamlit application.

Question -> language model fills the typed ViewIntent form (or the rule-based
stand-in when no key is configured) -> code validates and resolves it -> code
builds the query and the answer sentence -> deck.gl renders the view.

Data: the committed CSV archive (live hourly readings + the EPD daily history)
is the source of record; fake data is used only when nothing real exists yet.
"""

from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from airlume import __version__  # noqa: E402
from airlume.app.ui import TIME_WORDS, advice_parts, band_slug, split_answer  # noqa: E402
from airlume.aqi import PUNJAB_BANDS, aqi_estimate, band_for  # noqa: E402
from airlume.config import check_secrets, load_settings  # noqa: E402
from airlume.nl import router, stub_router  # noqa: E402
from airlume.nl.answer import answer, pick_extreme  # noqa: E402
from airlume.nl.resolve import ResolveError, resolve  # noqa: E402
from airlume.nl.schema import ViewIntent  # noqa: E402
from airlume.forecast import serve as fserve  # noqa: E402
from airlume.forecast.head_to_head import compare as fc_compare  # noqa: E402
from airlume.forecast.skill import SOURCE_LABELS, by_horizon, scorecard  # noqa: E402
from airlume.forecast.window import describe, lowest_window  # noqa: E402
from airlume.insights import alerts as alerts_mod  # noqa: E402
from airlume.spatial import field as spatial  # noqa: E402
from airlume.insights import accuracy as accuracy_mod  # noqa: E402
from airlume.insights import faq as faq_mod  # noqa: E402
from airlume.insights import portal_advisory as padv  # noqa: E402
from airlume.insights import station_table as stab  # noqa: E402
from airlume.insights import trend_grid as tgrid  # noqa: E402
from airlume.insights.graded_response import SOURCE_LINE as GRADED_SOURCE_LINE  # noqa: E402
from airlume.insights.graded_response import full_advisory, response_for_band  # noqa: E402
from airlume.insights.priority import score_all_stations  # noqa: E402
from airlume.insights.scenario import (  # noqa: E402
    LAHORE_ZONES,
    SmogGunAssumptions,
    calculate_coverage,
)
from airlume.pipeline import archive, quality  # noqa: E402
from airlume.pipeline.fake import fake_city_hourly, fake_readings  # noqa: E402
from airlume.pipeline.registry import Registry  # noqa: E402
from airlume.pipeline.store import Store  # noqa: E402
from airlume.viz import coverage as cov_mod  # noqa: E402
from airlume.viz import station_map as station_map_mod  # noqa: E402
from airlume.viz.forecast_chart import forecast_chart  # noqa: E402
from airlume.viz.gauge import gauge  # noqa: E402
from airlume.viz.trend_chart import heat_grid  # noqa: E402
from airlume.viz.views import deck_city_overview, deck_stations_3d  # noqa: E402

st.set_page_config(page_title="Airlume", page_icon="🌫️", layout="wide", initial_sidebar_state="collapsed")
# Clean light theme (white / navy / one blue accent). Colours are in .streamlit/config.toml;
# cards, the answer layout and the band colours are in one static stylesheet read from the
# repo. st.html sanitises it, ignores JavaScript, and nothing from a user or the model is
# ever placed in it.
st.html(Path(__file__).parent / "assets" / "airlume.css")

SETTINGS = load_settings()
PROBLEMS = check_secrets(SETTINGS)
if PROBLEMS:
    st.error("Configuration problems: " + "; ".join(PROBLEMS))
    st.stop()

KARACHI = timezone(timedelta(hours=5))


@st.cache_resource
def _registry() -> Registry:
    return Registry.load()


@st.cache_resource(ttl=3600)
def _store() -> tuple[Store, str]:
    """Returns (store, data_mode) where data_mode is 'live', 'archive' or 'fake'.

    The app builds an in-memory database from the CSV archive (the source of
    record), so it never locks the on-disk file the hourly collector writes to,
    and it rebuilds itself every hour to pick up new rows."""
    s = Store(":memory:")
    reg = _registry()
    s.upsert_readings(archive.load_all("readings"))
    s.upsert_city_hourly(archive.load_all("city_hourly"))
    s.upsert_epd_daily(archive.load_all("epd_daily"))
    s.upsert_forecasts(archive.load_all("forecasts"))
    real = s.real_counts()
    if real["readings"] > 0 or real["city_hourly"] > 0:
        s.delete_source("fake")
        return s, "live"
    if real["epd_daily"] > 0:
        s.delete_source("fake")
        return s, "archive"
    if SETTINGS.use_fake_data and s.counts()["readings"] == 0:
        r = fake_readings(reg)
        s.upsert_readings(r)
        s.upsert_city_hourly(fake_city_hourly(reg, r))
    return s, "fake"


reg = _registry()
store, DATA_MODE = _store()


# ---------------------------------------------------------------- data frames
def station_frame(city_id: str) -> pd.DataFrame:
    stations = reg.stations_in(city_id)
    base = pd.DataFrame([{"station_id": s.station_id, "name": s.name, "lat": s.lat, "lon": s.lon,
                          "confidence": s.confidence} for s in stations])
    latest = store.latest_station_values([s.station_id for s in stations])
    df = base.merge(latest, on="station_id", how="left")
    now = datetime.now(timezone.utc)
    df["stale"] = df["ts"].map(lambda t: pd.isna(t) or (now - t.to_pydatetime()).total_seconds() > 3 * 3600)
    df.loc[df["stale"], ["aqi", "pm25", "pm10"]] = None
    # Past the 500 ceiling the portal publishes 500 for everything, which on 2 Dec
    # 2026 made six Lahore stations identical when they were between about 506 and
    # 705. `aqi_est` is the top band continued from the concentrations and is an
    # estimate; `aqi_shown` is what the user should read, estimate where there is
    # one. `aqi` is left exactly as the portal published it.
    df["aqi_est"] = [aqi_estimate(a, b)[0] for a, b in zip(df["pm25"], df["pm10"])]
    # aqi_estimate returns NaN, not None, below the ceiling, and `e is not None` is True for
    # NaN - so every station under 500 lost its value and dropped out of the ranked bars,
    # the worst/cleanest cards and the spatial estimate. Found 4 Dec 2026.
    df["aqi_shown"] = [a if e is None or pd.isna(e) else e
                       for e, a in zip(df["aqi_est"], df["aqi"])]
    return df


def station_window_frame(city_id: str, start: datetime, end: datetime, metric: str, aggregation: str) -> pd.DataFrame:
    """Per-station aggregate over [start, end) for the compare / timeline views."""
    stations = reg.stations_in(city_id)
    base = pd.DataFrame([{"station_id": s_.station_id, "name": s_.name, "lat": s_.lat, "lon": s_.lon} for s_ in stations])
    agg = "mean" if aggregation == "latest" else aggregation
    df = store.aggregate([s_.station_id for s_ in stations], start, end, metric, agg)
    if df.empty:
        base["aqi"] = None; base["stale"] = True
        return base
    df = df.rename(columns={"value": "aqi"})[["station_id", "aqi"]]
    out = base.merge(df, on="station_id", how="left")
    out["stale"] = out["aqi"].isna()
    return out


def city_frame() -> pd.DataFrame:
    base = pd.DataFrame([{"city_id": c.city_id, "name": c.name, "lat": c.lat, "lon": c.lon} for c in reg.cities])
    latest = store.latest_city_values()
    latest = latest[latest["source"] != "open_meteo_cams"] if not latest.empty else latest  # modelled values never shown as measured
    return base.merge(latest, on="city_id", how="left")


# Light band colours (Satisfactory is 1.6:1 on white) keep a thin ink edge so the bar is
# still readable. The fill is the official band colour and is never changed.
BAR_EDGE = {"stroke": "#0F1B2D", "strokeWidth": 0.6, "cornerRadiusEnd": 4}


@st.cache_data(ttl=600, show_spinner="Estimating the rest of the city")
def city_surface(city_id: str, signature: tuple):
    """An estimated AQI for every 1 km cell of the city, for the map surface.

    `signature` is the current station readings; it is an argument only so the cache refreshes
    when they change. Cells with no station within range are not returned, so the painted area
    stops where the evidence does."""
    cells = reg.grid_cells(city_id)
    if cells is None or cells.empty:
        return pd.DataFrame()
    g = spatial.grid(station_frame(city_id), cells, value_col="aqi_shown")
    # the map layer reads a column called "aqi"; the estimate was built from aqi_shown
    return g.rename(columns={"aqi_shown": "aqi"}) if not g.empty else g


@st.cache_data(ttl=600, show_spinner="Estimating every neighbourhood")
def area_estimates(city_id: str, signature: tuple) -> pd.DataFrame:
    """Every named place in the city with an estimated AQI and the error on it."""
    places = reg.all_area_points(city_id)
    if not places:
        return pd.DataFrame()
    sf_ = station_frame(city_id)
    rows = []
    for nm, la, lo in places:
        e = spatial.estimate_at(sf_, la, lo, nm, value_col="aqi_shown")
        if e.refused or e.value is None:
            continue
        rows.append({"Place": nm, "AQI": e.value,
                     "Level": band_for(min(e.value, 500)).label,
                     "Give or take": round(e.mae) if e.mae else 0,
                     "Nearest station": e.nearest_name,
                     "km": round(e.nearest_km, 1) if e.nearest_km else 0.0,
                     "Measured here": bool(e.measured)})
    if not rows:          # nothing is reporting, so nothing can be estimated
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values("AQI", ascending=False).reset_index(drop=True)


@st.cache_data(ttl=1800, show_spinner="Fitting our forecast")
def own_forecast(city_id: str, hours: int = 24):
    """Our own next-24-hours forecast, fitted here on history only, with its measured error.

    Cached for 30 minutes: the fit is a few seconds and the archive updates hourly. Returns the
    observed series and the forecast with lower/upper where the error at that lead was measured."""
    lo, hi = store.archive_bounds()
    if lo is None:
        return pd.Series(dtype=float), pd.DataFrame(), "gbm", None, ""
    h = store.city_series(city_id, lo, hi + pd.Timedelta(hours=1), "aqi")
    # 18 Dec 2026: the portal's published figure only. Until today CAMS rows were mixed in
    # (see fserve.portal_city_series), so the line drawn was not the model that was scored.
    s = fserve.portal_city_series(h)
    # Lahore stations only: `readings` also holds the rest of the network (11 Dec 2026),
    # and wind_aux averages every row of an hour.
    aux = fserve.wind_aux(archive.load_lahore_readings())
    # 18 Dec 2026: the weather-input model when the weather forecast is complete for the next
    # 24 hours, with its 80% range; otherwise the 3 Dec model with its error band. Which one,
    # and why, is in the caption (airlume/forecast/serve.py writes it).
    banded, model, skill, caption = fserve.own_forecast_best(
        s, aux, fserve.exo_from_archive(archive.load_all), hours=hours)
    return s, banded, model, skill, caption


@st.cache_data(ttl=24 * 3600)
def skill_scored():
    """The offline scoring result, or None if scripts/score_forecasts.py has never been run."""
    return fserve.load_skill()


def ink_chart(chart, **kwargs):
    """st.altair_chart with navy axes and a quiet grid, so labels stay readable on white."""
    ink, soft = "#0F1B2D", "#475467"
    chart = (chart.configure_axis(labelColor=ink, titleColor=ink, gridColor="#E5EAF1",
                                  domainColor=soft, tickColor=soft)
                  .configure_legend(labelColor=ink, titleColor=ink)
                  .configure_view(strokeWidth=0))
    return st.altair_chart(chart, **kwargs)


def ranked_bar(df: pd.DataFrame, name_col: str, value_col: str = "aqi", height: int = 320) -> alt.Chart:
    """2D companion to the 3D view: exact comparison, sorted, official colours (W10)."""
    d = df.dropna(subset=[value_col]).copy()
    d["band"] = d[value_col].map(lambda v: band_for(int(v)).label)
    d["colour"] = d[value_col].map(lambda v: band_for(int(v)).colour)
    return (
        alt.Chart(d)
        .mark_bar(**BAR_EDGE)
        .encode(
            y=alt.Y(f"{name_col}:N", sort="-x", title=None),
            x=alt.X(f"{value_col}:Q", title="AQI", scale=alt.Scale(domain=[0, max(100, float(d[value_col].max()) * 1.05)])),
            color=alt.Color("colour:N", scale=None, legend=None),
            tooltip=[name_col, alt.Tooltip(f"{value_col}:Q", title="AQI"), "band"],
        )
        .properties(height=height)
    )


def md_escape(text: str) -> str:
    """Neutralise Markdown so user or model text renders literally (HTML is already escaped by Streamlit)."""
    return "".join("\\" + c if c in "\\`*_{}[]()#+-.!|<>" else c for c in str(text))


def map_key(name: str) -> str:
    """Element key for a deck, carrying the recentre counter.

    Streamlit keeps a deck's camera across reruns because the element keeps its
    identity, which is what lets you pan the map and then ask a question without
    losing your place. The cost is that `initial_view_state` is only honoured on
    the first mount, so once you have panned off Lahore nothing brings you back.
    Changing the key remounts the chart, which is the only way to send the view
    home again. The "Recentre map" button bumps the counter.
    """
    return f"{name}_{st.session_state.get('map_nonce', 0)}"


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.subheader("Settings")
    models = router.models_available()
    model = st.selectbox("Language model", models, index=0,
                         help="Falls back to the rule-based stand-in if the model call fails.")
    show_form = st.toggle("Show the form the model filled", value=False)
    show_wind = st.toggle(
        "Show wind", value=False,
        help="Wind measured at each station, from the EPA's own data. Context only: "
             "wind moves pollution around, but an arrow never explains a reading.")
    show_surface = st.toggle(
        "Estimate the whole city", value=True,
        help="Paints every square kilometre with an AQI worked out from the reporting "
             "stations. It is an estimate between monitors, not a measurement, and it stops "
             "where no station is near enough.")
    alert_on = st.toggle(
        "Alert me above a level", value=False,
        help="Shows a banner while this page is open when a station goes above your level. "
             "It cannot reach you when the page is closed: nothing is sent anywhere.")
    alert_level = st.number_input(
        "Alert level (AQI)", min_value=alerts_mod.MIN_THRESHOLD, max_value=alerts_mod.MAX_THRESHOLD,
        value=300, step=10, disabled=not alert_on,
        help=f"Re-arms once the reading falls {alerts_mod.HYSTERESIS} points back below the level, "
             "so a reading hovering on the line does not alert over and over.")
    map_3d = st.toggle(
        "3D columns", value=False,
        help="The default map is flat, with the AQI written on every station so it can be read "
             "at a glance. Turn this on for the 3D column view.")
    if st.button("Start over", help="Forget the previous questions; the next one is read on its own."):
        for k in ("previous_form", "thread", "last_question"):
            st.session_state.pop(k, None)
        st.rerun()
    if st.button("Recentre map", help="Snap the map back to Lahore. Your panning and zooming "
                                      "are kept until you press this, so a question never "
                                      "throws away the view you set up by hand."):
        st.session_state["map_nonce"] = st.session_state.get("map_nonce", 0) + 1
        st.rerun()
    st.divider()
    st.subheader("Status")
    rc = store.real_counts()
    st.caption({"live": "Live data", "archive": "History only (no live readings yet)", "fake": "FAKE DATA (demo)"}[DATA_MODE])
    st.write(f"hourly readings: {rc['readings']:,}\n\ncity-hours: {rc['city_hourly']:,}\n\ndaily history rows: {rc['epd_daily']:,}")
    st.write("Map tiles: " + ("CARTO" if SETTINGS.carto_api_key else "default"))

# ---------------------------------------------------------------- header
st.markdown(
    f"<div class='al-head'><span class='al-mark'></span><h1>Airlume</h1></div>"
    f"<p class='al-tag'>Air quality in Pakistan's monitored cities, as a 3D map you can talk to · v{__version__}</p>",
    unsafe_allow_html=True,
)
_MODE_BADGE = {"live": ":green-badge[Live data]", "archive": ":blue-badge[History only]", "fake": ":orange-badge[Demo data, not real readings]"}
st.markdown(_MODE_BADGE[DATA_MODE])

# ---------------------------------------------------------------- ask bar
EXAMPLES = (
    "Which Lahore station is worst right now?",
    "How is the air in Lahore today?",
    "Compare Lahore and Multan this week",
    "kal Lahore ki hawa kaisi hogi?",
)


def _use_example(text: str) -> None:
    st.session_state["ask"] = text


question = st.text_input("Ask about the air", key="ask", label_visibility="collapsed",
                         placeholder="Ask about the air in Lahore or any monitored city, in English or Roman Urdu")
if model != "stub":
    st.caption("Your question is sent to Groq, an outside language-model service, and is logged on this computer. "
               "Please do not type personal details.")
with st.container(key="chips"):
    for _col, _ex, _i in zip(st.columns(len(EXAMPLES)), EXAMPLES, range(len(EXAMPLES))):
        _col.button(_ex, key=f"ex{_i}", on_click=_use_example, args=(_ex,), width="stretch")

# ---------------------------------------------------------------- question
intent = None
result = None
if question:
    # Streamlit re-runs this script on every click. Route only when the question is new,
    # so toggling a switch never feeds a question back to the model as its own follow-up.
    if question != st.session_state.get("last_question"):
        prev = st.session_state.get("previous_form")
        # Per-session cap: 30 live model calls per rolling hour; beyond that the stub answers.
        calls = [t for t in st.session_state.get("call_times", []) if t > time.time() - 3600]
        over_cap = len(calls) >= 30
        if model != "stub" and not over_cap:
            calls.append(time.time())
        st.session_state["call_times"] = calls
        if over_cap and model != "stub":
            st.sidebar.caption("Question limit for this session reached (30 per hour); answering with the rule-based router.")
            model = "stub"
        if model == "stub":
            result = router.RouteResult(stub_router.route(question, prev), "stub", False, 0.0)
        else:
            result = router.route(question, model=model, previous=prev)
        intent = result.intent
        if intent.context_ref and st.session_state.get("previous_form"):
            # Follow-up: start from the previous form, overlay what the model changed.
            merged = {**st.session_state["previous_form"], **intent.model_dump(exclude_defaults=True)}
            merged["context_ref"] = False
            intent = intent.model_validate(merged)
        st.session_state["last_question"] = question
        st.session_state["last_result"] = result
        if intent.response_kind() == "answer":
            st.session_state["previous_form"] = intent.model_dump()
        st.session_state["last_intent"] = intent.model_dump()
    else:
        result = st.session_state.get("last_result")
        intent = ViewIntent.model_validate(st.session_state["last_intent"])

resolved = None
if intent is not None:
    if show_form:
        with st.sidebar:
            st.subheader("View-intent form")
            st.caption(f"model: {result.model}{' (cached)' if result.cached else ''} · {result.latency_s:.1f}s")
            st.json(intent.model_dump(), expanded=True)
    # A clarify wins over in_scope false (6 Nov 2026, prompt v5): asking is never harmful.
    if intent.response_kind() == "clarify":
        st.warning(md_escape(intent.clarify))
    elif intent.response_kind() == "refuse":
        st.info("I can only answer about air quality in Pakistan's monitored cities. "
                "Try, for example: \"Which Lahore station is worst right now?\" or "
                "\"What is the AQI forecast for Lahore?\"")
    else:
        try:
            # The question text goes in too (2 Dec 2026): when it names two areas of
            # one city the form can only carry one, and resolve() can say so.
            resolved = resolve(intent, reg,
                               question=st.session_state.get("last_question", ""))
        except ResolveError as e:
            st.warning(md_escape(str(e)))



def headline_slug(rq) -> str | None:
    """Band colour for the answer's edge, only when the number the answer leads with is
    unambiguous: a current AQI for one named station, or the worst or cleanest station.
    Everything else (a forecast, a window, a comparison) gets the neutral accent, so the
    edge never claims a band the sentence did not state."""
    if rq.metric != "aqi" or rq.time_label != "now" or rq.view != "stations_3d":
        return None
    if rq.city_id != "PB-LHE" or rq.compare_city_id:
        return None
    vals = station_frame(rq.city_id).dropna(subset=["aqi"])
    if vals.empty:
        return None
    if rq.station_id:
        row = vals[vals["station_id"] == rq.station_id]
        return band_slug(row["aqi"].iloc[0]) if len(row) else None
    if rq.aggregation == "max":
        return band_slug(vals["aqi"].max())
    if rq.aggregation == "min":
        return band_slug(vals["aqi"].min())
    return None


def answer_card(text: str, slug: str | None, kicker: str) -> None:
    """The answer as a headline, any detail, and a separate "what to do" box. The words are
    the code-written sentence, only grouped; user and model text is markdown-escaped."""
    head, detail, advice = split_answer(text)
    with st.container(key=f"band-{slug}-answer" if slug else "plain-answer"):
        st.caption(kicker)
        st.subheader(md_escape(head), anchor=False)
        if detail:
            st.markdown(md_escape(" ".join(detail)))
        label, body = advice_parts(advice)
        if body:
            with st.container(key="advice-box"):
                st.caption(label)
                st.markdown(md_escape(body))


if resolved is not None:
    text = answer(resolved, store, reg)
    when = TIME_WORDS.get(resolved.time_label)
    # A named place with no station of its own: estimate the air there from every reporting
    # station, weighted by distance, and say how wrong that is likely to be. Measured by
    # leave-one-station-out on the archive; see airlume/spatial/field.py. Display only -
    # an estimate is never stored, like the WAQI relay and the above-ceiling figure.
    _replaced_note = False
    _area = getattr(intent, "area", None) if intent is not None else None
    _pt = reg.area_point(_area, resolved.city_id) if _area else None
    if _pt is not None:
        _name, _plat, _plon = _pt
        _est = spatial.estimate_at(station_frame(resolved.city_id), _plat, _plon, _name,
                                   value_col="aqi_shown")
        if _est.refused:
            st.info(spatial.sentence(_est))
        else:
            _eband = band_for(min(_est.value, 500))
            _eslug = band_slug(min(_est.value, 500))
            with st.container(key=f"band-{_eslug}-estimate"):
                st.caption(f"ANSWER · {when.upper()} · ESTIMATED, NO STATION IN {_name.upper()}"
                           if when else f"ANSWER · ESTIMATED, NO STATION IN {_name.upper()}")
                st.subheader(md_escape(spatial.headline(_est, _eband.label,
                                                        when or "right now")), anchor=False)
                _c1, _c2 = st.columns([1, 2])
                _c1.metric(_name, f"~{_est.value}", _eband.label, delta_color="off")
                _c2.markdown(
                    f"Likely between **{_est.low} and {_est.high}** "
                    f"(give or take about {_est.mae:.0f} AQI points). "
                    f"Worked out from **{_est.n_stations} reporting stations**, the nearest "
                    f"**{_est.nearest_km:.1f} km** away ({_est.nearest_name}). "
                    f"No station measures {_name} itself.")
            with st.expander("How this estimate is worked out, and where it is weak"):
                st.markdown(spatial.method_note(_est.value))
            _replaced_note = True
    # When the place itself was answered above, the station reading is supporting detail,
    # so it is labelled as such instead of competing for the headline.
    _kicker = ("Nearest measured station" if _replaced_note
               else (f"Answer · {when}" if when else "Answer"))
    answer_card(text, headline_slug(resolved), _kicker)
    for n in resolved.notes:
        # The estimate card above already says there is no station here, with a number;
        # repeating the old nearest-station note would contradict it.
        if _replaced_note and "has no station of its own" in n:
            continue
        st.info(n)
    thread = st.session_state.setdefault("thread", [])
    if not thread or thread[-1][0] != question:
        thread.append((question, text))

_thread = st.session_state.get("thread", [])
_prior = _thread[:-1] if (resolved is not None and _thread) else _thread
if _prior:
    with st.expander(f"Earlier in this conversation ({len(_prior)})"):
        for q, a in reversed(_prior[-4:]):
            st.markdown(f"**You:** {md_escape(q)}")
            st.caption(md_escape(split_answer(a)[0]))

view = resolved.view if resolved else "stations_3d"
city_id = resolved.city_id if resolved else "PB-LHE"
cam = resolved.camera if resolved else "overview"
national = view == "city_overview" or (resolved is not None and (city_id != "PB-LHE" or resolved.compare_city_id))

# ---------------------------------------------------------------- main view
split = resolved is not None and resolved.view == "compare" and resolved.compare_start is not None and not resolved.compare_city_id and city_id == "PB-LHE"
timeline = resolved is not None and resolved.view == "timeline" and city_id == "PB-LHE"

if split:
    fmt = lambda d: d.astimezone(KARACHI).strftime("%d %b %H:%M")
    a = station_window_frame(city_id, resolved.start, resolved.end, resolved.metric, resolved.aggregation)
    b = station_window_frame(city_id, resolved.compare_start, resolved.compare_end, resolved.metric, resolved.aggregation)
    ca, cb = st.columns(2)
    with ca:
        st.markdown(f"**This window** · {fmt(resolved.start)} - {fmt(resolved.end)}")
        st.pydeck_chart(deck_stations_3d(a, "north"), width="stretch", height=380)
    with cb:
        st.markdown(f"**Compared with** · {fmt(resolved.compare_start)} - {fmt(resolved.compare_end)}")
        st.pydeck_chart(deck_stations_3d(b, "north"), width="stretch", height=380)
    delta = a[["name", "aqi"]].merge(b[["name", "aqi"]], on="name", suffixes=("_now", "_then")).dropna()
    if not delta.empty:
        delta["change"] = delta["aqi_now"] - delta["aqi_then"]
        delta["colour"] = delta["change"].map(lambda v: "#E0736A" if v > 0 else "#7FB069")
        ink_chart(
            alt.Chart(delta).mark_bar(**BAR_EDGE).encode(
                y=alt.Y("name:N", sort="x", title=None), x=alt.X("change:Q", title=f"change in {resolved.metric.upper()} (positive = worse now)"),
                color=alt.Color("colour:N", scale=None, legend=None),
                tooltip=["name", alt.Tooltip("aqi_now:Q", title="now", format=".0f"), alt.Tooltip("aqi_then:Q", title="then", format=".0f"), alt.Tooltip("change:Q", format="+.0f")],
            ).properties(height=260), width="stretch")
    else:
        st.caption("Not enough hourly data in one of the two windows yet; the archive grows every hour.")

elif timeline:
    ids = [resolved.station_id] if resolved.station_id else [s_.station_id for s_ in reg.stations_in("PB-LHE")]
    ser = store.station_series(ids, resolved.start, resolved.end, resolved.metric)
    if ser.empty:
        st.caption("No hourly readings in that window yet.")
    else:
        names = {s_.station_id: s_.name for s_ in reg.stations_in("PB-LHE")}
        ser["station"] = ser["station_id"].map(names)
        ser["ts"] = pd.to_datetime(ser["ts"], utc=True).dt.tz_convert(KARACHI)
        ink_chart(alt.Chart(ser).mark_line(point=len(ids) == 1).encode(
            x=alt.X("ts:T", title=None), y=alt.Y("value:Q", title=resolved.metric.upper()), color=alt.Color("station:N", title=None),
            tooltip=["station", alt.Tooltip("ts:T", format="%d %b %H:%M"), alt.Tooltip("value:Q", format=".0f")]).properties(height=360), width="stretch")
        best = ser.groupby(ser["ts"].dt.hour)["value"].mean()
        st.caption(f"Cleanest hour of day in this window: {int(best.idxmin()):02d}:00 (mean {best.min():.0f}); worst: {int(best.idxmax()):02d}:00 (mean {best.max():.0f}).")

if not (split or timeline or national):
    sf_main = station_frame(city_id)
    _shown = sf_main.dropna(subset=["aqi"])
    # When nothing is reporting the worst/cleanest cards have nothing to say, so the row
    # collapses to one card instead of leaving two empty columns (seen 4 Dec 2026).
    _t1, _t2, _t3 = st.columns(3) if not _shown.empty else (None, None, st.columns([1, 2])[0])
    if not _shown.empty:
        for _col, _role, _title, _row in (
            # Rank on what the user reads, and break a remaining tie by name so the
            # card and the answer sentence never name different stations (2 Dec 2026).
            (_t1, "worst", "Worst right now", pick_extreme(_shown, "aqi_shown", _shown["name"], worst=True)),
            (_t2, "best", "Cleanest right now", pick_extreme(_shown, "aqi_shown", _shown["name"], worst=False)),
        ):
            _v = int(_row["aqi_shown"])
            _est = _row["aqi_est"] is not None and not pd.isna(_row["aqi_est"])
            _note = f"{band_for(_v).label} · estimated, past 500" if _est else band_for(_v).label
            with _col, st.container(key=f"band-{band_slug(min(_v, 500))}-{_role}"):
                st.metric(f"{_title} · {_row['name']}", f"~{_v}" if _est else f"{_v}",
                          _note, delta_color="off")
    if alert_on and not _shown.empty:
        _ar = pick_extreme(_shown, "aqi_shown", _shown["name"], worst=True)
        _av = float(_ar["aqi_shown"])
        _state = st.session_state.get("alert_state", alerts_mod.AlertState())
        _state, _fire = alerts_mod.step(_state, _av, int(alert_level))
        st.session_state["alert_state"] = _state
        if _fire or _av >= int(alert_level):
            _when = (f"{pd.to_datetime(sf_main['ts'].max()).tz_convert(KARACHI):%H:%M} PKT"
                     if sf_main["ts"].notna().any() else "the latest reading")
            st.warning(alerts_mod.alert_text(str(_ar["name"]), _av,
                                             band_for(int(min(_av, 500))).label,
                                             int(alert_level), _when))
    with _t3, st.container(key="plain-reporting"):
        _stamp = (f"Updated {pd.to_datetime(sf_main['ts'].max()).tz_convert(KARACHI):%H:%M} PKT"
                  if sf_main["ts"].notna().any() else "No readings yet")
        st.metric("Stations reporting", f"{len(_shown)} of {len(sf_main)}", _stamp, delta_color="off")

left, right = st.columns([3, 1.4])

with left:
    if split or timeline:
        pass
    elif national:
        cf = city_frame()
        st.pydeck_chart(deck_city_overview(cf), width="stretch", height=560, key=map_key("city"))
    else:
        sf = station_frame(city_id)
        target = None
        if resolved and resolved.station_id:
            s_ = reg.station(resolved.station_id)
            target = (s_.lat, s_.lon)
        # An empty map is ambiguous: it looks the same whether the air is clean,
        # the collector stopped, or the app is holding a stale cache. Say which.
        if int(sf["aqi"].notna().sum()) == 0:
            if sf["ts"].notna().any():
                newest = pd.to_datetime(sf["ts"].max())
                age_h = (datetime.now(timezone.utc) - newest.to_pydatetime()).total_seconds() / 3600
                st.warning(
                    f"No columns are drawn because every station's newest stored reading is "
                    f"{age_h:.0f} hours old (last round {newest.tz_convert(KARACHI):%d %b %H:%M} "
                    "PKT), past the 3-hour freshness cut-off. A stale value is never drawn as "
                    "though it were live. The columns and the ranked bars return on the next "
                    "successful collection round; the app rebuilds its database hourly, so a "
                    "round collected in the last few minutes may need a restart to appear.")
            else:
                st.warning("No columns are drawn because no station readings are stored yet.")
        if map_3d:
            st.pydeck_chart(deck_stations_3d(sf, cam, target, wind=show_wind), width="stretch",
                            height=560, key=map_key("stations"))
        else:
            _frame = station_map_mod.prepare(sf.assign(city="Lahore"), datetime.now(timezone.utc),
                                             selected=resolved.station_id if resolved else None)
            if _frame.empty:
                st.warning("No station has coordinates to draw yet.")
            else:
                _sig = tuple(sorted(
                    (str(r_), float(v_)) for r_, v_ in zip(sf["station_id"], sf["aqi_shown"].fillna(-1))))
                _cells = city_surface(city_id, _sig) if show_surface else None
                st.pydeck_chart(
                    station_map_mod.deck_with_surface(
                        _frame, _cells, wind=show_wind, center=target,
                        zoom=12.2 if target else None),
                    width="stretch", height=560, key=map_key("stations2d"))
                st.altair_chart(station_map_mod.legend_chart(), width="stretch")
                if _cells is not None and not _cells.empty:
                    st.caption(
                        f"The shaded squares are an estimate for each square kilometre, worked "
                        f"out from the {int(sf['aqi_shown'].notna().sum())} reporting stations - "
                        "an interpolation between monitors, not a measurement. Squares stop "
                        "where no station is within 15 km rather than fading into country "
                        "nobody measures. The bright circles are the measured stations.")
        if sf["ts"].notna().any():
            latest_ts = pd.to_datetime(sf["ts"].max()).tz_convert(KARACHI)
            st.caption(f"Data as of {latest_ts:%d %b %Y, %H:%M} PKT · Source: Environmental Protection Agency, Punjab · station coordinates as published by the EPA")
        if show_wind:
            n_wind = int(sf["wind_speed"].notna().sum()) if "wind_speed" in sf.columns else 0
            if n_wind:
                st.caption(
                    f"Arrows show the direction the wind is blowing, measured at {n_wind} "
                    "station(s); length is proportional to speed. Wind is shown as context "
                    "and is **correlation, never cause** — it moves pollution around, but "
                    "nothing here attributes a reading to it.")
            else:
                st.caption("No wind readings stored yet. The EPA's per-station wind arrives with each hourly round from 15 October.")

with right:
    if split or timeline:
        pass
    elif national:
        cf = city_frame().dropna(subset=["aqi"])
        st.markdown("**Cities, ranked**")
        if cf.empty:
            st.caption("No city-level data yet. Run a collection round.")
        else:
            ink_chart(ranked_bar(cf.head(20), "name", height=520), width="stretch")
    else:
        sf = station_frame("PB-LHE")
        reporting = int(sf["aqi"].notna().sum())
        # The dial the portal leads with, with one difference: our band segments are as wide
        # as the bands really are. The portal draws seven equal slices, which makes the top
        # bands look like a third of the scale when 300-500 is two fifths of it.
        _gv = float(sf["aqi_shown"].max()) if reporting else None
        _gest = bool(reporting and sf["aqi_est"].notna().any()
                     and sf["aqi_shown"].idxmax() in sf.index[sf["aqi_est"].notna()])
        st.markdown(f"**Worst station in {reg.city(city_id).name} now**")
        ink_chart(gauge(_gv, estimated=_gest, width=330, height=210), width="stretch")
        st.markdown("**Stations, worst to best**")
        if reporting:
            ink_chart(ranked_bar(sf, "name", value_col="aqi_shown", height=330), width="stretch")
            if sf["aqi_est"].notna().any():
                st.caption(
                    f"{int(sf['aqi_est'].notna().sum())} station(s) are past the 500 ceiling the "
                    "portal stops at. Those bars are estimated by continuing the top published "
                    "band from the measured concentration; they are not published readings.")
        stale = sf[sf["stale"]]["name"].tolist()
        if stale:
            st.caption("No recent data: " + ", ".join(stale))
        _cf = city_frame().dropna(subset=["aqi"])
        if not _cf.empty:
            st.markdown("**Cities, worst to best**")
            ink_chart(ranked_bar(_cf.head(10), "name", height=240), width="stretch")
            st.caption(
                f"The ten worst of {len(_cf)} cities reporting now. The portal ranks cities the "
                "same way; a city here is the mean of its own reporting stations, and a city "
                "with nothing reporting is left out rather than carried forward.")

# ---------------------------------------------------------------- town-wise table
# The portal publishes a town-wise page. Ours adds what theirs leaves out: a station that is
# not reporting is listed with no value rather than dropped, and a reading at the 500 ceiling
# is marked, because at the ceiling the order between stations is not known.
_city_name = reg.city(city_id).name
_fsf = station_frame(city_id)
_expected = pd.DataFrame([{"station_id": s_.station_id, "name": s_.name}
                          for s_ in reg.stations_in(city_id)])
_tt = stab.town_table(_fsf.assign(city=_city_name), _city_name,
                      datetime.now(timezone.utc), expected=_expected)
with st.expander(f"Every station in {_city_name}, worst first", expanded=False):
    if _tt.empty:
        st.caption("No stations are registered for this city yet.")
    else:
        _n_rep, _n_all = stab.reporting_count(_fsf.assign(city=_city_name), _city_name,
                                              datetime.now(timezone.utc), expected_n=len(_expected))
        _show = _tt.rename(columns={
            "rank": "#", "station": "Station", "aqi": "AQI", "level": "Level", "pm25": "PM2.5",
            "pm10": "PM10", "co": "CO", "so2": "SO2", "no2": "NO2", "o3": "O3",
            "updated": "Updated", "status": "Status"})
        st.dataframe(_show.drop(columns=["at_ceiling"]), width="stretch", hide_index=True,
                     column_config={
                         "#": st.column_config.NumberColumn(width="small"),
                         "AQI": st.column_config.NumberColumn(format="%d"),
                         "PM2.5": st.column_config.NumberColumn(format="%.1f", help="micrograms per cubic metre"),
                         "PM10": st.column_config.NumberColumn(format="%.1f", help="micrograms per cubic metre"),
                         "CO": st.column_config.NumberColumn(format="%.2f", help="milligrams per cubic metre"),
                         "SO2": st.column_config.NumberColumn(format="%.1f", help="micrograms per cubic metre"),
                         "NO2": st.column_config.NumberColumn(format="%.1f", help="micrograms per cubic metre"),
                         "O3": st.column_config.NumberColumn(format="%.1f", help="micrograms per cubic metre")})
        _n_ceil = int(_tt["at_ceiling"].sum())
        _msg = (f"{_n_rep} of {_n_all} stations reporting. A station that is not reporting keeps its "
                "row with no values, instead of disappearing from the table.")
        if _n_ceil > 1:
            _msg += (f" {_n_ceil} stations are at the published 500 ceiling, so the order among "
                     "those follows our estimate, not the published number.")
        st.caption(_msg)

# ---------------------------------------------------------------- every named place
# The portal can only tell you about its 11 Lahore stations. This estimates the air at every
# named place in the city from those stations and says how wrong each one is likely to be.
_sig_area = tuple(sorted((str(r_), float(v_)) for r_, v_ in
                         zip(_fsf["station_id"], _fsf["aqi_shown"].fillna(-1))))
_areas = area_estimates(city_id, _sig_area)
with st.expander(f"Air at any place in {_city_name}, estimated", expanded=False):
    if _areas.empty:
        st.caption("No station is reporting, so nothing can be estimated right now.")
    else:
        _q = st.text_input("Find a place", placeholder="Johar Town, Model Town, Bahria Town...",
                           key="area_search")
        _show_a = _areas[_areas["Place"].str.contains(_q, case=False, na=False)] if _q else _areas
        st.caption(f"{len(_show_a)} of {len(_areas)} places. Worst first.")
        st.dataframe(_show_a, width="stretch", hide_index=True, height=420,
                     column_config={
                         "AQI": st.column_config.NumberColumn(format="%d"),
                         "Give or take": st.column_config.NumberColumn(
                             format="±%d", help="The measured error of this estimate at this level"),
                         "km": st.column_config.NumberColumn(
                             format="%.1f km", help="Distance to the nearest reporting station")})
        st.caption(
            "Every figure here is an estimate between the reporting stations, not a "
            "measurement, except the rows marked measured, where a station sits on the place. "
            "The error column is what the method got wrong on held-out stations at that level.")

with st.expander("Common questions, answered from the stored readings"):
    _fwhen = (f"{pd.to_datetime(_fsf['ts'].max()).tz_convert(KARACHI):%d %b %Y, %H:%M} PKT"
              if _fsf["ts"].notna().any() else "no reading yet")
    for _q, _ans in faq_mod.faq_items(_city_name, _tt, _fwhen):
        st.markdown(f"**{_q}**")
        st.markdown(_ans)
    st.caption(
        "Every answer here is written by code from the numbers in the archive, never by the "
        "language model (design rule 2), so it cannot invent a figure.")

# ---------------------------------------------------------------- priority and response
st.divider()
st.subheader("Priority and response")
st.caption(
    "Which stations deserve attention first, what the current band means for the people "
    "living around it, and the arithmetic behind one commonly proposed intervention. Every "
    "number and every sentence below is computed by code from the stored readings; none of "
    "it is written by the language model (design rule 2).")

SEVERITY_COLOUR = {
    "Critical": "#8B3A62", "High": "#E0736A", "Elevated": "#E8A33D",
    "Moderate": "#C7D66D", "Low": "#7FB069", "Unknown": "#8A8272",
}

tab_pri, tab_resp, tab_adv, tab_scn = st.tabs(
    ["Station priority", "Health response", "Official advisory (Punjab EPA)", "Scenario calculator"])

with tab_pri:
    PRI_WINDOWS = {"Last 24 hours": 1, "Last 7 days": 7, "Last 30 days": 30}
    pri_span = st.radio("Window", list(PRI_WINDOWS), index=1, horizontal=True, key="pri_span")
    pri_end = datetime.now(timezone.utc)
    pri_start = pri_end - timedelta(days=PRI_WINDOWS[pri_span])
    all_scores = score_all_stations(store, reg, "PB-LHE", pri_start, pri_end)
    scored = [p for p in all_scores if p.total_hours_present > 0]
    if not scored:
        st.caption(
            f"No hourly readings stored for the {pri_span.lower()}, so no station can be "
            "scored. The archive grows by one round an hour.")
    else:
        st.success(scored[0].sentence())
        rows = pd.DataFrame([{
            "station": p.entity_name,
            "score": p.score,
            "severity": p.severity_label,
            "streak_h": p.longest_bad_run_hours,
            "trend_per_day": None if p.trend_aqi_per_day is None else round(p.trend_aqi_per_day, 1),
            "hours": p.total_hours_present,
            "confidence": p.data_confidence,
            "colour": SEVERITY_COLOUR.get(p.severity_label, "#8A8272"),
        } for p in scored])
        pc1, pc2 = st.columns([1.6, 1])
        with pc1:
            ink_chart(
                alt.Chart(rows).mark_bar(**BAR_EDGE).encode(
                    y=alt.Y("station:N", sort="-x", title=None),
                    x=alt.X("score:Q", title="priority score", scale=alt.Scale(domain=[0, 100])),
                    color=alt.Color("colour:N", scale=None, legend=None),
                    tooltip=[
                        alt.Tooltip("station:N"),
                        alt.Tooltip("score:Q", title="score", format=".0f"),
                        alt.Tooltip("severity:N"),
                        alt.Tooltip("streak_h:Q", title="worst streak (h)"),
                        alt.Tooltip("trend_per_day:Q", title="trend (AQI/day)", format="+.1f"),
                    ],
                ).properties(height=max(220, 28 * len(rows))), width="stretch")
        with pc2:
            show = rows.drop(columns=["colour"]).rename(columns={
                "streak_h": "worst streak (h)", "trend_per_day": "trend (AQI/day)",
                "hours": "hours present", "confidence": "data confidence"})
            show["data confidence"] = (show["data confidence"] * 100).round(0).astype(int).astype(str) + "%"
            st.dataframe(show, hide_index=True, width="stretch")
        provisional = [p.entity_name for p in scored if p.data_confidence < 0.5]
        if provisional:
            st.warning(
                "Scored on fewer than half the expected hours, so these are provisional: "
                + ", ".join(provisional))
        silent = [p.entity_name for p in all_scores if p.total_hours_present == 0]
        if silent:
            st.caption("No readings at all in this window: " + ", ".join(silent))
        st.caption(
            "Score 0-100 = 50% band severity (share of hours, weighted by how bad each band is) "
            "+ 30% persistence (longest unbroken run at AQI 151 or above; 48 h scores full marks) "
            "+ 20% trend (slope of AQI across the window; +20 a day scores full marks). "
            "Labels: Critical 70+, High 50-69, Elevated 30-49, Moderate 15-29, Low below 15. "
            "**A ranking of the hours actually measured, not a verdict on any neighbourhood** - "
            "a station that reported little scores low because it has less evidence against it, "
            "which is why the data-confidence column sits beside the score.")

with tab_resp:
    resp_frame = station_frame("PB-LHE").dropna(subset=["aqi"])
    if resp_frame.empty:
        st.caption("No station is reporting a current AQI, so no advisory can be shown.")
    else:
        picked = pd.DataFrame()
        if resolved is not None and resolved.station_id:
            picked = resp_frame[resp_frame["station_id"] == resolved.station_id]
        if picked.empty:
            # 25 Dec 2026: rank on the shown value, as the answer card does. Ranking on the
            # published value made two stations capped at 500 tie, and this tab could then
            # name a different worst station from the rest of the page.
            picked = resp_frame.nlargest(1, "aqi_shown")
            pick_note = "Showing the worst-reporting station in Lahore right now."
        else:
            pick_note = "Showing the station your question resolved to."
        cur_aqi = int(picked["aqi"].iloc[0])
        cur_name = str(picked["name"].iloc[0])
        adv = full_advisory(cur_aqi, cur_name)
        st.caption(pick_note)
        rc1, rc2 = st.columns([1, 2.4])
        with rc1:
            # No raw HTML here: the band colour is carried by the map and the
            # ranked bars, and plan 5.2 keeps unsafe_allow_html out of the app.
            st.metric(cur_name, f"AQI {cur_aqi}", adv["band"], delta_color="off")
        with rc2:
            st.markdown(f"**Health advisory.** {adv['health_advisory']}")
            st.markdown(f"**Sensitive groups.** {adv['vulnerable_groups']}")
            st.markdown(f"**Outdoor activity.** {adv['outdoor_activity']}")
            st.markdown(f"**Schools.** {adv['school_guidance']}")
            st.markdown(f"**Government action.** {adv['government_action']}")
        with st.expander("The whole graded-response table (all seven bands)"):
            table = pd.DataFrame([{
                "band": b.label,
                "AQI": f"{b.lo}-{b.hi}",
                "health advisory": r.health_advisory,
                "sensitive groups": r.vulnerable_groups,
                "outdoor activity": r.outdoor_activity,
                "schools": r.school_guidance,
                "government action": r.government_action,
            } for b in PUNJAB_BANDS if (r := response_for_band(b.label)) is not None])
            st.dataframe(table, hide_index=True, width="stretch")
        st.caption(GRADED_SOURCE_LINE)

with tab_adv:
    st.markdown(
        "The Punjab government publishes a health advisory for each AQI band. This is that "
        "advisory, adapted, next to what the air is doing right now. It is not medical advice.")
    _sf_adv = station_frame(city_id).dropna(subset=["aqi"])
    if not _sf_adv.empty:
        _worst = pick_extreme(_sf_adv, "aqi_shown", _sf_adv["name"], worst=True)
        _wv = int(_worst["aqi_shown"])
        st.markdown(f"**{padv.advisory_sentence(_wv, place=reg.city(city_id).name)}**")
        _a = padv.advisory_for_aqi(_wv)
        if _a is not None:
            _ac1, _ac2 = st.columns(2)
            _ac1.markdown("**Everyone**\n\n"
                          + "\n".join(f"- {_l}" for _l in _a.general_public))
            _ac2.markdown("**People more at risk**\n\n"
                          + "\n".join(f"- {_l}" for _l in _a.vulnerable_groups))
            if _a.mask_advised:
                st.markdown(f"**Masks** - {padv.MASK_NOTE}" if _a.n95_advised else "**Masks** - "
                            + _a.mask_note)
    else:
        st.caption("No station is reporting, so no band is shown. The advisory table is below.")
    # st.table wraps; st.dataframe would cut each sentence off mid-word (seen on screen 4 Dec).
    st.table(pd.DataFrame(
        [{"Band": _x.band_label, "AQI": _x.aqi_range,
          "Everyone": " ".join(_x.general_public),
          "People more at risk": " ".join(_x.vulnerable_groups)} for _x in padv.all_advisories()]
    ).set_index("Band"))
    st.caption(padv.SOURCE_LINE)

with tab_scn:
    st.caption(
        "How many anti-smog guns it would take to cover an area, under assumptions you set. "
        "**This is arithmetic about coverage, not a prediction that the air would improve.** "
        "An analysis for Delhi found limited evidence that anti-smog guns work "
        "([CEEW, 18 Nov 2025](https://www.ceew.in/node/4774)). Airlume does not model the effect and does not claim one.")
    zone_names = list(LAHORE_ZONES)
    sc1, sc2 = st.columns(2)
    with sc1:
        zone = st.selectbox("Area", zone_names + ["Custom area"],
                            index=zone_names.index("Gulberg"), key="scn_zone")
    with sc2:
        if zone == "Custom area":
            area_sqkm = st.number_input("Area (sq km)", min_value=0.1, max_value=5000.0,
                                        value=10.0, step=0.5, key="scn_area")
            area_label = "the selected area"
        else:
            area_sqkm = LAHORE_ZONES[zone]
            area_label = zone
            st.metric("Area", f"{area_sqkm:,.1f} sq km")
    with st.expander("Assumptions - change these; the defaults are placeholders"):
        a1, a2, a3 = st.columns(3)
        radius = a1.number_input("Spray radius (m)", 5.0, 500.0, 50.0, 5.0, key="scn_radius")
        overlap = a2.slider("Usable area after overlap", 0.1, 1.0, 0.7, 0.05, key="scn_overlap")
        cost = a3.number_input("Cost per unit (PKR)", 0.0, 1e9, 2_500_000.0, 100_000.0, key="scn_cost")
        a4, a5 = st.columns(2)
        water = a4.number_input("Water (litres per hour per unit)", 0.0, 10_000.0, 100.0, 10.0, key="scn_water")
        op_hours = a5.number_input("Operating hours per day", 0.0, 24.0, 8.0, 1.0, key="scn_hours")
    assumptions = SmogGunAssumptions(
        spray_radius_m=radius, overlap_factor=overlap, cost_per_unit_pkr=cost,
        water_litres_per_hour=water, operating_hours_per_day=op_hours)
    scn = calculate_coverage(area_label, float(area_sqkm), assumptions)
    m1, m2, m3 = st.columns(3)
    m1.metric("Units needed", f"{scn.guns_needed:,}")
    m2.metric("Estimated cost", f"PKR {scn.total_cost_pkr / 1e6:,.0f} M")
    m3.metric("Water per day", f"{scn.daily_water_litres / 1000:,.0f} m3")
    st.info(scn.sentence())
    st.caption(
        f"Each unit is taken to cover pi x {radius:.0f} m squared x {overlap:.0%} usable = "
        f"{assumptions.effective_area_per_gun_sqm:,.0f} sq m, and the area is divided by that. "
        "Cost is a placeholder from Lahore WASA procurement 2023; radius and water use are "
        "manufacturer figures; zone areas are approximate, from Lahore Development Authority "
        "zoning. Change any assumption above and the arithmetic follows it. "
        "**No effectiveness is modelled or implied.**")

# ---------------------------------------------------------------- history
st.divider()
st.subheader("History")
tab_fc, tab_trend, tab_daily, tab_replay, tab_hourly, tab_cov, tab_dq, tab_acc = st.tabs(["Next 24 hours", "Last 7 days by hour", "Daily bulletins (EPD, 2022-2025)", "Replay a day", "Hourly readings (our collection)", "Where the city is blind", "Data quality", "How accurate is this?"])

with tab_fc:
    fc = store.latest_forecast("PB-LHE")
    if fc.empty:
        st.caption("No forecast captured yet. Each collection round stores EPA Punjab's 24-hour forecast and the CAMS model forecast.")
    else:
        fc["target_ts"] = pd.to_datetime(fc["target_ts"], utc=True).dt.tz_convert(KARACHI)
        fc["source"] = fc["source"].map({"punjab_epa_forecast": "EPA Punjab forecast", "open_meteo_cams_forecast": "CAMS model (Open-Meteo)"}).fillna(fc["source"])
        issued = pd.to_datetime(fc["issued_at"].iloc[0], utc=True).tz_convert(KARACHI)
        st.caption(f"Issued {issued:%d %b %H:%M} PKT. The line marked Forecast is Airlume's own. The other forecasts are relayed from EPA Punjab and CAMS, and each is named.")
        # Our own forecast beside the relayed ones (3 Dec 2026). The band is this model's
        # measured error, the sentence is written by airlume/forecast/serve.py from the scored
        # numbers, and nothing is claimed at a lead time where the interval includes zero.
        hist, mine, mine_model, mine_skill, mine_caption = own_forecast("PB-LHE")
        others = {}
        for src, lab in (("EPA Punjab forecast", "Punjab portal"), ("CAMS model (Open-Meteo)", "CAMS model")):
            d = fc[fc["source"] == src]
            if not d.empty:
                others[lab] = pd.DataFrame({"t": d["target_ts"].to_numpy(), "aqi": d["forecast"].to_numpy()})
        if hist.empty:
            st.caption("No observed history yet, so no forecast of ours is drawn.")
        else:
            tail = hist[hist.index >= hist.index.max() - pd.Timedelta(hours=48)]
            observed = pd.DataFrame({"t": tail.index, "aqi": tail.to_numpy()})
            ink_chart(forecast_chart(observed, mine if not mine.empty else None,
                                     others=others, height=320), width="stretch")
            st.markdown(fserve.headline(mine_skill, mine_model))
            st.caption(mine_caption
                       + " The thin grey lines are other people's forecasts, relayed unchanged.")
            if mine.empty:
                st.caption("Our own forecast is not drawn: the archive does not yet hold the "
                           "21 days of history the model was scored with.")

        # Plan 4.6: the lowest predicted two-hour window, with the source's own error
        # beside it. A prediction, never advice about going outside.
        raw_fc = archive.load_all("forecasts")
        if not raw_fc.empty:
            sc = scorecard(store.forecast_errors_with_baselines("PB-LHE"))
            st.markdown("**Lowest predicted window**")
            cols = st.columns(2)
            for col, src in zip(cols, ("punjab_epa_forecast", "open_meteo_cams_forecast")):
                label = SOURCE_LABELS.get(src, src)
                w = lowest_window(raw_fc[raw_fc["source"] == src], hours=2)
                mae = None
                if not sc.empty and label in sc.index and pd.notna(sc.loc[label, "mae"]):
                    mae = float(sc.loc[label, "mae"])
                with col:
                    st.caption(describe(w, mae=mae, source_label=label))
            st.caption("The two consecutive forecast hours with the lowest mean predicted AQI, "
                       "from each source's most recent issue, counting only hours still ahead. "
                       "City-level: neither source forecasts individual stations, so no "
                       "neighbourhood is named.")
        err = store.forecast_errors_with_baselines("PB-LHE")
        if not err.empty:
            sc = scorecard(err)
            show = sc.rename(columns={"n": "hours scored", "mae": "mean abs error", "bias": "bias",
                                      "mae_same_hour_yesterday": "same-hour-yesterday error",
                                      "skill_vs_same_hour_yesterday": "skill vs yesterday",
                                      "mae_last_value": "last-value error", "skill_vs_last_value": "skill vs last value"})
            cols = [c for c in ["hours scored", "mean abs error", "bias", "same-hour-yesterday error", "skill vs yesterday", "last-value error", "skill vs last value"] if c in show.columns]
            st.markdown("**Forecast scorecard** - error in AQI points against what the stations later recorded, "
                        "next to the two no-skill baselines on the same hours. Skill = 1 - forecast error / baseline error: "
                        "above 0 the forecast adds information; at or below 0 you could have guessed as well from yesterday.")
            st.dataframe(show[cols].round(2).astype(object).where(show[cols].notna(), "not yet"), width="stretch")
            with st.expander("Which of the two relayed forecasts is actually better?"):
                _h2h = fc_compare(err)
                if _h2h.empty:
                    st.caption("Not enough hours forecast by both sources yet to compare them fairly.")
                else:
                    st.dataframe(_h2h.round(2), width="stretch", hide_index=True)
                    st.caption(
                        "Paired on the hours both sources forecast, so neither is helped by an "
                        "easier set of hours. The interval is a bootstrap over whole days; where "
                        "it crosses zero the two are not distinguishable on this much data, "
                        "whatever the point estimate says.")
            hz = by_horizon(err)
            if not hz.empty and hz["horizon_h"].nunique() >= 3:
                long = hz.melt(id_vars=["source", "horizon_h"], value_vars=["abs_forecast", "abs_persist"], var_name="series", value_name="mae")
                long["series"] = long["series"].map({"abs_forecast": "forecast", "abs_persist": "same hour yesterday"})
                chart = alt.Chart(long).mark_line(point=True).encode(
                    x=alt.X("horizon_h:Q", title="hours ahead"), y=alt.Y("mae:Q", title="mean abs error (AQI)"),
                    color=alt.Color("series:N", title=None), strokeDash=alt.StrokeDash("source:N", title=None),
                    tooltip=["source", "series", "horizon_h", alt.Tooltip("mae:Q", format=".1f")])
                ink_chart(chart.properties(height=220), width="stretch")
            st.caption("Baselines: 'same hour yesterday' repeats the city's AQI 24 h before the target hour; 'last value' repeats the AQI at the time the forecast was issued. A forecast that cannot beat these has no skill (plan 4.1).")

with tab_trend:
    # The portal publishes a 7 x 24 grid of the past week. Ours marks an hour with no reading
    # as an empty dashed cell instead of leaving a gap that reads as clean air, and it says
    # how much of the week was actually captured.
    _now = datetime.now(timezone.utc)
    _hist = store.city_series(city_id, _now - timedelta(days=8), _now + timedelta(hours=1), "aqi")
    # 18 Dec 2026: the portal's figure only. The grid averaged the portal and the CAMS model in
    # every hour that had both (143 of 151 Lahore cells on 18 Dec, median 41 points off).
    _hist = _hist[_hist["source"] == fserve.PORTAL_SOURCE] if not _hist.empty else _hist
    _grid = tgrid.build_grid(_hist, _now, days=7)
    if _grid.empty:
        st.caption("No hourly readings for the last seven days yet.")
    else:
        _s = tgrid.summarise(_grid)
        _c1, _c2, _c3, _c4 = st.columns(4)
        # Never call a stale reading "now": the project rule is that a value which is not
        # current is labelled with its own time (seen on screen, 4 Dec 2026).
        if _s.current is None:
            _c1.metric("Latest stored", "-")
        else:
            _age_h = (pd.Timestamp(_now).tz_convert(KARACHI) - _s.current.at).total_seconds() / 3600
            _fresh = _age_h <= 3
            _c1.metric("Now" if _fresh else "Latest stored",
                       f"{_s.current.value:.0f}",
                       band_for(int(min(_s.current.value, 500))).label if _fresh
                       else f"{band_for(int(min(_s.current.value, 500))).label} · {_s.current.at:%d %b %H:%M} PKT",
                       delta_color="off")
        _c2.metric("Worst hour this week", "-" if _s.maximum is None else f"{_s.maximum.value:.0f}",
                   "" if _s.maximum is None else _s.maximum.label(), delta_color="off")
        _c3.metric("Cleanest hour this week", "-" if _s.minimum is None else f"{_s.minimum.value:.0f}",
                   "" if _s.minimum is None else _s.minimum.label(), delta_color="off")
        _c4.metric("Hours captured", f"{_s.cells_with_data} of {_s.cells_expected}",
                   f"{100 * _s.coverage:.0f}% of the week", delta_color="off")
        ink_chart(heat_grid(_grid, height=300), width="stretch")
        _y_now, _y_then = tgrid.same_hour_yesterday(_hist, _now)
        if _y_now is not None and _y_then is not None:
            _d = _y_now - _y_then
            _word = "worse than" if _d > 0 else ("better than" if _d < 0 else "the same as")
            _lbl = "This hour is" if _s.current is not None and (
                pd.Timestamp(_now).tz_convert(KARACHI) - _s.current.at).total_seconds() / 3600 <= 3 \
                else "The latest stored hour is"
            st.markdown(f"{_lbl} **{abs(_d):.0f} AQI points {_word}** the same hour the day before "
                        f"({_y_now:.0f} against {_y_then:.0f}).")
        st.caption(
            "One cell per hour of Pakistan time. A dashed empty cell is an hour with no reading: "
            "the archive does not have it, and no value is guessed to fill it. The portal's own "
            "grid leaves such hours blank without saying so, which reads as clean air. "
            f"Captured {100 * _s.coverage:.0f}% of the {_s.cells_expected} hours in this window.")

with tab_daily:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=4 * 365)
    hist = store.epd_daily_series("Lahore", start, end)
    if hist.empty:
        st.caption("No daily history loaded.")
    else:
        hist["date"] = pd.to_datetime(hist["date"])
        avg = hist[hist["station_label"] == "Lahore average"]
        stations_hist = hist[(hist["station_label"] != "Lahore average") & (hist["pollutant"] == "pm25")]
        choice = st.selectbox("Series", ["Lahore average (where printed)"] + sorted(stations_hist["station_label"].unique().tolist()))
        series = avg if choice.startswith("Lahore average") else stations_hist[stations_hist["station_label"] == choice]
        series = series.groupby("date", as_index=False)["aqi"].max()
        if series.empty:
            st.caption("Nothing printed for that series.")
        else:
            band_rules = alt.Chart(pd.DataFrame([{"y": b.hi, "label": b.label} for b in PUNJAB_BANDS[:-1]])).mark_rule(
                strokeDash=[2, 4], color="#5A5448").encode(y="y:Q")
            line = alt.Chart(series).mark_line(point=True, color="#C2531B").encode(
                x=alt.X("date:T", title=None), y=alt.Y("aqi:Q", title="24-h AQI (PM2.5)"),
                tooltip=[alt.Tooltip("date:T"), alt.Tooltip("aqi:Q", title="AQI")])
            ink_chart((band_rules + line).properties(height=280), width="stretch")
            st.caption(f"{len(series):,} days · 2020-21 bulletins excluded (different index scale) · gap after 2 Dec 2025 until our own collection began")

with tab_replay:
    end = datetime.now(timezone.utc)
    hist = store.epd_daily_series("Lahore", end - timedelta(days=4 * 365), end)
    hist = hist[hist["station_id"].notna() & (hist["pollutant"] == "pm25")]
    if hist.empty:
        st.caption("No station-level history for the current network.")
    else:
        days = sorted(pd.to_datetime(hist["date"]).dt.date.unique())
        per_day = hist.groupby("date")["aqi"].agg(["mean", "count"])
        full = per_day[per_day["count"] >= 5]
        worst_day = (full if not full.empty else per_day)["mean"].idxmax()
        idx = days.index(pd.Timestamp(worst_day).date()) if pd.Timestamp(worst_day).date() in days else len(days) - 1
        day = st.select_slider("Day (slide; defaults to the worst day on record)", options=days, value=days[idx],
                               format_func=lambda d: d.strftime("%d %b %Y"))
        rows = hist[pd.to_datetime(hist["date"]).dt.date == day]
        stations = reg.stations_in("PB-LHE")
        base = pd.DataFrame([{"station_id": s_.station_id, "name": s_.name, "lat": s_.lat, "lon": s_.lon} for s_ in stations])
        frame = base.merge(rows.groupby("station_id", as_index=False)["aqi"].max(), on="station_id", how="left")
        frame["stale"] = frame["aqi"].isna()
        c1, c2 = st.columns([3, 1.4])
        with c1:
            st.pydeck_chart(deck_stations_3d(frame, "overview"), width="stretch", height=420)
        with c2:
            st.metric("Stations in that day's bulletin", f"{int(frame['aqi'].notna().sum())} of {len(frame)}")
            if frame["aqi"].notna().any():
                ink_chart(ranked_bar(frame, "name", height=300), width="stretch")
        st.caption("24-hour PM2.5 AQI from the EPD bulletin of that day. Only the stations that exist in today's network are shown; the bulletins also covered Town Hall, PKLI, LWMC, FMDRC, PU 2 and EPA HQ.")

with tab_hourly:
    # Plan 2.3: play/pause and a scrubber across 24 hours, 7 days or 30 days.
    RANGES = {"24 hours": 1, "7 days": 7, "30 days": 30}
    rc1, rc2 = st.columns([2, 1])
    with rc1:
        span = st.radio("Window", list(RANGES), index=0, horizontal=True, key="anim_span")
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=RANGES[span])
    ids = [s.station_id for s in reg.stations_in("PB-LHE")]
    ser = store.station_series(ids, start, end, "aqi")
    if ser.empty:
        st.caption(f"No hourly readings in the last {span.lower()}. The cloud collector adds one row per station every hour.")
    else:
        hours = sorted(pd.to_datetime(ser["ts"], utc=True).unique())
        base = pd.DataFrame([{"station_id": s_.station_id, "name": s_.name, "lat": s_.lat, "lon": s_.lon}
                             for s_ in reg.stations_in("PB-LHE")])

        def _frame_at(hour):
            at = ser[pd.to_datetime(ser["ts"], utc=True) == hour]
            f = base.merge(at[["station_id", "value"]].rename(columns={"value": "aqi"}),
                           on="station_id", how="left")
            f["stale"] = f["aqi"].isna()
            return f

        if len(hours) > 1:
            with rc2:
                playing = st.toggle("Play", value=False, key="anim_play",
                                    help="Steps through the window one collected hour at a time.")
            # The index lives in session state so play and the slider share one position.
            st.session_state.setdefault("anim_i", len(hours) - 1)
            st.session_state["anim_i"] = min(st.session_state["anim_i"], len(hours) - 1)

            # Only this fragment reruns on the timer, so playing does not re-query
            # the store or redraw the rest of the page every tick.
            @st.fragment(run_every=0.9 if playing else None)
            def _animate():
                if st.session_state.get("anim_play"):
                    st.session_state["anim_i"] = (st.session_state["anim_i"] + 1) % len(hours)
                i = st.session_state["anim_i"]
                pick = st.select_slider(
                    "Scrub through the collected hours", options=hours, value=hours[i],
                    format_func=lambda t: pd.Timestamp(t).tz_convert(KARACHI).strftime("%d %b %H:%M"),
                    key="anim_slider",
                    disabled=bool(st.session_state.get("anim_play")),
                )
                if not st.session_state.get("anim_play"):
                    st.session_state["anim_i"] = hours.index(pick)
                    i = st.session_state["anim_i"]
                st.pydeck_chart(deck_stations_3d(_frame_at(hours[i]), "overview", wind=show_wind),
                                width="stretch", height=360)
                shown = pd.Timestamp(hours[i]).tz_convert(KARACHI)
                st.caption(f"Hour {i + 1} of {len(hours)} collected in this window · {shown:%d %b %Y, %H:%M} PKT")

            _animate()
            if len(hours) < 6:
                st.caption("Only a few hours are stored so far, so the animation is short. "
                           "It lengthens by one frame an hour as the collector runs.")
        names = {s.station_id: s.name for s in reg.stations_in("PB-LHE")}
        ser["station"] = ser["station_id"].map(names)
        ink_chart(
            alt.Chart(ser).mark_line().encode(
                x=alt.X("ts:T", title=None), y=alt.Y("value:Q", title="AQI"), color=alt.Color("station:N", title=None),
                tooltip=["station", alt.Tooltip("ts:T"), alt.Tooltip("value:Q", title="AQI")]).properties(height=280),
            width="stretch")

with tab_dq:
    st.markdown("**What we know about our own data (plan 1.6)**")
    st.caption(
        "Nothing here is corrected automatically: the archive is the data of record, so every "
        "suspect value is flagged and left in place for a human to judge. Uptime is measured over "
        "the hours the collector actually ran, never a wall-clock range, so the irregular "
        "collection before 15 October is not counted against the stations.")
    dq_raw = archive.load_lahore_readings()
    dq_raw = dq_raw[dq_raw["source"] == "punjab_epa"] if not dq_raw.empty else dq_raw
    if dq_raw.empty:
        st.caption("No readings collected yet.")
    else:
        dq_expected = [s_.station_id for s_ in reg.stations_in("PB-LHE")]
        rep = quality.check_readings(dq_raw, all_stations=dq_expected)
        names = {s_.station_id: s_.name for s_ in reg.stations_in("PB-LHE")}
        c1, c2, c3 = st.columns(3)
        c1.metric("Collected hours", len(rep.expected_hours))
        c2.metric("Stations seen", f"{dq_raw.station_id.nunique()} of {len(dq_expected)}")
        c3.metric("Flags raised", sum(rep.counts.values()))

        up = rep.uptime.copy()
        up["station"] = up["station_id"].map(names).fillna(up["station_id"])
        up["uptime %"] = (up["uptime"] * 100).round(0).astype(int)
        up["last seen (PKT)"] = pd.to_datetime(up["last_seen"], utc=True).dt.tz_convert(KARACHI).dt.strftime("%d %b %H:%M")
        st.markdown("**Station uptime**")
        st.dataframe(up[["station", "hours_reported", "hours_expected", "uptime %", "last seen (PKT)"]],
                     hide_index=True, width="stretch")

        if rep.flags:
            st.markdown("**Flags**")
            fl = pd.DataFrame([{
                "kind": f.kind,
                "station": names.get(f.station_id, f.station_id),
                "when (PKT)": "-" if f.ts is None else pd.Timestamp(f.ts).tz_convert(KARACHI).strftime("%d %b %H:%M"),
                "detail": f.detail,
            } for f in rep.flags])
            st.dataframe(fl, hide_index=True, width="stretch")
        else:
            st.success("No gaps, stuck sensors, impossible values or spikes in the stored readings.")
        st.caption(
            f"Thresholds: a gap is {quality.THRESHOLDS['gap_hours']}+ consecutive collected hours "
            f"with no row; a sensor is stuck at {quality.THRESHOLDS['stuck_repeats']} identical "
            f"readings in consecutive hours; a spike is a one-hour move over "
            f"{quality.THRESHOLDS['spike_min_abs']:.0f} ug/m3 *and* over "
            f"{quality.THRESHOLDS['spike_sigma']:.0f}x that station's own usual hourly step. "
            "Changes measured across a collection gap are never called spikes.")

st.caption("Student project (UMT, DS494 / CC425). Not an official source. Punjab EPA bands: Good 0-50 · Satisfactory 51-100 · Moderate 101-150 · Unhealthy for sensitive groups 151-200 · Unhealthy 201-300 · Very unhealthy 301-400 · Hazardous 401-500.")


@st.cache_data(ttl=24 * 3600)
def _coverage():
    c = cov_mod.coverage(reg)
    return c, cov_mod.coverage_stats(c), cov_mod.recommend_station(c, reg.stations_in("PB-LHE"))


@st.cache_data(ttl=24 * 3600)
def _ranked_sites():
    """Five greedy sites (plan 4.5). Cached: each round rescans the grid."""
    return cov_mod.recommend_stations(cov_mod.coverage(reg), reg.stations_in("PB-LHE"), n=5)


@st.cache_data(ttl=24 * 3600)
def _population():
    """Population coverage and both ranked variants (plan 2.6, 4.5)."""
    pc = cov_mod.population_coverage(reg)
    if pc.empty:
        return pc, {}, pd.DataFrame(), pd.DataFrame()
    return (pc, cov_mod.population_stats(pc),
            cov_mod.recommend_stations_by_population(pc, n=5, apply_exclusions=True),
            cov_mod.recommend_stations_by_population(pc, n=5, apply_exclusions=True,
                                                     source_weight=0.3))


with tab_cov:
    cov, stats, rec = _coverage()
    c1, c2 = st.columns([3, 1.4])
    with c1:
        import pydeck as pdk
        from airlume.viz import camera as cam_mod
        from airlume.viz import layers as layer_mod
        base = station_frame("PB-LHE")
        deck = pdk.Deck(
            layers=[cov_mod.coverage_layer(cov), layer_mod.station_columns(base.assign(aqi=base["aqi"].fillna(0))), cov_mod.recommendation_layer(rec), layer_mod.labels(base)],
            initial_view_state=cam_mod.view_state("top"), tooltip={"text": "{label}"},
            map_provider=None if not SETTINGS.carto_api_key else "carto", map_style=None if not SETTINGS.carto_api_key else "light",
        )
        st.pydeck_chart(deck, width="stretch", height=480, key=map_key("coverage"))
    with c2:
        st.metric("Mean distance to nearest monitor", f"{stats['mean_km_urban']:.1f} km", help="Across the built-up area, about 18 km around the centre")
        st.metric("Share of the city more than 5 km from a monitor", f"{stats['share_beyond_5km']:.0%}")
        st.metric("Share within 3 km", f"{stats['share_within_3km']:.0%}")
        st.markdown(f"**Suggested next station:** {rec['lat']:.3f} N, {rec['lon']:.3f} E - currently {rec['current_km']:.1f} km from {rec['nearest_now']}; would cut the city mean by {rec['gain_km']:.2f} km.")
    popcov, popstats, pop_sites, combo_sites = _population()
    if popstats:
        st.markdown("**How many people, not how much ground**")
        p1, p2, p3 = st.columns(3)
        p1.metric("People in the Lahore box", f"{popstats['total_population']/1e6:.1f} M")
        p2.metric("More than 5 km from a monitor",
                  f"{popstats['people_beyond_5km']/1e6:.2f} M",
                  f"{popstats['share_beyond_5km']:.0%} of the city")
        p3.metric("Within 3 km", f"{popstats['share_within_3km']:.0%}")
        st.caption(
            f"WorldPop 2025, 1 km cells. Population-weighted mean distance to a monitor is "
            f"{popstats['mean_km_pop_weighted']:.2f} km, against {stats['mean_km_urban']:.2f} km "
            "measured by area - people are a little better covered than the average square "
            "kilometre, because the monitors sit in the built-up city. The two are reported "
            "separately because they answer different questions.")

        st.markdown("**Where the next five should go**")
        t1, t2 = st.tabs(["By population", "Population + likely sources"])
        for tab, (df_, note) in zip((t1, t2), (
            (pop_sites, "Ranked purely by the people each site brings within 5 km."),
            (combo_sites, "Population blended with closeness to major roads and industrial "
                          "land (weight 0.3), so a monitor sits where pollution is produced "
                          "as well as where people are."))):
            with tab:
                if df_.empty:
                    st.caption("Not computed.")
                    continue
                show = df_.rename(columns={
                    "rank": "#", "lat": "latitude", "lon": "longitude",
                    "people_brought_within_5km": "people brought within 5 km",
                    "people_beyond_5km_after": "still beyond 5 km",
                    "share_beyond_5km_after": "share beyond 5 km after",
                    "mean_km_before": "mean km before", "mean_km_after": "mean km after",
                    "km_major_road": "km to major road", "km_industrial": "km to industry"})
                show["share beyond 5 km after"] = (show["share beyond 5 km after"] * 100).round(0).astype(int).astype(str) + "%"
                st.dataframe(show, hide_index=True, width="stretch")
                st.caption(
                    f"{note} Together: **{df_['people_brought_within_5km'].sum():,.0f} people** "
                    f"brought within 5 km, cutting the underserved share from "
                    f"{popstats['share_beyond_5km']:.0%} to "
                    f"{df_['share_beyond_5km_after'].iloc[-1]:.0%}.")
        st.caption(
            "Greedy: pick the best site, update coverage, repeat. Cells on the airport, on "
            "military land or in water are excluded, so no site is proposed where a monitor "
            "could not stand. **Recommended for consideration, never an official siting plan** "
            "- this is a coverage heuristic and ignores pollution gradients, the EPA's own "
            "siting rules and land access. Population: WorldPop (CC BY 4.0). Land use: "
            "OpenStreetMap contributors (ODbL).")
        st.divider()

    ranked = _ranked_sites()
    if not ranked.empty:
        st.markdown("**The same five chosen by area instead** (for comparison)")
        show = ranked.rename(columns={
            "rank": "#", "lat": "latitude", "lon": "longitude",
            "mean_km_before": "mean km before", "mean_km_after": "mean km after",
            "gain_km": "km gained", "share_beyond_5km_after": "share >5 km after"})
        show["share >5 km after"] = (show["share >5 km after"] * 100).round(0).astype(int).astype(str) + "%"
        st.dataframe(show.drop(columns=["current_km"]), hide_index=True, width="stretch")
        st.caption(
            f"Greedy: pick the best site, update coverage, repeat. Together the five would cut the "
            f"mean distance from {ranked['mean_km_before'].iloc[0]:.2f} km to "
            f"{ranked['mean_km_after'].iloc[-1]:.2f} km, and the share of the built-up area more than "
            f"5 km from a monitor from {stats['share_beyond_5km']:.0%} to "
            f"{ranked['share_beyond_5km_after'].iloc[-1]:.0%}. The gain per station falls from "
            f"{ranked['gain_km'].iloc[0]:.2f} km to {ranked['gain_km'].iloc[-1]:.2f} km, which is the "
            "result worth reporting rather than the coordinates themselves. "
            "**Recommended for consideration, not a siting plan.** These maximise *area* coverage: "
            "population is not counted yet, and river, airport and restricted-land exclusions are not "
            "applied, so a point may fall somewhere unusable.")
    st.caption("Colour = distance from each 1 km cell to the nearest EPA station (teal close, orange far). No air-quality value is shown for places without a monitor; this map shows where measurement is missing, not what the air is like there. Station coordinates as published by the EPA.")

with tab_acc:
    # Plan 6.3 (11 Dec 2026). Every row is read from an evaluation file the weekly scripts
    # write; nothing on this tab is typed in by hand. Rendered with st.dataframe and plain
    # text only: no HTML.
    st.markdown("**How accurate is this?**")
    st.caption("What has been measured about the numbers on this page, how many cases each "
               "measurement rests on, and the file it comes from. Re-measured each week.")
    acc = accuracy_mod.accuracy_rows()
    st.dataframe(pd.DataFrame([{"What was measured": r.measured, "Result": r.figure, "Cases": r.n,
                                "Period": r.period, "Source file": r.source} for r in acc]),
                 hide_index=True, width="stretch")
    st.caption(accuracy_mod.LIMITS)
