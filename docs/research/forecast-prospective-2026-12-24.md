# Prospective test of the frozen forecast (24 Dec 2026)

Plan: `docs/research/forecast-prospective-preregistration-2026-12-24.md`, written before scoring. Script: `scripts/forecast_prospective_2026_12_24.py`. Model `gbm_met_src`, frozen 18 Dec. Negative differences favour the model. Series 2026-10-08 19:00:00+00:00 to 2026-12-24 06:00:00+00:00 UTC; 1 hours at the 500 cap blanked. Weather check: {'overlap_hours': 1728, 'max_abs_diff': 0.0, 'met_span': ['2026-10-08 00:00:00+00:00', '2026-12-25 23:00:00+00:00']}.

## P_prospective (7 days, 2026-12-18 00:00:00 to 2026-12-24 00:00:00)

| lead | against | n | days | model MAE | other MAE | difference | 95% CI | DM p hourly | Holm p | DM p daily |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 h | gbm | 154 | 7 | 15.7 | 15.5 | +0.2 | [-1.0, +1.2] | 0.7834 | 1.0 | None |
| 1 h | persistence | 154 | 7 | 15.7 | 20.5 | -4.8 | [-6.8, -2.3] | 0.0 | 0.0 | None |
| 1 h | yesterday | 154 | 7 | 15.7 | 60.2 | -44.5 | [-52.7, -35.1] | 0.0 | 0.0 | None |
| 1 h | diurnal_blend | 154 | 7 | 15.7 | 17.2 | -1.5 | [-4.6, +1.4] | 0.1384 | 1.0 | None |
| 1 h | portal0 | 62 | 7 | 17.5 | 29.2 | -11.7 | [-15.2, -7.9] | 0.0 | 0.0 | None |
| 3 h | gbm | 152 | 7 | 32.3 | 30.3 | +2.0 | [-4.1, +7.4] | 0.4583 | 1.0 | None |
| 3 h | persistence | 152 | 7 | 32.3 | 46.9 | -14.6 | [-20.6, -7.0] | 0.0 | 0.0 | None |
| 3 h | yesterday | 152 | 7 | 32.3 | 59.1 | -26.8 | [-34.2, -18.2] | 0.0 | 0.0 | None |
| 3 h | diurnal_blend | 152 | 7 | 32.3 | 33.3 | -1.0 | [-11.0, +8.3] | 0.7738 | 1.0 | None |
| 3 h | portal0 | 60 | 7 | 36.7 | 38.3 | -1.6 | [-8.3, +5.7] | 0.7419 | 1.0 | None |
| 6 h | gbm | 149 | 7 | 43.0 | 41.9 | +1.1 | [-4.3, +7.8] | 0.7383 | 1.0 | None |
| 6 h | persistence | 149 | 7 | 43.0 | 70.4 | -27.4 | [-45.7, -4.5] | 0.0032 | 0.0544 | None |
| 6 h | yesterday | 149 | 7 | 43.0 | 58.6 | -15.6 | [-23.5, -6.4] | 0.0256 | 0.4096 | None |
| 6 h | diurnal_blend | 149 | 7 | 43.0 | 44.8 | -1.8 | [-13.3, +9.2] | 0.6861 | 1.0 | None |
| 6 h | portal0 | 57 | 7 | 50.3 | 48.6 | +1.7 | [-9.2, +13.3] | 0.8051 | 1.0 | None |
| 12 h | gbm | 143 | 6 | 51.0 | 52.6 | -1.6 | [-14.2, +11.6] | 0.8083 | 1.0 | None |
| 12 h | persistence | 143 | 6 | 51.0 | 81.7 | -30.7 | [-53.7, -8.8] | 0.0026 | 0.0468 | None |
| 12 h | yesterday | 143 | 6 | 51.0 | 59.2 | -8.3 | [-21.2, +6.4] | 0.2429 | 1.0 | None |
| 12 h | diurnal_blend | 143 | 6 | 51.0 | 55.7 | -4.7 | [-20.4, +10.8] | 0.5536 | 1.0 | None |
| 24 h | gbm | 131 | 6 | 54.5 | 53.9 | +0.5 | [-6.5, +7.5] | 0.8907 | 1.0 | None |
| 24 h | persistence | 131 | 6 | 54.5 | 58.0 | -3.5 | [-8.2, +2.0] | 0.3346 | 1.0 | None |
| 24 h | yesterday | 131 | 6 | 54.5 | 58.0 | -3.5 | [-8.2, +2.0] | 0.3346 | 1.0 | None |
| 24 h | diurnal_blend | 131 | 6 | 54.5 | 51.9 | +2.6 | [-1.9, +7.3] | 0.3059 | 1.0 | None |

- gbm_met (never sees the portal's forecast) vs portal at 1 h: 17.0 against 29.2, difference -12.2 [-15.3, -8.6], daily DM p None
- gbm_met (never sees the portal's forecast) vs portal at 3 h: 35.2 against 38.3, difference -3.1 [-7.2, +1.4], daily DM p None
- gbm_met (never sees the portal's forecast) vs portal at 6 h: 50.5 against 48.6, difference +1.9 [-6.6, +11.6], daily DM p None

## H_pooled_holdout (22 days, 2026-12-03 00:00:00 to 2026-12-24 00:00:00)

| lead | against | n | days | model MAE | other MAE | difference | 95% CI | DM p hourly | Holm p | DM p daily |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 h | gbm | 515 | 22 | 16.3 | 16.1 | +0.2 | [-0.5, +0.8] | 0.4388 | 1.0 | 0.5567 |
| 1 h | persistence | 515 | 22 | 16.3 | 19.7 | -3.3 | [-4.7, -1.8] | 0.0 | 0.0 | 0.0003 |
| 1 h | yesterday | 515 | 22 | 16.3 | 59.4 | -43.1 | [-52.6, -34.6] | 0.0 | 0.0 | 0.0 |
| 1 h | diurnal_blend | 515 | 22 | 16.3 | 19.4 | -3.0 | [-5.0, -1.2] | 0.0 | 0.0 | 0.0057 |
| 1 h | portal0 | 164 | 21 | 17.8 | 28.5 | -10.6 | [-14.1, -7.4] | 0.0 | 0.0 | 0.0001 |
| 3 h | gbm | 513 | 22 | 34.1 | 33.9 | +0.2 | [-3.8, +3.9] | 0.8874 | 1.0 | 0.9279 |
| 3 h | persistence | 513 | 22 | 34.1 | 43.8 | -9.6 | [-13.3, -5.6] | 0.0 | 0.0 | 0.0001 |
| 3 h | yesterday | 513 | 22 | 34.1 | 59.6 | -25.5 | [-34.7, -17.0] | 0.0 | 0.0 | 0.0 |
| 3 h | diurnal_blend | 513 | 22 | 34.1 | 39.9 | -5.8 | [-13.0, +0.5] | 0.0112 | 0.1344 | 0.1163 |
| 3 h | portal0 | 162 | 21 | 33.1 | 36.0 | -2.9 | [-6.8, +1.9] | 0.2906 | 1.0 | 0.299 |
| 6 h | gbm | 510 | 22 | 45.2 | 48.5 | -3.3 | [-8.0, +1.0] | 0.0913 | 0.7304 | 0.1686 |
| 6 h | persistence | 510 | 22 | 45.2 | 64.8 | -19.5 | [-29.6, -8.0] | 0.0 | 0.0 | 0.0024 |
| 6 h | yesterday | 510 | 22 | 45.2 | 59.8 | -14.6 | [-22.8, -6.5] | 0.0002 | 0.0032 | 0.0099 |
| 6 h | diurnal_blend | 510 | 22 | 45.2 | 57.0 | -11.7 | [-22.4, -2.4] | 0.0006 | 0.009 | 0.0445 |
| 6 h | portal0 | 159 | 21 | 48.5 | 45.3 | +3.2 | [-4.4, +11.5] | 0.4816 | 1.0 | 0.1915 |
| 12 h | gbm | 504 | 21 | 54.3 | 58.3 | -4.1 | [-10.2, +2.2] | 0.1956 | 1.0 | 0.2159 |
| 12 h | persistence | 504 | 21 | 54.3 | 73.6 | -19.3 | [-33.1, -4.9] | 0.0017 | 0.0238 | 0.0173 |
| 12 h | yesterday | 504 | 21 | 54.3 | 60.3 | -6.0 | [-14.2, +1.7] | 0.1159 | 0.8113 | 0.1595 |
| 12 h | diurnal_blend | 504 | 21 | 54.3 | 69.4 | -15.2 | [-28.6, -3.9] | 0.0026 | 0.0338 | 0.0277 |
| 24 h | gbm | 492 | 21 | 52.7 | 58.0 | -5.3 | [-10.4, -0.6] | 0.0441 | 0.3969 | 0.0516 |
| 24 h | persistence | 492 | 21 | 52.7 | 59.9 | -7.2 | [-13.7, -2.8] | 0.0131 | 0.1441 | 0.0227 |
| 24 h | yesterday | 492 | 21 | 52.7 | 59.9 | -7.2 | [-13.7, -2.8] | 0.0131 | 0.1441 | 0.0227 |
| 24 h | diurnal_blend | 492 | 21 | 52.7 | 51.4 | +1.4 | [-1.5, +4.4] | 0.4216 | 1.0 | 0.3451 |

- gbm_met (never sees the portal's forecast) vs portal at 1 h: 17.7 against 28.5, difference -10.8 [-14.4, -7.5], daily DM p 0.0001
- gbm_met (never sees the portal's forecast) vs portal at 3 h: 33.1 against 36.0, difference -3.0 [-7.1, +1.7], daily DM p 0.2598
- gbm_met (never sees the portal's forecast) vs portal at 6 h: 49.6 against 45.3, difference +4.3 [-3.1, +12.2], daily DM p 0.1238

## 80% range

| set | lead | n | days | inside | 95% CI | mean width |
|---|---|---|---|---|---|---|
| P_prospective | 1 h | 154 | 7 | 84.4% | [75.3, 92.2] | 56 |
| P_prospective | 3 h | 152 | 7 | 85.5% | [75.0, 93.4] | 136 |
| P_prospective | 6 h | 149 | 7 | 84.6% | [72.3, 94.0] | 155 |
| P_prospective | 12 h | 143 | 6 | 86.0% | [70.2, 97.2] | 195 |
| P_prospective | 24 h | 131 | 6 | 84.0% | [70.8, 93.2] | 160 |
| H_pooled_holdout | 1 h | 515 | 22 | 75.7% | [68.7, 82.2] | 52 |
| H_pooled_holdout | 3 h | 513 | 22 | 76.8% | [71.3, 82.0] | 113 |
| H_pooled_holdout | 6 h | 510 | 22 | 74.7% | [67.6, 82.0] | 137 |
| H_pooled_holdout | 12 h | 504 | 21 | 72.8% | [63.3, 82.5] | 168 |
| H_pooled_holdout | 24 h | 492 | 21 | 82.3% | [75.0, 88.8] | 173 |
