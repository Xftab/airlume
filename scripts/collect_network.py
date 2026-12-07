"""Collect every non-Lahore station on the Punjab EPA portal (all-city table).

    python scripts/collect_network.py                 # fetch, parse, write the archive
    python scripts/collect_network.py --dry-run       # fetch and parse, write nothing
    python scripts/collect_network.py --from-file P   # replay a saved page or snapshot
    python scripts/collect_network.py --force         # ignore the once-an-hour guard

Reads the home page's embedded station list (`airlume/collectors/epa_network.py`), once
per run, with the project's User-Agent, and writes the `readings` table of the CSV archive
under source `punjab_epa`. Lahore stays with scripts/collect_hourly.py. Reports stations
that are new, absent, renamed or moved against data/registry/stations_network.csv; never
drops one silently, and records every run in the daily presence log
(data/archive/station_presence/) so that a station leaving the page is a dated fact and
not an anecdote.

Built for an unattended hourly task, so the failures that matter are the quiet ones:

* The page shape changes. Nothing parses -> the page is saved to data/raw with a
  timestamp and the run exits 1 without writing. A page that parses but holds far fewer
  stations than the registry expects is written (the readings are real) and shouted about.
* A fetch fails. One line naming the error, exit 1, no traceback into the task log.
* A station has no coordinates, or a null pollutant. Written blank and reported. Nothing
  is interpolated, carried over from the last hour, or copied from the registry: the
  project rule is that missing stays missing.
* A station is at the portal's 500 ceiling. Written as 500, flagged in the run report.
  The above-ceiling extrapolation in `aqi.aqi_estimate` is for display and is never
  stored as if it were published.
* The same (station, hour) appears twice. Collapsed deterministically to the record with
  more published numbers, and the ids are named.
* A timestamp arrives naive, or in local time. Read as UTC, which is what the portal has
  always meant, but refused if that puts the reading in the future, because a reading
  stored five hours off is worse than one not stored.
* The run starts twice in the same hour. A lock file stops two overlapping runs, and the
  once-an-hour guard skips the second fetch (exit 0, nothing written): the portal serves
  one reading an hour, so a second fetch adds no data and only costs the portal a request.
  The archive's own (station, ts, source) key means a forced re-run is still harmless.

Size: about 63 stations x 24 hours is roughly 1,500 rows a day. Check the archive's growth
after a week before leaving it scheduled (the repository is public).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from airlume.collectors import epa, epa_network  # noqa: E402
from airlume.pipeline import archive  # noqa: E402

RAW = Path("data/raw")
LOCK = RAW / ".collect_network.lock"
STAMP = RAW / ".collect_network.hour"
LOCK_STALE_S = 30 * 60          # a lock older than this is a crashed run, not a live one


# --------------------------------------------------------------------------
# Running twice in the same hour
# --------------------------------------------------------------------------

def acquire_lock(path: Path = LOCK, now: float | None = None) -> bool:
    """True if this process now holds the lock. Atomic; clears a stale lock."""
    now = time.time() if now is None else now
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        try:
            age = now - path.stat().st_mtime
        except OSError:
            return False
        if age < LOCK_STALE_S:
            return False
        print(f"[epa/network] clearing a stale lock ({age / 60:.0f} min old)")
        try:
            path.unlink()
        except OSError:
            return False
        return acquire_lock(path, now)
    with os.fdopen(fd, "w") as f:
        f.write(f"{os.getpid()} {datetime.fromtimestamp(now, timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n")
    return True


def release_lock(path: Path = LOCK) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _hour_key(now: datetime) -> str:
    return f"{now.astimezone(timezone.utc):%Y-%m-%dT%H}"


def already_ran_this_hour(now: datetime, path: Path = STAMP) -> bool:
    try:
        return path.read_text(encoding="utf-8").strip() == _hour_key(now)
    except OSError:
        return False


def mark_ran(now: datetime, path: Path = STAMP) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_hour_key(now) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# The run
# --------------------------------------------------------------------------

def load_page(from_file: Path | None) -> str:
    """The page HTML: fetched, or replayed from a saved page or snapshot JSON."""
    if from_file is None:
        return epa.fetch_home_html()
    text = Path(from_file).read_text(encoding="utf-8")
    if from_file.suffix.lower() == ".json":
        records = epa_network.records_from_snapshot(json.loads(text))
        return ("<html><script>window.owmMapData = "
                + json.dumps({"stations": records, "aqiRanges": [], "windData": {}})
                + ";</script></html>")
    return text


def report(notes: dict, rec: dict, stale: list[str], registry_n: int) -> None:
    print(f"[epa/network] {notes['stations']} stations in {notes['cities']} cities "
          f"from {notes['records']} page records "
          f"(registry holds {registry_n} non-Lahore stations; {notes['lahore_skipped']} Lahore rows left to collect_hourly)")
    for key, label in (
        ("bad_station_id", "records with an unusable station id, dropped"),
        ("bad_timestamp", "records with an unusable timestamp, dropped (never shifted)"),
        ("duplicate_hours", "same (station, hour) published twice, collapsed to the fuller record"),
        ("off_hour", "timestamps not on the hour, written as published (not rounded)"),
        ("missing_coords", "published without coordinates, written blank (not taken from the registry)"),
        ("at_ceiling", "at the portal's 500 ceiling, written as 500 (no estimate stored)"),
    ):
        if notes.get(key):
            print(f"[epa/network] {label}: {notes[key]}")
    for key, label in (("new", "on the page, not in the registry"),
                       ("absent", "in the registry, not on the page today"),
                       ("renamed", "renamed on the page"),
                       ("moved", "moved against the registry"),
                       ("no_coords", "no coordinates today")):
        if rec.get(key):
            print(f"[epa/network] {label}: {rec[key]}")
    if stale:
        shown = stale[:10] + ([f"... and {len(stale) - 10} more"] if len(stale) > 10 else [])
        print(f"[epa/network] {len(stale)} station(s) not reporting a fresh hour "
              f"(each value kept under its own hour, none restamped): {shown}")


def run(dry_run: bool = False, from_file: Path | None = None, force: bool = False,
        now: datetime | None = None) -> int:
    now = datetime.now(timezone.utc) if now is None else now
    live = from_file is None

    if live and not force and already_ran_this_hour(now):
        print(f"[epa/network] already collected {_hour_key(now)}Z; the portal serves one "
              f"reading an hour, so nothing to fetch. Use --force to override.")
        return 0
    if live and not acquire_lock():
        print("[epa/network] another run holds the lock; exiting without fetching.")
        return 0
    try:
        try:
            html = load_page(from_file)
        except Exception as e:                     # requests, DNS, TLS, a missing file
            print(f"[epa/network] fetch FAILED: {type(e).__name__}: {e}")
            return 1

        df, notes = epa_network.parse_network_report(html, now=pd.Timestamp(now))
        reg = epa_network.load_network_registry()

        if df.empty:
            raw = RAW / f"network_empty_{now:%Y%m%dT%H%M}Z.html"
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_text(html, encoding="utf-8")
            print(f"[epa/network] parser found nothing in {len(html)} bytes; "
                  f"raw page saved to {raw}. Nothing written.")
            return 1

        rec = epa_network.reconcile(df, reg)
        stale = epa_network.stale_stations(df, pd.Timestamp(now))
        report(notes, rec, stale, len(reg))
        if notes["stations"] < 0.5 * len(reg):
            print(f"[epa/network] WARNING: the page published {notes['stations']} of the "
                  f"{len(reg)} stations the registry expects. Readings written, shape suspect: "
                  f"check the page before trusting today's coverage.")

        presence = epa_network.presence_rows(df, reg, now=pd.Timestamp(now))

        if dry_run:
            print(df.head(10).to_string())
            print(f"[dry-run] {len(presence)} presence rows "
                  f"({int(presence['published'].sum())} published) would be logged; nothing written.")
            return 0

        touched = archive.export("readings", df)
        print(f"[readings] {len(df)} rows -> archive: {[str(p.relative_to(archive.ROOT)) for p in touched]}")
        ptouched = epa_network.write_presence(presence)
        print(f"[presence] {len(presence)} rows ({int(presence['published'].sum())} published) "
              f"-> {[str(p.relative_to(archive.ROOT)) for p in ptouched]}")
        if live:
            mark_ran(now)
        return 0
    finally:
        if live:
            release_lock()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="fetch and parse, write nothing")
    ap.add_argument("--from-file", type=Path, help="replay a saved page (.html) or snapshot (.json)")
    ap.add_argument("--force", action="store_true", help="ignore the once-an-hour guard")
    ap.add_argument("--now", help="UTC clock to judge the page against, for replaying a "
                                  "saved snapshot (e.g. 2026-12-03T01:20Z)")
    a = ap.parse_args()
    clock = pd.Timestamp(a.now, tz="UTC").to_pydatetime() if a.now else None
    sys.exit(run(dry_run=a.dry_run, from_file=a.from_file, force=a.force, now=clock))
