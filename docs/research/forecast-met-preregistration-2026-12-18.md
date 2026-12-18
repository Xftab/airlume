# Forecast with weather inputs (forecast-met): what will be scored, written before any hold-out score was seen (18 Dec 2026)

Written at about 10:30 PKT on 18 Dec 2026, before the new candidates were scored on anything.
The scoring script is `scripts/score_forecasts_met_2026_12_18.py`; the candidates are in
`airlume/forecast/models_met.py`. Nothing in `airlume/forecast/models.py` changes.
(Renamed from `..._v2` after the first run, so as not to be confused with the 17 Nov
`forecast_models_v2.py`; nothing else in this file was changed after scoring.)

## Why

The 3 Dec model (`gbm`) beats persistence at every lead up to 12 h and beats the portal at 1 h,
but at 24 h it is no better than persistence (skill -1.1%, CI [-9.4, 5.5]) and it uses no weather
forecast at all. Smog in Lahore is driven by stagnant air (low wind, cold humid nights), which a
weather forecast knows in advance and the AQI history does not. A new Lahore forecast built by
another student team (PeshGo, Devpost, Oct 2026) uses weather inputs and shows an 80% range;
Airlume shows only its mean error.

## Data

- Target: Lahore city AQI (`PB-LHE`), hourly, 8 Oct to 17 Dec 2026 UTC, 1,682 of 1,682 hours.
- Weather: Open-Meteo **Previous Runs API**, `best_match`, Lahore (31.55 N, 74.34 E), variables with
  the `_previous_day2` suffix: the value forecast for that hour by the model run two days earlier.
  So at any origin up to 24 h before the target, that forecast already existed. No reanalysis, no
  observed weather, no same-day forecast is used. Fetched once on 18 Dec 2026 through the laptop's
  browser (the cloud sandbox cannot reach the host); stored as
  `data/features/lahore_met_previous_day2_2026-12-18.csv`, checksum-verified against the download.
- Portal and CAMS forecasts: from the archive, only issues made at or before the origin.

## Candidates (fixed now)

1. `gbm`: the 3 Dec model, unchanged. Reference.
2. `gbm_met`: same model and settings, plus weather forecast at the target hour (temperature, humidity,
   10 m and 80 m wind, wind direction as sine and cosine, cloud, rain, sunlight) and the forecast change
   from the origin hour to the target hour (temperature, humidity, 10 m wind).
3. `gbm_met_src`: `gbm_met` plus two published forecasts as inputs: the portal's forecast for the target
   hour (latest issue at most 3 h old, leads up to 8 h) and the CAMS forecast change from the origin hour
   to the target hour (latest issue at most 12 h old). Missing when not published; imputed with a flag.
4. `ens_met`: the mean of `gbm_met`, a ridge model on the same features, and `diurnal_blend`.
5. Interval: an 80% range from quantile boosting (10th and 90th percentiles, `gbm_met` features),
   widened by split conformal calibration on the last 7 days of each training window.

Hyperparameters are the 3 Dec ones (depth 3, 120 iterations, rate 0.05, leaf 40, L2 1.0; ridge alpha 30)
for every candidate. Nothing is tuned.

## Protocol

- Same rolling origin as 3 Dec: 7-day expanding folds, at least 21 training days, 1 h embargo,
  same rows for every model, whole-day bootstrap (2,000).
- **Development period:** test days 30 Oct to 2 Dec (the days the 3 Dec run already saw).
- **Hold-out:** test days 3 Dec to 17 Dec PKT. No candidate has been scored on it.
- The model to serve is chosen on the development period only, before the hold-out is read:
  the candidate with the lowest mean MAE over leads 1, 3, 6, 12 and 24 h. If none beats `gbm`, `gbm` stays.
- On the hold-out the chosen model is reported against `gbm`, persistence, same hour yesterday, and the
  portal (1, 3, 6 h). A win is claimed only where the 95% interval of the difference is entirely below zero.
- Interval: coverage of the 80% range on the hold-out, by lead, and its mean width. Target 80%;
  anything from 70% to 90% is reported as close to target, outside that as miscalibrated.

## What would count against the idea

- `gbm_met` no better than `gbm` on the hold-out at 12 and 24 h.
- The 80% range covering under 70% of hold-out hours.
Both would be reported as found.
