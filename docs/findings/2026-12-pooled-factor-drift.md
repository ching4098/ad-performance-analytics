# Why the pooled size factor drifts (8 Dec 2026)

Issue #63. Under the pooled rule, GA360 30-day age-0 coverage was 78.3% in the early half of the as-of days and 67.5% in the late half. The issue's guess was that strata settling at the 0.05 width floor pull the pooled factor down. This note tests that on the real replay caches (GA360, 91,679 scored forecasts, 361 as-of days; Criteo, 217,164, 30 as-of days) with `scripts/size_factor_bakeoff.py`. No engine change ships: no variant keeps every stratum in band.

## Answer

| Question | Answer |
|---|---|
| Is the drift real? | Yes. GA360 30-day age 0 falls 10.8 points (day-bootstrap 95% interval -16.3 to -5.4) and falls at every split point from 30% to 70% (-7.2 to -11.0). Criteo age 0 falls 8.1 points (-10.7 to -5.0). GA360 7-day age 0 does not (+0.2). |
| Is it the floor? | On GA360, yes, for ages 0 to 4. On Criteo, no. |
| Is there a clean fix? | None of the tested variants is clean. Each one that removes the GA360 drift pushes 6 to 9 in-band strata above 85% in the late half or breaks a 7-day stratum. |

## The pooled factor by day

`python scripts/size_factor_bakeoff.py replay.duckdb --cache scored.parquet --by-day by_day.csv` replays the pooled fit on every as-of day and writes, per (analysis, size band), the factor, the number of scores, the share of those scores that come from strata whose own widen is at the 0.05 floor, and the factor fitted without floored strata. The per-day tables are `pooled-factor-by-day-ga360.csv` and `pooled-factor-by-day-criteo.csv` in `docs/findings/pooled-drift-63/`; the figure is `pooled-factor-by-day.png` there.

![Pooled factor and floored share by as-of day](pooled-drift-63/pooled-factor-by-day.png)

GA360 30-day delay forecasts, monthly mean of the daily pooled factor and of the floored share of scores:

| Month | Factor 5-25 | Factor 25-100 | Factor 1-5 | Factor under 1 | Floored share, 5-25 |
|---|---|---|---|---|---|
| 2016-09 | 0.194 | 0.728 | 0.168 | 0.120 | 0.000 |
| 2016-11 | 0.651 | 1.833 | 0.011 | 0.006 | 0.000 |
| 2017-01 | 0.710 | 2.533 | 0.005 | 0.003 | 0.084 |
| 2017-02 | 0.679 | 3.018 | 0.004 | 0.002 | 0.529 |
| 2017-04 | 0.693 | 3.079 | 0.003 | 0.002 | 0.548 |
| 2017-07 | 0.774 | 3.865 | 0.002 | 0.001 | 0.553 |

What the series show:

- The floored share steps from 0 to about 75% of scores (30-day) and 85% (7-day) in two jumps, January to April 2017. The jump is mechanical: a stratum's widen is `1 + (q - 1) * n / (n + 30)`, so as n grows the widen falls from near 1 to the stratum's own quantile, and the nothing-seen and old-age strata, whose errors are mostly zero, reach 0.05 within a few weeks of each other.
- The pooled factor does not drift one way. In the bands under 5 events it collapses to about 0.002 (the 80% quantile of ratios that are mostly zero). In 5-25 it is flat near 0.7. In 25-100 it rises from 0.7 to 3.9, because a floored stratum's nonzero error divided by 0.05 is a huge ratio.
- Criteo's floored share is about 35% to 40% from the third day on and does not move, while its factor falls in the large bands (100-1000 from 6.2 to 2.6).

## Test of the hypothesis

Drop floored strata from the pooled fit (`drop_floored`) and score each half. Age 0 coverage, early / late:

| Variant | GA360 30d age 0 | GA360 7d age 0 | Criteo age 0 |
|---|---|---|---|
| pooled (what #63 measured) | 78.3 / 67.5 | 79.8 / 80.0 | 86.4 / 78.3 |
| no factor | 90.9 / 85.1 | 88.3 / 82.8 | 87.6 / 83.1 |
| pooled fit without floored strata | 78.5 / **78.0** | 80.8 / 86.6 | 86.7 / 78.8 |

- GA360 30 day: the drift is gone (-0.5 points). By age, dropping floored strata holds ages 0 to 4 flat (age 1: 81.4 / 80.0, age 2: 81.6 / 82.0), where the pooled rule lets them fall (age 1: 81.0 / 70.1, age 2: 81.2 / 75.9, age 3: 83.4 / 76.4). The mechanism is dilution: floored strata add ratios near zero, so the 80% quantile of the pool moves down the unfloored distribution. The factor without floored strata in the 5-25 band is 0.60 early and 1.24 late; with them it is 0.59 and 0.72.
- GA360 7 day: coverage did not drift under the pooled rule (79.8 / 80.0) even though the floored share rose from 0 to 85% across the year; the cause of that is not tested. Without floored strata it rises to 86.6 late, above the band.
- Criteo: dropping floored strata changes nothing (78.8 late). The drift is not the floor there. With no factor at all Criteo still falls 4.5 points (87.6 to 83.1), and early coverage sits above 85 in every variant. That is consistent with a start-up effect of the shrinkage toward 1 on a 30-day replay; this is inferred, not tested.

Verdict: the hypothesis is correct for GA360 30-day ages 0 to 4 and wrong for Criteo. The issue's wording needs one change: floored strata do not pull the whole factor down. They dilute it in bands where the errors are mostly zero and inflate it in the largest band.

## Alternatives ruled out

Each on the pooled rule, same harness.

| Alternative | Evidence | Verdict |
|---|---|---|
| Data mix, more large campaigns late | GA360 30d age 0 band shares 1-5 / 5-25 / 25-100: 36.7 / 60.9 / 2.3% early, 39.1 / 59.1 / 1.8% late; median events 7.1 early, 6.4 late. Late coverage on early's mix 67.7% (actual 67.5%). Criteo shares identical to a point. | ruled out |
| Fewer fresh scores late | Newly resolved scores per day: 223 early, 261 late (GA360); scored delay forecasts per as-of day 207 and 189. Fitting on only the last 90 or 180 days makes it worse (30d late 64.2 and 65.9). | ruled out |
| The `strictly_before` window | Training on `as_of <= day` gives 78.3 / 67.5, identical. Requiring `resolved_on < day` gives 78.5 / 67.5. Criteo 86.4 / 78.3 either way. | ruled out |
| Artefact of the half split | Split at 30, 40, 50, 60, 70% of the as-of days: late minus early is -11.0, -10.4, -10.8, -9.5, -7.2. Quarters (30d age 0): 81.3, 76.7, 65.9, 69.3. | ruled out |

The quarterly trough sits in February to April 2017, which is when the floored share jumps. Part of that trough is real data: with no factor, 30-day age 0 also dips about 8 points in the third quarter.

## Variants scored on both halves

Strata are those with 200 or more forecasts over the whole sample (75 on GA360). "Leave" counts strata in band under the pooled rule that are out of it under the variant, in that half. Age-0 columns are early / late.

| Variant | GA360 30d age 0 | GA360 7d age 0 | Criteo age 0 | GA360 in band early / late | Below early / late | Leave early / late |
|---|---|---|---|---|---|---|
| pooled | 78.3 / 67.5 | 79.8 / 80.0 | 86.4 / 78.3 | 10 / 13 | 0 / 2 | n/a |
| shipped #29 (age 0 own factor) | 80.5 / 77.1 | 81.2 / 83.1 | 86.6 / 81.8 | 10 / 14 | 0 / 1 | 0 / 0 |
| pooled fit without floored strata | 78.5 / 78.0 | 80.8 / 86.6 | 86.7 / 78.8 | 10 / 6 | 0 / 0 | 0 / 9 |
| floored strata at weight 0.5 | 78.3 / 74.9 | 80.1 / 82.4 | 86.5 / 78.6 | 10 / 8 | 0 / 1 | 0 / 6 |
| floored strata at weight 0.25 | 78.3 / 76.3 | 80.3 / 85.4 | 86.7 / 78.8 | 10 / 6 | 0 / 0 | 0 / 9 |
| #29 plus fit without floored strata | 80.6 / 79.6 | 81.9 / 86.1 | 86.8 / 81.9 | 10 / 6 | 0 / 0 | 0 / 9 |
| #29 extended to ages 0 to 4 | 80.5 / 77.1 | 81.2 / 83.1 | 86.6 / 81.8 | 10 / 15 | 0 / 0 | 0 / 0 |

The weight sweep is monotone: every step that restores ages 0 to 4 lifts ages 5 to 13 from 83% to 84% to 86% to 87%, the 1.3 to 2 points that take 6 to 9 strata out of the band. The strata that need more width (young ages) and the ones that have none to spare (ages 5 to 13, up against the lattice limit) share one pooled factor.

Extending #29's own factor to ages 0 to 4 passes the half criteria on GA360 and Criteo and lifts the late age-1 stratum from 70.1 to 76.8, the only one below the band. It does not ship, because on the full sample it lifts GA360 7-day age 1 from 83.7 to 86.0 and takes it out of the band (1 in-to-out; #29's shape has 0). Restricting it to the 30-day horizon would be a fit to this sample. The cutoff was also picked on the data that scores it: ages 1 to 4 all pass, ages 6 and up start to leave.

## What this leaves

- The pooled factor's drift on GA360 30 day is the floored share's two-step rise, as the issue guessed. #29's age-0 factor hides most of it for age 0 (77.1 late, inside noise of 80.5: difference -3.4, standard error about 2.5).
- GA360 30-day ages 1 to 3 still fall 5 to 10 points late (age 1: 70.1, below the band). That is the open defect. A fix needs a way to widen young ages without moving ages 5 to 13, which one pooled factor cannot do.
- Criteo's drift is a separate effect, not the floor.
- Not tested: a per-horizon fit of the age cutoff, and a pool weighted by the stratum's own widen instead of its floored flag.

## Reproduce

`python scripts/size_factor_bakeoff.py replay.duckdb --cache scored.parquet --name GA360 --variants shipped,none,drop_floored,floored_weight_50,floored_weight_25,age0_seen_shrunk_300,age0_seen_shrunk_300_drop_floored,age04_seen_shrunk_300 --by-day by_day.csv` on a scratch copy of each replay warehouse. The halves table and the per-day file come from that one run. The alternatives (mix, fresh scores, window, split points) were computed from the same cache and the harness's `fit_day`, `corrected` and `simulate`.
