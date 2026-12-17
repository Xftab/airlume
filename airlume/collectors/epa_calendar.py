"""The Punjab portal's daily AQI calendar: one published value per district per day.

Found 11 Dec 2026 while checking the home page from the laptop's browser. The portal's
calendar widget calls

    GET https://aqi.punjab.gov.pk/api/aqi-calendar-data?year=YYYY&month=M&district=NAME

and gets back JSON holding, for the twelve months ending at that month, every day's
published AQI for the district, the number of stations averaged and the portal's own
list of their names. `GET /api/districts` lists the 41 districts it serves. The
response says the earliest date it holds is 1 Oct 2025, the portal's first month.

**Not collected, and why (11 Dec 2026, afternoon).** The endpoint sits behind the
portal's bot guard. From inside the portal's own pages it answers, with or without
cookies; requested directly it answers 403 `{"message":"Request not allowed"}`. The
morning test ran inside the page and could not tell the difference, so the collector
was scheduled, and its first hourly run was refused. Sending browser-like headers to
get past the guard would be circumventing an access control the agency chose to put
there, so this module is NOT scheduled. It is kept, tested on fixtures, for the day
EPA Punjab grants access or provides the data; the request belongs with the
redistribution question already put to the agency. The one Lahore series that was read
through the page itself is kept as tests/fixtures/epa_calendar_lahore_2026-12-11.csv.

Why it matters. Until now the archive's only multi-month, multi-city history was
the EPD daily PDF bulletins, which stop in December 2025 and mostly cover Lahore. This
gives every district, every day, from the portal itself, back to its launch. And it
can be checked: on 11 Dec 2026 the Lahore calendar value equalled the rounded-half-up
mean of the 24 hourly city AQIs of that Pakistan calendar day on 62 of 63 days (9 Oct
to 10 Dec 2026), and the one miss is the one day the calendar itself reports ten
stations rather than eleven (`claude/34`). The same order of operations as the city
headline: average the published indices, then round.

What is stored is what the portal published, nothing derived. Days with no value are
skipped. Today, and any day after it, is skipped because the calendar may hold a
part-day value that changes. If the portal later revises a past day, the archive
keeps the latest read for that key (archive.export keeps the last line), and
`scripts/collect_calendar.py` prints every day whose published value changed before it
writes, so a revision is a recorded event and never a silent overwrite.
"""

from __future__ import annotations

import re
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from airlume.collectors.epa import BASE, DISTRICT_ALIASES, USER_AGENT

KARACHI = ZoneInfo("Asia/Karachi")
SOURCE = "punjab_epa_calendar"
EARLIEST = date(2025, 10, 1)          # the portal's own minAvailableDate on 11 Dec 2026
_DISTRICT_OK = re.compile(r"^[A-Za-z][A-Za-z .\-]{1,40}$")
_MAX_DAYS = 400                       # twelve months and a margin; more is not this endpoint


def _headers() -> dict:
    return {"User-Agent": USER_AGENT, "Accept": "application/json"}


def fetch_districts(session: requests.Session | None = None, timeout: int = 30) -> list[str]:
    s = session or requests.Session()
    r = s.get(f"{BASE}/api/districts", headers=_headers(), timeout=timeout)
    r.raise_for_status()
    return parse_districts(r.json())


def parse_districts(obj) -> list[str]:
    """District names from `/api/districts`, keeping only names that look like names.

    The names go into a query string, so anything that is not plain letters, spaces,
    dots or hyphens is dropped rather than sent.
    """
    names = obj.get("districts") if isinstance(obj, dict) else None
    if not isinstance(names, list):
        return []
    out = []
    for n in names:
        if isinstance(n, str) and _DISTRICT_OK.match(n.strip()) and n.strip() not in out:
            out.append(n.strip())
    return out


def fetch_calendar(district: str, year: int, month: int,
                   session: requests.Session | None = None, timeout: int = 30) -> dict:
    if not _DISTRICT_OK.match(district):
        raise ValueError(f"refusing an unexpected district name: {district!r}")
    if not (2025 <= year <= 2100 and 1 <= month <= 12):
        raise ValueError("year or month out of range")
    s = session or requests.Session()
    r = s.get(f"{BASE}/api/aqi-calendar-data",
              params={"year": year, "month": month, "district": district},
              headers=_headers(), timeout=timeout)
    r.raise_for_status()
    return r.json()


def _int(v) -> int | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f < 0 or f > 2000:          # NaN, negative, or not an index
        return None
    return int(round(f))


def city_id_for(district: str, lookup: dict[str, str]) -> str | None:
    """The registry's city_id for a portal district name, or None if it has none."""
    name = district.strip().lower()
    name = DISTRICT_ALIASES.get(name, name).lower()
    return lookup.get(name)


def parse_calendar(obj, district: str, lookup: dict[str, str] | None = None,
                   today: date | None = None) -> pd.DataFrame:
    """city_daily rows from one calendar response.

    Columns: city_id, date, aqi, n_stations, stations, district, source. Only complete
    past days with a published AQI; nothing is filled in.
    """
    cols = ["city_id", "date", "aqi", "n_stations", "stations", "district", "source"]
    if not isinstance(obj, dict) or not obj.get("success") or not isinstance(obj.get("data"), dict):
        return pd.DataFrame(columns=cols)
    today = today or datetime.now(KARACHI).date()
    cid = city_id_for(district, lookup or {})
    rows = []
    for months in obj["data"].values():
        if not isinstance(months, dict):
            continue
        for mo in months.values():
            days = mo.get("days") if isinstance(mo, dict) else None
            if not isinstance(days, dict):
                continue
            for d in days.values():
                if not isinstance(d, dict) or len(rows) >= _MAX_DAYS:
                    continue
                try:
                    day = date.fromisoformat(str(d.get("date"))[:10])
                except ValueError:
                    continue
                aqi = _int(d.get("aqi"))
                if aqi is None or day >= today or day < EARLIEST:
                    continue
                st = d.get("stations")
                rows.append({"city_id": cid, "date": day, "aqi": aqi,
                             "n_stations": _int(d.get("stationCount")),
                             "stations": st.strip() if isinstance(st, str) else None,
                             "district": district, "source": SOURCE})
    df = pd.DataFrame(rows, columns=cols)
    if not df.empty:
        df = df.drop_duplicates(subset=["district", "date"], keep="last").sort_values("date")
    return df.reset_index(drop=True)


def collect(districts: list[str], lookup: dict[str, str], windows: list[tuple[int, int]],
            pause_s: float = 2.0, session: requests.Session | None = None,
            log=print, deadline_s: float = 300.0, timeout: int = 15,
            now=time.monotonic) -> tuple[pd.DataFrame, int, list[str]]:
    """Fetch every district for every (year, month) window. Returns (rows, attempted, failures).

    One failure never stops the rest. `pause_s` between requests keeps the load on the
    portal at one request every two seconds, the project's politeness floor.

    `deadline_s` is a wall-clock budget for the whole run, and it is not optional
    politeness: this runs inside the hourly `collect_push.bat`, before the commit and
    push, so 41 districts behind a hanging endpoint would hold up the Lahore data for
    as long as the timeouts last. When the budget is spent the run stops where it is
    and says so; the rows already fetched are written and the rest come next time.
    """
    s = session or requests.Session()
    started = now()
    frames, failures, attempted = [], [], 0
    first = True
    for district in districts:
        for year, month in windows:
            if now() - started > deadline_s:
                log(f"[epa/calendar] time budget of {deadline_s:.0f}s spent after {attempted} "
                    f"requests; stopping here and keeping what was fetched")
                return _finish(frames, attempted, failures, log)
            if not first:
                time.sleep(pause_s)
            first = False
            attempted += 1
            try:
                df = parse_calendar(fetch_calendar(district, year, month, session=s, timeout=timeout),
                                    district, lookup)
            except Exception as e:  # noqa: BLE001 - one bad district must not stop the run
                failures.append(f"{district} {year}-{month:02d}: {type(e).__name__}")
                continue
            frames.append(df)
    return _finish(frames, attempted, failures, log)


def _finish(frames, attempted, failures, log) -> tuple[pd.DataFrame, int, list[str]]:
    out = (pd.concat(frames, ignore_index=True) if frames
           else pd.DataFrame(columns=["city_id", "date", "aqi", "n_stations", "stations", "district", "source"]))
    if not out.empty:
        out = out.drop_duplicates(subset=["district", "date"], keep="last")
    log(f"[epa/calendar] {len(out)} district-days from {attempted} requests, {len(failures)} failures")
    return out.reset_index(drop=True), attempted, failures
