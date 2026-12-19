"""How much does observed (reanalysis) weather flatter the forecast? (18 Dec 2026; run on the laptop)

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_era5_leakage_2026_12_18.py

The literature review (docs/research/literature-forecast-2026-12-18.md, theme 2) found that Lahore
studies feed reanalysis weather (ERA5) for the target hour, which a real forecast could not have.
This script measures the effect on Airlume's own protocol: it re-runs the pre-registered rolling origin
unchanged, once with the weather forecast made two days earlier (as scored) and once with ERA5 for the
same hours, and reports the hold-out MAE of each model under both. The ERA5 run is NOT a forecast.

Needs the network (Open-Meteo archive API, no key; CC BY 4.0). Saves the ERA5 file it used to
data/features/lahore_era5_2026-12-18.csv so the result can be re-run offline with --era5-file.
Writes data/eval/forecast_era5_leakage_2026-12-18.json and docs/research/forecast-era5-leakage-2026-12-18.md.
Not pre-registered: report it as an exploratory measurement of look-ahead inflation.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.collectors.openmeteo_weather import POINT, VARS, _q  # noqa: E402
from airlume.forecast.models import all_models  # noqa: E402
from airlume.forecast.models_met import MET_COLS, candidates  # noqa: E402
from airlume.forecast.scoring import paired, rolling_origin  # noqa: E402
from scripts.score_forecasts import CEILING, load_city, load_wind  # noqa: E402
from scripts.score_forecasts_met_2026_12_18 import HOLDOUT_FROM, LEADS, build_exo  # noqa: E402

warnings.filterwarnings("ignore")
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
ERA5_FILE = ROOT / "data" / "features" / "lahore_era5_2026-12-18.csv"
OUT_JSON = ROOT / "data" / "eval" / "forecast_era5_leakage_2026-12-18.json"
OUT_MD = ROOT / "docs" / "research" / "forecast-era5-leakage-2026-12-18.md"
END = pd.Timestamp("2026-12-17T20:00Z")
MODELS = ["gbm_met", "gbm_met_src", "ens_met"]


def fetch_era5(start: str, end: str) -> pd.DataFrame:
    r = requests.get(ARCHIVE, params={"latitude": POINT[0], "longitude": POINT[1], "start_date": start, "end_date": end,
                                      "timezone": "GMT", "models": "era5", "hourly": ",".join(VARS)}, timeout=60)
    r.raise_for_status()
    h = r.json()["hourly"]
    d = pd.DataFrame({"ts": pd.to_datetime(h["time"]).tz_localize("UTC")})
    for api, (col, step) in VARS.items():
        d[col] = _q(np.array([np.nan if x is None else x for x in h[api]], float), step)
    return d.set_index("ts")[MET_COLS]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--era5-file"); ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    if a.era5_file:
        era = pd.read_csv(a.era5_file, parse_dates=["ts"]).set_index("ts"); era.index = pd.to_datetime(era.index, utc=True)
    else:
        era = fetch_era5("2026-10-08", END.strftime("%Y-%m-%d"))
        ERA5_FILE.parent.mkdir(parents=True, exist_ok=True); era.to_csv(ERA5_FILE)
    have = era.dropna(how="any").index
    print(f"ERA5 hours with all variables: {len(have)} ({have.min()} to {have.max()})")

    s = load_city("PB-LHE"); s = s[s.index <= END]
    full = pd.date_range(s.index.min(), s.index.max(), freq="h", tz="UTC")
    s = s.reindex(full).mask(lambda x: x >= CEILING)
    wind = load_wind()
    res = {}
    for label in ("forecast_day2", "era5"):
        exo = build_exo("PB-LHE")
        if label == "era5":
            exo.met = era
        rows = rolling_origin(s, all_models() + candidates(exo), LEADS, wind)
        rows = rows[pd.to_datetime(rows.day) >= HOLDOUT_FROM]
        # same rows for both runs: targets that ERA5 covers
        rows = rows[(rows.origin + pd.to_timedelta(rows.lead, unit="h")).isin(have)]
        res[label] = rows
    out, lines = {"note": "Exploratory, not pre-registered. ERA5 is observed weather: not available to a real forecast.", "by": []}, [
        "| lead | model | n | MAE with the 2-day-old forecast | MAE with ERA5 | ERA5 minus forecast | 95% CI |", "|---|---|---|---|---|---|---|"]
    for lead in LEADS:
        A = res["forecast_day2"][res["forecast_day2"].lead == lead].set_index(["origin"])
        B = res["era5"][res["era5"].lead == lead].set_index(["origin"])
        j = A.join(B, rsuffix="_era5", how="inner")
        for m in MODELS:
            q = j.dropna(subset=[m, m + "_era5", "actual"]).reset_index()
            if len(q) < 24:
                continue
            q = q.rename(columns={m + "_era5": "era5_" + m})
            x = paired(q, "era5_" + m, m, a.boot)
            out["by"].append({"lead": lead, "model": m, **{k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in x.items()}})
            lines.append(f"| {lead} h | {m} | {x['n']} | {x['mae_b']:.1f} | {x['mae_a']:.1f} | {x['diff']:.1f} | [{x['diff_lo']:.1f}, {x['diff_hi']:.1f}] |")
    OUT_JSON.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    md = "# Look-ahead inflation: ERA5 in place of the weather forecast (18 Dec 2026)\n\n" + out["note"] + \
         "\nNegative = ERA5 looks better, i.e. how much a study using reanalysis would overstate skill.\n\n" + "\n".join(lines) + "\n"
    OUT_MD.write_text(md, encoding="utf-8"); print(md)


if __name__ == "__main__":
    main()
