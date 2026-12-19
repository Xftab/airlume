# Forecast with weather inputs: robustness checks (18 Dec 2026)

Exploratory, run after the pre-registered scoring on the same rows (`scripts/forecast_met_robustness_2026_12_18.py`).
Not part of the pre-registered protocol. Negative differences favour `gbm_met_src`. 1 hours at the portal's 500 cap were blanked, as in the primary run. Series cut at 17 Dec 20:00 UTC, the end of the pre-registered run; the hold-out mean differences match it within rounding unless the portal has revised a published hour since (file 38).

## Diebold-Mariano tests (absolute error, Harvey-Leybourne-Newbold correction)

Two versions: hourly differences with a Newey-West variance of lag (lead - 1), and daily means of the differences (lag 0).
The 24 comparisons per period are not corrected for multiplicity; read p-values near 0.05 as weak.

| period | lead | against | n | mean difference | DM (hourly, NW lag h-1) | p | DM (daily means) | p |
|---|---|---|---|---|---|---|---|---|
| holdout | 1 h | gbm | 361 | 0.23 | 0.772 | 0.4404 | 0.203 | 0.842 |
| holdout | 1 h | persistence | 361 | -2.669 | -4.53 | 0.0 | -3.007 | 0.0088 |
| holdout | 1 h | yesterday | 361 | -42.428 | -16.97 | 0.0 | -6.944 | 0.0 |
| holdout | 1 h | diurnal_blend | 361 | -3.662 | -4.875 | 0.0 | -3.14 | 0.0067 |
| holdout | 1 h | portal0 | 102 | -10.002 | -4.804 | 0.0 | -3.918 | 0.0015 |
| holdout | 3 h | gbm | 359 | -0.47 | -0.256 | 0.7978 | -0.173 | 0.8653 |
| holdout | 3 h | persistence | 359 | -7.534 | -4.018 | 0.0001 | -3.486 | 0.0036 |
| holdout | 3 h | yesterday | 359 | -24.462 | -5.902 | 0.0 | -3.958 | 0.0014 |
| holdout | 3 h | diurnal_blend | 359 | -7.85 | -2.695 | 0.0074 | -1.741 | 0.1035 |
| holdout | 3 h | portal0 | 100 | -3.235 | -0.978 | 0.3304 | -0.879 | 0.3956 |
| holdout | 6 h | gbm | 356 | -4.806 | -1.986 | 0.0478 | -1.606 | 0.1305 |
| holdout | 6 h | persistence | 356 | -16.258 | -3.287 | 0.0011 | -2.515 | 0.0247 |
| holdout | 6 h | yesterday | 356 | -13.154 | -2.835 | 0.0049 | -2.401 | 0.0308 |
| holdout | 6 h | diurnal_blend | 356 | -15.904 | -3.59 | 0.0004 | -2.314 | 0.0364 |
| holdout | 6 h | portal0 | 97 | 5.823 | 0.946 | 0.3466 | 1.202 | 0.2507 |
| holdout | 12 h | gbm | 350 | -5.24 | -1.394 | 0.1642 | -1.578 | 0.1368 |
| holdout | 12 h | persistence | 350 | -14.366 | -1.831 | 0.0679 | -1.651 | 0.121 |
| holdout | 12 h | yesterday | 350 | -3.989 | -0.856 | 0.3924 | -0.959 | 0.3539 |
| holdout | 12 h | diurnal_blend | 350 | -19.644 | -3.046 | 0.0025 | -2.337 | 0.0348 |
| holdout | 24 h | gbm | 338 | -6.923 | -2.14 | 0.0331 | -2.317 | 0.0362 |
| holdout | 24 h | persistence | 338 | -8.531 | -2.103 | 0.0362 | -2.44 | 0.0286 |
| holdout | 24 h | yesterday | 338 | -8.531 | -2.103 | 0.0362 | -2.44 | 0.0286 |
| holdout | 24 h | diurnal_blend | 338 | 1.02 | 0.441 | 0.6593 | -0.308 | 0.7629 |
| all | 1 h | gbm | 1174 | -0.193 | -1.291 | 0.1969 | -1.116 | 0.2699 |
| all | 1 h | persistence | 1174 | -5.372 | -14.003 | 0.0 | -11.297 | 0.0 |
| all | 1 h | yesterday | 1174 | -44.312 | -29.324 | 0.0 | -10.768 | 0.0 |
| all | 1 h | diurnal_blend | 1174 | -3.504 | -9.373 | 0.0 | -7.502 | 0.0 |
| all | 1 h | portal0 | 370 | -11.724 | -8.975 | 0.0 | -5.647 | 0.0 |
| all | 3 h | gbm | 1172 | -0.169 | -0.219 | 0.827 | -0.185 | 0.8537 |
| all | 3 h | persistence | 1172 | -18.317 | -11.95 | 0.0 | -11.632 | 0.0 |
| all | 3 h | yesterday | 1172 | -25.726 | -10.466 | 0.0 | -6.457 | 0.0 |
| all | 3 h | diurnal_blend | 1172 | -5.822 | -5.09 | 0.0 | -3.676 | 0.0006 |
| all | 3 h | portal0 | 370 | -5.642 | -2.61 | 0.0094 | -1.817 | 0.0757 |
| all | 6 h | gbm | 1169 | -1.855 | -1.662 | 0.0968 | -1.388 | 0.1717 |
| all | 6 h | persistence | 1169 | -38.719 | -11.93 | 0.0 | -11.084 | 0.0 |
| all | 6 h | yesterday | 1169 | -14.997 | -5.149 | 0.0 | -4.133 | 0.0001 |
| all | 6 h | diurnal_blend | 1169 | -12.014 | -5.881 | 0.0 | -4.535 | 0.0 |
| all | 6 h | portal0 | 367 | -3.772 | -1.017 | 0.3099 | -0.636 | 0.5281 |
| all | 12 h | gbm | 1163 | -5.087 | -2.769 | 0.0057 | -2.826 | 0.0068 |
| all | 12 h | persistence | 1163 | -47.81 | -11.604 | 0.0 | -9.437 | 0.0 |
| all | 12 h | yesterday | 1163 | -6.67 | -2.375 | 0.0177 | -2.269 | 0.0278 |
| all | 12 h | diurnal_blend | 1163 | -15.551 | -5.465 | 0.0 | -4.82 | 0.0 |
| all | 24 h | gbm | 1152 | -5.91 | -3.001 | 0.0028 | -2.904 | 0.0055 |
| all | 24 h | persistence | 1152 | -4.363 | -1.681 | 0.0931 | -1.678 | 0.0998 |
| all | 24 h | yesterday | 1152 | -4.363 | -1.681 | 0.0931 | -1.678 | 0.0998 |
| all | 24 h | diurnal_blend | 1152 | -1.542 | -0.661 | 0.5087 | -0.885 | 0.3808 |

## Holm-adjusted p-values (family = all comparisons of the chosen model in that period)

| period | lead | against | p (hourly) | p Holm-adjusted |
|---|---|---|---|---|
| holdout | 1 h | gbm | 0.4404 | 1.0 |
| holdout | 1 h | persistence | 0.0 | 0.0 |
| holdout | 1 h | yesterday | 0.0 | 0.0 |
| holdout | 1 h | diurnal_blend | 0.0 | 0.0 |
| holdout | 1 h | portal0 | 0.0 | 0.0 |
| holdout | 3 h | gbm | 0.7978 | 1.0 |
| holdout | 3 h | persistence | 0.0001 | 0.0018 |
| holdout | 3 h | yesterday | 0.0 | 0.0 |
| holdout | 3 h | diurnal_blend | 0.0074 | 0.0962 |
| holdout | 3 h | portal0 | 0.3304 | 1.0 |
| holdout | 6 h | gbm | 0.0478 | 0.4302 |
| holdout | 6 h | persistence | 0.0011 | 0.0176 |
| holdout | 6 h | yesterday | 0.0049 | 0.0686 |
| holdout | 6 h | diurnal_blend | 0.0004 | 0.0068 |
| holdout | 6 h | portal0 | 0.3466 | 1.0 |
| holdout | 12 h | gbm | 0.1642 | 1.0 |
| holdout | 12 h | persistence | 0.0679 | 0.5432 |
| holdout | 12 h | yesterday | 0.3924 | 1.0 |
| holdout | 12 h | diurnal_blend | 0.0025 | 0.0375 |
| holdout | 24 h | gbm | 0.0331 | 0.3972 |
| holdout | 24 h | persistence | 0.0362 | 0.3982 |
| holdout | 24 h | yesterday | 0.0362 | 0.3982 |
| holdout | 24 h | diurnal_blend | 0.6593 | 1.0 |
| all | 1 h | gbm | 0.1969 | 0.7876 |
| all | 1 h | persistence | 0.0 | 0.0 |
| all | 1 h | yesterday | 0.0 | 0.0 |
| all | 1 h | diurnal_blend | 0.0 | 0.0 |
| all | 1 h | portal0 | 0.0 | 0.0 |
| all | 3 h | gbm | 0.827 | 1.0 |
| all | 3 h | persistence | 0.0 | 0.0 |
| all | 3 h | yesterday | 0.0 | 0.0 |
| all | 3 h | diurnal_blend | 0.0 | 0.0 |
| all | 3 h | portal0 | 0.0094 | 0.0846 |
| all | 6 h | gbm | 0.0968 | 0.6517 |
| all | 6 h | persistence | 0.0 | 0.0 |
| all | 6 h | yesterday | 0.0 | 0.0 |
| all | 6 h | diurnal_blend | 0.0 | 0.0 |
| all | 6 h | portal0 | 0.3099 | 0.9297 |
| all | 12 h | gbm | 0.0057 | 0.057 |
| all | 12 h | persistence | 0.0 | 0.0 |
| all | 12 h | yesterday | 0.0177 | 0.1416 |
| all | 12 h | diurnal_blend | 0.0 | 0.0 |
| all | 24 h | gbm | 0.0028 | 0.0308 |
| all | 24 h | persistence | 0.0931 | 0.6517 |
| all | 24 h | yesterday | 0.0931 | 0.6517 |
| all | 24 h | diurnal_blend | 0.5087 | 1.0 |

## Hold-out: models WITHOUT the portal's forecast as an input, against the portal (issue age 0 h)

The chosen model uses the portal's own forecast at 1 to 8 h, so its win over the portal is partly a correction of that forecast. These rows answer whether a model that never sees it also wins.

| lead | model | n | its MAE | portal MAE | mean difference | DM p (hourly) | DM p (daily) |
|---|---|---|---|---|---|---|---|
| 1 h | gbm_met | 102 | 18.07 | 28.01 | -9.938 | 0.0 | 0.0018 |
| 1 h | gbm | 102 | 18.52 | 28.01 | -9.487 | 0.0 | 0.003 |
| 3 h | gbm_met | 100 | 31.67 | 34.17 | -2.501 | 0.5183 | 0.4931 |
| 3 h | gbm | 100 | 37.05 | 34.17 | 2.877 | 0.5131 | 0.9803 |
| 6 h | gbm_met | 97 | 50.44 | 43.05 | 7.386 | 0.248 | 0.1872 |
| 6 h | gbm | 97 | 58.54 | 43.05 | 15.491 | 0.0341 | 0.0363 |

## Week by week (difference in MAE, AQI points)

| fold (first test day) | lead | vs gbm | vs persistence | vs diurnal_blend |
|---|---|---|---|---|
| 2026-10-30 | 1 h | -1.1 | -5.1 | -2.8 |
| 2026-10-30 | 3 h | -3.8 | -18.5 | -7.5 |
| 2026-10-30 | 6 h | -4.6 | -41.4 | -21.5 |
| 2026-10-30 | 12 h | -10.1 | -58.2 | -27.1 |
| 2026-10-30 | 24 h | -4.9 | -3.6 | -5.7 |
| 2026-11-06 | 1 h | 0.2 | -4.9 | -2.9 |
| 2026-11-06 | 3 h | -0.6 | -19.6 | -5.6 |
| 2026-11-06 | 6 h | 1.2 | -44.3 | -14.3 |
| 2026-11-06 | 12 h | 3.4 | -56.3 | -14.9 |
| 2026-11-06 | 24 h | -0.9 | 7.3 | 9.2 |
| 2026-11-13 | 1 h | -0.2 | -6.9 | -6.8 |
| 2026-11-13 | 3 h | 0.0 | -24.1 | -5.1 |
| 2026-11-13 | 6 h | 3.2 | -49.0 | -4.3 |
| 2026-11-13 | 12 h | -3.5 | -74.1 | -8.1 |
| 2026-11-13 | 24 h | -5.1 | -6.8 | -5.4 |
| 2026-11-20 | 1 h | -0.6 | -8.3 | -2.3 |
| 2026-11-20 | 3 h | 2.9 | -29.4 | -4.1 |
| 2026-11-20 | 6 h | 1.0 | -58.0 | -6.2 |
| 2026-11-20 | 12 h | -3.8 | -65.1 | -5.4 |
| 2026-11-20 | 24 h | -0.2 | -10.0 | -3.5 |
| 2026-11-27 | 1 h | -0.7 | -6.1 | -2.8 |
| 2026-11-27 | 3 h | -1.5 | -19.8 | -5.1 |
| 2026-11-27 | 6 h | -7.1 | -38.2 | -7.7 |
| 2026-11-27 | 12 h | -13.6 | -46.0 | -19.0 |
| 2026-11-27 | 24 h | -15.5 | -7.8 | -8.9 |
| 2026-12-04 | 1 h | -0.3 | -2.4 | -5.8 |
| 2026-12-04 | 3 h | -1.9 | -6.9 | -13.6 |
| 2026-12-04 | 6 h | -7.6 | -14.5 | -25.9 |
| 2026-12-04 | 12 h | -6.5 | -14.4 | -27.2 |
| 2026-12-04 | 24 h | -12.1 | -4.4 | 0.7 |
| 2026-12-11 | 1 h | 1.2 | -3.9 | -1.1 |
| 2026-12-11 | 3 h | 3.7 | -9.9 | 0.2 |
| 2026-12-11 | 6 h | 0.9 | -25.3 | -4.2 |
| 2026-12-11 | 12 h | -1.4 | -19.0 | -6.8 |
| 2026-12-11 | 24 h | -2.1 | -5.4 | 3.3 |
