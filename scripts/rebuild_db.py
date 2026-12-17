"""Rebuild the local DuckDB cache from the committed CSV archive.
Run after a fresh clone or `git pull`:  python scripts/rebuild_db.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from airlume.pipeline import archive
from airlume.pipeline.store import Store

store = Store()
r = archive.load_all("readings")
c = archive.load_all("city_hourly")
# 11 Dec 2026: the EPD daily bulletins and the forecasts were never loaded here, so the
# on-disk cache reported 0 daily rows while the archive held about 3,000. The app was
# unaffected (it builds its own in-memory store from all four tables); scripts that
# read the on-disk cache were not. Load the same four tables the app loads.
e = archive.load_all("epd_daily")
f = archive.load_all("forecasts")
print(f"archive: {len(r)} readings, {len(c)} city rows, {len(e)} daily rows, {len(f)} forecast rows")
store.upsert_readings(r)
store.upsert_city_hourly(c)
store.upsert_epd_daily(e)
store.upsert_forecasts(f)
print(store.counts())
