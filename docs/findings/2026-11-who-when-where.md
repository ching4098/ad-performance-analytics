# Which ads are better for whom, when and where (11 Nov 2026)

The question: does the best ad depend on who sees it, when, and where? If it does, the product must answer per segment, not with one ranking. We tested this on six datasets already in the warehouse.

Reproduce with `python scripts/hte.py <dataset> [--seed N] [--ad <column>]` for `teads`, `open_bandit`, `criteo`, `kuairec`, `taobao`.

## Answer

| Factor | Changes which ad wins? | Evidence |
|---|---|---|
| **Context: placement, website, device, OS** | Yes, modestly | Teads, Criteo (anonymised context fields) |
| **Time of day** | Yes in two of four datasets | Teads, Open Bandit (randomised). Not in Criteo or KuaiRec. |
| **Day of week** | Small, for conversions | Criteo |
| **User segment (platform-defined)** | Yes | Open Bandit (randomised, anonymised user features) |
| **Demographics: gender, age, city tier, income level** | No | KuaiRec (every user saw every video), TaobaoAd (25M impressions) |
| **Country, once placement is known** | No | Teads |

Context and time matter more than demographics. The one dataset that can test demographics without exposure bias, KuaiRec, finds none, and TaobaoAd agrees at the product category and brand level.

## Method

For each dataset, outcome and factor, rows are split into random halves.

1. On half A, fit an additive model: outcome = overall mean + ad effect + segment effect.
2. Estimate each ad × segment deviation from it, shrunk toward zero by empirical Bayes. The amount of shrinkage is picked by cross-validation inside half A.
3. Score on half B: share of variance explained by the additive model, and the extra share from the shrunk interactions.
4. **Control:** the same, with segment labels shuffled within each ad. Real interactions must beat this.
5. **Decision check:** pick the best ad per segment on half A, value it on half B, and compare with one best ad for everyone. Only ad × segment cells with at least 200 rows in each half count.
6. Rerun on a second split (five for Open Bandit) to measure the spread.

Interaction gains repeated to the fourth decimal across splits. Pick lifts are noisier, so they are given as ranges.

## Results by dataset

### Open Bandit: the causal result

ZOZOTOWN fashion recommendations, items chosen uniformly at random, 2.7M impressions, about 11k clicks. Because items were randomised, these interactions are causal.

| Segment | Additive R² | Extra from interaction | Shuffled | Per-segment pick vs one global pick (5 splits) |
|---|---|---|---|---|
| User feature 0 | 0.00061 | +0.00020 | 0.00000 | +45% to +187% |
| User feature 1 | 0.00065 | +0.00009 | 0.00000 | +33% to +88% |
| User feature 2 | 0.00061 | +0.00012 | 0.00000 | +17% to +49% |
| User feature 3 | 0.00060 | +0.00009 | 0.00000 | +25% to +29% |
| Hour | 0.00055 | +0.00042 | 0.00000 | +15% to +81% |
| Weekday | 0.00056 | +0.00011 | 0.00000 | +22% to +30% |
| Slot position | 0.00054 | +0.00007 | 0.00000 | +11% to +20% |

- Interactions add 13% to 76% on top of what item and segment explain alone. For hour, the interaction is almost as large as the main effects.
- R² is tiny because clicks are rare (0.4%). What counts is the relative gain and the pick lift.
- The user features are anonymised, so we cannot say who these groups are. Hour × item may reflect promotions or stock changing during the week, not time of day itself.

### Teads: video ads, observational

3M impressions, 979 creatives, one day.

| Segment | Extra R² (seconds watched) | Shuffled | Pick lift, still watching at 5 s (2 splits) |
|---|---|---|---|
| Device | +0.012 | 0.000 | 0% to +4% |
| OS | +0.010 | 0.000 | 0% to +1% |
| Hour (UTC) | +0.010 | 0.000 | +1% to +3% |
| Website | +0.004 | 0.000 | +2% to +3% |
| Placement | +0.003 | 0.000 | +1% to +2% |
| Viewer's watch history | +0.003 | 0.000 | +1% to +2% |
| Country | +0.0003 | +0.0003 | 0% |

- The additive model explains 10% to 14% of seconds watched. Device, OS and hour interactions add about a tenth on top.
- A creative's typical swing by segment is 5 to 8 points in the share still watching at 5 seconds.
- Picking per segment gains little here (0% to 11% across outcomes and splits), because the same strong creatives win almost everywhere. The interaction changes how much an ad wins by more often than which ad wins.
- Not randomised: Teads chose which creative ran where, so creative × hour can be campaign scheduling.

### Criteo Attribution: display ads, observational

16.5M impressions, 700 campaigns, 30 days. The nine context fields are anonymised.

- Strong campaign × context interactions on six of the nine fields (cat1, 2, 4, 6, 8, 9). Fields 3, 5 and 7 show none.
- Per-segment picks raise **conversion** rate by +27% to +38% on cat1, +8% to +12% on cat9 and +13% to +21% by day of week, across two splits. For clicks the gains are smaller (0% to 15%).
- Hour of day shows no meaningful interaction.

### KuaiRec: short videos, no exposure bias

1,411 users each watched all 3,327 videos in the small matrix, so nothing chose who saw what.

- Video and segment explain 36% to 38% of watch ratio additively.
- Video × gender, age, city tier, phone brand, activity level and hour add nothing beyond the shuffled control.
- Our earlier finding still stands: individual viewers differ a lot. Demographic groups do not.

### TaobaoAd: display ads, observational

25M impressions with Alibaba user profiles.

- At the ad-group level the test has no power: the median ad group has 4 impressions.
- At the product category (6,893) and brand (96k) level: no interaction with gender, age, consumption level, shopping depth, student status, city tier or ad slot. Every gain is zero, matching the control.

## What this means for the product

1. **Segment by context and time first, demographics last.** Placement, site, device, OS, hour and day are where the best ad changes. Gender and age splits are the default in ad tools, and the cleanest data here says they don't change the winner.
2. **Report how much better, not only which.** In Teads the winner is mostly the same everywhere, but its margin varies by segment. Users need both.
3. **Interactions are real but need volume.** Even with millions of rows, the useful cells were those with 200 or more impressions per ad per segment. The product should shrink thin segments toward the overall answer and say when a segment is too small. This is the method used here.
4. **Only randomised data shows cause.** Open Bandit was the only clean causal test. The product's test planner should offer randomised splits by segment, so users can confirm a segment effect before acting on it.

## Where the data falls short

| Gap | Why it matters | Candidate data |
|---|---|---|
| Ads, randomised, with named user and context fields | Only Open Bandit is randomised, and it is fashion items with anonymised features | KuaiRand: videos inserted at random into feeds, with user and item features ([paper](https://arxiv.org/abs/2208.08696)). User fields to be checked on kuairand.com. |
| Named context: site, slot format, visibility, region, city | Criteo's context is anonymised | iPinYou: creative ID, user audience tags, region, city, domain, slot size, visibility and format, timestamp, price ([paper](https://ar5iv.labs.arxiv.org/html/1407.7073)). Only 11.5k clicks, so mainly for impressions and price. |
| Longer time spans | Teads is one day and Open Bandit one week, so "when" means hour of day only | Criteo has 30 days. Seasonality needs a year of a client's own data. |
| Price and cost per segment | "Better" should include cost, not only clicks | iPinYou has winning prices. Criteo has cost per impression, not yet used here. |

## Limits

- Five of six datasets are observational. Their interactions describe how ads were served, and can reflect targeting or scheduling as much as audience taste.
- Several factors are anonymised (Criteo context, Open Bandit users), so we know they matter but not what they are.
- R² is measured per impression, where noise dominates. Shares and pick lifts are more meaningful than absolute R².

## Method note (27 Nov 2026)

Main effects are ridged with 50 rows of prior at the grand mean.
