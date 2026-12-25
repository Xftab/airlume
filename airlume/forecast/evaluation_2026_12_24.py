"""Baselines and candidate adjustments for the forecast evaluation of 24 Dec 2026.

Nothing here is served. The frozen models in models.py / models_met.py are not changed.
Every function uses, for an origin t, only values observed at or before t (tests/
test_forecast_eval_2026_12_24.py). Portal issues are trusted to exist at their issue stamp.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from airlume.forecast.models import as_grid

H = pd.Timedelta(hours=1)
ALPHA = 0.20
SMOG = 301


def recalibrated_portal(rows: pd.DataFrame, series: pd.Series, portal: dict, issues, lead: int) -> pd.Series:
    """Walk-forward median regression of (actual - last) on (portal - last).

    `rows`: one lead, columns origin, fold, last, portal0. Each fold is fitted only on portal
    issues whose target hour is earlier than the first Karachi day of that fold's rows.
    """
    from sklearn.linear_model import QuantileRegressor
    g = as_grid(series)
    o = pd.DatetimeIndex(pd.to_datetime(issues, utc=True))
    pool = pd.DataFrame({"origin": o, "portal": [portal.get((i, i + lead * H), np.nan) for i in o],
                         "last": g.reindex(o).to_numpy(), "actual": g.reindex(o + lead * H).to_numpy()}).dropna()
    out = pd.Series(np.nan, index=rows.index)
    r = rows.dropna(subset=["portal0", "last"])
    for _, part in r.groupby("fold"):
        start = part.origin.min().tz_convert("Asia/Karachi").normalize()
        tr = pool[pool.origin + lead * H < start]
        if len(tr) < 30:
            continue
        m = QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs")
        m.fit((tr.portal - tr["last"]).to_numpy()[:, None], (tr.actual - tr["last"]).to_numpy())
        out.loc[part.index] = part["last"] + m.predict((part.portal0 - part["last"]).to_numpy()[:, None])
    return out


def trailing_bias(series: pd.Series, portal: dict, issues, origins, lead: int, window_days: int,
                  min_n: int = 24) -> np.ndarray:
    """Median of (portal - actual) at this lead over issues whose target lies in (t - window, t].
    0 when fewer than `min_n` such pairs exist."""
    g = as_grid(series)
    o = pd.DatetimeIndex(pd.to_datetime(issues, utc=True))
    tgt = o + lead * H
    err = pd.Series([portal.get((i, t), np.nan) for i, t in zip(o, tgt)], index=tgt, dtype=float)
    err = (err - g.reindex(tgt)).dropna().sort_index()
    out = np.zeros(len(origins))
    for k, t in enumerate(pd.DatetimeIndex(pd.to_datetime(origins, utc=True))):
        w = err[(err.index > t - pd.Timedelta(days=window_days)) & (err.index <= t)]
        if len(w) >= min_n:
            out[k] = float(w.median())
    return out


def blend(model: np.ndarray, portal3: np.ndarray, bias: np.ndarray, weight: float) -> np.ndarray:
    """(1 - w) * model + w * (portal3 - bias); the model alone where no portal issue exists."""
    model, portal3 = np.asarray(model, float), np.asarray(portal3, float)
    return np.where(np.isnan(portal3), model, (1 - weight) * model + weight * (portal3 - bias))


def volatility(series: pd.Series, origins, hours: int = 6, how: str = "mean") -> np.ndarray:
    """Mean or max absolute hour-to-hour change over the `hours` changes ending at the origin.
    At least half of them (rounded up) must be observed, else NaN."""
    g = as_grid(series)
    roll = g.diff().abs().rolling(hours, min_periods=(hours + 1) // 2)
    v = roll.max() if how == "max" else roll.mean()
    return v.reindex(pd.DatetimeIndex(pd.to_datetime(origins, utc=True))).to_numpy()


def widen(lo, hi, vol, gamma: float, ref: float) -> tuple[np.ndarray, np.ndarray]:
    """Keep the centre and multiply the half-width by clip(vol / ref, 1, 4) ** gamma: never narrower,
    wider only when volatility is above `ref`. Unknown volatility leaves the range unchanged."""
    lo, hi, vol = (np.asarray(x, float) for x in (lo, hi, vol))
    centre, half = (lo + hi) / 2, (hi - lo) / 2
    f = np.where(np.isnan(vol), 1.0, np.clip(vol / ref, 1.0, 4.0) ** gamma)
    return np.where(f > 1, np.maximum(centre - f * half, 0.0), lo), np.where(f > 1, centre + f * half, hi)


def interval_score(lo, hi, y) -> np.ndarray:
    """Winkler score of a central 80% range; lower is better."""
    lo, hi, y = (np.asarray(x, float) for x in (lo, hi, y))
    return (hi - lo) + 2 / ALPHA * (np.maximum(lo - y, 0) + np.maximum(y - hi, 0))


def day_mean(values, days, n_boot: int = 2000, seed: int = 0, level: float = 95.0) -> dict:
    """Mean of `values` with a percentile interval from resampling whole days."""
    values = np.asarray(values, float)
    if not len(values):
        return {"mean": None, "lo": None, "hi": None, "n": 0, "days": 0}
    u, inv = np.unique(np.asarray(days), return_inverse=True)
    s, c = np.bincount(inv, values), np.bincount(inv)
    out = {"mean": float(values.mean()), "lo": None, "hi": None, "n": int(len(values)), "days": int(len(u))}
    if len(u) >= 5:
        idx = np.random.default_rng(seed).integers(0, len(u), (n_boot, len(u)))
        b = s[idx].sum(1) / c[idx].sum(1)
        tail = (100 - level) / 2
        out.update(lo=float(np.percentile(b, tail)), hi=float(np.percentile(b, 100 - tail)))
    return out


def onsets(rows: pd.DataFrame, pred: str) -> dict:
    """Origins below 301: how many 301+ targets the forecast called, and its false calls."""
    r = rows.dropna(subset=[pred, "last"])
    r = r[r["last"] < SMOG]
    on, called = r.actual >= SMOG, r[pred] >= SMOG
    return {"onsets": int(on.sum()), "caught": int((on & called).sum()),
            "calls": int(called.sum()), "false_calls": int((called & ~on).sum())}
