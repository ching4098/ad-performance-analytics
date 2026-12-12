# Count ranges read as whole counts (6 Dec 2026)

Count outcomes are whole numbers. A corrected lower end a hair above the count already seen made an outcome equal to that count miss, and calibration reached its 80% partly that way (`2026-11-ga360-replay.md`, `2026-11-calibration-floor.md`). Rounding only the corrected end over-widened, because calibration had learned extra width from fractional raw ranges.

## Answer

A scored count forecast now logs a raw range whose ends are whole numbers (lower end rounded down, upper end rounded up), and `correct()` returns a whole-number range too. Calibration fits against that: an outcome is judged at the edge of its whole-number cell. Raw and corrected follow one rule, and the scorecard's coverage is whole-number coverage. Click rate, conversion rate and cost per conversion ranges are untouched.

| Delay forecasts, coverage read as whole counts | Before: raw | Before: corrected | After: raw | After: corrected |
|---|---|---|---|---|
| Criteo, 30 days, 93,349 forecasts | 94.7% | 94.2% (reads 81.2% as logged) | 94.7% | **90.5%** |
| GA4, 92 days, 2,856 forecasts | 97.1% | 96.7% (reads 80.3% as logged) | 97.1% | **90.4%** |
| Criteo campaign totals, 11,445 | 79.8% | 83.2% | 79.8% | **82.1%** |
| GA4 campaign totals, 390 | 89.5% | 86.9% | 89.5% | **79.5%** |

The GA4 rows of this table and of the change-detection table below were rerun on 12 Dec 2026 (see Correction at the end). Median width of the corrected range, in conversions: Criteo delay 1.56 to 2.00, GA4 delay 1.80 to 2.00, Criteo totals 7.87 to 8.00, GA4 totals 8.87 to 9.00. Raw widths grow by the snap (Criteo delay 1.65 to 2.00).

Non-count analyses: segment ranking click rate (Criteo, 101,309 forecasts) and conversion rate (GA4, 1,147) have identical coverage and widths before and after (80.3% and 75.4%). Cost per conversion in the totals moved 75.2% to 74.9% (Criteo) on the first version of this fix, because it was built from the same day forecasts. After the combined head it is built from the whole-number total range, and reads 81.5% (11,061 scored): the ranges are one step wider, so it now covers a little more than nominal.

## What the numbers say

- The pre-fix scorecard said 81.2% and 80.3%. Read as whole counts those ranges covered 94.2% and 96.7%. After the fix the scorecard and the whole-count reading agree, and the figure is 90.5% and 90.4%.
- The remaining gap to 80% is the lattice, not calibration. Delay forecasts with a corrected range one conversion wide (two whole numbers, 48% of Criteo's, 45% of GA4's) cover 94.5% and 97.4%: no whole-number range is narrower. Ranges 4 or more wide cover 83.3% (Criteo) and 77.1% (GA4), near nominal. Ranges 2 to 3 wide cover 90.2% and 88.3%.
- The rounding-down-alone result (Criteo 82% to 96.5% by stratum) came from fitting continuous widths. Fitting on the cell edge brings the strata of width 4 and up to about 80% and no further, because a whole-number range cannot shrink below one step.
- Ages 27 to 29 of the 30-day forecast with nothing seen (5.7% coverage in the GA360 replay) were not replayed here (the GA4 and Criteo runs use the 7-day horizon).

## Change detection under whole numbers (6 Dec 2026, engine-fixes head)

Replayed after the merge of the three engine fixes, both columns scored from the same ledger rows and read as whole counts (lower end floored, upper end ceiled, so the before column is the continuous range read the way a person reads it). Window 7, `noise=day`, lags 0, 3 and 7. Before is `change@3` at `87aa04e` (main), after is `change@4` at this head. Conjura: `scripts/replay_conjura.py changes --series 40 --seed 0 --lags 0,3,7`. GA4: `scripts/changes.py ga4 --step 1 --lags 0,3,7 --noises day`. Holiday weeks are the season labels of the holiday round (`2026-12-holiday-forecast.md`: Black Friday, Christmas and New Year weeks, the run-up and January).

| Replay, group | n | Whole coverage before | Whole coverage after | Median width before | Median width after |
|---|---|---|---|---|---|
| Conjura, all | 5,325 | 81.0% | 80.4% | 249 | 245 |
| Conjura, holiday weeks | 916 | 77.2% | 76.6% | 482 | 475.5 |
| Conjura, other weeks | 4,409 | 81.8% | 81.2% | 218 | 215 |
| GA4, all | 390 | 76.2% | 76.2% | 71 | 68 |
| GA4, holiday weeks | 282 | 75.9% | 75.9% | 82.5 | 81 |
| GA4, other weeks | 108 | 76.9% | 76.9% | 40.5 | 34.5 |

The GA4 rows are superseded by the 12 Dec rerun (Correction at the end); the Conjura rows are unchanged. Widths are in conversions. Raw (uncorrected) whole coverage is unchanged to the first digit: Conjura 81.7% to 81.7%, holiday 73.3% to 73.3%, GA4 85.9% to 85.9%.

- **Coverage moved 0.5 to 0.6 points down on Conjura and not at all on GA4.** The ranges are tens to hundreds of conversions wide, so snapping to whole numbers alone changes a range by under 1%, and the raw coverage did not move. The movement comes from calibration: it now fits an outcome against the edge of its whole-number cell, which removes a little of the extra width that continuous fitting had learned (Conjura median width 249 to 245; GA4 71 to 68, and 40.5 to 34.5 on its 108 other-week rows, where a few wide ranges decide the median). The holiday shortfall that the holiday round measured (77.0%) is the same shortfall, not a new one.
- **No change in kind.** The change forecast still sits below nominal 80% in holiday weeks, for the reason in `2026-12-holiday-forecast.md` (a campaign's first season has no precedent). Whole numbers neither help nor hurt it.
- **Not judged.** GA360 change coverage (source data not on hand) and the Criteo change replay were not rerun.

## Not measured

- Conjura delay forecasts do not exist (every day is uploaded once).

## Versions and tests

`delay_forecast@3`, `campaign_total@2`, `change@4`. Golden files changed in four ways only: version labels, estimate ids (a digest that includes the range), whole-number ends one step outside the old ones (for example 76 to 116 became 76 to 117), and raw coverage in three synthetic strata (75% to 78%, 78% to 89%, 67% to 70%). Tests in `tests/test_calibration.py` check that raw and corrected count ranges have whole-number ends, for the delay forecast and the next-window forecast, and that rate ranges stay fractional. Coverage and widths come from `engine.track_record` rows for the as-logged figures and from a re-read of each replay warehouse's scored forecasts (floor of the lower end, ceiling of the upper end) for the whole-number reading. The re-read script uses the ledger's private `scores()`, which scripts may not import, so it is not in the repository; after this round the as-logged and whole-number figures are the same for counts.

## Where the rule lives

`Interval.whole()` is the only rounding. `_finalise` applies it to the raw range of a scored count forecast; `correct()` applies it to its output; `calibrate()` measures an outcome at the near edge of its whole-number cell (one below or above, never past the point), the same fact seen from the fit. Other shapes considered (snap at scoring time, a separate count interval type) are in the commit message of the fix.

## Correction (2026-12-12): GA4 figures rerun on the fixed loader and today's engine

The GA4 loader collapsed every purchase with transaction id `(not set)` into one conversion (fixed in PR #98, see `2026-11-ga4-replay.md`), and calibration has changed since this study (the delay forecast is `delay_forecast@6`, the campaign total `campaign_total@4`, the change forecast `change@6`). This section reruns the GA4 figures at main `fe6a8f0`, against the main checkout's warehouse opened read-only: `scripts/replay_ga4.py` at its defaults (`--days 91`, which runs 92 daily uploads) for the delay, total and ranking rows, and `scripts/changes.py ga4 --step 1 --lags 0,3,7 --noises day` for change detection, as in the change section above. Conjura and Criteo figures are unchanged and were not rerun.

The "before" columns cannot be rerun on this engine: they come from engines (`delay_forecast@2` to `@3`, `change@3`) that no longer exist in the tree, so the table gives the original "after" next to the rerun. As-logged and whole-number coverage are the same figure now, because ranges are logged as whole numbers. The three whole-number widths below are the corrected range's upper end minus its lower end, as logged. Pooled rows add the age strata and the "none seen" strata; the original pooling is not recorded, so its sample (2,856) may be defined differently from the 3,234 here.

| GA4 claim | 6 Dec ("after") | 12 Dec rerun | Verdict |
|---|---|---|---|
| Delay forecasts, 7 days, raw coverage | 97.1% (2,856) | 96.9% (3,234) | Holds |
| Delay forecasts, corrected coverage | **90.4%** | **84.8%** (3,234, with "none seen"); 82.5% (2,750, without) | Moved toward 80%; the old 2,856 sits between the two samples, so the move is 6 to 8 points either way; the finding that corrected reads above nominal holds, by less |
| Campaign totals, raw coverage | 89.5% (390) | 86.2% (390) | Weakened: still above 85% |
| Campaign totals, corrected coverage | **79.5%** (390) | **75.6%** (390; leaves out 54 `short_history` totals at 98.1%; all 444 pooled: 78.4%) | New finding: below 80%, cause not investigated (see below) |
| Median corrected width, delay (conversions) | 2.00 | 1.00 | Moved |
| Median corrected width, totals (conversions) | 9.00 | 10.00 | Moved |
| Delay ranges one conversion wide: share, coverage | 45%, 97.4% | 55.5%, 90.1% | Weakened |
| Delay ranges 2 to 3 wide: coverage | 88.3% | 79.5% | Weakened |
| Delay ranges 4 or more wide: coverage | 77.1% | 75.6% | Holds: a little under 80% both times |
| Segment ranking, conversion rate: coverage | 75.4% (1,147) | 78.4% (1,322) | Moved; the claim of identical before and after is not testable |
| Change detection, whole coverage, all | 76.2% (390) | 74.5% (432) | Weakened |
| Change detection, whole coverage, holiday weeks | 75.9% (282) | 66.0% (324) | No longer holds as "the same shortfall as the holiday round": it is larger |
| Change detection, whole coverage, other weeks | 76.9% (108) | 100.0% (108) | Moved: far over 80% |
| Change detection, median width, all / holiday / other | 68 / 81 / 34.5 | 46 / 42 / 88.5 | Moved |
| Change detection, raw whole coverage, all | 85.9% | 71.1% | Moved |

- **What holds.** Counting a range as whole numbers makes the scorecard and the whole-number reading one figure. The one-conversion-wide delay ranges still cover well above nominal (90.1%), and ranges 4 or more wide cover a little under 80% (75.6%), so the lattice still explains why the pooled delay coverage is above 80%. The lattice sentence in this note is about delay forecasts and is unchanged in kind.
- **New finding for GA4 totals.** On the rerun, GA4 campaign totals cover 75.6% corrected, below 80%. It is 390 totals; the 54 `short_history` totals, which the scorecard keeps in their own stratum, cover 98.1%, and all 444 pooled cover 78.4%. The 349 totals with a range 4 or more wide cover 73.4%, also below 80%. The cause was not investigated here. This is not a claim from this note that has failed: the lattice sentence was about delay forecasts.
- **What no longer holds for GA4 change detection.** The note that holiday-week coverage "is the same shortfall, not a new one" no longer fits GA4: 66.0% in the season and 100.0% after it. The ledger's calibration widening factor is median 1.54 on the 108 other-week forecasts and 1.0 in season (`2026-12-holiday-forecast.md`, Correction). That goes with the 100.0%, but it is a correlation and was not tested as the cause here.
- **Not rerun.** The "before" columns, and the cost-per-conversion row (Criteo only). The Conjura and Criteo change replays and GA360 were not rerun. The 7-day horizon only was replayed, as in the original.
