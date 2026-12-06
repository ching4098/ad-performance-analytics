# Calibration bias on all-zero strata (6 Dec 2026)

## Answer

`_total_ratio` floored both sums at 1e-9. A stratum whose outcomes were all zero got a bias from the floor, not a fit. The ratio is now `(sum of outcomes + 1) / (sum of raw points + 1)`, one conversion of prior on each side, `PSEUDO_TOTAL = 1.0`. The shrink weight `n / (n + 30)` is unchanged. `delay_forecast` is bumped to version 5 because its corrected output changes in nothing-seen strata. Seen strata, campaign totals and change detection do not change.

## The defect

In the GA360 replay after the totals fix, strata with `none_seen` in the name and at least 20 scored forecasts had these biases (`engine.estimates.cal_bias`, delay forecasts):

| | strata | estimates | bias min | bias max | bias below 0.01 |
|---|---|---|---|---|---|
| Before (`delay_forecast@4`) | 37 | 35,382 | 1.75e-9 | 4.58 | 3,408 in 25 strata |
| After (`delay_forecast@5`) | 37 | 35,382 | 0.174 | 3.00 | 0 |

One conversion in a stratum with zero outcomes moved its bias from about 1e-5 to about 0.2. The new fit moves it from 0.23 to 0.34 in the synthetic fixture of the test.

## Choosing the pseudo-count

Offline, on the logged scores of both replays (the prior worker's simulation harness, re-run with this change as the candidate), k in {0.5, 1, 2} against the 1e-9 floor. Only the nothing-seen strata move. Seen strata, totals and coverage are identical at every k.

| GA360 nothing-seen | 7-day sum ratio | 30-day sum ratio | 7-day weighted error | 30-day weighted error |
|---|---|---|---|---|
| floor (main) | 0.937 | 1.017 | 169.5% | 172.1% |
| k = 0.5 | 0.976 | 1.058 | 173.3% | 175.2% |
| k = 1 | 1.000 | 1.081 | 175.4% | 177.0% |
| k = 2 | 1.035 | 1.117 | 178.5% | 179.8% |
| raw forecast | | | 214.9% | 229.3% |

k = 1 is one conversion, the unit these counts are made of. It makes the 7-day sum ratio exactly 1.000 and keeps the 30-day over-forecast at 8%. The floored fit looks better on error (172% against 177%) because it forecasts nearly zero for rows whose outcome is zero. That is not a better forecast of the strata that later convert.

## Real replays

The numbers below are from full replays with this change. The simulation reproduced them to the printed digit.

GA360 nothing-seen, corrected against the post-totals-fix run (before):

| | before | after |
|---|---|---|
| 7-day coverage | 99.7% | 99.7% |
| 30-day coverage | 99.5% | 99.5% |
| 7-day sum ratio | 0.937 | 1.000 |
| 30-day sum ratio | 1.017 | 1.081 |
| 7-day weighted error | 169.5% | 175.4% |
| 30-day weighted error | 172.1% | 177.0% |

Corrected is worse than the raw forecast on none of these (raw 214.9% and 229.3%). It is worse than the "seen so far" baseline, which scores 100% there because the actual is mostly zero.

GA360 seen strata, by age, and campaign totals do not move at the printed precision: totals weighted error 6.1% (6.13 against raw 6.14), sum ratio 0.988, coverage 85.4%. Change detection coverage is identical in every stratum. Weighted error differs by at most 0.002 points.

Criteo (7-day): nothing-seen weighted error 122.1% before, 122.0% after, against 117.7% for the raw forecast. Sum ratio 0.936 before, 0.935 after. Bias range 0.888 to 1.547 before and 0.889 to 1.534 after. Seen strata and totals are identical.

## Where corrected is worse than raw

On Criteo, corrected is worse than raw in nothing-seen strata (122.0% against 117.7%). This change does not cause it: it was 122.1% before. The 1e-9 floor was never reached in Criteo, so the new fit leaves that dataset alone.

## What is not claimed

The 30-day nothing-seen forecast now over-forecasts by 8% in total on GA360 where it over-forecast by 1.7% before. That swap is the price of a fit that cannot go to zero. A smaller pseudo-count lowers it and brings back strata with biases near zero.

## Reproduce

The synthetic fixture test in `tests/test_calibration.py` shows the bias collapse on main. Replays: `scripts/replay_criteo.py` and `scripts/replay_ga360.py`, then `scripts/changes.py ga360`, with the offline simulation over `_ledger.scores`.
