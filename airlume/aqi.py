"""AQI computation and category bands.

Two things live here and must stay separate:

1. **Sub-index formula** - piecewise-linear breakpoints, max over pollutants.

   **The default, `pk_portal`, is the table the Punjab EPA portal actually uses,
   recovered from our own collected data on 16 Oct 2026** (plan 1.7, weakness W1;
   `docs/research/w1-harmonisation.md`). Its breakpoints sit on Pakistan's NEQS
   limits -- PM2.5 15 and 35, PM10 150, NO2 40 and 80, O3 130 ug/m3 -- and the
   gases are banded in ug/m3 directly, with no conversion to ppb. Fitted per band
   with r^2 = 1.00 and checked against all 304 stored station-hours: 97% exact,
   99% within one point, and every one of the five portal readings published on
   13 Oct reproduced exactly.

   The US EPA tables (EPA-454/B-24-002) are kept as `us_2012` and `us_2024`. The
   first identification (13 Oct) picked `us_2012` from four hand-checked readings;
   that was wrong, and the reason is worth keeping: all four sat at high
   concentrations where the US and Pakistan tables happen to converge. They part
   most at 35-70 ug/m3, Lahore's ordinary afternoon range, which is where a
   persistent +8 bias came from.

   **What the data has and has not shown**, so nothing is claimed beyond it:
   PM2.5 up to 350 and PM10 up to 650 are confirmed (6 Nov 2026, 3,293
   station-hours). PM2.5 above 350 on the current table has not been observed and
   is extrapolated. O3 is confirmed to 260 and NO2 to 180; above those the gas
   sub-index is refused rather than guessed. SO2 and CO now carry the published
   Annexure IV bands (2 Dec 2026), which reproduce 20 of 20 CO-dominant and 1 of 1
   SO2-dominant archived rows; above their top published band both are still
   refused rather than extrapolated.

   **The portal changed its table on 3 Nov 2026, between 05:00 and 07:00 UTC**
   (found 6 Nov from the archive; `docs/research/w1-top-band-2026-11-06.md`). Two
   things changed at once, and no official notice of either has been found:
   (a) the PM2.5 breakpoint between "Moderate" and "Unhealthy for sensitive
   groups" moved from 70 to 75 ug/m3 (35.1-75.0 -> 101-150, 75.1-150.0 -> 151-200):
   1,494 of 1,496 PM2.5-dominant readings before match the old table exactly and
   102 of 102 after (in the range where the tables differ) match the new one;
   (b) the top of the scale. Before, any reading above the 301-400 band (PM2.5 over
   350, PM10 over 550) was published as 500: all 130 such readings. After, the
   401-500 band is used: 22 of 22 PM10 readings between 550 and 650 match the
   NEQS-style band below exactly. PM2.5 above 350 has not yet occurred under the
   new table, so its top band is still extrapolated.
   `pk_portal` is the table in force now; `pk_portal_v1` is the earlier one, with
   its saturation; `portal_scale_at(ts)` says which applied to a given hour.

   **From 12 Nov 2026 the portal stopped letting a gas set the index** whenever PM
   is reported (found 7 Dec, confirmed out of sample 10 Dec; `claude/30`, `claude/31`).
   This is a change in how the portal combines sub-indices, not in the table: the
   Annexure IV gas bands stay correct, and gases still set the index when PM is
   missing. `gases_count_at(ts)` says which rule applied; pass `ts` to
   `aqi_from_concentrations` to reproduce the portal, and use
   `gas_on_published_table` to show what the portal is now leaving out.

2. **Category labels** - Punjab EPA uses its own 7-band labelling, which is
   shifted one band from the US names.  We display Punjab labels by default
   because that is what users see on aqi.punjab.gov.pk.

Sources: aqi.punjab.gov.pk; NEQS (Pakistan EPA); EPD order No.355/PA-to-DG/EPA/2025;
document.airnow.gov technical assistance document (Table 6).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

Scale = Literal["pk_portal", "pk_portal_v1", "us_2012", "us_2024"]
DEFAULT_SCALE: Scale = "pk_portal"

# First hour published on the current portal table (see the module docstring).
# The change lies between 05:00 and 07:00 UTC on 3 Nov 2026; 06:00 is consistent
# with every stored reading on either side.
PK_PORTAL_V2_FROM = datetime(2026, 11, 3, 6, tzinfo=timezone.utc)

# First hour on which the portal no longer let a gas set the index (12 Nov 2026
# 00:00 PKT). The change lies between 11 Nov 18:00 and 13 Nov 19:00 PKT; midnight
# on the 12th is inside that window and is the date the rule is quoted on.
#
# Measured, not assumed. On the 160 archived station-hours where a gas sub-index
# out-reads PM on the published table, the portal named a gas as its own dominant
# pollutant in 132 of 132 before this date and in 0 of 28 after it -- a clean split
# on the portal's own label, independent of reconstructing its arithmetic. The
# first out-of-sample decisive hour, 8 Dec 2026 17:00 PKT at LHR-GB3, went the
# same way: NO2 132.94 ug/m3 is 154 on the published table, PM10 244.23 is 147,
# and the portal published 147 and named PM10.
PK_GAS_IGNORED_FROM = datetime(2026, 11, 11, 19, tzinfo=timezone.utc)


def portal_scale_at(ts) -> Scale:
    """The portal table in force at `ts` (a tz-aware datetime or pandas Timestamp)."""
    return "pk_portal" if ts >= PK_PORTAL_V2_FROM else "pk_portal_v1"


def gases_count_at(ts) -> bool:
    """True while a gas could still set the portal's published index at `ts`.

    False from `PK_GAS_IGNORED_FROM`. Gases still count after it when PM is
    missing -- that is handled in `aqi_from_concentrations`, not here.
    """
    return ts < PK_GAS_IGNORED_FROM

# --- The portal's own table (fitted 16 Oct 2026; units as the portal shows them:
# ug/m3 for everything except CO in mg/m3). (conc_lo, conc_hi, aqi_lo, aqi_hi). -----
_PK = {
    # Current table (from 3 Nov 2026 06:00 UTC). The 150 breakpoint is 75 ug/m3.
    "pm25": [(0.0, 15.0, 0, 50), (15.1, 35.0, 51, 100), (35.1, 75.0, 101, 150),
             (75.1, 150.0, 151, 200), (150.1, 250.0, 201, 300), (250.1, 350.0, 301, 400),
             (350.1, 450.0, 401, 500)],          # 2 Dec 2026: fitted on 39 readings, 39/39 exact
    "pm10": [(0.0, 75.0, 0, 50), (75.1, 150.0, 51, 100), (150.1, 250.0, 101, 150),
             (250.1, 350.0, 151, 200), (350.1, 450.0, 201, 300), (450.1, 550.0, 301, 400),
             (550.1, 650.0, 401, 500)],          # 11 Dec 2026: 242 of 242 PM10-dominant
                                                 # station-hours at AQI 401-499 exact (PM10 550-649)
    # O3 195.1-260 and NO2 130.1-180 added 6 Nov 2026 from the archive: 5 of 5 and
    # 13 of 13 gas-dominant readings in those ranges reproduced exactly.
    "o3": [(0.0, 65.0, 0, 50), (65.1, 130.0, 51, 100), (130.1, 195.0, 101, 150),
           (195.1, 260.0, 151, 200)],
    "no2": [(0.0, 40.0, 0, 50), (40.1, 80.0, 51, 100), (80.1, 130.0, 101, 150),
            (130.1, 180.0, 151, 200)],
    # SO2 and CO from the published table (Annexure IV, "Breakpoints for calculation of
    # AQI by EPA Punjab", Punjab State of Environment Report 2022, p. 133), applied 2 Dec
    # 2026. They replace NEQS-anchored placeholders that put the limit at AQI 50 instead of
    # AQI 100 and so read a factor of two low: on the archive, CO went from 9 of 20 rows
    # computable and MAE 83.33 to 20 of 20 and MAE 0.35, SO2 from 0 of 1 to 1 of 1 exact.
    "so2": [(0.0, 60.0, 0, 50), (60.1, 120.0, 51, 100), (120.1, 220.0, 101, 150),
            (220.1, 320.0, 151, 200), (320.1, 800.0, 201, 300), (800.1, 1600.0, 301, 400)],
    "co": [(0.0, 2.5, 0, 50), (2.6, 5.0, 51, 100), (5.1, 7.5, 101, 150),
           (7.6, 10.0, 151, 200), (10.1, 25.0, 201, 300), (25.1, 40.0, 301, 400)],
}
# Pollutants whose table is only partly known: above the last fitted band the
# sub-index is refused (None) instead of extrapolated, so a guess never sets the AQI.
_PK_REFUSE_ABOVE = {"o3", "no2", "so2", "co"}
_PM = ("pm25", "pm10")          # the particulates, in the order ties are broken
_GASES = ("o3", "no2", "so2", "co")

# The table in use until 3 Nov 2026 (fitted 16 Oct). Same as `_PK` except the PM2.5
# 150 breakpoint (70 ug/m3), and the portal published 500 for anything above 400.
_PK_V1 = {**_PK, "pm25": [(0.0, 15.0, 0, 50), (15.1, 35.0, 51, 100), (35.1, 70.0, 101, 150),
                          (70.1, 150.0, 151, 200), (150.1, 250.0, 201, 300), (250.1, 350.0, 301, 400),
                          (350.1, 450.0, 401, 500)]}
_PK_V1_SATURATES_ABOVE = 400

# (conc_lo, conc_hi, aqi_lo, aqi_hi)
_PM25_2012 = [
    (0.0, 12.0, 0, 50),
    (12.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4, 151, 200),
    (150.5, 250.4, 201, 300),
    (250.5, 350.4, 301, 400),
    (350.5, 500.4, 401, 500),
]
_PM25_2024 = [
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 325.4, 301, 500),
]
_PM10 = [
    (0, 54, 0, 50),
    (55, 154, 51, 100),
    (155, 254, 101, 150),
    (255, 354, 151, 200),
    (355, 424, 201, 300),
    (425, 504, 301, 400),
    (505, 604, 401, 500),
]

# Gases: US EPA tables are in ppb (O3 8-h, SO2 1-h, NO2 1-h) and ppm (CO 8-h).
# The Punjab portal shows gases in ug/m3 (CO in mg/m3); convert at 25 C, 1 atm.
_O3_8H_PPB = [(0, 54, 0, 50), (55, 70, 51, 100), (71, 85, 101, 150), (86, 105, 151, 200), (106, 200, 201, 300)]
_O3_1H_PPB = [(125, 164, 101, 150), (165, 204, 151, 200), (205, 404, 201, 300), (405, 504, 301, 400), (505, 604, 401, 500)]
_NO2_PPB = [(0, 53, 0, 50), (54, 100, 51, 100), (101, 360, 101, 150), (361, 649, 151, 200), (650, 1249, 201, 300), (1250, 1649, 301, 400), (1650, 2049, 401, 500)]
_SO2_PPB = [(0, 35, 0, 50), (36, 75, 51, 100), (76, 185, 101, 150), (186, 304, 151, 200), (305, 604, 201, 300), (605, 804, 301, 400), (805, 1004, 401, 500)]
_CO_PPM = [(0.0, 4.4, 0, 50), (4.5, 9.4, 51, 100), (9.5, 12.4, 101, 150), (12.5, 15.4, 151, 200), (15.5, 30.4, 201, 300), (30.5, 40.4, 301, 400), (40.5, 50.4, 401, 500)]

UGM3_PER_PPB = {"o3": 1.96, "no2": 1.88, "so2": 2.62}  # 25 C, 1 atm
MGM3_PER_PPM_CO = 1.145

BREAKPOINTS: dict[str, dict[Scale, list[tuple[float, float, int, int]]]] = {
    "pm25": {"us_2012": _PM25_2012, "us_2024": _PM25_2024},
    "pm10": {"us_2012": _PM10, "us_2024": _PM10},
    "o3": {"us_2012": _O3_8H_PPB, "us_2024": _O3_8H_PPB},
    "no2": {"us_2012": _NO2_PPB, "us_2024": _NO2_PPB},
    "so2": {"us_2012": _SO2_PPB, "us_2024": _SO2_PPB},
    "co": {"us_2012": _CO_PPM, "us_2024": _CO_PPM},
}


def _missing(conc: float | None) -> bool:
    """True when there is no usable value.

    NaN counts as missing: pandas hands us NaN for a gap, and NaN fails every
    comparison silently (NaN < 0 is False), so it must be caught explicitly or
    it reaches int() and raises.  See docs/HISTORY.md, 15 Oct.
    """
    return conc is None or (isinstance(conc, float) and math.isnan(conc))


def to_epa_units(pollutant: str, conc: float | None) -> float | None:
    """Portal units (ug/m3; CO mg/m3) -> EPA table units (ppb; CO ppm). PM unchanged."""
    if _missing(conc):
        return None
    if pollutant in UGM3_PER_PPB:
        return conc / UGM3_PER_PPB[pollutant]
    if pollutant == "co":
        return conc / MGM3_PER_PPM_CO
    return conc


def _interp(table: list[tuple[float, float, int, int]], c: float) -> int | None:
    for lo, hi, ilo, ihi in table:
        if lo <= c <= hi:
            return round((ihi - ilo) / (hi - lo) * (c - lo) + ilo)
    if c > table[-1][1]:
        return 500
    for lo, hi, ilo, ihi in table:
        if c < lo:
            return ilo
    return None


def _sub_index_pk(pollutant: str, conc: float, scale: Scale = "pk_portal") -> int | None:
    """Sub-index on the portal's own table, in the units the portal shows."""
    if scale == "pk_portal_v1":
        v = _sub_index_pk_table(_PK_V1, pollutant, conc)
        return 500 if v is not None and v > _PK_V1_SATURATES_ABOVE else v
    return _sub_index_pk_table(_PK, pollutant, conc)


def _sub_index_pk_table(tables: dict, pollutant: str, conc: float) -> int | None:
    table = tables[pollutant]
    c = round(float(conc), 1)
    for lo, hi, ilo, ihi in table:
        if lo <= c <= hi:
            return round((ihi - ilo) / (hi - lo) * (c - lo) + ilo)
    if c > table[-1][1]:
        # Beyond what the data has shown: refuse for the partly known gas tables
        # rather than let an extrapolation set the AQI; cap PM at the top of scale.
        return None if pollutant in _PK_REFUSE_ABOVE else 500
    for lo, hi, ilo, ihi in table:   # in a 0.1-wide gap between bands: band above
        if c < lo:
            return ilo
    return None


def sub_index(pollutant: str, conc: float | None, scale: Scale = DEFAULT_SCALE) -> int | None:
    """Piecewise-linear AQI sub-index for one pollutant. None if no data.

    On `pk_portal` (the default) `conc` is in portal units: ug/m3, CO in mg/m3.
    On the US scales gases must already be in EPA units (ppb, CO ppm); use
    `to_epa_units` first.
    """
    if _missing(conc) or conc < 0:
        return None
    if scale in ("pk_portal", "pk_portal_v1"):
        return _sub_index_pk(pollutant, conc, scale)
    table = BREAKPOINTS[pollutant][scale]
    # Truncate like the EPA does (PM2.5 and CO to 0.1, the rest to integer).
    c = round(conc, 1) if pollutant in ("pm25", "co") else float(int(conc))
    for lo, hi, ilo, ihi in table:
        if lo <= c <= hi:
            return round((ihi - ilo) / (hi - lo) * (c - lo) + ilo)
    if c > table[-1][1]:
        return 500
    # Falls in a gap between bands (e.g. 12.05); snap to the band above.
    for lo, hi, ilo, ihi in table:
        if c < lo:
            return ilo
    return None


def aqi_from_concentrations(
    pm25: float | None = None,
    pm10: float | None = None,
    scale: Scale = DEFAULT_SCALE,
    o3: float | None = None,
    no2: float | None = None,
    so2: float | None = None,
    co: float | None = None,
    *,
    ts=None,
) -> tuple[int | None, str | None]:
    """Overall AQI = max of sub-indices. Returns (aqi, dominant_pollutant).

    Gas inputs are always in portal units (ug/m3; CO mg/m3). On `pk_portal` they
    are used as given -- the portal bands gases in ug/m3. On the US scales they
    are converted to ppb/ppm here, and O3 above 200 ppb falls back to the 1-hour table.

    `ts` is the hour the reading belongs to. Given it, a `pk_portal` result follows
    the portal's own combination rule for that hour, which from 12 Nov 2026 ignores
    gases whenever PM is reported (`gases_count_at`). Left None the maximum is taken
    over every pollutant, which is what the published table says to do and what the
    portal did until 12 Nov; `gas_on_published_table` recovers the difference. The
    value this returns stays the canonical one -- it is what the portal publishes and
    what W1 is scored against.
    """
    if scale in ("pk_portal", "pk_portal_v1"):
        candidates = [(p, sub_index(p, v, scale)) for p, v in
                      (("pm25", pm25), ("pm10", pm10), ("o3", o3),
                       ("no2", no2), ("so2", so2), ("co", co))]
        candidates = [(p, v) for p, v in candidates if v is not None]
        if not candidates:
            return None, None
        if ts is not None and not gases_count_at(ts):
            pm_only = [(p, v) for p, v in candidates if p in _PM]
            if pm_only:          # gases still count when PM is missing
                candidates = pm_only
        pollutant, value = max(candidates, key=lambda t: t[1])
        return value, pollutant

    o3_ppb = to_epa_units("o3", o3)
    if o3_ppb is not None and o3_ppb > 200:
        o3_idx = _interp(_O3_1H_PPB, float(int(o3_ppb)))
    else:
        o3_idx = sub_index("o3", o3_ppb, scale)
    candidates = [
        ("pm25", sub_index("pm25", pm25, scale)),
        ("pm10", sub_index("pm10", pm10, scale)),
        ("o3", o3_idx),
        ("no2", sub_index("no2", to_epa_units("no2", no2), scale)),
        ("so2", sub_index("so2", to_epa_units("so2", so2), scale)),
        ("co", sub_index("co", to_epa_units("co", co), scale)),
    ]
    candidates = [(p, v) for p, v in candidates if v is not None]
    if not candidates:
        return None, None
    pollutant, value = max(candidates, key=lambda t: t[1])
    return value, pollutant


# --- What the portal now leaves out -----------------------------------------
# Since 12 Nov 2026 the portal publishes the PM sub-index even when a gas is higher
# on EPA Punjab's own published table (Annexure IV). Over the 28 archived hours
# where that happens the published figure sits 4 to 69 points below the table, in
# afternoon and evening hours: O3 at 14:00-16:00, NO2 at 17:00-18:00, CO at
# 18:00-22:00. Those are exactly the hours when traffic and photochemistry, not
# dust, drive exposure, so the gap matters for health guidance and not only for a
# reconstruction score.
#
# The canonical value still follows the portal (see `aqi_from_concentrations`).
# This is the display path, the same shape as the above-ceiling estimate: it
# returns what the published table would give, always labelled as that and never
# substituted for the published number.


def gas_on_published_table(
    pm25: float | None = None,
    pm10: float | None = None,
    scale: Scale = DEFAULT_SCALE,
    o3: float | None = None,
    no2: float | None = None,
    so2: float | None = None,
    co: float | None = None,
) -> tuple[int | None, str | None]:
    """(index, gas) when a gas out-reads PM on the published table, else (None, None).

    Only for the portal tables, and only above the PM sub-index: a gas that does not
    change the answer is not worth a sentence. A gas past its last fitted band is
    refused by `sub_index` and so can never appear here.
    """
    if scale not in ("pk_portal", "pk_portal_v1"):
        return None, None
    pm, _ = aqi_from_concentrations(pm25, pm10, scale)
    gases = [(g, sub_index(g, v, scale))
             for g, v in (("o3", o3), ("no2", no2), ("so2", so2), ("co", co))]
    gases = [(g, v) for g, v in gases if v is not None and (pm is None or v > pm)]
    if not gases:
        return None, None
    gas, value = max(gases, key=lambda t: t[1])
    return value, gas


GAS_NAMES = {"o3": "Ozone", "no2": "Nitrogen dioxide",
             "so2": "Sulphur dioxide", "co": "Carbon monoxide"}


# --- Above the 500 ceiling --------------------------------------------------
# The portal stops at 500, and so did everything here, which made stations that
# differ by 200 points look identical: on 2 Dec 2026 at 09:00 PKT six Lahore
# stations all read 500 while the concentrations put them between about 506
# (DHA Phase 6) and about 705 (Shahdara), and the app called the cleanest of the
# six joint worst.
#
# The ceiling is not a property of the index. EPA Punjab's published table
# (Annexure IV) writes its top row open-ended, "350.1+ -> 401-500+", and the
# agency's own reports have printed 559, 596, 607 and 666. So the number above
# the ceiling is recoverable in principle, but no published band gives it: this
# continues the top band at its own slope, which is an extrapolation and is
# always shown as an estimate, never as a reading.
#
# Refused beyond twice the top band's upper edge (PM2.5 900, PM10 1300). Over the
# 2,610 archived station-hours of Nov and Dec 2026, no PM2.5 reading exceeds 900
# and 8 PM10 readings of 2,588 (0.3%) exceed 1300; those eight are the suspected
# sensor spikes, including a PM10 of 1,821 that would otherwise estimate past
# AQI 1,600. Past the bound the app says "above 500" and gives no number.
#
# Only PM2.5 and PM10 are estimated. The gas tables stop below their open row, so
# a gas above its last fitted band is still refused rather than guessed, and only
# the current portal table is estimated: the earlier one saturated at a different
# place and reconstructing its ceiling is a separate question.
ESTIMATE_BOUND_MULTIPLE = 2.0
_ESTIMABLE = ("pm25", "pm10")


def estimate_above_ceiling(pollutant: str, conc: float | None,
                           scale: Scale = DEFAULT_SCALE) -> int | None:
    """One pollutant's sub-index with the top band continued past its edge.

    None when the reading is not past the top band, when the pollutant is not
    estimable, or when the concentration is beyond the plausibility bound.
    """
    if _missing(conc) or conc < 0 or pollutant not in _ESTIMABLE or scale != "pk_portal":
        return None
    lo, hi, ilo, ihi = _PK[pollutant][-1]
    c = round(float(conc), 1)
    if c <= hi or c > hi * ESTIMATE_BOUND_MULTIPLE:
        return None
    return round((ihi - ilo) / (hi - lo) * (c - lo) + ilo)


def aqi_estimate(
    pm25: float | None = None,
    pm10: float | None = None,
    scale: Scale = DEFAULT_SCALE,
    o3: float | None = None,
    no2: float | None = None,
    so2: float | None = None,
    co: float | None = None,
) -> tuple[int | None, str | None]:
    """(estimate, dominant) when the reading is past the ceiling, else (None, None).

    The capped value from `aqi_from_concentrations` stays canonical: it is what the
    portal publishes and what W1 is scored against. This is for display only.
    """
    capped, _ = aqi_from_concentrations(pm25, pm10, scale, o3, no2, so2, co)
    if capped is None:
        return None, None
    cands = [(p, estimate_above_ceiling(p, v, scale))
             for p, v in (("pm25", pm25), ("pm10", pm10))]
    cands = [(p, v) for p, v in cands if v is not None and v > capped]
    if not cands:
        return None, None
    pollutant, value = max(cands, key=lambda t: t[1])
    return value, pollutant


# --- The published city index ------------------------------------------------
# EPA Punjab's city headline is the mean of its published station indices, rounded
# half up -- not an index computed from a mean concentration. Reconstructed exactly
# on 439 of 439 Lahore city-hours where our archive holds the station set the portal
# averaged (17 Oct to 11 Dec 2026; `claude/31`, `claude/33`, `claude/34`). An index
# built from the mean concentration scores about 4% exact with MAE about 16, so the
# order of operations is the whole of the difference.
#
# 11 Dec 2026, outside Lahore and one refinement (`claude/34`): on the home page of
# 12:00 PKT, all 39 published city AQIs reproduce as the mean over the stations
# reporting **that city's own latest published hour** -- not a single clock hour
# across the province. 37 cities had a station at the newest hour; two (Gujrat, Rahim
# Yar Khan) had only an hour-old one and the portal published that. Where a city has
# both, the hour-old station is left out: five cities had one, and averaging every
# listed station fails all five. Callers therefore pass the rows of one hour
# (`Store.station_values_at`), never each station's own latest row.
#
# There is also a freshness limit between those two cases: Nankana Sahib, whose only
# station was three hours stale, was published on the station map and left out of the
# city ranking altogether. One observation, so the cut-off is bracketed (more than one
# hour, not more than three) rather than known.
#
# The same rule applied to the 24 hourly city values of a Pakistan calendar day gives
# the portal's daily calendar figure: 62 of 63 Lahore days exact, the miss being the
# one day it reports ten stations.
#
# Nothing is fitted here: this is a point hypothesis
# that reproduces the published number, and it is checked against that number before
# anything is said about it.
#
# Averaging the index rather than the concentration is not the method the US EPA
# publishes, and EPA Punjab does not say which it uses. The consequence that shows
# on screen is the one below: the mean is taken over values the portal has already
# truncated at 500, so on about half of all hours Lahore's headline is held down.


def round_half_up(x: float) -> int:
    """Ties away from zero, like the portal. Python's round() goes to even."""
    return int(math.floor(float(x) + 0.5))


def _as_float(v) -> float | None:
    """A usable float, or None. Survives None, NaN, pandas NA and numpy scalars.

    `_missing` does not catch `pandas.NA`, which is what `n_stations` and `aqi` come
    back as for the 35 cities that store an index with no station count: NA is not a
    float and `NA is None` is False, so it reached `int()` and raised. Nothing here
    may import pandas -- this module is deliberately stdlib only -- so the conversion
    itself is the test.
    """
    if _missing(v):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def city_index(station_aqis) -> int | None:
    """The portal's city rule: round_half_up(mean of the published station AQIs)."""
    vs = [f for f in (_as_float(v) for v in station_aqis) if f is not None]
    if not vs:
        return None
    return round_half_up(sum(vs) / len(vs))


@dataclass(frozen=True)
class CityCapEstimate:
    """What the published city figure would be if its capped stations were not capped."""
    published: int
    estimate: int
    capped: int
    n_stations: int


CITY_CEILING = 500


def city_cap_estimate(rows, n_stations, published,
                      scale: Scale = DEFAULT_SCALE) -> CityCapEstimate | None:
    """(published, estimate, capped, n) when the city mean averages in capped stations.

    `rows` is an iterable of (aqi, pm25, pm10) for one hour. None -- say nothing --
    whenever the claim cannot be made honestly:

    * our station set is not the set the portal averaged (`n_stations` missing, or a
      different count). At 45% capture this is the common case: on 10 Dec only 251
      of 542 matched Lahore city-hours had the full set. A mean over a subset is not
      the portal's mean and must not be presented as one.
    * no station is at the ceiling, so nothing is hidden.
    * the rule does not reproduce the published figure for this hour. The portal has
      changed its arithmetic unannounced three times in five weeks; if it changes a
      fourth time this line disappears instead of printing a wrong number.
    * a capped station is past the plausibility bound, so `aqi_estimate` refuses it.
      Then the mean has no honest estimate either and the figure is withheld.
    """
    rows = [tuple(r) for r in rows]
    n = _as_float(n_stations)
    pub = _as_float(published)
    if not rows or n is None or pub is None or len(rows) != int(n):
        return None
    aqis = [_as_float(a) for a, _, _ in rows]
    if any(a is None for a in aqis):
        return None
    if city_index(aqis) != round_half_up(pub):
        return None
    capped = [a for a in aqis if a >= CITY_CEILING]
    if not capped:
        return None
    lifted = []
    for aqi, (_, pm25, pm10) in zip(aqis, rows):
        if aqi < CITY_CEILING:
            lifted.append(aqi)
            continue
        e, _ = aqi_estimate(pm25, pm10, scale)
        if e is None:
            return None          # refused above the bound: no honest city estimate
        lifted.append(float(e))
    estimate = city_index(lifted)
    if estimate is None or estimate <= round_half_up(pub):
        return None
    return CityCapEstimate(round_half_up(pub), estimate, len(capped), int(n))


@dataclass(frozen=True)
class Band:
    lo: int
    hi: int
    label: str
    colour: str  # hex, used by the map layers


PUNJAB_BANDS = [
    Band(0, 50, "Good", "#7FB069"),
    Band(51, 100, "Satisfactory", "#C7D66D"),
    Band(101, 150, "Moderate", "#E8A33D"),
    Band(151, 200, "Unhealthy for sensitive groups", "#EE9D52"),
    Band(201, 300, "Unhealthy", "#E0736A"),
    Band(301, 400, "Very unhealthy", "#C98FDB"),
    Band(401, 500, "Hazardous", "#8B3A62"),
]

US_BANDS = [
    Band(0, 50, "Good", "#00E400"),
    Band(51, 100, "Moderate", "#FFFF00"),
    Band(101, 150, "Unhealthy for sensitive groups", "#FF7E00"),
    Band(151, 200, "Unhealthy", "#FF0000"),
    Band(201, 300, "Very unhealthy", "#8F3F97"),
    Band(301, 500, "Hazardous", "#7E0023"),
]


def band_for(aqi: int | None, scheme: Literal["punjab", "us"] = "punjab") -> Band | None:
    if aqi is None:
        return None
    bands = PUNJAB_BANDS if scheme == "punjab" else US_BANDS
    a = max(0, min(500, int(aqi)))
    for b in bands:
        if b.lo <= a <= b.hi:
            return b
    return bands[-1]


def hex_to_rgb(colour: str) -> list[int]:
    c = colour.lstrip("#")
    return [int(c[i : i + 2], 16) for i in (0, 2, 4)]
