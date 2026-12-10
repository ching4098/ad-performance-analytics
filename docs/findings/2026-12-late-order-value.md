# Do late orders carry a different value? GA4 and GA360 (10 Dec 2026)

Research question from issue #72: revenue forecasting can reuse the conversion delay curve (revenue = conversions × average order value) only if orders that arrive late are worth the same as orders that arrive early. If they are not, revenue needs its own delay curve. This answers that before any engine code is written.

## Criteria, fixed before the run

Written on 10 Dec 2026 while the data was still downloading, before any order value by delay was computed. They follow the rule posted in issue #72 and add only what it left open.

**Data.** The two public BigQuery samples of the Google Merchandise Store:
- GA4 obfuscated sample, 1 Nov 2020 to 31 Jan 2021 (`ga4_sample`).
- GA360 sample, 1 Aug 2016 to 1 Aug 2017 (`ga360_sample`).

**Order.**
- **GA4:** one distinct `transaction_id` on a `purchase` event. Its value is the largest `purchase_revenue_usd` among its duplicate events, and its date is the first event date. Orders with no value are dropped and counted. Zero values are kept, because conversions count them.
- **GA360:** a session with `transactions > 0`. It counts as `transactions` orders, and its value is `revenue_usd`.

**Delay.** The purchase date minus the user's cohort day, in whole days. The cohort day is the user's first day in the sample, the same cohort day the replays use. The delay buckets are:
- day 0
- days 1 to 6
- days 7 to 29

Orders at 30 days or later are reported and not judged.

**Who is in.**
- Only cohorts with 30 full days of follow-up: a cohort day at least 29 days before the sample's last day.
- Users who were already customers before the sample began are left out, because their delay cannot be measured:
  - **GA4:** users whose `user_first_touch_timestamp` is before 1 Nov 2020.
  - **GA360:** visitors whose first session in the sample has a visit number above 1.

**Statistic.** The mean order value in each bucket, computed as total revenue over total orders. Its 95% interval comes from a percentile bootstrap that resamples users, with 2,000 resamples and seed 72. Resampling users keeps each user's orders together.

**Rule.**
- **Pass (conversions × AOV is allowed):** on both datasets, the 95% intervals of all three buckets overlap pairwise.
- **Fail (revenue gets its own curve):** any pair fails to overlap on either dataset.
- **Inconclusive:** a dataset with fewer than 100 orders in any bucket gives no verdict.

**Reported, not judged.**
- The ratio of each later bucket's mean to day 0's, with a 95% interval.
- The share of 30-day revenue against the share of 30-day orders that has arrived by day 0 and by day 6. If the two shares differ, a 7-day revenue forecast built on the order curve is biased by that much.
- Median order value by bucket, as a check on skew.
- The same means without orders above each dataset's 99th percentile value.

## Answer

**Fail. Revenue needs its own delay curve.** Orders that arrive late are worth more than orders placed on the first day, so revenue cannot be forecast as forecast conversions × one average order value.

| | GA360 (a year) | GA4 (92 days) |
|---|---|---|
| Mean order, day 0 | $86.91 | $65.97 |
| Mean order, days 1 to 6 | $136.47 (1.57× day 0) | $74.27 (1.13×) |
| Mean order, days 7 to 29 | $136.55 (1.57×) | $76.09 (1.15×) |
| Intervals all overlap? | **No**: day 0 is clear of both later buckets | **Yes, barely**: day 0 tops out at $69.32 and days 7 to 29 start at $68.49 |
| Rule | **fail** | pass |

The rule needed a pass on both datasets, and GA360 fails by a wide margin. GA4 points the same way. Its ratio intervals exclude 1 (1.01 to 1.26, and 1.03 to 1.29), so late orders there are also worth more. The overlap test is just too blunt to see a 13 to 15% gap at GA4's size.

**What it would cost to ignore.** A revenue forecast that reuses the order curve divides revenue seen so far by the share of orders seen so far. Revenue arrives later than orders, so that forecast comes out low:

| Forecast made at | GA360 | GA4 |
|---|---|---|
| Day 0: share of 30-day orders vs revenue in | 62.5% vs 51.5%, so **18% too low** | 54.0% vs 50.8%, so 6% too low |
| Day 6 | 80.4% vs 74.7%, so **7% too low** | 77.5% vs 75.6%, so 2.5% too low |

## Results

Produced by `python scripts/late_value.py` on the data described above.

### GA360 (cohorts to 3 Jul 2017, 8,396 buyers, 10,121 orders)

| Delay | Orders | Mean value | 95% interval | Median | Ratio to day 0 (95%) |
|---|---|---|---|---|---|
| day 0 | 5,391 | $86.91 | $82.06 to $91.66 | $39.97 | |
| days 1-6 | 1,550 | $136.47 | $118.98 to $156.58 | $51.97 | 1.57 (1.36 to 1.82) |
| days 7-29 | 1,688 | $136.55 | $123.02 to $151.41 | $55.30 | 1.57 (1.39 to 1.76) |
| day 30+ | 1,492 | $187.00 | $157.30 to $221.54 | $59.99 | 2.15 (1.80 to 2.56) |

- Overlap: day 0 vs days 1-6 no, day 0 vs days 7-29 no, days 1-6 vs days 7-29 yes. **Fail.**
- Left out: 1,273 orders from visitors known before the sample, and 721 from cohorts without 30 days of follow-up. That adds up to the sample's 12,115 transactions.

### GA4 (cohorts to 2 Jan 2021, 2,509 buyers, 2,997 orders)

| Delay | Orders | Mean value | 95% interval | Median | Ratio to day 0 (95%) |
|---|---|---|---|---|---|
| day 0 | 1,542 | $65.97 | $62.43 to $69.32 | $46.50 | |
| days 1-6 | 670 | $74.27 | $67.59 to $82.09 | $50.50 | 1.13 (1.01 to 1.26) |
| days 7-29 | 642 | $76.09 | $68.49 to $83.83 | $49.00 | 1.15 (1.03 to 1.29) |
| day 30+ | 143 | $67.75 | $59.07 to $77.80 | $50.00 | 1.03 (0.89 to 1.19) |

- Overlap: all three pairs yes. **Pass**, by $0.83 at the closest pair.
- Left out: 821 orders from users first touched before 1 Nov 2020, and 633 from cohorts without 30 days of follow-up. Together with the transaction id `(not set)`, that adds up to the 4,452 distinct ids in the sample.
- **Also left out, by the order definition:** 906 purchase events with no usable id (883 `(not set)` and 23 missing), worth $31,817, or 8.8% of GA4 purchase revenue. They cannot be deduplicated, so they are not orders under the criteria. See the checks for what including them does.

### Checks

- **Not a few large orders.** Without orders above the 99th percentile ($1,192.62 on GA360 and $386.32 on GA4), the pattern holds on GA360: $79.15, $99.01 and $113.27. On GA4 it mostly disappears: $62.74, $69.00 and $66.87. Medians rise with delay on both datasets.
- **Not repeat buyers.** A buyer's later orders could be bigger and fill the later buckets. Keeping only each buyer's first order, a check added after the first run, gives the same picture. GA360: $86.92, $142.64 and $124.89. GA4: $66.42, $77.83 and $80.26. People who take longer to decide buy bigger baskets.
- **GA4 with the id-less purchases counted.** Counting each of the 906 id-less purchase events as one order, a check added after the run, gives 3,413 orders. The means are $62.52 at day 0 ($59.32 to $65.82), $70.27 at days 1 to 6, and $74.07 at days 7 to 29 ($66.49 to $82.27). Day 0 and days 7 to 29 no longer overlap, so GA4 would fail too. Those purchases are cheap ($35 on average) and mostly same-day, which lowers the day-0 mean.
- **A fix found while running.** The first run grouped GA4 orders by user and transaction id. 15 transaction ids appear under two users, so those orders were counted twice, which the criteria rule out ("one distinct `transaction_id`"). On that run GA4 failed, by $0.07. After grouping by transaction id alone, the counts match the sample and GA4 passes by $0.83. The criteria were not changed. The same fix also made the "left out" counts count orders, not GA360 sessions.
- **So GA4's verdict sits on a knife edge.** It flips with a duplicate fix and with the id-less purchases. Its direction mostly does not: the main run, the first-order check and the id-less check all have late orders worth 12 to 21% more than day 0. The main run's ratio intervals are above 1; the checks have no ratio intervals. The trimmed check is the exception at 7 to 10%, where the gap mostly disappears. The overall answer rests on GA360. It fails by a wide margin, and its first-order and trimmed means show the same gap.

## What this means for the product

1. **Forecast revenue with its own curve.** The delay model in the engine already learns how conversions arrive by age. Fitting the same model with each order weighted by its value gives a revenue curve. The 7- and 30-day revenue forecasts and their 80% ranges then need their own replay on GA4 and GA360 before they ship. That is issue #72's second rule.
2. **ROAS ranges inherit this.** ROAS is the revenue range over spend, so building it on conversions × AOV would make early ROAS look worse than it will end up, by up to 18% on day 0 on GA360.
3. **The bias is largest early and fades by day 7.** A 30-day revenue forecast read on day 6 would be 2.5 to 7% low with the order curve. On day 0 it would be 6 to 18% low.

## Limits

- **One shop, twice.** Both samples are the Google Merchandise Store, four years apart. A store with different products or prices may differ. No public dataset has revenue with timestamps from another shop.
- **Delay is time from the first visit, not from an ad click.** Both samples credit an order to the user's first day in the sample. On a real ad platform, value is reported per click or view, with that platform's attribution window.
- **The overlap rule is blunt.** Two 95% intervals can overlap while the difference between them is clearly not zero, as GA4 shows. A future rule should judge the ratio interval instead. It is not changed here, after the fact.
- **Obfuscated data.** Google obfuscates both samples, and revenue is as recorded, with tax, shipping and refunds as Google left them.

## Reproduce

```
adperf fetch ga360_sample
adperf fetch ga4_sample -o start=2020-11-01 -o end=2021-01-31
adperf load ga360_sample ga4_sample
adperf build
python scripts/late_value.py [--dataset ga4|ga360] [--json]
```

The fetches need `ADPERF_GCP_PROJECT` and application-default credentials (`docs/data-sources.md`). On 10 Dec 2026 they ran inside the BigQuery sandbox.
