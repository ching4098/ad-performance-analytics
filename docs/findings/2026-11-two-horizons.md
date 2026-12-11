# Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)

The delay-horizons study concluded that the engine should show a 7-day forecast early and a 30-day forecast as the "final" number. Until this change only the 7-day forecast ran by default, and 30 days existed only as a replay option. This change makes both horizons run on every `adperf run`, labels them so a user can tell them apart, and removes the cost that made a long history slow: scores were rebuilt from all history on every run.

Reproduce (paths shortened; every warehouse is a scratch file):

- Criteo, both horizons: `python scripts/replay_criteo.py --days 60 --restate-days 30 --horizons 7,30 --cuts total --cells cells.parquet`, then `python scripts/delay_horizons.py --cells 7=cells.parquet 30=cells.parquet`.
- Criteo, 7 days only (cost comparison): the same with `--horizons 7`.
- GA4: `python scripts/replay_ga4.py --restate-days 30` (and `--restate-days 7`, the default). Both run the engine's default analyses.
- "Before" timings: the same Criteo command on commit `82767b4` (the parent of this change).

## Answer

| Question | Answer |
|---|---|
| What runs by default now? | Two delay forecasts: conversions by day 7 after delivery (the early forecast) and by day 30 (the 30-day forecast). They are separate analyses with separate keys, calibration and track records. |
| Does running both change either one? | No. On Criteo, each horizon's scorecard is identical, row for row, to the single-horizon runs in `2026-11-delay-horizons.md` (125,745 scored 7-day forecasts at 8.6% corrected volume-weighted error; 308,875 scored 30-day forecasts at 5.1%). On GA4 the 7-day scorecard is identical with and without the 30-day horizon. |
| How does a user tell them apart? | `adperf run` prints one section per analysis, for example "Conversions by day 7 after delivery (early forecast): 7 forecast(s)". Each headline says "by day 7 (early forecast; ...)" or "by day 30 (30-day forecast; ...)". On Criteo the early number is 71% to 73% of the 30-day number for the same campaign-day, so an unlabelled pair would mislead. "30-day forecast" is a placeholder for the product's word for "final" (one function, `horizon_name`). |
| What does each horizon need? | The same dates uploaded again at least H days after delivery, holding 200+ conversions in all. Until then `adperf run` and `adperf capabilities` print: "Needs the same dates uploaded again 30 or more days after delivery, holding 200+ conversions in all; the engine learns how late conversions arrive from what changed." Criteo met it on day 30 (first scored day 31), GA4 on day 37. With a 7-day upload window the 30-day forecast never runs. |
| What does running both cost? | On the 60-day Criteo replay, with the fix below: 459 s against 235 s for 7 days alone, and a 301 MB warehouse against 127 MB. Late days take 15 s to 21 s against 5.5 s. The 30-day horizon logs 2.5 times as many forecasts (308,875 against 125,745) because it re-forecasts each day 30 times. |
| What limited run time? | The scoring query. It rebuilt every outcome from every restated version of every target cell on every run: 13.5 million intermediate rows, 18 GB of intermediates and a 5.9 GB buffer peak by day 60. Repeating it in one process made it slower each time (2.4 s, then 8.4 s, 8.4 s, 12.8 s on unchanged data), which is how late replay days reached 51 s to 68 s. |
| What was fixed? | Each outcome is computed once and kept in `engine.score_memo`, keyed by a digest of every upload known on or before its resolution day and by the cut it was read from. A run computes only predictions with no matching memo row. Late Criteo days fell from 51 s to 68 s to 15 s to 21 s; the whole replay from 1,004 s to 459 s. All 434,620 logged answers are identical, values and calibration included. |
| Does the 30-day forecast hold up on GA4? | No, not in this replay. At ages 0 to 13 days it forecasts 1.45 to 1.84 times the actual total, covers 31% to 55% of outcomes against 80% nominal, and loses to "seen so far". The cause is in the data: the only cohorts old enough to teach a 30-day curve when it starts (early November) converted far later than later cohorts. A 30-day forecast learns from month-old data, so it lags any change in the delay. Detail under Results. |

## Method

**Defaults.** `ANALYSES` holds `SegmentRanking()`, `DelayForecast(horizon_days=7)` and `DelayForecast(horizon_days=30)`. `DelayForecast`'s method is unchanged. Its `title` now names the horizon, and `restated_history` states its need without "in a few days", which was wrong for 30 days.

**Presentation.** `adperf run` groups forecasts by analysis in `ANALYSES` order. A section with no forecasts prints "not available yet" and the unmet requirement. `adperf explain` derives the horizon from the estimate's own target (`resolves_on - date_from`), so it reads no delivery data, as before. `horizon_name(days)` returns "early" below 30 days and "30-day" at 30. The second string is the placeholder for the product word.

**Scores memo.** An outcome resolved on day R reads only rows known on or before R. It also depends on which cut (`''` or a breakdown) the entity is read from, and that can change when a coarser upload arrives. So a memo row is valid at as-of D when its `inputs` digest equals the digest of all `(known_at, upload_id)` pairs up to R as the ledger stands now, and its cut equals the entity's cut at D. The digest table only covers days up to D, so a row with R > D never matches, which keeps time travel exact. A backdated upload changes the digest for every R on or after its `known_at`, and the stale rows are never matched again. Rows are insert-only and content-keyed, with a primary key on `(estimate_id, inputs, cut)`. Deleting the table changes no answer.

**Criteria, set before the after-runs:**

- Exactness: the memo path gives the same scores, calibration and logged answers as a full recompute, at several as-of dates, after a time-travel run to an earlier date, after a backdated upload and after a change of cut.
- Defaults: running both horizons changes neither horizon's answers.
- Speed: late-replay days at least halve, measured in the same process conditions as before.

**Tests.** Four tests cover these behaviours, and each was checked by breaking the code:

- `test_remembered_scores_equal_a_full_recompute_on_any_day` visits as-of days 25, 12, 18, 9 and 25 again. On each day it compares `track_record` against a recompute with the memo emptied, and re-runs `run` (same answer ids means the same calibration). It then makes a backdated upload and compares again. Dropping the digest condition fails it. Letting the digest table run past D fails it.
- `test_remembered_scores_follow_a_change_of_cut` has a campaign uploaded by device only, then by totals. Dropping the cut condition fails it.
- `test_an_early_and_a_30_day_forecast_run_by_default` checks that only the early forecast runs on day 20, with the 30-day message, and both run on day 34. It also checks that the 30-day point is above the 7-day point for the same day.
- `test_run_and_explain_tell_the_early_forecast_from_the_30_day_one` is a golden test on `adperf run` and `adperf explain` text (`tests/fixtures/two_horizons.txt`). Removing the 30-day default fails both of the last two tests.

The no-leak test passes unchanged. The suite has 99 tests and ruff is clean.

## Results: run time

Criteo, days 0 to 60, restate window 30, campaign totals only. Seconds per replay day (ingest plus `run`):

| Day | Before fix, both horizons | After fix, both horizons | After fix, 7 days only |
|---|---|---|---|
| 10 | 1.7 | 1.4 | 1.1 |
| 20 | 5.6 | 3.0 | 2.5 |
| 30 | 9.1 | 9.6 | 4.0 |
| 40 | 14.3 | 8.7 | 4.2 |
| 45 | 19.9 | 9.9 | 5.4 |
| 50 | 29.1 | 10.2 | 5.4 |
| 53 | 54.6 | 15.6 | 5.5 |
| 55 | 53.4 | 16.5 | 5.4 |
| 58 | 67.8 | 20.8 | 5.6 |
| 60 | 51.1 | 15.0 | 5.6 |
| Total | 1,004 s | 459 s | 235 s |
| Warehouse | 274 MB | 301 MB | 127 MB |

The full replays ran one at a time on a 16-thread machine shared with other jobs. They are single runs, so the per-day figures carry that noise; the controlled comparison is below.

**Controlled comparison.** Each warehouse was cut back to day 50 and replayed for days 51 to 56 in one process on a quiet machine, timing each stage with cProfile:

| Day | Before: run (scores) | Before, CHECKPOINT after each day | After: run (scores) |
|---|---|---|---|
| 51 | 14.0 s (5.6) | 15.3 s (7.0) | 11.9 s (4.4) |
| 52 | 22.0 s (11.9) | 21.4 s (11.7) | 12.2 s (4.7) |
| 53 | 27.4 s (14.2) | 21.2 s (12.2) | 12.4 s (4.6) |
| 54 | 30.8 s (15.4) | 20.2 s (12.4) | 12.9 s (5.1) |
| 55 | 32.3 s (18.8) | 20.2 s (12.4) | 12.5 s (4.8) |
| 56 | 37.8 s (23.3) | 21.4 s (13.5) | 12.7 s (5.0) |

Before the fix, each day was slower than the last by much more than the 3% growth in data. A checkpoint flattened the curve but left each day near 20 s. After the fix the run time is flat at 12 s. The same heavy query, run four times on unchanged data in one process, took 2.4 s, 8.4 s, 8.4 s and 12.8 s. Opening a new connection did not help. Fetching the same 434k rows four times stayed at 1.1 s, so the slowdown is in executing the large query, not in moving its result.

**What limits it now.** At day 60 with a warm memo, the memo SQL takes 0.2 s and does not slow on repeat. The remaining run time is linear in history:

- About 4.7 s to turn 434k scored forecasts into Python `Score` objects.
- About 2 s in `calibrate`, a Python loop over the same scores.
- About 3 s in `restatements`. It runs three times, twice over the same 60-day window: once for the data profile, once for the 30-day forecast.
- About 1.5 s for the data profile.

These are the next limiters, in that order. They were left alone because a vectorised `calibrate` can change calibration values in the last bit. That would change estimate ids and raise a false backfill-drift warning when a user re-runs an old day.

**Exactness on the full replay.** The before and after warehouses hold the same 434,620 estimate rows, with equal ids, points, ranges and calibration columns (an `EXCEPT` in both directions is empty). The two scorecards (74 rows) and the "calibration first acted" days are equal.

## Results: forecasts per horizon

### Criteo

Days with at least one conversion seen. Error is volume-weighted APE. "Old" is the seen/share forecast kept as the `own_curve` baseline.

| Horizon | Age (days) | n | Cov raw | Cov corr | wAPE corr / raw / naive / pooled / old |
|---|---|---|---|---|---|
| 7 | 0 | 10,378 | 78.2% | 80.9% | 13.5% / 13.3% / 40.9% / 37.7% / 17.1% |
| 7 | 1 | 11,650 | 81.6% | 81.8% | 11.5% / 11.3% / 29.9% / 25.3% / 13.5% |
| 7 | 2 | 12,608 | 83.9% | 82.0% | 9.9% / 9.8% / 22.7% / 18.7% / 11.2% |
| 7 | 3-6 | 58,046 | 88.7% | 80.9% | 5.6% / 5.5% / 9.8% / 8.4% / 6.0% |
| 30 | 0 | 411 | 62.3% | 62.3% | 19.2% / 19.2% / 57.1% / 49.6% / 24.2% |
| 30 | 1 | 908 | 65.3% | 65.3% | 17.2% / 17.2% / 49.2% / 39.3% / 20.8% |
| 30 | 2 | 1,406 | 67.3% | 67.3% | 15.4% / 15.4% / 43.6% / 32.6% / 18.8% |
| 30 | 3-6 | 11,012 | 72.9% | 72.9% | 12.7% / 12.7% / 33.0% / 22.9% / 14.3% |
| 30 | 7-13 | 40,676 | 80.5% | 80.5% | 8.9% / 8.9% / 19.6% / 13.2% / 9.6% |
| 30 | 14-29 | 198,804 | 90.1% | 83.3% | 3.4% / 3.5% / 5.3% / 4.2% / 3.6% |

Days with nothing seen yet:

| Horizon | Age (days) | n | Outcome sum | Cov corr | Sum ratio corr / raw | Campaign APE corr / naive |
|---|---|---|---|---|---|---|
| 7 | 0 | 5,585 | 4,714 | 79.4% | 0.83 / 0.92 | 50.0% / 100% |
| 7 | 1 | 4,982 | 2,733 | 81.5% | 0.80 / 0.88 | 55.7% / 100% |
| 7 | 2 | 4,694 | 1,784 | 82.6% | 0.78 / 0.85 | 63.5% / 100% |
| 7 | 3-6 | 17,802 | 2,814 | 85.0% | 0.73 / 0.77 | 74.5% / 100% |
| 30 | 0 | 245 | 381 | 64.9% | 1.08 / 1.08 | 96.3% / 100% |
| 30 | 1 | 404 | 403 | 69.6% | 1.18 / 1.18 | 102.4% / 100% |
| 30 | 2 | 565 | 496 | 71.7% | 1.07 / 1.07 | 99.9% / 100% |
| 30 | 3-6 | 3,516 | 2,045 | 79.6% | 1.09 / 1.09 | 103.6% / 100% |
| 30 | 7-13 | 10,382 | 2,873 | 86.8% | 1.19 / 1.19 | 115.4% / 100% |
| 30 | 14-29 | 40,546 | 2,876 | 91.9% | 1.01 / 1.02 | 113.7% / 100% |

These equal the single-horizon tables in `2026-11-delay-horizons.md` to the last digit. The explanations given there still apply. In particular, 30-day coverage at young ages (62% to 73%) is a limit of 31 click days: few young 30-day forecasts are scored, and none is scored early enough for calibration to correct them.

**Timeline.** The 7-day forecast first ran on day 7, was first scored on day 8, and calibration first changed one on day 8. For the 30-day forecast these were days 30, 31 and 31. Calibration first acted on the 30-day strata between day 31 (age 29) and day 45 (age 15). Ages 0 to 14 were never corrected in this replay.

**Early against 30-day, same campaign-day.** Summed over campaign-days forecast by both, the early forecast is 71.1% of the 30-day forecast at age 0, rising to 73.2% at age 6. This matches the 74% of final conversions a 7-day target holds. The pairs exist only from day 30 on, when clicks have stopped, so they cover days 24 to 30.

### GA4

Restate window 30, 92 upload days. Totals are aggregated exactly from per-stratum rows (sum of absolute error = wAPE × actual sum). Coverage is weighted by n.

| Horizon | Seen so far | Age (days) | n | Outcome sum | Cov raw | Cov corr | wAPE corr / raw / naive / pooled / old | Sum ratio corr / raw |
|---|---|---|---|---|---|---|---|---|
| 7 | 1+ | 0 | 317 | 2,712 | 88.6% | 82.0% | 23.2% / 23.4% / 30.9% / 23.4% / 23.5% | 1.00 / 1.01 |
| 7 | 1+ | 1 | 326 | 2,753 | 92.6% | 77.6% | 16.2% / 16.3% / 19.8% / 17.0% / 16.6% | 1.01 / 1.02 |
| 7 | 1+ | 2 | 334 | 2,792 | 94.3% | 83.2% | 13.7% / 14.2% / 14.7% / 14.4% / 14.5% | 1.01 / 1.03 |
| 7 | 1+ | 3-6 | 1,405 | 11,766 | 95.1% | 81.6% | 8.1% / 8.6% / 6.8% / 8.6% / 8.7% | 1.01 / 1.02 |
| 7 | zero | 0-6 | 474 | 44 | 96.4% | 90.9% | (single days mostly end at 0) | 1.15 to 2.33 |
| 30 | 1+ | 0 | 121 | 1,257 | 40.5% | 40.5% | 68.7% / 68.7% / 40.7% / 222.5% / 243.7% | 1.66 / 1.66 |
| 30 | 1+ | 1 | 129 | 1,343 | 35.7% | 35.7% | 78.5% / 78.5% / 29.7% / 240.3% / 262.1% | 1.77 / 1.77 |
| 30 | 1+ | 2 | 135 | 1,380 | 31.1% | 31.1% | 85.1% / 85.1% / 24.6% / 217.9% / 233.1% | 1.84 / 1.84 |
| 30 | 1+ | 3-6 | 609 | 6,377 | 34.2% | 36.6% | 76.8% / 77.1% / 17.6% / 162.5% / 174.9% | 1.75 / 1.76 |
| 30 | 1+ | 7-13 | 1,297 | 14,405 | 52.4% | 55.4% | 47.3% / 49.5% / 10.0% / 79.5% / 80.9% | 1.45 / 1.48 |
| 30 | 1+ | 14-29 | 4,059 | 45,742 | 91.1% | 87.2% | 9.3% / 12.4% / 3.6% / 15.1% / 14.9% | 1.06 / 1.11 |
| 30 | zero | 0-29 | 760 | 109 | 95.8% | 95.1% | (single days mostly end at 0) | 1.49 to 3.76 |

The GA4 7-day rows are the same in the runs with restate windows 7 and 30. They differ from `2026-11-ga4-replay.md` because that study ran before round two (credibility method, zero-so-far strata), not because of this change.

**Why the GA4 30-day forecast overshoots.** A 30-day forecast can only learn from cohort days that are already 30 days old. When it first runs (day 37), those are the cohorts of early November. Their delay was very different from later cohorts', measured from the replay's own uploads:

| Cohort week | Share of the 30-day count seen on the cohort day | Seen by day 7 |
|---|---|---|
| 2 Nov | 0.05 | 0.10 |
| 9 Nov | 0.35 | 0.59 |
| 16 Nov | 0.47 | 0.67 |
| 23 Nov to 28 Dec | 0.56 to 0.66 | 0.76 to 0.91 |

The curve learned from early November says little arrives on the day, so a recent day's count is scaled up by about 1.7. The 7-day forecast learns from week-old cohorts and had moved past them by the time it was scored. Self-correction would pull the 30-day bias down. But a forecast made at age a is scored 30 - a days later, and a stratum needs 20 scored forecasts. In this 92-day sample calibration first acted on the 30-day strata for ages 29 down to 7 between days 41 and 63. At ages 0 to 2 it never acted: raw and corrected coverage are equal. Whether early November is a tracking artefact of the GA4 sample or a real change in buying is not settled here. Either way it shows a property of any long horizon: it lags a change in delay by at least its own length.

## Limits

- One Criteo replay with 31 click days, and one GA4 replay of 92 days. GA4 scores 30-day forecasts only for cohort days 37 to 61.
- Criteo replays used the campaign-total cut only, as in the horizons study, so segment ranking did not run. The GA4 replays ran every default analysis.
- Timings come from single runs on a shared machine. The controlled tail replay is the comparison to trust. The full-replay totals agree with it in direction and roughly in size.
- The memo writes on every `scores` call, including from `track_record`. The engine can no longer score on a read-only connection. No current caller does that.
- The memo digest covers every upload of every account known on or before R. One backdated upload invalidates every memo row resolved on or after its `known_at`, for all accounts. The next run recomputes those rows, which is correct but costs one full recompute.
- Rows loaded before the engine (no `upload_id`) are identified by source file name and load date. Two different files with the same name, loaded on the same day, would share a digest entry. This is the same identity `snapshot_id` already uses.

## Product decisions left open

1. **The word for "final".** The placeholder is "30-day forecast", produced by `horizon_name`. Evidence for the decision: on Criteo the 30-day forecast is the better forecast once scored (5.1% error against 8.6%), but it has no track record until day 31 and full self-correction only by day 45. On GA4 it was badly wrong for its first weeks. "Final" may over-promise for a number that new accounts cannot yet check.
2. **Whether users must re-export the last 30 days on every upload.** The 30-day forecast runs only after some dates are re-uploaded 30 or more days after delivery, with 200+ conversions. It is scored only by an upload that re-includes the target date 30 days on. With the GA4 default 7-day window it never ran. Re-exporting 30 days also roughly quadruples rows per upload against an 8-day window: the Criteo warehouse is 274 to 301 MB at 30 days against 127 MB at 7 days, memo included.
3. **When to show the 30-day forecast.** This change shows it as soon as its requirement holds. The GA4 result argues for showing it only after it has a track record, or with its track record beside it. `explain` already prints the track record, but `run` does not.

## Reconciliation notes

Deviations from `docs/design/engine-core.md` (not edited):

- **Outcomes are memoised in a table** (`engine.score_memo`). The design says scores are not stored, and it rejected stored scores because time travel and late uploads would need versioning and backfill. The memo needs neither. A row is used only when the digest of uploads known by its resolution day, and its cut, match the ledger as of the run date, so it cannot be stale. It is insert-only and content-keyed. Scores and calibration remain functions of the ledgers and a date.
- **`scores()` writes.** It inserts memo rows for predictions it computed. This is the first engine read path that writes.
- **Two delay analyses by default** (`horizon=7` and `horizon=30`). This answers the design's open question "Should the default horizon be 7 days?" with both. The product wording stays open.
- **`Analysis.title` is a property**, so a delay forecast's title can name its horizon.
- **The restated-history requirement message** no longer says "in a few days". It names the horizon and the 200-conversion need.
- **`adperf run` prints one section per analysis** with the unmet requirement when an analysis has no forecasts. Segment forecasts still come first, in `ANALYSES` order.
- **`adperf explain`** reads a count forecast's horizon from its own target window.
- **Scripts.** `replay_ga4.py` takes `--restate-days`. Its 7-day diagnostics read only `horizon=7`. Its table printout skips segment-ranking rows: printing them crashed on a missing `pooled_curve` baseline, an existing bug since segment forecasts were scored. `delay_horizons.py` accepts one cells file holding several horizons.

## Correction (2026-12-11): the GA4 30-day findings were mostly the loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Criteo is untouched. This section reruns `python scripts/replay_ga4.py --restate-days 30` (92 upload days, default analyses) on the fixed loader with today's engine (main at ce35829). The original ran on the engine of its day, so figures mix the loader fix and engine changes since; the cohort table below isolates the loader, because it is computed from the loader alone.

**The GA4 explanation for the 30-day forecast's failure does not survive.** The "early November cohorts converted far later" that taught the 30-day curve a delay of about 1.7 times was the loader collapsing `(not set)` purchases, which are concentrated in the first two weeks of the sample. On the fixed loader the early cohorts are only a little later than the rest. The 30-day forecast still overshoots and still loses to "seen so far" at most ages, but by 1.2 to 1.3 times, not 1.5 to 1.8. The overshoot, the cohort shift and the day the requirement is met are the loader: the old loader on today's engine reproduces the original sum ratios exactly (1.66, 1.77, 1.84, 1.75, 1.45, 1.06) and day 37. Corrected coverage at ages 0 to 2 is 70.7% to 80.0%, against 31.1% to 40.5% originally. A little over half of that gain is the engine: the old loader on today's engine already gives 59.5%, 62.0% and 59.3%.

Cohort delay, from the loader alone (share of the 30-day count, and share seen by day 7; first sample day is 1 Nov). "Original" reproduces this document's table under the old loader.

| Cohort week | Original, on the cohort day | Rerun, on the cohort day | Original, by day 7 | Rerun, by day 7 |
|---|---|---|---|---|
| 2 Nov | 0.05 | 0.45 | 0.10 | 0.63 |
| 9 Nov | 0.35 | 0.48 | 0.59 | 0.69 |
| 16 Nov | 0.47 | 0.47 | 0.67 | 0.68 |
| 23 Nov to 28 Dec | 0.56 to 0.66 | 0.56 to 0.70 | 0.76 to 0.91 | 0.77 to 0.91 |

GA4 scorecard (restate window 30, 92 upload days). Coverage is weighted by n. Weighted error is corrected / raw / seen so far / pooled curve.

| Horizon | Seen so far | Age (days) | n | Outcome sum | Cov raw | Cov corr | wAPE corr / raw / naive / pooled | Sum ratio corr / raw |
|---|---|---|---|---|---|---|---|---|
| 7 | 1+ | 0 | 367 | 3,309 | 94.0% | 69.2% | 23.7% / 23.0% / 31.3% / 22.1% | 1.03 / 1.01 |
| 7 | 1+ | 1 | 377 | 3,378 | 95.0% | 75.1% | 16.7% / 16.2% / 19.9% / 16.0% | 1.02 / 1.00 |
| 7 | 1+ | 2 | 386 | 3,446 | 95.6% | 80.1% | 13.9% / 13.3% / 15.0% / 12.7% | 1.01 / 1.00 |
| 7 | 1+ | 3-6 | 1,620 | 14,251 | 97.5% | 87.8% | 8.1% / 7.7% / 7.0% / 7.4% | 1.01 / 1.00 |
| 7 | zero | 0-6 | 484 | 60 | 99.8% | 98.1% | (single days mostly end at 0) | 1.57 / 1.72 |
| 30 | 1+ | 0 | 150 | 1,705 | 70.7% | 70.7% | 38.7% / 38.7% / 41.2% / 38.2% | 1.31 / 1.31 |
| 30 | 1+ | 1 | 158 | 1,794 | 76.6% | 76.6% | 35.9% / 35.9% / 30.8% / 37.1% | 1.32 / 1.32 |
| 30 | 1+ | 2 | 165 | 1,899 | 80.6% | 80.0% | 35.4% / 35.5% / 26.7% / 36.6% | 1.31 / 1.31 |
| 30 | 1+ | 3-6 | 724 | 8,488 | 82.9% | 75.7% | 33.4% / 34.0% / 19.1% / 35.4% | 1.31 / 1.31 |
| 30 | 1+ | 7-13 | 1,507 | 17,758 | 87.3% | 75.4% | 24.7% / 26.4% / 11.2% / 27.2% | 1.22 / 1.24 |
| 30 | 1+ | 14-29 | 4,531 | 53,536 | 99.0% | 89.6% | 8.1% / 8.9% / 4.4% / 8.8% | 1.05 / 1.06 |
| 30 | zero | 0-29 | 775 | 106 | 100.0% | 100.0% | (single days mostly end at 0) | 3.07 / 3.07 |

Original, for comparison (same columns): 30-day ages 0 to 2 covered 40.5%, 35.7% and 31.1% corrected with sum ratios 1.66, 1.77 and 1.84; ages 3 to 6, 7 to 13 and 14 to 29 covered 36.6%, 55.4% and 87.2% corrected with sum ratios 1.75, 1.45 and 1.06.

Verdicts against what the study claimed:

- **"Does running both horizons change either one? No; the GA4 7-day scorecard is identical with and without the 30-day horizon":** holds. All 14 GA4 7-day rows in the 7-day-restate run and the 30-day-restate run have equal n, coverage and error.
- **"GA4 met the 30-day requirement on day 37":** day 32 now, five days earlier. The requirement is 200 or more conversions in dates re-uploaded 30 or more days after delivery, and the fixed loader counts more of them.
- **"The 30-day forecast does not hold up on GA4: 1.45 to 1.84 times the actual, 31% to 55% coverage, loses to seen so far":** changed. At ages 0 to 13 it forecasts 1.22 to 1.32 times the actual. Corrected coverage is 70.7% to 80.0% at ages 0 to 2 and 75% at ages 3 to 13, against 80% nominal, so it under-covers by up to 10 points, not 25 to 50. A little over half of the improvement is the engine (59% to 62% at ages 0 to 2, 61% and 64% at ages 3 to 6 and 7 to 13, with the old loader on today's engine), the rest the loader. It still loses to "seen so far" at ages 1 to 13 and 14 to 29 (for example 33.4% against 19.1% at ages 3 to 6) and now wins narrowly at age 0 (38.7% against 41.2%). The honest reading is "a weak forecast with ranges that are near-honest", not "badly wrong for its first weeks".
- **"The cause is in the data: early November converted far later":** retracted for GA4. The cohort table above shows the first-week share on the cohort day is 0.45, not 0.05, once the missing purchases are counted. What remains is a smaller drift (0.45 to 0.70 on the cohort day from early November to late December), which still makes a 30-day curve lag, by less.
- **"Calibration at ages 0 to 2 never acted: raw and corrected are equal":** holds at ages 0 and 1 (70.7% and 76.6% equal), and differs by 0.6 points at age 2.
- **The Criteo results and the open product decisions** (the word "final", the re-export cadence): unaffected by the loader. Decision 3 ("show the 30-day forecast only after it has a track record, since GA4 was badly wrong") loses its GA4 evidence; Criteo's 5.1% against 8.6% error stands alone.

**Not rerun:** the Criteo rows, the "early against 30-day, same campaign-day" table, the first-acted timeline for the 30-day strata, and the row counts of the warehouses.
