"""W1 re-score after the 2 Dec 2026 table edits, plus the gas-rule test (7 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\w1_rescore_2026_12_07.py

Definition (file 22, unchanged): every stored station-hour from 17 Oct 2026 PKT,
source punjab_epa, portal AQI present and below 500. The AQI is RECOMPUTED from
the stored concentrations with the code as it is now, on the portal table in force
at that hour (`aqi.portal_scale_at`). The frozen `aqi_computed` column is never read
for scoring; it is reported once, separately, so the 28 Nov figure can be traced.

Two things are scored on the same rows:
  code      - `aqi_from_concentrations` exactly as in airlume/aqi.py
  gas_rule  - the same, except from 12 Nov 2026 00:00 PKT a reported PM index is
              used alone and gases count only when PM is missing. This is a
              hypothesis found on 7 Dec from this archive (in-sample); it is not in
              airlume/aqi.py. Hours collected after 7 Dec 18:00 PKT (strictly later) are its hold-out.

Day-block bootstrap, 2,000 resamples, seed 7. Writes data/eval/w1_rescore_2026-12-07.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from airlume.aqi import aqi_from_concentrations, portal_scale_at  # noqa: E402
from airlume.config import ROOT  # noqa: E402
from airlume.pipeline import archive  # noqa: E402

START = pd.Timestamp("2026-10-17", tz="Asia/Karachi")
GAS_OFF = pd.Timestamp("2026-11-12 00:00", tz="Asia/Karachi")  # inside 11 Nov 18:00 - 13 Nov 19:00 PKT
HOLDOUT_FROM = pd.Timestamp("2026-12-07 18:00", tz="Asia/Karachi")


def code_aqi(r) -> float:
    a, _ = aqi_from_concentrations(r.pm25, r.pm10, scale=portal_scale_at(r.ts),
                                   o3=r.o3, no2=r.no2, so2=r.so2, co=r.co)
    return np.nan if a is None else a


def gas_rule_aqi(r) -> float:
    if r.pkt >= GAS_OFF:
        pm, _ = aqi_from_concentrations(r.pm25, r.pm10, scale=portal_scale_at(r.ts))
        if pm is not None:
            return pm
    return code_aqi(r)


def score(sub: pd.DataFrame, col: str) -> dict:
    sub = sub.dropna(subset=[col])
    if sub.empty:
        return {"n": 0}
    e = (sub.aqi - sub[col]).abs()
    days = sub.pkt.dt.date
    blocks = [e[days == d].to_numpy() for d in sorted(days.unique())]
    rng = np.random.default_rng(7)
    ex, ma = [], []
    for _ in range(2000):
        c = np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
        ex.append((c == 0).mean() * 100)
        ma.append(c.mean())
    return {"n": int(len(e)), "days": int(days.nunique()),
            "exact_pct": round(float((e == 0).mean() * 100), 2),
            "exact_ci95": [round(float(v), 2) for v in np.percentile(ex, [2.5, 97.5])],
            "within1_pct": round(float((e <= 1).mean() * 100), 2),
            "mae": round(float(e.mean()), 3),
            "mae_ci95": [round(float(v), 3) for v in np.percentile(ma, [2.5, 97.5])],
            "off_by_more_than_1": int((e > 1).sum()), "max_abs": int(e.max())}


def main() -> int:
    df = archive.load_lahore_readings()  # Lahore only (11 Dec 2026)
    df = df[(df.source == "punjab_epa") & df.aqi.notna()].copy()
    df["pkt"] = df.ts.dt.tz_convert("Asia/Karachi")
    df = df[df.pkt >= START]
    excluded_500 = int((df.aqi >= 500).sum())
    d = df[df.aqi < 500].copy()
    d["code"] = [code_aqi(r) for r in d.itertuples()]
    d["gas_rule"] = [gas_rule_aqi(r) for r in d.itertuples()]
    since = d.pkt >= GAS_OFF
    hold = d.pkt > HOLDOUT_FROM
    res = {
        "generated": str(pd.Timestamp.now(tz="Asia/Karachi")),
        "span_pkt": [str(d.pkt.min()), str(d.pkt.max())],
        "rows_scored": int(len(d)), "rows_portal_500_excluded": excluded_500,
        "code_all": score(d, "code"),
        "code_since_12nov": score(d[since], "code"),
        "gas_rule_all": score(d, "gas_rule"),
        "gas_rule_since_12nov": score(d[since], "gas_rule"),
        "holdout_after_7dec_code": score(d[hold], "code"),
        "holdout_after_7dec_gas_rule": score(d[hold], "gas_rule"),
        "stored_aqi_computed_for_trace_only": score(d.assign(s=d.aqi_computed.astype(float)), "s"),
    }
    miss = d[(d.aqi - d.code).abs() > 1]
    res["code_misses_by_portal_dominant"] = miss.portal_dominant.fillna("blank").value_counts().to_dict()
    print(json.dumps(res, indent=2))
    out = ROOT / "data" / "eval" / "w1_rescore_2026-12-07.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"written {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
