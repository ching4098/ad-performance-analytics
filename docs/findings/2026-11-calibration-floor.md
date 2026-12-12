# Calibration's floor on later windows (25 Nov 2026)

The GA360 and Conjura replays each found, independently, that calibration pulled change detection's next-window ranges down. The cause was one rule in `correct()`, and the fix is shipped (commit `3a3942e`).

## Answer

| Change detection's next-window forecasts, 80% coverage after calibration | Before | Floor fix (shipped) | Floor fix and whole-number lower ends (not shipped) |
|---|---|---|---|
| Conjura, 40 series, 5,325 forecasts | 40.5% | **79.7%** | 80.0% |
| GA360, one year, 2,364 forecasts | 61.8% | **79.1%** | 87.4% |
| GA4, 92 days, 390 forecasts | 63.8% | **71.8%** | 75.1% |
| Criteo delay forecasts and campaign totals (20 strata) | | identical to before | 16 of 20 strata rose, to 82% to 96.5% |

Every number comes from the real replays (`scripts/changes.py` for GA4 and GA360, `scripts/replay_conjura.py changes --series 40 --seed 0 --lags 0,3,7` for Conjura, `scripts/replay_criteo.py --days 30` for Criteo). The "Before" column is from `2026-11-conjura-replay.md`, `2026-11-ga360-replay.md` and `2026-11-ranges.md`. Coverage is pooled over the shift, steady and too-early calls of the day-noise detector. The unit tests that guard the fix use the synthetic fixture; no number here comes from it.

## The cause

`correct()` kept every corrected count at or above its `naive` baseline. For a delay forecast that baseline is the count already seen for the same day, which really is a floor: the day already holds that many conversions. For change detection's next-window forecast, `naive` is this window's count, which says nothing certain about next window. With data that arrives complete, as Conjura's does, this window's count equals the forecast, so the floor pinned the low end of every corrected range at the point. Coverage fell as calibration acted, so it got worse with more scored weeks.

## The fix

The floor now applies only when the forecast's target overlaps the days already observed (`target.date_from <= evidence.date_to`). Delay forecasts and campaign totals keep it; change detection's next window has none; rates never had one. The rule is derived from data each forecast already carries, so no analysis has to declare it.

## Why the whole-number rounding was not shipped

The GA360 replay also found that corrected lower ends sit a hair above a whole count (0.00001 when 0 was seen), so an outcome equal to that count misses. Rounding the lower end down fixes those misses, but on its own it over-widens: Criteo's delay forecasts rose to 82% to 96.5% and GA360's change forecasts to 87.4%. The likely reason, not yet tested, is that calibration learned extra widening to make up for the same misses in the raw ranges, which still have fractional lower ends. The fix needs raw and corrected ranges to follow one rule, measured again on every replay.

## What is left

- GA4 at 71.8% is still under 75%. The GA360 replay found the December holiday weeks break the raw forecast (2.65 times the actual on GA360, 2.49 on GA4 as first measured; 2.44 on the 12 Dec rerun, see the correction below), which no calibration of the range can fix.
- The whole-number rule for count lower ends, as above.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 change-detection replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Conjura, Criteo and GA360 are untouched.

| GA4 claim | Original | Rerun, fixed loader, today's engine (main at ce35829) |
|---|---|---|
| Change-detection next-window coverage after the floor fix, rule 75% | 71.8% (390 forecasts), still under 75% | 74.5% (432 forecasts, `changes.py ga4 --lags 0 --noises day`, judged with `ranges.py`), still under 75% |
| December holiday weeks, raw forecast against actual on GA4 | 2.49 times | 2.44 times (rerun 12 Dec, see below) |

Verdict unchanged: GA4 is still under 75%. The comparison is of two engines as well as two loaders (the floor fix was the first of the engine changes since November), so the 2.7-point rise is not attributable to the loader alone. The "2.49 times" figure came from the old loader's 4,475 conversions. It was recomputed on 12 Dec 2026 at main `fe6a8f0`: the 42 forecasts made 14 to 20 December (`scripts/changes.py ga4 --lags 0 --noises day`, raw point against actual, median of (point + 0.5) / (actual + 0.5)) are 2.44 times the actual; the total is 2.29 times. The definition is inferred, not recorded: a match on 42 forecasts proves nothing, because every 7-day window has 42, and forecasts made 13 to 19 December give 2.17. On the same engine the whole-sample coverage is 74.5% (432 forecasts), as above, and the Christmas-week forecast is 3.27 times (`2026-12-holiday-forecast.md`). The claim holds: the December holiday weeks break the raw forecast. GA360's 2.65 was not rerun.
