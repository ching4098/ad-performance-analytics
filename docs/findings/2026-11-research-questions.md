# Four research questions on the public data (10 Nov 2026)

Each question was chosen because its answer decides something about what to build. Reproduce with `python scripts/research.py {delay|quit|uplift|groups}`.

## Summary

| Question | Answer | What it decides |
|---|---|---|
| Can you judge a campaign after one day? | The ranking holds. The volumes do not. | Early dashboards can rank campaigns but need a per-campaign delay correction before forecasting totals. |
| When do people quit a video? | Between seconds 5 and 12, and it depends on the viewer, not the video. | Log seconds watched per viewer. Randomise by viewer and plan for 500 to 2,500 viewers per arm. |
| Does uplift targeting beat targeting likely buyers? | Yes on synthetic data, no difference on the one real dataset. | Not proven. Do not build the project around it yet. |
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

MegaFon (synthetic). Treating everyone gives 50 extra per 1,000.

| Slice treated | Uplift | Likely buyer | Random |
|---|---|---|---|
| Top 10% | 41 | 29 | 6 |
| Top 30% | 63 | 51 | 16 |
| Top 50% | 79 | 67 | 25 |

Hillstrom, site visit (real). Treating everyone gives 62 extra per 1,000.

| Slice treated | Uplift | Likely buyer | Random |
|---|---|---|---|
| Top 10% | 8 | 9 | 6 |
| Top 30% | 22 | 24 | 17 |
| Top 50% | 35 | 35 | 31 |

- On MegaFon, uplift targeting wins by about 40% at the top 10%, and treating half the people beats treating everyone. The message lowers conversion for the other half.
- On Hillstrom the two methods are level and both only slightly beat random. Hillstrom purchase gives the same picture with more noise.
- Lenta showed no targeting signal in the first pass.

The clear win is on synthetic data, built to have this structure. The real datasets here are small in features (Hillstrom has eight). The question stays open until there is a real experiment with rich features, such as Criteo Uplift v2.1 (14M rows, not yet fetched).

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

## What this means for the project

1. Dashboards for real account data need a delay model per campaign. This is buildable now on Criteo and testable against the 30-day truth.
2. The attention player should log seconds watched and viewer ID, randomise by viewer, and expect to need hundreds of viewers per arm.
3. Uplift needs a better real dataset before it earns a central place. Criteo Uplift v2.1 is the next fetch.
4. Audience analysis should be at group by product level.

## Limits

- One dataset per question. None of these is a general law.
- KuaiRec is organic video on one Chinese app in 2020. Criteo is one ad network's sampled log. TaobaoAd is observational.
- Category and campaign IDs are anonymised, so no finding can be tied to a named product.
