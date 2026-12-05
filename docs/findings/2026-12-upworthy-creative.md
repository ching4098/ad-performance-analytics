# How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)

The Upworthy Research Archive (Cornell, CC BY 4.0; Matias, Munger, Le Quere and Ebersole 2021, Scientific Data, https://doi.org/10.1038/s41597-021-00934-7) holds the headline tests Upworthy ran on its own site from 2013 to 2015. In each test, viewers were randomly assigned to one of several packages (a headline, an image and some text), and the file gives impressions and clicks per package. **This is editorial headline testing on a news site, not paid advertising.** There is no auction, no targeting, no spend and no conversion, and the clicks are on Upworthy's own pages. What carries over to adperf is the statistics of picking a winner among a handful of variants at a few dozen clicks each, not the effect sizes.

New code: the `upworthy` source, `staging.stg_upworthy_packages`, `scripts/upworthy_creative.py` and tests. The engine is untouched.

Reproduce:

```
adperf fetch upworthy            # exploratory + holdout from OSF, size and MD5 checked
adperf load upworthy && adperf build
python scripts/upworthy_creative.py --out upworthy_creative.json   # --boot 200 --sims 200 --seed 20261205
```

All numbers below come from that run on the two public files (exploratory 22,666 packages in 4,873 tests; holdout 22,600 packages in 4,871 tests). The confirmatory set was not fetched.

## Answer

| Question | Exploratory | Holdout |
|---|---|---|
| Tests used (no randomisation risk, 2+ packages, 1+ click) | 3,822 tests, 18,384 packages | 3,812 tests, 18,296 packages |
| Volume per package | median 3,118 impressions, test click rate 1.16% (about 36 clicks) | 3,112 impressions, 1.12% |
| Observed best package over the test mean | median 1.29x, 90th percentile 1.65x | 1.30x, 1.67x |
| Observed best over runner-up | median 1.14x | 1.14x |
| **True spread** of click rate within a test, noise removed (SD relative to the test mean) | **19.7%** (95% CI 18.8% to 20.7%) | **20.4%** (19.7% to 21.2%) |
| Tests with any real difference among their packages (chi-square, BH 5%) | 34.1% | 34.9% |
| **Tests whose best package beats the runner-up beyond noise** (two-proportion z, BH 5% across tests) | **1.75% (67 tests)** | **2.12% (81 tests)** |
| Same at nominal p < 0.05, no correction | 10.0% | 9.8% |
| Headline effect (SD of log click rate per version, pairs that differ only in headline) | 0.31 (0.29 to 0.32) | 0.31 (0.30 to 0.32) |
| Image effect (pairs that differ only in image) | 0.23 (0.22 to 0.24) | 0.25 (0.23 to 0.27) |

- **Creatives differ for real, and by about as much as noise.** A package's true click rate sits typically 20% above or below its test's mean. A third of tests show a real difference somewhere. At about 36 clicks per package the sampling noise is about the same size, so a good part of the observed spread (best 1.8x the worst at the median) is noise.
- **A clear winner over the runner-up is rare: about 2% of tests.** The best and second-best are usually close, so a test can show a real difference and still have no winner. The winners that do pass are large: a median 103% over the runner-up (106% in holdout).
- **The rule holds up in the holdout set.** It fires at the same rate (1.75% and 2.12%), with called winners of the same size. A model fitted on the exploratory spread predicted 1.0% (normal) to 2.4% (heavy-tailed) for the holdout tests, and nearly all called winners were truly the best package in those simulations. Of the 15 called winners whose headline and image appear again in a holdout test, 14 beat their new test's mean (median 1.38x, against 1.12x for other repeated creatives).
- **The observed lift of a winner overstates its true lift by about a fifth**, in the simulations: 54% observed against 43% true over the test mean (normal), 66% against 57% (heavy-tailed).
- **The headline matters more than the image.** Changing only the headline moves click rate with a spread of 0.31 in log terms (about 1.36x per version); changing only the image moves it 0.23 to 0.25 (about 1.26x to 1.29x). Excerpt and share text move it less (0.08 to 0.15). Packages identical in every field show no real difference (0.11 with a CI reaching 0 in exploratory; 0.00 in holdout), which checks the noise model.
- **A creative's standing does not carry to another test, apart from the big winners.** Across the 1,162 headline and image pairs that appear in both sets, the rank correlation of their lift over the test mean is -0.12. Within each set, a creative's first test against its later tests correlates 0.06 (exploratory, 597 creatives) and 0.04 (holdout, 533).
- **Upworthy's own `winner` flag is much looser.** 23% of tests carry it (22% in holdout). The flagged package is the observed best in 73% of them, and only 1.6% of flagged tests (3.2% in holdout) pass the corrected test.

## Method

**Data.** `staging.stg_upworthy_packages`, sets `exploratory` and `holdout`. Kept: tests without `randomization_risk`, packages with impressions, tests with at least two packages and at least one click (this drops one exploratory test). `randomization_risk` is TRUE when the test's first package was created on a date from 2013-06-25 to 2014-01-10, both days included. The window is from the archive's June 2024 update (https://upworthy.natematias.com/2024-06-upworthy-archive-update.html, linked from https://upworthy.natematias.com/about-the-archive): "We discourage confirmatory researchers from using experiments conducted between June 25, 2013 and January 10 2014." It flags 1,050 exploratory tests (21.5%) and 1,059 holdout tests (21.7%), close to the update's 22%. See `docs/data-sources.md` for how the boundaries were read.

**Sets.** No `test_id` appears in both sets, so the holdout check is of a rule, not of specific tests. Headline and image pairs do repeat across sets (1,162 after the filters above), in different tests against different rivals. They give a second, smaller check on specific creatives.

**Spread.** Per test, the Pearson statistic `sum n_i (p_i - p)^2` has expectation `(k - 1) p (1 - p)` from binomial noise plus `p^2 tau^2 sum n_i (1 - n_i / N)` from true differences, where `tau` is the SD of a package's true rate relative to the test's. `tau^2` is the pooled ratio of (observed minus noise) to that weight, over all tests. CIs resample tests (200 draws). "Any real difference" is the chi-square test with `k - 1` degrees of freedom (Wilson-Hilferty approximation), with Benjamini-Hochberg at 5% across tests.

**Winner.** In each test, the package with the highest observed click rate against the second highest, by a two-sided two-proportion z-test with a pooled rate. Choosing the top two of `k` makes their gap smaller than a fixed pair's under the null of no difference, so the test is conservative for `k > 2`. Benjamini-Hochberg at 5% across tests handles the 3,800 comparisons. "Called" means passing that.

**Headline against image.** All pairs of packages in a test that differ in exactly one of headline, image, excerpt, lede, share text or square image. For each pair, `d = log(ctr_1 / ctr_2)` and its binomial variance `v = 1/x_1 - 1/n_1 + 1/x_2 - 1/n_2`. The true SD per version is `sqrt((mean d^2 - mean v) / 2)`. Pairs with a zero-click package are dropped. CIs resample tests.

**Holdout check.** The rule was fixed on exploratory: two-proportion z, BH 5%. It was then run unchanged on holdout. To ask what the rule should do there, each holdout test was simulated 200 times with its own impressions and pooled rate, with package rates drawn around it at the exploratory `tau` (19.7%) in log terms, under a normal and under a Laplace (heavier-tailed) distribution. The simulations give the expected firing rate, how often a called package is truly the best, and its true against observed lift. For repeated creatives, each creative's lift is its click rate over its test's pooled rate, averaged in logs over its packages.

## Results

### Spread by what the test varied

| Test design | Exploratory tests | True spread | Holdout tests | True spread |
|---|---|---|---|---|
| Headline and image both vary | 235 | 23.8% (20.9% to 26.7%) | 258 | 24.7% (21.6% to 27.3%) |
| Headline only | 1,825 | 24.5% (23.0% to 26.5%) | 1,884 | 24.6% (23.3% to 25.6%) |
| Image only | 1,116 | 18.3% (17.3% to 19.3%) | 1,087 | 19.1% (18.1% to 20.1%) |
| Neither (excerpt, lede or share text) | 646 | 10.8% (9.9% to 12.0%) | 583 | 9.7% (8.5% to 10.8%) |

### Pairs that differ in one field

| Field | Exploratory pairs (tests) | SD per version | Holdout pairs (tests) | SD per version |
|---|---|---|---|---|
| Headline | 15,617 (1,878) | 0.306 (0.293 to 0.315) | 16,582 (1,966) | 0.311 (0.299 to 0.320) |
| Image | 10,361 (1,020) | 0.232 (0.220 to 0.245) | 9,642 (987) | 0.252 (0.233 to 0.271) |
| Share text | 3,519 (403) | 0.149 (0.132 to 0.164) | 3,316 (358) | 0.151 (0.130 to 0.170) |
| Excerpt | 2,803 (392) | 0.103 (0.085 to 0.118) | 2,173 (338) | 0.081 (0.059 to 0.099) |
| Lede | 14 (9) | 0.000 (0 to 0.072) | 16 (8) | 0.083 (0 to 0.146) |
| Nothing (identical packages) | 65 (34) | 0.107 (0 to 0.175) | 89 (32) | 0.000 (0 to 0.055) |

For scale, the median binomial noise on one of these pair ratios is 0.23 to 0.27 for headline and image pairs.

### Winners and the holdout

| | Exploratory | Holdout | Predicted for holdout, normal | Predicted, Laplace |
|---|---|---|---|---|
| Share of tests called | 1.75% | 2.12% | 1.03% (0.39% to 1.71% over 200 runs) | 2.43% (1.52% to 3.38%) |
| Called package is truly the best | | | 99.98% | 99.94% |
| Median observed lift of called over test mean | 89.9% | 81.3% | 54.4% | 66.1% |
| Median true lift of called over test mean | | | 42.6% | 56.7% |
| Median observed lift of called over runner-up | 103% | 106% | | |

The holdout firing rate sits between the two predictions, nearer the heavy-tailed one, and the observed winners are larger than either model expects. Large differences are more common than a normal spread implies.

### Repeated creatives

| | Count | Holdout lift (median) | Above holdout test mean |
|---|---|---|---|
| Exploratory called winners seen again in holdout | 15 | 1.38x | 14 of 15 (93%) |
| Other creatives in both sets | 1,147 | 1.12x | 68% |

Within each set, creatives that appear in more than one test sit above their test's mean (median 1.11x in exploratory, 1.10x in holdout) where creatives seen once do not (0.98x in both). Upworthy probably reused what had worked, so these are not a random sample.

## Limits

- **Editorial, not paid.** Readers saw these packages on Upworthy's pages and social posts in 2013 to 2015. Paid ads add targeting, auctions, frequency, placements and a conversion goal. The effect sizes (20% spread, headline 0.31) are not priors for paid creative.
- **Click rate only.** There are no conversions, no time on page and no cost, so a winner here is a click winner.
- **The images are not in the archive.** `image_id` is an identifier, so the image effect is "a different image", with nothing about what the image showed.
- **The fault window is the archive's best guess.** The update says it "can't conclusively say" those tests were not randomised, and gives no boundary rule; the dates used are its stated ones, both days included. From its first package to its last, a test's creation times span a median 3.4 minutes (90th percentile 26.5 minutes, 99th 20 to 22 hours), so a late-added package may have run in a different period from the rest. That would add spread that is not creative.
- **Normal approximations.** The z-test and the noise term `v` are large-sample approximations; with about 36 clicks per package they are adequate but not exact. Pairs with a zero-click package (rare) are dropped.
- **Holdout is a check of the rule, not of the same tests.** Only 15 called winners reappear as the same creative in holdout, too few to estimate a replication rate with precision. The negative correlation (-0.12) across all repeated creatives is not explained here; a creative's lift is measured against different rivals in each test.
- **The confirmatory set was not used.** It is for researchers whose analysis plans were peer reviewed.

## What it means for adperf

- **Segment and creative ranking at low volume will rarely have a real winner.** With five variants and about 36 clicks each, a corrected test found a winner over the runner-up in 2% of tests, against 10% at uncorrected p < 0.05. `SegmentRanking` names rank 1 over rank 2 when their 80% intervals separate, with no correction across campaigns, which is a looser bar than nominal p < 0.05. Before it ranks ads or creatives at this volume, its "no clear pick" answer should be the expected one, and its pick rate should be checked against a corrected rule like the one here.
- **Shrink the winner.** The observed lift of a called winner overstates its true lift by about a fifth in the simulations. The engine's beta-binomial prior already shrinks thin cells; a creative recommendation should show the shrunk lift, not the observed one.
- **Spread exists even when the top two tie.** A third of tests had a real difference somewhere. "Drop the clear loser" is answerable far more often than "this one is the best".
- **A creative's lift belongs to its test.** It does not transfer to another set of rivals, apart from very large winners. Do not carry a creative's score from one campaign or audience to another without new data.
- **What it does not imply.** Nothing here sizes paid-ad creative effects, says that headlines matter more than images in paid ads, or speaks to conversions or cost. Those need paid data, such as an upload of a client's own creative tests.
