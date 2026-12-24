"""Prospective test of the frozen 18 Dec forecast (24 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_prospective_2026_12_24.py

Plan written before scoring: docs/research/forecast-prospective-preregistration-2026-12-24.md.
Nothing about the model changes. The rolling-origin protocol of 18 Dec is run on the archive to
today, and two row sets are scored:
  P  every origin at or after 17 Dec 20:00 UTC (after the last hour the 18 Dec choice saw)
  H  every origin on a Karachi day from 3 Dec on (all days after model choice; contains P)
Weather input: the two-day-old forecast, from the scored feature file up to 18 Dec 23:00 UTC and
from the archive table weather_forecast after it (the two agree exactly where they overlap).
Writes data/eval/forecast_prospective_2026-12-24.json and docs/research/forecast-prospective-2026-12-24.md.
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

from airlume.forecast.models import all_models  # noqa: E402
from airlume.forecast.models_met import MET_COLS, Exo, QuantileRange, candidates, load_met, load_published  # noqa: E402
from airlume.forecast.scoring import day_of, folds, paired, rolling_origin  # noqa: E402
from scripts.forecast_met_robustness_2026_12_18 import dm  # noqa: E402
from scripts.score_forecasts import ARCH, CEILING, add_portal, load_city, load_portal, load_wind, read_dir  # noqa: E402
from scripts.score_forecasts_met_2026_12_18 import LEADS, MET, POINT  # noqa: E402

warnings.filterwarnings("ignore")
CUT = pd.Timestamp("2026-12-17T20:00Z")
HOLDOUT_FROM = pd.Timestamp("2026-12-03")
CHOSEN = "gbm_met_src"
COMPARATORS = ["gbm", "persistence", "yesterday", "diurnal_blend", "portal0"]
OUT_JSON = ROOT / "data" / "eval" / "forecast_prospective_2026-12-24.json"
OUT_MD = ROOT / "docs" / "research" / "forecast-prospective-2026-12-24.md"
BOOT = 2000


def met_combined() -> tuple[pd.DataFrame, dict]:
    a = load_met(MET)
    w = read_dir(ARCH / "weather_forecast" / "open_meteo_previous_day2")
    w = w[w.city_id == "PB-LHE"].copy()
    w["ts"] = pd.to_datetime(w.ts, utc=True)
    w = w.drop_duplicates("ts", keep="last").set_index("ts").sort_index()[MET_COLS].astype(float)
    ov = a.index.intersection(w.index)
    check = {"overlap_hours": int(len(ov)), "max_abs_diff": float((a.loc[ov] - w.loc[ov]).abs().to_numpy().max()) if len(ov) else None}
    m = pd.concat([a, w[w.index > a.index.max()]]).sort_index()
    check["met_span"] = [str(m.index.min()), str(m.index.max())]
    return m, check


def ranges(series, exo, aux) -> pd.DataFrame:
    from airlume.forecast.models import as_grid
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


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 4)
    if isinstance(x, np.integer):
        return int(x)
    return x


def main():
    s = load_city("PB-LHE")
    full = pd.date_range(s.index.min(), s.index.max(), freq="h", tz="UTC")
    raw = s.reindex(full)
    s = raw.mask(lambda x: x >= CEILING)
    met, met_check = met_combined()
    pl, pi = load_published(read_dir(ARCH / "forecasts" / "punjab_epa_forecast"), "PB-LHE")
    cl, ci_ = load_published(read_dir(ARCH / "forecasts" / "open_meteo_cams_forecast"), "PB-LHE")
    exo = Exo(met=met, portal=pl, portal_issues=pi, cams=cl, cams_issues=ci_)
    wind = load_wind()
    rows = rolling_origin(s, all_models() + candidates(exo), LEADS, wind)
    port, issues = load_portal("PB-LHE")
    rows = add_portal(rows, port, issues)
    rows["origin"] = pd.to_datetime(rows.origin, utc=True)
    sets = {"P_prospective": rows[rows.origin >= CUT],
            "H_pooled_holdout": rows[pd.to_datetime(rows.day) >= HOLDOUT_FROM]}
    res = {"generated_at": pd.Timestamp.now(tz="UTC").isoformat(), "chosen": CHOSEN, "cut_utc": str(CUT),
           "series": [str(s.index.min()), str(s.index.max())], "capped_hours_blanked": int((raw >= CEILING).sum()),
           "met_check": met_check, "sets": {}}
    for name, R in sets.items():
        out = {"days": int(R.day.nunique()), "day_span": [str(R.day.min()), str(R.day.max())],
               "mae": {}, "paired": [], "dm": []}
        for lead in LEADS:
            r = R[R.lead == lead].dropna(subset=POINT)
            out["mae"][str(lead)] = {m: float((r[m] - r.actual).abs().mean()) for m in POINT} | {"n": int(len(r))}
            for b in COMPARATORS:
                if b == "portal0" and lead > 6:
                    continue
                q = (r.dropna(subset=[b]) if b == "portal0" else r).sort_values("origin")
                if len(q) < 24:
                    continue
                for a in ([CHOSEN, "gbm_met"] if b == "portal0" else [CHOSEN]):
                    x = paired(q, a, b, BOOT)
                    d = (q[a] - q.actual).abs().to_numpy() - (q[b] - q.actual).abs().to_numpy()
                    hourly = dm(d, lead)
                    daily = dm(pd.Series(d, index=q.day.to_numpy()).groupby(level=0).mean().to_numpy(), 1)
                    rec = {"lead": lead, "model": a, "against": b, **x, "dm_hourly": hourly, "dm_daily": daily}
                    (out["paired"] if a == CHOSEN else out.setdefault("no_portal_input", [])).append(rec)
        fam = [x for x in out["paired"] if x["dm_hourly"].get("p") is not None]
        fam.sort(key=lambda x: x["dm_hourly"]["p"])
        run = 0.0
        for i, x in enumerate(fam):
            run = max(run, min(1.0, (len(fam) - i) * x["dm_hourly"]["p"]))
            x["dm_hourly"]["p_holm"] = round(run, 4)
        out["holm_family_size"] = len(fam)
        res["sets"][name] = out
    rg = ranges(s, exo, wind)
    rg["origin"] = pd.to_datetime(rg.origin, utc=True)
    cov = []
    for name, R in (("P_prospective", rg[rg.origin >= CUT]), ("H_pooled_holdout", rg[pd.to_datetime(rg.day) >= HOLDOUT_FROM])):
        for lead in LEADS:
            r = R[R.lead == lead].dropna(subset=["lo", "hi"])
            if not len(r):
                continue
            inside = ((r.actual >= r.lo) & (r.actual <= r.hi)).to_numpy()
            u, inv = np.unique(r.day.to_numpy(), return_inverse=True)
            hit, cnt = np.bincount(inv, inside), np.bincount(inv)
            idx = np.random.default_rng(0).integers(0, len(u), (BOOT, len(u)))
            bc = hit[idx].sum(1) / cnt[idx].sum(1)
            cov.append({"set": name, "lead": lead, "n": int(len(r)), "days": int(len(u)), "coverage": float(inside.mean()),
                        "lo": float(np.percentile(bc, 2.5)), "hi": float(np.percentile(bc, 97.5)), "width": float((r.hi - r.lo).mean())})
    res["range80"] = cov
    res = clean(res)
    OUT_JSON.write_text(json.dumps(res, indent=1), encoding="utf-8")
    lines = []
    for name, o in res["sets"].items():
        lines += [f"## {name} ({o['days']} days, {o['day_span'][0]} to {o['day_span'][1]})", "",
                  "| lead | against | n | days | model MAE | other MAE | difference | 95% CI | DM p hourly | Holm p | DM p daily |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for x in o["paired"]:
            lines.append(f"| {x['lead']} h | {x['against']} | {x['n']} | {x['days']} | {x['mae_a']:.1f} | {x['mae_b']:.1f} | "
                         f"{x['diff']:+.1f} | [{x['diff_lo']:+.1f}, {x['diff_hi']:+.1f}] | {x['dm_hourly'].get('p')} | "
                         f"{x['dm_hourly'].get('p_holm')} | {x['dm_daily'].get('p')} |")
        lines.append("")
        for x in o.get("no_portal_input", []):
            lines.append(f"- {x['model']} (never sees the portal's forecast) vs portal at {x['lead']} h: "
                         f"{x['mae_a']:.1f} against {x['mae_b']:.1f}, difference {x['diff']:+.1f} [{x['diff_lo']:+.1f}, {x['diff_hi']:+.1f}], "
                         f"daily DM p {x['dm_daily'].get('p')}")
        lines.append("")
    lines += ["## 80% range", "", "| set | lead | n | days | inside | 95% CI | mean width |", "|---|---|---|---|---|---|---|"]
    for c in res["range80"]:
        lines.append(f"| {c['set']} | {c['lead']} h | {c['n']} | {c['days']} | {100*c['coverage']:.1f}% | "
                     f"[{100*c['lo']:.1f}, {100*c['hi']:.1f}] | {c['width']:.0f} |")
    md = (f"# Prospective test of the frozen forecast (24 Dec 2026)\n\nPlan: `docs/research/forecast-prospective-preregistration-2026-12-24.md`, "
          f"written before scoring. Script: `scripts/forecast_prospective_2026_12_24.py`. Model `{CHOSEN}`, frozen 18 Dec. "
          f"Negative differences favour the model. Series {res['series'][0]} to {res['series'][1]} UTC; "
          f"{res['capped_hours_blanked']} hours at the 500 cap blanked. Weather check: {res['met_check']}.\n\n" + "\n".join(lines) + "\n")
    OUT_MD.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
