"""Town-wise station table and city summary (the portal's "Town-wise" panel).

Input is the latest reading per station, as `epa_network.parse_network` returns it (or
the archive's latest `readings` rows joined to the registry): columns `station_id`, `name`,
`city`, `ts` (UTC), `aqi`, `pm25`, `pm10`, `co`, `so2`, `no2`, `o3`.

Differences from the portal, on purpose:
- A station with no reading in the last `STALE_HOURS` is listed as *not reporting*, with
  the time it last reported; it is not shown with a stale value.
- A reading at the portal's ceiling (500) is flagged `at_ceiling`, so the table never
  presents a tie at 500 as a measured tie.
- "Reporting N of M" counts against the registry, not against whatever the page happens
  to list, so a station that vanishes from the page is counted as missing.
"""

from __future__ import annotations

import pandas as pd

from airlume.aqi import band_for

STALE_HOURS = 3
TZ = "Asia/Karachi"
CEILING = 500
POLLUTANTS = ["pm25", "pm10", "co", "so2", "no2", "o3"]


def _local_label(ts) -> str:
    if ts is None or pd.isna(ts):
        return "no reading"
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    t = t.tz_convert(TZ)
    return f"{t.strftime('%b')} {t.day}, {t.strftime('%I:%M %p').lstrip('0')}"


def town_table(latest: pd.DataFrame, city: str, now, expected: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per station of `city`, reporting stations first, worst AQI first.

    `expected` (the registry rows for this city: `station_id`, `name`) adds a row for each
    station that has no reading at all.
    """
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    d = latest[latest["city"].str.lower() == city.lower()].copy() if not latest.empty else latest.copy()
    if expected is not None and not expected.empty:
        have = set(d["station_id"]) if not d.empty else set()
        miss = expected[~expected["station_id"].isin(have)][["station_id", "name"]].copy()
        miss["city"] = city
        d = pd.concat([d, miss], ignore_index=True)
    if d.empty:
        return pd.DataFrame(columns=["rank", "station", "aqi", "level", *POLLUTANTS, "updated", "status", "at_ceiling"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    age_h = (now - d["ts"]).dt.total_seconds() / 3600
    d["reporting"] = d["ts"].notna() & (age_h <= STALE_HOURS) & d["aqi"].notna()
    d["status"] = d.apply(lambda r: "reporting" if r["reporting"]
                          else ("not reporting since " + _local_label(r["ts"]) if pd.notna(r["ts"]) else "never reported"), axis=1)
    d["level"] = d.apply(lambda r: band_for(int(r["aqi"])).label if r["reporting"] else "", axis=1)
    d["at_ceiling"] = d["reporting"] & (d["aqi"] >= CEILING)
    d["updated"] = d["ts"].map(_local_label)
    # Stations tied at the ceiling are ordered by our estimate when the caller supplies it
    # (`aqi_shown`), so this table and the answer card name the same worst station (25 Dec 2026).
    by = ["reporting", "aqi"] + (["aqi_shown"] if "aqi_shown" in d.columns else [])
    d = d.sort_values(by, ascending=False, na_position="last").reset_index(drop=True)
    d["rank"] = [i + 1 if rep else None for i, rep in enumerate(d["reporting"])]
    out = d.rename(columns={"name": "station"})
    for p in POLLUTANTS:
        if p not in out.columns:
            out[p] = None
    # a non-reporting station shows no stale concentrations either
    out.loc[~out["reporting"], ["aqi", *POLLUTANTS]] = None
    return out[["rank", "station", "aqi", "level", *POLLUTANTS, "updated", "status", "at_ceiling"]]


def reporting_count(latest: pd.DataFrame, city: str, now, expected_n: int | None = None) -> tuple[int, int]:
    """(reporting, expected) for a city. `expected_n` is the registry count when known."""
    t = town_table(latest, city, now)
    rep = int((t["status"] == "reporting").sum()) if not t.empty else 0
    return rep, (expected_n if expected_n is not None else len(t))


def city_summary(latest: pd.DataFrame, now, registry: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per city: stations reporting of expected, worst and mean station AQI.

    The portal publishes its own city figure; this is derived from the stations shown and
    labelled as such. `worst` is the highest station AQI (it may be at the ceiling).
    """
    cities = sorted(set(latest["city"]) | (set(registry["city"]) if registry is not None else set()))
    rows = []
    for c in cities:
        exp_n = int((registry["city"].str.lower() == c.lower()).sum()) if registry is not None else None
        t = town_table(latest, c, now)
        rep = t[t["status"] == "reporting"]
        rows.append({
            "city": c,
            "reporting": len(rep),
            "expected": exp_n if exp_n is not None else len(t),
            "worst": int(rep["aqi"].max()) if len(rep) else None,
            "mean": round(float(rep["aqi"].mean())) if len(rep) else None,
            "stations_at_ceiling": int(rep["at_ceiling"].sum()) if len(rep) else 0,
        })
    out = pd.DataFrame(rows).sort_values(["worst"], ascending=False, na_position="last").reset_index(drop=True)
    out["rank"] = [i + 1 if pd.notna(w) else None for i, w in enumerate(out["worst"])]
    out["level"] = out["worst"].map(lambda w: band_for(int(w)).label if pd.notna(w) else "")
    return out[["rank", "city", "worst", "level", "mean", "reporting", "expected", "stations_at_ceiling"]]


def network_latest(store, registry: pd.DataFrame) -> pd.DataFrame:
    """Latest stored reading for every registry station, joined to its name, city and place.

    `store` is a `pipeline.store.Store`; `registry` is `epa_network.load_network_registry()`.
    A station with no stored reading is simply absent here; `town_table(..., expected=)`
    adds it back as "never reported".
    """
    ids = registry["station_id"].tolist()
    got = store.latest_station_values(ids)
    if got is None or got.empty:
        return pd.DataFrame(columns=["station_id", "name", "city", "lat", "lon", "ts", "aqi", *POLLUTANTS])
    keep = [c for c in ["station_id", "ts", "aqi", *POLLUTANTS] if c in got.columns]
    return got[keep].merge(registry[["station_id", "name", "city", "lat", "lon"]], on="station_id", how="left")
