"""Score the v3 forecast candidate beside the served model (2026-12-25).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_v3_2026_12_25.py          # development and hold-out
    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\forecast_v3_2026_12_25.py --test   # planned test, after 28 days from 26 Dec

`ens_v3` is refitted every day. The served model is scored twice: refitted every 7 days, as it was
when it was chosen (`gbm_met_src`), and every day (`gbm_met_src_daily`), which is closer to the page,
where it is refitted at each new hour. The second is the fair comparison and decides the planned test.
Plan and results: docs/research/forecast-v3-2026-12-25.md. No network, no keys. About 15 minutes.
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

from airlume.forecast.models import DiurnalBlend, Persistence, SameHourYesterday  # noqa: E402
from airlume.forecast.models_met import Exo, GBMMetSrc, load_published  # noqa: E402
from airlume.forecast.models_v3 import EnsV3  # noqa: E402
from airlume.forecast.scoring import paired, rolling_origin  # noqa: E402
from scripts.forecast_met_robustness_2026_12_18 import dm  # noqa: E402
from scripts.forecast_prospective_2026_12_24 import clean, met_combined  # noqa: E402
from scripts.score_forecasts import ARCH, CEILING, add_portal, load_city, load_portal, load_wind, read_dir  # noqa: E402

warnings.filterwarnings("ignore")
LEADS = [1, 3, 6, 12, 24]
NEW, SERVED, DAILY = "ens_v3", "gbm_met_src", "gbm_met_src_daily"
OTHERS = [SERVED, DAILY, "persistence", "yesterday", "diurnal_blend", "portal0"]
TEST_FROM, TEST_DAYS = pd.Timestamp("2026-12-26"), 28


class ServedDaily(GBMMetSrc):
    name = DAILY


def all_rows() -> pd.DataFrame:
    s = load_city("PB-LHE")
    s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="h", tz=None if s.index.tz else "UTC"))
    s = s.mask(lambda x: x >= CEILING)
    met, _ = met_combined()
    pl, pi = load_published(read_dir(ARCH / "forecasts" / "punjab_epa_forecast"), "PB-LHE")
    cl, ci = load_published(read_dir(ARCH / "forecasts" / "open_meteo_cams_forecast"), "PB-LHE")
    exo, wind = Exo(met=met, portal=pl, portal_issues=pi, cams=cl, cams_issues=ci), load_wind()
    a = rolling_origin(s, [Persistence(), SameHourYesterday(), DiurnalBlend(), GBMMetSrc(exo)], LEADS, wind)
    b = rolling_origin(s, [EnsV3(exo), ServedDaily(exo)], LEADS, wind, block_days=1)
    r = a.merge(b[["origin", "lead", NEW, DAILY]], on=["origin", "lead"])
    port, issues = load_portal("PB-LHE")
    r = add_portal(r, port, issues)
    r["day"] = pd.to_datetime(r.day)
    return r


def compare(rows: pd.DataFrame, others=OTHERS) -> list[dict]:
    out = []
    for lead in LEADS:
        r = rows[rows.lead == lead].dropna(subset=[NEW, SERVED, "yesterday"]).sort_values("origin")
        for b in others:
            q = r.dropna(subset=[b])
            if (b == "portal0" and lead > 6) or len(q) < 24:
                continue
            d = (q[NEW] - q.actual).abs().to_numpy() - (q[b] - q.actual).abs().to_numpy()
            out.append({"lead": lead, "against": b, **paired(q, NEW, b, 2000), "p": dm(d, lead).get("p")})
    ps = sorted((x for x in out if x["p"] is not None), key=lambda x: x["p"])
    run = 0.0
    for i, x in enumerate(ps):
        run = max(run, min(1.0, (len(ps) - i) * x["p"])); x["p_holm"] = run
    return out


def decide(rows: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    """The planned decision. Whole days are resampled together for all leads.
    Overall: mean over the five leads of MAE(new) - MAE(served, daily), 95% interval.
    Per lead: 99% interval (five leads). Adopt only if the overall interval is below 0 and no lead's
    99% interval is above 0."""
    r = rows.dropna(subset=[NEW, DAILY, "actual"])
    r = r.assign(d=(r[NEW] - r.actual).abs() - (r[DAILY] - r.actual).abs())
    s = r.pivot_table(index="day", columns="lead", values="d", aggfunc="sum").reindex(columns=LEADS).fillna(0).to_numpy()
    n = r.pivot_table(index="day", columns="lead", values="d", aggfunc="count").reindex(columns=LEADS).fillna(0).to_numpy()
    k = np.random.default_rng(seed).integers(0, len(s), size=(n_boot, len(s)))
    boot = s[k].sum(1) / n[k].sum(1)
    lead = {int(h): {"diff": float(s[:, i].sum() / n[:, i].sum()), "lo99": float(np.percentile(boot[:, i], .5)),
                     "hi99": float(np.percentile(boot[:, i], 99.5))} for i, h in enumerate(LEADS)}
    m = boot.mean(1)
    lo, hi = float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
    return {"days": int(len(s)), "mean_diff": float((s.sum(0) / n.sum(0)).mean()), "lo95": lo, "hi95": hi, "leads": lead,
            "adopt": bool(hi < 0 and not any(x["lo99"] > 0 for x in lead.values()))}


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--test", action="store_true"); a = ap.parse_args()
    r = all_rows()
    if a.test:
        t = r[r.day >= TEST_FROM]
        days = sorted(t.day.unique())
        if len(days) <= TEST_DAYS:
            print(f"{len(days)} of {TEST_DAYS} days so far. Nothing is scored before the window is complete."); return 1
        t = t[t.day <= days[TEST_DAYS - 1]]
        sets, name = {"planned_test": t}, "forecast_v3_planned_test.json"
    else:
        sets = {"development": r[r.day < "2026-12-03"], "holdout_3_to_24_dec": r[(r.day >= "2026-12-03") & (r.day <= "2026-12-24")],
                "last_week_18_to_24_dec": r[(r.origin >= pd.Timestamp("2026-12-17T20:00Z")) & (r.day <= "2026-12-24")]}
        name = "forecast_v3_2026-12-25.json"
    res = {"new": NEW, "served": SERVED, "sets": {k: compare(v) for k, v in sets.items()},
           "decision_rule_applied": {k: decide(v) for k, v in sets.items()}}
    (ROOT / "data" / "eval" / name).write_text(json.dumps(clean(res), indent=1), encoding="utf-8")
    for k, v in res["sets"].items():
        print(f"\n{k}\n| lead | against | n | days | new | other | difference | 95% CI | Holm p |\n|---|---|---|---|---|---|---|---|---|")
        for x in v:
            print(f"| {x['lead']} h | {x['against']} | {x['n']} | {x['days']} | {x['mae_a']:.1f} | {x['mae_b']:.1f} | {x['diff']:+.1f} | "
                  f"[{x['diff_lo']:+.1f}, {x['diff_hi']:+.1f}] | {x.get('p_holm', float('nan')):.3f} |")
    print("\nPlanned rule applied (binding only for planned_test):")
    for k, v in res["decision_rule_applied"].items():
        print(k, json.dumps(v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
