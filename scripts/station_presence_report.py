"""What the Punjab EPA portal published, by day: the station-churn series.

    python scripts/station_presence_report.py             # summary per station
    python scripts/station_presence_report.py --daily      # one line per logged day
    python scripts/station_presence_report.py --churn      # only stations that came or went
    python scripts/station_presence_report.py --csv OUT    # write the summary as CSV

Reads data/archive/station_presence/ (written by scripts/collect_network.py). The portal
drops and adds stations without saying so: between 2 and 3 Dec 2026 it dropped Attok,
Kot Addu, Khushab and Mianwali and added DD Development Bahawalnagar. This turns that
into a dated series anyone can check, which is what the paper's coverage claim needs.

Nothing here fetches, writes to the archive or changes the registry.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from airlume.collectors import epa_network  # noqa: E402


def daily(presence) -> "object":
    import pandas as pd
    p = presence.copy()
    p["published"] = pd.to_numeric(p["published"], errors="coerce").fillna(0).astype(int)
    p["n_hours"] = pd.to_numeric(p["n_hours"], errors="coerce").fillna(0).astype(int)
    g = p.groupby("date")
    out = pd.DataFrame({
        "stations_published": g["published"].sum(),
        "stations_expected": g["station_id"].nunique(),
        "cities_published": g.apply(lambda d: d.loc[d["published"] == 1, "city"].nunique(),
                                    include_groups=False),
        "station_hours": g["n_hours"].sum(),
    }).reset_index()
    out["absent"] = out["stations_expected"] - out["stations_published"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--churn", action="store_true")
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args(argv)

    presence = epa_network.load_presence()
    if presence.empty:
        print("[presence] no log yet. Run scripts/collect_network.py first.")
        return 1
    days = sorted(presence["date"].unique())
    print(f"[presence] {len(days)} logged day(s), {days[0]} to {days[-1]}, "
          f"{presence['station_id'].nunique()} stations")

    if a.daily:
        print(daily(presence).to_string(index=False))
        return 0

    s = epa_network.presence_summary(presence)
    if a.churn:
        s = s[(s["days_absent"] > 0) | (s["first_seen"] > days[0]) | (~s["on_page_last_day"])]
        if s.empty:
            print("[presence] no churn: every station has been on the page every logged day.")
            return 0
    cols = ["station_id", "name", "city", "first_seen", "last_seen",
            "days_present", "days_absent", "days_logged", "hours_collected", "on_page_last_day"]
    print(s[cols].to_string(index=False))
    if a.csv:
        a.csv.parent.mkdir(parents=True, exist_ok=True)
        s[cols].to_csv(a.csv, index=False, lineterminator="\n")
        print(f"[presence] summary -> {a.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
