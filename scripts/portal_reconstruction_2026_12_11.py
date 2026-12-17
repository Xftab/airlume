r"""The three portal reconstructions outside Lahore, and the daily calendar (11 Dec 2026).

    K:\airlume\.venv\Scripts\python.exe K:\airlume\scripts\portal_reconstruction_2026_12_11.py

Run it beside `w1_rescore_2026_12_10.py` each week. That script stays the Lahore
measurement (W1 and the Lahore city index). This one measures what became measurable
on 11 Dec 2026, when the rest of the network and the portal's daily calendar started
being archived (`claude/34`):

1. **W1 outside Lahore.** The station AQI function, fitted on the eleven Lahore
   stations, scored on every archived `NET-*` station-hour below the 500 cap, overall
   and city by city. On the single live hour of 11 Dec 07:00 UTC it was 66 of 67 exact.
2. **The city index outside Lahore**, with the current-hour rule: the published city
   AQI is the rounded-half-up mean of the published AQIs of the stations reporting that
   hour. Scored on every archived hour where the portal published a city figure and we
   hold at least one station of that city; split into single- and multi-station cities,
   because a single-station city is a weak test (the mean of one value is that value).
3. **The daily calendar.** The portal's daily figure against the rounded-half-up mean
   of the archived hourly city AQIs of the same Pakistan calendar day, for every
   district whose hourly series is complete that day. On 11 Dec: 62 of 63 Lahore days.

Every rate is printed with its n. Writes data/eval/portal_reconstruction_<today>.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from airlume.aqi import aqi_from_concentrations, city_index, portal_scale_at  # noqa: E402
from airlume.collectors.epa_calendar import city_id_for  # noqa: E402
from airlume.collectors.epa_network import load_network_registry  # noqa: E402
from airlume.pipeline.registry import Registry  # noqa: E402
from airlume.config import ROOT  # noqa: E402
from airlume.pipeline import archive  # noqa: E402


def _f(v):
    return None if v is None or pd.isna(v) else float(v)


def _rate(err: pd.Series) -> dict:
    if err.empty:
        return {"n": 0}
    return {"n": int(len(err)), "exact": int((err == 0).sum()),
            "exact_pct": round(float((err == 0).mean() * 100), 2),
            "within1": int((err <= 1).sum()), "mae": round(float(err.mean()), 3)}


def network_w1(r: pd.DataFrame, reg: pd.DataFrame) -> dict:
    net = r[r.station_id.astype(str).str.startswith("NET-") & r.aqi.notna() & (r.aqi < 500)].copy()
    if net.empty:
        return {"n": 0, "note": "no network station-hours archived yet"}
    net["ours"] = [aqi_from_concentrations(_f(x.pm25), _f(x.pm10), portal_scale_at(x.ts), _f(x.o3),
                                           _f(x.no2), _f(x.so2), _f(x.co), ts=x.ts)[0]
                   for x in net.itertuples()]
    net = net.dropna(subset=["ours"])
    net["err"] = (net.aqi - net.ours).abs()
    city = reg.set_index("station_id")["city"] if "city" in reg else pd.Series(dtype=str)
    net["city"] = net.station_id.map(city).fillna("unknown")
    by_city = {c: _rate(g.err) for c, g in net.groupby("city")}
    return {"overall": _rate(net.err), "span": [str(net.ts.min()), str(net.ts.max())],
            "stations": int(net.station_id.nunique()), "cities": int(net.city.nunique()),
            "by_city": by_city}


def network_city_index(r: pd.DataFrame, reg: pd.DataFrame) -> dict:
    ct = archive.load_all("city_hourly")
    ct = ct[(ct.source == "punjab_epa") & ct.aqi.notna() & (ct.city_id != "PB-LHE")]
    net = r[r.station_id.astype(str).str.startswith("NET-") & r.aqi.notna()].copy()
    if ct.empty or net.empty or "city_id" not in reg or reg["city_id"].isna().all():
        return {"n": 0, "note": "needs archived network station-hours and city rows"}
    net["city_id"] = net.station_id.map(reg.set_index("station_id")["city_id"])
    g = net.groupby(["city_id", "ts"]).agg(aqis=("aqi", list), n=("aqi", "size")).reset_index()
    m = ct.merge(g, on=["city_id", "ts"])
    if m.empty:
        return {"n": 0}
    m["pred"] = [city_index(v) for v in m.aqis]
    m["err"] = (m.aqi - m.pred).abs()
    multi = m[m.n > 1]
    return {"all": _rate(m.err), "multi_station_hours": _rate(multi.err),
            "single_station_hours": _rate(m[m.n == 1].err),
            "cities": int(m.city_id.nunique())}


def daily_calendar() -> dict:
    cal = archive.load_all("city_daily")
    if cal.empty:
        return {"n": 0, "note": "no calendar rows archived yet"}
    ct = archive.load_all("city_hourly")
    ct = ct[(ct.source == "punjab_epa") & ct.aqi.notna()].drop_duplicates(["city_id", "ts"])
    ct = ct.assign(date=ct.ts.dt.tz_convert("Asia/Karachi").dt.date)
    g = ct.groupby(["city_id", "date"]).aqi.agg(["size", list]).reset_index()
    m = cal.dropna(subset=["city_id"]).merge(g, on=["city_id", "date"])
    m = m[m["size"] == 24].copy()
    if m.empty:
        return {"n": 0, "calendar_rows": int(len(cal)), "note": "no day with 24 archived hourly values"}
    m["pred"] = [city_index(v) for v in m["list"]]
    m["err"] = (m.aqi - m.pred).abs()
    return {"days_scored": _rate(m.err), "by_city": {c: _rate(x.err) for c, x in m.groupby("city_id")},
            "calendar_rows": int(len(cal)), "districts": int(cal.district.nunique()),
            "span": [str(cal.date.min()), str(cal.date.max())]}


def main() -> int:
    r = archive.load_all("readings")  # the network is the point here
    r = r[r.source == "punjab_epa"]
    try:
        reg = load_network_registry()
        lookup = {c.name.lower(): c.city_id for c in Registry.load().cities}
        reg["city_id"] = [city_id_for(str(c), lookup) for c in reg["city"]]
    except Exception:  # noqa: BLE001
        reg = pd.DataFrame()
    res = {"generated": str(pd.Timestamp.now(tz="Asia/Karachi")),
           "network_w1": network_w1(r, reg),
           "network_city_index_current_hour_rule": network_city_index(r, reg),
           "daily_calendar_rounded_mean_of_hourly": daily_calendar()}
    print(json.dumps(res, indent=2, default=str))
    out = ROOT / "data" / "eval" / f"portal_reconstruction_{pd.Timestamp.now(tz='Asia/Karachi'):%Y-%m-%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"written {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
