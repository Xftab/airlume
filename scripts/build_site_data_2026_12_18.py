"""Build the data snapshot the Airlume forecast website draws (18 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\build_site_data_2026_12_18.py

Reads the CSV archive and the scored result files only. Every number on the site comes from
this file; the page itself computes nothing but layout. The forecast is fitted here exactly as the
app serves it (airlume/forecast/serve.py): portal series only, history before the origin only.

Writes docs/site/site-data.json.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.aqi import band_for  # noqa: E402
from airlume.forecast import serve  # noqa: E402
from airlume.insights import portal_advisory as adv  # noqa: E402
from airlume.pipeline import archive  # noqa: E402
from airlume.pipeline.registry import KNOWN_AREAS, OSM_AREAS_FILE  # noqa: E402
from airlume.spatial import field  # noqa: E402

OUT = ROOT / "docs" / "site" / "site-data.json"
TZ = "Asia/Karachi"


def iso(t) -> str:
    return pd.Timestamp(t).tz_convert(TZ).strftime("%Y-%m-%dT%H:%M")


def r1(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 1)


def full_days(n: int) -> int:
    """Days of hourly scored rows: a part day counts only with 12 or more rows (361 rows are 15 days, not 16)."""
    return n // 24 + (1 if n % 24 >= 12 else 0)


def with_full_days(by_lead: dict) -> dict:
    return {lead: {**v, "days_full": full_days(v["n"])} for lead, v in by_lead.items()}


def no_nan(o):
    """Replace NaN and +-Infinity with None anywhere in the tree, so the JSON is always valid (allow_nan=False)."""
    if isinstance(o, dict):
        return {k: no_nan(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [no_nan(v) for v in o]
    if isinstance(o, (float, np.floating)) and not np.isfinite(o):
        return None
    return o


def season_block(s: pd.Series) -> dict:
    """Every published Lahore city hour held, as bare integers from the first hour; None where no value is held."""
    full = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="h"))
    return {"from": iso(full.index[0]), "aqi": [None if pd.isna(v) else int(v) for v in full]}


def cities_block(city: pd.DataFrame, now: pd.Timestamp) -> list:
    """The latest published AQI of every other Punjab city, with its last 24 hours. Readings only: no forecast is made for them."""
    reg = pd.read_csv(ROOT / "data" / "registry" / "cities.csv").set_index("city_id")
    c = city[(city.source == serve.PORTAL_SOURCE) & city.aqi.notna()].copy()
    c["ts"] = pd.to_datetime(c.ts, utc=True)
    c = c[c.ts <= now + pd.Timedelta(hours=1)]
    out = []
    for cid, g in c.groupby("city_id"):
        if cid not in reg.index:
            continue
        v = g.drop_duplicates("ts", keep="last").set_index("ts").aqi.sort_index()
        last = v.index.max()
        day = v.reindex(pd.date_range(last - pd.Timedelta(hours=23), last, freq="h"))
        r = reg.loc[cid]
        out.append({"id": cid, "name": r["name"], "lat": round(float(r.lat), 4), "lon": round(float(r.lon), 4), "aqi": int(v.iloc[-1]),
                    "at": iso(last), "day": [None if pd.isna(x) else int(x) for x in day]})
    return sorted(out, key=lambda r: r["name"])


STATIC = ("index.html", "copy.json", "og.png", "sw.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png")


def copy_static(folder: Path) -> None:
    """When building somewhere else (the publishing job), put the page's own files beside the data."""
    for name in STATIC:
        src = OUT.parent / name
        if src.exists() and src.parent.resolve() != folder.resolve():
            shutil.copyfile(src, folder / name)


# area names that are also everyday words in English or Roman Urdu, or the name of another city: never read as a place
NOT_A_PLACE = {"asal", "bole", "burj", "dhund", "heir", "islamabad", "kacha", "kharak", "mull", "sundar", "theh", "theri"}


def areas_block() -> dict:
    """Lahore places with no station, and the app's tested way of estimating the air there (2 Jan 2027).

    The method, its limits and its measured errors are read from airlume/spatial/field.py, so the page
    and the app cannot drift apart. Coordinates are OpenStreetMap's; KNOWN_AREAS wins, as in the app.
    """
    osm = pd.read_csv(OSM_AREAS_FILE)
    key = lambda n: " ".join(re.sub(r"[^a-z0-9]+", " ", str(n).lower()).split())
    places = {key(r.name): [r.name, r.lat, r.lon] for r in osm.itertuples(index=False)}
    known = {k: v for k, v in KNOWN_AREAS.items() if k not in ("dha", "gulberg")}   # stations answer for these two
    for k, (lat, lon) in known.items():
        places[k] = [places[k][0] if k in places else k.title(), lat, lon]
    places["cantt"] = ["Lahore Cantt", *KNOWN_AREAS["cantt"]]
    places = {k: v for k, v in places.items() if k and k not in NOT_A_PLACE}
    # the search key is the name in lower case; it is written out only where the two differ
    return {"places": [[v[0][:1].upper() + v[0][1:], round(float(v[1]), 4), round(float(v[2]), 4)] + ([] if key(v[0]) == k else [k]) for k, v in sorted(places.items())],
            "known": sorted(known),
            "power": field.POWER, "min_stations": field.MIN_STATIONS, "max_km": field.MAX_NEAREST_KM, "at_station_km": field.AT_STATION_KM,
            "error": [[lo, m] for lo, _, m, _ in field.MEASURED_MAE_BY_LEVEL], "tested": field.VALIDATION}


def main(out: Path = OUT) -> int:
    city = archive.load_all("city_hourly")
    p = city[(city.city_id == "PB-LHE") & (city.source == serve.PORTAL_SOURCE)].copy()
    p["ts"] = pd.to_datetime(p.ts, utc=True)
    p = p[p.ts <= pd.Timestamp.now(tz="UTC") + pd.Timedelta(hours=1)]   # a mis-dated row must never become "now"
    s = p.drop_duplicates("ts", keep="last").set_index("ts").sort_index()["aqi"].astype(float)
    origin = s.index.max()

    exo = serve.exo_from_archive(archive.load_all)
    aux = serve.wind_aux(archive.load_lahore_readings())
    fc, model, skill, caption = serve.own_forecast_best(s, aux, exo, hours=24)

    # published forecasts: the latest issue of each at or before the origin
    f = archive.load_all("forecasts")
    f["issued_at"] = pd.to_datetime(f.issued_at, utc=True); f["target_ts"] = pd.to_datetime(f.target_ts, utc=True)
    others = {}
    for src, lab in (("punjab_epa_forecast", "portal"), ("open_meteo_cams_forecast", "cams")):
        d = f[(f.source == src) & (f.city_id == "PB-LHE") & (f.issued_at <= origin)]
        if d.empty:
            continue
        last = d.issued_at.max()
        d = d[(d.issued_at == last) & (d.target_ts > origin)].sort_values("target_ts")
        others[lab] = {"issued": iso(last), "points": [[iso(t), int(a)] for t, a in zip(d.target_ts, d.aqi)]}

    obs = s[s.index > origin - pd.Timedelta(hours=72)]
    hist = [[iso(t), int(v)] for t, v in obs.items()]

    # 7 x 24 grid, portal figures only, local days
    wk = s[s.index > origin - pd.Timedelta(days=7)]
    grid = [[iso(t), int(v)] for t, v in wk.items()]
    wmax, wmin = wk.idxmax(), wk.idxmin()

    # stations: latest reading of each Lahore station
    reg = pd.read_csv(ROOT / "data" / "registry" / "stations.csv")
    reg = reg[reg.station_id.str.startswith(archive.LAHORE_PREFIX)]
    rd = archive.load_lahore_readings()
    rd["ts"] = pd.to_datetime(rd.ts, utc=True)
    st = []
    for r in reg.itertuples():
        x = rd[rd.station_id == r.station_id].sort_values("ts")
        if x.empty:
            st.append({"id": r.station_id, "name": r.name, "lat": r.lat, "lon": r.lon, "aqi": None, "at": None})
            continue
        z = x.iloc[-1]
        st.append({"id": r.station_id, "name": r.name, "lat": round(float(r.lat), 5), "lon": round(float(r.lon), 5),
                   "aqi": None if pd.isna(z.aqi) else int(z.aqi), "at": iso(z.ts),
                   "pm25": r1(z.pm25), "pm10": r1(z.pm10),
                   "dominant": None if pd.isna(z.portal_dominant) else str(z.portal_dominant)})

    met = json.loads((ROOT / "data" / "eval" / "forecast_met_2026-12-18.json").read_text(encoding="utf-8"))
    rb_path = ROOT / "data" / "eval" / "forecast_met_robustness_2026-12-18.json"
    rb = json.loads(rb_path.read_text(encoding="utf-8")) if rb_path.exists() else {"dm": []}
    w1 = json.loads((ROOT / "data" / "eval" / "w1_rescore_2026-12-17.json").read_text(encoding="utf-8"))

    def cmp(table, keys):
        out = []
        for k in keys:
            v = met[table].get(k)
            if v:
                out.append({"lead": int(k.split("|")[0]), "model": k.split("|")[1], "diff": r1(v["diff"]),
                            "lo": r1(v["diff_lo"]), "hi": r1(v["diff_hi"]), "mae": r1(v["mae_a"]), "base_mae": r1(v["mae_b"])})
        return out

    leads = [1, 3, 6, 12, 24]
    data = {
        "generated": pd.Timestamp.now(tz=TZ).strftime("%Y-%m-%dT%H:%M"),
        "city": "Lahore",
        "now": {"aqi": int(s.iloc[-1]), "at": iso(origin), "band": band_for(int(min(s.iloc[-1], 500))).label,
                "yesterday": int(s.get(origin - pd.Timedelta(hours=24))) if origin - pd.Timedelta(hours=24) in s.index else None},
        # health advisory, adapted from the Punjab portal's page by code (airlume/insights/portal_advisory.py)
        "advisory": {"source": adv.SOURCE_LINE, "mask_note": adv.MASK_NOTE,
                     "bands": [{"label": a.band_label, "range": a.aqi_range, "public": list(a.general_public),
                                "vulnerable": list(a.vulnerable_groups), "mask": a.mask_advised, "n95": a.n95_advised}
                               for a in adv.all_advisories()]},
        "built_from": {"generated_pkt": pd.Timestamp.now(tz=TZ).strftime("%Y-%m-%dT%H:%M"), "last_city_hour_pkt": iso(origin)},
        "history": hist,
        "forecast": {"model": model, "caption": caption, "headline": serve.headline(skill, model),
                     # the range comes from models of its own, so the estimate can fall just outside it (20:00 and 21:00 on 1 Jan 2027): widen it to hold the estimate, never narrow it
                     "points": [{"t": iso(r.t), "aqi": int(round(r.aqi)), "lo": None if pd.isna(r.lower) else int(round(min(r.lower, r.aqi))),
                                 "hi": None if pd.isna(r.upper) else int(round(max(r.upper, r.aqi))), "lead": int(r.lead)} for r in fc.itertuples()]},
        "others": others,
        "week": {"cells": grid, "max": [iso(wmax), int(wk.max())], "min": [iso(wmin), int(wk.min())]},
        "stations": st,
        "areas": areas_block(),
        "season": season_block(s),
        "cities": cities_block(city, pd.Timestamp.now(tz="UTC")),
        "scores": {
            "series": met["series"], "dev_days": met["dev_days"], "holdout_days": met["holdout_days"],
            # holdout_days and each lead's "days" count calendar days, part days included; the *_full figures are what the page prints
            "holdout_days_full": full_days(met["holdout_mae"]["1"]["n"]),
            "holdout_from": met["holdout_from_karachi_day"], "chosen": met["chosen"], "dev_mean_mae": met["dev_mean_mae"],
            "holdout_mae": with_full_days(met["holdout_mae"]), "dev_mae": met["dev_mae"],
            "vs_old": cmp("holdout_vs_gbm", [f"{l}|gbm_met_src" for l in leads]),
            "vs_persistence": cmp("holdout_vs_persistence", [f"{l}|{m}" for l in leads for m in ("gbm_met_src", "gbm")]),
            "vs_portal": [{"lead": h["lead"], "model": h["model"], "n": h["n"], "days": h["days"], "mae": r1(h["mae_a"]),
                           "portal_mae": r1(h["mae_b"]), "diff": r1(h["diff"]), "lo": r1(h["diff_lo"]), "hi": r1(h["diff_hi"])}
                          for h in met["holdout_vs_portal"] if h["issue_age"] == "0 h"],
            # exploratory, not pre-registered: Diebold-Mariano (HLN) on the hold-out rows, hourly NW lag h-1
            "dm_tests": int(rb.get("holm_family_size", {}).get("holdout") or sum(1 for x in rb["dm"] if x["period"] == "holdout" and x["hourly"].get("p") is not None)),
            "dm_holdout": [{"lead": x["lead"], "against": x["against"], "n": x["hourly"]["n"], "p": x["hourly"].get("p"), "p_holm": x["hourly"].get("p_holm"),
                            "p_daily": x["daily"].get("p")} for x in rb["dm"] if x["period"] == "holdout"],
            "no_portal_input_vs_portal": [{"lead": x["lead"], "model": x["model"], "n": x["n"], "mae": x["mae"], "portal_mae": x["portal_mae"],
                                           "diff": x["hourly"].get("mean_diff"), "p": x["hourly"].get("p"), "p_daily": x["daily"].get("p")}
                                          for x in rb.get("no_portal_input_vs_portal", [])],
            "range80": [{"period": c["period"], "lead": c["lead"], "coverage": round(100 * c["coverage"], 1),
                         "lo": round(100 * c["lo"], 1), "hi": round(100 * c["hi"], 1), "width": round(c["width"])}
                        for c in met["range80"]],
        },
        "reconstruction": {
            "w1_exact_pct": w1["W1_portal_rule"]["exact_pct"], "w1_ci95": w1["W1_portal_rule"]["exact_ci95"],
            "w1_rows": w1["W1_portal_rule"]["n"], "w1_mae": w1["W1_portal_rule"]["mae"],
            "city_exact": w1["city_index"]["rounded_mean_exact"], "city_hours": w1["city_index"]["full_set_hours"],
            "capped_hours_pct": w1["city_index"]["pct_averaging_a_capped_station"], "span": w1["span_pkt"],
        },
    }
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(no_nan(data), indent=1, default=str, allow_nan=False)
    text = re.sub(r"\[[^\[\]{}\"]*\]", lambda m: re.sub(r"\s+", "", m.group(0)), text)   # number lists on one line
    out.write_text(text, encoding="utf-8")
    copy_static(out.parent)
    print(f"wrote {out} ({out.stat().st_size} bytes); model {model}; origin {iso(origin)}; {len(fc)} forecast hours")
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(OUT))
    sys.exit(main(Path(ap.parse_args().out)))
