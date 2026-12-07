"""All-city station readings from the Punjab EPA portal's home page.

Found 2 Dec 2026 with the built-in browser: the public home page (`/`) embeds, in an
inline script, `window.owmMapData = {stations: [...], aqiRanges, windData}`. At the time
it held **77 stations in 40 cities** (11 in Lahore), each with the six pollutant
concentrations, the portal's own AQI, dominant pollutant, coordinates, weather and an
ISO timestamp. The Lahore page's Livewire snapshot (`epa.parse_lahore_snapshot`) carries
only Lahore; this carries the whole network. It is the same kind of embedded data the
Lahore collector already reads, from a public page the portal's robots.txt allows.

On 3 Dec 2026 the same page held **74 stations in 38 cities**: four stations had gone
(Attok 179, Kot Addu 180, Khushab 184, Mianwali 185) and one was new (DD Development
Bahawalnagar 209). The page is a live membership list, not a fixed roster, so this
module keeps a daily presence log (`presence_rows` / `write_presence`) and the registry
keeps every station ever published, with absences reported rather than deleted.

What this module does NOT do:
- It does not touch the portal's API host (`api.aqi.punjab.gov.pk`, disallowed by
  robots.txt, and the page calls a bot-guard challenge before using it).
- It does not interpret `pollutant_flags` (one station carried {"co": "D"}; the meaning
  of "D" is not documented, so it is kept as raw text and never used to change a value).
- It does not reuse the Lahore station ids. Lahore stays with `epa.parse_lahore`, so each
  station has one writer; pass `include_lahore=True` only to compare the two feeds.
- **It never fills a gap.** A missing pollutant, a missing coordinate and a station the
  page has stopped publishing all stay missing. Nothing is interpolated, carried forward
  from a previous hour, taken from the registry, or estimated into a stored value: AQI
  500 is written as the portal published it, and `aqi.aqi_estimate`'s above-ceiling
  extrapolation is display-only and is never written to the archive.

Every station on the page that is not in `data/registry/stations_network.csv` is
reported, never dropped silently (the Gulberg III lesson), and every registry station
absent from today's page is reported too.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pandas as pd

from airlume.aqi import aqi_from_concentrations
from airlume.collectors import epa
from airlume.config import ROOT

NETWORK_REGISTRY = ROOT / "data" / "registry" / "stations_network.csv"
_MARK = "window.owmMapData"
_POLLUTANTS = ("pm25", "pm10", "co", "so2", "no2", "o3")
# Pakistan sits inside these bounds; anything outside is a bad coordinate, not a place.
_LAT = (23.0, 37.5)
_LON = (60.0, 78.0)

SOURCE = "punjab_epa"
CEILING = 500                       # the portal's published AQI ceiling
# A reading cannot be in the future. A naive timestamp that the portal means as Pakistan
# local time (UTC+5) but that we read as UTC lands ~5 h ahead, so anything beyond this
# tolerance is treated as an unreadable timestamp and the row is dropped, never shifted.
FUTURE_TOLERANCE = pd.Timedelta(minutes=90)
# Beyond this the record is not a stale station, it is a page we cannot trust.
PAST_LIMIT = pd.Timedelta(days=400)
# A record older than this is reported as stale, but kept: the portal really does publish
# a station's last reading for hours after it stops.
STALE_AFTER = pd.Timedelta(hours=3)
_MAX_RECORDS = 5000                 # a page claiming more stations than this is not the page


# --------------------------------------------------------------------------
# Parsing the page
# --------------------------------------------------------------------------

def _stations_from_obj(obj) -> list[dict] | None:
    """The station records inside a decoded `window.owmMapData`, or None.

    Accepts the shape the portal serves (`{"stations": [...]}`), a bare list, and a
    dict of station-id -> record, which is the shape a Laravel `keyBy` would produce if
    the page's own code changed. Anything else is not a station list.
    """
    if isinstance(obj, list):
        stations = obj
    elif isinstance(obj, dict):
        stations = obj.get("stations")
        if isinstance(stations, dict):
            stations = list(stations.values())
    else:
        return None
    if not isinstance(stations, list):
        return None
    return stations


def extract_stations(html: str) -> list[dict]:
    """The station records from `window.owmMapData`, or [] if the page has none.

    Every occurrence of the marker is tried, not just the first: a bundler that prints
    the name in a comment or a string before the real assignment used to make the parser
    give up on a page that did carry the data.
    """
    if not isinstance(html, str):
        return []
    start = 0
    while True:
        i = html.find(_MARK, start)
        if i < 0:
            return []
        start = i + len(_MARK)
        for opener in ("{", "["):
            j = html.find(opener, i)
            if j < 0 or j - i > 200:          # the value must follow the name, not a page later
                continue
            try:
                obj, _ = json.JSONDecoder().raw_decode(html[j:])
            except ValueError:
                continue
            stations = _stations_from_obj(obj)
            if stations is None:
                continue
            good = [r for r in stations[:_MAX_RECORDS]
                    if isinstance(r, dict) and r.get("station_name") and r.get("station_id") is not None]
            if good:
                return good
    # unreachable


_CONDENSED = {"name": "station_name", "lat": "latitude", "lon": "longitude", "ts": "timestamp"}


def records_from_snapshot(obj) -> list[dict]:
    """Portal-shaped records from a saved snapshot, for replaying a page offline.

    Accepts the raw embedded list (`[{"station_name": ...}, ...]`, as saved on 2 Dec
    2026) and the condensed form written by hand from the browser
    (`{"read_at": ..., "columns": [...], "stations": [{"name", "lat", "lon", "ts"}]}`,
    3 Dec 2026). Used by `scripts/collect_network.py --from-file` and by the tests; the
    live path never goes through it.
    """
    stations = _stations_from_obj(obj)
    if stations is None:
        return []
    out = []
    for rec in stations:
        if not isinstance(rec, dict):
            continue
        r = dict(rec)
        for short, long in _CONDENSED.items():
            if short in r and long not in r:
                r[long] = r.pop(short)
        if isinstance(r.get("timestamp"), str) and len(r["timestamp"]) == 16:
            r["timestamp"] = r["timestamp"] + ":00.000000Z"   # "2026-12-03T01:00" -> UTC
        r.setdefault("district", r.get("city"))
        out.append(r)
    return out


def _coord(value, bounds: tuple[float, float]) -> float | None:
    v = epa._f(value)
    return v if v is not None and bounds[0] <= v <= bounds[1] else None


def network_station_id(portal_id: int | str) -> str:
    return f"NET-{int(portal_id):03d}"


def _portal_id(value) -> int | None:
    """The portal's station id as an int, or None if it is not one.

    Ids have arrived as 6 and as "6"; a non-numeric id is a page change, not a station.
    """
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def parse_timestamp(value, now: pd.Timestamp | None = None) -> tuple[pd.Timestamp | None, str | None]:
    """A record's timestamp as aware UTC, with the reason it was refused.

    The portal serves `2026-12-02T07:00:00.000000Z`. An offset, when present, is
    honoured. A naive string is read as UTC, which is what the portal has always meant,
    but only if the result is not in the future: a naive *local* (UTC+5) string read as
    UTC would land about five hours ahead, and silently storing readings five hours off
    is worse than storing none, so such a record is refused instead of being shifted by
    a guess.
    """
    if isinstance(value, (list, dict, bool)) or value is None:
        return None, "unreadable"
    try:
        ts = pd.to_datetime(value, utc=True, errors="coerce")
    except (ValueError, TypeError, OverflowError):
        return None, "unreadable"
    if not isinstance(ts, pd.Timestamp) or pd.isna(ts):
        return None, "unreadable"
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now).tz_convert("UTC")
    if ts > now + FUTURE_TOLERANCE:
        return None, "in the future (a local-time string read as UTC?)"
    if ts < now - PAST_LIMIT:
        return None, "implausibly old"
    return ts, None


def _completeness(row: dict) -> int:
    """How many published numbers a row carries; used only to break a duplicate tie."""
    return sum(1 for k in (*_POLLUTANTS, "aqi", "lat", "lon") if row.get(k) is not None
               and not (isinstance(row.get(k), float) and math.isnan(row[k])))


def parse_network_report(html: str, include_lahore: bool = False,
                         now: pd.Timestamp | None = None) -> tuple[pd.DataFrame, dict]:
    """`parse_network`, plus everything an unattended run should say out loud.

    The notes are counts and id lists, never values: they go to the log, not the archive.
    """
    records = extract_stations(html)
    notes: dict = {"records": len(records), "bad_timestamp": [], "bad_station_id": [],
                   "missing_coords": [], "at_ceiling": [], "duplicate_hours": [],
                   "off_hour": [], "lahore_skipped": 0}
    rows: list[dict] = []
    for rec in records:
        pid = _portal_id(rec.get("station_id"))
        if pid is None:
            notes["bad_station_id"].append(str(rec.get("station_name"))[:60])
            continue
        city = str(rec.get("city") or rec.get("district") or "").strip()
        if city.lower() == "lahore" and not include_lahore:
            notes["lahore_skipped"] += 1
            continue
        ts, why = parse_timestamp(rec.get("timestamp"), now)
        if ts is None:
            notes["bad_timestamp"].append(f"{pid} {rec.get('station_name')}: {why}")
            continue
        if ts.minute or ts.second:
            notes["off_hour"].append(f"{pid} at {ts:%Y-%m-%dT%H:%M:%SZ}")
        vals = {k: epa._f(rec.get(k)) for k in _POLLUTANTS}
        aqi_rep = epa._f(rec.get("aqi"))
        # aqi_from_concentrations is itself capped at the published ceiling. The
        # above-ceiling extrapolation (aqi.aqi_estimate) is deliberately not called here:
        # an estimate must never be stored where a reading is expected.
        aqi_comp, _ = aqi_from_concentrations(**vals)
        flags = rec.get("pollutant_flags")
        lat = _coord(rec.get("latitude"), _LAT)
        lon = _coord(rec.get("longitude"), _LON)
        if lat is None or lon is None:
            # Left blank on purpose. The registry's coordinates are not copied in: that
            # would store a position the portal did not publish for this hour.
            notes["missing_coords"].append(f"{pid} {rec.get('station_name')}")
        if aqi_rep is not None and aqi_rep >= CEILING:
            notes["at_ceiling"].append(pid)
        rows.append({
            "station_id": network_station_id(pid),
            "ts": ts,
            **vals,
            "aqi": int(aqi_rep) if aqi_rep is not None else None,
            "aqi_computed": aqi_comp,
            "source": SOURCE,
            "portal_station_id": pid,
            "portal_dominant": rec.get("major_pollutant"),
            "lat": lat,
            "lon": lon,
            "temperature": epa._f(rec.get("temperature")),
            "humidity": epa._f(rec.get("humidity")),
            "wind_speed": epa._f(rec.get("wind_speed")),
            "wind_direction": epa._f(rec.get("wind_direction")),
            "city": city,
            "name": str(rec["station_name"]).strip(),
            "flags": json.dumps(flags, sort_keys=True) if flags else None,
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        # The page has served the same station twice in one hour. Keep the record with
        # more published numbers, deterministically, and say which ids collided; the
        # archive's own key is (station_id, ts, source), so a pair left here would make
        # the written row depend on row order.
        dupe = df.duplicated(subset=["station_id", "ts"], keep=False)
        if dupe.any():
            notes["duplicate_hours"] = sorted({int(p) for p in df.loc[dupe, "portal_station_id"]})
            df = (df.assign(_n=[_completeness(r) for r in df.to_dict("records")])
                    .sort_values(["station_id", "ts", "_n", "portal_dominant"],
                                 ascending=[True, True, False, True], na_position="last")
                    .drop_duplicates(subset=["station_id", "ts"], keep="first")
                    .drop(columns="_n"))
        df = df.sort_values(["station_id", "ts"]).reset_index(drop=True)
    notes["stations"] = 0 if df.empty else int(df["station_id"].nunique())
    notes["cities"] = 0 if df.empty else int(df["city"].nunique())
    return df, notes


def parse_network(html: str, include_lahore: bool = False,
                  now: pd.Timestamp | None = None) -> pd.DataFrame:
    """Readings frame in the archive's `readings` schema, plus `city`, `name` and `flags`.

    Lahore rows are left out by default (see the module docstring). A record with no
    usable timestamp is dropped; one with no usable concentration is kept with blanks,
    because "station present, nothing measured" is information.
    """
    return parse_network_report(html, include_lahore=include_lahore, now=now)[0]


def stale_stations(df: pd.DataFrame, now: pd.Timestamp | None = None) -> list[str]:
    """Stations whose published hour is older than `STALE_AFTER`. Reported, never patched.

    The portal keeps showing a station's last reading after it stops measuring. The row
    is written as published, under its own hour, so no stale value is ever restamped
    onto the current hour; it is only named here so an unattended run says it out loud.
    """
    if df.empty:
        return []
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now).tz_convert("UTC")
    old = df[df["ts"] < now - STALE_AFTER]
    out = []
    for name, ts in zip(old["name"], old["ts"]):
        hours = int((now - ts).total_seconds() // 3600)
        out.append(f"{name} ({hours} h)")
    return sorted(out)


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

def load_network_registry(path: Path = NETWORK_REGISTRY) -> pd.DataFrame:
    with open(path, newline="", encoding="utf-8") as f:
        df = pd.DataFrame(list(csv.DictReader(f)))
    for c in ("lat", "lon"):
        df[c] = df[c].astype(float)
    df["portal_station_id"] = df["portal_station_id"].astype(int)
    return df


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat = (lat2 - lat1) * 111.0
    dlon = (lon2 - lon1) * 111.0 * math.cos(math.radians(lat1))
    return math.hypot(dlat, dlon)


def reconcile(df: pd.DataFrame, registry: pd.DataFrame, html_stations: list[dict] | None = None) -> dict:
    """What the page holds against what the registry expects.

    Returns station-name lists under:
    `new`      on the page, not in the registry;
    `absent`   in the registry, not on the page today;
    `moved`    same portal id, but a different city or more than 1 km from the registry
               coordinates;
    `renamed`  same portal id and place, different station name;
    `no_coords` on the page with no usable coordinates, so the registry point is the only
               position we have (and is not written into the reading).
    """
    reg = {int(r.portal_station_id): r for r in registry.itertuples()}
    seen = {int(p) for p in df["portal_station_id"]} if not df.empty else set()
    new = [r["name"] for _, r in df.iterrows() if int(r["portal_station_id"]) not in reg]
    absent = [reg[p].name for p in reg if p not in seen]
    moved, renamed, no_coords = [], [], []
    for _, r in df.iterrows():
        g = reg.get(int(r["portal_station_id"]))
        if g is None:
            continue
        if pd.isna(r["lat"]) or pd.isna(r["lon"]):
            no_coords.append(str(r["name"]))
        if str(g.city).lower() != str(r["city"]).lower():
            moved.append(f"{r['name']}: {g.city} -> {r['city']}")
        elif pd.notna(r["lat"]) and pd.notna(r["lon"]):
            d = _km(g.lat, g.lon, r["lat"], r["lon"])
            if d > 1.0:
                moved.append(f"{r['name']}: {d:.1f} km from the registry point")
        if str(g.name).strip() != str(r["name"]).strip():
            renamed.append(f"{g.name} -> {r['name']} (id {int(r['portal_station_id'])})")
    return {"new": new, "absent": absent, "moved": moved, "renamed": renamed, "no_coords": no_coords}


# --------------------------------------------------------------------------
# Daily presence log: which station ids the portal published, by date
# --------------------------------------------------------------------------
# Same convention as data/archive (airlume/pipeline/archive.py): plain CSV, one file per
# source per month, line appends only, keyed so that a re-run rewrites a row instead of
# adding one, and covered by the union merge driver in .gitattributes.
#
#     data/archive/station_presence/punjab_epa/2026-12.csv
#
# One row per (date, station). `published` is 1 when the portal's page carried the
# station that day and 0 when the registry expected it and the page did not. `hours_utc`
# is the set of that date's published hours, stored as a string so that two runs in one
# day union instead of overwriting, which keeps the file idempotent: running the
# collector again over the same page changes nothing at all.

PRESENCE_TABLE = "station_presence"
PRESENCE_DIR = ROOT / "data" / "archive" / PRESENCE_TABLE
PRESENCE_COLS = ["date", "source", "station_id", "portal_station_id", "name", "city",
                 "published", "n_hours", "hours_utc", "latest_ts"]
PRESENCE_KEYS = ["date", "source", "station_id"]


def presence_path(source: str, month: str) -> Path:
    return PRESENCE_DIR / source / f"{month}.csv"


def _hours_str(hours) -> str:
    return ",".join(f"{h:02d}" for h in sorted({int(h) for h in hours}))


def _hours_list(value) -> list[int]:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return []
    return [int(h) for h in str(value).split(",") if h.strip().isdigit()]


def presence_rows(df: pd.DataFrame, registry: pd.DataFrame,
                  now: pd.Timestamp | None = None, source: str = SOURCE) -> pd.DataFrame:
    """Today's presence rows: every station the page published, plus every registry
    station it did not.

    `date` is the run's UTC date, because presence is a fact about the page, not about
    the reading: a station the page lists with yesterday's hour is present today and has
    no hours for today. Names and cities are recorded as published, so a rename is
    visible in the series even before the registry is updated.
    """
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now).tz_convert("UTC")
    date = now.date().isoformat()
    rows: list[dict] = []
    seen: set[int] = set()
    if not df.empty:
        for sid, part in df.groupby("station_id", sort=True):
            pid = int(part["portal_station_id"].iloc[0])
            seen.add(pid)
            today = part[part["ts"].dt.date.astype(str) == date]
            rows.append({
                "date": date, "source": source, "station_id": sid, "portal_station_id": pid,
                "name": str(part["name"].iloc[-1]), "city": str(part["city"].iloc[-1]),
                "published": 1,
                "n_hours": int(len(today)),
                "hours_utc": _hours_str(today["ts"].dt.hour),
                "latest_ts": f"{part['ts'].max():%Y-%m-%dT%H:%M:%SZ}",
            })
    for r in registry.itertuples():
        pid = int(r.portal_station_id)
        if pid in seen:
            continue
        rows.append({
            "date": date, "source": source, "station_id": str(r.station_id), "portal_station_id": pid,
            "name": str(r.name), "city": str(r.city), "published": 0,
            "n_hours": 0, "hours_utc": "", "latest_ts": "",
        })
    out = pd.DataFrame(rows, columns=PRESENCE_COLS)
    return out.sort_values(PRESENCE_KEYS).reset_index(drop=True)


def _merge_presence(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Fold `new` into `old` on (date, source, station_id). Order-independent."""
    both = pd.concat([old, new], ignore_index=True) if not old.empty else new.copy()
    for c in PRESENCE_COLS:
        if c not in both.columns:
            both[c] = ""
    both = both[PRESENCE_COLS]
    out: list[dict] = []
    for _, part in both.groupby(PRESENCE_KEYS, sort=True, dropna=False):
        hours = sorted({h for v in part["hours_utc"] for h in _hours_list(v)})
        published = int(pd.to_numeric(part["published"], errors="coerce").fillna(0).max())
        latest = sorted(str(v) for v in part["latest_ts"] if str(v) not in ("", "nan", "None"))
        named = part[pd.to_numeric(part["published"], errors="coerce").fillna(0) == 1]
        label = named.iloc[-1] if not named.empty else part.iloc[-1]
        out.append({
            "date": part["date"].iloc[0], "source": part["source"].iloc[0],
            "station_id": part["station_id"].iloc[0],
            "portal_station_id": int(part["portal_station_id"].iloc[0]),
            "name": label["name"], "city": label["city"],
            "published": published, "n_hours": len(hours), "hours_utc": _hours_str(hours),
            "latest_ts": latest[-1] if latest else "",
        })
    return pd.DataFrame(out, columns=PRESENCE_COLS).sort_values(PRESENCE_KEYS).reset_index(drop=True)


def write_presence(rows: pd.DataFrame, directory: Path | None = None) -> list[Path]:
    """Append (or fold into) the month files. Returns the files touched.

    Idempotent: writing the same rows twice leaves the file byte for byte identical.
    """
    if rows.empty:
        return []
    directory = PRESENCE_DIR if directory is None else directory
    touched: list[Path] = []
    month = rows["date"].astype(str).str.slice(0, 7)
    for (source, m), part in rows.groupby([rows["source"], month]):
        p = directory / str(source) / f"{m}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        old = pd.read_csv(p, dtype={"hours_utc": str, "latest_ts": str}).fillna("") if p.exists() \
            else pd.DataFrame(columns=PRESENCE_COLS)
        merged = _merge_presence(old, part)
        merged.to_csv(p, index=False, lineterminator="\n")
        touched.append(p)
    return touched


def load_presence(directory: Path | None = None) -> pd.DataFrame:
    directory = PRESENCE_DIR if directory is None else directory
    files = sorted(directory.rglob("*.csv")) if directory.exists() else []
    if not files:
        return pd.DataFrame(columns=PRESENCE_COLS)
    frames = [pd.read_csv(f, dtype={"hours_utc": str, "latest_ts": str}).fillna("") for f in files]
    out = pd.concat(frames, ignore_index=True)
    # The union merge driver can leave the same key twice (two machines, one day).
    return _merge_presence(pd.DataFrame(columns=PRESENCE_COLS), out)


def presence_summary(presence: pd.DataFrame | None = None, directory: Path | None = None) -> pd.DataFrame:
    """Per station: first seen, last seen, days present, days absent, hours collected.

    `days_absent` counts only dates the log actually covers, so a station added to the
    registry today is not credited with absences from before collection began.
    """
    p = load_presence(directory) if presence is None else presence.copy()
    if p.empty:
        return pd.DataFrame(columns=["station_id", "portal_station_id", "name", "city", "first_seen",
                                     "last_seen", "days_present", "days_absent", "days_logged",
                                     "hours_collected", "on_page_last_day"])
    p["published"] = pd.to_numeric(p["published"], errors="coerce").fillna(0).astype(int)
    p["n_hours"] = pd.to_numeric(p["n_hours"], errors="coerce").fillna(0).astype(int)
    last_day = p["date"].max()
    rows = []
    for sid, part in p.groupby("station_id", sort=True):
        on = part[part["published"] == 1]
        label = on.iloc[-1] if not on.empty else part.iloc[-1]
        rows.append({
            "station_id": sid,
            "portal_station_id": int(part["portal_station_id"].iloc[0]),
            "name": label["name"], "city": label["city"],
            "first_seen": on["date"].min() if not on.empty else "",
            "last_seen": on["date"].max() if not on.empty else "",
            "days_present": int(len(on)),
            "days_absent": int((part["published"] == 0).sum()),
            "days_logged": int(part["date"].nunique()),
            "hours_collected": int(part["n_hours"].sum()),
            "on_page_last_day": bool(((part["date"] == last_day) & (part["published"] == 1)).any()),
        })
    return pd.DataFrame(rows).sort_values(["city", "station_id"]).reset_index(drop=True)
