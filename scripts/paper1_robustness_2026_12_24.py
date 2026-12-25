"""Robustness checks for Paper 1 (24 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_robustness_2026_12_24.py

Everything is read at the paper's data cut, commit 79d1b482 (archive to 24 Dec 2026
11:00 PKT): the CSVs are unpacked from git into a temporary folder and the revision
history is read up to that commit, so later collection does not move any number.

1. Rivals to the gas rule on every decisive station-hour after 12 Nov, Lahore and the
   network: trailing 8-hour and 24-hour averaging, and suppression of gas readings.
2. Day-clustered bootstrap intervals for the headline shares.
3. Predicted against published 500, the hours the exactness scores leave out.
4. The .5 ties that separate rounding half up from half to even in the city rule.

Writes data/eval/paper1_robustness_2026-12-24.json. Needs git; no network, no keys.
"""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume import aqi as A  # noqa: E402
from airlume.aqi import aqi_estimate, aqi_from_concentrations, city_index, portal_scale_at, sub_index  # noqa: E402
from airlume.pipeline import archive  # noqa: E402
from scripts import paper1_numbers_2026_12_24 as P  # noqa: E402
from scripts.portal_revisions_2026_12_17 import PATHS, parse  # noqa: E402

CUT = "79d1b482"
OUT = ROOT / "data" / "eval" / "paper1_robustness_2026-12-24.json"
PKT = "Asia/Karachi"
HOLDOUT_AFTER = pd.Timestamp("2026-12-07 18:00", tz=PKT)
CHANGE_SEEN_BY = pd.Timestamp("2026-11-13 19:00", tz=PKT)   # latest bound of the gas-rule change
GASES = ("o3", "no2", "so2", "co")
POLLUTANTS = ("pm25", "pm10", *GASES)
# rival name -> (window in hours, which pollutants are averaged)
AVERAGING = {"gases_8h_pm_hourly": (8, GASES), "gases_24h_pm_hourly": (24, GASES),
             "all_8h": (8, POLLUTANTS), "all_24h": (24, POLLUTANTS)}
# the share of the window's hours that must be held (the current hour always is)
COMPLETENESS = {"any_hours_held": 0.0, "at_least_75pct": 0.75}


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def unpack_cut(folder: Path) -> Path:
    """The archive CSVs exactly as committed at the cut."""
    with tarfile.open(fileobj=io.BytesIO(_git("archive", "--format=tar", CUT, "data/archive"))) as tar:
        for m in tar.getmembers():
            if m.isfile() and m.name.endswith(".csv") and ".." not in m.name:
                target = folder / m.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(m).read())
    return folder / "data" / "archive"


def history_at_cut() -> list[str]:
    out = _git("log", "-p", "-U0", "--format=@@@ %cI", CUT, "--", *PATHS)
    return out.decode("utf-8", "replace").split("\n")


def day_of(ts: pd.Series) -> pd.Series:
    return ts.dt.tz_convert(PKT).dt.date


def day_bootstrap(hit, days, n_boot: int = 2000, seed: int = 7) -> dict:
    """A share with a percentile interval from resampling whole days (ratio of sums)."""
    d = pd.DataFrame({"hit": np.asarray(hit, dtype=float), "day": np.asarray(days)})
    g = d.groupby("day").hit.agg(["sum", "size"])
    k, n = g["sum"].to_numpy(), g["size"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(n_boot, len(g)))
    boot = 100 * k[idx].sum(axis=1) / n[idx].sum(axis=1)
    return {"k": int(k.sum()), "n": int(n.sum()), "days": int(len(g)),
            "pct": round(100 * float(k.sum() / n.sum()), 2),
            "day_bootstrap95": [round(float(np.percentile(boot, q)), 2) for q in (2.5, 97.5)]}


def is_tie(total: int, n: int) -> tuple[bool, bool]:
    """(the mean total/n ends in .5, half-up and half-even then disagree). Integer arithmetic."""
    q, rem = divmod(2 * int(total), int(n))
    tie = rem == 0 and q % 2 == 1
    return tie, bool(tie and (q // 2) % 2 == 0)


# ---------------------------------------------------------------- readings

def readings(prefix: str, start=None) -> pd.DataFrame:
    r = archive.load_all("readings")
    r = r[(r.source == "punjab_epa") & r.station_id.astype(str).str.startswith(prefix)]
    if start is not None:
        r = r[r.ts >= start]
    r = r.drop_duplicates(["station_id", "ts"]).sort_values(["station_id", "ts"]).reset_index(drop=True)
    for p in POLLUTANTS:
        r[p] = r[p].astype(float)
    return r


def predict(row, gases_count: bool = False, drop: str | None = None) -> int | None:
    """The portal function at this hour. `drop` removes one gas; gases_count takes the maximum of all."""
    v = {p: (None if pd.isna(row[p]) or p == drop else float(row[p])) for p in POLLUTANTS}
    return aqi_from_concentrations(v["pm25"], v["pm10"], portal_scale_at(row["ts"]), v["o3"], v["no2"],
                                   v["so2"], v["co"], ts=None if gases_count else row["ts"])[0]


# ---------------------------------------------------------------- 1. rivals

def trailing_means(r: pd.DataFrame, hours: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per station, the mean and the count of each pollutant over the `hours` ending at each row."""
    means = pd.DataFrame(index=r.index, columns=list(POLLUTANTS), dtype=float)
    counts = means.copy()
    for _, g in r.groupby("station_id"):
        roll = g.set_index("ts")[list(POLLUTANTS)].rolling(f"{hours}h", min_periods=1)
        means.loc[g.index] = roll.mean().to_numpy()
        counts.loc[g.index] = roll.count().to_numpy()
    return means, counts


def rival_frame(r: pd.DataFrame, hours: int, averaged: tuple, share: float) -> pd.Series:
    """The rival's prediction per row (NaN where a window is too incomplete): maximum of all sub-indices."""
    means, counts = trailing_means(r, hours)
    out = r[["ts", *POLLUTANTS]].copy()
    short = pd.Series(False, index=r.index)
    for p in averaged:
        out[p] = means[p].where(r[p].notna())          # a pollutant absent this hour stays absent
        short |= r[p].notna() & (counts[p] < share * hours)
    pred = [np.nan if short[i] else predict(row, gases_count=True) for i, row in out.iterrows()]
    return pd.Series(pred, index=r.index, dtype=float)


def compare(x: pd.DataFrame, rival: str) -> dict:
    """Rival against the PM-only rule on the same rows; `differ` rows are the only ones that can separate them."""
    x = x[x[rival].notna()]
    diff = x[x[rival] != x.pm_only]
    return {"hours": int(len(x)), "rival_exact": int((x[rival] == x.aqi).sum()),
            "pm_only_exact": int((x.pm_only == x.aqi).sum()),
            "same_prediction_cannot_separate": int(len(x) - len(diff)),
            "predictions_differ": int(len(diff)),
            "differ_rival_exact": int((diff[rival] == diff.aqi).sum()),
            "differ_pm_only_exact": int((diff.pm_only == diff.aqi).sum()),
            "differ_days": int(day_of(diff.ts).nunique()) if len(diff) else 0}


def rivals(r: pd.DataFrame) -> dict:
    r = r.copy()
    gas_idx, gas_name, pm_idx = [], [], []
    for row in r.itertuples():
        sc = portal_scale_at(row.ts)
        g = {p: sub_index(p, P._f(getattr(row, p)), sc) for p in GASES}
        g = {p: v for p, v in g.items() if v is not None}
        pm = [v for v in (sub_index(p, P._f(getattr(row, p)), sc) for p in ("pm25", "pm10")) if v is not None]
        top = max(g.items(), key=lambda t: t[1]) if g else (None, None)
        gas_name.append(top[0])
        gas_idx.append(np.nan if top[1] is None else top[1])
        pm_idx.append(max(pm) if pm else np.nan)
    r["gas"], r["gas_idx"], r["pm_idx"] = gas_name, gas_idx, pm_idx
    r["pm_only"] = [predict(row) for _, row in r.iterrows()]
    after = (r.ts >= pd.Timestamp(A.PK_GAS_IGNORED_FROM)) & (r.aqi < 500)
    dec = after & r.pm_idx.notna() & (r.gas_idx > r.pm_idx)

    d = r[dec]
    out = {"post_change_station_hours": int(after.sum()), "decisive_hours": int(len(d)),
           "decisive_days": int(day_of(d.ts).nunique()), "decisive_stations": int(d.station_id.nunique()),
           "decisive_by_gas": {k: int(v) for k, v in d.gas.value_counts().items()},
           "pm_only_exact_on_decisive": int((d.pm_only == d.aqi).sum()),
           "averaging": {}}
    for comp, share in COMPLETENESS.items():
        for name, (hours, averaged) in AVERAGING.items():
            r[name] = rival_frame(r, hours, averaged, share)
            out["averaging"].setdefault(name, {})[comp] = {
                "decisive": compare(r[dec], name), "all_post_change": compare(r[after], name)}

    # Suppression. Removing every gas before the maximum IS the PM-only rule whenever PM is
    # reported, so the two cannot be told apart from the index. Removing only the leading
    # gas can be, where a second gas also exceeds PM.
    r["drop_leading_gas"] = [predict(row, gases_count=True, drop=row["gas"]) if m else np.nan
                             for (_, row), m in zip(r.iterrows(), dec)]
    no_pm = after & r.pm_idx.isna() & r.gas_idx.notna()
    out["suppression"] = {
        "all_gases": {"note": "identical to PM-only on every hour with particulates; only an hour "
                              "without them, after the change is certain, could separate the two",
                      "hours_without_pm_from_rule_date": [
                          {"station": x.station_id, "pkt": str(x.ts.tz_convert(PKT)), "published": float(x.aqi),
                           "portal_names": str(x.portal_dominant), "gas_index": float(x.gas_idx),
                           "after_change_bracket": bool(x.ts > CHANGE_SEEN_BY)} for x in r[no_pm].itertuples()]},
        "leading_gas_only": compare(r[dec], "drop_leading_gas"),
        "gas_concentration_still_published_on_decisive_hours": int(sum(
            pd.notna(row[row["gas"]]) for _, row in r[dec].iterrows())),
    }
    return out


# ---------------------------------------------------------------- 3. the 500 confusion table

def confusion_500(r: pd.DataFrame) -> dict:
    pred = pd.Series([predict(row) for _, row in r.iterrows()], index=r.index, dtype=float)

    def table(mask) -> dict:
        a, p = r.aqi[mask], pred[mask]
        cell = {}
        for an, am in (("published_500", a >= 500), ("published_below_500", a < 500)):
            cell[an] = {"predicted_500": int((am & (p >= 500)).sum()),
                        "predicted_below_500": int((am & (p < 500)).sum()),
                        "no_prediction": int((am & p.isna()).sum())}
        missed = (a >= 500) & (p < 500)
        cell["published_500_but_predicted_below"] = [
            {"station": x.station_id, "pkt": str(x.ts.tz_convert(PKT)), "predicted": int(p[x.Index]),
             **{g: float(getattr(x, g)) for g in ("pm25", "so2") if pd.notna(getattr(x, g))}}
            for x in r[mask][missed].itertuples()]
        return cell

    new = r.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM)
    return {"all": table(r.ts.notna()), "before_3nov": table(~new), "from_3nov": table(new)}


# ---------------------------------------------------------------- city hours

def lahore_city_hours(r: pd.DataFrame) -> pd.DataFrame:
    """Complete Lahore city-hours (the paper's definition) with their station values."""
    ct = archive.load_all("city_hourly")
    ct = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & ct.aqi.notna() & (ct.ts >= P.START)]
    ct = ct.drop_duplicates("ts", keep="last")
    g = r.groupby("ts").agg(n=("aqi", "size"), aqis=("aqi", list)).reset_index()
    m = ct[["ts", "aqi", "n_stations"]].merge(g, on="ts")
    return m[(m.n == m.n_stations) | (m.n_stations.isna() & (m.n == 11))].reset_index(drop=True)


def network_city_hours(added) -> pd.DataFrame:
    """Outside Lahore: first-read station values and the city value of the same read (NET-036 in Chakwal)."""
    from airlume.collectors.epa_calendar import city_id_for
    from airlume.collectors.epa_network import load_network_registry
    from airlume.pipeline.registry import Registry

    reg = load_network_registry()
    lookup = {c.name.lower(): c.city_id for c in Registry.load().cities}
    cid = {s: city_id_for(str(c), lookup) for s, c in zip(reg.station_id, reg.city)}
    cid["NET-036"] = "PB-CKW"
    held: dict = {}
    for (tbl, sid, ts), vals in added.items():
        if tbl == "readings" and cid.get(sid):
            held.setdefault((cid[sid], ts), {})[sid] = min(vals)
    city = {(i, ts): sorted(v) for (tbl, i, ts), v in added.items() if tbl == "city_hourly" and i != "PB-LHE"}
    rows = []
    for key, st in held.items():
        if key not in city:
            continue
        t_last = max(c for c, _ in st.values())
        at = [v for c, v in city[key] if c <= t_last]
        if at:
            rows.append({"city": key[0], "ts": key[1], "aqi": at[-1], "n": len(st),
                         "aqis": [a for _, a in st.values()]})
    return pd.DataFrame(rows).sort_values(["city", "ts"]).reset_index(drop=True)


def ties(m: pd.DataFrame) -> dict:
    multi = m[m.n > 1]
    flags = [is_tie(sum(v), len(v)) for v in multi.aqis]
    t = multi[[a for a, _ in flags]]
    test = multi[[b for _, b in flags]]
    return {"multi_station_hours": int(len(multi)), "ties": int(len(t)), "ties_that_test": int(len(test)),
            "testing_published_half_up": int(sum(int(a) == city_index(v) for a, v in zip(test.aqi, test.aqis))),
            "testing_published_half_even": int(sum(int(a) == round(sum(v) / len(v))
                                                   for a, v in zip(test.aqi, test.aqis))),
            "testing_days": int(day_of(test.ts).nunique()) if len(test) else 0}


def cap_hours() -> pd.DataFrame:
    """Complete Lahore hours from 3 Nov, flagged where a station published 500."""
    full = archive.load_lahore_readings()
    full = full[(full.source == "punjab_epa") & full.aqi.notna() & (full.ts >= pd.Timestamp(A.PK_PORTAL_V2_FROM))]
    m = lahore_city_hours(full)
    return m.assign(capped=[max(v) >= 500 for v in m.aqis])


def revision_hours(rep: pd.DataFrame) -> pd.DataFrame:
    """Every Lahore city-hour, flagged where the final value differs from the first read
    (the definition of portal_revisions_2026_12_17.lahore_city)."""
    lc = rep[(rep.table == "city_hourly") & (rep.id == "PB-LHE") & rep.old.notna() & rep.new.notna()]
    per = lc.sort_values("commit").groupby("ts").agg(first=("old", "first"), final=("new", "last"))
    ct = archive.load_all("city_hourly")
    lhe = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & (ct.ts >= P.START)]
    changed = set(per[per["first"] != per.final].index)
    return pd.DataFrame({"ts": lhe.ts.to_list(), "changed": [t in changed for t in lhe.ts]})


def station_shares(r: pd.DataFrame, gases_count: bool = False) -> tuple[pd.Series, pd.Series]:
    x = r[r.aqi < 500]
    hit = pd.Series([predict(row, gases_count=gases_count) == row["aqi"] for _, row in x.iterrows()], index=x.index)
    return hit, day_of(x.ts)


def run() -> dict:
    added, replaced = parse(history_at_cut())
    lhr, net = readings("LHR-", P.START), readings("NET-")
    lhr, net = lhr[lhr.aqi.notna()].reset_index(drop=True), net[net.aqi.notna()].reset_index(drop=True)
    res = {"data_cut_commit": CUT, "lahore_station_hours": int(len(lhr)), "network_station_hours": int(len(net))}

    res["gas_rule_rivals"] = {"lahore": rivals(lhr), "network": rivals(net)}

    city, ncity, cap, rev = lahore_city_hours(lhr), network_city_hours(added), cap_hours(), revision_hours(replaced)
    hit, days = station_shares(lhr)
    hold = lhr.loc[hit.index, "ts"] > HOLDOUT_AFTER
    multi = ncity[ncity.n > 1]
    multi_hit = [int(a) == city_index(v) for a, v in zip(multi.aqi, multi.aqis)]
    res["day_clustered"] = {
        "station_lahore": day_bootstrap(hit, days),
        "station_lahore_table_only": day_bootstrap(*station_shares(lhr, gases_count=True)),
        "station_lahore_holdout": day_bootstrap(hit[hold], days[hold]),
        "station_network": day_bootstrap(*station_shares(net)),
        "city_rule_lahore": day_bootstrap([int(a) == city_index(v) for a, v in zip(city.aqi, city.aqis)],
                                          day_of(city.ts)),
        "city_rule_network_multi": day_bootstrap(multi_hit, day_of(multi.ts)),
        "city_rule_network_multi_by_city": {**day_bootstrap(multi_hit, multi.city), "unit": "city"},
        "hours_with_capped_station": day_bootstrap(cap.capped, day_of(cap.ts)),
        "city_hours_revised": day_bootstrap(rev.changed, day_of(rev.ts)),
    }
    res["confusion_500"] = {"lahore": confusion_500(lhr), "network": confusion_500(net)}
    res["half_ties"] = {"lahore_complete": ties(city), "network": ties(ncity)}
    return res


def main() -> int:
    keep = archive.ARCHIVE
    with tempfile.TemporaryDirectory() as tmp:
        archive.ARCHIVE = unpack_cut(Path(tmp))
        try:
            res = run()
        finally:
            archive.ARCHIVE = keep
    text = json.dumps(res, indent=1, default=str)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
