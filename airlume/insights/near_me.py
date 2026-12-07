"""'Near me': the nearest monitored stations to a point, and nothing invented beyond them.

Design rule 6 (never show invented values for unmonitored places) applies: this returns
the nearest *measured* stations with their distance. If none is within `max_km`, it says
so and returns no value; it never interpolates an AQI for the point.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from airlume.pipeline.registry import haversine_km

# Pakistan bounds with a margin; a point outside is rejected, not clamped.
LAT_RANGE = (23.0, 37.5)
LON_RANGE = (60.0, 78.0)
DEFAULT_MAX_KM = 40.0


@dataclass(frozen=True)
class Nearby:
    station_id: str
    name: str
    city: str
    km: float
    aqi: float | None


def valid_point(lat, lon) -> bool:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return (lat == lat and lon == lon and LAT_RANGE[0] <= lat <= LAT_RANGE[1]
            and LON_RANGE[0] <= lon <= LON_RANGE[1])


def nearest_stations(lat, lon, stations: pd.DataFrame, k: int = 3, max_km: float = DEFAULT_MAX_KM) -> list[Nearby]:
    """Up to `k` stations within `max_km`, nearest first. [] if the point is invalid or none is close.

    `stations` needs `station_id`, `name`, `city`, `lat`, `lon` and optionally `aqi` (only
    currently-reporting stations should carry one).
    """
    if not valid_point(lat, lon) or stations is None or stations.empty:
        return []
    s = stations.dropna(subset=["lat", "lon"])
    out = []
    for r in s.itertuples():
        d = haversine_km(float(lat), float(lon), float(r.lat), float(r.lon))
        if d <= max_km:
            aqi = getattr(r, "aqi", None)
            out.append(Nearby(r.station_id, r.name, r.city, round(d, 1),
                              None if aqi is None or pd.isna(aqi) else float(aqi)))
    return sorted(out, key=lambda n: n.km)[:k]


def near_me_sentence(found: list[Nearby], max_km: float = DEFAULT_MAX_KM) -> str:
    if not found:
        return (f"No monitoring station within {max_km:.0f} km of this point, so there is no "
                "reading to show. Airlume does not estimate air quality for places without a monitor.")
    n = found[0]
    val = "no current reading" if n.aqi is None else f"AQI {n.aqi:.0f}"
    return f"Nearest monitor: {n.name} ({n.city}), {n.km:.1f} km away: {val}."
