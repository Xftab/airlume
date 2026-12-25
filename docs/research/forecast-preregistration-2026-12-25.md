# Preregistration: portal blend and volatility-widened range on days from 26 Dec 2026

Written 24 Dec 2026, before any hour of 25 Dec or later existed in the archive. Nothing served changes.
Code: `scripts/forecast_prereg_2026_12_25.py` and `airlume/forecast/evaluation_2026_12_24.py`.
Amendment, 25 Dec 2026, about 04:00 PKT: this file was not committed before 25 Dec, so 25 Dec no longer counts. The first day is now 26 Dec. Nothing on days from 25 Dec was scored before this change. Commit this file and the code before 26 Dec; without that commit the date cannot be shown.

## What was already known
- Both ideas came from exploratory work on 24 Dec that included the days 3 to 23 Dec (the range misses
  fast-changing hours; a portal blend looked useful at 6 h).
- The parameters below were chosen only on data up to 2 Dec 23:00 PKT. That window also chose the
  served model, so development results are exploratory and are not evidence of improvement.
- Several forms of the range were tried on development data (additive and multiplicative widening, with
  and without a narrowing factor). The form below was kept because it only ever widens.

## Common definitions
- Series y: Lahore city AQI by hour, values of 500 or more treated as missing. Origin t, lead h.
- m(t,h): the frozen `gbm_met_src` forecast; [L(t,h), U(t,h)]: its frozen 80% range (18 Dec).
- Rolling origin as on 18 Dec (7-day blocks, refitted on earlier hours only).
- Actuals and past inputs are the archive's latest values; the portal may have revised them.

## (a) Blend at 3 h and 6 h
- p(t,h): the portal forecast for t+h from the latest issue at or before t, at most 3 h old.
- b(t,h): median of (portal - actual) over issues i with target i+h in (t - 14 days, t]; 0 if fewer than 24 pairs.
- forecast = 0.7 m + 0.3 (p - b); forecast = m when p is missing.
- Scored on origins where p exists. Metric: mean absolute error, blend minus m, paired.
- **Pass at a lead** if the upper end of the 97.5% interval (two leads) is below 0.

## (b) Range at 1, 3 and 6 h
- v(t) = |y(t) - y(t-1)|.
- f = clip(v / 17.0, 1, 4) ^ 0.1; f = 1 if v is missing.
- c = (L+U)/2, w = (U-L)/2. New range [max(c - f w, 0), c + f w] when f > 1, otherwise unchanged.
- Volatile hours: v > 17.0, known at the origin.
- Metric: interval (Winkler) score, (hi - lo) + 10 max(lo - y, 0) + 10 max(y - hi, 0); lower is better.
- **Pass at a lead** only if all three hold: the upper end of the 98.33% interval (three leads) of
  (new score - frozen score) is below 0; coverage on volatile hours is higher than the frozen range's;
  overall coverage is between 75% and 92%.

## Window and intervals
- The first 28 Karachi days from 26 Dec that have data and whose 6 h targets have all passed. Days the
  collector missed entirely do not count, so the window may run past 21 Jan 2027.
- Intervals resample whole days (2,000 draws, seed 0). Leads are reported separately; a pass at one
  lead says nothing about another.
- The script refuses before 28 days exist. Score once; any later change of rule or parameter is a new
  preregistration. Outcome-defined groups (actual change) may be reported but do not decide anything.

## Development results (exploratory, up to 2 Dec; not evidence of improvement)

| item | lead | candidate | frozen | difference | 95/97.5/98.33% interval |
|---|---|---|---|---|---|
| blend MAE (97.5%) | 3 h | 33.2 | 35.1 | -2.0 | [-4.0, +0.2] |
| blend MAE (97.5%) | 6 h | 43.9 | 46.5 | -2.6 | [-4.8, -0.4] |
| range score (98.33%) | 1 h | 94.9 | 95.4 | -0.4 | [-1.4, +0.4] |
| range score (98.33%) | 3 h | 201.3 | 200.4 | +1.0 | [-1.0, +2.8] |
| range score (98.33%) | 6 h | 280.1 | 277.4 | +2.6 | [+0.8, +4.4] |
| volatile-hour coverage | 1 h | 80% | 78% | | |
| volatile-hour coverage | 3 h | 83% | 79% | | |
| volatile-hour coverage | 6 h | 85% | 83% | | |

On development data the widening helps the score slightly at 1 h only and makes it worse at 3 and 6 h,
where leaving the range unchanged scored best. Failure of (b) at 3 and 6 h is therefore the likely outcome.
