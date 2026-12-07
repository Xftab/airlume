"""Rolling-origin scoring and whole-day bootstrap for the forecast candidates (2026-12-03).

Same idea as head_to_head.py: matched pairs (every model scored on the same origin/lead
rows) and a bootstrap that resamples whole days, because hours inside a day are not
independent. Split is by whole Karachi days; training targets stay strictly before the
test block (embargo), so nothing from a test day reaches a fit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from airlume.forecast.models import Forecaster, as_grid

TZ = "Asia/Karachi"


def day_of(ts) -> np.ndarray:
    return pd.DatetimeIndex(ts).tz_convert(TZ).normalize().tz_localize(None).to_numpy()


def folds(grid_index: pd.DatetimeIndex, min_train_days: int = 21, block_days: int = 7):
    """Yield (test_start_utc, test_end_utc_exclusive). Blocks are whole Karachi days."""
    days = pd.DatetimeIndex(pd.unique(day_of(grid_index)))
    out = []
    i = min_train_days
    while i < len(days):
        a = days[i]
        b = days[i + block_days] if i + block_days < len(days) else days[-1] + pd.Timedelta(days=1)
        out.append((a.tz_localize(TZ).tz_convert("UTC"), b.tz_localize(TZ).tz_convert("UTC")))
        i += block_days
    return out


def rolling_origin(series: pd.Series, models: list[Forecaster], leads, aux=None,
                   min_train_days: int = 21, block_days: int = 7) -> pd.DataFrame:
    """Long table: origin, lead, day, fold, actual, one column per model (NaN = no forecast).
    Only origins with an observed value and an observed target are kept (missing stays missing)."""
    g = as_grid(series)
    v = g.to_numpy()
    rows = []
    for k, (t0, t1) in enumerate(folds(g.index, min_train_days, block_days)):
        train_end = t0 - pd.Timedelta(hours=1)
        for m in models:
            m.fit(g, train_end, leads, aux)
        for lead in leads:
            o = g.index[(g.index >= t0) & (g.index < t1)]
            pos = g.index.get_indexer(o)
            ok = (pos + lead < len(v))
            o, pos = o[ok], pos[ok]
            tgt = v[pos + lead]
            keep = ~np.isnan(tgt) & ~np.isnan(v[pos])
            o, tgt = o[keep], tgt[keep]
            if len(o) == 0:
                continue
            d = pd.DataFrame({"origin": o, "lead": lead, "fold": k, "day": day_of(o), "actual": tgt})
            for m in models:
                d[m.name] = m.predict(g, o, lead, aux)
            rows.append(d)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def _day_sums(err: np.ndarray, days: np.ndarray):
    u, inv = np.unique(days, return_inverse=True)
    return u, np.bincount(inv, weights=err, minlength=len(u)), np.bincount(inv, minlength=len(u))


def paired(rows: pd.DataFrame, a: str, b: str, n_boot: int = 2000, seed: int = 0, min_days: int = 5) -> dict:
    """Matched rows where both a and b exist. Returns MAE of each, MAE(a)-MAE(b) and
    skill of a versus b = 1 - MAE(a)/MAE(b), with day-bootstrap 95% intervals."""
    r = rows.dropna(subset=[a, b, "actual"])
    n = len(r)
    if n == 0:
        return {"n": 0, "days": 0}
    ea = (r[a] - r["actual"]).abs().to_numpy(); eb = (r[b] - r["actual"]).abs().to_numpy()
    days = r["day"].to_numpy()
    u, sa, c = _day_sums(ea, days); _, sb, _ = _day_sums(eb, days)
    out = {"n": n, "days": len(u), "mae_a": ea.mean(), "mae_b": eb.mean(), "diff": ea.mean() - eb.mean(),
           "skill": 1 - ea.mean() / eb.mean() if eb.mean() > 0 else np.nan,
           "diff_lo": np.nan, "diff_hi": np.nan, "skill_lo": np.nan, "skill_hi": np.nan}
    if len(u) >= min_days:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, len(u), size=(n_boot, len(u)))
        cs = c[idx].sum(1)
        ma, mb = sa[idx].sum(1) / cs, sb[idx].sum(1) / cs
        d = ma - mb
        sk = 1 - ma / np.where(mb > 0, mb, np.nan)
        out.update(diff_lo=np.percentile(d, 2.5), diff_hi=np.percentile(d, 97.5),
                   skill_lo=np.nanpercentile(sk, 2.5), skill_hi=np.nanpercentile(sk, 97.5))
    return out
