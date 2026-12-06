# Calibration after the whole-number snap (6 Dec 2026)

Issue #23. After the whole-number range round (`delay_forecast@3`, `campaign_total@2`, `change@4`), the corrected forecast lost the bias fit it had in November, and raw and corrected ranges no longer followed one rule. This note finds the cause, fixes it, and measures the fix on GA360 and Criteo together. Every number comes from a real run. The "before" columns are the 6 Dec rerun (`2026-12-ga360-rerun.md`) and a Criteo replay on main at `dbff4c5`. The "after" columns are the same scripts on this branch (`delay_forecast@4`, `campaign_total@3`, `change@5`).

## Answer

| Question | Answer |
|---|---|
| Is the bias fit back? | **Yes on GA360.** The 7-day age-0 bias factor is 0.930 (0.999 before, November 0.91 to 0.94). Corrected bias at age 0 is -2.8% (+4.0% before, November -0.4% to -2.8%). |
| Does the corrected point beat the raw point? | On GA360, yes at every age. On Criteo it ties: corrected error is within 0.2 points of raw at every age. |
| Do raw and corrected ranges follow one rule? | Yes. Both are whole-number ranges. Calibration fits the bias on the real outcome and the width on the whole-number edge of the outcome toward the corrected point. |
| Is every stratum inside 75% to 85%? | **No.** GA360 in-band strata rose from 4 to 15 of 75. Criteo delay strata from 0 to 3 of 14. Most of the rest is the lattice limit below. |
| What got worse? | The corrected total now under-forecasts. GA360 total conversions: sum ratio 0.997 to 0.960, weighted error 6.2% to 6.9%. Criteo 7-day sum ratio 1.001..1.008 to 0.974..0.998. |

## Why the bias went missing

`calibrate()` fitted both the bias and the width against `_cell_edge(actual, point)`, the edge of the actual's whole-number cell nearest the forecast. On counts of 2 to 5 that edge sits next to the forecast, so the measured error shrinks and the bias fit sees almost none.

Isolation on 91,679 real GA360 forecasts, changing only what the fit measures:

| Fit measures | Age-0 bias factor | Age-0 width factor |
|---|---|---|
| Cell edge (shipped in `@3`) | 0.999 | 0.26 |
| Real actual | 0.930 | 0.785 |

November's fit used the real actual and gave a bias of 0.91 to 0.94 and a width of 0.72 to 0.93 (the November note). An offline simulation of the old code reproduced the logged coverage (GA360 94.3%, Criteo 84.8%), so the simulation measures the real engine.

## The rule

- Fit the **bias** on the real actual. The point should be right on average, and the snap is about the range, not the point.
- Fit the **width** on the cell edge taken toward the corrected point (`bias * point`). A range that has already been snapped outward must not be asked to cover an outcome its cell would cover anyway.

The change is in `calibrate()` in `src/adperf/engine/_calibration.py`. `tests/test_calibration.py` holds a test that failed before the change and passes after. The three analysis versions that consume calibration moved.

## GA360 before and after

Replay of 366 days, 95,571 forecasts, same script as the rerun. Strata with at least 200 scored forecasts, corrected coverage against the 75% to 85% band.

| Strata | Below | In band | Above |
|---|---|---|---|
| 7-day, seen so far (7), before | 0 | 1 | 6 |
| 7-day, seen so far (7), after | 0 | 2 | 5 |
| 30-day, seen so far (30), before | 0 | 3 | 27 |
| 30-day, seen so far (30), after | 1 | 12 | 17 |
| Nothing seen (7 and 30), before and after | 0 | 0 | 37 |
| All delay and total strata (75), before | 0 | 4 | 71 |
| All delay and total strata (75), after | 1 | 15 | 59 |

The one stratum below the band is the 30-day age 0 stratum (73.6%). The nothing-seen strata do not move: they cover 99.4% to 99.8% because almost every outcome is zero or one.

7-day forecasts by age of the cell:

| Age | Coverage before to after | Weighted error before to after | Sum ratio before to after | "Seen so far" error |
|---|---|---|---|---|
| 0 | 83.9 to 78.5 | 17.3 to 16.3 | 1.040 to 0.972 | 23.2 |
| 1 | 86.6 to 83.6 | 13.6 to 12.6 | 1.033 to 0.977 | 15.0 |
| 2 | 88.0 to 87.4 | 11.9 to 10.7 | 1.030 to 0.982 | 11.5 |
| 3 | 91.1 to 90.3 | 10.4 to 9.3 | 1.024 to 0.985 | 8.9 |
| 4 | 95.4 to 93.0 | 8.7 to 7.7 | 1.020 to 0.989 | 6.7 |
| 5 | 97.5 to 96.1 | 6.6 to 5.7 | 1.013 to 0.992 | 4.3 |
| 6 | 98.7 to 98.6 | 4.0 to 3.4 | 1.005 to 0.996 | 2.2 |

The corrected error now beats "seen so far" at ages 0 to 2 (before: ages 0 and 1). It still loses at ages 3 to 6. That gap is not closed by this change.

30-day forecasts:

| Age | Coverage before to after | Weighted error before to after | Sum ratio before to after | "Seen so far" error |
|---|---|---|---|---|
| 0 | 84.4 to 73.6 | 23.1 to 22.6 | 1.047 to 0.967 | 36.4 |
| 1 | 84.0 to 75.8 | 20.4 to 19.8 | 1.044 to 0.969 | 29.9 |
| 2 | 84.2 to 77.5 | 19.4 to 18.7 | 1.044 to 0.971 | 27.1 |
| 3 to 6 | 86.8 to 81.6 | 17.3 to 16.3 | 1.042 to 0.974 | 22.3 |
| 7 to 13 | 88.4 to 84.9 | 13.2 to 12.3 | 1.035 to 0.983 | 14.6 |
| 14 to 29 | 94.7 to 93.8 | 6.2 to 5.5 | 1.013 to 0.994 | 4.9 |

Nothing seen: 7-day weighted error 215.7 to 207.5 and 30-day 229.4 to 217.4. These cells are mostly zero, so the percentage is huge before and after. The sum ratio fell from 1.515 to 1.397 and 1.778 to 1.612, still above 1.

Calibration factors on the last day (bias, then width):

| Stratum | Before | After |
|---|---|---|
| 7-day age 0 | 0.999, 0.227 | 0.930, 0.088 |
| 7-day age 3 | 1.008, 0.170 | 0.972, 0.050 |
| 7-day age 6 | 1.002, 0.120 | 0.993, 0.050 |
| 30-day age 0 | 0.949, 0.354 | 0.866, 0.272 |
| 30-day age 14 | 1.007, 0.190 | 0.969, 0.050 |
| Total conversions | 1.013, 0.466 | 0.990, 0.253 |

The width reaches its floor of 0.05 in most settled strata. The bias moves to the November values at the strata where November is known. Raw bias is unchanged, so calibration is again removing the raw forecast's over-forecast.

Campaign totals (7-day conversions, 2,436 forecasts): corrected coverage 87.2% to 83.7% (now in band), weighted error 6.2% to 6.9%, sum ratio 0.997 to 0.960. The "seen so far" error is 13.9%. Segment ranking is unchanged.

### Real numbers against the offline ones

The offline isolation predicted the age-0 bias factor 0.930. The real replay gives 0.930. The offline simulation did not record corrected coverage by stratum, so the coverage columns above have no offline counterpart to compare with. Nothing in the real run contradicts the offline result.

## Change detection on GA360

Next-window ranges, day model, 2,364 scored forecasts. Same query as the rerun.

| Group | Corrected before | Corrected after |
|---|---|---|
| All | 79.9 | 79.6 |
| Expected 1 to 5 (1,041) | 84.7 | 84.0 |
| Expected 5 to 25 (377) | 72.4 | **74.5** |
| Expected 25 and up (946) | 77.5 | 76.7 |
| Shift (188) | 78.2 | 79.3 |
| Steady (1,861) | 80.6 | 79.9 |
| Too early (315) | 76.5 | 77.8 |

The median corrected range is 11 conversions wide (12 before). The 5-to-25 band is still below 75% by 0.5 points, 281 of 377 covered where 283 would reach 75%. No change in this round touches why that band is narrow.

Christmas week (forecasts made in the week of 19 December, 47): corrected coverage 42.6% to 48.9%, corrected ratio 2.87 to 2.66 (raw 2.95, unchanged). Holiday-window forecasts (372) cover 68.5% corrected (68.0% before), against 81.6% elsewhere (82.1%). The holiday cliff is not a calibration problem and this change does not fix it. The week of 28 November got worse (coverage 79.2% to 68.8%, ratio 0.68 to 0.59): the corrected forecast now sits lower in a week where sales rose into Black Friday.

## Criteo before and after

Replay with `scripts/replay_criteo.py` defaults. Seven delay strata have at least 200 forecasts per horizon.

| | Before | After |
|---|---|---|
| 7-day strata in band (of 14) | 0 | 3 |
| Corrected coverage, ages 0 to 6 | 86.0 to 95.5 | 82.4 to 89.8 |
| Corrected weighted error, age 0 to 6 | 13.0 to 3.1 | 13.1 to 2.8 |
| Corrected sum ratio, ages 0 to 6 | 1.001 to 1.008 | 0.974 to 0.998 |
| Total conversions coverage, error | 86.1, 5.8 | 86.1, 5.8 |
| Total conversions, short history | 80.8, 6.1 | 79.8, 6.3 |
| Total cost per conversion coverage, short history 80.1 | 85.8 | 85.8 |

The corrected error beats "seen so far" at every age before and after. Raw error is the same in both runs. The sum ratio of the raw forecast is 0.994 to 1.000.

## Why some strata stay above 85%

A whole-number range cannot be narrower than its lattice. A forecast whose range is one whole number wide covers every outcome that lands on it, and for small counts that is most outcomes. To measure this, the width factor was forced to zero and each stratum scored again:

- GA360 30-day: 44 of 60 strata still above 85%.
- GA360 7-day: 11 of 14.
- Criteo 7-day: 6 of 14.

These strata cannot be brought into the band by any calibration of width. After the fix, GA360 30-day has 47 of 60 above (17 seen plus 30 nothing-seen), 3 more than the floor. GA360 7-day has 12 of 14, 1 more than the floor. Criteo has 11 of 14, 5 more than the floor. The excess is small on GA360 and not explained on Criteo, where it may come from the 0.05 minimum width. This note does not isolate it.

The pass rule for strata with a high lattice floor should compare coverage to the floor, not to 85%. That is a decision for the scorecard, not for calibration.

## The sum-ratio regression

The fix moves the corrected sum ratio below 1 on both datasets. GA360 7-day: 1.005 to 1.040 before, 0.972 to 0.996 after. Criteo: 1.001 to 1.008 before, 0.974 to 0.998 after. GA360 totals: 0.960.

The bias is the mean of the log ratio of outcome to forecast. That estimator weights every forecast equally, so small cells decide it, and the sum ratio is dominated by large cells. The likely cause (inferred, not isolated) is that small cells pull the log mean below the sum-weighted ratio, so large cells end up slightly low. November's calibration used the same estimator and had the same sign (corrected bias -0.4% to -2.8%).

A ratio-of-sums bias (total outcome over total forecast per stratum) was tried offline. On Criteo it gives a sum ratio of 0.99. On GA360 it is worse on error and coverage than the shipped rule. The shipped rule stays, because it restores the November estimator and wins on GA360. This is the open item. The total's weighted error rise (6.2% to 6.9%) is the visible cost.

## What was not measured

- Conjura and GA4 were not rerun. The versions bump, so their next replay starts calibration over.
- The 5-to-25 change band is within 0.5 points of the line. One more replay will not tell that from noise.

## Reproduce

1. `python scripts/replay_ga360.py --source source.duckdb --scratch replay.duckdb --out replay.json`
2. `python scripts/changes.py ga360 --source source.duckdb --scratch changes.duckdb --out changes.json`
3. `python scripts/replay_criteo.py` with defaults.
4. Count strata with at least 200 forecasts by corrected coverage against 75% and 85%, read straight from `scorecard` in the JSON.
