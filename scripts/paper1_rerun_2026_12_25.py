"""Every number in Paper 1 on one data cut, commit bc998b50 (25 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_rerun_2026_12_25.py

The paper's scripts each read "the archive as it is now" and write a file with their own
date in the name. This runner reads the archive CSVs and the git history at one commit,
runs those scripts unchanged, and writes their results under new names, so no earlier
result file is overwritten:

    data/eval/paper1_w1_rescore_2026-12-25.json
    data/eval/paper1_portal_reconstruction_2026-12-25.json
    data/eval/paper1_portal_revisions_2026-12-25.json
    data/eval/paper1_numbers_2026-12-25.json  (and paper1_rows_2026-12-25.csv)
    data/eval/paper1_robustness_2026-12-25.json
    data/eval/paper1_extras_2026-12-25.json

The extras are numbers the draft quoted with no script behind them: coverage, series
sizes, the agency's daily-report fits, the exact-decimal rounding rate, the averaging
windows of 14 to 24 October and the timing of the 3 November changes. The portal's daily
calendar is NOT here: its rows are not in the archive, so that figure stays as read on
11 Dec. Needs git; no network, no keys.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume import aqi as A  # noqa: E402
from airlume.pipeline import archive  # noqa: E402
from scripts import paper1_numbers_2026_12_24 as P  # noqa: E402
from scripts import paper1_robustness_2026_12_24 as R  # noqa: E402
from scripts import portal_reconstruction_2026_12_11 as PR  # noqa: E402
from scripts import portal_revisions_2026_12_17 as PV  # noqa: E402
from scripts import w1_rescore_2026_12_10 as W  # noqa: E402

CUT = "bc998b50"
TAG = "2026-12-25"
EVAL = ROOT / "data" / "eval"
PKT = "Asia/Karachi"


@contextlib.contextmanager
def at_cut():
    """Archive CSVs and git history as committed at CUT, for every script used here."""
    keep = (archive.ARCHIVE, PV._history, R.CUT)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            R.CUT = CUT
            archive.ARCHIVE = R.unpack_cut(Path(tmp))
            lines = R.history_at_cut()
            PV._history = lambda: lines
            yield
        finally:
            archive.ARCHIVE, PV._history, R.CUT = keep


def _quiet(fn):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn()


def _run_into(module, out_name: str, pattern: str) -> None:
    """Run a script whose output path hangs off its ROOT, and keep the file under a new name."""
    keep = module.ROOT
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data" / "eval").mkdir(parents=True)
        module.ROOT = Path(tmp)
        # portal_revisions runs git in ROOT, but its history is already patched in at_cut
        try:
            _quiet(module.main)
            (made,) = (Path(tmp) / "data" / "eval").glob(pattern)
            shutil.copyfile(made, EVAL / out_name)
        finally:
            module.ROOT = keep


# ---------------------------------------------------------------- extras

def lahore_all() -> pd.DataFrame:
    """Lahore station rows from 17 Oct, any AQI."""
    return P.lahore_readings()


def coverage(r: pd.DataFrame) -> dict:
    end = r.ts.max().tz_convert(PKT)
    cal = pd.date_range(P.START, end, freq="1h")
    held = set(r.ts.dt.tz_convert(PKT))
    hit = pd.Series([t in held for t in cal], index=cal)
    by_hour = (100 * hit.groupby(hit.index.hour).mean()).round(1)
    ct = archive.load_all("city_hourly")
    lc = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & (ct.ts >= P.START)]
    g = r.groupby("ts").size().rename("n").reset_index()
    m = lc[lc.aqi.notna()].merge(g, on="ts")
    return {"first": str(cal[0]), "last": str(cal[-1]), "calendar_hours": int(len(cal)),
            "hours_with_a_lahore_station": int(hit.sum()), "pct": round(100 * float(hit.mean()), 1),
            "pct_by_local_hour": {str(k): float(v) for k, v in by_hour.items()},
            "night_02_to_05_pct_range": [float(by_hour.loc[2:5].min()), float(by_hour.loc[2:5].max())],
            "evening_19_to_21_pct_range": [float(by_hour.loc[19:21].min()), float(by_hour.loc[19:21].max())],
            "lahore_city_hours": int(len(lc)), "matched_city_hours": int(len(m)),
            "matched_with_blank_station_count": int(m.n_stations.isna().sum()),
            "days": int(r.ts.dt.tz_convert(PKT).dt.date.nunique()),
            "stations": int(r.station_id.nunique())}


def series_sizes() -> dict:
    r = archive.load_all("readings")
    net = r[(r.source == "punjab_epa") & r.station_id.astype(str).str.startswith("NET-") & r.aqi.notna()]
    ct = archive.load_all("city_hourly")
    oth = ct[(ct.source == "punjab_epa") & (ct.city_id != "PB-LHE") & ct.aqi.notna() & (ct.ts >= net.ts.min())]
    epd = archive.load_all("epd_daily")
    return {"network_station_hours": int(len(net)), "network_below_500": int((net.aqi < 500).sum()),
            "network_at_500": int((net.aqi >= 500).sum()), "network_stations": int(net.station_id.nunique()),
            "network_span_pkt": [str(net.ts.min().tz_convert(PKT)), str(net.ts.max().tz_convert(PKT))],
            "network_days": int(net.ts.dt.tz_convert(PKT).dt.date.nunique()),
            "other_city_hours": int(len(oth)), "other_cities": int(oth.city_id.nunique()),
            "epd_readings": int(len(epd)), "epd_with_both": int((epd.conc.notna() & epd.aqi.notna()).sum()),
            "epd_span": [str(epd.date.min()), str(epd.date.max())]}


def epd_fits() -> dict:
    """The AQI 200 edge for PM2.5 as EPA Punjab's daily reports print it: a straight line of
    concentration on the printed AQI for rows at 151-200, read off at 200."""
    e = archive.load_all("epd_daily")
    e = e[(e.pollutant == "pm25") & e.conc.notna() & e.aqi.notna()].copy()
    e["year"] = e.date.astype(str).str[:4]
    out = {"pm25_rows_with_both_by_year": {k: int(v) for k, v in e.year.value_counts().sort_index().items()}}

    def fit(g):
        b = g[(g.aqi >= 151) & (g.aqi <= 200)]
        if len(b) < 10:
            return {"n": int(len(b))}
        slope, icpt = np.polyfit(b.aqi.astype(float), b.conc.astype(float), 1)
        resid = b.conc - (icpt + slope * b.aqi)
        return {"n": int(len(b)), "conc_at_200": round(float(icpt + slope * 200), 2),
                "resid_sd": round(float(resid.std()), 2)}

    for year, g in e.groupby("year"):
        out[year] = fit(g)
    out["2022_to_2024_pooled"] = fit(e[e.year.isin(["2022", "2023", "2024"])])
    return out


def _decimal_sub_index(pollutant: str, conc: float, scale: str, mode) -> int | None:
    """The portal function with the concentration rounded to one decimal as a decimal number."""
    tables = A._PK if scale == "pk_portal" else A._PK_V1
    c = float(Decimal(repr(float(conc))).quantize(Decimal("0.1"), rounding=mode))
    v = A._sub_index_pk_table(tables, pollutant, c)     # c already has one decimal
    if scale == "pk_portal_v1" and v is not None and v > A._PK_V1_SATURATES_ABOVE:
        return 500
    return v


def decimal_rounding(r: pd.DataFrame) -> dict:
    x = r[r.aqi < 500]
    out = {"n": int(len(x))}
    for name, mode in (("half_up", ROUND_HALF_UP), ("half_even", ROUND_HALF_EVEN)):
        hits = 0
        for row in x.itertuples():
            sc = A.portal_scale_at(row.ts)
            v = {p: _decimal_sub_index(p, getattr(row, p), sc, mode)
                 for p in R.POLLUTANTS if pd.notna(getattr(row, p))}
            v = {p: s for p, s in v.items() if s is not None}
            if not A.gases_count_at(row.ts) and any(p in v for p in ("pm25", "pm10")):
                v = {p: s for p, s in v.items() if p in ("pm25", "pm10")}
            hits += bool(v) and max(v.values()) == row.aqi
        out[name] = {"exact": int(hits), "pct": round(100 * hits / len(x), 2)}
    return out


def averaging_windows_october() -> dict:
    """scripts/w1_check.py on 14 to 24 Oct: hourly against 8-hour and 24-hour means, on the
    table in force then (pk_portal_v1; the gas bands are today's, not those of 24 Oct)."""
    df = archive.load_lahore_readings()
    df = df[(df.source == "punjab_epa") & df.aqi.notna()]
    df = df[df.ts < pd.Timestamp("2026-10-25 00:00", tz=PKT)].sort_values(["station_id", "ts"])
    out = []
    for _, g in df.groupby("station_id"):
        g = g.drop_duplicates("ts").set_index("ts")
        for window in (1, 8, 24):
            m = g[list(R.POLLUTANTS)].astype(float).rolling(f"{window}h", min_periods=max(1, window // 2)).mean()
            for ts, row in m.iterrows():
                v = {p: (None if pd.isna(row[p]) else float(row[p])) for p in R.POLLUTANTS}
                a = A.aqi_from_concentrations(v["pm25"], v["pm10"], "pk_portal_v1", v["o3"], v["no2"],
                                              v["so2"], v["co"])[0]
                if a is not None:
                    out.append((window, abs(a - g.at[ts, "aqi"])))
    d = pd.DataFrame(out, columns=["window", "err"])
    return {"station_hours": int(len(df)), "clock_hours": int(df.ts.dt.floor("h").nunique()),
            "last_pkt": str(df.ts.max().tz_convert(PKT)),
            **{f"mae_{w}h": round(float(g.err.mean()), 2) for w, g in d.groupby("window")},
            **{f"n_{w}h": int(len(g)) for w, g in d.groupby("window")}}


def change_timing(r: pd.DataFrame) -> dict:
    """The 3 November changes: the outer reads that bracket each of them."""
    x = r[(r.portal_dominant == "PM25") & r.pm25.notna() & (r.aqi < 500)].copy()
    x["v1"] = [A.sub_index("pm25", c, "pk_portal_v1") for c in x.pm25]
    x["v2"] = [A.sub_index("pm25", c, "pk_portal") for c in x.pm25]
    x = x[x.v1 != x.v2]
    low = x[x.pm25 <= 150]          # above 350 the old table saturates at 500: a different change
    drop = low.v1 - low.v2
    stray_day = x.ts.dt.tz_convert("UTC")
    only1 = x[(x.aqi == x.v1) & (stray_day < pd.Timestamp("2026-11-05", tz="UTC"))].ts.sort_values()
    only2 = x[(x.aqi == x.v2) & (stray_day > pd.Timestamp("2026-10-27", tz="UTC"))].ts.sort_values()
    strays = pd.concat([x[(x.aqi == x.v1) & (stray_day >= pd.Timestamp("2026-11-05", tz="UTC"))],
                        x[(x.aqi == x.v2) & (stray_day <= pd.Timestamp("2026-10-27", tz="UTC"))]])
    top = r[r.pm25.notna() | r.pm10.notna()].copy()
    top["pm_idx"] = [max([v for v in (A.sub_index("pm25", P._f(a)), A.sub_index("pm10", P._f(b))) if v is not None],
                         default=np.nan) for a, b in zip(top.pm25, top.pm10)]
    top = top[(top.pm_idx > 400) & (top.pm_idx < 500)]
    capped = top[(top.aqi == 500) & (top.ts < pd.Timestamp("2026-11-10", tz="UTC"))].ts
    opened = top[(top.aqi == top.pm_idx)].ts
    return {"last_old_edge_utc": str(only1.max()), "first_new_edge_utc": str(only2.min()),
            "stray_hours_utc": [str(t) for t in strays.ts], "max_points_lower": int(drop.max()),
            "min_points_lower": int(drop.min()),
            "conc_at_max_drop": sorted({float(v) for v in low.pm25[drop == drop.max()]}),
            "last_capped_utc": str(capped.max()), "first_opened_utc": str(opened.min())}


def decisive_extras(r: pd.DataFrame) -> dict:
    _, d = P.decisive(r)
    after = d[d.era == "from_12nov"]
    hours = after.ts.dt.tz_convert(PKT).dt.hour
    return {"after_change_local_hour_range": [int(hours.min()), int(hours.max())],
            "after_change_co": int((after.gas == "co").sum()),
            "after_change_days": int(after.ts.dt.tz_convert(PKT).dt.date.nunique()),
            "after_change_understatement_min": float((after.gas_index - after.published).min()),
            "last_named_gas_pkt": str(d[d.portal_names_gas].ts.max().tz_convert(PKT)),
            "first_named_pm_pkt": str(d[~d.portal_names_gas].ts.min().tz_convert(PKT))}


def chakwal(added) -> dict:
    """What the network city numbers owe to the one station added to the registry after scoring began."""
    m = R.network_city_hours(added)
    hit = pd.Series([int(a) == A.city_index(v) for a, v in zip(m.aqi, m.aqis)], index=m.index)
    ck, multi = m.city == "PB-CKW", m.n > 1
    miss = m[~hit & multi].copy()
    window = (miss.ts >= pd.Timestamp("2026-12-17 19:00", tz=PKT)) & (miss.ts <= pd.Timestamp("2026-12-18 00:00", tz=PKT))
    return {"multi_hours": int(multi.sum()), "multi_exact": int((hit & multi).sum()),
            "multi_cities": int(m[multi].city.nunique()), "single_hours": int((~multi).sum()),
            "single_exact": int((hit & ~multi).sum()), "multi_misses": int(len(miss)),
            "misses_17dec_window": int(window.sum()),
            "cities_in_that_window": int(miss[window].city.nunique()),
            "chakwal_hours": int(ck.sum()), "chakwal_exact": int((hit & ck).sum()), "cities": int(m.city.nunique())}


def pm10_top_band(r: pd.DataFrame) -> dict:
    """PM10-set station-hours (by the portal's label) at AQI 401 to 499, Lahore."""
    x = r[(r.portal_dominant == "PM10") & (r.aqi > 400) & (r.aqi < 500) & r.pm10.notna()]
    hit = [A.sub_index("pm10", float(c), A.portal_scale_at(t)) == a for c, t, a in zip(x.pm10, x.ts, x.aqi)]
    return {"n": int(len(x)), "exact": int(sum(hit))}


def net036_effect() -> dict:
    """What adding NET-036 to the registry changes in portal_reconstruction, on the same rows."""
    r = archive.load_all("readings")
    r = r[r.source == "punjab_epa"]
    reg = PR.load_network_registry()
    lookup = {c.name.lower(): c.city_id for c in PR.Registry.load().cities}
    reg["city_id"] = [PR.city_id_for(str(c), lookup) for c in reg["city"]]
    out = {}
    for label, table in (("without_NET_036", reg[reg.station_id != "NET-036"]), ("with_NET_036", reg)):
        w1, city = PR.network_w1(r, table), PR.network_city_index(r, table)
        out[label] = {"w1": w1["overall"], "w1_cities": w1["cities"], "w1_city_names": sorted(w1["by_city"]),
                      "city_index": city}
    return out


def extras() -> dict:
    r = lahore_all()
    added, _ = PV.parse(PV._history())
    return {"data_cut_commit": CUT, "coverage": coverage(r), "series": series_sizes(), "epd_fits": epd_fits(),
            "decimal_rounding": decimal_rounding(r.reset_index(drop=True)),
            "averaging_windows_14_to_24_oct": averaging_windows_october(),
            "change_timing_3nov": change_timing(r), "decisive": decisive_extras(r), "chakwal": chakwal(added), "pm10_top_band": pm10_top_band(r),
            "net036_effect_on_portal_reconstruction": net036_effect()}


def main() -> int:
    EVAL.mkdir(parents=True, exist_ok=True)
    with at_cut():
        _run_into(W, f"paper1_w1_rescore_{TAG}.json", "w1_rescore_*.json")
        print("w1 rescore done", flush=True)
        _run_into(PR, f"paper1_portal_reconstruction_{TAG}.json", "portal_reconstruction_*.json")
        _run_into(PV, f"paper1_portal_revisions_{TAG}.json", "portal_revisions_*.json")
        print("reconstruction and revisions done", flush=True)

        keep = P.OUT, P.ROWS
        P.OUT, P.ROWS = EVAL / f"paper1_numbers_{TAG}.json", EVAL / f"paper1_rows_{TAG}.csv"
        try:
            _quiet(P.main)
            # its three Wilson intervals are typed in for the 24 Dec counts; redo them from this cut
            res = json.loads(P.OUT.read_text(encoding="utf-8"))
        finally:
            out_path = P.OUT
            P.OUT, P.ROWS = keep
        print("numbers done", flush=True)

        rob = R.run()
        rob["data_cut_commit"] = CUT
        (EVAL / f"paper1_robustness_{TAG}.json").write_text(json.dumps(rob, indent=1, default=str) + "\n",
                                                            encoding="utf-8")
        print("robustness done", flush=True)

        d = rob["day_clustered"]
        res["data_cut_commit"] = CUT
        res["wilson"] = {f"{name}_{d[key]['k']}_of_{d[key]['n']}": P.wilson(d[key]["k"], d[key]["n"])
                         for name, key in (("lahore_holdout", "station_lahore_holdout"),
                                           ("network", "station_network"),
                                           ("network_multi", "city_rule_network_multi"))}
        out_path.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")

        (EVAL / f"paper1_extras_{TAG}.json").write_text(json.dumps(extras(), indent=1, default=str) + "\n",
                                                        encoding="utf-8")
        print("extras done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
