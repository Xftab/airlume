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
