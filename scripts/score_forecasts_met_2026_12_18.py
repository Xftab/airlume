"""Score the forecast-met candidates as pre-registered (2026-12-18).

    python scripts/score_forecasts_met_2026_12_18.py              # full run, 2,000 bootstrap draws
    python scripts/score_forecasts_met_2026_12_18.py --boot 300   # quicker

Protocol: docs/research/forecast-met-preregistration-2026-12-18.md. Reads the CSV archive and
data/features/lahore_met_previous_day2_2026-12-18.csv only. No network, no keys.
Writes data/eval/forecast_met_2026-12-18.json and docs/research/forecast-met-2026-12-18.md.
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

from airlume.forecast.models import all_models, as_grid  # noqa: E402
from airlume.forecast.models_met import Exo, QuantileRange, candidates, load_met, load_published  # noqa: E402
from airlume.forecast.scoring import day_of, folds, paired, rolling_origin  # noqa: E402
from scripts.score_forecasts import ARCH, CEILING, add_portal, load_city, load_portal, load_wind, read_dir  # noqa: E402

warnings.filterwarnings("ignore")
LEADS = [1, 3, 6, 12, 24]
HOLDOUT_FROM = pd.Timestamp("2026-12-03")          # Karachi day; the 3 Dec run saw data to 2 Dec
MET = ROOT / "data" / "features" / "lahore_met_previous_day2_2026-12-18.csv"
OUT_JSON = ROOT / "data" / "eval" / "forecast_met_2026-12-18.json"
OUT_MD = ROOT / "docs" / "research" / "forecast-met-2026-12-18.md"
# what the app reads to draw the served model's band and write its accuracy sentence
SKILL_OUT = ROOT / "docs" / "research" / "forecast-skill-met-2026-12-18.json"
POINT = ["persistence", "yesterday", "diurnal_blend", "ridge", "gbm", "gbm_met", "gbm_met_src", "ens_met"]
NEW = ["gbm_met", "gbm_met_src", "ens_met"]


def build_exo(city: str) -> Exo:
    pl, pi = load_published(read_dir(ARCH / "forecasts" / "punjab_epa_forecast"), city)
    cl, ci_ = load_published(read_dir(ARCH / "forecasts" / "open_meteo_cams_forecast"), city)
    return Exo(met=load_met(MET), portal=pl, portal_issues=pi, cams=cl, cams_issues=ci_)


def ranges(series, exo, aux) -> pd.DataFrame:
    g = as_grid(series); v = g.to_numpy(); out = []
    for k, (t0, t1) in enumerate(folds(g.index)):
        m = QuantileRange(exo).fit(g, t0 - pd.Timedelta(hours=1), LEADS, aux)
        for lead in LEADS:
            o = g.index[(g.index >= t0) & (g.index < t1)]
            pos = g.index.get_indexer(o); ok = pos + lead < len(v); o, pos = o[ok], pos[ok]
            keep = ~np.isnan(v[pos + lead]) & ~np.isnan(v[pos]); o, pos = o[keep], pos[keep]
            if not len(o):
                continue
            lo, hi = m.predict_range(g, o, lead, aux)
            out.append(pd.DataFrame({"origin": o, "lead": lead, "fold": k, "day": day_of(o),
                                     "actual": v[pos + lead], "lo": lo, "hi": hi}))
    return pd.concat(out, ignore_index=True)


def f(x, nd=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def cmp_table(rows, models, base, boot):
    res, lines = {}, [f"| lead | model | n | days | MAE | {base} MAE | difference | 95% CI | skill vs {base} |",
                      "|---|---|---|---|---|---|---|---|---|"]
    for lead in LEADS:
        r = rows[rows.lead == lead].dropna(subset=POINT)
        for nm in models:
            if nm == base:
                continue
            x = paired(r, nm, base, boot)
            if not x["n"]:
                continue
            res[(lead, nm)] = x
            lines.append(f"| {lead} h | {nm} | {x['n']} | {x['days']} | {f(x['mae_a'])} | {f(x['mae_b'])} | "
                         f"{f(x['diff'])} | [{f(x['diff_lo'])}, {f(x['diff_hi'])}] | {f(100 * x['skill'])}% |")
    return res, "\n".join(lines)


def mae_table(rows):
    lines = ["| lead | n | days | " + " | ".join(POINT) + " |", "|---|---|---|" + "---|" * len(POINT)]
    out = {}
    for lead in LEADS:
        r = rows[rows.lead == lead].dropna(subset=POINT)
        maes = {nm: float((r[nm] - r.actual).abs().mean()) for nm in POINT}
        out[lead] = {"n": len(r), "days": int(r.day.nunique()), **maes}
        lines.append(f"| {lead} h | {len(r)} | {r.day.nunique()} | " + " | ".join(f(maes[nm]) for nm in POINT) + " |")
    return out, "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--city", default="PB-LHE"); ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    s = load_city(a.city)
    full = pd.date_range(s.index.min(), s.index.max(), freq="h", tz="UTC")
    s = s.reindex(full).mask(lambda x: x >= CEILING)          # primary variant: 500 blanked, as on 3 Dec
    wind = load_wind(); exo = build_exo(a.city)

    models = all_models() + candidates(exo)
    rows = rolling_origin(s, models, LEADS, wind)
    rows["period"] = np.where(pd.to_datetime(rows.day) >= HOLDOUT_FROM, "holdout", "dev")
    dev, ho = rows[rows.period == "dev"], rows[rows.period == "holdout"]

    # selection on dev only (pre-registered rule)
    dev_mae, dev_tab = mae_table(dev)
    mean_mae = {nm: float(np.mean([dev_mae[l][nm] for l in LEADS])) for nm in ["gbm"] + NEW}
    best = min(NEW, key=lambda nm: mean_mae[nm])
    chosen = best if mean_mae[best] < mean_mae["gbm"] else "gbm"

    ho_mae, ho_tab = mae_table(ho)
    vs_gbm_dev, t_dev_gbm = cmp_table(dev, NEW, "gbm", a.boot)
    vs_gbm_ho, t_ho_gbm = cmp_table(ho, NEW, "gbm", a.boot)
    vs_per_ho, t_ho_per = cmp_table(ho, [chosen, "gbm"], "persistence", a.boot)
    vs_yes_ho, t_ho_yes = cmp_table(ho[ho.lead < 24], [chosen, "gbm"], "yesterday", a.boot)

    # portal head to head on the hold-out, issue age 0 h and 0-3 h
    port, issues = load_portal(a.city)
    hp = add_portal(ho, port, issues)
    h2h, h2h_lines = [], ["| lead | issue age | model | n | days | model MAE | portal MAE | difference | 95% CI |", "|---|---|---|---|---|---|---|---|---|"]
    for lead in [1, 3, 6]:
        for col, lab in (("portal0", "0 h"), ("portal3", "0 to 3 h")):
            r = hp[hp.lead == lead].dropna(subset=POINT + [col])
            for nm in ["persistence", "gbm", chosen] if chosen != "gbm" else ["persistence", "gbm"]:
                x = paired(r, nm, col, a.boot)
                if not x["n"]:
                    continue
                h2h.append({"lead": lead, "issue_age": lab, "model": nm, **{k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in x.items()}})
                h2h_lines.append(f"| {lead} h | {lab} | {nm} | {x['n']} | {x['days']} | {f(x['mae_a'])} | {f(x['mae_b'])} | {f(x['diff'])} | [{f(x['diff_lo'])}, {f(x['diff_hi'])}] |")

    # 80% range
    rg = ranges(s, exo, wind)
    rg["period"] = np.where(pd.to_datetime(rg.day) >= HOLDOUT_FROM, "holdout", "dev")
    cov_lines = ["| period | lead | n | days | inside the 80% range | mean width (AQI points) |", "|---|---|---|---|---|---|"]
    cov = []
    for per in ["dev", "holdout"]:
        for lead in LEADS:
            r = rg[(rg.period == per) & (rg.lead == lead)].dropna(subset=["lo", "hi"])
            if not len(r):
                continue
            inside = ((r.actual >= r.lo) & (r.actual <= r.hi)).to_numpy()
            # day bootstrap for coverage
            u, inv = np.unique(r.day.to_numpy(), return_inverse=True)
            hit, cnt = np.bincount(inv, inside), np.bincount(inv)
            rng = np.random.default_rng(0); idx = rng.integers(0, len(u), (a.boot, len(u)))
            bc = hit[idx].sum(1) / cnt[idx].sum(1)
            c = {"period": per, "lead": lead, "n": len(r), "days": len(u), "coverage": float(inside.mean()),
                 "lo": float(np.percentile(bc, 2.5)), "hi": float(np.percentile(bc, 97.5)), "width": float((r.hi - r.lo).mean())}
            cov.append(c)
            cov_lines.append(f"| {per} | {lead} h | {c['n']} | {c['days']} | {100*c['coverage']:.1f}% [{100*c['lo']:.1f}, {100*c['hi']:.1f}] | {c['width']:.0f} |")

    def clean(d):
        return {f"{k[0]}|{k[1]}": {kk: (None if isinstance(vv, float) and np.isnan(vv) else (float(vv) if isinstance(vv, (np.floating, float)) else vv)) for kk, vv in v.items()} for k, v in d.items()}

    res = {"generated_at": pd.Timestamp.now(tz="UTC").isoformat(), "city": a.city, "bootstrap": a.boot,
           "series": f"{s.index.min():%Y-%m-%d %H:%M} to {s.index.max():%Y-%m-%d %H:%M} UTC",
           "holdout_from_karachi_day": str(HOLDOUT_FROM.date()), "dev_days": int(dev.day.nunique()), "holdout_days": int(ho.day.nunique()),
           "dev_mean_mae": mean_mae, "chosen": chosen, "dev_mae": dev_mae, "holdout_mae": ho_mae,
           "dev_vs_gbm": clean(vs_gbm_dev), "holdout_vs_gbm": clean(vs_gbm_ho), "holdout_vs_persistence": clean(vs_per_ho),
           "holdout_vs_yesterday": clean(vs_yes_ho), "holdout_vs_portal": h2h, "range80": cov}
    OUT_JSON.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")

    # Skill file for the served model, same shape as forecast-skill-2026-12-03.json, measured over
    # every scored day (development and hold-out together), plus the 80% range's coverage.
    allr = rows
    hp_all = add_portal(allr, port, issues)   # reported in the record; the app's claim uses the hold-out only
    sk = {"generated_at": res["generated_at"], "city": a.city, "leads": LEADS, "bootstrap": a.boot,
          "series_range": res["series"], "test_days": int(allr.day.nunique()), "holdout_days": int(ho.day.nunique()), "served_model": chosen,
          "note": "MAE over all scored days (30 Oct to 17 Dec). head_to_head against the portal, issue age 0 h, on the HOLD-OUT "
                  "only (3 to 17 Dec), because the served model was chosen on the earlier days; "
                  "range80 coverage by lead on the hold-out (3 to 17 Dec) and on all days.",
          "mae": {}, "head_to_head": [], "range80": {}}
    for nm in [chosen, "gbm", "persistence"]:
        for lead in LEADS:
            r = allr[allr.lead == lead].dropna(subset=POINT)
            sk["mae"].setdefault(nm, {})[str(lead)] = round(float((r[nm] - r.actual).abs().mean()), 3)
    for lead in [1, 3, 6]:
        r = hp[hp.lead == lead].dropna(subset=POINT + ["portal0"])     # hold-out only: the strict test
        for nm in sorted({chosen, "gbm", "persistence"}):
            x = paired(r, nm, "portal0", a.boot)
            if x["n"]:
                sk["head_to_head"].append({"lead": lead, "model": nm, "issue_age_h": 0, "n": x["n"], "days": x["days"],
                                           "model_mae": round(float(x["mae_a"]), 3), "portal_mae": round(float(x["mae_b"]), 3),
                                           "diff": round(float(x["diff"]), 3), "diff_lo": round(float(x["diff_lo"]), 3),
                                           "diff_hi": round(float(x["diff_hi"]), 3)})
    for lead in LEADS:
        for per, rr in (("holdout", rg[rg.period == "holdout"]), ("all", rg)):
            r = rr[rr.lead == lead].dropna(subset=["lo", "hi"])
            if len(r):
                sk["range80"].setdefault(str(lead), {})[per] = {
                    "n": len(r), "days": int(r.day.nunique()),
                    "coverage": round(float(((r.actual >= r.lo) & (r.actual <= r.hi)).mean()), 4),
                    "width": round(float((r.hi - r.lo).mean()), 1)}
    SKILL_OUT.write_text(json.dumps(sk, indent=1), encoding="utf-8")

    md = f"""# Forecast with weather inputs (forecast-met) scored as pre-registered (18 Dec 2026)

Generated by `scripts/score_forecasts_met_2026_12_18.py`. Protocol fixed beforehand in
`docs/research/forecast-met-preregistration-2026-12-18.md`. Series {res['series']}; 500 blanked as on 3 Dec.
Development period {res['dev_days']} test days (30 Oct to 2 Dec); hold-out {res['holdout_days']} test days (from 3 Dec).

## Selection (development period only)

Mean MAE over leads 1, 3, 6, 12, 24 h: {", ".join(f"{k} {v:.1f}" for k, v in mean_mae.items())}. **Chosen: `{chosen}`.**

## MAE by lead, development period

{dev_tab}

## MAE by lead, hold-out

{ho_tab}

## New candidates against the 3 Dec gbm, development period

{t_dev_gbm}

## New candidates against the 3 Dec gbm, hold-out

{t_ho_gbm}

## Hold-out against persistence

{t_ho_per}

## Hold-out against same hour yesterday (leads 1 to 12 h)

{t_ho_yes}

## Hold-out against the Punjab portal's forecast

{chr(10).join(h2h_lines)}

## The 80% range (quantile boosting plus split-conformal widening)

{chr(10).join(cov_lines)}
"""
    OUT_MD.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
