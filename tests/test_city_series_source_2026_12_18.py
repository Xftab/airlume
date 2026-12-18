"""Every reader of store.city_series must say which source it means (18 Dec 2026).

city_hourly holds the portal's published figure AND the CAMS model value for Lahore. Two app
readers took both: the served forecast (809 of 1,686 fitted hours were CAMS, and the origin was a
CAMS value 74 points below the portal's) and the 7-day grid (143 of 151 cells averaged the two).
The same mistake was fixed for the latest-value query on 20 Nov. This guard makes a fourth one fail.
"""
import re
from pathlib import Path

import pandas as pd

from airlume.forecast.serve import PORTAL_SOURCE, portal_city_series

ROOT = Path(__file__).resolve().parents[1]
CALL = re.compile(r"\.city_series\(")
WINDOW = 6          # lines after the call in which the source must be chosen


def _calls():
    for f in sorted((ROOT / "airlume").rglob("*.py")):
        lines = f.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if CALL.search(line) and "def city_series" not in line:
                yield f.relative_to(ROOT), i + 1, lines[i:i + WINDOW + 1]


def test_every_city_series_reader_chooses_a_source():
    bad = [f"{f}:{n}" for f, n, block in _calls()
           if not any(("source" in b) or ("portal_city_series" in b) for b in block)]
    assert not bad, f"city_series read without choosing portal or CAMS: {bad}"


def test_portal_city_series_drops_cams_and_duplicates():
    ts = pd.to_datetime(["2026-12-18T00:00Z", "2026-12-18T00:00Z", "2026-12-18T01:00Z"])
    f = pd.DataFrame({"ts": ts, "value": [237.0, 163.0, 170.0],
                      "source": [PORTAL_SOURCE, "open_meteo_cams", "open_meteo_cams"]})
    s = portal_city_series(f)
    assert s.tolist() == [237.0] and s.index[0] == ts[0]
    assert portal_city_series(pd.DataFrame(columns=["ts", "value", "source"])).empty
