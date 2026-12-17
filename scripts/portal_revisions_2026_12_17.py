r"""Published values the portal later changed, measured from the git history (17 Dec 2026).

    K:\airlume\.venv\Scripts\python.exe K:\airlume\scripts\portal_revisions_2026_12_17.py

Each hourly commit is one read of the portal. The archive keeps only the last value it
was given for a key (`archive.export`, keep="last"), so a value the portal changed after
publishing it survives only in git. This script reads the history of
`data/archive/city_hourly/punjab_epa/` and `data/archive/readings/punjab_epa/` and
reports:

1. **Lahore city revisions.** Every Lahore city-hour whose published AQI changed between
   reads: how many, by how much, in which direction, whether the published band changed.
   An hour that changed and later returned to its first value is counted apart
   (`returned_to_first`); its cause is not established.
2. **Which published value the stations reproduce.** For each Lahore city-hour, the
   rounded-half-up mean of the station AQIs held, against (a) the first published city
   value, (b) the value in the same commit as the last station row, and (c) the final
   value the archive keeps. Split by how many of the eleven stations are held.
3. **Network station rows that were replaced.** For each, whether the replacing value
   equals the city's published value for the next hour (a reading filed one hour early).

Station values never change between reads for Lahore, so station rows are first-read
values. When the portal made a change is not observable: a revision is seen only on the
next read, and the laptop does not read every hour.

Writes data/eval/portal_revisions_<today>.json.
"""
from __future__ import annotations

import csv
import collections
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from airlume.aqi import band_for, city_index  # noqa: E402
from airlume.config import ROOT  # noqa: E402
from airlume.pipeline import archive  # noqa: E402

START = pd.Timestamp("2026-10-17 00:00", tz="Asia/Karachi")
PATHS = ["data/archive/city_hourly/punjab_epa/", "data/archive/readings/punjab_epa/"]


def _history() -> list[str]:
    out = subprocess.run(["git", "log", "-p", "-U0", "--format=@@@ %cI", "--", *PATHS],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", check=True).stdout
    return out.split("\n")


def _num(v: str) -> float | None:
    try:
        return float(v) if v != "" else None
    except ValueError:
        return None


def parse(lines: list[str]):
    """Per key, every value written, in commit order; and the replaced values."""
    added = collections.defaultdict(list)   # (table, id, ts) -> [(commit, aqi)]
    replaced = []                            # (table, id, ts, old, new, commit)
    commit = path = None
    minus: dict = {}
    plus: dict = {}

    def flush():
        if path is None:
            return
        tbl = "readings" if "/readings/" in path else "city_hourly"
        for k in set(minus) & set(plus):
            if minus[k] != plus[k] and not (minus[k] is None and plus[k] is None):
                replaced.append((tbl, k[0], k[1], minus[k], plus[k], commit))

    for line in lines:
        if line.startswith("@@@ "):
            flush()
            commit, path, minus, plus = pd.Timestamp(line[4:].strip()).tz_convert("UTC"), None, {}, {}
            continue
        if line.startswith("+++ b/"):
            flush()
            path, minus, plus = line[6:], {}, {}
            continue
        if not path or line[:1] not in "+-" or line.startswith(("+++", "---")):
            continue
        row = next(csv.reader([line[1:]]), [])
        if not row or row[0] in ("station_id", "city_id"):
            continue
        if "/readings/" in path:
            if len(row) < 11:
                continue
            key, val = (row[0], pd.Timestamp(row[1]).tz_convert("UTC")), _num(row[8])
        else:
            if len(row) < 5:
                continue
            key, val = (row[0], pd.Timestamp(row[1]).tz_convert("UTC")), _num(row[4])
        (minus if line[0] == "-" else plus)[key] = val
        if line[0] == "+" and val is not None:
            tbl = "readings" if "/readings/" in path else "city_hourly"
            added[(tbl, *key)].append((commit, val))
    flush()
    return added, pd.DataFrame(replaced, columns=["table", "id", "ts", "old", "new", "commit"])


def lahore_city(added, rep: pd.DataFrame) -> dict:
    lc = rep[(rep.table == "city_hourly") & (rep.id == "PB-LHE") & rep.old.notna() & rep.new.notna()]
    lc = lc.sort_values("commit")
    per = lc.groupby("ts").agg(first=("old", "first"), final=("new", "last"), n=("commit", "size"))
    per = per[per.index >= START]
    net = per[per["first"] != per.final]
    d = net.final - net["first"]
    ct = archive.load_all("city_hourly")
    lhe = ct[(ct.source == "punjab_epa") & (ct.city_id == "PB-LHE") & (ct.ts >= START)]
    bands = sum(1 for a, b in zip(net["first"], net.final)
                if band_for(int(min(a, 500))).label != band_for(int(min(b, 500))).label)
    return {
        "lahore_city_hours_archived": int(len(lhe)),
        "changed_at_least_once": int(len(per)),
        "returned_to_first": int((per["first"] == per.final).sum()),
        "net_changed": int(len(net)),
        "net_changed_pct": round(100 * len(net) / max(len(lhe), 1), 1),
        "net_up": int((d > 0).sum()), "net_down": int((d < 0).sum()),
        "abs_change_median": float(d.abs().median()) if len(d) else None,
        "abs_change_ge_10": int((d.abs() >= 10).sum()),
        "abs_change_ge_25": int((d.abs() >= 25).sum()),
        "abs_change_max": float(d.abs().max()) if len(d) else None,
        "published_band_changed": int(bands),
        "span": [str(per.index.min()), str(per.index.max())] if len(per) else None,
    }


def which_value(added) -> dict:
    stations = collections.defaultdict(dict)   # ts -> {station: (commit, aqi)} first read
    for (tbl, sid, ts), vals in added.items():
        if tbl == "readings" and sid.startswith(archive.LAHORE_PREFIX):
            c, a = min(vals)
            stations[ts].setdefault(sid, (c, a))
    city = {ts: sorted(v) for (tbl, cid, ts), v in added.items() if tbl == "city_hourly" and cid == "PB-LHE"}
    rows = []
    for ts, held in stations.items():
        if ts < START or ts not in city:
            continue
        t_last = max(c for c, _ in held.values())
        at = [v for c, v in city[ts] if c <= t_last]
        if not at:
            continue
        pred = city_index([a for _, a in held.values()])
        rows.append({"n": len(held), "pred": pred, "first": city[ts][0][1], "same": at[-1],
                     "final": city[ts][-1][1], "revised": len({v for _, v in city[ts]}) > 1})
    d = pd.DataFrame(rows)
    out = {}
    for name, sub in (("all", d), ("revised_hours", d[d.revised])):
        grp = {}
        for label, g in sub.groupby(pd.cut(sub.n, [0, 8, 9, 10, 11], labels=["<=8", "9", "10", "11"]),
                                    observed=True):
            grp[str(label)] = {"hours": int(len(g)),
                               "first_published_exact": int((g["first"] == g.pred).sum()),
                               "same_read_exact": int((g.same == g.pred).sum()),
                               "archive_final_exact": int((g.final == g.pred).sum())}
        out[name] = grp
    return out


def network_replaced(rep: pd.DataFrame) -> dict:
    nr = rep[(rep.table == "readings") & rep.id.str.startswith("NET-")]
    try:
        from airlume.collectors.epa_calendar import city_id_for
        from airlume.collectors.epa_network import load_network_registry
        from airlume.pipeline.registry import Registry
        reg = load_network_registry()
        lookup = {c.name.lower(): c.city_id for c in Registry.load().cities}
        reg["city_id"] = [city_id_for(str(c), lookup) for c in reg["city"]]
        cid = reg.set_index("station_id")["city_id"]
        nst = reg.groupby("city_id").size()
    except Exception:  # noqa: BLE001
        cid, nst = pd.Series(dtype=str), pd.Series(dtype=int)
    ct = archive.load_all("city_hourly")
    cv = ct[ct.source == "punjab_epa"].set_index(["city_id", "ts"]).aqi
    items, next_hour_match, checkable = [], 0, 0
    for r in nr.itertuples():
        c = cid.get(r.id)
        nxt = cv.get((c, r.ts + pd.Timedelta(hours=1))) if c else None
        single = bool(c) and int(nst.get(c, 0)) == 1
        if single and nxt is not None:
            checkable += 1
            next_hour_match += int(float(nxt) == float(r.new))
        items.append({"station": r.id, "ts": str(r.ts), "first": r.old, "kept": r.new, "city": c,
                      "single_station_city": single,
                      "city_next_hour": None if nxt is None else float(nxt)})
    return {"replaced": int(len(nr)),
            "single_station_cities_checkable": checkable,
            "kept_value_equals_city_next_hour": next_hour_match,
            "rows": items}


def main() -> int:
    added, rep = parse(_history())
    res = {"generated": str(pd.Timestamp.now(tz="Asia/Karachi")),
           "replaced_values_total": int(len(rep)),
           "lahore_station_rows_replaced": int(((rep.table == "readings")
                                                & rep.id.str.startswith(archive.LAHORE_PREFIX)
                                                & rep.old.notna() & rep.new.notna()).sum()),
           "lahore_city_revisions": lahore_city(added, rep),
           "which_published_value_the_stations_reproduce": which_value(added),
           "network_station_rows_replaced": network_replaced(rep)}
    print(json.dumps(res, indent=2, default=str))
    out = ROOT / "data" / "eval" / f"portal_revisions_{pd.Timestamp.now(tz='Asia/Karachi'):%Y-%m-%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"written {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
