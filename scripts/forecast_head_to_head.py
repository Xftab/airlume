"""Print the portal-vs-CAMS forecast comparison for one city from the CSV archive.

    python scripts/forecast_head_to_head.py            # Lahore
    python scripts/forecast_head_to_head.py PB-LHE
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from airlume.forecast.head_to_head import compare  # noqa: E402
from airlume.pipeline import archive  # noqa: E402
from airlume.pipeline.store import Store  # noqa: E402


def main(city: str = "PB-LHE") -> int:
    s = Store(":memory:")
    s.upsert_city_hourly(archive.load_all("city_hourly"))
    s.upsert_forecasts(archive.load_all("forecasts"))
    out = compare(s.forecast_errors_with_baselines(city))
    if out.empty:
        print("No hours forecast by both sources yet.")
        return 1
    print(out.round(3).to_string(index=False))
    print("\nEPA minus CAMS below 0 means the portal forecast has the smaller error. Intervals resample whole days.")
    return 0


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or [])))
