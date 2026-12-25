"""Every number in Paper 1 that is not already in a weekly JSON (24 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_numbers_2026_12_24.py

Paper 1 audits the Punjab portal's published AQI. The weekly scripts
(`w1_rescore_2026_12_10.py`, `portal_reconstruction_2026_12_11.py`,
`portal_revisions_2026_12_17.py`) give W1, the Lahore city index, the cap effect and the
revisions. This script adds what the paper needs beyond them, on the same archive:

1. The 3 Nov 2026 PM2.5 table change: on hours where the old and new table disagree and
   PM2.5 sets the published index, which table the portal matches, before and after.
2. The PM2.5 band edges fitted from the portal, by era, against Annexure IV.
3. The top of the scale before and after 3 Nov (500 published for anything above 400).
4. The gas rule: every decisive station-hour (a gas out-reads PM on the published table),
   with the portal's own dominant-pollutant label. Saved row by row for the figure.
5. Lahore city index: six candidate aggregation rules on the hours where the station set
   is complete.
6. The network city index with first-read station values and the city value of the same
   read, with the unregistered Chakwal station NET-036 assigned by its coordinates.
7. The same hourly PM2.5 concentration on the portal's table and on the US EPA 2024 table.
8. The cap in the city figure on hours from 3 Nov only, decisive hours outside Lahore, and the
   network's station and city counts (added after the independent check of 24 Dec).

Writes data/eval/paper1_numbers_2026-12-24.json and data/eval/paper1_rows_2026-12-24.csv.
No network, no keys.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume import aqi as A  # noqa: E402
from airlume.aqi import aqi_from_concentrations, band_for, city_index, portal_scale_at, sub_index  # noqa: E402
from airlume.config import ROOT as _R  # noqa: E402,F401
from airlume.pipeline import archive  # noqa: E402

START = pd.Timestamp("2026-10-17 00:00", tz="Asia/Karachi")
OUT = ROOT / "data" / "eval" / "paper1_numbers_2026-12-24.json"
ROWS = ROOT / "data" / "eval" / "paper1_rows_2026-12-24.csv"
GASES = ("o3", "no2", "so2", "co")


def _f(v):
    return None if v is None or pd.isna(v) else float(v)


def wilson(k: int, n: int, z: float = 1.959964) -> list[float]:
    if n == 0:
        return [float("nan")] * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 2), round(100 * (c + h), 2)]


def lahore_readings() -> pd.DataFrame:
    r = archive.load_all("readings")
    r = r[(r.source == "punjab_epa") & r.station_id.astype(str).str.startswith(archive.LAHORE_PREFIX)]
    r = r[(r.ts >= START) & r.aqi.notna()].drop_duplicates(["station_id", "ts"]).copy()
    return r


def table_change(r: pd.DataFrame) -> dict:
    """Hours where PM2.5 sets the index and the v1 and v2 tables give different PM2.5 sub-indices."""
    x = r[(r.portal_dominant == "PM25") & r.pm25.notna() & (r.aqi < 500)].copy()
    x["v1"] = [sub_index("pm25", c, "pk_portal_v1") for c in x.pm25]
    x["v2"] = [sub_index("pm25", c, "pk_portal") for c in x.pm25]
    x = x[x.v1 != x.v2]
    x["era"] = np.where(x.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM), "after", "before")
    out = {}
    for era, g in x.groupby("era"):
        out[era] = {"hours": int(len(g)), "match_old_table": int((g.aqi == g.v1).sum()),
                    "match_new_table": int((g.aqi == g.v2).sum()),
                    "span": [str(g.ts.min()), str(g.ts.max())]}
    # the change hour: last hour matching v1 only, first matching v2 only
    only1 = x[(x.aqi == x.v1) & (x.aqi != x.v2)].ts
    only2 = x[(x.aqi == x.v2) & (x.aqi != x.v1)].ts
    out["last_old_only_utc"] = str(only1.max()) if len(only1) else None
    out["first_new_only_utc"] = str(only2.min()) if len(only2) else None
    return out


def edge_fits(r: pd.DataFrame) -> dict:
    """Concentration at each band edge, from a straight line per band of published AQI."""
    x = r[(r.portal_dominant == "PM25") & r.pm25.notna() & (r.aqi < 500) & (r.aqi > 0)].copy()
    x["era"] = np.where(x.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM), "after_3nov", "before_3nov")
    bands = [(0, 50), (51, 100), (101, 150), (151, 200), (201, 300), (301, 400), (401, 500)]
    out = {}
    for era, g in x.groupby("era"):
        res = []
        for lo, hi in bands:
            b = g[(g.aqi >= lo) & (g.aqi <= hi)]
            if len(b) < 10:
                continue
            slope, icpt = np.polyfit(b.aqi.astype(float), b.pm25.astype(float), 1)
            pred = icpt + slope * b.aqi.astype(float)
            ss = ((b.pm25 - pred) ** 2).sum(); st = ((b.pm25 - b.pm25.mean()) ** 2).sum()
            res.append({"band": f"{lo}-{hi}", "n": int(len(b)), "r2": round(float(1 - ss / st), 5),
                        "conc_at_top_edge": round(float(icpt + slope * hi), 2)})
        out[era] = res
    out["annexure_iv_pm25_top_edges"] = {"50": 15, "100": 35, "150": 70, "200": 140, "300": 250, "400": 350}
    return out


def top_of_scale(r: pd.DataFrame) -> dict:
    """Station-hours whose PM sub-index on the table is above 400: what the portal published."""
    x = r[r.pm25.notna() | r.pm10.notna()].copy()
    # the unsaturated current table for both eras (the old table returns 500 for anything above 400)
    x["pm_idx"] = [max([v for v in (sub_index("pm25", _f(a), "pk_portal"), sub_index("pm10", _f(b), "pk_portal")) if v is not None] or [None])
                   if not (pd.isna(a) and pd.isna(b)) else None for a, b in zip(x.pm25, x.pm10)]
    x = x[x.pm_idx.notna() & (x.pm_idx > 400) & (x.pm_idx < 500)]
    x["era"] = np.where(x.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM), "after", "before")
    return {e: {"hours": int(len(g)), "published_500": int((g.aqi == 500).sum()),
                "published_equals_table": int((g.aqi == g.pm_idx).sum())} for e, g in x.groupby("era")}


def decisive(r: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    rows = []
    for x in r.itertuples():
        sc = portal_scale_at(x.ts)
        pm = [v for v in (sub_index("pm25", _f(x.pm25), sc), sub_index("pm10", _f(x.pm10), sc)) if v is not None]
        gs = {g: sub_index(g, _f(getattr(x, g)), sc) for g in GASES}
        gs = {g: v for g, v in gs.items() if v is not None}
        if not pm or not gs:
            continue
        g, gv = max(gs.items(), key=lambda t: t[1])
        if gv > max(pm) and x.aqi < 500:
            lab = str(x.portal_dominant) if pd.notna(x.portal_dominant) else None
            rows.append({"ts": x.ts, "station": x.station_id, "pm_index": max(pm), "gas_index": gv, "gas": g,
                         "published": float(x.aqi), "portal_names": lab,
                         "portal_names_gas": bool(lab and lab.lower() in GASES)})
    d = pd.DataFrame(rows)
    d["era"] = np.where(d.ts >= pd.Timestamp(A.PK_GAS_IGNORED_FROM), "from_12nov", "before_12nov")
    out = {}
    for e, g in d.groupby("era"):
        out[e] = {"hours": int(len(g)), "portal_names_gas": int(g.portal_names_gas.sum()),
                  "published_equals_gas_index": int((g.published == g.gas_index).sum()),
                  "published_equals_pm_index": int((g.published == g.pm_index).sum()),
                  "understatement_median": float((g.gas_index - g.published).median()),
                  "understatement_max": float((g.gas_index - g.published).max()),
                  "by_gas": {k: int(v) for k, v in g.gas.value_counts().items()},
                  "local_hours": {k: int(v) for k, v in g.ts.dt.tz_convert("Asia/Karachi").dt.hour.value_counts().sort_index().items()}}
    same = d[(d.era == "before_12nov") & d.portal_names_gas]
    out["before_12nov_label_names_same_gas"] = int((same.portal_names.str.lower() == same.gas).sum())
    return out, d


def lahore_city_rules(r: pd.DataFrame) -> dict:
    ct = archive.load_all("city_hourly")
    lc = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & ct.aqi.notna() & (ct.ts >= START)]
    lc = lc.drop_duplicates("ts", keep="last").set_index("ts")
    g = r.groupby("ts")
    res = collections.defaultdict(list)
    for ts, grp in g:
        if ts not in lc.index:
            continue
        stated = lc.at[ts, "n_stations"]
        n = len(grp)
        full = (pd.notna(stated) and int(stated) == n) or (pd.isna(stated) and n == 11)
        if not full:
            continue
        pub = float(lc.at[ts, "aqi"]); a = grp.aqi.astype(float).to_numpy()
        conc = {p: (grp[p].astype(float).mean() if grp[p].notna().any() else None) for p in ("pm25", "pm10", "o3", "no2", "so2", "co")}
        from_conc = aqi_from_concentrations(conc["pm25"], conc["pm10"], portal_scale_at(ts), conc["o3"], conc["no2"],
                                            conc["so2"], conc["co"], ts=ts)[0]
        cand = {"rounded_mean_half_up": city_index(list(a)), "rounded_mean_bankers": int(round(a.mean())),
                "aqi_of_mean_concentration": from_conc, "median": int(round(float(np.median(a)))),
                "max": int(a.max()), "min": int(a.min())}
        for k, v in cand.items():
            if v is not None:
                res[k].append(abs(pub - v))
    out = {}
    for k, e in res.items():
        e = np.array(e)
        out[k] = {"n": int(len(e)), "exact": int((e == 0).sum()), "exact_pct": round(100 * float((e == 0).mean()), 2),
                  "exact_wilson95": wilson(int((e == 0).sum()), len(e)), "mae": round(float(e.mean()), 3), "max": float(e.max())}
    return out


def us_comparison(r: pd.DataFrame) -> dict:
    """The portal's published PM2.5-set index against the US 2024 PM2.5 table at the same hourly concentration."""
    x = r[(r.portal_dominant == "PM25") & r.pm25.notna() & (r.aqi < 500)].copy()
    x["us"] = [sub_index("pm25", c, "us_2024") for c in x.pm25]
    x = x[x.us.notna()]
    d = x.us - x.aqi
    pk_mild = x.aqi <= 150             # portal: Moderate or better
    us_unh = x.us >= 151               # US: Unhealthy or worse
    return {"hours": int(len(x)), "us_minus_portal_median": float(d.median()),
            "us_minus_portal_p10_p90": [float(d.quantile(0.1)), float(d.quantile(0.9))],
            "us_higher_pct": round(100 * float((d > 0).mean()), 1),
            "portal_moderate_or_better_but_us_unhealthy_or_worse": int((pk_mild & us_unh).sum()),
            "share_of_portal_moderate_or_better_hours": round(100 * float((pk_mild & us_unh).sum() / max(pk_mild.sum(), 1)), 1),
            "portal_moderate_or_better_hours": int(pk_mild.sum()),
            "example_60ugm3": {"portal": sub_index("pm25", 60.0, "pk_portal"), "us_2024": sub_index("pm25", 60.0, "us_2024")},
            "note": "US PM2.5 AQI is a 24-h (NowCast) metric; this applies its 2024 breakpoints to the same hourly "
                    "concentration the portal uses, so it compares tables, not reported US values."}


def network_city() -> dict:
    """City index outside Lahore on first-read station values and the city value of the same read (git history)."""
    from airlume.collectors.epa_calendar import city_id_for
    from airlume.collectors.epa_network import load_network_registry
    from airlume.pipeline.registry import Registry
    from scripts.portal_revisions_2026_12_17 import _history, parse
    added, _ = parse(_history())
    reg = load_network_registry()
    lookup = {c.name.lower(): c.city_id for c in Registry.load().cities}
    reg["city_id"] = [city_id_for(str(c), lookup) for c in reg["city"]]
    cid = reg.set_index("station_id")["city_id"].dropna().to_dict()
    # NET-036 (portal station 36, archived from 19 Dec) was not in the 2 Dec registry. It was added
    # to the registry after the paper's first numbers, so it is taken out again for that variant.
    cid_fixed = {**cid, "NET-036": "PB-CKW"}
    cid = {k: v for k, v in cid.items() if k != "NET-036"}
    out = {}
    for label, mapping in (("registry_as_of_2_dec", cid), ("with_NET_036_in_Chakwal", cid_fixed)):
        st = collections.defaultdict(dict)
        for (tbl, sid, ts), vals in added.items():
            if tbl == "readings" and sid in mapping:
                st[(mapping[sid], ts)][sid] = min(vals)
        cityv = {(i, ts): sorted(v) for (tbl, i, ts), v in added.items() if tbl == "city_hourly" and i != "PB-LHE"}
        rows = []
        for key, held in st.items():
            if key not in cityv:
                continue
            t_last = max(c for c, _ in held.values())
            at = [v for c, v in cityv[key] if c <= t_last]
            if at:
                rows.append({"n": len(held), "err": abs(at[-1] - city_index([a for _, a in held.values()])), "city": key[0], "ts": key[1]})
        d = pd.DataFrame(rows)
        k, n = int((d.err == 0).sum()), len(d)
        m = d[d.n > 1]
        out[label] = {"hours": n, "cities": int(d.city.nunique()), "exact": k, "exact_pct": round(100 * k / n, 2),
                      "exact_wilson95": wilson(k, n), "multi_station_hours": int(len(m)),
                      "multi_exact": int((m.err == 0).sum()), "span": [str(d.ts.min()), str(d.ts.max())],
                      "misses_by_day": {str(a): int(b) for a, b in d[d.err > 0].ts.dt.floor("D").value_counts().sort_index().items()}}
    return out


def cap_after_change() -> dict:
    """The cap in the Lahore city figure, on complete hours from the 3 Nov change only.

    Before 3 Nov the portal published 500 for any table value above 400, so a station at 500 then
    may have been at 401-499 and no estimate is made; mixing those hours in dilutes the effect
    (independent check, 24 Dec). Same rules as w1_rescore_2026_12_10.city_index otherwise.
    """
    from airlume.aqi import aqi_estimate
    full = archive.load_lahore_readings()
    full = full[(full.source == "punjab_epa") & full.aqi.notna() & (full.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM))].copy()
    ct = archive.load_all("city_hourly")
    ct = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & ct.aqi.notna() & (ct.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM))]
    est = [aqi_estimate(r.pm25, r.pm10, portal_scale_at(r.ts))[0] for r in full.itertuples()]
    full = full.assign(aqi_est=[e if e is not None else a for e, a in zip(est, full.aqi)],
                       refused=[(e is None and a >= 500) for e, a in zip(est, full.aqi)],
                       capped=(full.aqi >= 500).astype(int))
    g = full.groupby("ts").agg(n=("aqi", "size"), capped=("capped", "sum"), refused=("refused", "sum"),
                               aqis=("aqi", list), ests=("aqi_est", list)).reset_index()
    m = ct.merge(g, on="ts")
    m = m[(m.n == m.n_stations) | (m.n_stations.isna() & (m.n == 11))].copy()
    m["pred"] = [city_index(v) for v in m.aqis]
    m["pred_est"] = [city_index(v) for v in m.ests]
    c = m[m.capped > 0].copy()
    c["lift"] = c.pred_est - c.aqi
    return {"complete_hours_after_3nov": int(len(m)), "rule_exact": int((m.pred == m.aqi).sum()),
            "hours_with_a_capped_station": int(len(c)), "pct": round(100 * len(c) / len(m), 1),
            "hours_with_a_refused_estimate": int((c.refused > 0).sum()),
            "lift_median": float(c.lift.median()), "lift_p75": float(c.lift.quantile(0.75)),
            "lift_p90": float(c.lift.quantile(0.9)), "lift_max": float(c.lift.max()),
            "lift_ge_10": int((c.lift >= 10).sum()), "lift_ge_50": int((c.lift >= 50).sum()),
            "band_changes": int(sum(1 for r in c.itertuples()
                                    if band_for(int(r.aqi)).label != band_for(min(500, int(r.pred_est))).label))}


def network_decisive() -> dict:
    """Decisive station-hours outside Lahore (all after the 12 Nov change): what the portal did."""
    r = archive.load_all("readings")
    r = r[(r.source == "punjab_epa") & r.station_id.astype(str).str.startswith("NET-") & r.aqi.notna() & (r.aqi < 500)]
    r = r.drop_duplicates(["station_id", "ts"])
    out, d = decisive(r)
    return {"span": [str(r.ts.min()), str(r.ts.max())], **out.get("from_12nov", {}),
            "stations": int(d.station.nunique()) if len(d) else 0}


def network_station_cities() -> dict:
    from airlume.collectors.epa_network import load_network_registry
    reg = load_network_registry().set_index("station_id")["city"]
    r = archive.load_all("readings")
    ids = set(r[r.station_id.astype(str).str.startswith("NET-")].station_id)
    return {"stations": len(ids), "in_registry": len(ids & set(reg.index)),
            "cities_of_registered_stations": int(reg[list(ids & set(reg.index))].nunique()),
            "not_in_registry": sorted(ids - set(reg.index))}


def main() -> int:
    r = lahore_readings()
    res = {"generated": str(pd.Timestamp.now(tz="Asia/Karachi")), "lahore_station_hours": int(len(r)),
           "span": [str(r.ts.min()), str(r.ts.max())]}
    res["table_change_3nov"] = table_change(r)
    res["pm25_edge_fits"] = edge_fits(r)
    res["top_of_scale"] = top_of_scale(r)
    res["gas_rule"], d = decisive(r)
    res["lahore_city_rules"] = lahore_city_rules(r)
    res["us_2024_comparison"] = us_comparison(r)
    res["network_city_index"] = network_city()
    res["cap_after_3nov"] = cap_after_change()
    res["network_decisive"] = network_decisive()
    res["network_station_cities"] = network_station_cities()
    res["wilson"] = {"lahore_holdout_1227_of_1230": wilson(1227, 1230), "network_5717_of_5734": wilson(5717, 5734),
                     "network_multi_1463_of_1486": wilson(1463, 1486)}
    d.to_csv(ROWS, index=False)
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
