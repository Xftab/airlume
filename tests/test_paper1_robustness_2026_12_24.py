"""The pieces of scripts/paper1_robustness_2026_12_24.py that carry the paper's numbers."""
from __future__ import annotations

import pandas as pd

from scripts import paper1_robustness_2026_12_24 as R


def test_ties_are_found_and_only_even_floors_test_the_rounding():
    assert R.is_tie(5, 2) == (True, True)        # 2.5: half-up 3, half-even 2
    assert R.is_tie(7, 2) == (True, False)       # 3.5: both give 4
    assert R.is_tie(10, 4) == (True, True)
    assert R.is_tie(6, 2) == (False, False)
    assert R.is_tie(7, 3) == (False, False)


def test_day_bootstrap_counts_days_and_brackets_the_share():
    days = [1, 1, 1, 2, 2, 3]
    out = R.day_bootstrap([1, 1, 0, 1, 1, 1], days)
    assert (out["k"], out["n"], out["days"]) == (5, 6, 3)
    lo, hi = out["day_bootstrap95"]
    assert lo <= out["pct"] <= hi
    assert R.day_bootstrap([1, 1], [1, 2])["day_bootstrap95"] == [100.0, 100.0]


def _rows(values, start="2026-11-20 00:00", station="LHR-X"):
    ts = pd.date_range(start, periods=len(values), freq="1h", tz="UTC")
    r = pd.DataFrame({"station_id": station, "ts": ts})
    for p in R.POLLUTANTS:
        r[p] = float("nan")
    r["pm25"] = [v[0] for v in values]
    r["o3"] = [v[1] for v in values]
    return r


def test_trailing_mean_is_per_station_and_counts_held_hours():
    r = pd.concat([_rows([(10, 100), (20, 200)]), _rows([(30, 300)], station="LHR-Y")], ignore_index=True)
    means, counts = R.trailing_means(r, 8)
    assert means.o3.tolist() == [100, 150, 300]
    assert counts.o3.tolist() == [1, 2, 1]


def test_averaging_rival_differs_from_pm_only_when_the_average_gas_is_higher():
    r = _rows([(10, 250), (10, 10)])             # second hour: hourly ozone low, 8-h mean 130
    rival = R.rival_frame(r, 8, ("o3",), 0.0)
    assert rival.iloc[1] > R.predict(r.iloc[1])
    assert R.rival_frame(r, 8, ("o3",), 0.75).isna().all()   # two of eight hours is too few


def test_paths_and_cut_are_portable():
    assert R.OUT.parent == R.ROOT / "data" / "eval"
    assert R.CUT == "79d1b482"
