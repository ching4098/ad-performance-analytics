# The size factor and age-0 range coverage (8 Dec 2026)

Issue #29. After #27, the 80% ranges of age-0 forecasts were too narrow on GA360 at 30 days (73.0%). `calibrate()` fits one range multiplier per (analysis, size band) from the residuals of every stratum, so all ages share it, and settled strata at the 0.05 width floor pull it down. This note replays eighteen shapes of that factor on real scored forecasts and ships the one that fixes age 0 without moving any other stratum. Every number comes from a real run on this machine: GA360 (the Merchandise Store sample in `data/warehouse.duckdb`, 366 days, 95,571 forecasts) and Criteo (`data/replay.duckdb` source files, 30 days, 277,738 forecasts). Neither source was written to.

## Answer

| Question | Answer |
|---|---|
| Does the pooled factor cost age 0 coverage? | Yes. Without it, or with it fitted per stratum, age 0 rises by 3 to 15 points. |
| Is there a clean win among the issue's variants? | No. Per stratum and no factor both over-cover age 0 on GA360 30-day (85.9%, 88.0%), and both push 9 to 10 of the 10 in-band GA360 strata out of the band. |
| What shipped? | **Age 0 takes its own size factor, shrunk toward the pooled one.** `delay_forecast@6`. |
| Result | GA360 7-day age 0 79.9% to 82.2%, GA360 30-day age 0 73.0% to 78.8%, Criteo age 0 82.1% to 84.1%. Nothing else moves. |
| Error and sum ratio | Unchanged to the printed digit on every stratum, because only the range moves. |
| Change bands under 75% (GA360 5-to-25 at 72.9%, shift group at 73.9%) | Not touched. They come from change detection's own ranges, not from the size factor. Not rerun here (that replay is about an hour). |

## Baseline, reproduced

`scripts/replay_ga360.py` and `scripts/replay_criteo.py` on main, then the offline harness `scripts/size_factor_bakeoff.py` on each scratch warehouse. The harness refits calibration on every as-of day from the scores known that day and rebuilds every corrected range. For the shipped rule it reproduces the logged ranges exactly (0 mismatched ranges over every scored forecast, 91,679 on GA360), so it measures the real engine.

| | Issue | Reproduced |
|---|---|---|
| GA360 7-day age 0, shipped | 79.9 | 79.9 |
| GA360 30-day age 0, shipped | 73.0 | 73.0 |
| Criteo age 0, shipped | 82.1 | 82.1 |
| GA360 30-day age 0, per stratum | 85.9 | 85.9 |
| GA360 30-day age 0, no factor | 88.0 | 88.0 |
| GA360 7-day age 0, per stratum, no factor | 85.5, 85.6 | 85.5, 85.6 |
| Criteo age 0, per stratum, no factor | 84.1, 85.2 | 84.1, 85.2 |
| GA360 strata in band, shipped (of 75 delay and total strata) | 8 of 60 at 30 days, 2 of 14 at 7 days | 10 of 75 |
| GA360 strata in band, per stratum, no factor (of 75) | 1, 0 of 60 at 30 days | 1, 1 |

## Criteria, fixed before the runs

A variant is kept only if all hold, against the shipped rule on the same scored forecasts:

1. Age-0 corrected coverage is in 75% to 85% on GA360 7-day, GA360 30-day and Criteo.
2. No stratum with 200 or more forecasts leaves the band, and none sits below it.
3. Weighted error and sum ratio do not get worse.

## Every variant

Strata are those with 200 or more scored delay and total forecasts. "Leave" counts strata in band under the shipped rule that are out of it under the variant. "Below" counts strata under 75%. Error and sum ratio are the same for every variant (9.69% and 0.9913 on GA360, 7.25% and 0.9936 on Criteo).

| Variant | GA360 7d age 0 | GA360 30d age 0 | Criteo age 0 | GA360 in band (of 75) | GA360 leave | GA360 below | Criteo in band (of 18) | Criteo leave | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| shipped (pooled) | 79.9 | 73.0 | 82.1 | 10 | 0 | 1 | 6 | 0 | baseline |
| no factor | 85.6 | 88.0 | 85.2 | 1 | 10 | 0 | 5 | 3 | lost: age 0 above band |
| per stratum | 85.5 | 85.9 | 84.1 | 1 | 9 | 0 | 5 | 2 | lost: age 0 above band, strata leave |
| per age band (0, 1-2, 3-6, 7-13, 14+) | 85.5 | 86.3 | 86.2 | 2 | 8 | 0 | 4 | 3 | lost |
| pooled fit without floored strata | 83.7 | 78.2 | 82.5 | 7 | 4 | 0 | 6 | 0 | lost: 4 GA360 strata leave |
| per age band without floored strata | 85.5 | 86.1 | 86.2 | 2 | 8 | 0 | 4 | 3 | lost |
| per stratum, shrunk to pooled, k = 30 | 84.9 | 83.2 | 84.4 | 6 | 5 | 0 | 5 | 2 | lost: strata leave |
| per stratum, shrunk to pooled, k = 100 | 83.8 | 80.9 | 84.4 | 6 | 5 | 0 | 5 | 2 | lost |
| per stratum, shrunk to pooled, k = 300 | 82.2 | 78.3 | 84.1 | 7 | 4 | 0 | 4 | 2 | lost |
| per age band, shrunk to pooled, k = 100 | 83.8 | 81.3 | 86.4 | 6 | 5 | 0 | 2 | 4 | lost |
| per stratum, shrunk, k = 100, without floored strata | 84.4 | 81.4 | 84.4 | 6 | 5 | 0 | 5 | 2 | lost |
| pooled fit and factor skipped on floored strata | 83.7 | 78.2 | 82.5 | 7 | 4 | 0 | 6 | 0 | lost |
| per stratum, shrunk k = 100, skipped on floored strata | 84.4 | 81.4 | 84.4 | 6 | 5 | 0 | 5 | 2 | lost |
| age 0 only, own factor, no shrink | 85.9 | 86.2 | 84.1 | 9 | 1 | 0 | 5 | 1 | lost: above band, a stratum leaves |
| age 0 only, shrunk k = 30, all age-0 strata | 84.9 | 83.7 | 84.4 | 11 | 0 | 0 | 5 | 1 | lost: Criteo nothing-seen age 0 leaves |
| age 0 only, shrunk k = 100, all age-0 strata | 83.8 | 81.3 | 84.4 | 11 | 0 | 0 | 5 | 1 | lost: same |
| age 0 only, shrunk k = 300, all age-0 strata | 82.2 | 78.8 | 84.1 | 11 | 0 | 0 | 5 | 1 | lost: same |
| age 0 with something seen, shrunk k = 30 | 84.9 | 83.7 | 84.4 | 11 | 0 | 0 | 6 | 0 | passes, near the band's top |
| age 0 with something seen, shrunk k = 100 | 83.8 | 81.3 | 84.4 | 11 | 0 | 0 | 6 | 0 | passes |
| **age 0 with something seen, shrunk k = 300** | **82.2** | **78.8** | **84.1** | **11** | **0** | **0** | **6** | **0** | **shipped** |

What the losers show:

- Every shape that changes more than age 0 lifts in-band strata over 85%. Many GA360 strata sit at 83% to 85% (1.5 points from the edge, set by the lattice limit in the calibration note), so any factor that widens ages 1 to 29 pushes them out. The coverage of these strata is not a defect.
- Dropping floored strata from the pooled fit (`pooled fit without floored strata`) raises age 0 but also raises ages 5 to 12, because it moves the pooled factor for all of them.
- Age 0 with nothing seen has its own problem: on Criteo its coverage is 84.6% already and every own-factor variant lifts it to 86.7% to 88.5%. Those strata are mostly zero outcomes; their coverage is the lattice's, not the factor's.

## Why this shape

The stratum factor is shrunk toward the pooled one with weight `n / (n + 300)`, where n is the stratum's own scored residual count in that size band. At 30-day GA360 age 0 (n about 1,100 per band) the weight is 0.79. At Criteo age 0 (n about 7,000) it is 0.96. Size 300 was chosen because it has the widest margin to both band edges on all three targets (min margin 0.9 points at Criteo, 3.8 points at GA360 30-day). The ones at 30 and 100 pass too and sit closer to 85%. All three values were scored on the same replays used to pick them; the margin is a pick among three passing values, not an out-of-sample result.

## Real replays after the change

Same scripts, same sources, on the changed engine (`delay_forecast@6`):

| | Before | After |
|---|---|---|
| GA360 7-day age 0 coverage | 79.9 | 82.2 |
| GA360 30-day age 0 coverage | 73.0 | 78.8 |
| Criteo 7-day age 0 coverage | 82.1 | 84.1 |
| GA360 strata in band, 200+ forecasts (of 75) | 10 | 11 |
| GA360 strata below band | 1 | 0 |
| Criteo strata in band (of 18) | 6 | 6 |
| Weighted error and sum ratio, every stratum | | identical |

Only the three age-0 strata moved. Three more rows differ in the last digit of `forecast_sum` (8404.05490056044 against 8404.054900560439), which is floating-point order from new estimate ids. The harness predicted all three numbers before the replay ran (82.2, 78.8 and 84.1).

## What was not measured

- Conjura and GA4 were not rerun. Their `delay_forecast` strata restart under the version bump.
- Change detection (5-to-25 band, shift group) was not replayed. The size factor there is still pooled across calls. Both groups fall short because of what the next-window range counts, and the next shape to try is a per-call factor for change detection, scored on the same offline harness.
- k = 300 was picked on the data that tests it.

## Reproduce

1. `python scripts/replay_ga360.py --source source.duckdb --scratch replay.duckdb --out replay.json` and `python scripts/replay_criteo.py --warehouse replay.duckdb` on a checkout before the change (copies, never the main `data/`).
2. `python scripts/size_factor_bakeoff.py replay.duckdb --cache scored.parquet --name GA360` prints the table above. Pass `--variants` to run a subset. Scoring writes `engine.score_memo`, so pass a scratch copy.

## Out of sample: early and late halves

An independent review split the as-of days at the median and scored each half on its own, with the same harness. The parameter k=300 and the "something seen" shape had been chosen on the full sample, and this checks that choice. Each cell shows coverage in %, early half / late half.

| | Pooled rule (before) | Shipped rule |
|---|---|---|
| GA360 7-day age 0 | 79.8 / 80.0 | 81.2 / 83.1 |
| GA360 30-day age 0 | 78.3 / 67.5 | 80.5 / 77.1 |
| Criteo 7-day age 0 | 86.4 / 78.3 | 86.6 / 81.8 |
| GA360 strata leaving the band | n/a | 0 / 0 |

- The shipped rule beats the pooled rule in both halves, and it pushes no stratum out of the band in either half.
- k=300 is the only one of the three passing values that keeps GA360 7-day age 0 inside 75–85 in both halves. k=30 reaches 86.3 in the late half.
- The full-sample 30-day figure of 78.8 averages a stable early half with a late half that the pooled rule had already let fall to 67.5. The late-half 95% interval for the shipped rule is 73–80, which still reaches below 75.
- The pooled factor's drift over time is the larger defect. It is tracked as its own issue. This change only lifts age 0.
