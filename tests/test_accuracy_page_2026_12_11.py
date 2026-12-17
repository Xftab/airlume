"""The accuracy page reads its figures from evaluation files and never invents one (plan 6.3)."""
from __future__ import annotations

import json

from airlume.insights import accuracy


def _write(root, rel, obj):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj), encoding="utf-8")


def test_missing_files_say_so_instead_of_showing_a_number(tmp_path):
    rows = accuracy.accuracy_rows(tmp_path)
    assert rows and all("not yet scored" in r.figure for r in rows)


def test_rows_carry_the_figures_and_the_file_they_came_from(tmp_path):
    _write(tmp_path, "data/eval/w1_rescore_2026-12-10.json", {"span_pkt": ["2026-10-17", "2026-12-10"],
           "W1_portal_rule": {"n": 5106, "exact_pct": 99.75, "exact_ci95": [99.58, 99.89], "mae": 0.008},
           "city_index": {"full_set_hours": 435, "rounded_mean_exact": 435, "rounded_mean_mae": 0.0,
                          "span_pkt": ["2026-10-17", "2026-12-10"], "hours_averaging_a_capped_station": 181,
                          "pct_averaging_a_capped_station": 41.6, "hours_whose_published_band_changes": 19}})
    _write(tmp_path, "data/eval/w1_rescore_2026-12-11.json", {"span_pkt": ["2026-10-17", "2026-12-11"],
           "W1_portal_rule": {"n": 5148, "exact_pct": 99.75, "exact_ci95": [99.58, 99.89], "mae": 0.008}})
    _write(tmp_path, "docs/research/forecast-skill-2026-12-03.json", {"series_range": "08 Oct to 02 Dec",
           "head_to_head": [{"lead": 1, "model": "gbm", "issue_age_h": 0, "n": 261, "days": 33,
                             "model_mae": 17.9, "portal_mae": 29.8, "diff": -11.9, "diff_lo": -16.4, "diff_hi": -7.3}]})
    rows = accuracy.accuracy_rows(tmp_path)
    text = " | ".join(f"{r.figure} {r.n} {r.source}" for r in rows)
    assert "5,148 station-hours" in text                       # the newest W1 file wins
    assert "w1_rescore_2026-12-11.json" in text
    assert "11.9 points lower" in text and "better" in text
    assert "forecast-skill-2026-12-03.json" in text


def test_a_forecast_whose_interval_crosses_zero_is_not_called_better(tmp_path):
    _write(tmp_path, "docs/research/forecast-skill-2026-12-03.json", {"head_to_head": [
        {"lead": 1, "model": "gbm", "issue_age_h": 0, "n": 50, "days": 5,
         "model_mae": 20, "portal_mae": 22, "diff": -2, "diff_lo": -6, "diff_hi": 1.5}]})
    row = accuracy.forecast_rows(json.loads((tmp_path / "docs/research/forecast-skill-2026-12-03.json").read_text()), "f")[0]
    assert "not distinguishable" in row.figure


def test_a_corrupt_file_is_treated_as_missing(tmp_path):
    p = tmp_path / "data/eval/w1_rescore_2026-12-10.json"
    p.parent.mkdir(parents=True)
    p.write_text("{not json", encoding="utf-8")
    assert "not yet scored" in accuracy.accuracy_rows(tmp_path)[0].figure
