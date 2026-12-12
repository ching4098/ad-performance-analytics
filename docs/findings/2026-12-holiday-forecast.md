# Holiday weeks in the next-window forecast (5 Dec 2026)

Change detection logs a forecast of the next window's conversions, and calibration scores it. On GA360 and GA4 the December holiday weeks broke that forecast: 2.65 and 2.49 times the actual (`2026-11-ga360-replay.md`; the GA4 figures were rerun on 12 Dec 2026, see Correction at the end). This note finds which part fails, compares fixes on Conjura's five years, and ships one as `change@3`.

## Answer

`change@3` moves a holiday-week forecast by how the same weeks moved a year earlier, when the campaign has that year. It helps only where a prior season exists. Without one it keeps today's level and says the week has no precedent.

| Next-window forecasts, 80% range after calibration | Conjura before | Conjura after | GA4 before (6 Dec) | GA4 after (6 Dec) | GA4 rerun (12 Dec) | GA360 |
|---|---|---|---|---|---|---|
| Coverage, all weeks | 79.7% (5,325) | **80.6%** | 71.8% (390) | 71.8% | **74.5% (432)** | not run |
| Coverage, holiday weeks | 70.6% (916) | **77.0%** | 72.0% (282) | 72.0% | **66.0% (324)** | not run |
| Coverage, holiday weeks with a prior year | 70.4% (564) | **81.4%** | none | none | none | none |
| Coverage, other weeks | 81.5% (4,409) | 81.3% | 71.3% (108) | 71.3% | **100.0% (108)** | not run |
| Median error, all weeks | 14.4% | 14.0% | 42.3% | 42.3% | **36.0%** | not run |
| Median error, holiday weeks | 24.5% | **20.8%** | 38.8% | 38.8% | **32.7%** | not run |
| Median error, other weeks | 13.0% | 13.0% | 48.9% | 48.9% | **40.9%** | not run |
| Forecast / actual, week after Black Friday (median; total) | 1.78; 2.25 | **1.18; 1.29** | 0.88; 0.87 | same | 0.90; 0.85 (corrected = raw; 0.82; 0.80 on the overlap reading, 78 forecasts) | not run |
| Forecast / actual, Christmas week (median; total) | 1.08; 1.05 | 1.09; 1.11 | 3.25; 3.50 (basis not stated) | same | 3.27; 3.41 corrected (raw 3.12; 3.19) | not run; 2.65 for forecasts made in the week of 19 Dec under `change@2` |
| Forecast / actual, all holiday weeks (median; total) | 1.02; 1.03 | 1.01; 1.03 | 1.07; 1.16 | same | 1.02; 1.14 corrected (raw 1.01; 1.08) | not run |

- **On Conjura, where a prior year exists, the fix works.** In the week after Black Friday the forecast fell from 1.85 to 1.04 times the actual (median, 63 forecasts with a prior year), and coverage rose from 36.5% to 77.8%. On the two seasons held out from every choice (2022 and 2023), holiday coverage rose from 71.2% to 79.2%.
- **Other weeks are unchanged.** Their raw forecasts and ranges are identical bit for bit. After calibration, coverage moved by -0.23 points (95% interval -0.49 to +0.05) and median error by 0.00 points, paired forecast by forecast. That is within noise (see Method).
- **GA4 is unchanged, and GA360 would be.** Both have one year and one December, so no forecast has a prior season. GA4's Christmas-week forecast is still 3.25 times the actual (3.27 on the 12 Dec rerun). The engine now flags those holiday forecasts (282 on the 6 Dec run, 324 of 432 on the rerun) `no_season_precedent` and explains: "These weeks fall in the holiday season and this campaign has no data for the same weeks a year earlier". It does not guess a level or a width. Nothing in hand says how wide a first holiday range should be: Conjura's peak is Black Friday and GA4's is Christmas.
- **GA360 was not rerun.** Its source data is not on this machine, and fetching it from BigQuery was refused by the session's permission policy. Its forecasts have no prior year (the sample runs August 2016 to August 2017), so `change@3` logs the same points and ranges as `change@2` there and adds the flag in the season. That is inferred from the code path GA4 exercises, not measured.

## Diagnosis

The forecast is "the next window looks like this one": the point is this window's delay-corrected count, and the range adds Poisson noise for both windows plus a spread learned from past window-to-window moves (`_changes.py`, end of `_findings`). It has no level other than this window, no trend and no calendar. It learns its spread from the last 91 days, which in December are the run-up.

On Conjura (the 40 series of the replay, seed 0, windows aligned to the replay's week ends, pairs with at least 20 purchases), the raw forecast divided by the actual next week:

| Target week | Pairs | Median forecast / actual | Mean absolute log error | By season (median ratio) |
|---|---|---|---|---|
| Two weeks before Black Friday | 202 | 0.83 | 0.363 | 0.74 to 0.92 |
| Black Friday week | 103 | 0.72 | 0.390 | 0.66 to 0.84 |
| Week after Black Friday | 103 | **1.74** | **0.646** | 1.70 to 1.91 (2020 to 2023) |
| Two weeks before Christmas | 103 | 0.95 | 0.213 | 0.89 to 1.10 |
| Week before Christmas | 102 | 1.21 | 0.264 | 1.18 to 1.32 |
| Christmas week | 102 | 1.07 | 0.397 | 0.79 to 1.18 |
| New Year week | 103 | 0.96 | 0.265 | 0.91 to 1.26 |
| Rest of the year | 4,150 | 1.00 | 0.184 | 0.95 to 1.00 |

- **What fails is the level, carried across a turn.** Before a peak the forecast is too low (0.72 in Black Friday week), after it too high (1.74 the week after). The last window holds the peak and the forecast copies it forward. A trend term makes it worse (mean absolute log error 0.954 against 0.646 in the week after Black Friday), and a 28-day mean helps only that one week while hurting every other (0.407; 0.377 to 0.662 elsewhere against 0.213 to 0.397).
- **The error repeats year to year.** Across holiday weeks with a prior year, the correlation between this year's log error and the same weeks' error a year earlier is 0.815 (slope 0.85, n 376). In the rest of the year it is 0.145 (n 2,500). On all 143 series: 0.694 against 0.183.
- **Conjura's cliff is Cyber week, not Christmas.** GA360's and GA4's worst week is the one after the December peak (2.65 and 2.49 as first measured, 2.44 for GA4 on the 12 Dec rerun; on GA4's replay, Christmas-week targets come out 3.25 times the actual, 3.27 on the rerun). Conjura's brands, in 14 currencies and several territories, peak at Black Friday and fall after it.

## Method

**Data.** Conjura MMM version 3, fetched and built again with `adperf fetch conjura_mmm`, `adperf load conjura_mmm` and `adperf build` into a scratch warehouse (132,759 rows, 143 series). GA4 from the existing warehouse, opened read-only. The base is commit `c44d389`, run from its own worktree.

**Runs.** `scripts/replay_conjura.py changes --series 40 --seed 0 --lags 0,3,7`, as in `2026-11-conjura-replay.md`; the base run reproduces its 79.7% on 5,325 scored forecasts. `scripts/changes.py ga4 --lags 0 --noises day`: only lag-0 forecasts are logged and calibration is per analysis key, so this is the same 390 forecasts and 71.8% as `2026-11-calibration-floor.md`, in 2 minutes (rerun on 12 Dec: 432 forecasts and 74.5%, see Correction). The judged detector lines (flag rate 35.8%, P1 10.2%, P2 68.0%, P3 44.4%) are identical before and after on Conjura; only the forecast changed.

**Holiday weeks.** A forecast is a holiday forecast when its 7-day target overlaps 15 November to 7 January, the same span the engine uses. Labels inside it: the week holding Black Friday, the week after, the weeks holding 25 December and 1 January, the run-up weeks.

**Scoring.** Each ledger is copied, `track_record` scores it, and each change forecast is joined to its outcome. Coverage is the share of outcomes inside the corrected 80% range. Median error is the median of |point - actual| / max(actual, 1). Forecast / actual is the median of (point + 0.5) / (actual + 0.5), and the ratio of totals.

**Noise.** Before and after forecasts are paired by campaign and date. The difference in coverage and in error is bootstrapped over forecast dates (2,000 resamples), because forecasts made on the same day share a calendar and calibration state. A change counts as beyond noise when its 95% interval excludes zero.

**Candidates.** Each was scored on the 40 series without running the engine: this window's purchases against the next, both read from the file, with windows on the replay's week ends and at least 20 purchases in the pair. Mean absolute log error. Parameters were chosen on the 2020 and 2021 seasons and tested on 2022 and 2023, for pairs with a prior year:

| Candidate | Holiday, chosen on (2020-21) | Holiday, held out (2022-23) | Other weeks, held out |
|---|---|---|---|
| A. Today: this window's level | 0.342 | 0.375 | 0.170 |
| B. Same weeks last year, every week | 0.256 | 0.235 | 0.234 |
| C. B, shrunk by the noise of last year's move | 0.252 | 0.234 | 0.200 |
| D. The median move of all campaigns over the same weeks last year | 0.306 | 0.301 | 0.171 |
| G. B only when that median move is beyond 0.2 in log | 0.248 | 0.263 | 0.170 |
| **E. B only in the holiday span (shipped)** | 0.256 | **0.235** | **0.170** |

E won: it holds B's gain in the holiday weeks and leaves other weeks alone. B and C fail there because a campaign's move last year outside the season does not repeat (correlation 0.145). D is safer but weaker, because brands peak in different weeks. The span 15 November to 7 January was chosen from six spans on the 2020-21 seasons; it ties the narrower 15 November to 31 December on the held-out seasons. On all 143 series E takes the held-out holiday error from 0.353 to 0.243, and other weeks from 0.168 to 0.165.

**Range.** The moved forecast's range adds the Poisson noise of last year's two windows, 1/(a + 0.5) + 1/(b + 0.5), to the existing terms. How much the seasonal move itself varies from year to year is left to calibration.

**Calibration routing**, compared in full replays with the same point forecasts:

| Routing | Conjura all | Conjura holiday | Conjura other, paired change | GA4 all | GA4 holiday |
|---|---|---|---|---|---|
| Own strata for moved and for unprecedented holiday forecasts | 80.0% | 79.9% | -1.50 points (-1.87 to -1.13) | **68.5%** | **62.1%** |
| Own stratum for moved forecasts only | 80.4% | 77.3% | -0.52 points (-0.76 to -0.31) | 71.8% | 72.0% |
| **No new stratum (shipped)** | 80.6% | 77.0% | -0.23 points (-0.49 to +0.05) | 71.8% | 72.0% |

The GA4 columns of this table are the 6 Dec measurement on `change@3` and the old loader. They were not rerun, because the routings other than the shipped one no longer exist in the code. A stratum for unprecedented holiday weeks hurt GA4: calibration fitted it on early-season weeks, where the range covered every outcome, then narrowed it before Christmas. A stratum for moved forecasts gained 0.3 points of holiday coverage and moved other weeks beyond noise. The shipped routing changes no stratum.

## Results

**Conjura, holiday coverage by week** (103 or 104 forecasts a week; 204 before Black Friday, 207 in the December run-up, 92 in early January):

| Target week | Coverage before | After | Forecast / actual before | After |
|---|---|---|---|---|
| Two weeks before Black Friday | 52.0% | 59.3% | 0.83 | 0.93 |
| Black Friday week | 59.2% | 71.8% | 0.73 | 0.90 |
| Week after Black Friday | 40.8% | 65.0% | 1.78 | 1.18 |
| December run-up (two weeks) | 88.9% | 89.9% | 1.08 | 1.06 |
| Early January | 96.7% | 91.3% | 1.09 | 1.04 |
| Christmas week | 70.9% | 77.7% | 1.08 | 1.09 |
| New Year week | 88.5% | 89.4% | 0.98 | 0.96 |

**By season** (holiday coverage, before and after): 2020 64.6% and 63.5% (96 forecasts, few with a prior year); 2021 71.3% and 76.9% (195); 2022 74.2% and 76.9% (337); 2023 67.4% and 82.2% (264).

**With and without a prior year** (Conjura holiday forecasts): with one, 564 forecasts, coverage 70.4% to 81.4%, median error 23.5% to 17.5%. Without, 352 forecasts (each series' first season), 71.0% to 69.9% and 26.8% to 26.7%; their points are unchanged, so the difference is calibration fitted on the other forecasts.

**GA4** (390 forecasts, 282 in the season, 6 Dec run): every point, range and coverage is the same as `change@2`. The difference is the flag and the sentence. The 12 Dec rerun has 432 forecasts, 324 in the season, all 324 flagged; it cannot repeat the `change@2` comparison, because `change@2` no longer runs.

## Limits

- **Only where a prior season exists.** The gain is in a campaign's second and later Decembers. A first December, which is every campaign on GA4 and GA360, gets the old forecast and a flag. GA4's Christmas week stays at 3.25 times the actual and 11.9% coverage (3.27 times and 23.8% on the 12 Dec rerun, 42 forecasts).
- **The calendar is retail and northern.** 15 November to 7 January covers Black Friday, Christmas and New Year. Peaks outside it (Lunar New Year, Diwali, Ramadan, a southern summer sale) get no move. Conjura's territories are mostly Europe, North America and Australia.
- **364 days keeps the weekday, not the date.** Black Friday stays aligned. Christmas moves by a weekday each year, so a window that held 25 December last year may hold the 24th this year.
- **One campaign's own last year.** A campaign that ran a one-off sale in last year's holiday weeks carries that move into this year. Shrinking by noise (candidate C) did not help in the holiday span.
- **One dataset for the choice.** Every candidate and the span were chosen on Conjura, which has the only multi-season data. Conjura's purchases arrive complete; on data with late conversions the move is applied to the delay-corrected window, which is not tested on real data here.
- **Holiday coverage is still under 80% in some weeks.** The two weeks before Black Friday reach 59.3%, and the season's first year is unchanged. The range does not count how much the seasonal move varies between years; calibration covers part of it.
- **Measured code.** The scored runs used the shipped engine code except for two edits made after them: the `change.next` step no longer records the stratum, and the range's upper end is no longer clipped at the point, which it never fell below. Neither changes a point, range or score.
- **Samples.** 40 of 143 series, seed 0, as in the earlier replay. The offline comparison on all 143 agrees.

## Correction (2026-12-12): GA4 figures rerun on the fixed loader and today's engine

The GA4 loader collapsed every purchase with transaction id `(not set)` into one conversion (fixed in PR #98, see `2026-11-ga4-replay.md`), and the engine has changed since 6 Dec (`change@3` is now `change@6`, calibration included). This section reruns the GA4 columns with the Method command, `scripts/changes.py ga4 --lags 0 --noises day`, at main `fe6a8f0`, against the main checkout's warehouse opened read-only (1.2 minutes). Conjura and GA360 figures are unchanged and were not rerun.

The run scores 432 forecasts (324 in the season, 108 outside it), every one of the 324 flagged `no_season_precedent`. The earlier 390 and 282 came from the old loader and the earlier engine. The split and the scoring follow Method (holiday weeks, coverage, median error, forecast / actual). It was done by a short script outside the repository that reads the ledger's scored forecasts.

| GA4 claim | 6 Dec | 12 Dec rerun | Verdict |
|---|---|---|---|
| Coverage, all weeks | 71.8% (390) | 74.5% (432) | Still under 80%; the conclusion holds |
| Coverage, holiday weeks | 72.0% (282) | 66.0% (324) | Weakened: further under 80% |
| Coverage, other weeks | 71.3% (108) | 100.0% (108) | Moved: now far over 80% (see below) |
| Median error, all / holiday / other | 42.3% / 38.8% / 48.9% | 36.0% / 32.7% / 40.9% | Moved down; not the point of the finding |
| Forecast / actual, week after Black Friday (median; total), corrected = raw | 0.88; 0.87 (basis not stated) | 0.90; 0.85 (overlap reading: 0.82; 0.80, 78 forecasts) | Holds on either reading |
| Forecast / actual, Christmas week (median; total), rerun corrected | 3.25; 3.50 (basis not stated) | 3.27; 3.41 (raw 3.12; 3.19) | Holds |
| Christmas-week coverage | 11.9% (5 of 42) | 23.8% (10 of 42) | Holds: still far under 80% |
| Forecast / actual, all holiday weeks (median; total), rerun corrected | 1.07; 1.16 (basis not stated) | 1.02; 1.14 (raw 1.01; 1.08) | Holds |
| Forecast / actual, raw point, forecasts made 14 to 20 Dec (median) | 2.49 | 2.44 raw (total 2.29; corrected median 2.73) | Holds, but the definition is inferred and the figure is sensitive to it (see below) |
| Holiday forecasts flagged `no_season_precedent` | 282 | 324 of 324 in the season | Holds |

- **Conclusions that hold.** GA4 has no prior season, so `change@3` cannot move its holiday forecasts; the Christmas-week forecast is still about 3.3 times the actual; the holiday weeks are the part the forecast cannot see; and nothing here says how wide a first holiday range should be.
- **Holiday coverage is worse, not better, and other weeks are now 100%.** The 108 forecasts for targets after 7 January all fell in their range, with a median width of 88.5 whole conversions against 42 in the season. Their points are low too (0.74 of the actual, median). The range is wide there. The ledger's calibration widening factor on those 108 forecasts has median 1.54 (mean 1.64), against median 1.0 (mean 1.10) on the 324 in-season forecasts, so the width comes with a widening learned by calibration. That is a correlation in the ledger; it was not tested as the cause (for example by rerunning without it), and the 6 Dec figure of 71.3% on the same weeks did not show it.
- **Two definitions are inferred, and the figures depend on them.** The 42-forecast match does not confirm a definition, because every 7-day window of forecasts has 42 (6 campaigns). "Forecasts made 14 to 20 Dec" (raw point, median of (point + 0.5) / (actual + 0.5)) is a reading of the "week of 14 December" figure in `2026-11-ga360-replay.md`: it gives 2.44, against 2.49 originally, and 23.8% raw coverage, against 40.5%. Shifted a day earlier (forecasts made 13 to 19 Dec) it gives 2.17. "Week after Black Friday" is taken as the 42 forecasts whose target week starts 28 November to 4 December (0.90; 0.85); the reading where the target week overlaps 28 November to 4 December gives 78 forecasts at 0.82; 0.80. The Christmas-week row uses the Method definition (target week holds 25 December); that definition also happens to give 42 forecasts, so the 11.9% match to the old figure is a consistency check, not a proof. The first two figures are corrected-point ratios and the 2.44 row is raw.
- **Not rerun.** The calibration routing table's GA4 columns (the alternative routings are not in the code), the `change@2` against `change@3` comparison on GA4, GA360 (its source data is not on this machine) and all Conjura figures. `2.65` for GA360 is the November figure.
