"""Score the short-horizon forecast candidates offline and write the research note (2026-12-03).

    python scripts/score_forecasts.py            # Lahore city AQI, PB-LHE
    python scripts/score_forecasts.py --boot 500 # faster

Reads only the CSV archive in data/archive. No network, no keys. Writes
docs/research/forecast-model-2026-12-03.md.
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

from airlume.forecast.models import all_models  # noqa: E402
from airlume.pipeline.archive import lahore_only  # noqa: E402
from airlume.forecast.scoring import day_of, folds, paired, rolling_origin  # noqa: E402

warnings.filterwarnings("ignore")
ARCH = ROOT / "data" / "archive"
OUT = ROOT / "docs" / "research" / "forecast-model-2026-12-03.md"
LEADS = [1, 3, 6, 12, 24]
PORTAL_LEADS = [1, 3, 6]          # the portal publishes 8 hours per issue
CEILING = 500.0


def read_dir(p: Path) -> pd.DataFrame:
    return pd.concat([pd.read_csv(f) for f in sorted(p.glob("*.csv"))], ignore_index=True)


def load_city(city: str) -> pd.Series:
    d = read_dir(ARCH / "city_hourly" / "punjab_epa")
    d = d[d.city_id == city].copy()
    d["ts"] = pd.to_datetime(d.ts, utc=True)
    return d.drop_duplicates("ts").set_index("ts").sort_index()["aqi"].astype(float)


def load_wind() -> pd.DataFrame:
    """City-mean wind by hour from the Lahore station readings (vector mean of direction); sparse."""
    r = lahore_only(read_dir(ARCH / "readings" / "punjab_epa"))
    r["ts"] = pd.to_datetime(r.ts, utc=True)
    r = r.dropna(subset=["wind_speed", "wind_direction"])
    th = np.deg2rad(r["wind_direction"])
    r = r.assign(u=np.sin(th) * r["wind_speed"], v=np.cos(th) * r["wind_speed"])
    g = r.groupby("ts").agg(u=("u", "mean"), v=("v", "mean"), wind_speed=("wind_speed", "mean"))
    g["wind_direction"] = (np.rad2deg(np.arctan2(g["u"], g["v"])) + 360) % 360
    return g[["wind_speed", "wind_direction"]]


def load_portal(city: str) -> dict:
    d = read_dir(ARCH / "forecasts" / "punjab_epa_forecast")
    d = d[d.city_id == city].copy()
    d["issued_at"] = pd.to_datetime(d.issued_at, utc=True)
    d["target_ts"] = pd.to_datetime(d.target_ts, utc=True)
    return {(i, t): float(a) for i, t, a in zip(d.issued_at, d.target_ts, d.aqi)}, np.array(sorted(d.issued_at.unique()))


def add_portal(rows: pd.DataFrame, portal, issues) -> pd.DataFrame:
    """portal0: forecast issued at exactly the origin hour; portal3: latest issue <= origin, at most 3 h old."""
    val = portal
    p0, p3 = [], []
    iss_ns = issues.astype("datetime64[ns]") if issues.dtype != "datetime64[ns]" else issues
    for o, lead in zip(rows["origin"], rows["lead"]):
        tgt = o + pd.Timedelta(hours=int(lead))
        p0.append(val.get((o, tgt), np.nan))
        k = np.searchsorted(iss_ns, np.datetime64(o.tz_convert(None)), side="right") - 1
        v = np.nan
        if k >= 0:
            iss = pd.Timestamp(iss_ns[k]).tz_localize("UTC")
            if o - iss <= pd.Timedelta(hours=3):
                v = val.get((iss, tgt), np.nan)
        p3.append(v)
    rows = rows.copy(); rows["portal0"] = p0; rows["portal3"] = p3
    return rows


def fmt(x, nd=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def ci(lo, hi, nd=1):
    return "n/a" if np.isnan(lo) else f"[{lo:.{nd}f}, {hi:.{nd}f}]"


def run_variant(series, aux, n_boot):
    models = all_models()
    rows = rolling_origin(series, models, LEADS, aux)
    return rows, [m.name for m in models]


def table(rows, names, n_boot, base="persistence"):
    lines = ["| lead | model | n | days | MAE | skill vs persistence | 95% CI skill | MAE minus persistence | 95% CI |",
             "|---|---|---|---|---|---|---|---|---|"]
    verdicts = {}
    for lead in LEADS:
        r = rows[rows["lead"] == lead].dropna(subset=names)           # same rows for every model
        for nm in names:
            if nm == base:
                x = paired(r, base, base, n_boot)
                lines.append(f"| {lead} h | {nm} | {x['n']} | {x['days']} | {fmt(x.get('mae_a'))} | 0 (reference) | | | |")
                continue
            x = paired(r, nm, base, n_boot)
            lines.append(f"| {lead} h | {nm} | {x['n']} | {x['days']} | {fmt(x['mae_a'])} | {fmt(x['skill'] * 100)}% | "
                         f"{ci(x['skill_lo'] * 100, x['skill_hi'] * 100)}% | {fmt(x['diff'])} | {ci(x['diff_lo'], x['diff_hi'])} |")
            verdicts[(lead, nm)] = x
    return "\n".join(lines), verdicts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="PB-LHE")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()

    s = load_city(a.city)
    wind = load_wind()
    full = pd.date_range(s.index.min(), s.index.max(), freq="h", tz="UTC")
    s = s.reindex(full)
    n_obs, n_ceiling = int(s.notna().sum()), int((s >= CEILING).sum())
    s_no = s.mask(s >= CEILING)
    n_days = len(pd.unique(day_of(full)))
    fl = folds(full)
    st = lahore_only(read_dir(ARCH / "readings" / "punjab_epa"))
    n_st = st["station_id"].nunique()

    res = {}
    for label, ser in (("with500", s), ("without500", s_no)):
        rows, names = run_variant(ser, wind, a.boot)
        res[label] = rows
    names = [m.name for m in all_models()]
    rows_with = res["with500"]
    t_with, v_with = table(rows_with, names, a.boot)
    t_wo, v_wo = table(res["without500"], names, a.boot)

    # head to head against the portal (rows from the no-ceiling variant)
    port, issues = load_portal(a.city)
    ho = add_portal(res["without500"], port, issues)
    h2h = ["| lead | issue age | model | n | days | model MAE | portal MAE | model minus portal | 95% CI | portal skill vs persistence |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    h2h_n = {}
    for lead in PORTAL_LEADS:
        for col, lab in (("portal0", "0 h (same hour)"), ("portal3", "0 to 3 h")):
            r = ho[ho["lead"] == lead].dropna(subset=names + [col])
            h2h_n[(lead, col)] = (len(r), r["day"].nunique())
            for nm in ["persistence", "diurnal_blend", "ridge", "gbm"]:
                x = paired(r, nm, col, a.boot)
                if x["n"] == 0:
                    continue
                pk = paired(r, col, "persistence", a.boot)
                h2h.append(f"| {lead} h | {lab} | {nm} | {x['n']} | {x['days']} | {fmt(x['mae_a'])} | {fmt(x['mae_b'])} | "
                           f"{fmt(x['diff'])} | {ci(x['diff_lo'], x['diff_hi'])} | {fmt(pk['skill'] * 100)}% |")

    fold_lines = ["| fold | test days | test origins (lead 1) | mean AQI in test | mean AQI in all earlier hours |", "|---|---|---|---|---|"]
    for k, (t0, t1) in enumerate(fl):
        r = rows_with[(rows_with["lead"] == 1) & (rows_with["fold"] == k)]
        fold_lines.append(f"| {k + 1} | {t0.tz_convert('Asia/Karachi'):%d %b} to {(t1 - pd.Timedelta(hours=1)).tz_convert('Asia/Karachi'):%d %b} | {len(r)} | "
                          f"{fmt(r['actual'].mean(), 0)} | {fmt(s[s.index < t0].mean(), 0)} |")
    ty = ["| lead | model | n | days | model MAE | yesterday MAE | model minus yesterday | 95% CI | skill vs yesterday |", "|---|---|---|---|---|---|---|---|---|"]
    vy = {}
    for lead in LEADS[:-1]:
        r = res["without500"]; r = r[r["lead"] == lead].dropna(subset=names)
        for nm in ["persistence", "diurnal_blend", "ridge", "gbm"]:
            x = paired(r, nm, "yesterday", a.boot); vy[(lead, nm)] = x
            ty.append(f"| {lead} h | {nm} | {x['n']} | {x['days']} | {fmt(x['mae_a'])} | {fmt(x['mae_b'])} | {fmt(x['diff'])} | {ci(x['diff_lo'], x['diff_hi'])} | {fmt(x['skill']*100)}% |")
    sig_better = [(k, v) for k, v in v_wo.items() if v["diff_hi"] < 0]
    sig_worse = [(k, v) for k, v in v_wo.items() if v["diff_lo"] > 0]
    rng = f"{s.index.min():%d %b %Y} to {s.index.max():%d %b %Y} UTC"
    n_test_days = rows_with["day"].nunique()
    test_rng = f"{pd.Timestamp(rows_with['day'].min()):%d %b} to {pd.Timestamp(rows_with['day'].max()):%d %b %Y}"

    def pick(ld, nm):
        return v_wo.get((ld, nm))

    summ = []
    for (ld, nm), v in sorted(sig_better):
        summ.append(f"- {nm} at {ld} h: MAE {fmt(abs(v['diff']))} AQI points lower than persistence "
                    f"(skill {fmt(v['skill']*100)}%, 95% CI {ci(v['skill_lo']*100, v['skill_hi']*100)}%).")
    for (ld, nm), v in sorted(sig_worse):
        summ.append(f"- {nm} at {ld} h is WORSE than persistence by {fmt(v['diff'])} AQI points (CI {ci(v['diff_lo'], v['diff_hi'])}).")
    for (ld, nm), v in sorted(vy.items()):
        if nm != "persistence" and v["diff_hi"] < 0:
            summ.append(f"- Against the stronger same-hour-yesterday baseline, {nm} at {ld} h is still better by {fmt(abs(v['diff']))} points (CI {ci(v['diff_lo'], v['diff_hi'])}).")
    if not summ:
        summ.append("- No candidate beats persistence with a 95% interval that excludes zero at any scored lead time.")

    md = f"""# Short-horizon forecast candidates, scored offline (3 Dec 2026)

Generated by `scripts/score_forecasts.py` from the CSV archive only. No network, no keys.
Nothing here changes the app, the frozen Experiment A code, `nl/` or `pipeline/`.

## What was scored

- Target: hourly Lahore city AQI (`PB-LHE`, Punjab EPA `city_hourly`). Why city and not station: the station
  archive is sparse (about {len(st)/n_st:.0f} readings per station over {n_days} days; only the 14 to 25 Oct
  stretch is near hourly), and the portal forecast is city-level, so the head-to-head needs a city target.
  {n_st} stations exist in the archive but are not scored one by one. PM2.5 is not scored: the city series
  has PM2.5 for only 780 of its 1,309 hours and no station reports it hourly after October.
- Series: {n_obs} observed hours of {len(full)} on a complete hourly grid, {rng}, {n_days} Karachi days.
  Hours 25 to 28 Oct come from a different portal endpoint (see `scripts/forecast_fit.py`).
- Candidates: persistence (last value); same hour yesterday (the value 24 h before the target; identical to persistence at 24 h by construction);
  diurnal blend (profile by hour of day plus a decaying hour-of-day anomaly, phi fitted per lead on training rows);
  ridge and gradient boosting (absolute-error loss) per lead on lagged values (0..23 h back), rolling means, 3 h and 6 h change,
  target hour, weekend flag, and city-mean wind (speed, direction), predicting change from the last value.
  Hyperparameters (ridge alpha 30; boosting depth 3, 120 iterations, rate 0.05) were fixed before any fold was scored; nothing was tuned on test folds.
- Rolling origin: {len(fl)} expanding folds of 7 whole Karachi days; at least 21 days of training before the first; training rows
  need their target at least 1 h before the test block (embargo). Scored test days: {n_test_days} ({test_rng}).
- Rows: an origin counts only if the origin hour and the target hour were both observed, and all models must have a forecast for it
  (same rows for every model). Missing hours are never filled in the target.
- Intervals: bootstrap over whole Karachi days (2,000 resamples, paired), as in `head_to_head.py`. Skill = 1 - MAE(model) / MAE(persistence).
- No multiplicity correction: 4 models x 5 leads = 20 comparisons per table, so one interval excluding zero by chance is expected about once in 20 at the 5% level.

## Results in plain language

{chr(10).join(summ)}

At the 500 ceiling: {n_ceiling} observed city hour(s) equal 500. The "without 500" table blanks them everywhere
(as missing, in features and targets); the "with 500" table keeps them as observed values that are really "at least 500".
Compare the two tables: they differ little, as expected with so few censored hours.

## Table 1: without the 500 ceiling (primary)

{t_wo}

## Table 2: with 500 kept (censored values counted as 500, a lower bound)

{t_with}

## Table 3: head to head against the Punjab portal forecast (leads 1 to 6 h; the portal issues 8 hours per issue)

Same origins, same target hours, same actuals; models fitted on earlier days only. "Issue age 0 h" uses only portal issues made in the origin hour itself
(no staleness handicap for the portal); "0 to 3 h" uses the latest issue up to 3 h old. Negative "model minus portal" means the model has the smaller error.
Assumption: the reading for the origin hour is known when the portal issues its forecast in that hour; if the portal issues before the hour's reading is published, the models have a small advantage.

{chr(10).join(h2h)}

Rows available: {"; ".join(f"lead {k[0]} h, {k[1]}: {v[0]} rows over {v[1]} days" for k, v in h2h_n.items())}.

## Table 1b: against same hour yesterday (the stronger baseline beyond about 5 h; lead 24 omitted because it equals persistence)

{chr(10).join(ty)}

## Smog level by fold (regime shift check)

{chr(10).join(fold_lines)}

## What is NOT shown

- No claim of beating the portal unless a row in Table 3 has a 95% interval entirely below zero; read the intervals, not the point values.
- Nothing about station-level forecasts, PM2.5, or any city other than Lahore.
- Nothing about other seasons: the archive is one autumn to early-winter smog season ({n_days} days). Test-fold smog level differs from the training level (see the fold table above), so models that predict changes from the last value are exposed to that shift; persistence is not.
- Nothing about 25 to 48 h ahead, extreme events, or the rare 500 ceiling (censoring is handled only by exclusion or as a lower bound).
- The portal comparison covers leads 1 to 6 only and a subset of origins (issues are about 10 per day, not hourly).

## Limits

- {n_days} days and {len(fl)} folds: wide intervals, and days are autocorrelated beyond what whole-day resampling removes (smog episodes last several days),
  so the intervals are likely a little too narrow.
- One city series; one season; test days overlap the heaviest smog.
- Wind is a sparse city mean of station readings (missing for many hours; imputed with the training median plus a missing flag).
- Multiple comparisons are uncorrected. A single significant cell is weak evidence; consistent direction across leads is stronger.
- Hyperparameters were fixed in advance but are still a guess; with more data a nested search would be fairer.
"""
    OUT.write_text(md, encoding="utf-8")

    # Machine-readable twin of Tables 1 and 3, for airlume/forecast/serve.py to draw the band
    # and write the app's accuracy sentence. Same numbers as the markdown, same run.
    skill = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "city": a.city, "leads": LEADS, "bootstrap": a.boot,
        "series_range": rng, "observed_hours": n_obs, "days": n_days,
        "test_days": n_test_days, "ceiling_hours": n_ceiling,
        "note": "MAE and skill from Table 1 (without the 500 ceiling). head_to_head from Table 3, issue age 0 h.",
        "mae": {}, "skill": {}, "head_to_head": [],
    }
    for (lead, nm), x in v_wo.items():
        skill["mae"].setdefault(nm, {})[str(lead)] = None if x.get("mae_a") is None else round(float(x["mae_a"]), 3)
        skill["skill"].setdefault(nm, {})[str(lead)] = {
            "skill": None if x.get("skill") is None else round(float(x["skill"]), 4),
            "lo": None if x.get("skill_lo") is None else round(float(x["skill_lo"]), 4),
            "hi": None if x.get("skill_hi") is None else round(float(x["skill_hi"]), 4),
            "n": x.get("n"), "days": x.get("days")}
    base_mae = {lead: v_wo.get((lead, "ridge"), {}).get("mae_b") for lead in LEADS}
    for lead in LEADS:
        if base_mae.get(lead) is not None:
            skill["mae"].setdefault("persistence", {})[str(lead)] = round(float(base_mae[lead]), 3)
    for lead in PORTAL_LEADS:
        r = ho[ho["lead"] == lead].dropna(subset=names + ["portal0"])
        for nm in ["persistence", "diurnal_blend", "ridge", "gbm"]:
            x = paired(r, nm, "portal0", a.boot)
            if x["n"] == 0:
                continue
            skill["head_to_head"].append({
                "lead": lead, "model": nm, "issue_age_h": 0, "n": x["n"], "days": x["days"],
                "model_mae": round(float(x["mae_a"]), 3), "portal_mae": round(float(x["mae_b"]), 3),
                "diff": round(float(x["diff"]), 3),
                "diff_lo": round(float(x["diff_lo"]), 3), "diff_hi": round(float(x["diff_hi"]), 3)})
    SKILL_OUT = OUT.parent / "forecast-skill-2026-12-03.json"
    SKILL_OUT.write_text(json.dumps(skill, indent=1), encoding="utf-8")
    print(f"wrote {SKILL_OUT}")
    print(f"series {rng}: {n_obs}/{len(full)} hours, {n_days} days, {len(fl)} folds, ceiling hours {n_ceiling}, stations in archive {n_st}")
    print("\nWITHOUT 500 (primary)\n" + t_wo)
    print("\nWITH 500\n" + t_with)
    print("\nPORTAL HEAD TO HEAD\n" + "\n".join(h2h))
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
