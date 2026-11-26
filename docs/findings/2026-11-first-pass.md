# First pass on the public datasets (10 Nov 2026)

Six public datasets are fetched, loaded and analysed. Nothing was scraped. This file records what is in the warehouse, what the first numbers say, and what is still missing.

Reproduce with `adperf fetch <source>`, `adperf load <source>`, `adperf build`, then `python scripts/first_pass.py {criteo|kuairec|taobao|lambda}` and `adperf analyze ctr|uplift`.

## What we have

| Interest | Dataset | Rows | Status |
|---|---|---|---|
| Tracking and purchases | Criteo Attribution | 16.5M impressions, 435,810 conversions | loaded |
| Incrementality | Hillstrom, Lenta | 64k, 687k customers | loaded |
| Click prediction | Avazu x1, TaobaoAd x1 | 40.4M, 25.0M impressions | loaded |
| Audience groups | TaobaoAd x1 (age, gender, spend tier) | same 25.0M | loaded |
| Attention and skipping | KuaiRec | 17.2M views | loaded |
| Creative memorability | LAMBDA | 2,183 video ads, 263 brands | loaded |
| Rewarded ads in games | none | 0 | no public dataset exists |
| Real spend and ROAS | none | 0 | needs an account export |
| Creative libraries (JP, SEA) | none | 0 | Phase 2, not started |

Not fetched: X5 RetailHero (ran out of memory in the 7 GB sandbox, will load on a laptop) and the GA4 sample (needs a Google Cloud project).

## What the numbers say

### Attention: people give a short video about 7.5 seconds, whatever its length

KuaiRec's small matrix is 99.6% dense: 1,411 users saw almost all 3,327 videos, so there is no "the feed only showed me what I like" bias.

| Video length | Views | Median play time | Watched to the end |
|---|---|---|---|
| under 7s | 843k | 7.5s | 71% |
| 7 to 10s | 1.72M | 7.6s | 40% |
| 10 to 15s | 1.39M | 7.5s | 16% |
| 15 to 30s | 379k | 7.5s | 3.6% |
| 30 to 60s | 227k | 7.5s | 0.7% |
| over 60s | 116k | 7.5s | 0.3% |

- 18.5% of views end within 5 seconds, at every video length.
- Corrected 10 Nov: an earlier version said the video explains 42% of early quitting and the viewer 6%. That measured quitting as a share of video length, so it mostly measured length. On a fixed 5-second measure the viewer explains 16% and the video 0.2%. See [2026-11-research-questions.md](2026-11-research-questions.md).
- Early-quit rate per viewer runs from 7% (10th percentile) to 24% (90th).

These are organic short videos, not ads, so treat the 7.5 seconds as a ceiling for ad attention. For our own player, completion rate mostly measures video length. Log seconds watched.

### Memorability: pace and format matter, length does not

LAMBDA mean recall is 0.61 (sd 0.28).

- Recall does not move with duration: 0.60 for ads up to 15s, 0.61 for 16 to 30s, 0.62 for 31 to 60s (correlation 0.02).
- Medium-pace ads score 0.65 against 0.59 for low pace. The intervals do not overlap.
- Square ads score 0.41 against 0.62 for landscape, but only 35 ads are square.
- Scene count correlates weakly with recall (0.14).

### Purchases: half of conversions land within a day, a quarter take over a week

Criteo Attribution, last click to conversion:

- 39% convert within an hour, 52% within a day, 74% within 7 days. The 90th percentile is 18 days.
- 32% of converting paths have more than one click (mean 1.85).
- Criteo was credited with 54% of the conversions it touched (236,331 of 435,810).
- Only 0.65% of paths cross two campaigns, so last-click, first-click, linear and time-decay credit agree to within 1% per campaign. This dataset cannot test attribution rules across campaigns. It can test delayed-feedback models and click-position weighting.

The 36% click rate is an artefact: Criteo sampled the log toward clicks.

### Incrementality: the campaigns worked, and targeting adds little on real data

Randomised tests, so these lifts are causal.

| Dataset | Control | Treated | Lift |
|---|---|---|---|
| Hillstrom, site visit | 10.6% | 16.7% | +6.1 pts |
| Hillstrom, purchase | 0.57% | 1.07% | +0.5 pts |
| Lenta, store visit | 10.3% | 11.0% | +0.8 pts |

Targeting quality (Qini, higher is better, 0 is random):

| Dataset | Logistic two-model | Gradient-boosted two-model (3 seeds) |
|---|---|---|
| Hillstrom visit | 0.057 | 0.01 to 0.05 |
| Lenta | -0.007 | -0.004 to 0.014 |

On Hillstrom the simple model is as good or better. On Lenta neither beats random, so "who to target" is not answerable there with these learners.

### Audience groups: differences are real but small

TaobaoAd x1, overall click rate 5.13%:

- Women 5.24%, men 4.84%.
- Age groups run from 4.95% to 5.62%. The youngest and oldest groups click most.
- The top spending tier clicks least: 4.72% against 5.15%.
- Cheaper products get more clicks: 6.16% in the lowest price decile, 4.57% in the highest.
- Placement 0 gets 5.35%, placement 1 gets 4.99%.

With millions of impressions per group every gap above is outside its 95% interval. No group differs from another by more than about 1 point.

### Click prediction baselines

- Avazu: hashed logistic regression on a 500k sample, AUC 0.739, log loss 0.382.
- TaobaoAd: same model on a 100k sample, AUC 0.523. A linear model on a small sample does not work here. This dataset needs the behaviour-history features and far more rows.

## Do we need more ML?

Not much yet. Two places worth more work:

1. Click prediction on TaobaoAd, where the baseline fails.
2. Uplift targeting, tested further in 2026-11-research-questions.md, where it did not beat a simpler ranking on real data.

Everything else in this file is counting, and counting was enough.

## Gaps, in order

1. **Rewarded ads.** No public data. The toy game (Phase 5) is the only source. 356 players per arm detects a 30% vs 40% opt-in gap.
2. **Real spend and ROAS.** One Google Ads or Meta export from you or a friend unlocks `fct_ad_delivery_daily`. This is the Phase 1 exit check.
3. **Ad attention, as opposed to video attention.** Needs our own player with skip logging (Phase 4), or the Teads watch-time set.
4. **Creative libraries.** Phase 2: Meta `ads_archive`, Google transparency data, and a polite collector for JP and SEA.
5. **Perception by group.** TaobaoAd gives clicks by group, not opinions. Opinions need a survey.

## Known issues

- `adperf analyze` opens the warehouse read-write, so it cannot run next to another job. It should open read-only.
- The TaobaoAd click baseline runs out of memory above roughly 100k sampled rows on a 7 GB machine.
- The X5 fetch loads the whole purchases table into memory.

## Correction (24 Nov 2026)

An earlier version included MegaFon, where a boosted model found five times more targeting signal. MegaFon's publisher generated that dataset synthetically, and the project does no analysis on made-up data, so its rows are removed. Without it, no real dataset here shows a large gain from uplift targeting.

## Method notes (moved from code, 27 Nov 2026)

- **CTR baseline**: every feature becomes a `field=value` token hashed into a fixed-width vector, the standard Avazu/Criteo baseline; AUC around 0.72 to 0.76 on Avazu is typical.
- **Uplift**: Qini Q(k) = Y_t(k) - Y_c(k)·N_t(k)/N_c(k) over units ranked by predicted uplift, with tied scores entering together. The coefficient is the area above the random line divided by the same area for the perfect ordering, as in scikit-uplift's `qini_auc_score` with `negative_effect=True`. The base models are numpy L2 logit (Newton/IRLS) and ridge, with the intercept unpenalised; `model_factory` takes any estimator.
- **Attribution**: time-decay credit uses a half-life of 7 days.
