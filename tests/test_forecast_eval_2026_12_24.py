"""Baselines and preregistered candidates of 24 Dec: no look-ahead, formulas, and the day gate."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airlume.forecast import evaluation_2026_12_24 as E
from scripts import forecast_prereg_2026_12_25 as P

H = pd.Timedelta(hours=1)


def world(seed=0, hours=24 * 30):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-11-01", periods=hours, freq="h", tz="UTC")
    s = pd.Series(250 + np.cumsum(rng.normal(0, 8, hours)), index=idx)
    issues = idx[::3]
    portal = {(i, i + h * H): float(s.get(i, 250) + rng.normal(5, 20)) for i in issues for h in (1, 3, 6)}
    return s, portal, issues


def scramble(s, portal, cut):
    s2 = s.copy()
    s2[s2.index > cut] = 999.0 - np.arange((s2.index > cut).sum()) % 7 * 50
    return s2, {k: (v if k[0] <= cut else -500.0) for k, v in portal.items()}


@pytest.mark.parametrize("lead", [1, 3, 6])
def test_no_look_ahead_in_bias_and_volatility(lead):
    s, portal, issues = world()
    cut = s.index[500]
    s2, portal2 = scramble(s, portal, cut)
    origins = s.index[300:501]
    for days in (3, 14):
        np.testing.assert_array_equal(E.trailing_bias(s, portal, issues, origins, lead, days),
                                      E.trailing_bias(s2, portal2, issues, origins, lead, days))
    for hours, how in P.MEASURES.values():
        np.testing.assert_array_equal(E.volatility(s, origins, hours, how), E.volatility(s2, origins, hours, how))


def test_recalibrated_portal_is_fitted_on_earlier_targets_only():
    s, portal, issues = world()
    start = pd.Timestamp("2026-11-20", tz="Asia/Karachi").tz_convert("UTC")
    origins = pd.DatetimeIndex([i for i in issues if i >= start][:20])
    rows = pd.DataFrame({"origin": origins, "fold": 0, "last": s.reindex(origins).to_numpy(),
                         "portal0": [portal[(i, i + 3 * H)] for i in origins]})
    a = E.recalibrated_portal(rows, s, portal, issues, 3)
    first_day = pd.Timestamp("2026-11-20", tz="Asia/Karachi").tz_convert("UTC")
    s2 = s.copy(); s2[s2.index >= first_day] = 0.0          # every value from the test day on
    later = {k: (-1.0 if k[0] >= first_day else v) for k, v in portal.items()}
    b = E.recalibrated_portal(rows, s2, later, issues, 3)
    assert a.notna().all()
    np.testing.assert_allclose(a, b)


def test_formulas():
    out = E.blend([100.0, 100.0], [200.0, np.nan], np.array([10.0, 0.0]), 0.3)
    np.testing.assert_allclose(out, [127.0, 100.0])
    lo, hi = E.widen([80, 80, 80], [120, 120, 120], [5.0, 170.0, np.nan], 0.5, 17.0)
    np.testing.assert_allclose(lo, [80, 60, 80])            # factor 1, factor capped at 4**0.5 = 2, unknown
    np.testing.assert_allclose(hi, [120, 140, 120])
    np.testing.assert_allclose(E.interval_score([10, 10], [20, 20], [15, 25]), [10, 60])
    r = pd.DataFrame({"last": [200, 200, 200, 400], "actual": [350, 350, 200, 350], "f": [320, 100, 310, 350]})
    assert E.onsets(r, "f") == {"onsets": 2, "caught": 1, "calls": 2, "false_calls": 1}


def test_window_needs_complete_days_from_26_dec():
    idx = pd.date_range("2026-12-01", "2027-01-31", freq="h", tz="UTC")
    s = pd.Series(1.0, index=idx)
    assert P.available_days(s[:"2026-12-25 18:00"]) == []
    # 22 Jan is the 28th day; its last 6 h target is 23 Jan 05:00 PKT = 23 Jan 00:00 UTC
    assert len(P.available_days(s[:"2027-01-22 23:00"])) == 27
    days = P.available_days(s[:"2027-01-23 00:00"])
    assert len(days) == 28 and days[0] == P.START_DAY and days[-1] == pd.Timestamp("2027-01-22")
    assert P.available_days(s) == days                      # fixed window: no optional stopping


def test_scorer_refuses_without_enough_days(monkeypatch, capsys):
    s = pd.Series(1.0, index=pd.date_range("2026-12-01", "2026-12-24 13:00", freq="h", tz="UTC"))
    monkeypatch.setattr(P, "load_city", lambda city: s)
    monkeypatch.setattr(P, "inputs", lambda end: pytest.fail("must not score"))
    assert P.main([]) == 2
    assert "Not enough days" in capsys.readouterr().out


def test_frozen_parameters_match_development_record():
    chosen = json.loads(Path(P.DEV_JSON).read_text(encoding="utf-8"))["chosen"]
    assert chosen == P.FROZEN
    assert P.DEV_END < pd.Timestamp("2026-12-02T19:00Z")    # before 3 Dec PKT
