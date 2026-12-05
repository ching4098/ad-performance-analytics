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

Median width of the corrected range, in conversions: Criteo delay 1.56 to 2.00, GA4 delay 1.80 to 2.00, Criteo totals 7.87 to 8.00, GA4 totals 8.87 to 9.00. Raw widths grow by the snap (Criteo delay 1.65 to 2.00).

Non-count analyses: segment ranking click rate (Criteo, 101,309 forecasts) and conversion rate (GA4, 1,147) have identical coverage and widths before and after (80.3% and 75.4%). Cost per conversion in the totals moved 75.2% to 74.9% (Criteo): it is built from the same day forecasts, whose corrected counts changed.

## What the numbers say

- The pre-fix scorecard said 81.2% and 80.3%. Read as whole counts those ranges covered 94.2% and 96.7%. After the fix the scorecard and the whole-count reading agree, and the figure is 90.5% and 90.4%.
- The remaining gap to 80% is the lattice, not calibration. Delay forecasts with a corrected range one conversion wide (two whole numbers, 48% of Criteo's, 45% of GA4's) cover 94.5% and 97.4%: no whole-number range is narrower. Ranges 4 or more wide cover 83.3% (Criteo) and 77.1% (GA4), near nominal. Ranges 2 to 3 wide cover 90.2% and 88.3%.
- The rounding-down-alone result (Criteo 82% to 96.5% by stratum) came from fitting continuous widths. Fitting on the cell edge brings the strata of width 4 and up to about 80% and no further, because a whole-number range cannot shrink below one step.
- Ages 27 to 29 of the 30-day forecast with nothing seen (5.7% coverage in the GA360 replay) were not replayed here (the GA4 and Criteo runs use the 7-day horizon).

## Not measured

- Change detection (`change@4`) was not replayed. Its ranges take the same rule (one code path), and the unit tests check their ends, but the Conjura, GA360 and GA4 change coverage in `2026-11-calibration-floor.md` is not re-measured. Rerun `scripts/replay_conjura.py changes` and `scripts/changes.py` before quoting a change-range number after this round.
- Conjura delay forecasts do not exist (every day is uploaded once).

## Versions and tests

`delay_forecast@3`, `campaign_total@2`, `change@4`. Golden files changed in four ways only: version labels, estimate ids (a digest that includes the range), whole-number ends one step outside the old ones (for example 76 to 116 became 76 to 117), and raw coverage in three synthetic strata (75% to 78%, 78% to 89%, 67% to 70%). Tests in `tests/test_calibration.py` check that raw and corrected count ranges have whole-number ends, for the delay forecast and the next-window forecast, and that rate ranges stay fractional. Coverage and widths come from `engine.track_record` rows for the as-logged figures and from a re-read of each replay warehouse's scored forecasts (floor of the lower end, ceiling of the upper end) for the whole-number reading. The re-read script uses the ledger's private `scores()`, which scripts may not import, so it is not in the repository; after this round the as-logged and whole-number figures are the same for counts.

## Where the rule lives

`Interval.whole()` is the only rounding. `_finalise` applies it to the raw range of a scored count forecast; `correct()` applies it to its output; `calibrate()` measures an outcome at the near edge of its whole-number cell (one below or above, never past the point), the same fact seen from the fit. Other shapes considered (snap at scoring time, a separate count interval type) are in the commit message of the fix.
