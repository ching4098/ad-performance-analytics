# Pacing to month-end on Conjura (8 Dec 2026)

Roadmap "Next" item 2 and the Plan ritual in `docs/design/workflows.md`: where will this month land if nothing changes? This note replays month-end forecasts of spend and revenue on the Conjura MMM dataset and scores them against each month's actual total. It is a research prototype. The engine is untouched, and nothing ships from one dataset.

## Answer

Two rounds ran, each with criteria fixed before it. Round two's design responds to round one, and it scores the same test months.

| Question | Answer |
|---|---|
| Do round two's criteria pass? | **No, for every unit kind.** Brand spend misses criterion 1 because it keeps `run_rate` at d = 7, and misses on coverage that is slightly too high: 86.6% in the most volatile third at d = 21, and 86.0% to 88.0% in some strata of the first half. Channel spend misses because its most volatile third has no upper bound before mid-month. Brand revenue keeps `run_rate` mid-month, and its volatile third over-covers (87.5% and 89.8%). |
| What beats the run rate in the first week? | **Nothing tested for spend.** For revenue, round one's `trail28_dow` was 0.13 points better (11.87% against 12.00%), too small to act on. At d = 7, `trail14` is worse than `run_rate` on every kind: 13.57% against 12.09% for brand spend, 21.52% against 19.99% for channel spend, and 12.36% against 12.00% for revenue. Training months picked `run_rate` for brand spend's first stage. For channel spend and revenue they picked `trail7` by 0.2 to 0.5 points, and at d = 7 `trail7` is the run rate. So criterion 1 fails at d = 7 again, and this time it answers the question: for the first week, the month-to-date average is the best forecast tested. |
| Do ranges by volatility fix coverage? | **For brand spend, mostly.** Coverage in each volatility third at d = 7, 14 and 21 runs from 78.6% to 86.6%, against 68.1% to 94.6% at d = 14 alone in round one (78.6% to 82.7% at d = 14 in round two). For channel spend, the steady and middle thirds cover 80.2% to 84.1%. The volatile third's range has no upper bound at d = 7 and 14, which is honest but useless to a person. |
| Why no upper bound for volatile channels? | Those are channels that spent nothing in the trailing week and then spent later in the month. `trail7` forecasts zero, so the actual is an unbounded multiple of the forecast. A forecast for a dormant channel needs a floor, such as the 28-day mean. |
| Round one: do the criteria pass? | **No, for every unit kind.** Criterion 1 fails at d = 7 by construction. Brand spend coverage is 86.2% at d = 21. Brand revenue's chosen method is worse than `run_rate` at d = 14. |
| Why can criterion 1 never pass at d = 7? | At d = 7, `trail7`'s last 7 days are the month's first 7 days, so `trail7` equals `run_rate` to the cent. The criteria were written without noticing this. They stand as written, and the failure is the rule's, not the data's. |
| Does a trailing week beat the run rate later in the month? | **Yes, for spend.** Brand spend median error at d = 14 is 8.25% against 9.18%, and at d = 21 it is 4.05% against 5.28%. Channel spend is 12.72% against 14.55%, and 5.78% against 8.46%. Both hold in each half of the test months. For revenue, the gain is within noise: 8.49% against 8.36% at d = 14, and 4.90% against 5.11% at d = 21. |
| Does the weekday-aware forecast help? | No. `trail28_dow` is worse than `run_rate` at every checkpoint for spend. |
| Are the 80% ranges honest? | **Pooled, nearly.** Test coverage is 81.8% to 86.2% for brand spend, 82.9% to 84.8% for channel spend and 84.1% to 84.5% for revenue. By volatility, no. At d = 14, steady units cover 92.5% to 96.7% and volatile units 62.3% to 74.3%. One range per day of the month averages the two. |
| What would ship? | Nothing from Conjura alone. The record supports one design to test on a second dataset: `run_rate` until about d = 10, the trailing week after that for spend, a floor for dormant channels, and ranges by day and volatility. A third round on these test months would fit them rather than test them. |

## Question

As of the end of day d of a calendar month, with days 1 to d known, where will the month's total land, and how honest is an 80% range around that number?

## Data

`staging.stg_conjura_mmm_daily` and `staging.stg_conjura_mmm_channel` in `data/warehouse.duckdb` (Figshare 25314841 v3, fetched 8 Dec 2026). Every brand has one "All Territories" series that rolls up its country series, and 13 brands also have country series. Only the 93 roll-up series are used, so no brand counts twice. The values are final, so this tests forecasting the rest of a month, not delay correction.

A unit-month is scored when:
- every day of the month is present;
- the month's actual total is above zero;
- the unit has at least 28 days of history before the month starts, so every method sees the same months.

Three kinds of unit:
- **Brand spend:** the sum of every paid channel's spend for a brand.
- **Channel spend:** one paid channel of one brand, which is the nearest thing to a campaign here.
- **Brand revenue:** `net_value`, the brand's purchases after discounts, from every source.

The series carry 14 currencies, so every error is a ratio within one unit-month, and every unit-month weighs the same. No money is summed across units.

## Methods

With `seen` = the total of days 1 to d and `r` = the days left in the month:

| Method | Forecast |
|---|---|
| `seen` | `seen`, nothing added. It shows how far behind the month-to-date number is |
| `run_rate` | `seen / d × month length`, the hand calculation a marketer does |
| `trail7` | `seen + r ×` the mean of the last 7 days |
| `trail28_dow` | `seen +` each remaining day's weekday mean over the last 28 days |

The 80% range comes from the 10th and 90th percentiles of `log(actual / forecast)` at each d, fitted on the training months only.

## Split

Training months start before 1 Jan 2023. Test months are from 1 Jan 2023 to the end of the data (June 2024). One method per unit kind is chosen on training months, by median absolute percentage error over d = 7, 14 and 21. Only the test months are scored for the criteria.

## Round one: criteria, fixed before it ran

For each unit kind, the chosen method passes when all hold on the test months:

1. Its median absolute percentage error is below `run_rate`'s at d = 7, 14 and 21.
2. Its 80% range covers the actual total in 75% to 85% of unit-months at d = 7, 14 and 21.
3. Both hold in each half of the test months: January to September 2023, and October 2023 to May 2024 (the last complete month).

A failed check is reported as failed. Brand spend is the headline. Channel spend and brand revenue are reported with the same checks.

## Round one: results

`trail7` was chosen on training months for all three unit kinds. Its pooled median error at d = 7, 14 and 21 was 8.43% for brand spend (`run_rate` 9.29%), 12.56% for channel spend (14.66%) and 8.74% for revenue (8.85%). Medians are of absolute percentage error, with one weight per unit-month. Coverage is that of `trail7`'s 80% range.

**Brand spend.** 93 brands, with 1,474 training and 1,118 test brand-months.

| d | `seen` | `run_rate` | `trail7` | `trail28_dow` | Coverage | 1st half coverage | 2nd half coverage |
|---|---|---|---|---|---|---|---|
| 7 | 77.09 | 12.09 | 12.09 | 13.56 | 84.1 | 84.6 | 83.3 |
| 14 | 53.87 | 9.18 | 8.25 | 10.02 | 81.8 | 83.6 | 78.9 |
| 21 | 30.86 | 5.28 | 4.05 | 5.82 | 86.2 | 87.6 | 84.0 |

**Channel spend.** 546 brand-channel units, with 5,093 training and 4,150 test unit-months.

| d | `seen` | `run_rate` | `trail7` | `trail28_dow` | Coverage | 1st half coverage | 2nd half coverage |
|---|---|---|---|---|---|---|---|
| 7 | 77.20 | 19.99 | 19.99 | 23.23 | 83.6 | 83.2 | 84.2 |
| 14 | 53.77 | 14.55 | 12.72 | 16.26 | 82.9 | 83.0 | 82.7 |
| 21 | 30.59 | 8.46 | 5.78 | 9.26 | 84.8 | 85.7 | 83.3 |

**Brand revenue.** 93 brands, with 1,478 training and 1,118 test brand-months.

| d | `seen` | `run_rate` | `trail7` | `trail28_dow` | Coverage | 1st half coverage | 2nd half coverage |
|---|---|---|---|---|---|---|---|
| 7 | 77.04 | 12.00 | 12.00 | 11.87 | 84.4 | 87.6 | 79.2 |
| 14 | 54.14 | 8.36 | 8.49 | 8.93 | 84.1 | 85.4 | 81.8 |
| 21 | 31.39 | 5.11 | 4.90 | 5.42 | 84.5 | 86.6 | 81.1 |

The fitted 80% ranges are wide early in the month. For brand spend, the actual total ran from 0.76 to 1.50 times the forecast at d = 7, from 0.84 to 1.30 at d = 14 and from 0.91 to 1.17 at d = 21. For channel spend the same ranges are 0.63 to 3.90, 0.75 to 1.98 and 0.86 to 1.35.

**Coverage at d = 14 by volatility.** Volatility is the coefficient of variation of the unit's last 28 days, split into thirds of the test rows.

| Volatility | Brand spend | Channel spend | Brand revenue |
|---|---|---|---|
| Low | 94.6 | 96.7 | 92.5 |
| Mid | 82.8 | 89.7 | 85.5 |
| High | 68.1 | 62.3 | 74.3 |

## Round one: checks

| Check | Brand spend | Channel spend | Brand revenue |
|---|---|---|---|
| 1. Beats `run_rate` at d = 7, 14 and 21 | fail (equal at 7) | fail (equal at 7) | fail (equal at 7, worse at 14) |
| 2. Coverage in 75% to 85% | fail (86.2 at d = 21) | pass | pass |
| 3. Both, in each half | fail | fail (first half 85.7 at d = 21) | fail |

## What round one's failures say

- The d = 7 failure says nothing about forecasting. `trail7` and `run_rate` are the same 7 days there. A fair rule at d = 7 needs a method that differs, such as a window reaching into the previous month.
- From mid-month, the last week is a better guide to the rest of the month than the month-to-date average, for spend at both brand and channel level. One reading, not tested here, is that a budget change made mid-month shows in the last week first.
- Revenue does not gain from the trailing week. One reading, also not tested, is that purchases from every source move more slowly than paid spend.
- Ranges by day of the month alone are the wrong strata. This is the same shape the engine's calibration found with cell size: too wide for steady units and too narrow for volatile ones.

## Round two: design and criteria, fixed before it runs

Written after round one's results and before any round-two run. It changes three things:

1. **A new method, `trail14`:** `seen + r ×` the mean of the last 14 days. Before d = 14, that window reaches into the previous month, so at d = 7 it differs from `run_rate`.
2. **The method is chosen per stage of the month,** not once for the whole month. On training months only, one method is picked for each stage by median absolute percentage error over every d in that stage: early (d ≤ 10), mid (d 11 to 17) and late (d ≥ 18). The candidates are `run_rate`, `trail7`, `trail14` and `trail28_dow`. If `run_rate` wins a stage, that stage keeps it.
3. **Ranges by day and volatility.** The 10th and 90th percentiles of `log(actual / forecast)` are fitted for each d and volatility tercile. The terciles are cut at the 33rd and 67th percentiles of training-month volatility at that d. Volatility is the coefficient of variation of the unit's last 28 days, as in round one.

Units, split and halves are as in round one.

For each unit kind, the forecast passes when all hold on the test months:

1. At d = 7, 14 and 21, the stage's chosen method has a lower median absolute percentage error than `run_rate`. A stage that keeps `run_rate` fails this check.
2. At d = 7, 14 and 21, the 80% range covers 75% to 85% overall, and in every volatility tercile with 200 or more unit-months.
3. Both hold in each half of the test months.

The test months were already scored in round one, and these rules respond to what round one showed. A pass here is therefore weaker evidence than round one's would have been, and it does not stand in for a second dataset. Conjura has no later months to hold out.

## Round two: one fix found while running

In the first run, channel spend's most volatile third covered 0.0% at d = 7 and 14. That was a bug in the script. Where `trail7` forecasts zero and the month spends, the log ratio is infinite. A linearly interpolated percentile between two infinite values is undefined, and an undefined range covered nothing. The fix keeps the linear percentile and, only where it is undefined, takes the nearest observed value: the lower one for the 10th percentile and the higher one for the 90th. Infinite bounds stay infinite. Every stratum now has a defined range, and the script asserts it. Round one's numbers are identical before and after the fix, compared field by field. Only channel spend's volatile third at d ≤ 14 moved. The criteria were not changed.

## Round two: results

Training months picked these methods (median error over every d in the stage):

| Unit kind | Early (d ≤ 10) | Mid (d 11 to 17) | Late (d ≥ 18) |
|---|---|---|---|
| Brand spend | `run_rate` (15.41; `trail7` 15.45) | `trail7` (8.96; `run_rate` 9.77) | `trail7` (2.57; `run_rate` 3.42) |
| Channel spend | `trail7` (24.22; `run_rate` 24.42) | `trail7` (13.26; `run_rate` 15.31) | `trail7` (3.35; `run_rate` 5.39) |
| Brand revenue | `trail7` (14.54; `run_rate` 15.05) | `run_rate` (9.00; `trail7` 9.13) | `trail7` (3.29; `run_rate` 3.58) |

Test months, median error of the chosen method and of `run_rate`, then 80% range coverage overall and by volatility third (n in brackets):

| Kind | d | Chosen | Error | `run_rate` | `trail14` | Coverage | Low | Mid | High |
|---|---|---|---|---|---|---|---|---|---|
| Brand spend | 7 | `run_rate` | 12.09 | 12.09 | 13.57 | 83.0 | 84.2 (424) | 81.4 (382) | 83.3 (312) |
| Brand spend | 14 | `trail7` | 8.25 | 9.18 | 9.18 | 81.3 | 82.1 (441) | 82.7 (359) | 78.6 (318) |
| Brand spend | 21 | `trail7` | 4.05 | 5.28 | 4.47 | 84.4 | 83.6 (469) | 83.7 (344) | 86.6 (305) |
| Channel spend | 7 | `trail7` | 19.99 | 19.99 | 21.52 | 85.0 | 83.2 (1,440) | 83.1 (1,433) | 89.3 (1,277) |
| Channel spend | 14 | `trail7` | 12.72 | 14.55 | 14.55 | 84.7 | 83.5 (1,464) | 80.6 (1,421) | 90.8 (1,265) |
| Channel spend | 21 | `trail7` | 5.78 | 8.46 | 7.20 | 82.8 | 80.2 (1,493) | 84.1 (1,382) | 84.6 (1,275) |
| Brand revenue | 7 | `trail7` | 12.00 | 12.00 | 12.36 | 83.1 | 83.2 (422) | 79.5 (385) | 87.5 (311) |
| Brand revenue | 14 | `run_rate` | 8.36 | 8.36 | 8.36 | 85.0 | 84.0 (431) | 81.9 (365) | 89.8 (322) |
| Brand revenue | 21 | `trail7` | 4.90 | 5.11 | 4.99 | 83.5 | 82.3 (434) | 88.3 (385) | 79.3 (299) |

At d = 14, `trail14` equals `run_rate` to the cent, for the same reason `trail7` does at d = 7.

In each half of the test months, brand spend's errors keep the same order. Out-of-band strata with 200 or more unit-months:
- First half: overall coverage 86.0% at d = 21, the low third 88.0% at d = 7 and 86.4% at d = 14, and the mid third 87.0% at d = 21.
- Second half: everything is in band. Its low third at d = 14 (74.7%) has 162 unit-months, under the 200 the criterion counts.

Fitted 80% ranges for brand spend, as multiples of the forecast:

| d | Low volatility | Mid volatility | High volatility |
|---|---|---|---|
| 7 | 0.84 to 1.30 | 0.76 to 1.43 | 0.68 to 1.93 |
| 14 | 0.89 to 1.17 | 0.83 to 1.29 | 0.80 to 1.45 |
| 21 | 0.94 to 1.08 | 0.92 to 1.14 | 0.86 to 1.29 |

For channel spend's volatile third, the upper bound is infinite at d = 7 and 14, and 4.75 times the forecast at d = 21.

## Round two: checks

| Check | Brand spend | Channel spend | Brand revenue |
|---|---|---|---|
| 1. Beats `run_rate` at d = 7, 14 and 21 | fail (keeps `run_rate` at 7) | fail (equal at 7) | fail (equal at 7, keeps `run_rate` at 14) |
| 2. Coverage in 75% to 85%, overall and per third | fail (high third 86.6 at d = 21) | fail (high third 89.3 and 90.8) | fail (high third 87.5 and 89.8, mid 88.3) |
| 3. Both, in each half | fail (first half) | fail | fail (first half) |

## What round two says

- **The first week belongs to the run rate.** Neither a window reaching into the previous month nor a weekday pattern beat it at d = 7 for spend. For revenue, the weekday pattern was 0.13 points better (11.87% against 12.00%), too small to act on. The trailing week wins from mid-month for spend, as in round one.
- **Volatility is the right stratum for ranges.** Brand spend went from a spread of 68.1% to 94.6% across volatility thirds at d = 14 to one of 78.6% to 82.7%. Its remaining misses over-cover, by at most 3 points.
- **Dormant channels need their own forecast.** A channel with no spend in the last week gets a zero forecast and an unbounded range.
- **Stop iterating on these months.** Both rounds have now seen the 2023 to 2024 results. The next test of this design needs a second dataset with daily spend.

## Limits

- One dataset. Conjura does not name the system that collected its numbers.
- Brand revenue counts purchases from every source, paid or not, so revenue pacing here is not the revenue from ads.
- Calendar months only. A pacing period that starts mid-month, such as a flight or a billing cycle, was not tested.
- No budgets. Conjura has none, so "will this month go over budget" is the range compared with a budget the person enters. That comparison was not tested.
- Test months reused. Round two scores the months round one already scored.

## Reproduce

```sh
adperf fetch conjura_mmm && adperf load conjura_mmm && adperf build
python scripts/pacing.py --round 1 --json pacing-round1.json
python scripts/pacing.py --round 2 --json pacing-round2.json
```

The script opens the warehouse read-only and writes nothing to it.
