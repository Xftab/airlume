# Look-ahead inflation: ERA5 in place of the weather forecast (18 Dec 2026)

Exploratory, not pre-registered. ERA5 is observed weather: not available to a real forecast.
Negative = ERA5 looks better, i.e. how much a study using reanalysis would overstate skill.

| lead | model | n | MAE with the 2-day-old forecast | MAE with ERA5 | ERA5 minus forecast | 95% CI |
|---|---|---|---|---|---|---|
| 1 h | gbm_met | 268 | 15.2 | 14.8 | -0.4 | [-1.5, 0.4] |
| 1 h | gbm_met_src | 268 | 15.4 | 14.5 | -0.9 | [-1.8, -0.1] |
| 1 h | ens_met | 268 | 16.4 | 16.0 | -0.4 | [-0.9, 0.1] |
| 3 h | gbm_met | 266 | 33.8 | 30.1 | -3.7 | [-5.4, -2.2] |
| 3 h | gbm_met_src | 266 | 31.7 | 29.8 | -1.9 | [-3.8, -0.0] |
| 3 h | ens_met | 266 | 35.5 | 32.6 | -3.0 | [-4.4, -1.5] |
| 6 h | gbm_met | 263 | 49.7 | 38.9 | -10.8 | [-15.4, -6.5] |
| 6 h | gbm_met_src | 263 | 46.3 | 38.3 | -8.0 | [-12.4, -4.0] |
| 6 h | ens_met | 263 | 54.5 | 48.1 | -6.4 | [-9.1, -3.9] |
| 12 h | gbm_met | 257 | 62.0 | 59.1 | -2.9 | [-10.0, 5.1] |
| 12 h | gbm_met_src | 257 | 60.9 | 56.1 | -4.8 | [-10.6, 1.4] |
| 12 h | ens_met | 257 | 68.0 | 63.5 | -4.5 | [-7.8, -1.1] |
| 24 h | gbm_met | 245 | 57.7 | 56.3 | -1.4 | [-4.6, 2.7] |
| 24 h | gbm_met_src | 245 | 53.7 | 58.0 | 4.3 | [1.6, 7.1] |
| 24 h | ens_met | 245 | 56.7 | 56.5 | -0.2 | [-3.9, 4.4] |
