"""Preregistered test of a portal blend and a volatility-widened range on days from 26 Dec 2026.

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_prereg_2026_12_25.py
    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_prereg_2026_12_25.py --develop

Plan: docs/research/forecast-preregistration-2026-12-25.md. Without arguments it scores the new days,
and refuses until WINDOW_DAYS complete Karachi days exist. --develop repeats the parameter choice on
data before 3 Dec only (exploratory). No network, no keys.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.forecast import evaluation_2026_12_24 as E  # noqa: E402
from airlume.forecast.scoring import paired  # noqa: E402
from scripts.forecast_baselines_2026_12_24 import DEV_END, MODEL, inputs, point_rows  # noqa: E402
from scripts.forecast_prospective_2026_12_24 import clean, ranges  # noqa: E402
from scripts.score_forecasts import load_city  # noqa: E402

START_DAY = pd.Timestamp("2026-12-26")            # first Karachi day that counts (moved, see plan)
WINDOW_DAYS = 28
BLEND_LEADS, RANGE_LEADS = [3, 6], [1, 3, 6]
WEIGHTS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
BIAS_WINDOWS = [3, 7, 14]
MEASURES = {"mean6": (6, "mean"), "mean3": (3, "mean"), "max3": (3, "max"), "last": (1, "mean")}
GAMMAS = [0.1, 0.25, 0.5, 0.75]                   # above 0: the hypothesis is that the range widens

# Frozen on 24 Dec from development data (see --develop). Do not edit after 24 Dec.
FROZEN = {"weight": 0.3, "bias_window_days": 14, "vol_measure": "last", "vol_ref": 17.0, "gamma": 0.1}

DEV_JSON = ROOT / "data" / "eval" / "forecast_prereg_development_2026-12-24.json"
OUT_JSON = ROOT / "data" / "eval" / "forecast_prereg_result.json"


def range_rows(s, exo, wind) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rg = ranges(s, exo, wind)
    rg["origin"] = pd.to_datetime(rg.origin, utc=True)
    for name, (hours, how) in MEASURES.items():
        rg[name] = E.volatility(s, rg.origin, hours, how)
    return rg.dropna(subset=["lo", "hi"])


def develop() -> dict:
    s, exo, wind, port, issues = inputs(DEV_END)
    rows = point_rows(s, exo, wind, port, issues, BLEND_LEADS)
    grid = []
    for n in BIAS_WINDOWS:
        parts = {}
        for lead in BLEND_LEADS:
            r = rows[(rows.lead == lead)].dropna(subset=[MODEL, "portal3"])
            parts[lead] = (r, E.trailing_bias(s, port, issues, r.origin, lead, n))
        for w in WEIGHTS:
            mae = {lead: float(np.abs(E.blend(r[MODEL], r.portal3, b, w) - r.actual).mean()) for lead, (r, b) in parts.items()}
            base = {lead: float((r[MODEL] - r.actual).abs().mean()) for lead, (r, _) in parts.items()}
            grid.append({"weight": w, "bias_window_days": n, "mae": mae, "model_mae": base,
                         "ratio": float(np.mean([mae[x] / base[x] for x in BLEND_LEADS]))})
    best = min(grid, key=lambda x: x["ratio"])
    rg = range_rows(s, exo, wind)
    rg = rg[rg.lead.isin(RANGE_LEADS)]
    refs = {m: round(float(np.nanmedian(rg[rg.lead == 1][m])), 2) for m in MEASURES}
    base_score = {lead: float(E.interval_score(g.lo, g.hi, g.actual).mean()) for lead, g in rg.groupby("lead")}
    tried = []
    for m in MEASURES:
        for gam in [0.0] + GAMMAS:
            sc_by = {int(lead): float(E.interval_score(*E.widen(g.lo, g.hi, g[m], gam, refs[m]), g.actual).mean())
                     for lead, g in rg.groupby("lead")}
            tried.append({"measure": m, "gamma": gam, "score": sc_by,
                          "ratio": float(np.mean([sc_by[x] / base_score[x] for x in RANGE_LEADS]))})
    widening = min((t for t in tried if t["gamma"] > 0), key=lambda t: t["ratio"])
    free = {str(x): min(tried, key=lambda t: t["score"][x]) for x in RANGE_LEADS}
    m, ref = widening["measure"], refs[widening["measure"]]
    rng = {str(lead): {"frozen_range": summary(g, g.lo, g.hi, g[m], ref),
                       "widened": summary(g, *E.widen(g.lo, g.hi, g[m], widening["gamma"], ref), g[m], ref)}
           for lead, g in rg.groupby("lead")}
    out = clean({"status": "exploratory, development data only", "data_end_utc": str(DEV_END),
                 "chosen": {"weight": best["weight"], "bias_window_days": best["bias_window_days"], "vol_measure": m,
                            "vol_ref": ref, "gamma": widening["gamma"]},
                 "range_choice": widening, "range_best_per_lead_gamma_free": free,
                 "development_intervals": evaluate(rows, rg, s, port, issues, {"weight": best["weight"],
                     "bias_window_days": best["bias_window_days"], "vol_measure": m, "vol_ref": ref,
                     "gamma": widening["gamma"]}),
                 "blend_best": best, "blend_grid": grid, "range": rng})
    DEV_JSON.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def summary(r, lo, hi, vol, ref) -> dict:
    lo, hi, vol = np.asarray(lo), np.asarray(hi), np.asarray(vol)
    inside = ((r.actual.to_numpy() >= lo) & (r.actual.to_numpy() <= hi)).astype(float)
    fast, calm = vol > ref, vol <= ref
    return {"n": int(len(r)), "coverage": float(inside.mean()),
            "coverage_volatile": float(inside[fast].mean()) if fast.any() else None,
            "coverage_calm": float(inside[calm].mean()) if calm.any() else None,
            "width": float((hi - lo).mean()), "interval_score": float(E.interval_score(lo, hi, r.actual).mean())}


def window_days(rows_days, series_end: pd.Timestamp) -> list:
    """The first WINDOW_DAYS days from START_DAY that have rows and whose 6 h targets are all past."""
    end_local = series_end.tz_convert("Asia/Karachi").tz_localize(None)
    days = sorted(d for d in pd.DatetimeIndex(pd.unique(rows_days))
                  if d >= START_DAY and d + pd.Timedelta(hours=23 + max(RANGE_LEADS)) <= end_local)
    return days[:WINDOW_DAYS]


def available_days(series: pd.Series) -> list:
    s = series.dropna()
    local = s.index.tz_convert("Asia/Karachi").tz_localize(None).normalize()
    return window_days(local, s.index.max())


def evaluate(rows: pd.DataFrame, rg: pd.DataFrame, s, port, issues, frozen: dict) -> dict:
    """rows: blend leads with MODEL and portal3; rg: range rows with vol. Both already cut to the window."""
    res = {"blend": {}, "range": {}}
    for lead in BLEND_LEADS:
        r = rows[rows.lead == lead].dropna(subset=[MODEL, "portal3"]).copy()
        b = E.trailing_bias(s, port, issues, r.origin, lead, frozen["bias_window_days"])
        r["blend"] = E.blend(r[MODEL], r.portal3, b, frozen["weight"])
        d = E.day_mean((r.blend - r.actual).abs() - (r[MODEL] - r.actual).abs(), r.day, level=97.5)
        x = paired(r, "blend", MODEL)
        res["blend"][str(lead)] = {"mae_blend": x.get("mae_a"), "mae_model": x.get("mae_b"), "diff": d,
                                   "pass": bool(d["hi"] is not None and d["hi"] < 0)}
    m, ref = frozen["vol_measure"], frozen["vol_ref"]
    for lead in RANGE_LEADS:
        r = rg[rg.lead == lead]
        lo, hi = E.widen(r.lo, r.hi, r[m], frozen["gamma"], ref)
        d = E.day_mean(E.interval_score(lo, hi, r.actual) - E.interval_score(r.lo, r.hi, r.actual), r.day,
                       level=100 - 5 / len(RANGE_LEADS))
        new, old = summary(r, lo, hi, r[m], ref), summary(r, r.lo, r.hi, r[m], ref)
        ok = (d["hi"] is not None and d["hi"] < 0 and new["coverage_volatile"] is not None
              and new["coverage_volatile"] > old["coverage_volatile"] and 0.75 <= new["coverage"] <= 0.92)
        res["range"][str(lead)] = {"widened": new, "frozen_range": old, "score_diff": d, "pass": bool(ok)}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--develop", action="store_true", help="repeat the parameter choice on development data")
    a = ap.parse_args(argv)
    if a.develop:
        print(json.dumps(develop()["chosen"], indent=1))
        return 0
    series = load_city("PB-LHE")
    days = available_days(series)
    if len(days) < WINDOW_DAYS:
        print(f"Not enough days: {len(days)} of {WINDOW_DAYS} complete days from {START_DAY:%d %b %Y}. Nothing was scored.")
        return 2
    end = (days[-1] + pd.Timedelta(hours=23 + max(RANGE_LEADS))).tz_localize("Asia/Karachi").tz_convert("UTC")
    s, exo, wind, port, issues = inputs(end)
    rows = point_rows(s, exo, wind, port, issues, BLEND_LEADS)
    rg = range_rows(s, exo, wind)
    rows, rg = (x[pd.to_datetime(x.day).isin(days)] for x in (rows, rg))
    res = clean({"window": [str(days[0].date()), str(days[-1].date())], "parameters": FROZEN,
                 **evaluate(rows, rg, s, port, issues, FROZEN)})
    OUT_JSON.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
