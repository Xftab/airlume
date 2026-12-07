"""Serve Airlume's own forecast in the app, with the error that was actually measured.

Why this exists. Until today the app only relayed other people's forecasts (EPA Punjab and
CAMS). The offline scoring on 3 Dec 2026 (docs/research/forecast-model-2026-12-03.md) found
that the portal's own 1-hour forecast is worse than simply repeating the last reading, and
that a gradient-boosted model beats the portal at 1 hour by about 12 AQI points with a 95%
interval entirely below zero. That is the one place Airlume is measurably better than the
portal, and it was invisible. This module puts it on screen.

Honesty rules this module keeps:
* The band around a forecast is the model's own measured mean absolute error on past data.
  It is NOT a confidence interval and is never labelled as one.
* An error figure is only ever shown for a lead that was actually scored, or interpolated
  between two scored leads and marked as interpolated.
* If the measured-error file is missing, the forecast is drawn with no band and the caption
  says the error has not been measured, rather than inventing one.
* Missing hours stay missing. A model that cannot produce a value returns NaN and the hour
  is left out of the line.
* The model is fitted only on data before the forecast origin, exactly as it was scored.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from airlume.forecast.models import GBMLead, Persistence, RidgeLead, SameHourYesterday, as_grid

SKILL_PATH = Path(__file__).resolve().parents[2] / "docs" / "research" / "forecast-skill-2026-12-03.json"
MODELS = {"gbm": GBMLead, "ridge": RidgeLead, "persistence": Persistence,
          "same_hour_yesterday": SameHourYesterday}
MIN_TRAIN_DAYS = 21          # the scoring run required this before its first fold


# ----------------------------------------------------------------- measured error
def load_skill(path: Path | None = None) -> dict | None:
    """The scored result written by scripts/score_forecasts.py, or None if it was never run."""
    p = Path(path) if path else SKILL_PATH
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return d if isinstance(d, dict) and d.get("leads") else None


def mae_for_lead(skill: dict | None, model: str, lead: int) -> tuple[float | None, bool]:
    """(mean absolute error in AQI points, was_interpolated). (None, False) if not measured.

    Only the leads in the scoring run have a measured figure. Between two of them the error is
    interpolated and flagged, so the caller can say so. Outside the scored range: nothing."""
    if not skill:
        return None, False
    table = skill.get("mae", {}).get(model)
    if not table:
        return None, False
    pts = sorted((int(k), float(v)) for k, v in table.items() if v is not None)
    if not pts:
        return None, False
    leads = [p[0] for p in pts]
    if lead in leads:
        return dict(pts)[lead], False
    if lead < leads[0] or lead > leads[-1]:
        return None, False
    return float(np.interp(lead, leads, [p[1] for p in pts])), True


def beats_portal(skill: dict | None, model: str = "gbm") -> list[dict]:
    """Leads where this model's error is below the portal's with the whole interval below zero."""
    if not skill:
        return []
    return [h for h in skill.get("head_to_head", [])
            if h.get("model") == model and h.get("diff_hi") is not None and h["diff_hi"] < 0]


def headline(skill: dict | None, model: str = "gbm") -> str:
    """One sentence, written here from the scored numbers; never from the model's own output."""
    if not skill:
        return ("This forecast has not been scored yet, so no accuracy is claimed. "
                "Run scripts/score_forecasts.py to measure it.")
    wins = beats_portal(skill, model)
    days = skill.get("test_days")
    where = f" over {days} scored days" if days else ""
    if not wins:
        return (f"Scored against the Punjab portal's own forecast{where}, this model is not "
                "measurably better at any lead time. No claim is made.")
    best = min(wins, key=lambda h: h["diff"])
    leads = ", ".join(f"{h['lead']} h" for h in sorted(wins, key=lambda h: h["lead"]))
    return (f"At {leads} ahead this forecast was closer to what happened than the Punjab portal's own "
            f"forecast{where}: {abs(best['diff']):.1f} AQI points less error at {best['lead']} h "
            f"(95% interval {best['diff_lo']:.1f} to {best['diff_hi']:.1f}, entirely below zero). "
            "At longer lead times it is not measurably better, so nothing is claimed there.")


# ----------------------------------------------------------------- the forecast itself
def enough_history(series: pd.Series, min_days: int = MIN_TRAIN_DAYS) -> bool:
    if series is None or len(series) == 0 or series.isna().all():
        return False
    g = as_grid(series).dropna()
    if g.empty:
        return False
    return (g.index.max() - g.index.min()).total_seconds() / 86400 >= min_days


def forecast_now(series: pd.Series, aux: pd.DataFrame | None = None, hours: int = 24,
                 model: str = "gbm") -> pd.DataFrame:
    """Forecast the next `hours` hours from the last observed hour.

    Returns t (UTC), aqi, lead. Empty if there is too little history to fit the model the way
    it was scored. The model sees nothing after the origin."""
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}")
    if series is None or len(series) == 0 or series.isna().all():
        return pd.DataFrame({"t": pd.to_datetime([], utc=True), "aqi": [], "lead": []})
    g = as_grid(series)
    obs = g.dropna()
    if obs.empty or not enough_history(g):
        return pd.DataFrame({"t": pd.to_datetime([], utc=True), "aqi": [], "lead": []})
    origin = obs.index.max()
    leads = list(range(1, int(hours) + 1))
    m = MODELS[model]()
    m.fit(g, origin, leads, aux=aux)
    out = []
    for lead in leads:
        v = m.predict(g, [origin], lead, aux=aux)
        v = float(v[0]) if len(v) else np.nan
        if np.isfinite(v):
            out.append({"t": origin + pd.Timedelta(hours=lead), "aqi": max(0.0, v), "lead": lead})
    return pd.DataFrame(out)


def with_error_band(fc: pd.DataFrame, skill: dict | None, model: str = "gbm") -> pd.DataFrame:
    """Add lower/upper = forecast -/+ the model's measured mean absolute error at that lead.

    Rows whose lead was never scored get no band (NaN), so the chart simply draws none there."""
    d = fc.copy()
    if d.empty:
        d["lower"] = d["upper"] = d["interpolated"] = None
        return d
    maes, flags = zip(*(mae_for_lead(skill, model, int(l)) for l in d["lead"]))
    e = pd.Series([np.nan if m is None else m for m in maes], index=d.index)
    d["lower"] = (d["aqi"] - e).clip(lower=0)
    d["upper"] = (d["aqi"] + e).clip(upper=500)
    d["interpolated"] = list(flags)
    return d


def band_caption(fc_banded: pd.DataFrame, skill: dict | None, model: str = "gbm") -> str:
    """Says what the shaded band is. Code-written, from the frame itself."""
    if fc_banded.empty or fc_banded["lower"].isna().all():
        return ("No shaded band: this model's error has not been measured at these lead times, "
                "so none is drawn.")
    scored = sorted({int(k) for k in (skill or {}).get("mae", {}).get(model, {})})
    interp = bool(fc_banded.get("interpolated", pd.Series(dtype=bool)).any())
    s = ("The shaded band is this model's average error on past data, not a confidence interval: "
         "about half of past hours fell outside it. ")
    s += f"Measured at {', '.join(f'{l} h' for l in scored)} ahead" if scored else "Not measured"
    s += "; between those lead times the band is interpolated." if interp else "."
    return s


def wind_aux(readings: pd.DataFrame) -> pd.DataFrame | None:
    """City-mean hourly wind from station readings, as a vector mean of direction.

    The same definition as `load_wind` in scripts/score_forecasts.py, so the forecast served
    here is fitted on the same inputs as the one that was scored. Returns None when the
    readings carry no wind at all, and the caller then serves a model without it."""
    if readings is None or readings.empty:
        return None
    need = {"ts", "wind_speed", "wind_direction"}
    if not need.issubset(readings.columns):
        return None
    r = readings.dropna(subset=["wind_speed", "wind_direction"]).copy()
    if r.empty:
        return None
    r["ts"] = pd.to_datetime(r["ts"], utc=True)
    th = np.deg2rad(r["wind_direction"].astype(float))
    r = r.assign(u=np.sin(th) * r["wind_speed"].astype(float), v=np.cos(th) * r["wind_speed"].astype(float))
    g = r.groupby("ts").agg(u=("u", "mean"), v=("v", "mean"), wind_speed=("wind_speed", "mean"))
    g["wind_direction"] = (np.rad2deg(np.arctan2(g["u"], g["v"])) + 360) % 360
    return g[["wind_speed", "wind_direction"]]
