# Five years of real brand data: the Conjura replay (25 Nov 2026)

Every earlier engine result rests on about a month of data: 30 days of Criteo and 92 days of GA4. This note replays a real dataset that spans almost five years: the Conjura multi-region marketing-mix (MMM) dataset on Figshare (CC BY 4.0, Anderson 2024, doi:10.6084/m9.figshare.25314841.v3). It covers 143 series (93 anonymised eCommerce brands, some split by territory), daily from 2019-07-21 to 2024-06-02. It has spend, clicks and impressions per paid channel, and purchases per brand. **The publisher does not name the system that collected the numbers.** Every result below carries that caveat.

The engine is unchanged (`src/adperf/engine/` is untouched on this branch). New code is the `conjura_mmm` source, its staging SQL, `scripts/replay_conjura.py` and tests.

Reproduce (all warehouses are scratch files):

- `adperf fetch conjura_mmm` (or `Source.fetch`), then build staging.
- `python scripts/replay_conjura.py replay --source <warehouse> --series 20 --seed 0` (2.8 hours).
- `python scripts/replay_conjura.py changes --source <warehouse> --series 40 --seed 0 --lags 0,3,7` (45 minutes).
- `python scripts/replay_conjura.py replay ... --series 20 --seed 0 --restate-days 0 --days 240` (each day uploaded once).

## Answer

Pass rules were fixed before the first run, with the same bands as the earlier findings. They are in the script's docstring.

| Question | Answer on Conjura | Earlier replays |
|---|---|---|
| P1 placebo flags (at most 10%) | **10.2%, fails by 0.2 points** (n 5,390 placebo pairs; the sampling error is about ±0.8 points) | Criteo 7.5%, GA4 6.6% |
| P2 flags that persist (at least 75%) | **68.0%, fails** (n 1,908). The truth's own ceiling is 73.0%: large matured moves persist only that often, whatever the detector | Criteo 64.3% (ceiling 77.1%), GA4 78.4% |
| P3 traffic-confirmed shifts detected (at least 50%) | **44.4% with clicks, 45.2% with spend; fails** (n 1,318 and 1,477) | Criteo 52.8%, GA4 not judged (n 15) |
| P4 early calls agree with matured calls (at least 90%) | **100%, passes trivially.** Nothing arrives late, so early equals matured | Criteo 98.7%, GA4 99.8% |
| P5a segment named early = named once matured (at least 80%) | **100%, passes trivially**, for the same reason | Criteo 94.1%, GA4 98.5% |
| P5b named segment's own move persists (at least 70%) | **Not measurable on purchases.** The file has no purchases per channel. On the channel's own clicks: **70.0%, passes at the line**, below the 72.1% of the raw largest mover (n 1,858) | Criteo 63.1%, GA4 79.0% |
| Does change detection hold over years and seasons? | **Its rates are stable across years.** P2 is 63% to 71% in each year from 2020 to 2024. In November and December, 57% of brand-weeks are flagged, against 31% in the rest of the year. P3 is 60% in that season and 39% outside it | One month each |
| What does the delay correction do with final numbers? | **It learns that purchases arrive complete.** All 132,591 day forecasts equal what had arrived (ratio 1.000000). Calibration shrinks their ranges to its floor (widen 0.05). Error is exactly 0, as it is for both baselines | Criteo, GA4: real delays |
| With each day uploaded only once? | **The delay forecast and campaign total refuse to run.** They say: "Needs the same dates uploaded again 7 or more days after delivery". They do not say "too early" | |
| Campaign totals and cost per purchase | **Exact, and not a test.** 18,962 totals and 17,086 costs per purchase, all equal to the outcome. The ledger's totals equal the file's sums to 5e-10 | Criteo 6.0%, GA4 7.7% volume-weighted error |
| Channel ranking on click rate | **Passes overall, fails one band by 0.05 points.** Corrected coverage is 79.7% (52,855 scored forecasts). By band of expected clicks: 86.1%, 82.1%, 77.2%, **74.95%**, 78.4%, 81.7% | Criteo 80.3% after the ranges fix |
| Change-detection next-window ranges | **Raw ranges pass, calibration breaks them.** Raw coverage is 80.1% overall, 81.3%, 81.3% and 77.7% in the bands with 200 or more forecasts. Corrected coverage is 40.5% overall, and 35% to 48% by band | Criteo 77.5%; GA4 63.8% corrected |
| Does calibration settle once it has many scored weeks? | **No. It gets worse.** On next-window forecasts, every calibrated range (5,384 of 5,384) has its low end set to the `naive` baseline. The engine treats `naive` as a floor, and for this forecast it is not one (root cause below). | GA4 showed the same drop, 83.6% raw to 63.8% corrected |

Strict reading: change detection fails P1 (narrowly), P2 and P3. It passes P4 and P5a only because the data has no delay. Segment click-rate ranges fail one band by a hair. The delay forecast and campaign totals cannot be tested on this data. The largest finding is an engine defect that the long replay exposes: calibration halves the next-window ranges of change detection.

## The calibration defect (change-detection next-window ranges)

`engine/_calibration.py::correct` keeps every corrected count at or above the forecast's `naive` baseline: "A count is never put below the naive count already seen". That is right for a delay forecast. Its `naive` is what has already arrived for the same days, and those days can only gain purchases.

`ChangeDetection` logs its next-window forecast with `{"naive": seen, "before": prev}` (`engine/_changes.py`, the `Commitment` near the end of `_findings`). Its `seen` is what has arrived in **this** window. That is no floor on the **next** window. With complete data, `seen` equals the point. So once calibration acts, the corrected low end sits on the point, and the lower half of the range is gone.

Evidence from the 40-series ledger:

| Stratum | Calibrated forecasts | Low end on `naive` | Corrected width / raw width | Mean widen |
|---|---|---|---|---|
| steady | 3,455 | 3,455 | 0.515 | 0.833 |
| shift | 1,929 | 1,929 | 0.925 | 1.369 |

The widen factors are close to 1, so the fitted correction is mild. The floor alone takes coverage from 85.7% to 40.7% on steady calls and from 69.9% to 40.0% on shift calls. On Criteo and GA4, late purchases keep `seen` below the point, so the floor cuts less. That explains GA4's drop from 83.6% raw to 63.8% corrected in `2026-11-ranges.md`. The defect needs a tracked issue and an engine fix. The fix is outside this branch's remit: the floor should apply only when `naive` counts part of the same target. `replay_conjura.py changes` reports the check as `naive_floor`.

## Method

**Data.** The `conjura_mmm` source downloads version 3 through Figshare's public API. It checks the data CSV (MD5 `84fc8f32…`, 36,690,121 bytes) and the dictionary against Figshare's MD5 and size, and lands Parquet: 132,759 rows, 143 series, 93 brands, no duplicate series-days and no gaps. Staging gives one row per series-day (`stg_conjura_mmm_daily`) and one per series, day and paid channel with a value (`stg_conjura_mmm_channel`, 397,053 rows).

**Mapping, and why.** Nothing here is invented. Each choice keeps a number where the file puts it:

- **Entity = one series** (a brand in one territory, or its "All Territories" roll-up). Account and campaign are both the series id. A roll-up is the sum of its own countries, and series use 14 currencies. Any account that held several series would add a roll-up to its parts, or pounds to yen.
- **Total cut.** `conversions` = `ALL_PURCHASES`, the brand's web purchases from every source, paid or not. `spend`, `clicks` and `impressions` are the sums over the series' paid channels that day. `conversion_value` = original price minus gross discount: merchandise value after discount, before shipping, tax and returns, none of which the file has.
- **Channel cut** (`x_channel`, a file-local dimension). Spend, clicks and impressions per paid channel, with no conversions. Purchases are per brand, and splitting them across channels would be inventing an attribution.
- **Uploads.** The numbers are final as published. Day d's upload restates days d-7 to d at those same final values. Each day therefore has a version at every age up to 7, which the engine's maturity rules need, and no number changes between versions. A second replay uploads each day once (`--restate-days 0`).

**Samples.** Replaying every day of every brand was too slow: day costs grew to 2 seconds with 10 series active. Series were drawn at random with seed 0 from the sorted ids. The replay uses 20 series: 18,982 series-days, 55,401 channel rows and 1,753,274 purchases over 1,753 days, 2019-08-16 to 2024-06-02. Thirteen of the series are "All Territories" series. Change detection uses 40 series: 37,648 series-days and 4,634,834 purchases. 17 series are in both samples. Rows are not reordered or altered.

**Change detection** uses `scripts/changes.py`'s judge, unchanged, on answers from `ChangeDetection(noise="day")`, the shipped detector. Window ends step by 7 days, so the weekly comparisons do not overlap, unlike the earlier runs. Maturities are 0, 3 and 7 days. Two lines are judged in `replay_conjura.py`, because `changes.py` reads them from per-segment purchases, which this file does not have:

- **P3 by spend**: the same test, with the series' paid spend moving 25% or more in place of clicks.
- **P5b by clicks**: whether the named channel's own clicks move persists into the next window.

**Not reported:** P5c (account total to campaign). `changes.py` sums every campaign into one total per window. Here that would add roll-ups to their own countries, so the line is meaningless.

## Results beside the earlier replays

### Change detection

| | Conjura (40 series, 5 years) | Criteo (day model) | GA4 (day model) |
|---|---|---|---|
| Matured comparisons | 5,409 (weekly, not overlapping) | 12,020 (daily, overlapping) | 474 |
| Flag rate on real comparisons | 35.8% | 30.7% | 37.0% |
| P1 placebo | 10.2% | 7.5% | 6.6% |
| P2 persist / ceiling | 68.0% / 73.0% | 64.3% / 77.1% | 78.4% / 84.4% |
| P2 for unflagged changes | 57.0% | 53% | |
| P3 (clicks) / by spend | 44.4% / 45.2% | 52.8% | not judged |
| P3 at 25 to 50% / 50%+ | 35.2% / 55.8% | 36% / 76% | |
| P3 by band 30-99 / 100-299 / 300+ | 28% / 36% / 48% | 48% / 49% / 60% | |
| Median purchase move on P3 shifts | 1.24x | 1.37x | |
| P4 / too early at day 0 | 100% / 0.0% | 98.7% / 32.5% | 99.8% / 29% |

By year (window end), from the same answers:

| Year | Comparisons | Series | Flag rate | P2 | P3 |
|---|---|---|---|---|---|
| 2020 | 449 | 12 | 41.9% | 70.7% (188) | 52.1% (146) |
| 2021 | 940 | 24 | 37.3% | 63.4% (350) | 39.1% (215) |
| 2022 | 1,631 | 38 | 36.2% | 66.3% (590) | 43.1% (383) |
| 2023 | 1,811 | 39 | 34.1% | 71.1% (609) | 44.8% (442) |
| 2024 (to June) | 538 | 29 | 33.5% | 69.1% (162) | 48.3% (120) |
| Nov to Dec, all years | 938 | 40 | 56.7% | 68.2% (529) | 59.8% (351) |
| Jan to Oct, all years | 4,471 | 40 | 31.4% | 67.9% (1,379) | 38.8% (967) |

### Forecasts and calibration (20-series replay)

| Analysis | Scored | Raw coverage | Corrected coverage | Corrected weighted error | Baselines |
|---|---|---|---|---|---|
| Delay forecast, age 0 to 6 days | 18,902 to 18,908 each | 67.85% | 100% | 0 | 0 (seen so far, pooled curve) |
| Campaign total, purchases | 18,962 | 60.7% | 100% | 0 | 0 |
| Campaign total, cost per purchase | 17,086 | 100% | 100% | 0 | 0 |
| Segment click rate, usable | 52,855 | 75.2% | 79.7% | 20.1% | 19.5% (window rate) |
| Segment click rate, thin | 3,268 | 84.5% | 83.8% | 98.7% | 147% |

Calibration first acted on day 16 for click rate and on days 40 to 46 for the delay forecasts and totals.

## What limits each number

- **Delay forecast and campaign total.** There is nothing to forecast. Every point equals the outcome (largest gap 0). The raw ranges have zero width: 132,360 of 132,591 have lo = hi = point. Raw coverage of 67.85% is a floating-point artefact. The scorer tests `lo <= actual <= hi` on a zero-width range, and about a third of points differ from the outcome in the last bits (inferred: each missed outcome prints equal to its point, yet fails the test). Corrected coverage is 100% because the `naive` floor (the defect above) sets the low end to the outcome exactly. The 75% to 85% band, the beats-baselines line and the self-correction line all assume uncertainty that this data does not have. These rows are reported, not judged.
- **P1** is 10.2% against a 10% line, with about ±0.8 points of sampling error. Weekly ends make the 5,390 pairs nearly independent, which the Criteo and GA4 pairs were not. The placebo measures day noise only. Conjura's day noise may be wider than the day model's fit: brand purchases swing with promotions that a weekday split does not remove.
- **P2** is limited by the truth more than by the detector. Large matured moves persist only 73% of the time, and a flagged move persists 68% against 57% for an unflagged one. Many real moves are one-week events, such as sales and launches, and persistence counts them as false alarms.
- **P3** is limited by how purchases follow traffic here. Paid clicks are part of a brand's traffic, and purchases include organic, direct and email buyers. A 25% move in paid clicks moved purchases by a median 1.24x. Detection rises with size: 56% for 50%+ moves and 48% at 300+ purchases. It is 60% in November and December, when traffic and purchases move together.
- **P4, P5a** pass by construction. Early answers read the same final numbers as matured ones, and the engine's learned curve is exactly 1.
- **P5b** on clicks is a different truth from Criteo's. The engine names a channel by splitting the brand's purchase change by click share, because its segments have no purchases (`_changes.py::_segments` falls back to clicks). That names the channel whose clicks moved most in absolute terms. Whether its purchases moved is unknowable from this file.
- **Segment click rate.** The 25-to-100 band covers 74.95% (n 4,558, about ±1.3 points), and fails only on the strict line. The ranking itself mostly says that search ads get clicked more than social ads. Google paid search is the top pick in 68.8% of answers and Meta Facebook in 18.5%. The same channel is still on top 28 days later 86.2% of the time. Thin-stratum calibration fits extreme widen factors (median 1.0, 99th percentile 190,151, maximum 590,463). Its coverage stays at 83.8%, so the effect is hidden, but the fit is unstable. That is an open question for the calibration owner.
- **Samples.** 20 and 40 of 143 series. Totals per series are exact, so the sample limits generality, not arithmetic. Brands are anonymised, so a series' business model is unknown beyond its vertical.
- **Provenance.** The collection system is not named. The dictionary says spend is "all spend on this channel, regardless of its purpose", and that branded search and affiliate spend are not tracked.

## What it means for the product

- **Weekly review.** Over five years and 40 brands, the detector's behaviour is stable from year to year. It is not well matched to brand-level purchases. A third of brand-weeks are flagged, and over half in the holiday season. A flagged move persists two times in three, against 57% for an unflagged one, while the placebo flags 10% by chance. A brand user would see too many "real shift" calls in November and December. The brief needs the shrunk-size ranking that change-detection.md proposed, or a seasonal baseline.
- **Final numbers.** When an upload never restates a day, the delay forecast and totals refuse to run. They should instead say "this source reports final numbers". With restated final numbers, they quietly learn a curve of exactly 1. Both behaviours are honest. The first is confusing, because the refusal tells the user to upload again, which would not help.
- **Ranges.** The next-window range the weekly review shows is too narrow by about half once calibration acts. This affects every dataset, not only Conjura. Fix it before showing those ranges to users.
- **Attribution to channel.** Without per-channel purchases, "which channel drove the change" is a statement about clicks. The explanation should say so, not imply purchases.

## Reconciliation notes (deviations from engine-core.md and the brief)

- **No engine change.** The calibration floor defect and the thin-stratum widen factors are reported here, not fixed. The floor needs a tracked issue.
- **`x_channel`** is a file-local dimension. `DIMENSIONS` has no channel. `publisher_platform` and `network` were rejected because Conjura's channels mix network (Google, Meta) with format (shopping, video).
- **Uploads restate unchanged values.** The brief allowed each day's final values. A restating upload holds the same values and gives the engine the versions its maturity rules read. The once-only variant is reported beside it.
- **Change detection ran with weekly window ends and maturities 0, 3 and 7**, not daily ends and maturities 0 to 7. That cut the runtime about sevenfold. P4 has no late data to test anyway.
- **P3 by spend, P5b by clicks** are added lines, judged against the original bands. **P5c is not reported.**
- **Sampling.** 20 series for the daily replay, 40 for change detection, both drawn with seed 0.
- **`scripts/replay_conjura.py` imports `scripts/changes.py`** for `answers`, `matured_days` and `judge`, so the judging code is shared, not copied.

The test CSV in `tests/test_conjura_mmm.py` is a small synthetic frame with the real file's header; no number here comes from it.

## Correction (2026-12-11): the GA4 comparison column is stale

The GA4 column in this note's comparison tables (P1 6.6%, P2 78.4%, P3 not judged at n 15, P4 99.8%, P5a 98.5%, P5b 79.0%, 63.8% corrected coverage, 7.7% volume-weighted total error) came from the GA4 replay with the faulty loader (4,475 conversions instead of 5,357; see `2026-11-ga4-replay.md`). On the fixed loader with today's engine: P1 6.5%, P2 76.9%, P3 not judged (n 19, 42.1%), P4 99.7%, P5a 96.8%, P5b 77.3% (see `2026-11-change-detection.md`); change-detection corrected coverage 74.5% (`2026-11-ranges.md`); total error 7.7% raw, 8.2% corrected (`2026-11-campaign-totals.md`). No Conjura figure and no Conjura verdict changes. The Criteo column was produced on the November engine and was not rerun.
