"""Forecast candidate v3: an equal-weight mean of four simple models, refitted every day (2026-12-25).

Why. The served model (`gbm_met_src`, 18 Dec) is a single boosted model per lead, refitted weekly
when it is scored. Seventy-five days of one city is a small sample, and averaging different kinds
of model is the usual way to reduce the variance of each. This module adds
* a wider feature set: mean forecast weather over the hours between origin and target (not only at
  the target), the same hour two and three days earlier, and the mean, maximum and spread of the
  last days;
* four members: boosting averaged over five random subsets of the features, extra trees, ridge, and
  the daily-pattern blend that was already a baseline.

Status. NOT served. It was chosen on 30 Oct to 2 Dec by a rule written before any later day was
scored (docs/research/forecast-v3-2026-12-25.md). On 3 to 24 Dec it was not measurably better than
the served model, so the page keeps the served model until the test on days from 26 Dec is done.

Leakage rules are those of models.py and models_met.py: series values at or before the origin only,
weather only from the run made two days before the target hour, and training targets that end
before the first origin that is forecast (tests/test_forecast_v3_2026_12_25.py).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from airlume.forecast.models import DiurnalBlend, Forecaster, _positions, _train_rows, as_grid
from airlume.forecast.models_met import MAX_MET_LEAD, Exo, features_met

SEEDS = range(5)
EXTRA = ["mp_ws10", "mp_ws80", "mp_precip", "mp_sw", "mp_t2m", "lag48", "lag72", "mean72", "max72", "sd24"]


def features_v3(g: pd.Series, pos: np.ndarray, lead: int, aux, exo: Exo | None) -> np.ndarray:
    """features_met with every input, plus the columns in EXTRA."""
    X, _ = features_met(g, pos, lead, aux, exo, use_met=True, use_src=True)
    v, n = g.to_numpy(), len(g)
    valid = (pos >= 0) & (pos < n)
    p = np.where(valid, pos, 0)

    def back(k: int) -> np.ndarray:                # value k hours before the origin
        return np.where(valid & (p - k >= 0), v[np.clip(p - k, 0, n - 1)], np.nan)

    cols = []
    met = None if exo is None or exo.met is None or lead > MAX_MET_LEAD else exo.met.reindex(g.index)
    for c in ("ws10", "ws80", "precip", "sw", "t2m"):
        if met is None:
            cols.append(np.full(len(pos), np.nan)); continue
        cs = np.concatenate([[0.0], np.nancumsum(met[c].to_numpy(float))])
        mean = (cs[np.clip(p + lead + 1, 0, n)] - cs[np.clip(p + 1, 0, n)]) / lead
        cols.append(np.where(valid & (p + lead < n), mean, np.nan))
    s = pd.Series(v)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        r72 = s.rolling(72, min_periods=24)
        cols += [back(48 - lead), back(72 - lead)]
        cols += [np.where(valid, a[p], np.nan) for a in
                 (r72.mean().to_numpy(), r72.max().to_numpy(), s.rolling(24, min_periods=12).std().to_numpy())]
    return np.column_stack([X] + cols)


class EnsV3(Forecaster):
    """Equal weights, fixed before scoring. NaN if any member has no forecast (same-rows rule)."""
    name = "ens_v3"

    def __init__(self, exo: Exo | None = None):
        self.exo = exo
        self.members: dict[int, list] = {}
        self.prep: dict[int, tuple] = {}
        self.blend = DiurnalBlend()

    @staticmethod
    def _members():
        from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
        from sklearn.linear_model import Ridge
        bag = [HistGradientBoostingRegressor(loss="absolute_error", max_depth=3, max_iter=160, learning_rate=0.05,
                                             min_samples_leaf=40, l2_regularization=1.0, max_features=0.4,
                                             random_state=s) for s in SEEDS]
        trees = ExtraTreesRegressor(150, min_samples_leaf=8, max_features=0.4, random_state=0, n_jobs=1)
        return bag, trees, Ridge(alpha=100.0)

    def _z(self, X, lead):
        med, flags, mu, sd = self.prep[lead]
        miss = np.isnan(X)
        A = np.column_stack([np.where(miss, med, X), miss[:, flags].astype(float)])
        return (A - mu) / sd

    def fit(self, series, train_end, leads, aux=None):
        g = as_grid(series)
        self.members, self.prep = {}, {}
        for lead in leads:
            pos, y = _train_rows(g, train_end, lead)
            if len(pos) < 50:
                continue
            X = features_v3(g, pos, lead, aux, self.exo)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                med = np.nanmedian(X, 0)
            miss = np.isnan(X)
            self.prep[lead] = (np.where(np.isnan(med), 0.0, med), np.where(miss.any(0))[0], 0.0, 1.0)
            A = self._z(X, lead)
            sd = A.std(0)
            self.prep[lead] = self.prep[lead][:2] + (A.mean(0), np.where(sd < 1e-9, 1.0, sd))
            Z, d = self._z(X, lead), y - X[:, 0]
            bag, trees, ridge = self._members()
            self.members[lead] = [[m.fit(Z, d) for m in bag], trees.fit(Z, d), ridge.fit(Z, d)]
        self.blend.fit(g, train_end, leads, aux)
        return self

    def predict(self, series, origins, lead, aux=None):
        g = as_grid(series)
        pos = _positions(g, origins)
        out = np.full(len(pos), np.nan)
        if lead not in self.members:
            return out
        v = g.to_numpy()
        ok = (pos >= 0) & ~np.isnan(v[np.clip(pos, 0, len(v) - 1)])
        if not ok.any():
            return out
        Z, last = self._z(features_v3(g, pos[ok], lead, aux, self.exo), lead), v[pos[ok]]
        bag, trees, ridge = self.members[lead]
        parts = [last + np.mean([m.predict(Z) for m in bag], 0), last + trees.predict(Z), last + ridge.predict(Z),
                 self.blend.predict(g, pd.DatetimeIndex(pd.to_datetime(origins, utc=True))[ok], lead, aux)]
        out[ok] = np.mean(parts, 0)
        return out
