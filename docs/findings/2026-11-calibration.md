# Calibration by metric type and cell size (24 Nov 2026)

## Answer

| Question | Answer | Evidence |
|---|---|---|
| Did the shipped design pass the pre-set rule? | **No.** It fails 7 of the 23 checks on Criteo, down from 16, and 2 of 5 on GA4, down from 4. Every Criteo family is inside 75% to 85% overall. The checks that still fail are size bands, and all but two miss by under 2 points. | Criteo: delay 81.0%, total conversions 84.2%, total cost per conversion 84.3%, segment click rate 78.3%. Before: 81.8%, 88.6%, 89.9%, 78.1%. |
| What shipped? | Three changes. (1) A range multiplier per size band, learned across all strata of an analysis, on top of each stratum's own. (2) Rates are scaled on the count of events they stand for, and calibration no longer moves a rate's point. (3) Campaign totals made before 14 matured days exist get their own stratum (`conversions,short_history`). | Rows "shipped" in the tables below. |
| Is one setting per age too coarse? | **Yes.** In one age stratum, Criteo delay forecasts of 100 to 1,000 conversions covered 95.0% and those of 1 to 5 covered 77.4%. The size multiplier brings these to 85.2% and 79.8%. | Delay table below. |
| Is `log(x + 0.5)` the problem for rates? | **Not for coverage.** Click-rate coverage moved by at most 1 point under any rate scale (logit, or counting events). The scale mattered for the point: a rate bias on a correct scale made GA4's conversion-rate error worse (weighted 0.81 to 1.16). The old scale left that bias inert, which happened to be safe. So rates keep their point, and their range is scaled on the click count. | Rate rows below. |
| Why did campaign totals over-cover after correction? | Calibration fitted on the first week of totals, whose ranges were too narrow (54% to 66% raw), and carried that widening to later totals, which were honest raw (78% to 82%). The raw method changes on a known day, when the days' correlation starts to be learned forward. A stratum per method removes most of it: 88.6% to 84.2%. | Totals table below. |
| Did calibration trade accuracy for coverage? | **No.** Errors moved by under 0.3 points everywhere except where a rate bias was tried. | Error columns below. |
| Counts' behaviour? | The stratum fit for counts is unchanged, bit for bit (the harness reproduces the old engine's logged ranges on all 183,330 Criteo and 4,393 GA4 scored forecasts). The size multiplier changes counts only where scores say so. | Method. |

## Criteria, fixed before the runs

- **Families.** Delay day forecasts (`delay_forecast`, every stratum), campaign-total conversions, campaign-total cost per conversion, and segment click-rate forecasts. GA4 has no impressions or spend, so only the delay forecasts and the conversion totals are judged there.
- **Size.** The events the outcome is counted from, as expected when the forecast is made: the point forecast for conversion counts, the total's conversions for its cost per conversion, and the expected clicks (next week's impressions times the click-rate point) for click rate. Bands: under 1, 1 to 5, 5 to 25, 25 to 100, 100 to 1,000, over 1,000.
- **Pass.** Corrected 80% coverage within 75% to 85% for each family, and for each size band of a family with at least 200 scored forecasts.
- **Rows judged.** Forecasts made once the old engine could act on their stratum (20 scores made before the day and resolved by it). The set is the same for every design, so early days that no design can correct do not decide between designs. Coverage over all scored forecasts is reported too.
- **Accuracy.** Median and weighted error of the corrected point, against the raw point.
- **Pure.** A design is a function of the scores made before the run date and resolved by it. No stored state.

## Method

**One replay per dataset, then every design offline.** An analysis never reads scores, so the raw forecasts in a ledger do not depend on calibration. `scripts/calibration_bakeoff.py` reads a replayed ledger and, for each day, fits a design on the scores made before that day and resolved by it, then applies it to that day's raw forecasts. That is exactly what the engine would have logged. Two checks hold the harness to the engine:

- On the baseline ledgers (HEAD `5d570e9`), the old design reproduces the logged corrected range of every scored forecast: 0 mismatches of 183,330 on Criteo and 4,393 on GA4.
- After shipping, the replays were rerun through the engine. The engine's logged ranges give the same coverage and error as the harness's version of the shipped design on every family and band, on both datasets. Raw forecasts were unchanged (same rows, same raw coverage).

**Data.** Criteo: `scripts/replay_criteo.py` defaults (30 days, 7-day restatement, cuts total and `x_cat6`, click-rate ranking). GA4: `scripts/replay_ga4.py` defaults (91 days, conversion-rate ranking by device). Every coverage and error number here comes from these two replays. No data was simulated, injected or altered. The synthetic exports in `tests/` check code behaviour only; no number here comes from them.

**Designs.** Each is a scale, a grouping, and a weighting of older scores.

- Scale. `log05`: `log(x + 0.5)` for every value (the old engine). `events`: a value is measured as the events it stands for, `log(events + 0.5)`. A count is its own events. A rate x stands for x times the expected trials, and a cost per conversion x for spend over x. For counts this equals `log05`. `logit`: log-odds with a pseudo-count of half an event for rates. `eventsnb`: `events`, with no bias for rates.
- Grouping. `stratum`: one bias and one range multiplier per (analysis, stratum), shrunk to "no change" by n/(n+30), as before. `bands`: the same per (analysis, stratum, size band), shrunk toward the stratum's fit (design (a) of the brief). `bands_id`: the same, shrunk toward no change. `smooth`: the range multiplier as a log-linear function of log size, by quantile regression per stratum, its slope shrunk toward 0 (design (b)). `pooled`: the stratum fit, times one range multiplier per (analysis, size band) learned across all of the analysis's strata. `quad`: under-covering strata get a fixed log-variance added to each side instead of a multiplier.
- Weighting. `all`: every score counts the same. `7` or `3`: a half-life in days.
- `/r`: campaign totals split by how the days' correlation was learned (see below).

## Results

Corrected coverage on the judged rows. Raw is the uncalibrated range. "Before" is the old engine (`log05/stratum/all`). "Shipped" is `eventsnb/pooled/all/r`.

### Criteo, delay day forecasts (74,654 judged)

| Size | n | Raw | Before | Rate scale only | (a) bands | (b) smooth | Pooled | Shipped |
|---|---|---|---|---|---|---|---|---|
| All | 74,654 | 87.1% | 81.8% | 81.8% | 80.6% | 83.1% | 81.0% | **81.0%** |
| Under 1 | 17,912 | 90.4% | 85.5% | 85.5% | 80.9% | 90.5% | 81.3% | **81.3%** |
| 1 to 5 | 28,891 | 85.9% | 77.4% | 77.4% | 79.3% | 81.3% | 79.8% | **79.8%** |
| 5 to 25 | 18,741 | 84.1% | 81.4% | 81.4% | 80.6% | 77.4% | 81.6% | **81.6%** |
| 25 to 100 | 6,536 | 88.1% | 86.9% | 86.9% | 83.0% | 82.9% | 82.4% | **82.4%** |
| 100 to 1,000 | 2,574 | 96.0% | 95.0% | 95.0% | 87.3% | 94.0% | 85.2% | **85.2%** |
| Median error | | 9.47% | 8.83% | 8.83% | 8.76% | 8.83% | 8.83% | 8.83% |
| Weighted error | | 7.52% | 7.64% | 7.64% | 7.62% | 7.64% | 7.64% | 7.64% |

### Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged)

| Size | n | Raw | Before | (a) bands | Before + `/r` | Pooled, no `/r` | Shipped |
|---|---|---|---|---|---|---|---|
| Conversions, all | 6,741 | 74.8% | 88.6% | 88.3% | 84.4% | 88.3% | **84.2%** |
| Under 1 | 220 | 92.7% | 96.8% | 94.1% | 95.0% | 94.1% | **93.2%** |
| 1 to 5 | 911 | 80.6% | 89.9% | 87.6% | 87.5% | 86.2% | **85.1%** |
| 5 to 25 | 2,684 | 71.9% | 88.5% | 86.3% | 83.6% | 86.3% | **82.1%** |
| 25 to 100 | 1,611 | 70.6% | 86.8% | 89.7% | 81.6% | 90.8% | **84.2%** |
| 100 to 1,000 | 1,169 | 77.0% | 88.0% | 89.6% | 84.1% | 89.5% | **85.1%** |
| Cost per conversion, all | 6,482 | 74.4% | 89.9% | 88.2% | 85.4% | 88.7% | **84.3%** |
| 1 to 5 | 875 | 82.6% | 93.4% | 88.0% | 90.7% | 87.9% | **86.9%** |
| 5 to 25 | 2,681 | 72.0% | 89.6% | 86.4% | 84.3% | 86.8% | **82.5%** |
| 25 to 100 | 1,611 | 70.6% | 88.1% | 89.7% | 83.0% | 90.9% | **84.2%** |
| 100 to 1,000 | 1,169 | 77.0% | 89.6% | 89.7% | 85.8% | 90.0% | **85.7%** |
| Weighted error, conversions | | 5.91% | 6.16% | 6.15% | 6.19% | 6.16% | 6.19% |

### Criteo, segment click-rate forecasts (11,949 judged)

| Size (expected clicks) | n | Raw | Before | `events` | `logit` | `eventsnb` | (a) bands | (b) smooth | Shipped |
|---|---|---|---|---|---|---|---|---|---|
| All | 11,949 | 66.6% | 78.1% | 78.5% | 79.0% | 78.1% | 78.2% | 74.1% | **78.3%** |
| 1 to 5 | 614 | 80.1% | 86.3% | 86.5% | 86.5% | 86.5% | 74.4% | 84.0% | **80.1%** |
| 5 to 25 | 2,377 | 69.0% | 80.6% | 80.4% | 80.4% | 81.2% | 80.0% | 73.8% | **83.0%** |
| 25 to 100 | 3,570 | 68.4% | 79.4% | 79.6% | 79.6% | 79.6% | 82.0% | 71.8% | **80.5%** |
| 100 to 1,000 | 4,364 | 62.2% | 74.1% | 75.0% | 75.8% | 73.8% | 73.3% | 72.5% | **72.8%** |
| Over 1,000 | 885 | 60.6% | 76.9% | 78.2% | 80.3% | 75.8% | 82.1% | 82.5% | **80.5%** |
| Weighted error | | 15.03% | 14.95% | 14.92% | 14.77% | 15.03% | 15.03% | 14.92% | 15.03% |

The under-1 band has 139 forecasts and is not judged (94% to 96% in every design).

### GA4 (2,413 delay and 330 total forecasts judged)

| | n | Raw | Before | (a) bands | (b) smooth | Pooled, 7-day half-life | Shipped |
|---|---|---|---|---|---|---|---|
| Delay, all | 2,413 | 94.5% | 81.1% | 78.1% | 84.5% | 81.6% | **78.0%** |
| Under 1 | 295 | 99.0% | 90.2% | 89.8% | 90.5% | 90.2% | **82.4%** |
| 1 to 5 | 984 | 95.1% | 71.2% | 69.8% | 82.0% | 78.4% | **74.7%** |
| 5 to 25 | 1,033 | 93.4% | 87.6% | 81.9% | 85.1% | 82.1% | **79.9%** |
| Totals, all | 330 | 78.5% | 72.4% | 69.4% | 69.4% | 69.7% | **71.2%** |
| Weighted error, delay | | 12.46% | 11.99% | 11.96% | 11.99% | 11.88% | 11.99% |

No GA4 total band reaches 200 forecasts. GA4's segment conversion rate is not judged; it is the one place the rate scale was tested against a rate bias: `events` with bias moved weighted error from 0.81 to 1.16 and coverage from 71.2% to 59.0%, and `eventsnb` keeps error at 0.81 and coverage at 72.0%. Its median log width falls from 4.8 to 2.5: `log(x + 0.5)` was stretching the lower bound of small rates toward zero.

### Count of failed checks, all designs

Of 23 checks on Criteo (4 families and 19 bands with 200+ forecasts) and 5 on GA4 (2 families and the 3 delay bands with 200+):

| Design | Criteo fails | GA4 fails |
|---|---|---|
| `log05/stratum/all` (before) | 16 | 4 |
| `events/stratum/all`, `eventsnb/stratum/all` | 16 | 4 |
| `logit/stratum/all` | 15 | 4 |
| `events/bands/all` (a) | 14 | 3 |
| `events/bands_id/7` | 16 | 3 |
| `events/smooth/all` (b) | 17 | 3 |
| `events/quad/all/r` | 9 | 4 |
| `log05/stratum/all/r` | 10 | 4 |
| `events/bands/all/r` | 8 | 3 |
| `log05/pooled/all/r` | 8 | 2 |
| `eventsnb/pooled/all/r` (shipped) | 7 | 2 |
| `events/pooled/7/r` | 5 | 2 |

### Two splits

The judged days split into an earlier and a later half (Criteo, shipped / before):

- Delay: 81.9% / 83.0% early, 80.2% / 80.6% late. The 100 to 1,000 band: 85.5% / 94.5% and 85.0% / 95.4%. The 1 to 5 band: 80.9% / 79.6% and 78.7% / 75.1%.
- Totals, conversions: 86.0% / 87.8% early, 80.0% / 90.6% late.
- Click rate: 80.4% / 80.0% early, 77.3% / 77.1% late. The 100 to 1,000 band: 74.5% / 75.9% and 71.9% / 73.2%.
- GA4 delay: 78.0% / 82.8% early, 78.0% / 79.7% late.

The size correction holds in both halves. The totals' remaining excess sits in the early half, which is the short-history stratum.

## What limits these numbers

- **Click rate is judged on three days.** A click-rate forecast resolves 14 days after it is made, and Criteo has 31 days of clicks. Only forecasts made on days 14 to 16 had any scores behind them, and those scores came from forecasts made on days 0 to 2. Over all scored forecasts, click rate covers 70.4% in every design, because 14 of its 17 forecast days come before any score exists. The brief's 69.5% is that number. Calibration cannot reach those days; only a better raw range can.
- **The 100 to 1,000 click band under-covers in every design (72.8% to 75.8%).** Raw covers 62%. Its multiplier is learned from three days, against a drift that grew between days 0 to 2 and days 14 to 16. This is a limit of the replay's length, not shown to be a limit of the design.
- **Totals in the short-history stratum still over-cover (86%).** Those totals are corrected from the first week's, whose raw coverage was 54% to 66%. Raw coverage then rose to 73% by day 19 as history grew. Calibration lags the method by a week (the time a total takes to resolve) and cannot see that improvement coming. Once the correlation is learned forward, totals are honest raw (80%) and calibration has little to do.
- **The smallest bands are discrete.** A total expecting under one conversion can only land on 0, 1 or 2. Any range that holds 0 and 1 covers over 90% (93.2%, 220 totals), and one that excludes 1 covers about 60%. No closed range lands at 80%. The 1 to 5 bands sit at 85% to 87% for the same reason.
- **GA4 totals swing by week.** Six channels give 42 totals a week, and weekly coverage ran from 33% to 100% (week 4: 62% landed below the range). With about 50 independent channel-weeks no design reaches 75%; the best was 77.6% (`events/bands_id/7`), which failed elsewhere. GA4's delay misses are also driven by weeks 4 and 5, when 37% to 41% of the delay forecasts landed below the shipped range (26% to 41% below the old one).
- **Recency weighting helped a little and was not shipped.** A 7-day half-life passed two more Criteo checks, by margins of 0.2 to 1 point, and the same number on GA4. It made GA4's total error worse (7.99% to 8.31%). It adds a parameter for gains inside the noise.
- **(b) smooth lost.** A log-linear widening in log size cannot fit Criteo's delay pattern, which is not monotone: under-covered at 1 to 5, over-covered under 1 and over 100.
- **(a) bands, shrunk toward the stratum, was close but thin.** 14 age strata times 6 bands leave many cells under 20 scores. Pooling the size effect across strata gives each band thousands of scores on Criteo and hundreds on GA4.

## What it means for the workflows

- The track record can now say how ranges did by size. `adperf track-record` prints a second table "by size", and `engine.track_record(by="size")` returns it. The replay scripts write `scorecard_by_size`.
- The brief's honesty labels can lean on family-level coverage on Criteo: all four families sit inside 75% to 85%. They should not claim the same for the smallest cells, for click rate before two weeks of history, or for a six-channel account like GA4.
- Ranges on rates now move on the click count. A small segment's range widens more in rate terms than a big one's for the same multiplier, which is how its noise behaves.

## Decisions for the product owner

- **Discrete small cells.** Should the track record judge cells under one expected event at all, or show them as "too small to range"? No closed range can be 80% there.
- **Recency.** A 7-day half-life is a defensible alternative (5 fails against 7 on Criteo). The evidence does not separate them; a longer replay would.
- **Short-history totals.** The raw total is narrow before 14 matured days. Showing totals only from then on, or widening them in the analysis, would fix the early weeks more directly than calibration can.

## Reconciliation notes

Deviations from `engine-core.md`:

- `Commitment` gains `events` (expected events of the outcome), stored as `engine.estimates.events` and read into `Score.events` with `Score.metric`. Older rows read as NULL and get no size correction. The column is added by `ensure_schema` on existing warehouses.
- Calibration has a second layer: a range multiplier per (analysis, size band), learned across strata, applied only where the stratum's own fit acts. The stamped `cal_widen` is the product, so `estimate_id` still pins the calibration used.
- Calibration's scale is the events a value stands for. Counts are unchanged. Rates are measured on their count, and cost per conversion on spend over it. Calibration never moves a rate's point.
- `CampaignTotal` strata are `conversions` and `cost_per_conversion` once the days' correlation is learned forward, and `...,short_history` before. Its analysis version is unchanged (1), so existing scores keep counting; old totals under the plain names were made under both methods.
- `scorecard` and `track_record` take `by="size"`; the CLI's `track-record` prints both tables.
- Shared lines touched: `run`'s printing is unchanged. `ANALYSES` is unchanged. `scripts/replay_criteo.py` and `scripts/replay_ga4.py` each gain one output key.

## Reproducing (27 Nov 2026)

Run `python scripts/calibration_bakeoff.py WAREHOUSE.duckdb --out results.json` on a copy of the replay warehouse; scoring writes `engine.score_memo`. An outcome resolved on day R reads only uploads known by R, so later uploads leave one memo row per estimate and cut; the bakeoff reads each estimate once (`any_value` per `estimate_id`). The script records `current_mismatch`, the count of estimates where design `current` does not reproduce the ledger, but does not stop on it; the 0 reported above was read from that field.

The synthetic exports in `tests/synthetic.py` make conversions arrive later from `late_from` on, so a delay curve learned on earlier days runs low and calibration has something to correct. They check code behaviour only.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Criteo is untouched. This section reruns the GA4 part on the fixed loader (`replay_ga4.py` defaults, 91 days) with today's engine (main at ce35829).

**The shipped design now fails 3 of 5 GA4 checks, not 2: the campaign-total check still fails, and the delay forecast's under-1 and 1-to-5 bands fail by over-covering.** The verdict (no, it does not pass the pre-set rule) is unchanged and slightly worse.

**Row set.** The study judged forecasts made once calibration could act on their stratum. Rebuilt from the replay ledger: a forecast counts when its `as_of` day is on or after `calibration_first_acted` for its stratum. On today's engine with the old loader that rule reproduces the study's counts exactly (2,413 delay, 295, 984, 1,033, 330 totals), so the rows below are the study's rows. The `conversions,short_history` totals (54, calibration never acts on them) are not judged. It is computed from the ledger's `engine.estimates` and `engine.score_memo` and the replay JSON's `calibration_first_acted`.

**Not rerun.** `calibration_bakeoff.py` no longer reproduces the engine: its `current_mismatch` check reports 4,143 estimates whose logged range the harness's `current` design does not reproduce (the study reported 0). The design columns (before, (a) bands, (b) smooth, pooled with a 7-day half-life) and the failed-check count per design are not rerun. The "shipped" figures below are the engine's own corrected ranges.

| GA4, corrected 80% coverage (pass: 75% to 85%) | Original | Today's engine, old loader | Rerun, fixed loader | Fixed loader, all scored rows |
|---|---|---|---|---|
| Delay, all | 78.0% (2,413) | 86.9% (2,413) | 82.9% (2,802), pass | 84.8% (3,234) |
| Delay, under 1 expected conversion | 82.4% (295) | 98.6% (295) | 98.7% (312), fail | 99.0% (478) |
| Delay, 1 to 5 | 74.7% (984) | 92.3% (984) | 89.3% (1,040), fail | 89.7% (1,126) |
| Delay, 5 to 25 | 79.9% (1,033) | 80.0% (1,033) | 75.2% (1,329), pass at the edge | 77.7% (1,506) |
| Campaign totals, conversions | 71.2% (330), fail | 75.5% (330) | 72.4% (330), fail | 78.4% (444, incl. 54 short-history) |
| Totals where calibration changed the range | not listed | 72.6% (292) | 68.3% (287) | |
| Checks failed | 2 of 5 | 3 of 5 | 3 of 5 | |

- **The totals check does not pass.** On the study's rows it is 72.4%; the 78.4% on all 444 totals counts the short-history stratum (98.1%, never calibrated) and 60 totals made before calibration acted.
- **Most of the move in the delay bands is the engine.** With the old loader today's engine already gives 98.6% (under 1) and 92.3% (1 to 5), against 82.4% and 74.7% originally. The ranges widened between November and today; the loader fix moves them a few points back (92.3% to 89.3%, 80.0% to 75.2%).
- **"GA4 totals swing by week; no design reaches 75%":** not rerun for weekly coverage or the best alternative design (the harness is out).
- **The rate-bias test on GA4 segment conversion rate (weighted error 0.81 to 1.16 under `events`, coverage 71.2% to 59.0%):** not rerun. The engine's conversion-rate ranking now has weighted error 64.4% corrected (45.2% on usable cells) and coverage 78.4% (68.9% on usable cells); see `2026-11-segment-defaults.md` and `2026-11-ranges.md`.
- **Criteo tables, the criteria, the `/r` split and the decisions for the product owner** are unaffected by the GA4 loader and were not rerun. They were produced on the November engine; see the note on engine drift in `2026-11-ga4-replay.md`.
