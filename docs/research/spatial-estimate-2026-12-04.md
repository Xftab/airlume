# An AQI for a place with no station: how well interpolation does, and where it fails

Produced by `scripts/score_spatial.py` (2000 bootstrap draws, seed 20261204). Re-run it
whenever the archive grows or a station is added, and copy the distance table back into
`airlume/spatial/field.py`.

## The question

Lahore has 11 monitoring stations and several hundred named neighbourhoods
(`data/registry/lahore_areas_osm.csv`). Asked about Johar Town, the app can either answer
with the nearest station and say how far away it is, or interpolate between all the stations
reporting that hour. Which is less wrong, and by how much?

## Method

Leave one station out. Archive: Lahore station readings, 14 Oct to 2 Dec 2026, 513 distinct hours.
An hour is used only if at least 4 stations reported in it, which leaves
**499 hours and 5366 station-hours**. In each such hour every station is held out in
turn, predicted from the remaining ones, and compared with what it actually reported.

Five methods: the **nearest** remaining station (what the app answered before), **inverse
distance weighting** at powers 1, 2 and 3 (distances floored at 0.1 km, as in the module), and
the plain **mean** of the remaining stations. The mean is the baseline that matters: if the
city-wide mean is as good as IDW, distance adds nothing and the feature should say so.

Intervals are a **cluster bootstrap over whole hours** - all eleven readings in an hour share
one weather, so resampling rows would pretend to far more independent evidence than exists.
Each draw resamples 499 hours with replacement and keeps every row of them.
Paired differences are computed inside the same draw, so the interval on a difference is the
interval on that difference and not the overlap of two separate intervals.

Errors are in AQI points on the published 0-500 scale.

## Headline

| method | MAE | 95% CI | median error | 95% CI | mean bias |
|---|---|---|---|---|---|
| nearest station | 66.6 | 62.4 to 70.6 | 39.0 | 36.0 to 42.0 | +10.9 |
| IDW power 1 | 52.7 | 49.8 to 55.6 | 34.4 | 31.4 to 37.4 | +1.1 |
| IDW power 2 | 54.9 | 51.8 to 58.0 | 34.8 | 32.3 to 37.8 | +2.1 |
| IDW power 3 | 57.5 | 54.2 to 60.8 | 35.9 | 32.8 to 38.8 | +3.2 |
| mean of stations | 52.5 | 49.8 to 55.4 | 35.3 | 32.3 to 38.0 | -0.0 |

Mean bias is prediction minus truth, so a negative figure means the method reads low.

| IDW power 1 minus | difference in MAE | 95% CI | draws where IDW1 is not better |
|---|---|---|---|
| nearest station | -13.9 | -15.6 to -12.1 | 0.0% |
| IDW power 2 | -2.2 | -2.7 to -1.7 | 0.0% |
| IDW power 3 | -4.9 | -5.7 to -4.0 | 0.0% |
| mean of stations | +0.1 | -0.3 to +0.6 | 72.5% |

## Is distance doing any work? (the mean-of-stations check)

This is the check that decides whether the feature is worth having.
IDW power 1 is 52.7 against 52.5 for the plain city-wide mean, a difference of
+0.1 (95% CI -0.3 to +0.6), and 66.6 for the
nearest station, a difference of -13.9 (-15.6 to -12.1).
Read the CI on the mean comparison before quoting the nearest-station comparison: most of
IDW's advantage over a single nearby station is simply that it averages eleven numbers instead
of trusting one, and averaging without any distance weighting captures most of that.

Part of the apparent skill is simply that the city is similar everywhere in a given hour, and
the mean comparison is how much: essentially all of it. What distance weighting buys is a
little accuracy at the network's interior and in the dirtiest hours (see the bands below), not
a better city average.

For scale, the median spread between the highest and lowest of the stations predicting a
held-out station in the same hour is **180 AQI points**. An error of
~53 points is therefore not small against the thing being estimated; it is roughly a
third of the within-hour spread.

## Error by distance to the nearest station

| nearest other station | station-hours | nearest MAE | IDW1 MAE | 95% CI | mean MAE |
|---|---|---|---|---|---|
| 0 to 5 km | 1942 | 75.9 | 55.4 | 51.9 to 59.2 | 53.6 |
| 5 to 8 km | 483 | 47.0 | 48.0 | 44.6 to 51.5 | 48.9 |
| 8 to 12 km | 1940 | 61.8 | 45.6 | 42.8 to 48.6 | 46.0 |
| over 12 km | 1001 | 67.2 | 63.3 | 59.6 to 67.2 | 64.8 |

These are the numbers `field.py` quotes as `MEASURED_MAE`:

```python
MEASURED_MAE = (
    (0.0, 5.0, 55.4, (51.9, 59.2)),
    (5.0, 8.0, 48.0, (44.6, 51.5)),
    (8.0, 12.0, 45.6, (42.8, 48.6)),
    (12.0, 999.0, 63.3, (59.6, 67.2)),
)
```

Caveat on reading them: in this study the held-out point is itself a station, so its nearest
neighbour is at least as far as the station spacing. A real query point can sit 1 km from a
station inside a dense cluster, a geometry the study never tests. The 0-5 km band is the
closest analogue and is the most pessimistic of the near bands.

## Error by the level itself

| actual AQI | station-hours | nearest MAE | IDW1 MAE | 95% CI | mean MAE |
|---|---|---|---|---|---|
| 0 to 200 | 2579 | 43.7 | 34.8 | 32.5 to 37.4 | 34.8 |
| 200 to 300 | 1362 | 75.7 | 52.6 | 49.2 to 56.0 | 51.4 |
| 300 to 400 | 705 | 88.5 | 56.9 | 52.7 to 61.5 | 55.7 |
| over 400 | 720 | 109.7 | 113.0 | 102.6 to 125.0 | 115.0 |

A single MAE quoted at every level would mislead, in both directions: a fixed band is far too
wide at clean-air levels and too narrow in the worst air, which is exactly when someone is
asking. Below AQI 200 the error is about a third of what it is above 400, and above 400 the
nearest station is as good as IDW or better - the distance weighting's advantage disappears
precisely in the worst air, partly because those hours are the censored ones (see below).
`field.py` bands its error by distance only, so at high levels its quoted band is optimistic;
treat the level table as the correction.

## Edge of the network against inside it

A held-out station is "inside" when it falls within the convex hull of the stations predicting
it, and on the "edge" when it falls outside, where interpolation becomes extrapolation.

| held-out station | station-hours | IDW1 MAE | 95% CI | nearest MAE | mean MAE |
|---|---|---|---|---|---|
| inside the hull of the others | 2412 | 48.3 | 45.6 to 51.3 | 65.4 | 47.2 |
| on the edge (outside the hull) | 2954 | 56.2 | 53.1 to 59.4 | 67.5 | 56.9 |

## Does one station carry the result?

Each row drops one station from the network altogether - it is neither predicted nor used as a
predictor - and re-runs the whole study.

| station dropped from the network | station-hours left | IDW1 MAE | move | its own MAE when held out |
|---|---|---|---|---|
| Multan Road (LHR-MR) | 4871 | 49.7 | -2.9 | 71.4 |
| DHA Phase 6 (LHR-DHA6) | 4885 | 54.9 | +2.3 | 37.7 |
| Wagha Border (LHR-WB) | 4866 | 50.5 | -2.2 | 80.5 |
| Egerton Road (LHR-EG) | 4872 | 54.6 | +2.0 | 41.5 |
| Barki Road (LHR-BR) | 4880 | 54.2 | +1.5 | 44.8 |
| Safari Park (LHR-SP) | 4881 | 54.1 | +1.4 | 44.7 |
| Gulberg III (LHR-GB3) | 4893 | 54.0 | +1.3 | 47.6 |
| GT Road (LHR-GT) | 4882 | 52.0 | -0.6 | 53.7 |
| Kahna Nau (LHR-KN) | 4873 | 53.3 | +0.6 | 47.0 |
| Punjab University (LHR-PU) | 4869 | 53.0 | +0.4 | 54.4 |
| Shahdara (LHR-SHD) | 4876 | 52.5 | -0.2 | 55.0 |

## The 500 ceiling

The published AQI scale stops at 500 and readings pile up on it: **459 of 5366
held-out station-hours (8.6%) sit exactly on 500**, so the true value is unknown and
only known to be at least 500. The error there is censored, and the mean bias of IDW at those
points is -125 points - it reads low by construction, because no predictor can
exceed 500 either.

| study | station-hours | hours | IDW1 MAE | 95% CI | nearest MAE | mean MAE |
|---|---|---|---|---|---|---|
| every hour | 5366 | 499 | 52.7 | 49.8 to 55.6 | 66.6 | 52.5 |
| hours with no station on 500 | 3376 | 314 | 34.6 | 32.4 to 36.9 | 43.7 | 34.9 |

Dropping every hour in which any station touched the ceiling leaves 3376 station-hours
and an IDW1 MAE of 34.6. Neither figure is the truth: the full study understates the
error at the top of the scale, the censored-free study removes the worst air in the record and
so understates the error that matters most. Quote both.

## One defect found while validating (4 Dec 2026)

The refusal branch for a point beyond `MAX_NEAREST_KM` built its `PointEstimate` with its
arguments one position out of line and raised `TypeError` instead of refusing, so any query
for a place more than 15 km from every station crashed rather than declining. A single missing
argument was added; nothing else in the module's structure was touched. The test
`test_a_point_beyond_max_nearest_km_refuses_and_names_no_number` now covers that path.

## What this can and cannot be used for

It can: give a neighbourhood a number with an honest error band, so someone in Johar Town gets
"about X, give or take Y" instead of a station name 3 km away with no error at all; drive a
smooth city surface for the map; rank neighbourhoods coarsely within one hour.

It cannot: resolve a street, a junction or a brick kiln; tell anyone whether their own air is
safe to breathe at a given hour; support a health or legal claim; stand in for a monitor in any
report. **This is interpolation between sparse monitors, not a dispersion model.** It knows
nothing about roads, industry, wind direction or the time of day. Two points 500 m apart, one
beside a main road, get almost the same number.

Also true and worth stating: the archive is seven weeks of one autumn, all of it in Lahore's
smog season, so none of this is validated for clean months or for any other city.

## What would make it better

1. **More stations.** The error is set by a ~180-point within-hour spread sampled
   at 11 points. Nothing clever beats a denser network.
2. **Land-use regression.** `data/registry/lahore_landuse_1km.csv` already carries distance to
   major road and to industry per 1 km cell; `lahore_population_1km.csv` carries population.
   Regressing the station residuals on those would let the estimate differ between a roadside
   and a park, which pure distance weighting cannot.
3. **Satellite AOD.** A column-aerosol field would supply the spatial pattern between monitors
   that the monitors themselves cannot see. It needs calibration against the stations and
   introduces its own cloud-cover gaps.
4. **Wind.** The readings carry wind speed and direction; an upwind-weighted scheme is the
   cheapest physical improvement available from data already collected.

Until any of that is done, the module reports the measured error with every value, and the
sentence it writes never calls an estimate a measurement.

## Reproducing

```
cd K:\airlume
.venv\Scripts\activate
python scripts\score_spatial.py
```

Tests covering the module's refusals, bounds and wording: `tests/test_spatial_field_2026_12_04.py`.

Agreement with the constants the module is quoting right now
(`OVERALL_MAE`, `BASELINE_MAE`, `VALIDATION`, `MEASURED_MAE`):

- `OVERALL_MAE`: measured 52.7, module says 52.7 - agrees
- `BASELINE_MAE`: measured 66.6, module says 66.6 - agrees
- `VALIDATION`: measured `499 hours, 5,366 station-hours, Lahore, 14 Oct to 2 Dec 2026`, module says `499 hours, 5,366 station-hours, Lahore, 14 Oct to 2 Dec 2026` - agrees
- `MEASURED_MAE` 0-5 km: measured 55.4 (51.9 to 59.2), module says 55.4 (51.9 to 59.2) - agrees
- `MEASURED_MAE` 5-8 km: measured 48.0 (44.6 to 51.5), module says 48.0 (44.6 to 51.5) - agrees
- `MEASURED_MAE` 8-12 km: measured 45.6 (42.8 to 48.6), module says 45.6 (42.8 to 48.6) - agrees
- `MEASURED_MAE` 12-999 km: measured 63.3 (59.6 to 67.2), module says 63.3 (59.6 to 67.2) - agrees
