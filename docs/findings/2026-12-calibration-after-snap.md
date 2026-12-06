# Calibration after the whole-number snap (6 Dec 2026)

Issue #23. After the whole-number range round (`delay_forecast@3`, `campaign_total@2`, `change@4`), the corrected forecast lost the bias fit it had in November, and raw and corrected ranges no longer followed one rule. This note finds the cause, fixes it, and measures the fix on GA360 and Criteo together. Every number comes from a real run. The "before" columns are the 6 Dec rerun (`2026-12-ga360-rerun.md`) and a Criteo replay on main at `dbff4c5`. The "after" columns are the same scripts on this branch (`delay_forecast@4`, `campaign_total@3`, `change@5`).

## Answer

| Question | Answer |
|---|---|
| Is the bias fit back? | **Yes on GA360.** The 7-day age-0 bias factor is 0.956 (0.999 before, November 0.91 to 0.94). Corrected bias at age 0 is -0.9% (+4.0% before). |
| Does the corrected point beat the raw point? | On GA360 delay forecasts, yes at every age. On Criteo it ties at ages 0 to 3 and 5, loses by 0.1 point at age 4 and wins by 0.1 at age 6. On GA360 campaign totals it ties (6.13% against 6.14%). |
| Do raw and corrected ranges follow one rule? | Yes. Both are whole-number ranges. Calibration fits the bias on the real outcome and the width on the whole-number edge of the outcome toward the corrected point. |
| Is every stratum inside 75% to 85%? | **No.** GA360 strata with at least 200 forecasts: 4 of 75 before, 10 of 75 after. Criteo: 2 of 18 before, 6 of 18 after. Most of the rest is the lattice limit below. |
| What got worse? | Where corrected is worse than raw is listed under "Where corrected is worse than raw". |

## Why the bias went missing

`calibrate()` fitted both the bias and the width against `_cell_edge(actual, point)`, the edge of the actual's whole-number cell nearest the forecast. On counts of 2 to 5 that edge sits next to the forecast, so the measured error shrinks and the bias fit sees almost none.

Isolation on 91,679 real GA360 forecasts, changing only what the fit measures (mean of log ratios, the estimator of `91fec3c`):

| Fit measures | Age-0 bias factor | Age-0 width factor |
|---|---|---|
| Cell edge (shipped in `@3`) | 0.999 | 0.26 |
| Real actual | 0.930 | 0.785 |

November's fit used the real actual and gave a bias of 0.91 to 0.94 and a width of 0.72 to 0.93 (the November note). An offline simulation of the old code reproduced the logged coverage (GA360 94.3%, Criteo 84.8%), so the simulation measures the real engine.

## The rule

- Fit the **bias** on the real actual. The point should be right on average, and the snap is about the range, not the point.
- Fit the **width** on the cell edge taken toward the corrected point (`bias * point`). A range that has already been snapped outward must not be asked to cover an outcome its cell would cover anyway.
- The bias of a count stratum is `exp(w * ln(sum of outcomes / sum of raw points))`, with `w = n / (n + 30)`. It is the total ratio, shrunk toward 1 in log space. A rate keeps a bias of 1.

The change is in `calibrate()` in `src/adperf/engine/_calibration.py`. `tests/test_calibration.py` holds two tests that failed before the change and pass after it: one for the cell edge and one for the estimator. The three analysis versions that consume calibration moved.

## Why the bias is the total ratio

`91fec3c` fitted the bias as the mean of the log ratio of outcome to forecast. That mean counts every forecast once, so cells of 0 to 2 conversions decide it, while a campaign total is a sum that large cells dominate. On skewed counts the mean log ratio sits below the total ratio. On GA360 it made campaign totals worse than raw: 7-day total conversions had a weighted error of 6.9% against 6.1% raw, a sum ratio of 0.960 against 0.983 raw, and corrected below raw in 11 of 12 months. The total ratio removes that.

`tests/test_calibration.py::test_corrected_campaign_totals_are_not_biased_low_on_skewed_small_counts` runs 16 small campaigns, a quarter of them large, and asserts that the fitted bias at ages 2 and 3 is above 1 while the raw forecast runs low. It failed on `da6eb3d` (a fitted bias below 1) and passes with the total ratio.

The offline simulation of this estimator was checked against the real replay before the replay was run. At every 7-day age on GA360 and Criteo the simulated corrected coverage equals the replayed one to the printed digit (GA360 79.9, 83.7, 87.0, 90.3, 92.9, 96.0, 98.7; Criteo 82.1, 84.5, 85.6, 86.7, 87.3, 84.6, 89.4).

## GA360 before and after

Replay of 366 days, 95,571 forecasts, same script as the rerun. Strata with at least 200 scored forecasts, corrected coverage against the 75% to 85% band.

| Strata | Below | In band | Above |
|---|---|---|---|
| 7-day, seen so far (7), before | 0 | 1 | 6 |
| 7-day, seen so far (7), after | 0 | 2 | 5 |
| 30-day, seen so far (30), before | 0 | 3 | 27 |
| 30-day, seen so far (30), after | 1 | 8 | 21 |
| Nothing seen (7 and 30), before and after | 0 | 0 | 37 |
| All delay and total strata (75), before | 0 | 4 | 71 |
| All delay and total strata (75), after | 1 | 10 | 64 |

The one stratum below the band is the 30-day age 0 stratum (73.0%). The nothing-seen strata stay above the band: they cover 99.5% to 99.7% because almost every outcome is zero or one.

7-day forecasts by age of the cell. Sum ratio is the corrected forecast total over the actual total. The raw sum ratio is 1.048 at age 0 and 1.003 at age 6.

| Age | Coverage before to after | Weighted error before to after (raw) | Sum ratio before to after | "Seen so far" error |
|---|---|---|---|---|
| 0 | 83.9 to 79.9 | 17.3 to 16.3 (17.6) | 1.040 to 0.991 | 23.2 |
| 1 | 86.6 to 83.7 | 13.6 to 12.6 (13.7) | 1.033 to 0.987 | 15.0 |
| 2 | 88.0 to 87.0 | 11.9 to 10.8 (11.8) | 1.030 to 0.990 | 11.5 |
| 3 | 91.1 to 90.3 | 10.4 to 9.4 (10.1) | 1.024 to 0.992 | 8.9 |
| 4 | 95.4 to 92.9 | 8.7 to 8.0 (8.4) | 1.020 to 0.998 | 6.7 |
| 5 | 97.5 to 96.0 | 6.6 to 6.0 (6.4) | 1.013 to 0.998 | 4.3 |
| 6 | 98.7 to 98.7 | 4.0 to 3.6 (3.8) | 1.005 to 1.000 | 2.2 |

The corrected error beats "seen so far" at ages 0 to 2 (before: ages 0 and 1). It still loses at ages 3 to 6. That gap is not closed by this change.

30-day forecasts:

| Age | Coverage before to after | Weighted error before to after (raw) | Sum ratio before to after | "Seen so far" error |
|---|---|---|---|---|
| 0 | 84.4 to 73.0 | 23.1 to 22.5 (25.6) | 1.047 to 0.982 | 36.4 |
| 1 | 84.0 to 75.6 | 20.4 to 19.7 (22.4) | 1.044 to 0.978 | 29.9 |
| 2 | 84.2 to 78.6 | 19.4 to 18.6 (21.0) | 1.044 to 0.979 | 27.1 |
| 3 to 6 | 86.8 to 82.0 | 17.3 to 16.3 (18.3) | 1.042 to 0.979 | 22.3 |
| 7 to 13 | 88.4 to 85.2 | 13.2 to 12.3 (13.5) | 1.035 to 0.988 | 14.6 |
| 14 to 29 | 94.7 to 93.7 | 6.2 to 5.6 (6.1) | 1.013 to 0.997 | 4.9 |

Nothing seen: 7-day weighted error 215.7 to 169.5 (raw 214.9) and 30-day 229.4 to 172.1 (raw 229.3). These cells are mostly zero, so the percentage is huge before and after. The sum ratio fell from 1.515 to 0.937 and from 1.778 to 1.017.

Calibration factors on the last day, by stratum. The width is the stamped `widen`, which already includes the size-band factor, so one stratum has one value per size band. The table gives the range over the size bands that had a row.

| Stratum | Before (bias, width) | After (bias, width) |
|---|---|---|
| 7-day age 0 | 0.999, 0.215 to 0.239 | 0.956, 0.050 to 0.170 |
| 7-day age 3 | 1.008, 0.170 to 0.190 | 0.982, 0.050 |
| 7-day age 6 | 1.002, 0.120 to 0.134 | 0.997, 0.050 |
| 30-day age 0 | 0.949, 0.354 to 0.384 | 0.896, 0.050 to 0.302 |
| 30-day age 14 | 1.007, 0.190 to 0.205 | 0.976, 0.050 |
| Total conversions | 1.013, 0.439 to 0.534 | 1.017, 0.050 to 0.457 |

The width reaches its floor of 0.05 in most settled strata. The bias moves to the November values at the strata where November is known. Raw bias is unchanged, so calibration is again removing the raw forecast's over-forecast.

Campaign totals (7-day conversions, 2,436 forecasts): corrected coverage 87.2% to 85.4% (raw 97.4%), weighted error 6.2% to 6.13% (raw 6.14%), sum ratio 0.997 to 0.988 (raw 0.983). The "seen so far" error is 13.9%. By month, corrected error is above raw in 7 of 12 months (Aug 6.3 against 6.1, Sep 5.5 against 5.3, Nov 7.6 against 7.5, Dec 7.1 against 6.7, Jan 7.6 against 7.3, Feb 6.39 against 6.35, Mar 5.21 against 5.18) and below it in the other 5 (Oct 5.7 against 5.8, Apr 5.1 against 5.3, May 4.5 against 4.7, Jun 5.4 against 5.8, Jul 7.2 against 7.7). Corrected sum ratio is below the raw one in 3 months (Sep 0.996 against 1.001, Oct 1.015 against 1.018, Nov 0.979 against 0.986). Segment ranking is unchanged.

The nothing-seen bias is partly not a fit. When every outcome in a stratum is zero, the total ratio is zero, and the code's 1e-9 floor sets the bias instead. In the GA360 replay this happened in 26 nothing-seen strata with at least 20 scored forecasts (3,813 estimates: 3,162 at 30 days, 651 at 7 days). Their bias is below 0.01, down to 1.75e-9, so the corrected point is effectively zero. One conversion in such a stratum moves the bias by about six orders of magnitude. A further 405 estimates at the 30-day age 29 nothing-seen stratum have a bias from 3.0 to 4.6. Part of the nothing-seen gain in the tables above comes from this floor. The coverage of those strata stays at 99.5% to 99.7%.

### Real numbers against the offline ones

The offline isolation with the mean-log estimator predicted an age-0 bias factor of 0.930, and the real replay of `91fec3c` gave 0.930. With the total-ratio estimator the real replay gives 0.956, and the offline simulation of that estimator matched the replayed coverage at every 7-day age on both datasets. Nothing in the real run contradicts the offline result.

## Change detection on GA360

Next-window ranges, day model, 2,364 scored forecasts. Same query as the rerun. The raw coverage is 89.7%.

| Group | Corrected before | Corrected after |
|---|---|---|
| All | 79.9 | 79.2 |
| Expected 1 to 5 (515) | 83.9 | 83.1 |
| Expected 5 to 25 (377) | 72.4 | 72.9 |
| Expected 25 and up (946) | 77.5 | 76.2 |
| Expected under 1 (526) | 85.6 | 85.4 |
| Shift (188) | 78.2 | **73.9** |
| Steady (1,861) | 80.6 | 80.0 |
| Too early (315) | 76.5 | 77.8 |

Corrected is worse than before on the whole set (79.9 to 79.2), on the shift group (78.2 to 73.9, now below the band) and on the 25-and-up band (77.5 to 76.2). The 5-to-25 band is still below 75% by 2.1 points, 275 of 377 covered where 283 would reach 75%. No change in this round touches why that band is narrow. The median corrected range is 11 conversions wide (12 before).

The corrected point's sum ratio against the actual is 0.975 (1.019 before, raw 1.038). The corrected forecast of the next window now sits below the outcome in total, where before it sat above it.

Weekly, forecasts made in each week, corrected coverage and corrected point ratio (raw ratio in brackets):

| Week of | Forecasts | Coverage before to after | Ratio before to after |
|---|---|---|---|
| 21 Nov | 49 | 44.9 to 38.8 | 0.56 to 0.53 (0.58) |
| 28 Nov | 48 | 79.2 to 72.9 | 0.68 to 0.73 (0.78) |
| 5 Dec | 49 | 77.6 to 75.5 | 0.81 to 0.77 (0.82) |
| 12 Dec | 48 | 68.8 to 70.8 | 1.38 to 1.31 (1.35) |
| 19 Dec | 47 | 42.6 to 38.3 | 2.87 to 2.88 (2.95) |
| 26 Dec | 49 | 98.0 to 98.0 | 0.88 to 1.04 (1.03) |

The 21 November week fell from 44.9% to 38.8%. The week of 28 November fell from 79.2% to 72.9% while its ratio moved toward 1 (0.68 to 0.73). Christmas week fell from 42.6% to 38.3%. Holiday-window forecasts (15 November to 7 January, 372) cover 67.7% corrected (68.0% before), against 81.4% elsewhere (82.1%). The holiday cliff is not a calibration problem and this change does not fix it.

## Criteo before and after

Replay with `scripts/replay_criteo.py` defaults. Seven delay strata have at least 200 forecasts per horizon, seen so far and nothing seen.

| | Before | After |
|---|---|---|
| 7-day delay strata in band (of 14) | 0 | 4 (3 seen, 1 nothing seen) |
| All delay and total strata in band (of 18) | 2 | 6 |
| Corrected coverage, ages 0 to 6 | 86.0 to 95.5 | 82.1 to 89.4 |
| Corrected weighted error, age 0 to 6 | 13.0 to 3.1 | 12.9 to 2.8 |
| Corrected sum ratio, ages 0 to 6 | 1.001 to 1.009 | 0.990 to 0.999 |
| Total conversions coverage, error | 86.1, 5.8 | 86.1, 5.8 |
| Total conversions, short history | 80.8, 6.1 | 80.2, 6.2 |
| Total cost per conversion coverage, error | 85.8, 24.2 | 85.8, 24.2 |
| Total cost per conversion, short history | 80.1, 23.3 | 80.8, 23.3 |

The raw error at ages 0 to 6 is 12.9, 11.0, 9.5, 8.1, 6.4, 4.7, 2.9 in both runs. After the change, corrected error equals raw at ages 0, 2, 3 and 5, is 0.1 above at age 4 (6.5 against 6.4), 0.1 below at age 1 and 0.1 below at age 6. Before the change it was above raw at every age from 0 to 6 (13.0 against 12.9, up to 3.1 against 2.9). The raw sum ratio is 0.994 to 1.000. Both runs beat "seen so far" at every age, whose error is 40.5 at age 0 and 3.6 at age 6.

## Where corrected is worse than raw

- Criteo delay forecasts, age 4: error 6.5 against raw 6.4. Age 0 ties at 12.9, so "better at every age" does not hold on Criteo.
- Criteo delay forecasts, nothing seen: weighted error 122.1 against raw 117.7 (before 118.9). The sum ratio is 0.936 against raw 0.853, so corrected is closer to 1.
- Criteo totals with short history: conversions 6.17 against 6.07, cost per conversion 23.34 against 23.31. Corrected sum ratio 0.990 and 0.987 against raw 0.996 and 0.990.
- GA360 campaign totals in 7 of 12 months, by up to 0.4 points (Dec 7.1 against 6.7); Feb and Mar by 0.04 and 0.03 points. Over the year the two tie at 6.13% and 6.14%.
- GA360 change detection: the corrected range covers 79.2% (79.9% before) and the shift group 73.9% (78.2%).
- Every set above: corrected coverage is below the raw coverage, because the corrected range is narrower. That is the aim at an 80% level, and the raw ranges cover 89% to 99%.

## Why some strata stay above 85%

A whole-number range cannot be narrower than its lattice. A forecast whose range is one whole number wide covers every outcome that lands on it, and for small counts that is most outcomes. To measure this, the width factor was forced to zero and each stratum scored again:

- GA360 30-day: 44 of 60 strata still above 85%.
- GA360 7-day: 11 of 14.
- Criteo 7-day: 6 of 14.

These strata cannot be brought into the band by any calibration of width. After the fix, GA360 30-day has 51 of 60 above (21 seen plus 30 nothing-seen), 7 more than the floor. GA360 7-day has 12 of 14, 1 more than the floor. Criteo has 10 of 14, 4 more than the floor. The excess is small on GA360 7-day and not explained elsewhere, where part of it may come from the 0.05 minimum width. This note does not isolate it.

The pass rule for strata with a high lattice floor should compare coverage to the floor, not to 85%. That is a decision for the scorecard, not for calibration.

## The size factor pools across ages

`calibrate()` fits a range multiplier per (analysis, size band) from the residuals of every stratum of that analysis, so all ages of an analysis share one factor per band. Under the new width fit, settled strata sit at the 0.05 floor, so the pooled factor is near 0.05 for the bands under 5 conversions and near 1.8 to 2.0 for 25 and up. That costs age 0, where widths are large, some coverage.

A variant that fits the factor within each (analysis, stratum, size band) was run offline on the same scored forecasts, together with a variant with no size factor. Both use the total-ratio bias. The offline run reproduces the replay at every age on both datasets for the shipped rule.

| | Shipped (pooled) | Per stratum | No size factor |
|---|---|---|---|
| GA360 7-day age 0 coverage | 79.9 | 85.5 | 85.6 |
| GA360 30-day age 0 coverage | 73.0 | 85.9 | 88.0 |
| GA360 7-day strata in band (of 14) | 2 | 0 | 0 |
| GA360 30-day strata in band (of 60) | 8 | 1 | 0 |
| Criteo 7-day age 0 coverage | 82.1 | 84.1 | 85.2 |
| Criteo 7-day strata in band (of 14) | 4 | 3 | 3 |

Error and sum ratio are identical across the three on both datasets. So the pooled factor does lower age-0 coverage, but age 0 without it lands just above the band, and the pooled factor puts GA360 7-day age 0 in the middle of it. The per-stratum factor raises age-0 coverage on both datasets and reduces the count of in-band strata on both. It is not in this change. The issue to take on is whether age-0 coverage under 80% on the 30-day horizon (73.0%) is worth a factor that over-covers elsewhere.

## What was not measured

- Conjura and GA4 were not rerun. The versions bump, so their next replay starts calibration over.
- The 5-to-25 change band is 2.1 points under the line and the shift group 1.1 points under. One more replay will not tell that from noise.

## Reproduce

1. `python scripts/replay_ga360.py --source source.duckdb --scratch replay.duckdb --out replay.json`
2. `python scripts/changes.py ga360 --source source.duckdb --scratch changes.duckdb --out changes.json`
3. `python scripts/replay_criteo.py` with defaults.
4. Count strata with at least 200 forecasts by corrected coverage against 75% and 85%, read straight from `scorecard` in the JSON.
