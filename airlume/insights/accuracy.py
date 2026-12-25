"""The accuracy page: what has been measured about Airlume's numbers, with n (plan 6.3).

Added 11 Dec 2026. The plan's Phase 6.3 asked for an accuracy page; until now the
project's strongest results lived only in the report and in `data/eval/`. This module
reads the newest evaluation files the weekly scripts write and turns them into rows a
reader can check: what was measured, the figure, its interval where there is one, how
many cases it rests on, over what period, and which file it came from.

Nothing here is computed afresh and nothing is typed in by hand. If a file is missing
the row says so instead of showing a number, because a page about accuracy that
quotes a figure it cannot source would undo its own point.

Sources, newest file of each:
- data/eval/w1_rescore_*.json      (scripts/w1_rescore_2026_12_10.py, weekly)
- data/eval/portal_reconstruction_*.json   (scripts/portal_reconstruction_2026_12_11.py)
- docs/research/forecast-skill-*.json      (scripts/score_forecasts.py)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from airlume.config import ROOT


@dataclass(frozen=True)
class AccuracyRow:
    measured: str
    figure: str
    n: str
    period: str
    source: str


def _newest(directory: Path, pattern: str) -> Path | None:
    files = sorted(directory.glob(pattern))
    return files[-1] if files else None


def _load(path: Path | None) -> dict | None:
    if path is None:
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _span(s) -> str:
    try:
        return f"{str(s[0])[:10]} to {str(s[1])[:10]}"
    except (TypeError, IndexError):
        return "-"


def _ci(v) -> str:
    try:
        return f" (95% CI {v[0]:.2f} to {v[1]:.2f})"
    except (TypeError, IndexError, ValueError):
        return ""


def w1_rows(d: dict | None, source: str) -> list[AccuracyRow]:
    if not d:
        return [AccuracyRow("Station AQI reconstruction (W1)", "not yet scored on this machine", "-", "-",
                            "run scripts/w1_rescore_2026_12_10.py")]
    rows = []
    w = d.get("W1_portal_rule") or {}
    if w.get("n"):
        rows.append(AccuracyRow(
            "Station AQI: our calculation against the AQI the Punjab portal published (Lahore, below the 500 cap)",
            f"{w['exact_pct']:.2f}% exact{_ci(w.get('exact_ci95'))}; mean error {w['mae']:.3f}",
            f"{w['n']:,} station-hours", _span(d.get("span_pkt")), source))
    c = d.get("city_index") or {}
    if c.get("full_set_hours"):
        rows.append(AccuracyRow(
            "Lahore city AQI: rounded mean of the published station AQIs against the published city figure",
            f"{c['rounded_mean_exact']} of {c['full_set_hours']} hours exact; mean error {c['rounded_mean_mae']:.3f}",
            f"{c['full_set_hours']:,} city-hours", _span(c.get("span_pkt")), source))
        if c.get("hours_averaging_a_capped_station"):
            rows.append(AccuracyRow(
                "How often the portal's 500 cap holds the Lahore headline down",
                f"{c['pct_averaging_a_capped_station']}% of hours; in {c['hours_whose_published_band_changes']} "
                f"the published figure sits a band lower than the station estimates imply (a lower bound)",
                f"{c['hours_averaging_a_capped_station']:,} of {c['full_set_hours']:,} city-hours",
                _span(c.get("span_pkt")), source))
    return rows


def network_rows(d: dict | None, source: str) -> list[AccuracyRow]:
    if not d:
        return []
    rows = []
    w = (d.get("network_w1") or {}).get("overall") or {}
    if w.get("n"):
        nw = d["network_w1"]
        rows.append(AccuracyRow(
            "Station AQI outside Lahore (table fitted on Lahore only)",
            f"{w['exact_pct']:.2f}% exact; {w['within1']:,} of {w['n']:,} within one point",
            f"{w['n']:,} station-hours, {nw.get('stations', '?')} stations in {nw.get('cities', '?')} cities",
            _span(nw.get("span")), source))
    cm = (d.get("network_city_index_current_hour_rule") or {}).get("multi_station_hours") or {}
    if cm.get("n"):
        rows.append(AccuracyRow(
            "City AQI outside Lahore, cities with more than one station",
            f"{cm['exact']:,} of {cm['n']:,} exact", f"{cm['n']:,} city-hours", "-", source))
    dc = (d.get("daily_calendar_rounded_mean_of_hourly") or {}).get("days_scored") or {}
    if dc.get("n"):
        rows.append(AccuracyRow(
            "The portal's daily figure: rounded mean of that day's 24 hourly city AQIs",
            f"{dc['exact']:,} of {dc['n']:,} days exact", f"{dc['n']:,} district-days",
            _span(d["daily_calendar_rounded_mean_of_hourly"].get("span")), source))
    return rows


def forecast_rows(d: dict | None, source: str) -> list[AccuracyRow]:
    if not d:
        return [AccuracyRow("Airlume's 1-hour forecast against the portal's own", "not yet scored on this machine",
                            "-", "-", "run scripts/score_forecasts.py")]
    served = d.get("served_model") or "gbm"      # the model the page draws; older files name none
    for h in d.get("head_to_head") or []:
        if h.get("lead") == 1 and h.get("model") == served and h.get("issue_age_h") == 0:
            # diff is ours minus theirs, so negative is better. An interval entirely
            # below zero is better, entirely above is worse, and one that straddles
            # zero shows no difference. Calling a significantly worse forecast "not
            # distinguishable" would be the one error this page must not make.
            if h["diff_hi"] < 0:
                verdict = "better"
            elif h["diff_lo"] > 0:
                verdict = "worse"
            else:
                verdict = "not distinguishable"
            return [AccuracyRow(
                "Airlume's 1-hour Lahore forecast against the portal's own 1-hour forecast",
                f"mean error {h['model_mae']:.1f} against {h['portal_mae']:.1f}: "
                f"{abs(h['diff']):.1f} points {'lower' if h['diff'] < 0 else 'higher'} "
                f"(95% CI {h['diff_lo']:.1f} to {h['diff_hi']:.1f}), {verdict}",
                f"{h['n']:,} forecast hours on {h['days']} days", _holdout_period(d), source)]
    return []


def _holdout_period(d: dict) -> str:
    """The head-to-head covers the hold-out only, so the whole series range would mislead."""
    r = str(d.get("series_range") or "-")
    return f"hold-out days only, up to {r.split(' to ')[1][:10]}" if " to " in r else r


def accuracy_rows(root: Path = ROOT) -> list[AccuracyRow]:
    ev, rs = root / "data" / "eval", root / "docs" / "research"
    w1 = _newest(ev, "w1_rescore_*.json")
    pr = _newest(ev, "portal_reconstruction_*.json")
    fc = _newest(rs, "forecast-skill-*.json")
    rel = (lambda p: p.relative_to(root).as_posix() if p else "-")
    return (w1_rows(_load(w1), rel(w1)) + network_rows(_load(pr), rel(pr))
            + forecast_rows(_load(fc), rel(fc)))


LIMITS = (
    "Every figure is scored against the number the Punjab portal published, not against "
    "the true air: it measures how faithfully Airlume reproduces the official index. "
    "Station-hours at the portal's 500 cap are left out of the station score, because a "
    "capped number cannot be checked. The archive holds under half of all calendar hours "
    "and few nights, so no figure here describes night-time air. Station estimates above "
    "500 continue the top published band, which is validated up to the cap and assumed, "
    "not measured, beyond it."
)
