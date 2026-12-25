"""Score the frozen forecast against persistence, the portal and a recalibrated portal (24 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_baselines_2026_12_24.py

Lahore city AQI, rolling origin as on 18 Dec, data up to DATA_END (so a later run gives the same
rows unless the portal revised an archived hour). Exploratory: the recalibrated baseline, the
onset counts and the change groups were not preregistered. Writes
data/eval/forecast_baselines_2026-12-24.json and docs/research/forecast-baselines-2026-12-24.md.
No network, no keys.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.forecast import evaluation_2026_12_24 as E  # noqa: E402
from airlume.forecast.models import all_models  # noqa: E402
from airlume.forecast.models_met import Exo, candidates, load_published  # noqa: E402
from airlume.forecast.scoring import paired, rolling_origin  # noqa: E402
from scripts.forecast_prospective_2026_12_24 import clean, met_combined, ranges  # noqa: E402
from scripts.score_forecasts import ARCH, CEILING, add_portal, load_city, load_portal, load_wind, read_dir  # noqa: E402

LEADS = [1, 3, 6, 24]
MODEL = "gbm_met_src"
DATA_END = pd.Timestamp("2026-12-24T18:00Z")      # 24 Dec 23:00 PKT
DEV_END = pd.Timestamp("2026-12-02T18:00Z")       # 2 Dec 23:00 PKT, last development hour
HOLDOUT_FROM = pd.Timestamp("2026-12-03")
OUT_JSON = ROOT / "data" / "eval" / "forecast_baselines_2026-12-24.json"
OUT_MD = ROOT / "docs" / "research" / "forecast-baselines-2026-12-24.md"


def inputs(end: pd.Timestamp):
    """Hourly city series (500 blanked), exogenous inputs, wind, portal table and issues, up to `end`."""
    raw = load_city("PB-LHE")
    raw = raw[raw.index <= end]
    s = raw.reindex(pd.date_range(raw.index.min(), raw.index.max(), freq="h", tz="UTC")).mask(lambda x: x >= CEILING)
    met, _ = met_combined()
    pl, pi = load_published(read_dir(ARCH / "forecasts" / "punjab_epa_forecast"), "PB-LHE")
    cl, ci_ = load_published(read_dir(ARCH / "forecasts" / "open_meteo_cams_forecast"), "PB-LHE")
    exo = Exo(met=met, portal=pl, portal_issues=pi, cams=cl, cams_issues=ci_)
    wind = load_wind()
    port, issues = load_portal("PB-LHE")
    return s, exo, wind[wind.index <= end], port, issues


def point_rows(s, exo, wind, port, issues, leads) -> pd.DataFrame:
    models = [m for m in all_models() if m.name == "persistence"] + [m for m in candidates(exo) if m.name == MODEL]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rows = rolling_origin(s, models, leads, wind)
    rows["origin"] = pd.to_datetime(rows.origin, utc=True)
    rows = add_portal(rows, port, issues)
    rows["last"] = s.reindex(rows.origin).to_numpy()
    return rows


def cmp(q: pd.DataFrame, a: str, b: str) -> dict:
    x = paired(q, a, b, 2000)
    return {"a": a, "b": b, **{k: x.get(k) for k in ("n", "days", "mae_a", "mae_b", "diff", "diff_lo", "diff_hi")}}


def main() -> int:
    s, exo, wind, port, issues = inputs(DATA_END)
    rows = point_rows(s, exo, wind, port, issues, LEADS)
    rows["recal"] = np.nan
    for lead in (1, 3, 6):
        m = rows.lead == lead
        rows.loc[m, "recal"] = E.recalibrated_portal(rows[m], s, port, issues, lead)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rg = ranges(s, exo, wind)
    rg["origin"] = pd.to_datetime(rg.origin, utc=True)
    rg["change"] = rg.actual - s.reindex(rg.origin).to_numpy()
    res = {"data_end_utc": str(DATA_END), "model": MODEL, "status": "exploratory", "sets": {}}
    for name, keep in (("holdout_from_3_Dec", lambda d: d >= HOLDOUT_FROM), ("development", lambda d: d < HOLDOUT_FROM),
                       ("all", lambda d: d == d)):
        R = rows[keep(pd.to_datetime(rows.day))]
        G = rg[keep(pd.to_datetime(rg.day))].dropna(subset=["lo", "hi"])
        out = {"all_origins": [], "portal_origins": [], "onsets_301": [], "coverage80": []}
        for lead in LEADS:
            r = R[R.lead == lead].dropna(subset=[MODEL, "persistence"])
            out["all_origins"].append({"lead": lead, **cmp(r, MODEL, "persistence")})
            p = r.dropna(subset=["portal0", "recal"])
            if len(p):
                for a, b in ((MODEL, "persistence"), (MODEL, "portal0"), (MODEL, "recal"), ("persistence", "portal0"),
                             ("recal", "portal0")):
                    out["portal_origins"].append({"lead": lead, **cmp(p, a, b)})
            for label, q, preds in (("all_origins", r, [MODEL, "persistence"]),
                                    ("portal_origins", p, [MODEL, "persistence", "portal0", "recal"])):
                for pred in preds:
                    if len(q):
                        out["onsets_301"].append({"lead": lead, "rows": label, "forecast": pred, **E.onsets(q, pred)})
            g = G[G.lead == lead]
            inside = ((g.actual >= g.lo) & (g.actual <= g.hi)).astype(float)
            for group, m in (("all", g.change == g.change), ("steady (change <=20)", g.change.abs() <= 20),
                             ("fast (change >50)", g.change.abs() > 50), ("fast rise", g.change > 50),
                             ("fast fall", g.change < -50)):
                out["coverage80"].append({"lead": lead, "group": group, **E.day_mean(inside[m], g.day[m])})
        res["sets"][name] = out
    res = clean(res)
    OUT_JSON.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    OUT_MD.write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    return 0


def markdown(res: dict) -> str:
    lines = ["# Forecast against fairer baselines (24 Dec 2026, exploratory)", "",
             "Script: `scripts/forecast_baselines_2026_12_24.py`. Model `gbm_met_src` (frozen 18 Dec), Lahore city AQI, "
             f"data to {res['data_end_utc']}. Negative difference means the first forecast has the smaller error. "
             "Intervals are 95% from resampling whole days, not corrected for the number of comparisons.", "",
             "- `portal0`: the portal forecast issued in the origin hour, as published.",
             "- `recal`: walk-forward median regression of (actual - last) on (portal - last), fitted on earlier issues only.",
             "- The portal publishes 8 hours per issue, so it has no 24 h forecast.",
             "- The development days (to 2 Dec) were used to choose the model. They are not confirmation.",
             "- The change groups use the outcome, so they describe failures and cannot be used to warn of them.",
             "- Persistence can never call an onset (the origin is below 301).", ""]
    for name, o in res["sets"].items():
        lines += [f"## {name}", "", "| rows | lead | A | B | n | days | MAE A | MAE B | A minus B | 95% CI |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for tag in ("all_origins", "portal_origins"):
            for x in o[tag]:
                lines.append(f"| {tag} | {x['lead']} h | {x['a']} | {x['b']} | {x['n']} | {x['days']} | {x['mae_a']:.1f} | "
                             f"{x['mae_b']:.1f} | {x['diff']:+.1f} | [{x['diff_lo']:+.1f}, {x['diff_hi']:+.1f}] |")
        lines += ["", "Onsets of AQI 301+ (origin below 301, target 301 or more):", "",
                  "| rows | lead | forecast | onsets | caught | 301+ calls | false calls |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {x['rows']} | {x['lead']} h | {x['forecast']} | {x['onsets']} | {x['caught']} | {x['calls']} | {x['false_calls']} |"
                  for x in o["onsets_301"]]
        lines += ["", "80% range, share of outcomes inside:", "", "| lead | hours | n | days | inside | 95% CI |",
                  "|---|---|---|---|---|---|"]
        for x in o["coverage80"]:
            if x["n"]:
                ci = "n/a" if x["lo"] is None else f"[{100 * x['lo']:.0f}, {100 * x['hi']:.0f}]"
                lines.append(f"| {x['lead']} h | {x['group']} | {x['n']} | {x['days']} | {100 * x['mean']:.0f}% | {ci} |")
        lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
