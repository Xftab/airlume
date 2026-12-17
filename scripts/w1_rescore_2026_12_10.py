r"""W1 re-score, the gas rule in code, and the city index (10 Dec 2026).

    K:\airlume\.venv\Scripts\python.exe K:\airlume\scripts\w1_rescore_2026_12_10.py

Supersedes `w1_rescore_2026_12_07.py`, which is kept as the record of that day. Three
things changed and this script measures all of them on one pass of the archive.

**1. The gas rule is now in the code**, so W1 has two arms worth reporting:

    portal_rule  - `aqi_from_concentrations(..., ts=ts)`. What airlume now computes,
                   and what the portal publishes: from 12 Nov a reported PM index is
                   used alone. THIS IS THE W1 FIGURE TO QUOTE.
    table_only   - the same call without `ts`: the maximum over all six pollutants,
                   which is what EPA Punjab's published Annexure IV table says to do
                   and what the code did until today. Reported so the previous W1
                   figure stays reproducible from this script.
    stored       - the frozen `aqi_computed` column, for traceability only. Never a
                   measurement of the code (the 95.74% mislabel of 28 Nov came from
                   reading it as one).

**2. The hold-out is no longer empty.** An exact rate on the hold-out means nothing
unless some hour in it could have told the two arms apart, so this prints the count of
DECISIVE hours - hours where a gas sub-index out-reads PM on the published table -
beside every exact rate, and lists them.

**3. The portal names its own dominant pollutant**, and that field is independent of
reconstructing its arithmetic. On decisive hours it should name a gas before 12 Nov
and PM after it. That cross-tabulation is the strongest single piece of evidence for
the rule and is computed here.

Also re-measures the city index (`claude/31` section 3): the published city AQI as the
rounded mean of the published station AQIs, restricted to hours where the archive holds
exactly the portal's own `n_stations`, with the share of those hours that average in a
station published at 500.

Day-block bootstrap, 2,000 resamples, seed 7. Writes data/eval/w1_rescore_2026-12-10.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from airlume.aqi import (aqi_estimate, aqi_from_concentrations, band_for,  # noqa: E402
                         city_index, portal_scale_at, sub_index)
from airlume.config import ROOT  # noqa: E402
from airlume.pipeline import archive  # noqa: E402

START = pd.Timestamp("2026-10-17", tz="Asia/Karachi")
GAS_OFF = pd.Timestamp("2026-11-12 00:00", tz="Asia/Karachi")
HOLDOUT_FROM = pd.Timestamp("2026-12-07 18:00", tz="Asia/Karachi")
GAS_LABELS = {"NO2", "O3", "CO", "SO2"}


def _nan(v) -> float:
    return np.nan if v is None else float(v)


def portal_rule(r) -> float:
    """What airlume computes now: the portal's own combination rule for that hour."""
    a, _ = aqi_from_concentrations(r.pm25, r.pm10, portal_scale_at(r.ts),
                                   r.o3, r.no2, r.so2, r.co, ts=r.ts)
    return _nan(a)


def table_only(r) -> float:
    """The published table's own answer: the maximum over all six pollutants."""
    a, _ = aqi_from_concentrations(r.pm25, r.pm10, portal_scale_at(r.ts),
                                   r.o3, r.no2, r.so2, r.co)
    return _nan(a)


def pm_and_gas(r) -> tuple[float, float, str | None]:
    """(PM sub-index, highest gas sub-index, which gas) on the table in force."""
    sc = portal_scale_at(r.ts)
    pm, _ = aqi_from_concentrations(r.pm25, r.pm10, sc)
    best, which = None, None
    for g, v in (("o3", r.o3), ("no2", r.no2), ("so2", r.so2), ("co", r.co)):
        s = sub_index(g, v, sc)
        if s is not None and (best is None or s > best):
            best, which = s, g
    return _nan(pm), _nan(best), which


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
            "decisive_hours": int(sub.decisive.sum()),
            "exact_pct": round(float((e == 0).mean() * 100), 2),
            "exact_ci95": [round(float(v), 2) for v in np.percentile(ex, [2.5, 97.5])],
            "within1_pct": round(float((e <= 1).mean() * 100), 2),
            "mae": round(float(e.mean()), 3),
            "mae_ci95": [round(float(v), 3) for v in np.percentile(ma, [2.5, 97.5])],
            "off_by_more_than_1": int((e > 1).sum()), "max_abs": int(e.max())}


def station_part() -> tuple[dict, pd.DataFrame]:
    # W1 is a Lahore measurement and stays one: from 11 Dec 2026 `readings` also
    # holds the rest of the network, which is scored separately.
    df = archive.load_lahore_readings()
    df = df[(df.source == "punjab_epa") & df.aqi.notna()].copy()
    df["pkt"] = df.ts.dt.tz_convert("Asia/Karachi")
    df = df[df.pkt >= START]
    excluded = int((df.aqi >= 500).sum())
    d = df[df.aqi < 500].copy()

    parts = [pm_and_gas(r) for r in d.itertuples()]
    d["pm_index"] = [a for a, _, _ in parts]
    d["gas_index"] = [b for _, b, _ in parts]
    d["gas_poll"] = [c for _, _, c in parts]
    d["decisive"] = d.pm_index.notna() & d.gas_index.notna() & (d.gas_index > d.pm_index)
    d["portal_rule"] = [portal_rule(r) for r in d.itertuples()]
    d["table_only"] = [table_only(r) for r in d.itertuples()]
    d["stored"] = d.aqi_computed.astype(float)
    d["names_gas"] = d.portal_dominant.astype(str).str.upper().isin(GAS_LABELS)

    since, hold = d.pkt >= GAS_OFF, d.pkt > HOLDOUT_FROM
    dec = d[d.decisive]
    before, after = dec[dec.pkt < GAS_OFF], dec[dec.pkt >= GAS_OFF]
    res = {
        "span_pkt": [str(d.pkt.min()), str(d.pkt.max())],
        "rows_scored": int(len(d)), "rows_portal_500_excluded": excluded,
        "pct_excluded": round(excluded / (len(d) + excluded) * 100, 1),
        "W1_portal_rule": score(d, "portal_rule"),
        "W1_portal_rule_since_12nov": score(d[since], "portal_rule"),
        "table_only": score(d, "table_only"),
        "table_only_since_12nov": score(d[since], "table_only"),
        "stored_column_for_trace_only": score(d, "stored"),
        "holdout_portal_rule": score(d[hold], "portal_rule"),
        "holdout_table_only": score(d[hold], "table_only"),
        # The portal's own dominant-pollutant label on hours where a gas out-reads PM.
        # Independent of our arithmetic: it is the portal saying which it used.
        "dominant_label_on_decisive_hours": {
            "before_12nov": {"n": int(len(before)), "names_a_gas": int(before.names_gas.sum())},
            "from_12nov": {"n": int(len(after)), "names_a_gas": int(after.names_gas.sum())},
        },
        "decisive_hours_total": int(d.decisive.sum()),
        "last_decisive_hour_pkt": str(dec.pkt.max()) if not dec.empty else None,
        "decisive_hours_in_holdout": [
            {"pkt": str(r.pkt), "station": r.station_id, "portal": float(r.aqi),
             "portal_names": str(r.portal_dominant), "pm_index": float(r.pm_index),
             "gas_index": float(r.gas_index), "gas": r.gas_poll,
             "portal_rule": float(r.portal_rule), "table_only": float(r.table_only)}
            for r in d[hold & d.decisive].sort_values("pkt").itertuples()],
        "portal_rule_misses_by_portal_dominant":
            d[(d.aqi - d.portal_rule).abs() > 1].portal_dominant.fillna("blank")
            .value_counts().to_dict(),
    }
    return res, d


def city_part(st: pd.DataFrame) -> dict:
    """The published city index as the rounded mean of the published station indices."""
    full = archive.load_lahore_readings()
    full = full[(full.source == "punjab_epa") & full.aqi.notna()].copy()
    full["pkt"] = full.ts.dt.tz_convert("Asia/Karachi")
    full = full[full.pkt >= START]

    ct = archive.load_all("city_hourly")
    ct = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & ct.aqi.notna()].copy()
    ct["pkt"] = ct.ts.dt.tz_convert("Asia/Karachi")
    ct = ct[ct.pkt >= START]

    est = [aqi_estimate(r.pm25, r.pm10, portal_scale_at(r.ts))[0] for r in full.itertuples()]
    full = full.assign(aqi_est=[e if e is not None else a for e, a in zip(est, full.aqi)],
                       capped=(full.aqi >= 500).astype(int))
    g = full.groupby("ts").agg(n=("aqi", "size"), capped=("capped", "sum"),
                               aqis=("aqi", list), ests=("aqi_est", list)).reset_index()
    m = ct.merge(g, on="ts")
    out = {"matched_city_hours": int(len(m)),
           "portal_states_no_n_stations": int(m.n_stations.isna().sum()),
           "we_are_short_of_a_stated_count": int((m.n < m.n_stations).sum())}

    # The scored set is every hour where we hold the station set the portal averaged.
    # The portal states `n_stations` on only some hours; where it does not, the test is
    # that we hold the whole registered network. Both arms are reported separately
    # below, with the degradation on incomplete hours as the control: if the filter
    # rather than the rule were doing the work, accuracy would not fall away with the
    # number of missing stations, and it does.
    full_n = int(g.n.max())
    stated = m[m.n == m.n_stations]
    blank_full = m[m.n_stations.isna() & (m.n == full_n)]
    m = pd.concat([stated, blank_full]).sort_values("ts").copy()
    out |= {"arm_portal_stated_count": int(len(stated)),
            "arm_blank_count_full_network": int(len(blank_full)),
            "registered_network_size": full_n}
    if m.empty:
        return out | {"full_set_hours": 0}
    m["pred"] = [city_index(v) for v in m.aqis]
    m["pred_est"] = [city_index(v) for v in m.ests]
    e = (m.aqi - m.pred).abs()
    capped = m[m.capped > 0].copy()
    capped["lift"] = capped.pred_est - capped.aqi
    out |= {
        "full_set_hours": int(len(m)),
        "span_pkt": [str(m.pkt.min()), str(m.pkt.max())],
        "rounded_mean_exact": int((e == 0).sum()),
        "rounded_mean_exact_pct": round(float((e == 0).mean() * 100), 2),
        "rounded_mean_mae": round(float(e.mean()), 3),
        "rounded_mean_max_abs": int(e.max()),
        "hours_after_holdout_line": int((m.pkt > HOLDOUT_FROM).sum()),
        "hours_after_holdout_line_exact":
            int((e[m.pkt > HOLDOUT_FROM] == 0).sum()),
        "hours_averaging_a_capped_station": int(len(capped)),
        "pct_averaging_a_capped_station": round(len(capped) / len(m) * 100, 1),
        "lift_median": None if capped.empty else int(capped.lift.median()),
        "lift_mean": None if capped.empty else int(round(capped.lift.mean())),
        "lift_max": None if capped.empty else int(capped.lift.max()),
        # The effect is heavily skewed, so a median alone understates the tail and a
        # mean alone overstates the typical hour. Report the shape.
        "lift_p75": None if capped.empty else int(capped.lift.quantile(0.75)),
        "lift_p90": None if capped.empty else int(capped.lift.quantile(0.90)),
        "hours_understated_by_10_or_more": int((capped.lift >= 10).sum()),
        "hours_understated_by_50_or_more": int((capped.lift >= 50).sum()),
        "hours_whose_published_band_changes": int(sum(
            1 for r in capped.itertuples()
            if band_for(int(r.aqi)).label != band_for(min(500, int(r.pred_est))).label)),
    }
    # Control: accuracy must fall away as the station set gets less complete. If it did
    # not, the restriction rather than the rule would be producing the 100%.
    all_m = ct.merge(g, on="ts")
    all_m = all_m.assign(pred=[city_index(v) for v in all_m.aqis])
    all_m = all_m.assign(err=(all_m.aqi - all_m.pred).abs())
    ctrl = {}
    for name, sub in (
        ("stated_count_and_we_match", all_m[all_m.n == all_m.n_stations]),
        ("blank_count_full_network", all_m[all_m.n_stations.isna() & (all_m.n == full_n)]),
        ("blank_count_one_station_short", all_m[all_m.n_stations.isna() & (all_m.n == full_n - 1)]),
        ("blank_count_more_than_one_short", all_m[all_m.n_stations.isna() & (all_m.n < full_n - 1)]),
        ("short_of_a_stated_count", all_m[all_m.n < all_m.n_stations]),
    ):
        ctrl[name] = ({"n": 0} if sub.empty else
                      {"n": int(len(sub)),
                       "exact_pct": round(float((sub.err == 0).mean() * 100), 2),
                       "mae": round(float(sub.err.mean()), 3)})
    out["completeness_control"] = ctrl
    return out


def main() -> int:
    res, d = station_part()
    res = {"generated": str(pd.Timestamp.now(tz="Asia/Karachi"))} | res
    res["city_index"] = city_part(d)
    print(json.dumps(res, indent=2, default=str))
    out = ROOT / "data" / "eval" / "w1_rescore_2026-12-10.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"written {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
