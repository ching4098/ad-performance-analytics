# Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)

Every engine claim so far rested on Criteo. This replays 92 days of the Google Merchandise Store GA4 sample through the same engine, unchanged (`src/adperf/engine/` is untouched on this branch), fed one daily upload at a time. Criteo is an ad network's click log with spend. GA4 is a shop's own analytics, with no spend and no impressions, six first-touch channels, and about 4,500 purchases in total.

Reproduce with `python scripts/replay_ga4.py` (reads `data/warehouse.duckdb` read-only, writes a scratch warehouse and `logs/an/replay_ga4.json`). Takes about one minute.

## Answer

Pass/fail rules were fixed before the first run (they are in the script's docstring):

- **Honest ranges.** Corrected 80% coverage within 5 points of 80% at every age with at least 100 scored forecasts.
- **Beats baselines.** Volume-weighted error of the corrected forecast below both baselines at ages 0 to 3, and no more than 1 point above either at ages 4 to 6.
- **Self-correction.** Calibration acts, and where it acts the corrected coverage is closer to 80% than the raw coverage.

| Claim from Criteo | Holds on GA4? | Evidence |
|---|---|---|
| Ranges are honest after self-correction | **No, in the safe direction.** They are too wide. | Corrected coverage is 87.1% to 92.9% at ages 0 to 5 (n 317 to 354 each) and 83.3% at age 6. Only age 6 is inside the 75% to 85% band. Criteo was 75.4% to 79.5%. |
| Beats simple baselines on volume-weighted error | **Only on young forecasts.** | Beats "seen so far" at ages 0 to 2 (23.5% vs 30.9%, 16.3% vs 19.8%, 13.5% vs 14.7%). Loses to it at ages 3 to 6 (for example 10.1% vs 8.7% at age 4, 3.5% vs 2.2% at age 6). Ties the pooled curve everywhere. |
| Self-correction fixes the ranges | **Partly.** It moved coverage toward 80% at 6 of 7 ages, and did not reach it. | On forecasts made after calibration acted: coverage 92.5% raw, 88.7% corrected. At age 0 it moved the wrong way (87.5% to 89.4%). It also removed a small upward bias in the point forecast (raw +2% to +3.6% total, corrected about 0 to +0.9%), which Criteo never needed. |

Strict reading: on the rules above, claims 1 and 2 fail and claim 3 fails at one age out of seven. The engine is not wrong in a dangerous way. Its total is unbiased (within 1.2% at every age, against 31% too low for "seen so far" at age 0), and its ranges are too cautious, not too optimistic. But the Criteo scorecard does not carry over to a small shop's data as it stands.

The cause is cell size, not the data source. Median conversions per scored channel-day is 5. At that size, counts are lumpy, and the interval and the absolute-error baseline both behave differently from large cells. Detail below.

## Method

- **Entity.** First-touch channel, using the `CHANNEL` mapping in `scripts/ga4.py`: paid search, organic search, direct, referral, other, deleted.
- **Breakdown.** `device_category` of the user's first event (the engine's `device` dimension).
- **Cohort day t.** The day a user was first seen in the sample (their earliest event).
- **`clicks`** = new users acquired on cohort day t in that channel and device.
- **`conversions`** = distinct transactions by those users, credited to day t, counted only if they happened by the upload day d. Duplicate purchase events with one `transaction_id` count once (5,692 purchase events, 4,475 transactions). **`conversion_value`** is the revenue of the same transactions ($309k, below the $362k of `ga4.py` because duplicates are removed).
- **Spend and impressions** are null.
- **Replay.** For each of 92 upload days (1 Nov 2020 to 31 Jan 2021), the upload restates cohort days d-7 to d in two cuts, channel totals and channel by device, exactly as `scripts/replay_criteo.py` does. The engine ingests the day, then runs as of that day. Horizon is the engine's default, conversions by day 7 after the cohort day.
- **Scoring** is the engine's own (`engine.track_record`). The diagnostics in this note are computed separately from the source data and the logged forecasts, and reproduce the engine's counts and coverage exactly (2,382 scored forecasts).

## Scorecard beside Criteo

Delay forecast, target = conversions by day 7. Age = days since the cohort day when the forecast was made. Error = absolute percentage error. "Seen" = the seen-so-far baseline.

| Age | n scored (Criteo / GA4) | Coverage raw (Criteo / GA4) | Coverage corrected (Criteo / GA4) | Median error engine / seen / pooled, Criteo | Same, GA4 | Weighted error engine / seen / pooled, Criteo | Same, GA4 |
|---|---|---|---|---|---|---|---|
| 0 d | 7,412 / 317 | 81.4% / 85.5% | 79.1% / 87.1% | 31.9 / 40.0 / 44.0 | 29.0 / 22.2 / 27.0 | 16.8 / 40.5 / 37.6 | 23.4 / 30.9 / 23.4 |
| 1 d | 8,433 / 326 | 82.3% / 90.8% | 79.0% / 88.3% | 28.2 / 25.0 / 34.2 | 20.6 / 9.6 / 25.9 | 13.2 / 29.5 / 25.2 | 16.3 / 19.8 / 17.0 |
| 2 d | 9,272 / 334 | 85.5% / 92.8% | 78.9% / 90.1% | 23.3 / 14.2 / 28.4 | 15.7 / 0.0 / 19.5 | 10.9 / 22.3 / 18.6 | 13.5 / 14.7 / 14.4 |
| 3 d | 10,016 / 343 | 85.4% / 91.3% | 78.9% / 89.2% | 17.1 / 4.4 / 19.6 | 11.6 / 0.0 / 14.5 | 9.1 / 16.6 / 13.9 | 11.7 / 11.2 / 12.7 |
| 4 d | 10,687 / 348 | 86.8% / 94.0% | 79.5% / 89.9% | 11.9 / 0.0 / 12.9 | 8.7 / 0.0 / 11.1 | 6.9 / 11.5 / 9.8 | 10.1 / 8.7 / 10.8 |
| 5 d | 11,378 / 354 | 88.8% / 94.1% | 78.5% / 92.9% | 7.5 / 0.0 / 7.9 | 5.6 / 0.0 / 6.5 | 4.9 / 7.4 / 6.5 | 7.1 / 5.4 / 7.4 |
| 6 d | 12,034 / 360 | 91.5% / 95.3% | 75.4% / 83.3% | 3.6 / 0.0 / 3.8 | 2.1 / 0.0 / 2.8 | 3.0 / 3.6 / 3.6 | 3.5 / 2.2 / 3.8 |

The engine's raw-forecast weighted error on GA4 is 23.5, 16.6, 14.5, 12.8, 11.0, 7.5, 3.8 (not shown; within 1.5 points of corrected at every age).

| Other measure | Criteo | GA4 |
|---|---|---|
| First day the forecast ran | day 7 | day 20 |
| Day calibration first acted (age 6 ... age 0) | 8 ... 14 | 24 ... 30 |
| Forecasts logged | not reported in the Criteo note | 2,495 (2,382 scored) |
| Segment-ranking answers | 130,144 | 1,440 (18 a day: 6 channels x 3 devices) |
| Ranking answers flagged THIN | 85% | 53% (762) |
| Recommendations that passed | 53 | 31, all between day 18 and day 43, none after |
| Rerun of the last day logged | nothing new | nothing new |
| Slowest day | about 17 s | 1.6 s |

## What the numbers are, and what limits them

**Ranges are too wide, and only on average.**
- Coverage rises with how small the cell is (corrected): 92% for cells that ended with 1 to 2 conversions, 90% for 3 to 5, 89% for 6 to 10, 86% for 11 to 25, and **78% for cells above 25**. At age 0, raw coverage is 100% for 1 to 2 conversions and 56% for cells above 25 (n = 16).
- So the engine's single calibration knob per age averages an over-wide interval on small cells with an under-wide one on the largest. The big cells are the ones that carry the volume.
- Likely mechanism (inferred, not tested): a count that is already seen cannot fall, so the lower bound sits at the seen count. When the later increment is zero, which is common at five conversions, the actual lands on that bound and counts as covered. The spread is also fitted on cells with at least 20 conversions, then applied to cells that mostly have fewer.
- n per age is about 330. At 80% true coverage, noise alone is about 2 points. The 7 to 13 point excess is not noise. But forecasts for the same channel and neighbouring days are correlated, so the effective n is smaller.

**Why the engine loses to "seen so far" from age 3.**
- The engine forecasts the mean, so its total is right (within 1.2% at every age). "Seen so far" is badly biased low (31% at age 0, 2% at age 6).
- Absolute error rewards the median, not the mean. With five conversions a cell usually gains zero or one more by day 7, so adding nothing is often exactly right. A mean forecast adds a fraction, which is never exactly right.
- The same shape shows in the medians (naive 0.0% from age 2). On Criteo it showed in the medians only. Here it reaches the volume-weighted error because few cells are large: only 16 of 317 age-0 cells ended above 25 conversions.
- Where cells are large, the engine wins. For age-0 cells above 10 conversions it beats "seen so far" by 10 to 19 points of weighted error (22% vs 33%, 21% vs 40%). Summed over channels, its total is within 1.2% of the truth and the baseline's is 31% to 2% low.
- Against the pooled curve the engine ties: it differs by 0.1 to 1.0 points at every age. With six channels that behave alike, the per-channel adjustment has nothing to add. That is a limit of this data (six similar channels), and the engine's shrinkage handles it correctly by staying close to pooled.

**Self-correction.**
- It started late. Calibration waits for 20 scored forecasts per age group, and forecasts here are about 24 to 40 a day across all ages (Criteo scored thousands a day), so it first acted on day 24 to 30. Only 2,116 of 2,382 scored forecasts were made after it acted.
- Where it acted, it did reduce error: weighted error 11.4% vs 12.0% for the raw forecast, and the upward bias in the raw point forecast shrank from +2% to +3.6% to under 1%. On Criteo the raw forecast had no bias, so this is a second kind of self-correction the engine delivered.
- It narrowed coverage at 6 of 7 ages (age 6: 95.0% to 82.2%), and moved age 0 from 87.5% to 89.4%. It cannot fix size-dependent coverage, since it has one adjustment per age.

**Ranking and recommendations.** 53% thin against 85%, because six channels over three devices are 18 well-fed cells rather than 130,000 sparse ones. Only 31 recommendations passed, all on days 18 to 43. After day 43 the non-overlapping-interval rule never passed again (measured). Why is not established. A guess is that early on, a few large early differences between channels cleared the rule, and a longer window pulled them together. The engine needs 100 conversions before it will rank at all, and that took until day 12.

**Zero conversions so far.** The engine skips these cells and the scorecard never measures them. Here that skipped 31 of 410 channel-days at age 0 (7.6%), carrying 51 of 3,231 final conversions (1.6%). At age 6 it skips 4 channel-days. This is small, because the forecast is at channel level and six channels almost always have something. It would be large for one-channel-per-product shops or the device cut, which is never forecast (only the total cut is).

## Other limits on this comparison

- **One shop, one holiday season, 92 days.** Forecasts exist for only 72 of them (day 20 on).
- **Obfuscated data.** Google altered it, so channel and device mixes are not trustworthy as product facts. This replay uses only timing and counts, which survive better.
- **First touch only.** "Conversions" are purchases by users that channel first brought in, so a paid click closing an organic user's sale is credited to organic. This is a cohort conversion curve, not ad attribution. Delay is measured from the first visit, not from a click, so it is also not the same quantity as Criteo's click-to-conversion delay.
- **"Clicks" are new users.** Some are not new: 337 of the 2,365 users first seen on 1 November had an earlier first-touch time. That inflates the first cohort slightly and is too small to matter after day 1.
- **The delay curve is fairly stable across the window.** Of the conversions that arrived within 7 days, 70%, 66% and 71% arrived on cohort day itself for November, December and January cohorts. So drift does not explain the results.
- **No engine analysis uses revenue.** `conversion_value` was ingested and then ignored.
- **Cell size is the main driver, so this compares small shop to large network more than GA4 to Criteo.** A way to separate the two would be to subsample Criteo down to about 5 conversions per cell. That was not done here.

## What the engine could not do with this data

- **No spend means no cost per conversion, and the engine does not say so.** `engine.capabilities` reports both analyses as supported and nothing unmet, because neither analysis lists spend as a requirement. The delay forecast writes a cost step with spend 0, so `explain` produces "the day's cost per conversion is 0.00, not the 0.00 it shows today." That sentence is wrong, not empty. This is an engine defect, reported here and not fixed (engine files were off limits).
- No spend pacing, no CTR, no CPA, and no cost-based ranking. The ranking ran on conversion rate (conversions per new user), which is the one metric these columns allow.
- Before day 20 the capability check says (as designed) that it needs dates re-uploaded 7+ days after delivery with 200+ conversions. Ranking needs 100 conversions and was unavailable until day 12.
- The device cut is only used for ranking. Forecasts are channel totals.

## What this means for the product

1. **Do not market the Criteo scorecard as a general result.** Claim what was shown: an unbiased total, and ranges that are honest on average. For a small account, expect ranges that run wide on small cells and tight on large ones.
2. **Calibrate by cell size, not just by age.** One adjustment per age cannot fix coverage that runs from 92% on small cells to 78% on large ones. This is the most actionable engine change this replay found. It needs a scored-forecast grouping by size, and enough forecasts to fit it.
3. **Show a total, and let small cells fall back to "seen so far".** On small cells the absolute-error baseline wins and the engine's ranges are too wide to be useful. A rule such as "forecast channel-level totals, show counts for cells under about 10" fits both datasets.
4. **Small accounts calibrate slowly.** Day 24 to 30 here, against day 8 to 14. The product should show that a track record is still too short to act on, instead of presenting calibrated ranges as established.
5. **Make capabilities honest about missing columns.** If spend is null, the engine should say cost analyses are unavailable, and must not print a zero cost per conversion. Fix it before any real account without spend is uploaded.
6. **A first-touch cohort curve is a valid input.** The engine ran end to end on a dataset it was never built around, in a different shape (cohort days as dates, new users as clicks), with no leakage and no failures. That supports a "bring any daily export" product.

## Correction, 10 Dec 2026: 882 purchases were missing

`load_events` deduplicated purchases with `partition by coalesce(transaction_id, user || ts)`. The id `(not set)` is a string, not null, so all 883 purchase events carrying it fell into one partition and counted as one conversion. This replay therefore saw 4,475 conversions and about $309k of value. With the fix, an empty or `(not set)` id counts once per user and timestamp, as a missing id always did. That gives **5,357 conversions and $339,457**. The bug was found in `2026-12-revenue-totals.md`.

Both versions were rerun on today's engine (main at 7397265, `python scripts/replay_ga4.py`, 91 days). The scorecards above came from the November engine, so they differ from both columns here.

| Stratum (n before → after) | Corrected coverage | Weighted error: engine / seen so far |
|---|---|---|
| Campaign totals (390 → 390) | 79.0% → 75.6% | 7.9% / 13.7% → 8.2% / 13.9% |
| 7-day, age 0 (317 → 367) | 70.3% → 69.2% | 24.1% / 30.9% → 23.7% / 31.3% |
| 7-day, age 1 (326 → 377) | 81.9% → 75.1% | 16.6% / 19.8% → 16.7% / 19.9% |
| 7-day, age 2 (334 → 386) | 86.5% → 80.1% | 13.9% / 14.7% → 13.9% / 15.0% |
| 7-day, age 3 (343 → 395) | 86.9% → 81.8% | 12.0% / 11.2% → 11.7% / 11.5% |
| 7-day, age 4 (348 → 401) | 90.2% → 83.3% | 10.3% / 8.7% → 10.1% / 9.0% |
| 7-day, age 6 (360 → 415) | 96.9% → 96.4% | 3.7% / 2.2% → 3.6% / 2.3% |
| Ranking, usable answers (571 → 681) | 66.0% → 68.9% | 59.8% → 45.2% (engine) |

- **The conclusions hold.** The engine still beats "seen so far" early and loses to it late, and the totals still beat it by about 6 points.
- **Corrected coverage of the 7-day forecast drops 5 to 7 points at ages 1 to 4.** That brings ages 2 to 4 closer to 80% and takes age 1 below it, to 75.1%.
- Totals gain a `short_history` stratum (n 54) that the extra conversions make reachable.

**Also built on the faulty loader, rerun on 11 Dec 2026:** the GA4 numbers in `2026-11-brief-and-follow-up.md`, `-calibration.md`, `-campaign-totals.md`, `-change-detection.md`, `-ranges.md`, `-segment-defaults.md`, `-two-horizons.md` and `2026-12-final-numbers.md`, plus `scripts/changes.py ga4` and `scripts/ranking_holdout.py`, which call `load_events`. Each of those files now ends with a "Correction (2026-12-11)" section giving the original and rerun figures on today's engine, and `2026-12-ranking-noise.md` has one for `ranking_holdout.py`. Their GA4 conversion counts had been low by about 16%.

- **One finding largely retracted:** the GA4 30-day forecast failure in `2026-11-two-horizons.md`. The "early November cohorts converted far later" that explained it was the loader collapsing `(not set)` purchases (first-week cohort-day share 0.05 against 0.45). The forecast still overshoots, by 1.2 to 1.3 times instead of 1.5 to 1.8. Its corrected coverage rose by 30 to 49 points at ages 0 to 2, a little over half of it from the engine.
- **One pre-set rule now fails on GA4 that passed:** the shipped campaign-total range's raw coverage in `2026-11-campaign-totals.md` (86.2% against the 75% to 85% rule, from 81.5%). Today's engine gave 89.5% with the old loader, so the engine, not the loader, moved it. The reason learned-forward was chosen no longer holds on GA4.
- **Closer to the line, still failing:** GA4 change-detection corrected coverage in `2026-11-ranges.md` (74.5% against 75%, from 63.8%). About 8 of the 10.7 points are the calibration floor fix (`2026-11-calibration-floor.md`: 63.8% to 71.8% on the old loader), not the loader.
- **Still failing, now 3 of 5 checks:** the shipped calibration on GA4 in `2026-11-calibration.md`, on the study's own rows. Totals 72.4% (330), delay under 1 98.7% and 1 to 5 89.3% fail; delay overall 82.9% and 5 to 25 75.2% pass.
- **Verdict unchanged:** `2026-11-brief-and-follow-up.md`, `2026-11-change-detection.md` (every judged GA4 line), `2026-11-segment-defaults.md` (the gate still fails), `2026-12-final-numbers.md` (GA4 still not final) and `2026-12-ranking-noise.md` (GA4 still cannot say).
- **Also carrying stale GA4 figures:** `2026-11-calibration-floor.md` (71.8% rerun to 74.5%; the "2.49 times" holiday figure was rerun on 12 Dec 2026 as 2.44, definition inferred; see `2026-11-calibration-floor.md`) and `2026-11-conjura-replay.md` (GA4 comparison column superseded). Both have a correction section.
- **Not rerun, because the code or data is gone:** `calibration_bakeoff.py`'s design comparison (the harness no longer reproduces the engine, 4,143 mismatches), the campaign-total prototype options (comonotone, in-sample, fixed rho), and any before-and-after that needs an old engine checkout.
- **Still to check:** `2026-12-holiday-forecast.md` and `2026-12-whole-number-ranges.md` also read `scripts/changes.py ga4` or the GA4 replay and were not on the original list. They were not rerun here.

**Engine drift, stated once.** Today's engine widens GA4 ranges compared with the November engine, independent of the loader. With the old loader on today's engine: campaign-total raw coverage 81.5% to 89.5%; delay-forecast corrected coverage under 1 and 1 to 5 expected conversions (the study's rows) 82.4% and 74.7% to 98.6% and 92.3%; the weighted corrected coverage in `2026-12-final-numbers.md` 78.58% to 84.20%; 30-day corrected coverage about 20 points higher. Every Criteo verdict in these findings was produced on the November engine and was not rerun on today's engine, so "Criteo is untouched" in the corrections means untouched by the loader only. This drift is not yet filed as an issue; it needs one (GA4 range coverage has drifted up; campaign-total raw coverage fails its rule; rerun the Criteo totals on today's engine and find the responsible commit).
