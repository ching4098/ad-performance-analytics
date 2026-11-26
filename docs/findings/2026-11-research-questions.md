# Research questions on the public data (10 Nov 2026)

Each question was chosen because its answer decides something about what to build. Reproduce with `python scripts/research.py {delay|quit|uplift|groups}` and `python scripts/delay_model.py`.

## Summary

| Question | Answer | What it decides |
|---|---|---|
| Can you judge a campaign after one day? | The ranking holds. The volumes do not. | Early dashboards can rank campaigns but need a per-campaign delay correction before forecasting totals. |
| When do people quit a video? | Between seconds 5 and 12, and it depends on the viewer, not the video. | Log seconds watched per viewer. Randomise by viewer and plan for 500 to 2,500 viewers per arm. |
| Does uplift targeting beat targeting likely buyers? | No. On Hillstrom and Criteo Uplift the simpler likely-buyer ranking is as good or better. | Rank by a plain conversion model first. Who you target matters far more than which of the two methods ranks them. |
| Can a per-campaign delay model fix early forecasts? | Yes. Median error at day 1 falls from 26% to 7%. | Build it into any dashboard that reports recent campaigns. |
| What drives clicks on a Japanese store? | The item, by a wide margin. Slot position barely matters. | Creative and product choice deserve more analysis time than placement. |
| Do groups differ in what they click? | Yes, modestly, by category and price. | Segment analysis is worth doing at group by product level, not group level. |

## 1. Judging a campaign early (Criteo)

338 campaigns with at least 2,000 clicks and 100 conversions, covering 88% of clicks. Each conversion is counted once, on its last click. Conversions are tracked for 30 days after the click, so nothing is cut off.

| Read after | Conversions seen | Slowest and fastest 10% of campaigns | Rank match with final | Pairs in the wrong order |
|---|---|---|---|---|
| 1 hour | 39% | 16% to 53% | 0.86 | 16% |
| 1 day | 52% | 32% to 66% | 0.95 | 9% |
| 3 days | 63% | 45% to 75% | 0.97 | 6% |
| 7 days | 74% | 61% to 83% | 0.99 | 4% |
| 14 days | 85% | 76% to 91% | 1.00 | 2% |

- After one day, 94% of the final top tenth of campaigns are already in the top tenth.
- Campaigns differ a lot in speed. One day in, a slow campaign has shown a third of its conversions and a fast one two thirds.
- Scaling every campaign's day-1 count by the average completion rate gets the final total wrong by more than 20% for 61% of campaigns. The typical error is 25%.

So an early read is good for "which campaigns are better" and bad for "how many conversions will this one get". A forecast needs each campaign's own delay curve.

## 2. When people quit (KuaiRec)

3.8M views of videos 7 seconds or longer, small matrix.

| Second | Still watching |
|---|---|
| 1 | 98% |
| 3 | 92% |
| 5 | 81% |
| 7 | 58% |
| 10 | 23% |
| 15 | 6% |
| 30 | 1% |

- Few people leave in the first 3 seconds (2 to 3% per second). Leaving peaks at 26 to 29% per second between seconds 7 and 12, then slows.
- The curve is the same for 8-second and 60-second videos, to within a point. Play time and video length have a correlation of 0.004.
- Who is watching explains 16% of the variance in leaving within 5 seconds. Which video it is explains 0.2%.
- For videos of 10 seconds or more, 85% of views end more than a second before the video does.

This corrects the first-pass file, which credited the video with 42%. That number used quitting as a share of video length and so measured length.

A video having almost no effect on watch time is odd. The first rows match the official release, so the mirror is faithful, but the cause may be how Kuaishou's feed or logging worked. Treat it as a property of this dataset until our own player confirms or contradicts it.

Planning a skip experiment (detecting a drop in the 18.5% five-second quit rate, 80% power):

| Change to detect | 1 view per viewer | 10 views each | 30 views each |
|---|---|---|---|
| 5 points | 842 | 208 | 161 |
| 3 points | 2,461 | 606 | 469 |
| 2 points | 5,670 | 1,396 | 1,079 |

Numbers are viewers per arm. More views per viewer help less than they seem to, because one viewer's views resemble each other.

## 3. Uplift targeting against likely-buyer targeting

Both use gradient-boosted models and five random splits. "Likely buyer" ranks people by predicted conversion when shown the ad, which is close to what ad platforms optimise. The measure is extra conversions per 1,000 people when only the top slice is treated.

Hillstrom, site visit (real). Treating everyone gives 62 extra per 1,000.

| Slice treated | Uplift | Likely buyer | Random |
|---|---|---|---|
| Top 10% | 8 | 9 | 6 |
| Top 30% | 22 | 24 | 17 |
| Top 50% | 35 | 35 | 31 |

- On Hillstrom the two methods are level and both only slightly beat random. Hillstrom purchase gives the same picture with more noise.
- Lenta showed no targeting signal in the first pass.

Criteo Uplift v2.1 (real, 2M of 14M users sampled, three splits). Treating everyone gives 10.8 extra visits per 1,000.

| Slice treated | Uplift | Likely buyer | Random |
|---|---|---|---|
| Top 10% | 6.2 | 5.5 | 1.1 |
| Top 20% | 7.9 | 8.1 | 2.1 |
| Top 50% | 9.5 | 10.3 | 5.0 |

- Uplift is slightly ahead at the top 10% and behind everywhere else. For purchases, likely-buyer targeting is ahead at every slice (0.91 against 0.74 extra per 1,000 at the top 10%).
- Both methods crush random. The top 20% of users carry about three quarters of the whole effect on visits.

So on both datasets the simpler method is as good or better. This tested one uplift method (two separate boosted models). Others exist and might do better. The practical reading: start with a conversion model, and spend effort on targeting at all, since that is where the gain is.

## 4. Do groups differ in what they click? (TaobaoAd)

Top 40 product categories, 62% of impressions. Categories are anonymous IDs.

- Women's click rate relative to men's runs from 0.79 to 1.12 by category. The spread is 2.7 times what noise alone would give.
- Young users (age levels 1 and 2) relative to older ones (4 to 6) run from 0.83 to 1.26, spread 3.6 times noise.
- Category matters more than group: click rate by category runs from 3.2% to 6.6%.

Price and spending tier interact:

| Spending tier | Cheapest fifth | Middle fifth | Dearest fifth |
|---|---|---|---|
| 1 (low) | 5.92% | 4.97% | 4.42% |
| 2 | 5.53% | 5.25% | 4.79% |
| 3 (high) | 4.60% | 4.77% | 4.71% |

Low spenders click cheap products a third more often than expensive ones. High spenders click all price levels equally. The oldest age level clicks most at every price.

Taobao chose which ad each person saw, so these are patterns in what was shown, not experiments.

## 5. A per-campaign delay model (Criteo)

History is clicks in days 0 to 14. The forecast is for 404 campaigns' clicks in days 15 to 30, which cover 97% of conversions in that period. Each forecast is compared with the true 30-day count.

| Forecast | Median error, day 1 | Off by over 20%, day 1 | Median error, day 7 |
|---|---|---|---|
| Scale by the all-campaign average | 26% | 62% of campaigns | 12% |
| Scale by the campaign's own delay curve | 10% | 20% | 6% |
| No early read: clicks times past conversion rate | 12% | 30% | 12% |
| Average of the last two | 7% | 11% | 7% |

- The campaign's own history removes most of the error. Averaging it with the click-based estimate does best in the first three days.
- By day 7 the campaign's own curve alone is best.
- Total conversions across all campaigns come out within 3% for every method. The error is in the split between campaigns.

One trap found on the way: the log ends at day 30, so "last click" means something different early and late in the data. A naive split made every forecast 13% too low. The script credits each conversion to its last click inside its own period, which removes the bias.

## 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN)

2.7M impressions from one week in late 2019 where items were shown uniformly at random, so these differences are causal. This is the only Japanese data in the warehouse.

- Click rates are low: 0.35% across all items, 0.51% in the men's campaign, 0.48% in the women's.
- The item matters most. Across 80 items the best gets 0.78% and the median 0.33%, a factor of 2.4. The spread between items is 3.7 times what noise would give.
- Position matters little. In the men's campaign the left slot gets 0.54% and the right 0.47%. In the women's campaign the three slots are level.
- User and item features are hashed, so groups can be compared but not named.

## Data we could not get

- **Teads watch-time** (3M video-ad impressions, CC0). The download sits behind a form on Teads' site that asks for contact details. It needs a person to submit it. This is still the only public dataset with watch time on real ads.
- **Cookie Cats** (mobile game test). Kaggle only, which needs an account.
- **X5 RetailHero**. Too big for the 7 GB sandbox.

## What this means for the project

1. Dashboards for real account data need a delay model per campaign. This is buildable now on Criteo and testable against the 30-day truth.
2. The attention player should log seconds watched and viewer ID, randomise by viewer, and expect to need hundreds of viewers per arm.
3. Targeting by a plain conversion model is the baseline to beat. Uplift modelling has not earned a central place.
4. Audience analysis should be at group by product level.
5. The item or creative shown matters more than where it is shown, on the one randomised dataset we have.

## Limits

- One dataset per question. None of these is a general law.
- KuaiRec is organic video on one Chinese app in 2020. Criteo is one ad network's sampled log. TaobaoAd is observational.
- Category and campaign IDs are anonymised, so no finding can be tied to a named product.

## Correction (24 Nov 2026)

An earlier version also reported MegaFon, where uplift targeting won. MegaFon's publisher generated that dataset synthetically, and the project does no analysis on made-up data, so its results and the dataset are removed. The conclusion of section 3 rests on Hillstrom and Criteo Uplift only, and is unchanged.

## Method notes (27 Nov 2026)

- **Delay model (5)**: the per-campaign completion share is shrunk toward the global share with 50 pseudo-conversions of global behaviour. Each conversion is credited to its last click inside the same period (history days 0–14, forecast days 15–30), so both periods have the same cut-off.
- **Quit (2)**: the hazard at second t is the share of those still watching at t who leave before t+1.
