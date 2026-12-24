# Prospective test of the frozen forecast: analysis plan (24 Dec 2026)

Written on 24 Dec 2026, 14:30 PKT, **before any forecast error was computed for hours after 17 Dec 20:00 UTC**. The data for those hours already existed in the archive when this was written. No model, setting, input or comparison below was changed after 18 Dec. The only new thing here is which rows get scored.

## What is frozen (from 18 Dec, `docs/research/forecast-met-preregistration-2026-12-18.md`)
- Served model: `gbm_met_src`. Hyperparameters, inputs and the 80% range method are as on 18 Dec. The code is `airlume/forecast/models_met.py` at commit `34f6ecb1` (18 Dec, `WeatherForecast`); none of `models_met.py`, `models.py`, `scoring.py` or `score_forecasts.py` has changed since.
- Protocol: `airlume.forecast.scoring.rolling_origin`, 7-day blocks, at least 21 training days, each block refitted only on hours before it. Hours where the portal published 500 are blanked.
- Weather input: the forecast made two days earlier (Open-Meteo Previous Runs, `_previous_day2`). Up to 18 Dec 23:00 UTC it comes from the scored feature file. After that it comes from the archive table `weather_forecast`, which the hourly collector fills. On the 432 hours where both exist, the two agree exactly (checked 24 Dec before scoring).

## Rows
- **Prospective set (P):** every origin at or after 17 Dec 20:00 UTC whose target hour has a published city AQI. This is the first origin after the last hour the 18 Dec choice could have seen.
- **Pooled hold-out (H):** every origin on a Karachi day from 3 Dec onwards, which is all days after the development period (30 Oct to 2 Dec). It contains the 18 Dec hold-out and P.

## Comparisons, decided now
1. **Replication at 1 h:** on P, `gbm_met_src` against the portal's own forecast (issue age 0 h), and also `gbm_met`, which never sees the portal's forecast. This is the claim the app makes.
2. **24 h:** on H, `gbm_met_src` against persistence, against the 3 Dec model `gbm` and against `diurnal_blend`. On 18 Dec these were "suggestive, not settled".
3. **All leads:** on P and on H, the paired day-block bootstrap (2,000 draws, seed 0) for every lead and comparator in the 18 Dec tables.
4. **Significance:** Diebold-Mariano with the Harvey-Leybourne-Newbold correction, hourly (Newey-West lag h-1) and on daily means. Holm correction within each period over the same family as on 18 Dec: five comparators at five leads, minus the portal at 12 and 24 h.
5. **80% range:** coverage per lead on P and on H, with a day-block bootstrap interval. The pre-registered target is 70% to 90%.

## How results will be described
- A comparison is called **better** only if its whole 95% interval is below zero **and** its Holm-adjusted p is below 0.05.
- If only the interval clears zero, it is **suggestive, not settled**.
- P has about seven days, so a non-significant result on P alone is **not** evidence against the 18 Dec finding. P is reported on its own, then pooled.
- Every number is reported whatever its direction.
