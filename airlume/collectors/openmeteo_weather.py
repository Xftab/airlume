"""Open-Meteo Previous Runs API: the weather forecast the AQI forecast uses (18 Dec 2026).

No key; CC BY 4.0. For every hour we keep the value the weather model run TWO DAYS EARLIER
forecast for that hour (the `_previous_day2` variables). That run existed at least a day before
any origin we forecast from (leads up to 24 h), so using it as an input is not looking ahead, and
the forecast served in the app uses exactly the same input it was scored with
(docs/research/forecast-met-2026-12-18.md).

Because the API serves past hours too, a run that missed a day fills the gap on the next run:
unlike the portal, nothing here is lost when the laptop sleeps.

Values are stored at the precision the forecast was scored on (temperature and wind to 0.1,
direction to 10 degrees, sunlight to 10 W/m2, humidity, cloud and 80 m wind to whole units).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

ENDPOINT = "https://previous-runs-api.open-meteo.com/v1/forecast"
POINT = (31.55, 74.34)          # the point the scored file was fetched for (grid cell 31.529 N, 74.390 E)
SOURCE = "open_meteo_previous_day2"
VARS = {  # api name -> (archive column, rounding step)
    "temperature_2m": ("t2m", 0.1), "relative_humidity_2m": ("rh", 1), "wind_speed_10m": ("ws10", 0.1),
    "wind_direction_10m": ("wd", 10), "precipitation": ("precip", 0.1), "cloud_cover": ("cloud", 1),
    "wind_speed_80m": ("ws80", 1), "shortwave_radiation": ("sw", 10),
}


def params(start: date, end: date, lat: float = POINT[0], lon: float = POINT[1]) -> dict:
    return {"latitude": lat, "longitude": lon, "start_date": start.isoformat(), "end_date": end.isoformat(),
            "timezone": "GMT", "models": "best_match",
            "hourly": ",".join(f"{v}_previous_day2" for v in VARS)}


def fetch(past_days: int = 7, ahead_days: int = 1, session: requests.Session | None = None,
          timeout: int = 30, today: date | None = None) -> pd.DataFrame:
    t = today or datetime.now(timezone.utc).date()
    s = session or requests.Session()
    r = s.get(ENDPOINT, params=params(t - timedelta(days=past_days), t + timedelta(days=ahead_days)), timeout=timeout)
    r.raise_for_status()
    return parse(r.json())


def _q(x: np.ndarray, step: float) -> np.ndarray:
    # JavaScript Math.round semantics (half up), which is how the scored file was rounded.
    x = np.asarray(x, float)
    if step < 1:
        k = round(1 / step)
        return np.floor(x * k + 0.5) / k
    return np.floor(x / step + 0.5) * step


def parse(payload: dict, city_id: str = "PB-LHE") -> pd.DataFrame:
    h = payload.get("hourly") or {}
    times = h.get("time") or []
    df = pd.DataFrame({"city_id": city_id,
                       "ts": [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in times]})
    for api, (col, step) in VARS.items():
        v = h.get(f"{api}_previous_day2")
        df[col] = _q(np.array([np.nan if x is None else x for x in v], float), step) if v is not None else np.nan
    df["source"] = SOURCE
    # an hour with no forecast at all is not a row
    return df.dropna(subset=[c for c, _ in VARS.values()], how="all").reset_index(drop=True)
