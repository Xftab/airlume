"""The website's data snapshot (18 Dec 2026): built from the portal series only, with the scored figures."""
import importlib.util
import json
from pathlib import Path

import pandas as pd

from airlume.pipeline import archive

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bsd", ROOT / "scripts" / "build_site_data_2026_12_18.py")
bsd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bsd)


def test_snapshot_is_portal_only_and_carries_the_scores(tmp_path):
    out = tmp_path / "site-data.json"
    assert bsd.main(out) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    c = archive.load_all("city_hourly")
    p = c[(c.city_id == "PB-LHE") & (c.source == "punjab_epa")].sort_values("ts")
    assert d["now"]["aqi"] == int(p.aqi.iloc[-1])                     # the portal's figure, never CAMS
    assert d["now"]["at"] == pd.Timestamp(p.ts.iloc[-1]).tz_convert("Asia/Karachi").strftime("%Y-%m-%dT%H:%M")
    assert d["forecast"]["model"] in ("gbm_met_src", "gbm") and len(d["forecast"]["points"]) == 24
    pts = d["forecast"]["points"]
    if d["forecast"]["model"] == "gbm_met_src":
        assert all(x["lo"] is not None and x["lo"] <= x["hi"] <= 500 for x in pts)
    met = json.loads((ROOT / "data" / "eval" / "forecast_met_2026-12-18.json").read_text(encoding="utf-8"))
    assert d["scores"]["chosen"] == met["chosen"] and d["scores"]["holdout_days"] == met["holdout_days"]
    v = {(x["lead"], x["model"]): x for x in d["scores"]["vs_portal"]}
    assert v[(1, "gbm_met_src")]["hi"] < 0                             # the one claimed win
    # the page says beside that win what repeating the last reading achieves on the same forecasts, and what the model adds to it
    base, adds = v[(1, "persistence")], next(x for x in d["scores"]["vs_persistence"] if x["lead"] == 1 and x["model"] == met["chosen"])
    assert base["n"] == v[(1, "gbm_met_src")]["n"] and base["hi"] < 0 and abs(base["diff"]) < abs(v[(1, "gbm_met_src")]["diff"])
    assert adds["hi"] < 0
    assert len(d["stations"]) == 11 and len(d["week"]["cells"]) <= 168


def test_snapshot_carries_the_exploratory_tests_and_advisory(tmp_path):
    out = tmp_path / "site-data.json"
    assert bsd.main(out) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    rob = json.loads((ROOT / "data" / "eval" / "forecast_met_robustness_2026-12-18.json").read_text(encoding="utf-8"))
    hold = [x for x in rob["dm"] if x["period"] == "holdout"]
    assert d["scores"]["dm_tests"] == rob["holm_family_size"]["holdout"] == len(hold)   # the Holm family the page names
    assert all(x["p_holm"] >= x["p"] for x in d["scores"]["dm_holdout"] if x["p"] is not None)
    assert len(d["advisory"]["bands"]) == 7


def test_part_day_counts_only_with_twelve_rows():
    assert [bsd.full_days(n) for n in (361, 338, 11, 12, 24)] == [15, 14, 0, 1, 1]
    d = json.loads((ROOT / "docs" / "site" / "site-data.json").read_text(encoding="utf-8"))["scores"]
    assert d["holdout_days_full"] == bsd.full_days(d["holdout_mae"]["1"]["n"])
    assert all(v["days_full"] == bsd.full_days(v["n"]) for v in d["holdout_mae"].values())


def test_season_and_cities_blocks():
    """Season: one value an hour, ends at the latest hour. Cities: 24 values that end with the city's own reading (1 Jan 2027)."""
    import pandas as pd
    idx = pd.date_range("2026-12-30", periods=50, freq="h", tz="UTC")
    s = pd.Series(range(100, 150), index=idx, dtype=float).drop(idx[10])
    b = bsd.season_block(s)
    assert len(b["aqi"]) == 50 and b["aqi"][10] is None and b["aqi"][-1] == 149
    rows = pd.DataFrame({"city_id": "PB-MUX", "source": bsd.serve.PORTAL_SOURCE, "ts": idx[-3:], "aqi": [200, 210, 220]})
    future = rows.tail(1).assign(ts=idx[-1] + pd.Timedelta(days=300), aqi=1)
    c = bsd.cities_block(pd.concat([rows, future]), idx[-1])[0]
    assert c["name"] == "Multan" and c["aqi"] == 220 and len(c["day"]) == 24 and c["day"][-3:] == [200, 210, 220] and c["day"][0] is None


def test_every_page_string_exists_in_both_languages():
    """On 1 Jan 2027 a merge dropped 281 Roman Urdu strings and the page would have fallen back to English without a sign."""
    import re
    site = ROOT / "docs" / "site"
    copy = json.loads((site / "copy.json").read_text(encoding="utf-8")); page = (site / "index.html").read_text(encoding="utf-8")
    keys = set(re.findall(r'\bTL?\((?:L, )?"([a-z_0-9]+(?:\.[a-z_0-9]+)+)"\s*,', page)) | set(re.findall(r'data-k="([^"]+)"', page))

    def get(tree, path):
        for k in path.split("."):
            tree = tree.get(k) if isinstance(tree, dict) else None
        return tree
    assert len(keys) > 500
    for lang in ("en", "ur_roman"):
        assert [k for k in sorted(keys) if get(copy[lang], k) is None] == []
    # {a12} is {a} on a 12-hour clock: Roman Urdu says "9 se 2 baje" where English writes 21:00 to 02:00
    slots = lambda s: {x.replace("12}", "}") for x in re.findall(r"\{\w+\}", s)} if isinstance(s, str) else set()
    assert [k for k in keys if slots(get(copy["en"], k)) != slots(get(copy["ur_roman"], k))] == []


def test_places_without_a_station_use_the_apps_own_method():
    """2 Jan 2027: the page said "no reading there" for Model Town while the app had estimated it since 4 Dec."""
    import re

    from airlume.pipeline.registry import Registry
    from airlume.spatial import field
    a, reg = bsd.areas_block(), Registry.load()
    by = {(p[3] if len(p) > 3 else " ".join(re.sub(r"[^a-z0-9]+", " ", p[0].lower()).split())): tuple(p[:3]) for p in a["places"]}
    assert len(by) == len(a["places"]) > 1000
    for name in ("Model Town", "Johar Town", "Bahria Town", "Shadman"):
        _, lat, lon = reg.area_point(name, "PB-LHE")
        assert by[name.lower()] == (name, lat, lon), name
    assert (a["power"], a["min_stations"], a["max_km"], a["at_station_km"]) == (field.POWER, field.MIN_STATIONS, field.MAX_NEAREST_KM, field.AT_STATION_KM)
    assert [m for _, m in a["error"]] == [field.mae_for_level(v)[0] for v in (100, 250, 350, 450)]
    assert not {"dhund", "islamabad", "gulberg", "dha"} & set(a["known"]) and "dhund" not in by   # dhund is fog
