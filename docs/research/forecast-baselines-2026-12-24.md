# Forecast against fairer baselines (24 Dec 2026, exploratory)

Script: `scripts/forecast_baselines_2026_12_24.py`. Model `gbm_met_src` (frozen 18 Dec), Lahore city AQI, data to 2026-12-24 18:00:00+00:00. Negative difference means the first forecast has the smaller error. Intervals are 95% from resampling whole days, not corrected for the number of comparisons.

- `portal0`: the portal forecast issued in the origin hour, as published.
- `recal`: walk-forward median regression of (actual - last) on (portal - last), fitted on earlier issues only.
- The portal publishes 8 hours per issue, so it has no 24 h forecast.
- The development days (to 2 Dec) were used to choose the model. They are not confirmation.
- The change groups use the outcome, so they describe failures and cannot be used to warn of them.
- Persistence can never call an onset (the origin is below 301).

## holdout_from_3_Dec

| rows | lead | A | B | n | days | MAE A | MAE B | A minus B | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | persistence | 522 | 22 | 16.6 | 19.7 | -3.1 | [-4.6, -1.5] |
| all_origins | 3 h | gbm_met_src | persistence | 520 | 22 | 34.8 | 44.0 | -9.2 | [-13.0, -5.4] |
| all_origins | 6 h | gbm_met_src | persistence | 517 | 22 | 46.3 | 65.3 | -19.0 | [-29.1, -7.8] |
| all_origins | 24 h | gbm_met_src | persistence | 499 | 21 | 53.4 | 60.6 | -7.2 | [-13.7, -2.8] |
| portal_origins | 1 h | gbm_met_src | persistence | 168 | 21 | 18.4 | 21.7 | -3.3 | [-5.9, -0.4] |
| portal_origins | 1 h | gbm_met_src | portal0 | 168 | 21 | 18.4 | 29.9 | -11.4 | [-15.5, -7.7] |
| portal_origins | 1 h | gbm_met_src | recal | 168 | 21 | 18.4 | 21.3 | -2.9 | [-4.9, -0.8] |
| portal_origins | 1 h | persistence | portal0 | 168 | 21 | 21.7 | 29.9 | -8.2 | [-13.7, -3.6] |
| portal_origins | 1 h | recal | portal0 | 168 | 21 | 21.3 | 29.9 | -8.5 | [-12.7, -5.1] |
| portal_origins | 3 h | gbm_met_src | persistence | 167 | 21 | 34.7 | 47.9 | -13.2 | [-19.5, -6.3] |
| portal_origins | 3 h | gbm_met_src | portal0 | 167 | 21 | 34.7 | 38.4 | -3.8 | [-7.9, +0.9] |
| portal_origins | 3 h | gbm_met_src | recal | 167 | 21 | 34.7 | 38.3 | -3.6 | [-6.3, -0.5] |
| portal_origins | 3 h | persistence | portal0 | 167 | 21 | 47.9 | 38.4 | +9.4 | [+0.4, +18.2] |
| portal_origins | 3 h | recal | portal0 | 167 | 21 | 38.3 | 38.4 | -0.1 | [-2.4, +2.1] |
| portal_origins | 6 h | gbm_met_src | persistence | 165 | 21 | 51.9 | 69.4 | -17.5 | [-32.3, -1.7] |
| portal_origins | 6 h | gbm_met_src | portal0 | 165 | 21 | 51.9 | 48.2 | +3.7 | [-4.0, +11.8] |
| portal_origins | 6 h | gbm_met_src | recal | 165 | 21 | 51.9 | 49.2 | +2.7 | [-6.2, +10.6] |
| portal_origins | 6 h | persistence | portal0 | 165 | 21 | 69.4 | 48.2 | +21.2 | [+5.9, +35.3] |
| portal_origins | 6 h | recal | portal0 | 165 | 21 | 49.2 | 48.2 | +1.0 | [-4.7, +7.4] |

Onsets of AQI 301+ (origin below 301, target 301 or more):

| rows | lead | forecast | onsets | caught | 301+ calls | false calls |
|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | 19 | 3 | 7 | 4 |
| all_origins | 1 h | persistence | 19 | 0 | 0 | 0 |
| portal_origins | 1 h | gbm_met_src | 9 | 2 | 5 | 3 |
| portal_origins | 1 h | persistence | 9 | 0 | 0 | 0 |
| portal_origins | 1 h | portal0 | 9 | 3 | 10 | 7 |
| portal_origins | 1 h | recal | 9 | 2 | 3 | 1 |
| all_origins | 3 h | gbm_met_src | 49 | 14 | 25 | 11 |
| all_origins | 3 h | persistence | 49 | 0 | 0 | 0 |
| portal_origins | 3 h | gbm_met_src | 16 | 5 | 11 | 6 |
| portal_origins | 3 h | persistence | 16 | 0 | 0 | 0 |
| portal_origins | 3 h | portal0 | 16 | 10 | 17 | 7 |
| portal_origins | 3 h | recal | 16 | 10 | 16 | 6 |
| all_origins | 6 h | gbm_met_src | 73 | 35 | 61 | 26 |
| all_origins | 6 h | persistence | 73 | 0 | 0 | 0 |
| portal_origins | 6 h | gbm_met_src | 25 | 4 | 17 | 13 |
| portal_origins | 6 h | persistence | 25 | 0 | 0 | 0 |
| portal_origins | 6 h | portal0 | 25 | 7 | 13 | 6 |
| portal_origins | 6 h | recal | 25 | 11 | 27 | 16 |
| all_origins | 24 h | gbm_met_src | 65 | 14 | 36 | 22 |
| all_origins | 24 h | persistence | 65 | 0 | 0 | 0 |

80% range, share of outcomes inside:

| lead | hours | n | days | inside | 95% CI |
|---|---|---|---|---|---|
| 1 h | all | 522 | 22 | 76% | [69, 82] |
| 1 h | steady (change <=20) | 329 | 22 | 93% | [90, 97] |
| 1 h | fast (change >50) | 27 | 12 | 15% | [4, 26] |
| 1 h | fast rise | 13 | 10 | 23% | [0, 45] |
| 1 h | fast fall | 14 | 7 | 7% | [0, 23] |
| 3 h | all | 520 | 22 | 76% | [71, 82] |
| 3 h | steady (change <=20) | 182 | 22 | 99% | [97, 100] |
| 3 h | fast (change >50) | 171 | 20 | 39% | [30, 48] |
| 3 h | fast rise | 86 | 19 | 52% | [39, 63] |
| 3 h | fast fall | 85 | 18 | 26% | [14, 39] |
| 6 h | all | 517 | 22 | 74% | [67, 81] |
| 6 h | steady (change <=20) | 123 | 21 | 96% | [90, 100] |
| 6 h | fast (change >50) | 261 | 21 | 55% | [45, 65] |
| 6 h | fast rise | 125 | 20 | 65% | [50, 78] |
| 6 h | fast fall | 136 | 21 | 46% | [35, 58] |
| 24 h | all | 499 | 21 | 82% | [74, 88] |
| 24 h | steady (change <=20) | 109 | 20 | 100% | [100, 100] |
| 24 h | fast (change >50) | 257 | 21 | 65% | [53, 77] |
| 24 h | fast rise | 112 | 17 | 65% | [47, 82] |
| 24 h | fast fall | 145 | 17 | 65% | [48, 81] |

## development

| rows | lead | A | B | n | days | MAE A | MAE B | A minus B | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | persistence | 814 | 34 | 17.7 | 24.3 | -6.6 | [-7.3, -5.8] |
| all_origins | 3 h | gbm_met_src | persistence | 814 | 34 | 36.0 | 59.1 | -23.0 | [-25.8, -20.4] |
| all_origins | 6 h | gbm_met_src | persistence | 814 | 34 | 46.0 | 94.5 | -48.5 | [-53.8, -43.2] |
| all_origins | 24 h | gbm_met_src | persistence | 814 | 34 | 58.1 | 60.7 | -2.6 | [-10.5, +4.3] |
| portal_origins | 1 h | gbm_met_src | persistence | 269 | 33 | 17.0 | 25.5 | -8.5 | [-10.4, -6.8] |
| portal_origins | 1 h | gbm_met_src | portal0 | 269 | 33 | 17.0 | 29.4 | -12.4 | [-16.7, -8.0] |
| portal_origins | 1 h | gbm_met_src | recal | 269 | 33 | 17.0 | 23.2 | -6.2 | [-7.9, -4.5] |
| portal_origins | 1 h | persistence | portal0 | 269 | 33 | 25.5 | 29.4 | -3.9 | [-8.6, +1.1] |
| portal_origins | 1 h | recal | portal0 | 269 | 33 | 23.2 | 29.4 | -6.2 | [-10.0, -2.1] |
| portal_origins | 3 h | gbm_met_src | persistence | 270 | 33 | 35.3 | 65.7 | -30.4 | [-34.9, -26.3] |
| portal_origins | 3 h | gbm_met_src | portal0 | 270 | 33 | 35.3 | 41.8 | -6.5 | [-12.8, -0.4] |
| portal_origins | 3 h | gbm_met_src | recal | 270 | 33 | 35.3 | 40.2 | -4.9 | [-8.6, -1.2] |
| portal_origins | 3 h | persistence | portal0 | 270 | 33 | 65.7 | 41.8 | +23.8 | [+15.7, +32.5] |
| portal_origins | 3 h | recal | portal0 | 270 | 33 | 40.2 | 41.8 | -1.6 | [-5.7, +2.2] |
| portal_origins | 6 h | gbm_met_src | persistence | 270 | 33 | 47.5 | 103.1 | -55.6 | [-64.4, -47.4] |
| portal_origins | 6 h | gbm_met_src | portal0 | 270 | 33 | 47.5 | 54.7 | -7.2 | [-16.7, +2.0] |
| portal_origins | 6 h | gbm_met_src | recal | 270 | 33 | 47.5 | 48.4 | -1.0 | [-9.6, +6.9] |
| portal_origins | 6 h | persistence | portal0 | 270 | 33 | 103.1 | 54.7 | +48.4 | [+34.8, +61.7] |
| portal_origins | 6 h | recal | portal0 | 270 | 33 | 48.4 | 54.7 | -6.3 | [-9.4, -2.9] |

Onsets of AQI 301+ (origin below 301, target 301 or more):

| rows | lead | forecast | onsets | caught | 301+ calls | false calls |
|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | 39 | 14 | 18 | 4 |
| all_origins | 1 h | persistence | 39 | 0 | 0 | 0 |
| portal_origins | 1 h | gbm_met_src | 18 | 11 | 13 | 2 |
| portal_origins | 1 h | persistence | 18 | 0 | 0 | 0 |
| portal_origins | 1 h | portal0 | 18 | 9 | 14 | 5 |
| portal_origins | 1 h | recal | 18 | 4 | 5 | 1 |
| all_origins | 3 h | gbm_met_src | 104 | 51 | 57 | 6 |
| all_origins | 3 h | persistence | 104 | 0 | 0 | 0 |
| portal_origins | 3 h | gbm_met_src | 46 | 26 | 30 | 4 |
| portal_origins | 3 h | persistence | 46 | 0 | 0 | 0 |
| portal_origins | 3 h | portal0 | 46 | 31 | 38 | 7 |
| portal_origins | 3 h | recal | 46 | 25 | 31 | 6 |
| all_origins | 6 h | gbm_met_src | 179 | 110 | 123 | 13 |
| all_origins | 6 h | persistence | 179 | 0 | 0 | 0 |
| portal_origins | 6 h | gbm_met_src | 83 | 52 | 60 | 8 |
| portal_origins | 6 h | persistence | 83 | 0 | 0 | 0 |
| portal_origins | 6 h | portal0 | 83 | 52 | 56 | 4 |
| portal_origins | 6 h | recal | 83 | 59 | 70 | 11 |
| all_origins | 24 h | gbm_met_src | 97 | 30 | 40 | 10 |
| all_origins | 24 h | persistence | 97 | 0 | 0 | 0 |

80% range, share of outcomes inside:

| lead | hours | n | days | inside | 95% CI |
|---|---|---|---|---|---|
| 1 h | all | 814 | 34 | 83% | [80, 86] |
| 1 h | steady (change <=20) | 465 | 34 | 98% | [96, 99] |
| 1 h | fast (change >50) | 96 | 33 | 23% | [14, 34] |
| 1 h | fast rise | 54 | 31 | 19% | [7, 31] |
| 1 h | fast fall | 42 | 23 | 29% | [14, 44] |
| 3 h | all | 814 | 34 | 81% | [76, 85] |
| 3 h | steady (change <=20) | 227 | 34 | 99% | [98, 100] |
| 3 h | fast (change >50) | 360 | 34 | 62% | [52, 70] |
| 3 h | fast rise | 192 | 34 | 64% | [50, 75] |
| 3 h | fast fall | 168 | 33 | 60% | [48, 71] |
| 6 h | all | 814 | 34 | 82% | [77, 87] |
| 6 h | steady (change <=20) | 134 | 34 | 99% | [98, 100] |
| 6 h | fast (change >50) | 521 | 34 | 73% | [66, 80] |
| 6 h | fast rise | 274 | 34 | 78% | [69, 85] |
| 6 h | fast fall | 247 | 34 | 68% | [59, 78] |
| 24 h | all | 814 | 34 | 83% | [76, 89] |
| 24 h | steady (change <=20) | 197 | 34 | 100% | [100, 100] |
| 24 h | fast (change >50) | 380 | 34 | 63% | [51, 76] |
| 24 h | fast rise | 221 | 31 | 61% | [46, 77] |
| 24 h | fast fall | 159 | 19 | 67% | [49, 84] |

## all

| rows | lead | A | B | n | days | MAE A | MAE B | A minus B | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | persistence | 1336 | 56 | 17.3 | 22.5 | -5.2 | [-6.1, -4.3] |
| all_origins | 3 h | gbm_met_src | persistence | 1334 | 56 | 35.5 | 53.2 | -17.7 | [-20.5, -14.6] |
| all_origins | 6 h | gbm_met_src | persistence | 1331 | 56 | 46.1 | 83.2 | -37.0 | [-43.4, -30.4] |
| all_origins | 24 h | gbm_met_src | persistence | 1313 | 55 | 56.3 | 60.7 | -4.4 | [-9.5, +0.3] |
| portal_origins | 1 h | gbm_met_src | persistence | 437 | 54 | 17.5 | 24.0 | -6.5 | [-8.2, -4.8] |
| portal_origins | 1 h | gbm_met_src | portal0 | 437 | 54 | 17.5 | 29.5 | -12.0 | [-15.2, -9.1] |
| portal_origins | 1 h | gbm_met_src | recal | 437 | 54 | 17.5 | 22.5 | -4.9 | [-6.3, -3.5] |
| portal_origins | 1 h | persistence | portal0 | 437 | 54 | 24.0 | 29.5 | -5.5 | [-9.1, -2.1] |
| portal_origins | 1 h | recal | portal0 | 437 | 54 | 22.5 | 29.5 | -7.1 | [-9.9, -4.3] |
| portal_origins | 3 h | gbm_met_src | persistence | 437 | 54 | 35.1 | 58.9 | -23.8 | [-28.1, -19.6] |
| portal_origins | 3 h | gbm_met_src | portal0 | 437 | 54 | 35.1 | 40.5 | -5.5 | [-9.6, -1.4] |
| portal_origins | 3 h | gbm_met_src | recal | 437 | 54 | 35.1 | 39.5 | -4.4 | [-6.8, -2.0] |
| portal_origins | 3 h | persistence | portal0 | 437 | 54 | 58.9 | 40.5 | +18.3 | [+11.6, +25.1] |
| portal_origins | 3 h | recal | portal0 | 437 | 54 | 39.5 | 40.5 | -1.0 | [-3.7, +1.5] |
| portal_origins | 6 h | gbm_met_src | persistence | 435 | 54 | 49.1 | 90.3 | -41.2 | [-50.5, -31.8] |
| portal_origins | 6 h | gbm_met_src | portal0 | 435 | 54 | 49.1 | 52.2 | -3.1 | [-10.0, +3.5] |
| portal_origins | 6 h | gbm_met_src | recal | 435 | 54 | 49.1 | 48.7 | +0.4 | [-5.8, +6.4] |
| portal_origins | 6 h | persistence | portal0 | 435 | 54 | 90.3 | 52.2 | +38.1 | [+27.0, +48.5] |
| portal_origins | 6 h | recal | portal0 | 435 | 54 | 48.7 | 52.2 | -3.5 | [-6.5, -0.1] |

Onsets of AQI 301+ (origin below 301, target 301 or more):

| rows | lead | forecast | onsets | caught | 301+ calls | false calls |
|---|---|---|---|---|---|---|
| all_origins | 1 h | gbm_met_src | 58 | 17 | 25 | 8 |
| all_origins | 1 h | persistence | 58 | 0 | 0 | 0 |
| portal_origins | 1 h | gbm_met_src | 27 | 13 | 18 | 5 |
| portal_origins | 1 h | persistence | 27 | 0 | 0 | 0 |
| portal_origins | 1 h | portal0 | 27 | 12 | 24 | 12 |
| portal_origins | 1 h | recal | 27 | 6 | 8 | 2 |
| all_origins | 3 h | gbm_met_src | 153 | 65 | 82 | 17 |
| all_origins | 3 h | persistence | 153 | 0 | 0 | 0 |
| portal_origins | 3 h | gbm_met_src | 62 | 31 | 41 | 10 |
| portal_origins | 3 h | persistence | 62 | 0 | 0 | 0 |
| portal_origins | 3 h | portal0 | 62 | 41 | 55 | 14 |
| portal_origins | 3 h | recal | 62 | 35 | 47 | 12 |
| all_origins | 6 h | gbm_met_src | 252 | 145 | 184 | 39 |
| all_origins | 6 h | persistence | 252 | 0 | 0 | 0 |
| portal_origins | 6 h | gbm_met_src | 108 | 56 | 77 | 21 |
| portal_origins | 6 h | persistence | 108 | 0 | 0 | 0 |
| portal_origins | 6 h | portal0 | 108 | 59 | 69 | 10 |
| portal_origins | 6 h | recal | 108 | 70 | 97 | 27 |
| all_origins | 24 h | gbm_met_src | 162 | 44 | 76 | 32 |
| all_origins | 24 h | persistence | 162 | 0 | 0 | 0 |

80% range, share of outcomes inside:

| lead | hours | n | days | inside | 95% CI |
|---|---|---|---|---|---|
| 1 h | all | 1336 | 56 | 80% | [77, 83] |
| 1 h | steady (change <=20) | 794 | 56 | 96% | [94, 97] |
| 1 h | fast (change >50) | 123 | 45 | 21% | [13, 30] |
| 1 h | fast rise | 67 | 41 | 19% | [10, 31] |
| 1 h | fast fall | 56 | 30 | 23% | [12, 36] |
| 3 h | all | 1334 | 56 | 79% | [76, 82] |
| 3 h | steady (change <=20) | 409 | 56 | 99% | [98, 100] |
| 3 h | fast (change >50) | 531 | 54 | 54% | [47, 62] |
| 3 h | fast rise | 278 | 53 | 60% | [50, 69] |
| 3 h | fast fall | 253 | 51 | 48% | [38, 58] |
| 6 h | all | 1331 | 56 | 79% | [75, 83] |
| 6 h | steady (change <=20) | 257 | 55 | 98% | [95, 100] |
| 6 h | fast (change >50) | 782 | 55 | 67% | [61, 73] |
| 6 h | fast rise | 399 | 54 | 74% | [66, 80] |
| 6 h | fast fall | 383 | 55 | 60% | [52, 68] |
| 24 h | all | 1313 | 55 | 82% | [77, 87] |
| 24 h | steady (change <=20) | 306 | 54 | 100% | [100, 100] |
| 24 h | fast (change >50) | 637 | 55 | 64% | [56, 73] |
| 24 h | fast rise | 333 | 48 | 62% | [50, 74] |
| 24 h | fast fall | 304 | 36 | 66% | [54, 78] |

