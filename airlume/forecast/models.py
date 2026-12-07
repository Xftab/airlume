"""Short-horizon (1..24 h) forecasters with one fit/predict interface (2026-12-03).

Every model forecasts a regular hourly series (pandas Series indexed by UTC timestamps,
NaN = missing, never filled) at lead time `lead` hours from forecast origin t.

    m = Model(); m.fit(series, train_end, leads)       # uses only targets <= train_end
    m.predict(series, origins, lead)                   # one value per origin, NaN if it cannot

Leakage rules, enforced by tests/test_forecast_models_2026_12_03.py:
* predict() reads series values at positions <= the origin only (`_lags` never looks forward);
  the tests rewrite everything after an origin and require identical output.
* fit() uses a training row only if its TARGET (origin + lead) is <= train_end, so no label
  overlaps the test period (an embargo), and the origin value is observed.
* The diurnal profile and decay constants are fitted on those training rows only.
* Missing hours stay missing: a model that needs an input it does not have returns NaN for
  that origin (the scorer then drops the row for every model, so all are scored on the same rows).
  The ridge and boosted models impute missing lag inputs with the TRAINING median and add a
  "was missing" flag; that is feature handling, never a filled evaluation target.
* Values at the 500 ceiling are censored. The scorer decides whether to blank them (series
  passed in with 500 set to NaN) or keep them as "at least 500"; no model treats 500 as special.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

NLAGS = 24          # lags 0..23 hours back from the origin (lag 0 = the origin hour itself)
FEATURE_VERSION = 1


def as_grid(series: pd.Series) -> pd.Series:
    """Reindex to a complete hourly UTC grid; gaps become NaN (never filled)."""
    s = series.copy()
    s.index = pd.to_datetime(s.index, utc=True)
    s = s[~s.index.duplicated(keep="last")].sort_index().astype(float)
    return s.reindex(pd.date_range(s.index.min().floor("h"), s.index.max().floor("h"), freq="h", tz="UTC"))


def _positions(grid: pd.Series, origins) -> np.ndarray:
    o = pd.DatetimeIndex(pd.to_datetime(origins, utc=True))
    pos = grid.index.get_indexer(o)
    return pos


def _lags(v: np.ndarray, pos: np.ndarray, n: int = NLAGS) -> np.ndarray:
    """(len(pos), n) matrix, column k = v[pos-k]; NaN before the start. Only looks backward."""
    out = np.full((len(pos), n), np.nan)
    for k in range(n):
        j = pos - k
        ok = (pos >= 0) & (j >= 0)
        out[ok, k] = v[j[ok]]
    return out


class Forecaster:
    name = "base"

    def fit(self, series: pd.Series, train_end, leads, aux: pd.DataFrame | None = None) -> "Forecaster":
        return self

    def predict(self, series: pd.Series, origins, lead: int, aux: pd.DataFrame | None = None) -> np.ndarray:
        raise NotImplementedError


class Persistence(Forecaster):
    name = "persistence"

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        pos = _positions(g, origins)
        return _lags(g.to_numpy(), pos, 1)[:, 0]


class SameHourYesterday(Forecaster):
    """Value 24 h before the target, i.e. at origin + lead - 24 (<= origin for lead <= 24).
    At lead 24 this is identical to persistence, by construction."""
    name = "yesterday"

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        pos = _positions(g, origins)
        k = 24 - lead
        return _lags(g.to_numpy(), pos, k + 1)[:, k]


def _karachi_hour(ts) -> np.ndarray:
    return pd.DatetimeIndex(ts).tz_convert("Asia/Karachi").hour.to_numpy()


def _train_rows(g: pd.Series, train_end, lead: int):
    """Origins whose target is <= train_end, with both origin and target observed."""
    v = g.to_numpy()
    n = len(v)
    pos = np.arange(n - lead)
    te = pd.Timestamp(train_end)
    te = te.tz_localize("UTC") if te.tzinfo is None else te.tz_convert("UTC")
    ok = (g.index[pos + lead] <= te) & ~np.isnan(v[pos]) & ~np.isnan(v[pos + lead])
    return pos[ok], v[pos + lead][ok]


class DiurnalBlend(Forecaster):
    """Persistence blended with the station's diurnal profile.

    forecast = profile[hour(target)] + phi_lead * (y_origin - profile[hour(origin)])

    profile = median by Karachi hour of day over training observations; phi_lead in [0, 1]
    is the hour-of-day anomaly decay, chosen per lead on a grid to minimise the training MAE.
    phi = 1 is persistence adjusted for the typical day shape; phi = 0 is the pure profile.
    """
    name = "diurnal_blend"

    def __init__(self):
        self.profile: np.ndarray | None = None
        self.phi: dict[int, float] = {}

    def fit(self, series, train_end, leads, aux=None):
        g = as_grid(series)
        te = pd.Timestamp(train_end)
        te = te.tz_localize("UTC") if te.tzinfo is None else te.tz_convert("UTC")
        tr = g[g.index <= te].dropna()
        hrs = _karachi_hour(tr.index)
        self.profile = np.array([np.median(tr.to_numpy()[hrs == h]) if (hrs == h).any() else np.nan for h in range(24)])
        for lead in leads:
            pos, y = _train_rows(g, train_end, lead)
            if len(pos) < 24:
                self.phi[lead] = 1.0
                continue
            v = g.to_numpy()
            ho = _karachi_hour(g.index[pos]); ht = _karachi_hour(g.index[pos + lead])
            base = self.profile[ht]; anom = v[pos] - self.profile[ho]
            grid = np.linspace(0, 1, 21)
            maes = [np.nanmean(np.abs(base + p * anom - y)) for p in grid]
            self.phi[lead] = float(grid[int(np.argmin(maes))])
        return self

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        o = pd.DatetimeIndex(pd.to_datetime(origins, utc=True))
        pos = g.index.get_indexer(o)
        last = _lags(g.to_numpy(), pos, 1)[:, 0]
        ho = _karachi_hour(o); ht = _karachi_hour(o + pd.Timedelta(hours=lead))
        phi = self.phi.get(lead, 1.0)
        return self.profile[ht] + phi * (last - self.profile[ho])


def _aux_lags(aux: pd.DataFrame | None, g: pd.Series, pos: np.ndarray) -> np.ndarray:
    """Most recent wind at or before the origin within 6 h: [speed, sin(dir), cos(dir)] (NaN if none)."""
    out = np.full((len(pos), 3), np.nan)
    if aux is None or aux.empty:
        return out
    a = aux.reindex(g.index)
    sp = a["wind_speed"].to_numpy(float)
    dr = np.deg2rad(a["wind_direction"].to_numpy(float))
    sl, dl = _lags(sp, pos, 6), _lags(dr, pos, 6)
    for i in range(len(pos)):
        k = np.where(~np.isnan(sl[i]) & ~np.isnan(dl[i]))[0]
        if len(k):
            out[i] = [sl[i, k[0]], np.sin(dl[i, k[0]]), np.cos(dl[i, k[0]])]
    return out


def features(g: pd.Series, pos: np.ndarray, lead: int, aux: pd.DataFrame | None) -> tuple[np.ndarray, list[str]]:
    """Feature matrix for origins at grid positions `pos`. Every input is at position <= pos
    (the target hour enters only through its calendar hour and day of week, which are known)."""
    v = g.to_numpy()
    L = _lags(v, pos, NLAGS)
    idx = g.index
    tgt = idx[0] + pd.to_timedelta(pos + lead, unit="h")           # calendar only, no data read
    ht, dow = _karachi_hour(tgt), pd.DatetimeIndex(tgt).tz_convert("Asia/Karachi").dayofweek.to_numpy()
    with np.errstate(all="ignore"):
        mean3 = np.nanmean(L[:, :3], 1); mean6 = np.nanmean(L[:, :6], 1); mean24 = np.nanmean(L, 1)
    yk = 24 - lead
    yest = L[:, yk] if yk < NLAGS else np.full(len(pos), np.nan)
    w = _aux_lags(aux, g, pos)
    cols = {
        "last": L[:, 0], "mean3": mean3, "mean6": mean6, "mean24": mean24,
        "d3": L[:, 0] - L[:, 3], "d6": L[:, 0] - L[:, 6], "yest_same_hour": yest,
        "sin_h": np.sin(2 * np.pi * ht / 24), "cos_h": np.cos(2 * np.pi * ht / 24),
        "dow_wkend": (dow >= 5).astype(float),
        "wind_speed": w[:, 0], "wind_sin": w[:, 1], "wind_cos": w[:, 2],
    }
    return np.column_stack(list(cols.values())), list(cols)


class _Learned(Forecaster):
    """Shared plumbing: per-lead model on features, target = y - last, median imputation + flags."""

    def __init__(self):
        self.models: dict[int, object] = {}
        self.med: dict[int, np.ndarray] = {}
        self.mu: dict[int, np.ndarray] = {}
        self.sd: dict[int, np.ndarray] = {}

    def _make(self):
        raise NotImplementedError

    def _prep(self, X, lead, fit=False):
        miss = np.isnan(X)
        if fit:
            with warnings.catch_warnings():   # a feature can be all-NaN in a short fold; 0 is the documented fallback
                warnings.simplefilter("ignore", RuntimeWarning)
                med = np.nanmedian(X, 0)
            self.med[lead] = np.where(np.isnan(med), 0.0, med)
        Xf = np.where(miss, self.med[lead], X)
        flags = miss[:, [i for i in range(X.shape[1]) if i in self._flag_cols]].astype(float)
        Z = np.column_stack([Xf, flags])
        if fit:
            self.mu[lead] = Z.mean(0); self.sd[lead] = np.where(Z.std(0) < 1e-9, 1.0, Z.std(0))
        return (Z - self.mu[lead]) / self.sd[lead]

    _flag_cols = (6, 10, 11, 12)   # yest_same_hour and the wind columns can be missing

    def fit(self, series, train_end, leads, aux=None):
        g = as_grid(series)
        for lead in leads:
            pos, y = _train_rows(g, train_end, lead)
            if len(pos) < 50:
                continue
            X, _ = features(g, pos, lead, aux)
            keep = ~np.isnan(X[:, 0])
            X, y, pos = X[keep], y[keep], pos[keep]
            Z = self._prep(X, lead, fit=True)
            m = self._make(); m.fit(Z, y - X[:, 0])
            self.models[lead] = m
        return self

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        pos = _positions(g, origins)
        out = np.full(len(pos), np.nan)
        if lead not in self.models:
            return out
        X, _ = features(g, pos, lead, aux)
        ok = (pos >= 0) & ~np.isnan(X[:, 0])
        if ok.any():
            out[ok] = X[ok, 0] + self.models[lead].predict(self._prep(X[ok], lead))
        return out


class RidgeLead(_Learned):
    name = "ridge"

    def _make(self):
        from sklearn.linear_model import Ridge
        return Ridge(alpha=30.0)          # fixed before any test fold was scored


class GBMLead(_Learned):
    name = "gbm"

    def _make(self):
        from sklearn.ensemble import HistGradientBoostingRegressor
        return HistGradientBoostingRegressor(loss="absolute_error", max_depth=3, max_iter=120,
                                             learning_rate=0.05, min_samples_leaf=40,
                                             l2_regularization=1.0, random_state=0)


def all_models() -> list[Forecaster]:
    return [Persistence(), SameHourYesterday(), DiurnalBlend(), RidgeLead(), GBMLead()]
