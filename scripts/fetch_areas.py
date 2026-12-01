"""Fetch the named places of Lahore District from OpenStreetMap, once.

Writes data/registry/lahore_areas_osm.csv, used only to pick the nearest station.
Data (c) OpenStreetMap contributors, Open Database Licence.
Run:  python scripts/fetch_areas.py
"""
import csv
import re
import sys
from pathlib import Path

import requests

OUT = Path(__file__).resolve().parents[1] / "data" / "registry" / "lahore_areas_osm.csv"
URL = "https://overpass-api.de/api/interpreter"
QUERY = (
    '[out:json][timeout:120];'
    'area["boundary"="administrative"]["name:en"~"^Lahore District"]->.a;'
    '(nwr(area.a)["place"~"^(suburb|neighbourhood|quarter|town|village|locality|hamlet)$"]["name"];'
    'way(area.a)["landuse"="residential"]["name"];'
    'relation(area.a)["landuse"="residential"]["name"];);'
    'out center tags;'
)
# Labels that are not a place a person would name on their own ("B 12", "Plot 270").
JUNK = re.compile(r"^(([a-z]|b ?\d+|[a-z] block\d*|[a-z]1)|plot \d+|sector [a-z]+|sec .*|"
                  r"residential houses|commercial zone|housing society)$")


def rows_from(elements: list[dict]) -> list[tuple[str, float, float]]:
    keep: dict[str, tuple[str, float, float]] = {}
    for e in elements:
        tags = e.get("tags", {})
        name = (tags.get("name:en") or tags.get("name") or "").strip()
        if not re.fullmatch(r"[ -~]+", name):  # Latin script only
            continue
        key = " ".join(name.lower().replace("-", " ").split())
        if len(key) < 4 or JUNK.match(key):
            continue
        point = e if "lat" in e else e.get("center")
        if point:
            keep.setdefault(key, (name, round(point["lat"], 4), round(point["lon"], 4)))
    return [keep[k] for k in sorted(keep)]


def main() -> int:
    r = requests.post(URL, data={"data": QUERY}, timeout=180,
                      headers={"User-Agent": "Airlume student project (UMT)", "Accept": "*/*"})
    if r.status_code != 200:
        print(f"OpenStreetMap server answered {r.status_code}. Nothing was changed. Try again later.")
        return 1
    rows = rows_from(r.json()["elements"])
    if len(rows) < 500:
        print(f"Only {len(rows)} places came back, which looks incomplete. Nothing was changed.")
        return 1
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "lat", "lon"])
        w.writerows(rows)
    print(f"Saved {len(rows)} places to {OUT}")
    print("Mughalpura found" if any(n.lower() == "mughalpura" for n, _, _ in rows) else "Mughalpura NOT found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
