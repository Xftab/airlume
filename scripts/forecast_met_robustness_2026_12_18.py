"""Robustness checks for the weather-input forecast (18 Dec 2026), added after the pre-registered run.

    python scripts/forecast_met_robustness_2026_12_18.py

These are NOT part of the pre-registered protocol (docs/research/forecast-met-preregistration-2026-12-18.md);
they answer the questions a reviewer will ask about the same rows:
1. Diebold-Mariano test with the Harvey, Leybourne and Newbold (1997) small-sample correction, on the
   absolute-error difference, with a Newey-West variance of lag (lead - 1) on the hourly series and,
   as a second version, on daily means (lag 0), so the result does not rest on one autocorrelation choice.
2. Stability: the difference against each comparator, fold by fold (7-day blocks).
3. Cap sensitivity: hours where the portal published 500 are blanked in the primary run; how many targets that removed.
Writes data/eval/forecast_met_robustness_2026-12-18.json and docs/research/forecast-met-robustness-2026-12-18.md.
"""
from __future__ import annotations

import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.forecast.models import all_models  # noqa: E402
from airlume.forecast.models_met import candidates  # noqa: E402
from airlume.forecast.scoring import rolling_origin  # noqa: E402
from scripts.score_forecasts import CEILING, add_portal, load_city, load_portal, load_wind  # noqa: E402
from scripts.score_forecasts_met_2026_12_18 import HOLDOUT_FROM, LEADS, POINT, build_exo  # noqa: E402

warnings.filterwarnings("ignore")
OUT_JSON = ROOT / "data" / "eval" / "forecast_met_robustness_2026-12-18.json"
OUT_MD = ROOT / "docs" / "research" / "forecast-met-robustness-2026-12-18.md"
CHOSEN = "gbm_met_src"
END = pd.Timestamp("2026-12-17T20:00Z")
COMPARATORS = ["gbm", "persistence", "yesterday", "diurnal_blend", "portal0"]


def t_sf(t: float, df: int) -> float:
    """Two-sided p-value from Student's t (regularised incomplete beta, no scipy needed)."""
    x = df / (df + t * t)
    return _betainc(df / 2, 0.5, x)


def _betainc(a, b, x, it=200):
    # continued fraction (Numerical Recipes betacf), regularised I_x(a, b)
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x > (a + 1) / (a + b + 2):
        return 1 - _betainc(b, a, 1 - x, it)
    f, c, d = 1.0, 1.0, 0.0
    for i in range(it * 2 + 1):
        m = i // 2
        if i == 0:
            num = 1.0
        elif i % 2 == 0:
            num = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        else:
            num = -((a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1 + num * d
        d = 1 / d if abs(d) > 1e-30 else 1e30
        c = 1 + num / c if abs(c) > 1e-30 else 1e30
        f *= c * d
        if abs(c * d - 1) < 1e-12:
            break
    return front * (f - 1) / a


def dm(d: np.ndarray, h: int) -> dict:
    """DM statistic with HLN correction; d = loss_a - loss_b (negative favours a); NW lag h-1."""
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 10:
        return {"n": n}
    mu = d.mean()
    dc = d - mu
    g = [float(dc @ dc) / n] + [float(dc[k:] @ dc[:-k]) / n for k in range(1, h)]
    var = g[0] + 2 * sum((1 - k / h) * g[k] for k in range(1, h)) if h > 1 else g[0]
    var = max(var, 1e-12)
    stat = mu / math.sqrt(var / n)
    hln = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    t = stat * hln
    return {"n": n, "mean_diff": round(mu, 3), "dm": round(t, 3), "p": round(t_sf(abs(t), n - 1), 4)}


def main():
    s = load_city("PB-LHE")
    # same end as the pre-registered run, so these are the same rows (portal revisions aside)
    s = s[s.index <= END]
    full = pd.date_range(s.index.min(), s.index.max(), freq="h", tz="UTC")
    raw = s.reindex(full)
    capped = int((raw >= CEILING).sum())
    s = raw.mask(lambda x: x >= CEILING)
    wind = load_wind(); exo = build_exo("PB-LHE")
    rows = rolling_origin(s, all_models() + candidates(exo), LEADS, wind)
    port, issues = load_portal("PB-LHE")
    rows = add_portal(rows, port, issues)
    rows["period"] = np.where(pd.to_datetime(rows.day) >= HOLDOUT_FROM, "holdout", "dev")

    out = {"note": "Exploratory robustness checks, not pre-registered.", "capped_hours_blanked": capped,
           "dm": [], "by_fold": []}
    lines = ["| period | lead | against | n | mean difference | DM (hourly, NW lag h-1) | p | DM (daily means) | p |", "|---|---|---|---|---|---|---|---|---|"]
    for per in ["holdout", "all"]:
        R = rows if per == "all" else rows[rows.period == per]
        for lead in LEADS:
            r = R[R.lead == lead].dropna(subset=POINT)
            for b in COMPARATORS:
                if b == "portal0" and lead > 6:
                    continue
                q = r.dropna(subset=[b]) if b == "portal0" else r
                if len(q) < 24:
                    continue
                q = q.sort_values("origin")
                d = (q[CHOSEN] - q.actual).abs().to_numpy() - (q[b] - q.actual).abs().to_numpy()
                hourly = dm(d, lead)
                dd = pd.Series(d, index=q.day.to_numpy()).groupby(level=0).mean().to_numpy()
                daily = dm(dd, 1)
                out["dm"].append({"period": per, "lead": lead, "against": b, "hourly": hourly, "daily": daily})
                lines.append(f"| {per} | {lead} h | {b} | {hourly['n']} | {hourly.get('mean_diff')} | {hourly.get('dm')} | {hourly.get('p')} | {daily.get('dm')} | {daily.get('p')} |")
    # Holm correction within each period over the chosen model's comparisons (hourly p-values)
    for per in ["holdout", "all"]:
        fam = [x for x in out["dm"] if x["period"] == per and x["hourly"].get("p") is not None]
        fam.sort(key=lambda x: x["hourly"]["p"])
        m = len(fam); run = 0.0
        for i, x in enumerate(fam):
            run = max(run, min(1.0, (m - i) * x["hourly"]["p"]))
            x["hourly"]["p_holm"] = round(run, 4)
        out.setdefault("holm_family_size", {})[per] = m
    # Without the portal's own forecast as an input: gbm_met and the 3 Dec gbm against the portal
    nolines = ["| lead | model | n | its MAE | portal MAE | mean difference | DM p (hourly) | DM p (daily) |", "|---|---|---|---|---|---|---|---|"]
    out["no_portal_input_vs_portal"] = []
    H = rows[rows.period == "holdout"]
    for lead in [1, 3, 6]:
        q = H[H.lead == lead].dropna(subset=POINT + ["portal0"]).sort_values("origin")
        for mname in ["gbm_met", "gbm"]:
            d = (q[mname] - q.actual).abs().to_numpy() - (q["portal0"] - q.actual).abs().to_numpy()
            hr = dm(d, lead); dy = dm(pd.Series(d, index=q.day.to_numpy()).groupby(level=0).mean().to_numpy(), 1)
            rec = {"lead": lead, "model": mname, "n": len(q), "mae": round(float((q[mname] - q.actual).abs().mean()), 2),
                   "portal_mae": round(float((q["portal0"] - q.actual).abs().mean()), 2), "hourly": hr, "daily": dy}
            out["no_portal_input_vs_portal"].append(rec)
            nolines.append(f"| {lead} h | {mname} | {len(q)} | {rec['mae']} | {rec['portal_mae']} | {hr.get('mean_diff')} | {hr.get('p')} | {dy.get('p')} |")
    holm = ["| period | lead | against | p (hourly) | p Holm-adjusted |", "|---|---|---|---|---|"]
    for x in out["dm"]:
        holm.append(f"| {x['period']} | {x['lead']} h | {x['against']} | {x['hourly'].get('p')} | {x['hourly'].get('p_holm')} |")
    flines = ["| fold (first test day) | lead | vs gbm | vs persistence | vs diurnal_blend |", "|---|---|---|---|---|"]
    for k, g in rows.groupby("fold"):
        first = str(pd.to_datetime(g.day).min().date())
        for lead in LEADS:
            r = g[g.lead == lead].dropna(subset=POINT)
            if len(r) < 24:
                continue
            e = lambda m: float((r[m] - r.actual).abs().mean())
            rec = {"fold": int(k), "first_day": first, "lead": lead, "n": len(r),
                   "vs_gbm": round(e(CHOSEN) - e("gbm"), 1), "vs_persistence": round(e(CHOSEN) - e("persistence"), 1),
                   "vs_diurnal": round(e(CHOSEN) - e("diurnal_blend"), 1)}
            out["by_fold"].append(rec)
            flines.append(f"| {first} | {lead} h | {rec['vs_gbm']} | {rec['vs_persistence']} | {rec['vs_diurnal']} |")
    OUT_JSON.write_text(json.dumps(out, indent=1), encoding="utf-8")
    md = f"""# Forecast with weather inputs: robustness checks (18 Dec 2026)

Exploratory, run after the pre-registered scoring on the same rows (`scripts/forecast_met_robustness_2026_12_18.py`).
Not part of the pre-registered protocol. Negative differences favour `{CHOSEN}`. {capped} hours at the portal's 500 cap were blanked, as in the primary run. Series cut at 17 Dec 20:00 UTC, the end of the pre-registered run; the hold-out mean differences match it within rounding unless the portal has revised a published hour since (file 38).

## Diebold-Mariano tests (absolute error, Harvey-Leybourne-Newbold correction)

Two versions: hourly differences with a Newey-West variance of lag (lead - 1), and daily means of the differences (lag 0).
The 24 comparisons per period are not corrected for multiplicity; read p-values near 0.05 as weak.

{chr(10).join(lines)}

## Holm-adjusted p-values (family = all comparisons of the chosen model in that period)

{chr(10).join(holm)}

## Hold-out: models WITHOUT the portal's forecast as an input, against the portal (issue age 0 h)

The chosen model uses the portal's own forecast at 1 to 8 h, so its win over the portal is partly a correction of that forecast. These rows answer whether a model that never sees it also wins.

{chr(10).join(nolines)}

## Week by week (difference in MAE, AQI points)

{chr(10).join(flines)}
"""
    OUT_MD.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
