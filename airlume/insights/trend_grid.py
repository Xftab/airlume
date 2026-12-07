"""Seven-day trend grid: one cell per local day and hour.

The portal's "Trends" panel is a 7 x 24 heat grid of hourly AQI plus three numbers:
the current value and the week's maximum and minimum, each with the hour it happened.
This module builds the same thing from the archive, with three differences that are
the point of Airlume:

1. **A missing hour stays missing.** The archive holds about 45% of calendar hours (28
   Nov audit) and under-samples nights, so a grid cell with no reading is left empty
   and the share of cells with data is reported beside the picture. Nothing is
   filled, interpolated or carried forward.
2. **The numbers are the ones drawn.** Max and min are taken from the same hourly
   values the grid shows, so the headline and the picture cannot disagree.
3. **Time is Asia/Karachi**, as on the portal; the archive is UTC.

Pure functions over a DataFrame with columns `ts` (UTC) and `value` (AQI), so they are
tested without a database.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

TZ = "Asia/Karachi"


@dataclass(frozen=True)
class Extreme:
    value: float
    at: pd.Timestamp  # local time

    def label(self) -> str:
        return f"{self.value:.0f} at {self.at.strftime('%I:%M %p').lstrip('0')} on {self.at.strftime('%d %b')}"


@dataclass(frozen=True)
class TrendSummary:
    current: Extreme | None
    maximum: Extreme | None
    minimum: Extreme | None
    cells_with_data: int
    cells_expected: int          # hours elapsed in the window, up to now

    @property
    def coverage(self) -> float:
        return self.cells_with_data / self.cells_expected if self.cells_expected else 0.0


def _local_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly local-time means; one row per (local hour) that has a reading."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["local", "value"])
    d = df.dropna(subset=["value"]).copy()
    if d.empty:
        return pd.DataFrame(columns=["local", "value"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d["local"] = d["ts"].dt.tz_convert(TZ).dt.floor("h")
    return d.groupby("local", as_index=False)["value"].mean()


def build_grid(df: pd.DataFrame, now: datetime | pd.Timestamp, days: int = 7) -> pd.DataFrame:
    """Rows = local days (oldest first), columns = hours 0-23.

    Returned long, one row per cell: `day` (date), `day_label` ("Thu Nov 26"), `hour`
    (0-23), `value` (NaN where no reading), `observed` (bool). Hours after `now`
    are omitted, as on the portal, so the last day is a short row.
    """
    now_local = pd.Timestamp(now)
    now_local = now_local.tz_localize("UTC") if now_local.tzinfo is None else now_local
    now_local = now_local.tz_convert(TZ).floor("h")
    first_day = (now_local - timedelta(days=days - 1)).normalize()

    hourly = _local_hourly(df)
    by_hour = dict(zip(hourly["local"], hourly["value"]))

    rows = []
    for d in range(days):
        day = first_day + timedelta(days=d)
        for h in range(24):
            slot = day + timedelta(hours=h)
            if slot > now_local:
                break
            v = by_hour.get(slot)
            rows.append({
                "day": day.date(),
                "day_label": day.strftime("%a %b %d").replace(" 0", " "),
                "hour": h,
                "value": float(v) if v is not None else float("nan"),
                "observed": v is not None,
            })
    return pd.DataFrame(rows, columns=["day", "day_label", "hour", "value", "observed"])


def summarise(grid: pd.DataFrame) -> TrendSummary:
    """Current / max / min from the grid's own cells (same numbers as the picture)."""
    if grid is None or grid.empty:
        return TrendSummary(None, None, None, 0, 0)
    obs = grid[grid["observed"]]

    def local_ts(row) -> pd.Timestamp:
        return pd.Timestamp(row["day"]).tz_localize(TZ) + timedelta(hours=int(row["hour"]))

    def extreme(row) -> Extreme:
        return Extreme(float(row["value"]), local_ts(row))

    if obs.empty:
        return TrendSummary(None, None, None, 0, len(grid))
    cur = obs.iloc[-1]
    mx = obs.loc[obs["value"].idxmax()]
    mn = obs.loc[obs["value"].idxmin()]
    return TrendSummary(extreme(cur), extreme(mx), extreme(mn), int(len(obs)), int(len(grid)))


def same_hour_yesterday(df: pd.DataFrame, now: datetime | pd.Timestamp) -> tuple[float | None, float | None]:
    """(latest hourly value, value at the same local hour a day earlier).

    "Latest" is the most recent observed hour at or before `now`; "yesterday" is the
    observed value exactly 24 h before that hour. Either is None when not observed.
    """
    hourly = _local_hourly(df)
    if hourly.empty:
        return None, None
    now_utc = pd.Timestamp(now)
    now_utc = now_utc.tz_localize("UTC") if now_utc.tzinfo is None else now_utc
    now_local = now_utc.tz_convert(TZ)
    h = hourly[hourly["local"] <= now_local]
    if h.empty:
        return None, None
    last = h.iloc[-1]
    prev_slot = last["local"] - timedelta(days=1)
    match = hourly[hourly["local"] == prev_slot]
    return float(last["value"]), (float(match["value"].iloc[0]) if not match.empty else None)
