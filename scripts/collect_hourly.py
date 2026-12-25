"""Hourly collection job (Phase 1).  Run by GitHub Actions and by hand:

    python scripts/collect_hourly.py            # EPA Lahore + districts, Open-Meteo Lahore
    python scripts/collect_hourly.py --dry-run  # fetch and parse, write nothing

Writes to the CSV archive (data/archive/, committed) and the local DuckDB cache.
Each source is independent: one failure never blocks the others.  Exit code is
non-zero only if *every* source failed.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from airlume.collectors import epa, openmeteo, openmeteo_weather  # noqa: E402
from airlume.pipeline import archive, fetch_log  # noqa: E402
from airlume.pipeline.registry import Registry  # noqa: E402
from airlume.pipeline.store import Store  # noqa: E402

LAHORE = (31.52, 74.33)


def run(dry_run: bool = False) -> int:
    reg = Registry.load()
    ok = 0
    results: dict[str, pd.DataFrame] = {}
    portal_read_at = datetime.now(timezone.utc)   # for the fetch log, taken before the request

    # 1. Punjab EPA, Lahore stations
    try:
        html = epa.fetch_lahore_html()
        epa.UNMATCHED_STATIONS.clear()
        df = epa.parse_lahore(html)
        via = "snapshot" if "lat" in df.columns else "html table"
        print(f"[epa/lahore] {len(df)} station rows (via {via})")
        if epa.UNMATCHED_STATIONS:
            # Never let a station disappear from the dataset without a word.
            print(f"[epa/lahore] station labels not in STATION_MAP: {epa.UNMATCHED_STATIONS}")
        if df.empty:
            raw = Path("data/raw") / f"lahore_empty_{datetime.now(timezone.utc):%Y%m%dT%H%M}Z.html"
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_text(html, encoding="utf-8")
            print(f"[epa/lahore] parser found nothing; raw page saved to {raw}")
        else:
            results["readings"] = df
            ok += 1
        trend = epa.parse_lahore_trend(html)
        print(f"[epa/lahore-trend] {len(trend)} city-hours (last 7 days)")
        if not trend.empty:
            results["city_hourly"] = pd.concat([results.get("city_hourly", pd.DataFrame()), trend], ignore_index=True)
        fc = epa.parse_lahore_forecast(html)
        print(f"[epa/lahore-forecast] {len(fc)} forecast hours")
        if not fc.empty:
            results["forecasts"] = fc
    except Exception:
        print("[epa/lahore] FAILED"); traceback.print_exc()

    # 2. Punjab EPA, district ranking
    try:
        lookup = {c.name.lower(): c.city_id for c in reg.cities}
        df = epa.parse_home_html(epa.fetch_home_html(), lookup)
        print(f"[epa/districts] {len(df)} district rows")
        if epa.UNMATCHED:
            print(f"[epa/districts] names on the page not in the registry: {epa.UNMATCHED}")
        absent = [c.name for c in reg.cities if c.province == "Punjab" and c.city_id not in set(df.city_id)]
        if absent:
            print(f"[epa/districts] registry districts not on the page today: {absent}")
        if not df.empty:
            # append: the Lahore 7-day trend from step 1 is already in results["city_hourly"]
            results["city_hourly"] = pd.concat([results.get("city_hourly", pd.DataFrame()), df], ignore_index=True)
            ok += 1
    except Exception:
        print("[epa/districts] FAILED"); traceback.print_exc()

    # 3. Open-Meteo CAMS for Lahore (validation series, C4)
    try:
        om = openmeteo.fetch_hourly(*LAHORE, past_days=1, forecast_days=1)
        om = om[om["ts"] <= datetime.now(timezone.utc)]
        om = om.assign(city_id="PB-LHE", n_stations=None)
        print(f"[open-meteo/lahore] {len(om)} hourly rows")
        prev = results.get("city_hourly", pd.DataFrame())
        results["city_hourly"] = pd.concat([prev, om[archive.COLS["city_hourly"]]], ignore_index=True)
        # CAMS also gives a forecast for the next 24 h: keep it, labelled, for the scorecard (C5).
        fut = openmeteo.fetch_hourly(*LAHORE, past_days=0, forecast_days=2)
        fut = fut[fut["ts"] > datetime.now(timezone.utc)].head(24)
        if not fut.empty:
            cams_fc = pd.DataFrame({"city_id": "PB-LHE", "issued_at": datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0),
                                    "target_ts": fut["ts"], "aqi": fut["aqi"].round().astype("Int64"), "source": "open_meteo_cams_forecast"})
            results["forecasts"] = pd.concat([results.get("forecasts", pd.DataFrame()), cams_fc.dropna(subset=["aqi"])], ignore_index=True)
        ok += 1
    except Exception:
        print("[open-meteo] FAILED"); traceback.print_exc()

    # 4. 18 Dec 2026: the weather forecast the AQI forecast is fitted on (Open-Meteo Previous
    #    Runs API, the run two days earlier for each hour). The last 7 days and the next day are
    #    asked for every time, so a missed run heals itself on the next one. A failure here never
    #    counts against the other sources.
    try:
        wx = openmeteo_weather.fetch(past_days=7, ahead_days=1)
        print(f"[open-meteo/weather] {len(wx)} hourly rows (previous_day2)")
        if not wx.empty:
            results["weather_forecast"] = wx
    except Exception:
        print("[open-meteo/weather] FAILED"); traceback.print_exc()

    if dry_run:
        for k, v in results.items():
            print(f"\n== {k} ==\n{v.head(15).to_string()}")
        return 0 if ok else 1

    # The CSV archive is the record. The local DuckDB file is a convenience cache and may be
    # locked by another process; that is not a failure.
    for table, df in results.items():
        touched = archive.export(table, df)
        print(f"[{table}] {len(df)} rows -> archive: {[str(p.relative_to(archive.ROOT)) for p in touched]}")
    try:
        fetch_log.record(results, portal_read_at)
    except Exception as e:   # the log must never cost a reading
        print(f"[fetch-log] skipped ({type(e).__name__})")
    try:
        store = Store()
        for table, df in results.items():
            up = {"readings": store.upsert_readings, "city_hourly": store.upsert_city_hourly,
                  "forecasts": store.upsert_forecasts}.get(table)
            if up is not None:          # weather_forecast lives in the CSV archive only
                up(df)
        print(f"[db] {store.counts()}")
        store.close()
    except Exception as e:  # e.g. file locked
        print(f"[db] skipped ({type(e).__name__}); archive is up to date")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    sys.exit(run(ap.parse_args().dry_run))
