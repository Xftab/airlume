# Paste-ready text for the report (18 Dec 2026)

Two inserts: section 5.4 (forecast results, replacing the 17 Nov / 3 Dec text where they differ) and a Related Work section for Chapter 2. Sources: `docs/research/forecast-met-2026-12-18.md` (pre-registered scores), `docs/research/forecast-met-robustness-2026-12-18.md` (exploratory tests), `docs/research/literature-forecast-2026-12-18.md` (literature, about 75 references with links). Every figure below was copied from those files' JSON twins by script. **Check every citation against the reference list before submitting; the literature file marks the ones it could not verify.**

---

## 5.4 Forecasting the Lahore city AQI

**Set-up.** The target is the Punjab EPA portal's published hourly city AQI for Lahore, the figure the public sees. The series runs from 8 Oct to 17 Dec 2026 (1,682 hours, none missing); hours at the portal's 500 cap are blanked. Models are fitted per lead time (1, 3, 6, 12, 24 h) on data before each forecast origin only, in 7-day rolling-origin folds with at least 21 training days. Uncertainty in every difference is a 95% interval from a whole-day bootstrap (2,000 draws).

**What was added on 18 Dec.** Three candidates were added to the 3 Dec gradient-boosting model:
- `gbm_met`: the 3 Dec model plus a weather forecast. The weather comes from the Open-Meteo Previous Runs API: for each hour, the value the weather model run two days earlier forecast. Every weather input therefore existed at the forecast origin; no observed or reanalysis weather is used.
- `gbm_met_src`: `gbm_met` plus two published forecasts as inputs: the portal's own forecast at 1 to 8 h, and the CAMS forecast change.
- `ens_met`: an average of `gbm_met`, a ridge model and a daily-profile blend.

**Protocol.** The candidates, their settings (unchanged from 3 Dec), the selection rule and the success criteria were written down before any score was read (`docs/research/forecast-met-preregistration-2026-12-18.md`). The serving model was chosen on 30 Oct to 2 Dec. It was then scored once on 3 to 17 Dec: days on which no candidate had been scored or chosen. Within that hold-out, each forecast is still refitted on all earlier data, as a live forecast would be.

**Results (hold-out, `gbm_met_src`).**

| Compared with | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| The 3 Dec model (no weather) | +0.2 [-0.6, 1.0] | -0.5 | -4.8 [-10.8, 0.4] | -5.2 [-12.5, 1.1] | **-6.9 [-13.0, -1.5]** |
| Persistence | -2.7 | -7.5 | -16.3 | -14.4 | **-8.5 [-18.1, -2.5]** |
| The portal's forecast | **-10.0 [-15.7, -5.5]** | -3.2 [-8.2, 2.3] | +5.8 [-3.8, 16.6] | – | – |

Differences are in mean absolute error, AQI points; negative favours Airlume.
- This is the first model in the project to beat persistence at 24 h on held-out days.
- At 24 h a simple daily-profile blend did as well (MAE 50.2 against 51.2).
- On the hold-out, the 3 Dec model had been significantly worse than the portal at 6 h (+15.5 [+1.3, +29.7]). The weather inputs remove that gap.

**Robustness (exploratory, not pre-registered).** Diebold-Mariano tests with the Harvey-Leybourne-Newbold correction were run on the same rows.
- **The 1 h win over the portal holds.** It gives p < 0.002 on daily means, and it survives a Holm correction across the 23 hold-out comparisons.
- **It does not depend on the portal's forecast as an input.** `gbm_met`, which never sees that forecast, had MAE 18.1 against the portal's 28.0 at 1 h (p = 0.002 on daily means).
- **The 24 h gains are suggestive, not settled.** Unadjusted they give p ≈ 0.03 to 0.04, but after the Holm correction p ≈ 0.40.
- **Week by week, the 24 h gain over the 3 Dec model is negative in all seven folds** (from -0.2 to -15.5).

**How much observed weather would have flattered the score (exploratory).** The protocol was rerun with ERA5 reanalysis weather, which is only known after the fact, in place of the forecast made two days earlier, on the hold-out hours ERA5 covers (3 to 13 Dec). The change is small at 1 h (-0.4 to -0.9 AQI points). It is clear at 3 h (-1.9 to -3.7) and largest at 6 h: -6.4 to -10.8 across the three models, -8.0 [-12.4, -4.0] for the served model, whose MAE would fall from 46.3 to 38.3. At 24 h there was no gain; for the served model ERA5 was worse, +4.3 [1.6, 7.1], which we cannot explain and treat as noise until it replicates. At 6 h, then, the shortcut is worth more than the whole gain the honest weather forecast gave over the no-weather model (4.8 on 3 to 17 Dec). Studies that use reanalysis or observed weather as forecast inputs (e.g. PeshGo) should be read with this in mind.

**The 80% range.** Quantile boosting at 10% and 90%, widened by split-conformal calibration on the last 7 days of each training window. It held 81 to 83% of hours on the development period but **67 to 82% on the hold-out**, below target at most leads and under 70% at 12 h. This matches the known loss of conformal coverage under drift (Barber et al., 2023; Gibbs & Candès, 2021). The app says so beside the range.

**Limits.**
- One city and one smog season.
- 15 to 16 hold-out days, with intervals that are probably slightly narrow because smog episodes outlast a day.
- Four candidates were compared during selection.
- At 1 to 8 h the served model leans on the portal's own forecast, so its 1 h advantage is partly a correction of that forecast (but see the `gbm_met` result above).
- The weather comes from one grid cell for the whole city.

**Next.**
- Keep the model frozen and score it live through February as a second hold-out.
- Pre-register an adaptive conformal range.
- Apply the frozen protocol to two or three other Punjab cities.

---

## 2.x Related work (draft)

Use Part 2 (a) of `docs/research/literature-forecast-2026-12-18.md` as the base text (about 800 words, six themes). Before pasting:

1. **Do not cite Latif et al. (2025, PLOS ONE).** It was retracted on 4 Feb 2026.
2. **Do not claim Airlume is the first air-quality chatbot or the first Urdu one.** Punjab's EcoBot (Dawn, 11 Oct 2025) answers current-AQI questions on WhatsApp in English and Urdu. Airlume's difference is the validated form with code-written answers, plus history, forecast and maps.
3. **The novelty claims to keep (file Part 2 (b)), each with its limit stated:**
   - archived forecast weather of the correct vintage on a rolling origin, for Lahore;
   - the first independent score of the Punjab EPA's own forecast that we found;
   - exact reproduction of the published AQI as an audit method;
   - a pre-registered, score-once hold-out with negative results reported.
4. **Part 2 (c) lists nine reviewer objections and the evidence for each.**
   - Settled: three of them (significance, the portal-input objection, the 24 h baseline tie) by the robustness file.
   - Settled: the look-ahead question, by the ERA5 experiment (19 Dec).
