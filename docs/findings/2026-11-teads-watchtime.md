# Watch time on real video ads (Teads, 11 Nov 2026)

3,000,000 outstream video-ad impressions from one day, 30 January 2018 (UTC), across 922 campaigns, 979 creatives and 3,500 websites. `seconds_played` is how long each ad played. This is the first dataset in the warehouse with attention on real ads, and the first with a large Japanese sample (239,493 impressions).

Reproduce with `adperf fetch teads_watchtime -o file=archive.zip`, `adperf load teads_watchtime`, `adperf build`, then `python scripts/teads.py {overview|curve|drivers|model}`.

## Source and licence

Teads released the data under CC0 behind a form on its engineering blog. We used a Kaggle copy, [Video Ads Engagement Dataset](https://www.kaggle.com/datasets/karnikakapoor/video-ads-engagement-dataset/data) (`archive.zip` holding `ad_df.csv`, SHA-256 `2C431706…E56A`). The original announcement is at [engineering.teads.com](https://engineering.teads.com/2020/08/24/machine-learning-dataset-1-predicting-engagement-in-video-ads/). Its 3M rows and its columns match Teads' description, plus a `creative_id` column Teads did not list. We have not compared it byte for byte with Teads' original, and the Kaggle copy's terms are its uploader's. The file is not in the repo.

## Summary

| Question | Answer |
|---|---|
| How long do people watch? | Median 4 seconds, mean 7. 22% of plays end at 0 seconds and 7% reach the end. |
| When do they leave? | Fastest in the first second (17% to 25% leave), then 8% to 14% per second. |
| What explains watch time? | The ad's length most, then where it runs. The viewer's device, browser and country add little. |
| Can watch time be predicted for a new ad? | Only roughly: 11% of the variance on held-out creatives. Most of it is impression-level noise. |
| Is Japan different? | Completion is far lower (1.8% against 9.8% in the US), mainly because Japanese campaigns ran long ads. At equal length Japanese viewers still watch less. |

## How long people watch

| Ad length | Impressions | Median watched | Still watching at 5 s | Watched to the end |
|---|---|---|---|---|
| 15 s or less | 1.26M | 3 s | 40% | 12.3% |
| 16 to 20 s | 166k | 5 s | 54% | 8.4% |
| 21 to 30 s | 1.01M | 4 s | 50% | 4.1% |
| 31 to 60 s | 63k | 6 s | 54% | 3.4% |
| Over 60 s | 501k | 4 s | 49% | 2.1% |

- Viewers leave fastest at the start. In every length band 17% to 25% are gone after one second. After that the rate settles at about 8% to 14% per second, and slower for longer ads.
- This is the opposite of the KuaiRec short videos, where only 2% to 3% left per second in the first three seconds and leaving peaked at seconds 7 to 12. People chose those videos. These ads started on their own.
- Phones watch least: mean 6.2 seconds against 8.0 on computers. Phones also have the most 0-second plays (24% against 18%).
- Viewers seen before (with a watch-time history) watch slightly longer than first-time viewers: 7.3 against 6.8 seconds.

## What explains watch time

Share of the variance in seconds played that each factor explains on its own. Group means come from half the data and are scored on the other half, so factors with many levels cannot overfit.

| Factor | Levels | Variance explained, held out |
|---|---|---|
| Placement (slot on a page) | 5,142 | 10.5% |
| Creative | 979 | 10.1% |
| Campaign | 922 | 9.9% |
| Website | 3,500 | 9.0% |
| Advertiser | 225 | 7.8% |
| Ad length | 67 | 7.4% |
| Viewer's past average (returning viewers) | 10 deciles | 3.7% |
| Country | 129 | 2.2% |
| Browser | 96 | 0.9% |
| Device | 4 | 0.9% |
| Operating system | 20 | 0.7% |

These overlap: a creative runs on some placements and not others, so their shares cannot be added. The model below separates them.

This also reverses the KuaiRec finding. There, the video explained 0.2% of early quitting and the viewer 16%. Here the ad and where it runs matter far more than who is watching, as far as these fields describe the viewer.

## Predicting watch time for a new ad

Gradient-boosted regression on 1.5M sampled impressions. A quarter of the creatives (244) are held out entirely, so the score is for ads the model has never seen.

| Features | R² on held-out creatives | Mean error |
|---|---|---|
| None (predict the average) | 0 | 6.1 s |
| Ad length only | 0.051 | 5.8 s |
| Length and context (placement, website, country, device, OS, browser, hour) | 0.100 | 5.6 s |
| Plus the viewer's past average | 0.107 | 5.6 s |
| Plus campaign and advertiser IDs | 0.118 | 5.5 s |

Permutation importance in the third model (drop in R² when a feature is shuffled): ad length 0.148, website 0.032, placement 0.025, viewer's past average 0.014, device 0.009, everything else under 0.004.

- About 88% of the variance is left unexplained. A single impression's watch time is mostly noise from these fields.
- Averages are a different matter. With about 3,000 impressions per creative, per-creative and per-placement averages are measured precisely, and they differ a lot.
- Knowing the viewer's history adds less than knowing where the ad runs.

## Japan

| Country | Impressions | Median ad length | Mean watched | 0-second plays | Still watching at 5 s | Watched to the end |
|---|---|---|---|---|---|---|
| US | 940k | 15 s | 7.1 s | 21% | 48% | 9.8% |
| France | 477k | 29 s | 7.4 s | 23% | 48% | 5.4% |
| Germany | 304k | 14 s | 4.8 s | 25% | 36% | 9.1% |
| UK | 262k | 29 s | 7.2 s | 23% | 47% | 6.2% |
| Japan | 239k | 69 s | 6.5 s | 18% | 38% | 1.8% |
| Hong Kong | 93k | 69 s | 12.3 s | 16% | 55% | 3.3% |

At equal length:

| Ad length | Japan, still at 5 s | US, still at 5 s | Japan, completed | US, completed |
|---|---|---|---|---|
| 15 s or less | 34% | 46% | 4.3% | 15.2% |
| 16 to 30 s | 37% | 52% | 0.5% | 4.1% |
| 31 s or more | 40% | 48% | 1.3% | 3.1% |

- 68% of Japanese impressions were for ads over 30 seconds. That explains most of the low completion.
- At every length, fewer Japanese viewers are still watching at 5 seconds, by 7 to 15 points. Fewer Japanese plays end at 0 seconds, though (18% against 21%).
- Different campaigns and sites ran in each country, so this compares markets as Teads served them, not viewers shown the same ad.

## What this means for the project

1. **Ad attention is decided early.** The first second loses the most viewers, so the skip-logging player should record at sub-second resolution for the opening seconds.
2. **Measure the ad and the placement, not only the viewer.** Placement and creative averages carry the signal. A dashboard should report watch time per creative and per placement, with intervals.
3. **Don't promise impression-level prediction.** R² of 0.1 is the ceiling with these fields. Creative content (what is in the video) is the missing input, and LAMBDA-style creative features are the next thing to join on.
4. **Short ads finish more, long ads hold more seconds.** The choice depends on whether completion or seconds watched is the goal.

## Limits

- One day, in 2018, from one outstream network. Outstream ads autoplay inside articles, which differs from skippable pre-roll and from rewarded ads.
- No viewer ID, so viewer effects come only through the past-average field.
- Placement and creative are not randomised, so the factor shares describe this delivery, not causes.
