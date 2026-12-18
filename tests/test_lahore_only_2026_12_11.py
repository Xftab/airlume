"""Lahore stays Lahore when the rest of the network arrives (11 Dec 2026).

`readings` holds the eleven Lahore stations (`LHR-*`) and, from 11 Dec 2026, every
other station on the portal (`NET-*`) under the same source, `punjab_epa`. Several
readers average every row of an hour: the served forecast's wind input, the W1 and
city-index scripts, the data-quality tab. Fed the whole network they would mix Multan
and Rawalpindi into Lahore without a word.

Two kinds of test, because the first kind alone proved too weak:

1. **Behaviour.** Build an archive holding both sets and check that the quantities the
   report quotes come out the same as they would from a Lahore-only archive. This is
   what actually protects the numbers.
2. **Structure, per call site.** Every line that reads the readings table must either
   go through `archive.load_lahore_readings()`, apply `lahore_only` on that same line,
   or be listed below with its reason. The first version of this test allowed whole
   *files* and accepted the string `lahore_only` anywhere in them; a reviewer showed
   that it passed with the app's wind input unfiltered and a new unfiltered reader
   added, so the allowlist is now keyed on the reading line itself.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airlume.forecast import serve as fserve
from airlume.pipeline import archive
from airlume.pipeline.archive import lahore_only

ROOT = Path(__file__).resolve().parents[1]

# A line reading the readings table is allowed without a Lahore filter only if the
# exact text below appears in it, with the reason it is safe.
ALLOWED_UNFILTERED = {
    's.upsert_readings(archive.load_all("readings"))':
        "loads every row into the store; every store query names its station ids",
    'r = archive.load_all("readings")':
        "scripts/rebuild_db.py rebuilds the store cache from the whole archive",
    'df = archive.load_all("readings")':
        "scripts/quality_report.py filters to the registry stations of the city asked for",
    'r = load_all("readings")':
        "scripts/score_spatial.py inner-joins to the Lahore registry stations",
    'EPA_PATH = os.path.join("data", "archive", "readings", "punjab_epa", "2026-10.csv")':
        "scripts/model_bc.py reads October 2026 only, before any network row existed",
    'RAW_TABLES = ("readings", "city_hourly", "forecasts")':
        "Experiment A is frozen; its snapshot store queries name station ids",
    'for t in RAW_TABLES:': "same, Experiment A's frozen snapshot writer",
    'frames = frames or {t: archive.load_all(t) for t in RAW_TABLES}': "same",
    'readings, city, fc = (frames[t].copy() for t in RAW_TABLES)': "same",
    'r = archive.load_all("readings")  # the network is the point here':
        "scripts/portal_reconstruction_2026_12_11.py scores the network on purpose, "
        "selecting NET-* rows by id",
    # 18 Dec 2026: added after the suite failed on GitHub HEAD (17 Dec). The revisions script reads
    # the git history of both tables on purpose and selects stations by id (LAHORE_PREFIX, NET-).
    'PATHS = ["data/archive/city_hourly/punjab_epa/", "data/archive/readings/punjab_epa/"]':
        "scripts/portal_revisions_2026_12_17.py reads git history; selects LHR-* and NET-* by id",
    '`data/archive/city_hourly/punjab_epa/` and `data/archive/readings/punjab_epa/` and':
        "same script, its docstring",
}

# Anything that pulls rows out of the readings table.
_READS = re.compile(
    r'load_all\(\s*["\']readings["\']\s*\)'                      # archive.load_all("readings")
    r'|["\']readings["\']\s*/\s*["\']punjab_epa'                 # ARCH / "readings" / "punjab_epa"
    r'|["\']readings["\']\s*,\s*["\']punjab_epa'                 # os.path.join(..., "readings", "punjab_epa")
    r'|archive/readings'                                         # a plain path or glob
    r'|RAW_TABLES')


def _reading_lines() -> list[tuple[str, int, str]]:
    """(file, line number, line) for every line that reads the readings table."""
    out = []
    for base in ("airlume", "scripts"):
        for f in sorted((ROOT / base).rglob("*.py")):
            rel = f.relative_to(ROOT).as_posix()
            if rel == "airlume/pipeline/archive.py":
                continue                      # defines the table and the loader itself
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if _READS.search(line):
                    out.append((rel, i, line.strip()))
    return out


# --- 1. behaviour ------------------------------------------------------------

def _two_city_archive(tmp_path, monkeypatch) -> None:
    """An archive of one hour: two Lahore stations and two elsewhere, wildly different."""
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    ts = pd.Timestamp("2026-12-11 07:00", tz="UTC")
    rows = [
        {"station_id": "LHR-GT", "ts": ts, "pm25": 142.22, "pm10": 190.42, "aqi": 195,
         "wind_speed": 1.0, "wind_direction": 90.0, "source": "punjab_epa"},
        {"station_id": "LHR-SHD", "ts": ts, "pm25": 71.94, "pm10": 83.33, "aqi": 146,
         "wind_speed": 1.0, "wind_direction": 90.0, "source": "punjab_epa"},
        {"station_id": "NET-186", "ts": ts, "pm25": 5.66, "pm10": 6.60, "aqi": 19,
         "wind_speed": 9.0, "wind_direction": 270.0, "source": "punjab_epa"},
        {"station_id": "NET-001", "ts": ts, "pm25": 85.56, "pm10": 205.24, "aqi": 158,
         "wind_speed": 9.0, "wind_direction": 270.0, "source": "punjab_epa"},
    ]
    archive.export("readings", pd.DataFrame(rows))


def test_the_loader_returns_lahore_and_nothing_else(tmp_path, monkeypatch):
    _two_city_archive(tmp_path, monkeypatch)
    assert sorted(archive.load_lahore_readings().station_id) == ["LHR-GT", "LHR-SHD"]
    assert len(archive.load_all("readings")) == 4        # the network rows are really there


def test_the_served_forecasts_wind_input_is_lahore_wind(tmp_path, monkeypatch):
    """The app's own expression, run against an archive holding both sets."""
    _two_city_archive(tmp_path, monkeypatch)
    clean = fserve.wind_aux(archive.load_lahore_readings())
    assert np.isclose(clean.wind_speed.iloc[0], 1.0)
    assert np.isclose(clean.wind_direction.iloc[0], 90.0)
    mixed = fserve.wind_aux(archive.load_all("readings"))
    # Two 9 m/s westerlies turn the mean right round: this is the silent error guarded.
    assert not np.isclose(mixed.wind_direction.iloc[0], 90.0)


def test_the_city_mean_of_the_hour_is_the_lahore_mean(tmp_path, monkeypatch):
    """The quantity the city index is built on must not take in other cities."""
    from airlume.aqi import city_index
    _two_city_archive(tmp_path, monkeypatch)
    assert city_index(list(archive.load_lahore_readings().aqi)) == 171      # (195+146)/2
    assert city_index(list(archive.load_all("readings").aqi)) != 171


def test_the_w1_script_scores_lahore_only(tmp_path, monkeypatch):
    """The script that produces the reported W1 figure, run on a mixed archive."""
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    ts = pd.Timestamp("2026-12-11 07:00", tz="UTC")
    rows = [{"station_id": s, "ts": ts, "pm25": pm, "pm10": None, "aqi": a,
             "aqi_computed": a, "portal_dominant": "PM25", "source": "punjab_epa"}
            for s, pm, a in (("LHR-GT", 142.22, 195), ("NET-001", 85.56, 158))]
    archive.export("readings", pd.DataFrame(rows))
    spec = importlib.util.spec_from_file_location(
        "w1_12_10", ROOT / "scripts" / "w1_rescore_2026_12_10.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod.archive, "ARCHIVE", tmp_path)
    res, d = mod.station_part()
    assert res["rows_scored"] == 1 and list(d.station_id) == ["LHR-GT"]


# --- 2. structure, per call site ---------------------------------------------

def test_lahore_only_keeps_lahore_and_nothing_else():
    ts = pd.Timestamp("2026-12-11 07:00", tz="UTC")
    df = pd.DataFrame([{"station_id": s, "ts": ts} for s in ("LHR-GT", "NET-001", "LHR-SHD")])
    assert sorted(lahore_only(df).station_id) == ["LHR-GT", "LHR-SHD"]


def test_lahore_only_leaves_empty_and_columnless_frames_alone():
    assert lahore_only(pd.DataFrame(columns=archive.COLS["readings"])).empty
    other = pd.DataFrame({"city_id": ["PB-LHE"]})
    assert lahore_only(other).equals(other)


def test_every_line_that_reads_the_readings_table_says_which_stations_it_means():
    lines = _reading_lines()
    assert lines, "the scan found nothing, so the pattern no longer matches the code"
    offenders = [f"{f}:{n}: {line}" for f, n, line in lines
                 if "load_lahore_readings" not in line
                 and "lahore_only" not in line
                 and not any(k.splitlines()[0] in line for k in ALLOWED_UNFILTERED)]
    assert not offenders, (
        "These lines read `readings` without saying which stations they mean. Use "
        "archive.load_lahore_readings(), wrap the frame in archive.lahore_only(), or add "
        f"the line to ALLOWED_UNFILTERED with its reason: {offenders}")


def test_the_allowlist_has_no_stale_entries():
    """An allowed line that no longer exists is removed, so the list cannot rot."""
    text = "\n".join(line for _, _, line in _reading_lines())
    stale = [k for k in ALLOWED_UNFILTERED if k.splitlines()[0] not in text]
    assert not stale, f"listed but no longer in the code: {stale}"


def test_the_guard_catches_a_new_unfiltered_reader(tmp_path):
    """The hole a reviewer found on 11 Dec 2026: a file-level allowlist let this pass."""
    offending = 'rows = pd.concat([pd.read_csv(f) for f in glob.glob("data/archive/readings/*/*.csv")])'
    assert _READS.search(offending)
    assert "lahore_only" not in offending and "load_lahore_readings" not in offending
    assert not any(k.splitlines()[0] in offending for k in ALLOWED_UNFILTERED)


def test_the_guard_catches_a_filter_removed_from_an_allowed_file():
    """Removing the filter from one line of an otherwise-allowed file must fail."""
    unfiltered = '    aux = fserve.wind_aux(archive.load_all("readings"))'
    assert _READS.search(unfiltered)
    assert not any(k.splitlines()[0] in unfiltered for k in ALLOWED_UNFILTERED), (
        "the app's wind input must not be allowlisted: it averages every row of an hour")
