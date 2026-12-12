# Why the pooled size factor drifts (8 Dec 2026)

Issue #63. Under the pooled rule, GA360 30-day age-0 coverage was 78.3% in the early half of the as-of days and 67.5% in the late half. The issue's guess was that strata settling at the 0.05 width floor pull the pooled factor down. This note tests that on the real replay caches (GA360, 91,679 scored forecasts, 361 as-of days; Criteo, 217,164, 30 as-of days) with `scripts/size_factor_bakeoff.py`. No engine change ships: no variant keeps every stratum in band.

## Answer

| Question | Answer |
|---|---|
| Is the drift real? | Yes. GA360 30-day age 0 falls 10.8 points (day-bootstrap 95% interval -16.3 to -5.4) and falls at every split point from 30% to 70% (-7.2 to -11.0). Criteo age 0 falls 8.1 points (-10.7 to -5.0). GA360 7-day age 0 does not (+0.2). |
| Is it the floor? | On GA360, yes, for ages 0 to 4. On Criteo, no. |
| Is there a clean fix? | None of the tested variants is clean. Each one that removes the GA360 drift pushes 6 to 9 in-band strata above 85% in the late half or breaks a 7-day stratum. The follow-up (11 Dec) adds a widen-weighted pool (fails) and a per-horizon age cutoff. The cutoff clears the bar only as a 30-day-only rule picked on this sample, so it is not a fix. See "Follow-up: untested fixes". |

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
- A per-horizon age cutoff and a pool weighted by the stratum's own widen were scored later. Neither gives a fix (see "Follow-up: untested fixes" below).

## Reproduce

`python scripts/size_factor_bakeoff.py replay.duckdb --cache scored.parquet --name GA360 --variants shipped,none,drop_floored,floored_weight_50,floored_weight_25,age0_seen_shrunk_300,age0_seen_shrunk_300_drop_floored,age04_seen_shrunk_300 --by-day by_day.csv` on a scratch copy of each replay warehouse. The halves table and the per-day file come from that one run. The alternatives (mix, fresh scores, window, split points) were computed from the same cache and the harness's `fit_day`, `corrected` and `simulate`.

## Follow-up: untested fixes (11 Dec 2026)

This section scores the two ideas listed above as not tested. **No new fix was found.**
- (a) A pool weighted by each stratum's own widen fails the bar.
- (b) An age cutoff per horizon clears the bar only when the 7-day cutoff is age 0: #29's own factor up to age 4 (or a smaller age) at 30 days, and age 0 only at 7 days. That combination is not new evidence. At 30 days it is `age04_seen_shrunk_300`, which this note already scored. At 7 days it is #29 as shipped. It was assembled after seeing that the 7-day part of `age04_seen_shrunk_300` fails, so it is the 30-day restriction this note called "a fit to this sample". The late-half day-bootstrap intervals for 30-day ages 0 and 1 also still reach 73.4 and 73.3, below the band.

The scores come from fresh replays of main (5b9d4d8) into scratch warehouses. The harness reproduces this note's baseline exactly: on GA360 30-day age 0, pooled 78.3 / 67.5 and #29 80.5 / 77.1; on Criteo, pooled 86.4 / 78.3 and #29 86.6 / 81.8. It also rebuilds the engine's logged ranges for #29 with 0 mismatches on both datasets.

| Idea | Result |
|---|---|
| (a) Pool weighted by each stratum's own widen | **Fails.** On GA360 4 / 7 strata leave the band (early / late), and 5 leave on the full sample against #29. |
| (b) Age cutoff per horizon | **No new fix.** Every per-horizon pair is #69's earlier single-cutoff results recombined. The pair that passes (30-day K = 4 or 2, 7-day K = 0) was chosen after the 7-day failure was known, so it is in sample by construction and gives no out-of-sample evidence. The late-half 95% intervals for 30-day ages 0 and 1 reach 73.4 and 73.3. On Criteo the rule is #29 itself. |

### The bar

This note's own columns, unchanged, on all strata with 200 or more forecasts (75 on GA360, 18 on Criteo):
- **Leave, early / late.** Strata in band under the pooled rule in that half, and out of the band in either direction under the variant.
- **Below, early / late.**
- **Full-sample in to out against #29**, the column that rejected `age04_seen_shrunk_300` above.

A variant passes if leave is 0 / 0, below is 0 / 0 and in to out is 0, on both datasets. "Below 0 in the late half" is what "restores ages 0 to 4" means here: under #29 the one stratum below the band late is GA360 30-day age 1. All columns are printed by the committed command under Reproduce.

| Variant | GA360 30d late, ages 0 to 4 | GA360 in band e / l | below e / l | leave e / l | in to out vs #29 | Criteo leave e / l | Criteo in to out vs #29 | Verdict |
|---|---|---|---|---|---|---|---|---|
| pooled | 67.5, 70.1, 75.9, 76.4, 79.3 | 10 / 13 | 0 / 2 | n/a | 1 | n/a | 0 | |
| #29 (`age0_seen_shrunk_300`) | 77.1, 70.1, 75.9, 76.4, 79.3 | 10 / 14 | 0 / 1 | 0 / 0 | 0 | 0 / 0 | 0 | 30d age 1 below |
| widen-weighted, capped | 76.0, 77.3, 79.9, 81.7, 82.8 | 6 / 8 | 0 / 0 | 4 / 7 | 5 | 0 / 0 | 0 | fails |
| widen-weighted, raw | 76.0, 77.3, 79.9, 81.7, 82.8 | 6 / 8 | 0 / 0 | 4 / 7 | 5 | 0 / 0 | 0 | fails |
| #29 plus widen-weighted | 78.9, 77.3, 79.9, 81.7, 82.8 | 6 / 8 | 0 / 0 | 4 / 7 | 5 | 0 / 0 | 0 | fails |
| K = 1, both horizons | 77.1, 76.8, 75.9, 76.4, 79.3 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |
| K = 2, both horizons | 77.1, 76.8, 79.0, 76.4, 79.3 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |
| K = 3, both horizons | 77.1, 76.8, 79.0, 80.3, 79.3 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |
| K = 4, both horizons (above) | 77.1, 76.8, 79.0, 80.3, 81.8 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |
| K = 6, both horizons | 77.1, 76.8, 79.0, 80.3, 81.8 | 10 / 14 | 0 / 0 | 0 / 1 | 2 | 0 / 1 | 1 | fails |
| K = 9, both horizons | 77.1, 76.8, 79.0, 80.3, 81.8 | 9 / 11 | 0 / 0 | 1 / 4 | 3 | 0 / 1 | 1 | fails |
| 30d K = 4, 7d K = 0 | 77.1, 76.8, 79.0, 80.3, 81.8 | 10 / 15 | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 0 | clears the bar, in sample |
| 30d K = 2, 7d K = 0 | 77.1, 76.8, 79.0, 76.4, 79.3 | 10 / 15 | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 0 | clears the bar, in sample |
| 30d K = 4, 7d K = 1 | 77.1, 76.8, 79.0, 80.3, 81.8 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |
| 30d K = 2, 7d K = 1 | 77.1, 76.8, 79.0, 76.4, 79.3 | 10 / 15 | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 0 | fails: 7d age 1 |

### (a) Widen-weighted pool

Each residual ratio enters the pooled 80% quantile with weight `min(widen, 1)` (`widen_weight_capped`) or `widen` (`widen_weight_raw`). A floored stratum therefore counts at 0.05 instead of 1.

The weighted path in `factor_table` changes two other things, as #69's `floored_weight_*` rows did:
- The effective count `n` becomes the sum of the weights. That sum feeds both the `MIN_SCORED` gate and the `n / (n + SHRINK)` shrink. With the cap, `n` falls in bands dominated by floored strata. Without the cap, widen above 1 raises it.
- The quantile method switches from numpy's linear default to `inverted_cdf`.

Neither side effect was isolated. Capped and raw print the same coverage everywhere on GA360 and Criteo, but they rebuild different ranges (5,507 against 5,855 GA360 ranges differ from the logged ones), so the weights do move the factor.

- **GA360.** It lifts 30-day ages 0 to 4 into the band late (late-half table above). It also lifts 30-day ages 5 to 13 to 84.9–85.8 late, which is where the 4 / 7 leavers come from. On the full sample, 5 strata in band under #29 leave the band: 30-day ages 5, 6, 7 and 12, and 7-day age 1 at 85.6. In-band strata go from 10 to 7 of 75 against pooled, which also has 2 strata entering the band. Against #29's 11 of 75, 5 leave and 1 enters.
- **Criteo.** It passes the columns: 0 leavers, and 7 to 8 strata in band late. But it moves coverage the wrong way. Late age 0 goes from 78.3 to 77.8, and late ages 1 to 4 go from 81.4, 82.8, 84.3, 85.6 to 80.4, 81.7, 82.8, 83.2.

### (b) Age cutoff per horizon

The variant is #29's shape, a stratum's own factor shrunk toward the pooled one at k = 300, applied to seen strata up to age K, with K set per horizon. The 30-day and 7-day analyses fit their factors separately. So a per-horizon pair gives exactly the single-K results for each horizon: the 30-day half matches the 30-day K run, and the 7-day half matches the 7-day K run. The table shows this. Every pair passes or fails on the same strata as its parts.

- At 30 days, any K from 1 to 4 adds no leaver, and K = 6 or 9 adds 30-day ages 6 to 9.
- At 7 days, any K above 0 takes 7-day age 1 from 83.7 to 86.0 on the full sample. That is the failure recorded above for `age04_seen_shrunk_300`.
- GA360 7-day ages 1 to 4 sit at 81.1, 85.0, 89.5 and 93.2 in the late half under #29. None is below the band, so the 7-day horizon has nothing to restore.
- The passing pairs combine these two known results. Under 30d K = 4 and 7d K = 0, late 30-day ages 0 to 4 are 77.1 [73.4, 80.7], 76.8 [73.3, 80.3], 79.0 [75.9, 82.3], 80.3 [77.3, 83.2] and 81.8 [78.7, 84.8]. The early half has 80.5, 81.9, 82.6, 84.1 and 84.9. So the young ages are back inside the band, but not back to the early level, and the intervals for ages 0 and 1 reach below 75.
- Criteo has no 30-day horizon. With K = 0 at 7 days the rule is #29 there, with 0 logged-range mismatches. Its late ages 0 to 4 stay at 81.8, 81.4, 82.8, 84.3 and 85.6 (age 4 is above the band under pooled as well). The Criteo columns therefore test nothing about the cutoff.

### What this leaves

- Nothing tested here, in #69 above or in #29 widens GA360 30-day ages 1 to 4 without either moving ages 5 to 13 or 7-day age 1, except a 30-day-only cutoff. That cutoff was chosen on this sample.
- The cutoff cannot be chosen out of sample on this data. The pooled rule does not drift in the early half, so every K keeps the early half in band. Only GA360 has a 30-day horizon. Testing it needs another 30-day source, or GA360 data after 1 Aug 2017.
- Not tried: weight functions other than capped and raw widen, a cutoff of age 5 on its own, and a rerun of GA4 and Conjura.

### Reproduce

1. Replay both datasets into scratch warehouses. The GA360 source opens read-only.
   - `python scripts/replay_ga360.py --source data/warehouse.duckdb --scratch <scratch>/ga360.duckdb --out <scratch>/ga360.json` (52 minutes here)
   - `python scripts/replay_criteo.py --derived data/derived --warehouse <scratch>/criteo.duckdb --out <scratch>/criteo.json` (13 minutes here)
2. `python scripts/size_factor_bakeoff.py <scratch>/ga360.duckdb --cache <scratch>/ga360_scored.parquet --name GA360 --workers 4 --reference age0_seen_shrunk_300 --boot 2000 --seed 0 --variants none,drop_floored,age0_seen_shrunk_300,widen_weight_capped,widen_weight_raw,age0_seen_shrunk_300_widen_weight_capped,age01_seen_shrunk_300,age02_seen_shrunk_300,age03_seen_shrunk_300,age04_seen_shrunk_300,age06_seen_shrunk_300,age09_seen_shrunk_300,age04_30d_age00_7d_seen_shrunk_300,age02_30d_age00_7d_seen_shrunk_300,age04_30d_age01_7d_seen_shrunk_300,age02_30d_age01_7d_seen_shrunk_300`. Run the same for Criteo with its warehouse and cache.

The command prints every number in this section:
- **The halves table.** In band, below and leave, early / late, where leave is against `shipped`, the pooled rule.
- **"Corrected coverage by seen age, early / late half".** Ages 0 to 13 per horizon.
- **The day-bootstrap intervals.** These are for late-half ages 0 to 4. The method resamples the late half's as-of days with replacement, 2,000 times with seed 0, for each (horizon, age).
- **"Strata in band under age0_seen_shrunk_300 that leave it, full sample".** This is the in-to-out against #29.

The first table's own "in to out" column is against pooled, not #29.

## Recheck from the committed per-day files (13 Dec 2026)

Issue #63 is still open, so this rechecks the verdict from `docs/findings/pooled-drift-63/pooled-factor-by-day-*.csv` alone, with no new replay. Each series is split at its median as-of day. Values are the mean of the daily pooled factor, early / late, and the mean floored share of scores.

| Dataset, band | Factor | Floored share | Factor without floored strata |
|---|---|---|---|
| GA360 30d, 5-25 | 0.569 / 0.726 | 0.07 / 0.55 | 0.634 / 1.247 |
| GA360 30d, 25-100 | 1.981 / 3.370 | 0.08 / 0.55 | 1.958 / 2.989 |
| GA360 30d, 1-5 | 0.032 / 0.002 | 0.08 / 0.57 | 0.033 / 0.006 |
| GA360 30d, under 1 | 0.019 / 0.001 | 0.00 / 0.77 | 0.019 / 0.003 |
| Criteo 7d, 5-25 | 0.914 / 1.234 | 0.31 / 0.18 | 1.233 / 1.334 |
| Criteo 7d, 25-100 | 3.615 / 2.658 | 0.29 / 0.17 | 3.013 / 2.261 |

- The factor does not fall with the floored share in the band that carries most age-0 scores. In GA360 30-day 5-25 it rises from 0.57 to 0.73 while the floored share goes from 0.07 to 0.55. The gap is in the unfloored fit, which rises to 1.25. That gap is the dilution the note describes: floored strata add near-zero ratios and pull the pooled quantile below the unfloored one.
- Criteo's floored share falls (0.31 to 0.18) while its large-band factors fall too (3.6 to 2.7). Dropping floored strata does not change the direction (3.0 to 2.3). The floor does not explain Criteo.
- This agrees with the verdict above and with the earlier tests: dropping floored strata removes the GA360 30-day drift (78.5 / 78.0) and leaves Criteo's (78.8 late).

Verdict, unchanged: the floor hypothesis holds for GA360 30-day ages 0 to 4 (as dilution, not a plain pull-down) and fails for Criteo. No fix is small and clean, so none ships. The next step is a second 30-day source, or GA360 after 1 Aug 2017, to choose an age cutoff out of sample.
