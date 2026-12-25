"""The fetch log records when the portal was read, and nothing when it was not."""

from datetime import datetime, timezone

import pandas as pd

from airlume.pipeline import archive, fetch_log

WHEN = datetime(2026, 12, 25, 9, 35, 12, tzinfo=timezone.utc)


def _results():
    return {
        "readings": pd.DataFrame({"ts": ["2026-12-25T09:00:00Z", "2026-12-25T08:00:00Z"]}),
        "forecasts": pd.DataFrame({"issued_at": ["2026-12-25T08:00:00Z", "2026-12-25T09:00:00Z"],
                                   "source": ["punjab_epa_forecast", "open_meteo_cams_forecast"]}),
    }


def test_one_line_per_run(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    path = fetch_log.record(_results(), WHEN)
    fetch_log.record(_results(), WHEN)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] + "\n" == fetch_log.HEADER and len(lines) == 3
    assert lines[1] == "2026-12-25T09:35:12Z,2026-12-25T09:00:00Z,2026-12-25T08:00:00Z,2,punjab_epa"


def test_nothing_without_station_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ARCHIVE", tmp_path)
    assert fetch_log.record({}, WHEN) is None
    assert not list(tmp_path.rglob("*.csv"))
