# Can revenue totals be delay-corrected? GA4 and GA360 replay (10 Dec 2026)

This is the second research rule of issue #72. `2026-12-late-order-value.md` found that late orders are worth more than same-day orders, so revenue needs its own delay curve. This asks whether a value-weighted delay curve forecasts a channel's 7-day and 30-day revenue well enough to ship, with honest 80% ranges.

The engine's delay forecast and campaign total are hard-wired to conversion counts (`src/adperf/engine/_delay.py`, `_totals.py`). So this replay copies the method offline in `scripts/revenue_replay.py` and does not change engine code.

## Criteria, fixed before the run

Written on 10 Dec 2026, before any revenue forecast was computed.

**Data.**
- GA360 sample, 366 days.
- GA4 sample, 92 days.

Cohorts and channels follow the existing replays:
- A user's cohort day is their first day in the sample.
- Their channel is the first session's `channelGrouping` on GA360, or first-touch medium on GA4 (`scripts/replay_ga360.py`, `scripts/replay_ga4.py`).
- Every user is kept, as the engine would see them.
- GA4 purchases are deduplicated by `transaction_id`. A purchase with no usable id (`(not set)` or missing) counts once per user and timestamp.

**Target.** A channel's **revenue total**: the revenue of cohort days `d-h+1 .. d` arriving within `h` days of each cohort day. It is forecast on day `d` for `h = 7` and `h = 30`. It is scored once every cohort day in it has reached age `h`. Day cells, one cohort day and one channel, are reported, not judged.

**Methods.** Each forecasts a day cell from the revenue seen so far at age `a`, then sums the cells into the total.
- `seen`: the revenue seen so far (baseline).
- `order_curve`: seen ÷ the pooled share of `h`-day **orders** that had arrived by age `a`. This is what conversions × average order value implies.
- `value_curve`: seen ÷ the pooled share of `h`-day **revenue** that had arrived by age `a`.
- `value_own` (**judged**): each channel's revenue share, shrunk to the pooled one as the engine shrinks conversion shares. The formula is `(seen_c + k·pooled) / (final_c + k)`, where `k` is 50 orders' worth of revenue at the pooled mean order value.

Shares are fitted on day `d` from cohorts that had reached age `h` by `d`, over all history so far.

**Ranges.** The 80% range for a total is its point times the 10th and 90th percentiles of `log((actual+1)/(forecast+1))`. Those percentiles come from earlier totals of the same method and horizon whose actuals were known by day `d`. A total needs 30 such earlier totals to get a range. The lower bound is floored at the revenue seen.

**Scored set.** Totals made on days with at least `2h` matured cohort days and a range for every method. All methods are scored on the same totals.

**Rule, per horizon and dataset (from issue #72).**
- **Pass:**
  - `value_own`'s volume-weighted error, Σ|forecast − actual| ÷ Σactual, is below `seen`'s;
  - and its 80% ranges cover between 75% and 85% of actuals.
- **Judged:** `h = 7` on GA4 and GA360, and `h = 30` on GA360.
- **Not judged:**
  - `h = 30` on GA4: 92 days leave no day with 60 matured cohort days and 30 scored earlier totals.
  - Any judged cell with fewer than 100 scored totals is inconclusive.

**Reported, not judged.**
- `value_curve` and `order_curve` beside `value_own`, so the gain from a value curve over the order curve is visible.
- The sum ratio, Σforecast ÷ Σactual, per method.
- Coverage by size of the actual total, in bands `< $100`, `$100–1k`, `$1k–10k` and `≥ $10k`.
- Day-cell error by age, for `value_own`, `order_curve` and `seen`.

## Answer

**Pass on all three judged cells.** A channel's 7-day and 30-day revenue totals can be delay-corrected with a value-weighted curve. The forecasts beat "seen so far" and their 80% ranges cover 77 to 82% overall.

| | GA360, 7-day | GA360, 30-day | GA4, 7-day |
|---|---|---|---|
| Totals scored | 2,632 | 1,712 | 324 |
| Weighted error, `value_own` vs `seen` | 13.4% vs 15.0% | 7.2% vs 15.7% | 9.0% vs 15.1% |
| Sum ratio, `value_own` | 1.000 | 1.015 | 0.992 |
| 80% coverage, `value_own` | 81.5% | 77.2% | 79.6% |
| Rule | **pass** | **pass** | **pass** |

There are two catches, and both affect what should ship.

1. **The order curve is slightly more accurate, but biased low.** `order_curve` has the lowest weighted error in every cell: 12.0%, 6.7% and 8.4%, against 13.4%, 7.2% and 9.0% for `value_own`. But it under-forecasts: the sum ratio is 0.960, 0.971 and 0.977. The value curves are unbiased (0.992 to 1.015). This matches `2026-12-late-order-value.md`. Late revenue is larger, so the order curve comes out low. Revenue is lumpy, though, so a value-weighted share moves more with a few large orders, which costs about a point of error. Totals mix ages 0 to 6, so the order curve's bias is 2 to 4% here, not the 18% of a single same-day cohort.
2. **Ranges are honest overall but not by size.** Within `value_own`'s judged 77 to 82%, coverage swings from 46% to 93% across the size bands, and it differs by dataset. On GA360's 7-day totals, totals under $100 are over-covered (93.2%), $100 to $1k under-covered (65.7%), and $10k+ under-covered (54.5%, n 44). The conversion totals had the same kind of problem (`2026-11-campaign-totals.md` judged 70 to 90% per band). The engine solves it for counts with size-band calibration, and revenue would need the same.

**Day cells are worse than "seen so far".** For a single cohort day, dividing lumpy revenue by a share adds error. `value_own` is at 39.3% against 33.5% on GA360 at age 0. Only the sum over a week or a month gains. So a revenue forecast should be shown as a total, not per day.

## Results

Produced by `python scripts/revenue_replay.py`.

### GA360, 7-day totals (2,632 totals over 8 channels, made from 31 Aug 2016)

| Method | Weighted error | Sum ratio | 80% coverage |
|---|---|---|---|
| seen | 15.0% | 0.850 | 90.0% |
| order_curve | 12.0% | 0.960 | 81.4% |
| value_curve | 13.3% | 1.000 | 79.9% |
| value_own | 13.4% | 1.000 | 81.5% |

- `value_own` coverage by actual size: < $100 93.2% (n 1,132), $100-1k 65.7% (n 475), $1k-10k 76.8% (n 981), ≥ $10k 54.5% (n 44).
- Day cells, weighted error by age (seen / order_curve / value_own): age 0 33.5 / 34.0 / 39.3%, age 1 22.6 / 25.4 / 29.4%, age 3 13.3 / 16.9 / 18.4%, age 6 2.5 / 4.3 / 4.7%.

### GA360, 30-day totals (1,712 totals over 8 channels, made from 1 Dec 2016)

| Method | Weighted error | Sum ratio | 80% coverage |
|---|---|---|---|
| seen | 15.7% | 0.843 | 88.0% |
| order_curve | 6.7% | 0.971 | 76.2% |
| value_curve | 7.2% | 1.014 | 76.3% |
| value_own | 7.2% | 1.015 | 77.2% |

- `value_own` coverage by actual size: < $100 81.4% (n 499), $100-1k 54.1% (n 318), $1k-10k 66.1% (n 257), ≥ $10k 89.8% (n 638).
- Day cells (seen / order_curve / value_own): age 0 47.8 / 43.7 / 51.6%, age 7 22.6 / 25.0 / 28.1%, age 14 12.9 / 15.4 / 17.8%, age 29 0.5 / 0.9 / 1.2%.

### GA4, 7-day totals (324 totals over 6 channels, made from 2 Dec 2020)

| Method | Weighted error | Sum ratio | 80% coverage |
|---|---|---|---|
| seen | 15.1% | 0.849 | 71.9% |
| order_curve | 8.4% | 0.977 | 74.4% |
| value_curve | 8.7% | 0.998 | 73.5% |
| value_own | 9.0% | 0.992 | 79.6% |

- `value_own` coverage by actual size: < $100 46.2% (n 26), $100-1k 73.4% (n 79), $1k-10k 87.5% (n 200), ≥ $10k 68.4% (n 19).
- Day cells (seen / order_curve / value_own): age 0 35.8 / 31.0 / 32.0%, age 1 22.2 / 20.5 / 21.2%, age 3 12.6 / 14.2 / 15.4%, age 6 2.7 / 3.9 / 4.1%.

### GA4, 30-day totals

Not runnable, as stated before the run. 92 days leave no day with 60 matured cohort days and a month left to score.

## What this means for the product

1. **Revenue totals pass the research gate, but on one shop.** The method holds on both samples for 7-day totals and on GA360 for 30 days. Both samples are the Google Merchandise Store, so this is one shop tested twice. Before revenue totals ship, they need a replay on a second business.
2. **Use the value curve, and accept about a point more error for no bias.** A forecast that is low by 2 to 4% on average makes ROAS look worse than it will be, and a reader can't tell from a single number. An unbiased point with an honest range is the better trade.
3. **Show totals, not daily revenue forecasts.** Day cells are worse than the revenue seen so far.
4. **Size-band calibration is the open work.** The engine's calibration (`_calibration.py`, size bands and `widen`) is built for counts, with whole numbers and a +0.5 log offset. Revenue needs bands in money and no whole-number rounding. Until then, a revenue range is honest only on average.
5. **Engine work this implies:**
   - a revenue metric;
   - the delay share and the shrink weighted by value, in place of the order counts in `_delay.py`;
   - `CampaignTotal` over revenue;
   - calibration in money;
   - a contract bump with revenue and ROAS fields.

   Each part needs its own replay through the engine before it ships.

## Limits

- **Channels, not campaigns.** Both samples have 6 to 8 first-touch channels, with no ad campaigns and no spend. Real campaigns are smaller and their revenue lumpier, which favours the pooled curve and widens ranges.
- **One shop, twice.** Both samples are the Google Merchandise Store.
- **Simplified ranges.** This replay takes empirical quantiles of past log ratios, not the engine's spread model with calibration. The engine version needs its own replay.
- **GA4 has one horizon.** Its 30-day totals cannot be tested.

## A side finding: the GA4 conversion replay drops 882 purchases

`scripts/replay_ga4.py` deduplicates purchases with `partition by coalesce(transaction_id, user || ts)`. The id `(not set)` is a string, not null, so all 883 `(not set)` purchase events fall into one partition and count as one order. The 883 events are worth $30,489. The GA4 conversion replay (`2026-11-ga4-replay.md`, 4,475 transactions) is therefore short 882 purchases, about 16% of the corrected count. `scripts/revenue_replay.py` counts them once per user and timestamp. The fix to `replay_ga4.py`, with a rerun, is in PR #98 and the correction section of `2026-11-ga4-replay.md`.

## Reproduce

```
python scripts/revenue_replay.py [--dataset ga4|ga360] [--horizon 7|30] [--json]
```

Run it from `scripts/`, with `PYTHONPATH=src` and the warehouse from `2026-12-late-order-value.md` (`--warehouse` to point elsewhere).
