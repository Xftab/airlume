"""Forecast with weather inputs (forecast-met) candidates: weather-forecast inputs, published forecasts as inputs, an 80% range (2026-12-18).

Pre-registered in docs/research/forecast-met-preregistration-2026-12-18.md before any hold-out score.
Nothing in models.py changes; these classes reuse its feature builder and its leakage rules.

Leakage rules, on top of the ones in models.py (tests/test_forecast_met_2026_12_18.py checks them):
* Weather comes from the Open-Meteo Previous Runs API with the `_previous_day2` suffix: for every
  hour, the value the model run two days earlier forecast for it. For leads up to 24 h that run
  existed before the origin, so reading it at the TARGET hour is not looking ahead. Observed or
  reanalysis weather is never used.
* A published forecast (portal or CAMS) is used only from an issue made at or before the origin,
  and only if that issue is not older than the stated limit.
* Missing inputs are imputed with the TRAINING median and flagged, never filled in a target.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from airlume.forecast.models import (DiurnalBlend, Forecaster, _positions, _train_rows, as_grid,
                                     features as base_features)

MET_COLS = ["t2m", "rh", "ws10", "wd", "precip", "cloud", "ws80", "sw"]
MAX_MET_LEAD = 24          # previous_day2 is safe up to this lead; beyond it no weather is used


# ------------------------------------------------------------------ exogenous inputs
@dataclass
class Exo:
    """Inputs that are not the AQI series. Any part may be None; the features are then missing."""
    met: pd.DataFrame | None = None                     # UTC-indexed, MET_COLS
    portal: dict = field(default_factory=dict)          # (issued_at, target_ts) -> aqi
    portal_issues: np.ndarray | None = None             # sorted datetime64[ns] (naive UTC)
    cams: dict = field(default_factory=dict)
    cams_issues: np.ndarray | None = None


def load_met(path) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["ts"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    return d.set_index("ts").sort_index()[MET_COLS].astype(float)


def load_published(df: pd.DataFrame, city: str) -> tuple[dict, np.ndarray]:
    d = df[df.city_id == city].copy()
    d["issued_at"] = pd.to_datetime(d.issued_at, utc=True)
    d["target_ts"] = pd.to_datetime(d.target_ts, utc=True)
    d = d.drop_duplicates(["issued_at", "target_ts"], keep="first")
    lut = {(i, t): float(a) for i, t, a in zip(d.issued_at, d.target_ts, d.aqi)}
    iss = np.array(sorted(d.issued_at.dt.tz_convert(None).unique()), dtype="datetime64[ns]")
    return lut, iss


def _latest_issue(issues: np.ndarray | None, origins: pd.DatetimeIndex, max_age_h: int) -> list:
    """For each origin, the latest issue at or before it and at most max_age_h old (else None)."""
    if issues is None or len(issues) == 0:
        return [None] * len(origins)
    o = origins.tz_convert(None).to_numpy().astype("datetime64[ns]")
    k = np.searchsorted(issues, o, side="right") - 1
    out = []
    for kk, oo in zip(k, o):
        if kk < 0:
            out.append(None); continue
        iss = issues[kk]
        out.append(pd.Timestamp(iss).tz_localize("UTC") if (oo - iss) <= np.timedelta64(max_age_h, "h") else None)
    return out


def published_value(lut: dict, issues, origins: pd.DatetimeIndex, lead: int, max_age_h: int) -> np.ndarray:
    tgt = origins + pd.Timedelta(hours=lead)
    out = np.full(len(origins), np.nan)
    for i, (iss, t) in enumerate(zip(_latest_issue(issues, origins, max_age_h), tgt)):
        if iss is not None:
            out[i] = lut.get((iss, t), np.nan)
    return out


def published_change(lut: dict, issues, origins: pd.DatetimeIndex, lead: int, max_age_h: int) -> np.ndarray:
    """value(issue, target) minus value(issue, origin); the origin hour falls back to issue + 1 h."""
    tgt = origins + pd.Timedelta(hours=lead)
    out = np.full(len(origins), np.nan)
    for i, (iss, o, t) in enumerate(zip(_latest_issue(issues, origins, max_age_h), origins, tgt)):
        if iss is None:
            continue
        a = lut.get((iss, t), np.nan)
        b = lut.get((iss, o), lut.get((iss, iss + pd.Timedelta(hours=1)), np.nan))
        out[i] = a - b
    return out


# ------------------------------------------------------------------ features
def met_block(g: pd.Series, pos: np.ndarray, lead: int, met: pd.DataFrame | None) -> dict:
    n = len(pos)
    names = ["m_t2m", "m_rh", "m_ws10", "m_ws80", "m_wd_sin", "m_wd_cos", "m_cloud", "m_precip", "m_sw",
             "m_dt2m", "m_drh", "m_dws10"]
    if met is None or lead > MAX_MET_LEAD:
        return {k: np.full(n, np.nan) for k in names}
    m = met.reindex(g.index)
    ok = (pos >= 0) & (pos + lead < len(g))
    tpos = np.where(ok, pos + lead, 0); opos = np.where(ok, pos, 0)

    def col(c, p):
        v = m[c].to_numpy(float)[p]
        return np.where(ok, v, np.nan)

    wd = np.deg2rad(col("wd", tpos))
    return {
        "m_t2m": col("t2m", tpos), "m_rh": col("rh", tpos), "m_ws10": col("ws10", tpos),
        "m_ws80": col("ws80", tpos), "m_wd_sin": np.sin(wd), "m_wd_cos": np.cos(wd),
        "m_cloud": col("cloud", tpos), "m_precip": col("precip", tpos), "m_sw": col("sw", tpos),
        "m_dt2m": col("t2m", tpos) - col("t2m", opos), "m_drh": col("rh", tpos) - col("rh", opos),
        "m_dws10": col("ws10", tpos) - col("ws10", opos),
    }


def features_met(g: pd.Series, pos: np.ndarray, lead: int, aux, exo: Exo | None,
                use_met: bool = True, use_src: bool = False) -> tuple[np.ndarray, list[str]]:
    X, names = base_features(g, pos, lead, aux)
    cols = {}
    if use_met:
        cols.update(met_block(g, pos, lead, exo.met if exo else None))
    if use_src:
        o = g.index[np.clip(pos, 0, len(g) - 1)]
        n = len(pos)
        if exo and exo.portal and lead <= 8:
            p = published_value(exo.portal, exo.portal_issues, o, lead, 3)
            cols["portal_minus_last"] = p - X[:, 0]
        else:
            cols["portal_minus_last"] = np.full(n, np.nan)
        cols["cams_change"] = (published_change(exo.cams, exo.cams_issues, o, lead, 12)
                               if exo and exo.cams else np.full(n, np.nan))
    if cols:
        X = np.column_stack([X] + list(cols.values()))
        names = names + list(cols)
    return X, names


# ------------------------------------------------------------------ models
class _LearnedMet(Forecaster):
    """Per-lead model on features_met, target = y - last, median imputation and a flag for every
    column that had a missing value in training."""
    use_met = True
    use_src = False

    def __init__(self, exo: Exo | None = None):
        self.exo = exo
        self.models, self.med, self.mu, self.sd, self.flag = {}, {}, {}, {}, {}

    def _make(self):
        raise NotImplementedError

    def _X(self, g, pos, lead, aux):
        return features_met(g, pos, lead, aux, self.exo, self.use_met, self.use_src)[0]

    def _prep(self, X, lead, fit=False):
        miss = np.isnan(X)
        if fit:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                med = np.nanmedian(X, 0)
            self.med[lead] = np.where(np.isnan(med), 0.0, med)
            self.flag[lead] = np.where(miss.any(0))[0]
        Z = np.column_stack([np.where(miss, self.med[lead], X), miss[:, self.flag[lead]].astype(float)])
        if fit:
            self.mu[lead] = Z.mean(0); self.sd[lead] = np.where(Z.std(0) < 1e-9, 1.0, Z.std(0))
        return (Z - self.mu[lead]) / self.sd[lead]

    def _rows(self, g, train_end, lead, aux):
        pos, y = _train_rows(g, train_end, lead)
        if len(pos) < 50:
            return None
        X = self._X(g, pos, lead, aux)
        keep = ~np.isnan(X[:, 0])
        return X[keep], y[keep]

    def fit(self, series, train_end, leads, aux=None):
        g = as_grid(series)
        for lead in leads:
            r = self._rows(g, train_end, lead, aux)
            if r is None:
                continue
            X, y = r
            m = self._make(); m.fit(self._prep(X, lead, fit=True), y - X[:, 0])
            self.models[lead] = m
        return self

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        pos = _positions(g, origins)
        out = np.full(len(pos), np.nan)
        if lead not in self.models:
            return out
        X = self._X(g, pos, lead, aux)
        ok = (pos >= 0) & ~np.isnan(X[:, 0])
        if ok.any():
            out[ok] = X[ok, 0] + self.models[lead].predict(self._prep(X[ok], lead))
        return out


def _gbm(loss="absolute_error", **kw):
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(loss=loss, max_depth=3, max_iter=120, learning_rate=0.05,
                                         min_samples_leaf=40, l2_regularization=1.0, random_state=0, **kw)


class GBMMet(_LearnedMet):
    name = "gbm_met"

    def _make(self):
        return _gbm()


class GBMMetSrc(GBMMet):
    name = "gbm_met_src"
    use_src = True


class RidgeMet(_LearnedMet):
    name = "ridge_met"

    def _make(self):
        from sklearn.linear_model import Ridge
        return Ridge(alpha=30.0)


class EnsMet(Forecaster):
    """Mean of gbm_met, ridge_met and diurnal_blend (equal weights, fixed in advance)."""
    name = "ens_met"

    def __init__(self, exo: Exo | None = None):
        self.parts = [GBMMet(exo), RidgeMet(exo), DiurnalBlend()]

    def fit(self, series, train_end, leads, aux=None):
        for p in self.parts:
            p.fit(series, train_end, leads, aux)
        return self

    def predict(self, series, origins, lead, aux=None):
        P = np.column_stack([p.predict(series, origins, lead, aux) for p in self.parts])
        return P.mean(1)          # NaN if any part has no forecast: same-rows rule


class QuantileRange(_LearnedMet):
    """80% range: quantile boosting at 10% and 90% (gbm_met features), then split-conformal widening
    (conformalised quantile regression) on the last `cal_days` of the training window."""
    name = "range80"
    alpha = 0.20
    cal_days = 7

    def __init__(self, exo: Exo | None = None):
        super().__init__(exo)
        self.q = {}

    def fit(self, series, train_end, leads, aux=None):
        g = as_grid(series)
        te = pd.Timestamp(train_end)
        te = te.tz_localize("UTC") if te.tzinfo is None else te.tz_convert("UTC")
        fit_end = te - pd.Timedelta(days=self.cal_days)
        for lead in leads:
            pos_f, y_f = _train_rows(g, fit_end, lead)
            pos_a, y_a = _train_rows(g, te, lead)
            cal = g.index[pos_a] > fit_end          # origins after the fit window (targets still <= te)
            pos_c, y_c = pos_a[cal], y_a[cal]
            if len(pos_f) < 50 or len(pos_c) < 24:
                continue
            Xf = self._X(g, pos_f, lead, aux); kf = ~np.isnan(Xf[:, 0]); Xf, yf = Xf[kf], y_f[kf]
            Z = self._prep(Xf, lead, fit=True)
            lo = _gbm("quantile", quantile=self.alpha / 2).fit(Z, yf - Xf[:, 0])
            hi = _gbm("quantile", quantile=1 - self.alpha / 2).fit(Z, yf - Xf[:, 0])
            Xc = self._X(g, pos_c, lead, aux); kc = ~np.isnan(Xc[:, 0]); Xc, yc = Xc[kc], y_c[kc]
            Zc = self._prep(Xc, lead)
            l, h = Xc[:, 0] + lo.predict(Zc), Xc[:, 0] + hi.predict(Zc)
            s = np.maximum(l - yc, yc - h)
            n = len(s)
            k = min(1.0, np.ceil((n + 1) * (1 - self.alpha)) / n)
            self.q[lead] = float(np.quantile(s, k, method="higher"))
            self.models[lead] = (lo, hi)
        return self

    def predict_range(self, series, origins, lead, aux=None) -> tuple[np.ndarray, np.ndarray]:
        g = as_grid(series)
        pos = _positions(g, origins)
        lo_o, hi_o = np.full(len(pos), np.nan), np.full(len(pos), np.nan)
        if lead not in self.models:
            return lo_o, hi_o
        X = self._X(g, pos, lead, aux)
        ok = (pos >= 0) & ~np.isnan(X[:, 0])
        if ok.any():
            Z = self._prep(X[ok], lead)
            lo, hi = self.models[lead]
            lo_o[ok] = X[ok, 0] + lo.predict(Z) - self.q[lead]
            hi_o[ok] = X[ok, 0] + hi.predict(Z) + self.q[lead]
        return np.maximum(lo_o, 0.0), hi_o

    def predict(self, series, origins, lead, aux=None):
        lo, hi = self.predict_range(series, origins, lead, aux)
        return (lo + hi) / 2


def candidates(exo: Exo) -> list[Forecaster]:
    return [GBMMet(exo), GBMMetSrc(exo), EnsMet(exo)]
