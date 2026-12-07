"""An AQI for a place that has no station of its own, with the error that was measured.

Why. Lahore has 11 monitored stations and several hundred named neighbourhoods. Asked about
Johar Town the app used to answer with the nearest station (Punjab University, 3.2 km away)
and say so. That is honest but weak: on the archive, answering with the nearest station is
wrong by 66.6 AQI points on average, while using every reporting station is wrong by 52.7 -
about a fifth better. The honest refinement, from the full study: a plain average of the
reporting stations scores 52.5, statistically the same, so the gain comes from averaging
rather than from the distance weighting; and above AQI 400 the advantage disappears
altogether, where the error roughly doubles.

How the numbers below were obtained. Leave one station out, predict it from the others,
compare with what it actually read; over 499 hours and 5,366 station-hours of the archive
(14 Oct to 2 Dec 2026, Lahore). Inverse-distance weighting with power 1 beat powers 2 and 3
and beat the nearest-station baseline, so power 1 is what this module uses.

What this is not. It is an interpolation between sparse monitors, not a measurement and not a
dispersion model: it knows nothing about a road, a brick kiln or a wind direction. The city is
genuinely uneven - the spread between the best and worst station in the same hour is 184 AQI
points at the median - so an estimate between them carries real error, and that error is
reported with every value rather than left for the reader to guess.

Estimates are display-only and are never written to the archive (the same rule the WAQI relay
and the above-ceiling estimate follow).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

POWER = 1.0                 # chosen by leave-one-station-out, see module docstring
MIN_STATIONS = 3            # below this the weighting has nothing to average over
MAX_NEAREST_KM = 15.0       # past this there is no evidence for the place at all
AT_STATION_KM = 0.7         # inside this, report the station's own reading, not an estimate

# How wrong this is, measured by leave-one-station-out over 499 hours and 5,366 station-hours
# (Lahore, 14 Oct to 2 Dec 2026; hour-clustered bootstrap, 2000 draws).
# scripts/score_spatial.py reproduces all of it; docs/research/spatial-estimate-2026-12-04.md
# has the full study.
#
# The level matters far more than the distance: the error more than triples between clean air
# and the worst air, while the distance bands move it by about a third. So the level table is
# what the app quotes, and the distance table is kept for context only.
MEASURED_MAE_BY_LEVEL: tuple[tuple[float, float, float, tuple[float, float]], ...] = (
    (0.0, 200.0, 34.8, (32.5, 37.4)),
    (200.0, 300.0, 52.6, (49.2, 56.0)),
    (300.0, 400.0, 56.9, (52.7, 61.5)),
    (400.0, 9999.0, 113.0, (102.6, 125.0)),
)
MEASURED_MAE: tuple[tuple[float, float, float, tuple[float, float]], ...] = (
    (0.0, 5.0, 55.4, (51.9, 59.2)),
    (5.0, 8.0, 48.0, (44.1, 52.0)),
    (8.0, 12.0, 45.6, (42.7, 48.6)),
    (12.0, 999.0, 63.3, (58.9, 67.8)),
)
BASELINE_MAE = 66.6         # answering with the nearest station instead
OVERALL_MAE = 52.7
MEAN_BASELINE_MAE = 52.5    # a plain average of the reporting stations, ignoring distance
NO_BETTER_ABOVE = 400.0     # above this the nearest station is as good as this method
VALIDATION = "499 hours, 5,366 station-hours, Lahore, 14 Oct to 2 Dec 2026"


def km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Flat-earth distance, good to well under a percent over a city."""
    dy = (lat1 - lat2) * 111.32
    dx = (lon1 - lon2) * 111.32 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(dx, dy)


def mae_at(nearest_km: float) -> tuple[float, tuple[float, float]]:
    """Error by distance to the nearest station. Context only; `mae_for_level` is quoted."""
    for lo, hi, m, ci in MEASURED_MAE:
        if lo <= nearest_km < hi:
            return m, ci
    return MEASURED_MAE[-1][2], MEASURED_MAE[-1][3]


def mae_for_level(value: float) -> tuple[float, tuple[float, float]]:
    """Error at the level being estimated. This is the figure the app shows, because the
    level moves the error far more than the distance does: about 35 AQI points in clean air
    against 113 above AQI 400, which is exactly when people ask."""
    for lo, hi, m, ci in MEASURED_MAE_BY_LEVEL:
        if lo <= value < hi:
            return m, ci
    return MEASURED_MAE_BY_LEVEL[-1][2], MEASURED_MAE_BY_LEVEL[-1][3]


@dataclass(frozen=True)
class PointEstimate:
    """What the app may say about one place. `refused` set means say nothing numeric."""
    place: str
    value: int | None
    mae: float | None
    mae_ci: tuple[float, float] | None
    nearest_km: float | None
    nearest_name: str | None
    n_stations: int
    measured: bool = False      # True when a station sits on the place itself
    refused: str | None = None

    @property
    def low(self) -> int | None:
        return None if self.value is None or self.mae is None else max(0, round(self.value - self.mae))

    @property
    def high(self) -> int | None:
        return None if self.value is None or self.mae is None else round(self.value + self.mae)


def estimate_at(stations: pd.DataFrame, lat: float, lon: float, place: str = "there",
                value_col: str = "aqi") -> PointEstimate:
    """Interpolate `value_col` at one point from the stations that are reporting now.

    `stations` needs lat, lon, name and the value column; rows with no value are ignored,
    because a station that is not reporting carries no information about anywhere.
    """
    if stations is None or stations.empty:
        return PointEstimate(place, None, None, None, None, None, 0,
                             refused="no station is reporting right now")
    d = stations.dropna(subset=["lat", "lon", value_col]).copy()
    if len(d) < MIN_STATIONS:
        return PointEstimate(place, None, None, None, None, None, len(d),
                             refused=f"only {len(d)} station(s) reporting; at least "
                                     f"{MIN_STATIONS} are needed to estimate between them")
    d["km"] = [km(lat, lon, a, b) for a, b in zip(d["lat"], d["lon"])]
    d = d.sort_values("km")
    nearest = d.iloc[0]
    near_km = float(nearest["km"])
    if near_km > MAX_NEAREST_KM:
        return PointEstimate(place, None, None, None, near_km, str(nearest["name"]), len(d),
                             refused=f"the nearest station is {near_km:.0f} km away, too far to "
                                     "say anything about this place")
    if near_km <= AT_STATION_KM:
        return PointEstimate(place, int(round(float(nearest[value_col]))), None, None,
                             near_km, str(nearest["name"]), len(d), measured=True)
    w = 1.0 / d["km"].clip(lower=0.1) ** POWER
    value = int(round(float((w * d[value_col]).sum() / w.sum())))
    # look the error up from the number actually shown, so the two always agree
    m, ci = mae_for_level(value)
    return PointEstimate(place, value, m, ci, near_km, str(nearest["name"]), len(d))


def sentence(est: PointEstimate) -> str:
    """The wording the app shows. Written here from the numbers, never by the model."""
    if est.refused:
        return f"No estimate for {est.place}: {est.refused}."
    if est.measured:
        return (f"{est.place} has a station on it ({est.nearest_name}), so this is a measured "
                f"reading, not an estimate: AQI {est.value}.")
    return (f"{est.place}: estimated AQI {est.value}, give or take about {est.mae:.0f}. "
            f"Averaged over {est.n_stations} reporting stations weighted by distance, the "
            f"nearest {est.nearest_km:.1f} km away ({est.nearest_name}). "
            f"No station measures {est.place} itself.")


def headline(est: PointEstimate, band_label: str, when: str = "right now") -> str:
    """The one line that answers the question that was asked, about the place, not a station."""
    if est.refused:
        return f"No estimate for {est.place}: {est.refused}."
    if est.measured:
        return f"{est.place}: AQI {est.value} ({band_label.lower()}), {when}."
    return (f"{est.place}: about {est.value} AQI ({band_label.lower()}), {when} - estimated, "
            f"no station here.")


def method_note(value: float | None = None) -> str:
    """What the method is and, honestly, where it stops being better than the simple answer."""
    base = (f"Estimated from every reporting station, weighted by distance (inverse distance, "
            f"power {POWER:g}). Checked by holding each station out and predicting it from the "
            f"others over {VALIDATION}: average error {OVERALL_MAE:.1f} AQI points, against "
            f"{BASELINE_MAE:.1f} for answering with the nearest station alone. Two honest "
            f"qualifications. A plain average of the reporting stations does just as well "
            f"({MEAN_BASELINE_MAE:.1f}), so the gain comes from using every station, not from "
            f"the distance weighting. And above AQI {NO_BETTER_ABOVE:.0f} the advantage "
            "disappears: there the nearest station is as good, and the error roughly doubles, "
            "partly because readings capped at 500 hide how bad the worst hours really are. "
            "It is an interpolation between sparse monitors, not a measurement, and it models "
            "no road, kiln or wind.")
    if value is not None and value >= NO_BETTER_ABOVE:
        return ("The air is above AQI 400, where this estimate is at its weakest. " + base)
    return base


def grid(stations: pd.DataFrame, cells: pd.DataFrame, value_col: str = "aqi") -> pd.DataFrame:
    """The same estimate over a grid of points, for drawing the city as a surface.

    `cells` needs lat and lon. Cells whose nearest station is beyond MAX_NEAREST_KM are dropped
    rather than painted with a value nothing supports."""
    if stations is None or cells is None or stations.empty or cells.empty:
        return pd.DataFrame(columns=["lat", "lon", value_col, "nearest_km", "mae"])
    d = stations.dropna(subset=["lat", "lon", value_col])
    if len(d) < MIN_STATIONS:
        return pd.DataFrame(columns=["lat", "lon", value_col, "nearest_km", "mae"])
    lats, lons, vals = d["lat"].to_numpy(), d["lon"].to_numpy(), d[value_col].to_numpy(dtype=float)
    out = []
    for la, lo in zip(cells["lat"].to_numpy(), cells["lon"].to_numpy()):
        dk = [km(la, lo, a, b) for a, b in zip(lats, lons)]
        near = min(dk)
        if near > MAX_NEAREST_KM:
            continue
        w = [1.0 / max(x, 0.1) ** POWER for x in dk]
        out.append({"lat": float(la), "lon": float(lo),
                    value_col: float(sum(wi * v for wi, v in zip(w, vals)) / sum(w)),
                    "nearest_km": float(near),
                    "mae": mae_for_level(sum(wi * v for wi, v in zip(w, vals)) / sum(w))[0]})
    return pd.DataFrame(out)
