"""Collect the Punjab portal's daily AQI calendar for every district (11 Dec 2026).

    python scripts/collect_calendar.py              # once a day: the last 12 months
    python scripts/collect_calendar.py --backfill   # also Oct and Nov 2025, the portal's first months
    python scripts/collect_calendar.py --dry-run    # fetch and parse, write nothing
    python scripts/collect_calendar.py --force      # ignore the once-a-day guard

Writes data/archive/city_daily/punjab_epa_calendar/<year>.csv: one row per district
per Pakistan calendar day, as published (`airlume/collectors/epa_calendar.py`).

**Not scheduled.** The endpoint refuses requests that do not come from inside the
portal's pages (403 "Request not allowed"); see `airlume/collectors/epa_calendar.py`.
It was added to collect_push.bat on the morning of 11 Dec 2026, refused on its first
run, and removed the same afternoon. Kept for the day EPA Punjab grants access: it then
does real work at most once a Pakistan calendar day, takes the October and November
2025 window until the archive holds it, and stops at a five-minute budget.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from airlume.collectors import epa_calendar  # noqa: E402
from airlume.pipeline import archive  # noqa: E402
from airlume.pipeline.registry import Registry  # noqa: E402

STAMP = Path("data/raw/.collect_calendar.day")


def _short(path: Path) -> str:
    """The path relative to the project root, or as given if it lies outside it."""
    try:
        return str(path.relative_to(archive.ROOT))
    except ValueError:
        return str(path)


def _today_key() -> str:
    return datetime.now(epa_calendar.KARACHI).strftime("%Y-%m-%d")


def _holds_launch_months(old: pd.DataFrame) -> bool:
    """True once the archive holds any day before December 2025 (the portal's first months)."""
    if old.empty or "date" not in old:
        return False
    return bool((pd.to_datetime(old["date"], errors="coerce").dt.date
                 < date(2025, 12, 1)).any())


def changed_days(old: pd.DataFrame, new: pd.DataFrame) -> list[str]:
    """Days already archived whose published AQI is different in this read."""
    if old.empty or new.empty:
        return []
    o = old[["district", "date", "aqi"]].copy()
    o["date"] = pd.to_datetime(o["date"]).dt.date
    m = o.merge(new[["district", "date", "aqi"]], on=["district", "date"], suffixes=("_was", "_now"))
    m = m[m.aqi_was.astype(float) != m.aqi_now.astype(float)]
    return [f"{r.district} {r.date}: {int(r.aqi_was)} -> {int(r.aqi_now)}" for r in m.itertuples()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    today = _today_key()
    if not a.force and not a.dry_run:
        try:
            if STAMP.read_text(encoding="utf-8").strip() == today:
                print("[epa/calendar] already collected today; nothing to do")
                return 0
        except OSError:
            pass

    old = archive.load_all("city_daily")
    now = datetime.now(epa_calendar.KARACHI)
    windows = [(now.year, now.month)]
    # The 12 months to November 2025 are the only way to reach October and November
    # 2025, the portal's first two months. Ask for that window until the archive
    # actually holds those days, not merely until one run has been attempted: a first
    # run that half-failed used to leave the gap permanent, because the test was
    # "is the archive empty?" and after a partial run it no longer was.
    if a.backfill or not _holds_launch_months(old):
        windows.append((2025, 11))

    reg = Registry.load()
    lookup = {c.name.lower(): c.city_id for c in reg.cities}
    try:
        districts = epa_calendar.fetch_districts()
    except Exception as e:  # noqa: BLE001
        print(f"[epa/calendar] could not list districts: {type(e).__name__}: {e}")
        return 1
    if not districts:
        print("[epa/calendar] the district list came back empty; page shape changed? nothing written")
        return 1

    rows, attempted, failures = epa_calendar.collect(districts, lookup, windows)
    for f in failures:
        print(f"[epa/calendar] failed: {f}")
    unmapped = sorted(set(rows.loc[rows.city_id.isna(), "district"])) if not rows.empty else []
    if unmapped:
        print(f"[epa/calendar] districts not in the registry (stored with a blank city_id): {unmapped}")
    for line in changed_days(old, rows):
        print(f"[epa/calendar] REVISED by the portal: {line}")

    if a.dry_run:
        print(rows.tail(12).to_string())
        return 0 if not rows.empty else 1
    if rows.empty:
        return 1
    touched = archive.export("city_daily", rows)
    print(f"[city_daily] {len(rows)} rows -> {[_short(p) for p in touched]}")
    # Only call the day done if most of what was attempted actually came back. The
    # count to compare against is requests attempted (districts x windows), not
    # districts: with two windows, "failures < districts" called a half-failed run a
    # success, and the once-a-day stamp then blocked any retry until tomorrow.
    if attempted and len(failures) <= attempted // 2:
        STAMP.parent.mkdir(parents=True, exist_ok=True)
        STAMP.write_text(today + "\n", encoding="utf-8")
    else:
        print(f"[epa/calendar] {len(failures)} of {attempted} requests failed; not marking "
              "today as collected, so the next hourly run retries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
