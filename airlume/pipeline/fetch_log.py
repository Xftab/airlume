"""When the portal was actually read (24 Dec 2026).

The archive keeps the hour the portal stamps on a reading, not the moment the collector saw
it. The forecast comparison needs the second: a portal forecast stamped 14:00 that was first
seen at 14:35 was not available at 14:00. One line per successful portal read is appended to
data/archive/fetch_log/punjab_epa/<month>.csv. Append only, so the union merge in
.gitattributes keeps both sides if two machines write.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from airlume.pipeline import archive

HEADER = "fetched_at,latest_station_ts,latest_forecast_issued_at,station_rows,source\n"


def _latest(df: pd.DataFrame | None, column: str) -> str:
    if df is None or df.empty or column not in df.columns:
        return ""
    value = pd.to_datetime(df[column], utc=True, errors="coerce").max()
    return "" if pd.isna(value) else value.strftime("%Y-%m-%dT%H:%M:%SZ")


def record(results: dict[str, pd.DataFrame], fetched_at: datetime | None = None) -> Path | None:
    """Append one line for this run. Returns None when no portal station rows were read."""
    readings = results.get("readings")
    if readings is None or readings.empty:
        return None
    now = (fetched_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    forecasts = results.get("forecasts")
    if forecasts is not None and "source" in forecasts.columns:
        forecasts = forecasts[forecasts["source"] == "punjab_epa_forecast"]
    path = archive.ARCHIVE / "fetch_log" / "punjab_epa" / f"{now:%Y-%m}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as fh:
        if new:
            fh.write(HEADER)
        fh.write(f"{now:%Y-%m-%dT%H:%M:%SZ},{_latest(readings, 'ts')},"
                 f"{_latest(forecasts, 'issued_at')},{len(readings)},punjab_epa\n")
    return path
