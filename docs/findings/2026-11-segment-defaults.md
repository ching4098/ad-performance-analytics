# Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)

`SegmentRanking` ranked campaigns against each other inside each segment, on conversion rate, and never used spend. This study moves the comparison inside one campaign, prototypes three metrics on the replays, measures the volume a cost per conversion (CPA) needs, and ships the default the numbers chose.

Reproduce:

```
python scripts/segment_defaults.py floor --derived data/derived
python scripts/replay_criteo.py --days 37 --horizons "" --ranking metric=ctr --warehouse W_ctr.duckdb --out W_ctr.json   # and cvr, cpa
python scripts/replay_ga4.py --ranking metric=cvr --scratch G.duckdb --out G.json
python scripts/segment_defaults.py score --last-answer-day 30 --last-forecast-day 23 ctr=W_ctr.duckdb cvr=W_cvr.duckdb cpa=W_cpa.duckdb
python scripts/segment_defaults.py score --last-answer-day 91 --last-forecast-day 77 ga4=G.duckdb
```

## Answer

| Question | Answer |
|---|---|
| What is ranked now? | The segments inside each campaign (or ad), never campaigns against each other. The recommendation reads `For "BIG", favour device mobile over device desktop (click rate 7.48% vs 5.02%).` |
| Default metric? | Click rate wherever the export has impressions, conversion rate otherwise. A rule on the data profile (`ranking_metric`), tested in both branches. |
| Why not cost per conversion, with spend present? | It failed the error gate fixed before the runs: its next-week forecast was 22.9% off against 22.5% for the raw CPA (80% range of the gap -0.1 to +1.0 points). It also answered only 30% of campaign-days, and its per-campaign pick did not beat one segment for all (-2.7%, range -6.6% to +1.1%). Its clear picks were the most often right (96% of 227). It stays available as `SegmentRanking(Metric.CPA)`. |
| Why click rate? | 96% of campaign-days get a usable answer (36% for conversion rate), clear picks were right the next week 85% of the time (4,780 judged), the engine beat the naive rate (6.8% against 7.0% error), and a campaign's own pick beat one segment for all by 11.9% (80% range 11.6% to 12.2%). It is the only metric with a per-campaign gain. |
| Minimum conversions before a CPA is shown? | **40**, measured. Below 40 a 28-day cell's CPA has a relative standard error above 20% (30 to 40 conversions: 20.8%, 80% range 19.3% to 22.9%). The guessed 30 does not hold. Below 40 the answer says "not enough data yet" and no CPA forecast is made. |
| GA4? | No impressions and no spend, so only conversion rate can run, and only it was tested. It fails there: clear picks right 71% of 38, usable-cell coverage 62% after correction. It is shipped because nothing else can run on that shape. |
| Calibration scale? | Unchanged. Click-rate coverage reached 77.6% on usable cells once calibration acted, inside the 77% to 83% gate. |

## Method

**Within one campaign.** For each campaign (or ad) the engine ranks its segments. The prior is unchanged (campaign rate x segment rate, with learned strength), so a thin cell still borrows from the segment's rate across campaigns. The recommendation rule is unchanged in kind: rank 1 against rank 2 of the same campaign, neither THIN, intervals apart.

**Three metrics.** Click rate (clicks per impression, 30 clicks to be usable), conversion rate (conversions per click, 30 conversions, delay-adjusted clicks), cost per conversion (spend per conversion, 40 conversions, ranked lowest first). CPA is estimated as conversions per unit of spend with a Gamma prior (a Beta over spend rescaled so the pooled rate is 1e-6), delay-adjusted like conversion rate. Its next-week range is a negative binomial at the expected spend, inverted. A week with no conversion has no CPA, so the ledger leaves it unscored, and the range is conditioned on at least one.

**Truth.** Each replay restates 7 days, so the latest upload known by date + 7 is that date's outcome at 7 days. The Criteo replay ran to day 37 so dates up to 30 have it. Ranking answers count on days 0 to 30 (Criteo) and 0 to 91 (GA4). Forecasts count when their whole week has truth: made by day 23 (Criteo) and day 77 (GA4). The engine's own track record agrees with this harness (click rate, usable: 67.6% raw and 72.4% corrected against 67.5% and 72.3%).

**Measures.**

- *THIN share* of ranking answers, and the share of campaign-days with at least one usable answer (what a user sees).
- *Right next week*: rank 1 against rank 2 in the same campaign, both usable, judged by events per unit of exposure the next week (conversions per spend for CPA, so a week with no conversion counts as worst). `rule` adds the engine's non-overlap condition; `any` does not.
- *Coverage* of the next-week forecast range, raw and corrected, against nominal 80%.
- *Error*: volume-weighted, |implied events - actual events| / actual events, for the engine's point and the naive (raw cell) value. The 80% range of the gap resamples whole cells.
- *Per-campaign pick vs global pick*: each campaign's best usable segment against the one segment best across all campaigns over the window (30+ events), both valued next week at the campaign's own rate in that segment, divided by the campaign's window rate so campaigns weigh alike.

**Criteria, fixed before the full runs** (also in the script docstring). Gate: clear picks right at least 80% (20+ judged), and engine error no worse than naive. Coverage: the shipped default's corrected coverage on usable cells 77% to 83%. Choice: with spend, CPA if it passes the gate (cost is the decision scale, `2026-11-cost.md`); among rate metrics, the one whose per-campaign pick beats the global pick with its 80% range above zero, then the lower THIN share.

**The floor.** From the Criteo source, each campaign x segment cell over days 0 to 27 is split into two halves, and its CPA compared between them. A half without a conversion has an infinite CPA and stays in. Cells are bucketed by total conversions. Each half holds about C/2 conversions, so the 80% range of log(CPA_A / CPA_B), divided by 2 x 1.2816 x 2, is the relative standard error of the whole window's CPA. The floor is the smallest bucket start from which every bucket has a relative standard error of at most 20% (the cost study's target). The split that decides is alternate days, which holds the drift fixed. First against second fortnight is reported for context.

## Results

### Criteo, 31 days, 675 campaigns x 7 context values

| | Click rate | Conversion rate | Cost per conversion |
|---|---|---|---|
| Ranking answers | 135,564 | 130,144 | 135,564 |
| THIN share | 27.9% | 84.8% | 88.0% |
| Campaign-days with a usable answer | 96.3% | 36.2% | 30.3% |
| Recommendations (daily sum, days 0-30) | 6,885 | 577 | 341 |
| Clear pick right next week (rule) | 85.4% of 4,780 | 80.7% of 363 | 96.5% of 227 |
| Rank 1 beats rank 2 next week (any usable pair) | 70.6% of 12,333 | 67.2% of 689 | 78.0% of 395 |
| Forecasts scored | 101,309 | 96,044 | 10,477 (usable only) |
| Coverage raw / corrected, all | 69.1 / 73.0% | 75.4 / 79.5% | 69.0 / 81.1% |
| Coverage raw / corrected, usable | 67.5 / 72.3% | 64.8 / 79.5% | 69.0 / 81.1% |
| Corrected coverage once calibration acted, all / usable | 78.5 / 77.6% | 85.4 / 89.4% | 89.4 / 89.4% |
| Error, engine / naive | 6.76 / 7.05% | 28.67 / 29.27% | 22.95 / 22.51% |
| 80% range of engine - naive (points) | -0.31 to -0.27 | -1.12 to -0.05 | -0.11 to +1.03 |
| Error on usable cells, engine / naive | 6.50 / 6.67% | 20.89 / 20.85% | 22.95 / 22.51% |
| Actual / forecast, engine (naive) | 1.026 (1.029) | 1.066 (1.175) | 1.017 (1.098) |
| Per-campaign pick vs global pick | **+11.9%** (11.6 to 12.2), 15,116 units | -19.3% (-21.3 to -17.0), 4,160 | -2.7% (-6.6 to +1.1), 3,126 |
| ... where the global segment is usable in the campaign too | +11.5% (11.2 to 11.7), 13,224 | -0.9% (-1.6 to -0.3), 525 | +1.9% (1.3 to 2.5), 278 |
| Gate | pass | pass | **fail** (error) |

### GA4, 92 days, 6 channels x 3 devices (conversion rate only)

| | Conversion rate |
|---|---|
| Ranking answers / THIN share | 1,440 / 52.9% |
| Campaign-days with a usable answer | 77.9% |
| Clear pick right next week (rule) | 71.1% of 38 |
| Rank 1 beats rank 2 next week (any usable pair) | 50.2% of 225 |
| Coverage raw / corrected, all | 66.5 / 70.4% |
| Coverage raw / corrected, usable | 58.3 / 61.6% (57.4% once calibration acted) |
| Error, engine / naive | 58.35 / 58.34% (gap -0.7 to +0.7 points) |
| Per-campaign pick vs global pick | +2.4% (0.5 to 4.5), 319 units; -0.1% (-1.0 to +0.7) where both were usable |
| Gate | fail (picks right 71%) |

Cost per conversion and click rate cannot run on GA4: the replay has no spend and no impressions.

### The floor (Criteo, 4,465 campaign x segment cells, days 0 to 27)

Relative standard error of a 28-day cell CPA, by the cell's conversions:

| Conversions | Cells | Alternate days | 80% range | Counting noise alone (1/sqrt(C)) | Fortnights |
|---|---|---|---|---|---|
| 5-9 | 599 | 47.5% | 44.5-50.4% | 37.8% | 64.2% |
| 10-14 | 355 | 35.0% | 32.2-36.9% | 28.9% | 47.9% |
| 15-19 | 213 | 28.6% | 26.0-30.8% | 24.3% | 35.9% |
| 20-24 | 182 | 22.9% | 21.0-24.9% | 21.3% | 35.5% |
| 25-29 | 129 | 19.9% | 18.0-22.8% | 19.2% | 32.5% |
| 30-39 | 190 | 20.8% | 19.3-22.9% | 17.4% | 31.1% |
| **40-49** | 117 | **16.0%** | 14.4-18.2% | 15.1% | 29.4% |
| 50-59 | 84 | 15.7% | 13.3-18.1% | 13.5% | 18.8% |
| 60-79 | 128 | 13.2% | 11.8-14.1% | 12.2% | 22.8% |
| 100-149 | 109 | 10.5% | 8.4-12.0% | 9.2% | 17.7% |
| 250+ | 234 | 5.0% | 4.6-5.4% | 4.6% | 10.5% |

The floor is 40 on the point estimates and also on the upper end of each bucket's 80% range. On fortnights it would be 100 (150 on the upper end).

## What limits or explains each number

- **THIN share.** Counted per answer, and most cells are small: 81% of Criteo cells hold under 40 conversions a month, but only 9.4% of conversions sit in them. Click rate is thin far less often because clicks are about 18 times as common as conversions here (Criteo's log is click-heavy, 36% click rate).
- **Clear picks right.** Within one campaign, a campaign with two usable segments yields a judged pair every day, so the counts are day x campaign pairs, not distinct decisions. CPA's 96% comes from few, large, well-separated cells. Conversion rate's 80.7% sits on the gate.
- **Coverage.** Days 0 to 13 cannot be corrected (nothing resolves before day 14), so the "all days" column mixes uncorrected forecasts. Once calibration acted, click rate lands at 77.6% to 78.5%, conversion rate and CPA over-cover (85% to 89%). Calibration fits one widening per stratum in `log(x + 0.5)`, which is nearly linear for rates and for Criteo's small CPA values. It over-widens where it can and is honest for click rate, so it was not changed.
- **Error.** For usable cells the engine and the raw value tie on every metric (conversion rate 20.89 against 20.85, CPA 22.95 against 22.51). Shrinkage helps thin cells, and CPA forecasts exist only for usable cells, so CPA has no thin cells to win on. Its forecast is less biased than naive (1.017 against 1.098) but no closer cell by cell. The gap is not distinguishable from zero, but the gate said "no worse".
- **Per-campaign pick against a global pick.** The first conversion-rate figure (-19%) is a selection effect: the global best segment is usually thin inside a campaign, so the engine could not pick it. Where both were eligible the difference is -0.9%. CPA's +1.9% in that row rests on 31 units where the two picks differed. Click rate's gain holds in both rows on thousands of differing picks.
- **What a click-rate pick is not.** It says where people click, not where they convert or what a conversion costs. The cost study found the cost-based and rate-based winners differ in most segments. Click rate wins here because it is the only metric with enough data to tailor per campaign, not because clicks are the goal.
- **GA4.** 6 channels and 3 devices give at most 6 judged pairs a day, 38 clear picks in 92 days. Usable cells were under-covered and calibration did not help (58% to 57%). Holiday drift (Nov to Jan) is a likely cause (inferred, not tested).
- **Floor.** Alternate days keep the cell's week-to-week drift out, so the 40 is the volume at which the shown CPA describes its own 28 days to within 20%. The measured noise is 5% to 20% above counting noise alone, which is the price noise the cost study expected. As a forecast of next fortnight, CPA needs about 100 conversions, because rates drift.

## Built version, replayed

The shipped default (`ANALYSES`, no `--ranking`) was replayed on both datasets. Criteo ran the click-rate ranking and GA4 the conversion-rate ranking, as the rule says, and every row above came back identical: Criteo 135,564 answers, 27.9% THIN, clear picks right 85.4% of 4,780, coverage 77.6% on usable cells once calibration acted, error 6.76% against 7.05%, per-campaign pick +11.9%. GA4 1,440 answers, 52.9% THIN, clear picks right 71.1% of 38, usable coverage 61.6% corrected.

## Limits

- One dataset with spend (Criteo), one breakdown (7 anonymised context values), 31 days. Criteo campaigns are different advertisers; within-campaign ranking is the decision one advertiser makes, but segment effects inside a Criteo campaign may differ from a real account's.
- At ad level, segments are ranked within one ad. Ads within a campaign are not compared to each other; no replay has ads.
- The floor was measured on one platform's price. Fixed-price platforms (CPM, CPC) have less price noise, so 40 may be conservative there.
- GA4 is the only no-impressions shape tested, and conversion rate fails there.

## Product decisions left open

- **Whether per-segment winners appear in the product at all.** Evidence: within a campaign, click-rate picks beat one segment for all by 12% and were right 85% of the time; conversion-rate and CPA picks did not beat one segment for all, and on GA4 picks were right 71% of the time.
- **Whether users must re-export the last 30 days on every upload.** Not tested here. Conversion rate and CPA use delay-adjusted clicks and spend learned from restated days; click rate does not need restatement.
- **Product wording for "final".** Not touched.
- **Whether to show cost per conversion beside click rate when spend is present.** It answers few campaigns but its clear picks were right 96% of the time. The engine supports it (`SegmentRanking(Metric.CPA)`); the default does not run it.

## Reconciliation notes

Deviations from `docs/design/engine-core.md`:

- **`segment_ranking` is version 3.** It ranks segments within each entity (campaign or ad), not entities within a segment. Recommendations group by entity and read `For "X", favour <segment> over <segment> (<metric words> a vs b).`
- **The default is two analyses with a rule.** `ANALYSES` holds `DefaultSegmentRanking(Metric.CTR)` and `DefaultSegmentRanking(Metric.CVR)`; each requires that `ranking_metric(cut)` picks its metric. `adperf capabilities` lists both, and the one not used says why ("Segments are ranked by click rate instead: the export has impressions."). The analysis title names the metric.
- **`SegmentRanking.metric` is required**, `thin_events` is gone (`min_events` is 40 conversions for CPA, 30 events for rates), and `min_entities(2)` became `min_segments(2)`.
- **Cost per conversion is a ranking metric.** Ranked lowest first, a Gamma-Poisson posterior, forecasts only above the floor, and an explain headline "not enough data yet for a cost per conversion. N conversions from D to D; it takes 40." below it. `Metric` gained `lower_is_better` and `words`.
- **`IMMATURE` is set only when the ranked events are conversions.** A click-rate answer no longer says late conversions are missing.
- **Explain headlines use metric words** ("click rate", not "CTR") and lead with the campaign: `For C1, device mobile ranks 1 on click rate: ...`.
- **`tests/synthetic.py`** gives desktop 30 impressions per click instead of 20, so click rates differ by device and the CLI test still finds a recommendation.
- **`scripts/replay_ga4.py`** takes `--ranking`, and its summary print no longer fails on scorecard rows without a pooled-curve baseline (segment forecasts are now scored on GA4).
- **Calibration scale unchanged** (`log(x + 0.5)`); see Results.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Criteo is untouched. This section reruns `python scripts/replay_ga4.py --ranking metric=cvr` and `python scripts/segment_defaults.py score --last-answer-day 91 --last-forecast-day 77 ga4=G.duckdb` on the fixed loader with today's engine (main at ce35829). The shipped default (`ANALYSES`, no `--ranking`) gives identical ranking rows. The original ran on the engine of its day, so differences mix the loader fix and engine changes since.

**No verdict changed.** GA4 still fails the pre-set gate (clear picks right at least 80%), and is still shipped for conversion rate because nothing else can run on that shape.

| GA4, conversion rate | Original | Rerun |
|---|---|---|
| Ranking answers / THIN share | 1,440 / 52.9% | 1,620 / 51.0% |
| Campaign-days with a usable answer | 77.9% | 79.6% |
| Clear pick right next week (rule) | 71.1% of 38 | 69.0% of 29 |
| Rank 1 beats rank 2 next week (any usable pair) | 50.2% of 225 | 50.4% of 276 |
| Coverage raw / corrected, all | 66.5% / 70.4% | 75.2% / 78.8% |
| Coverage raw / corrected, usable | 58.3% / 61.6% | 63.3% / 68.9% |
| Coverage corrected once calibration acted, usable | 57.4% | 66.0% |
| Error, engine / naive | 58.35% / 58.34% | 43.9% / 44.6% |
| 80% range of the error gap (points) | -0.7 to +0.7 | -1.5 to +0.0 |
| Per-campaign pick against global pick | +2.4% (0.5 to 4.5), 319 units | +1.8% (0.1 to 3.6), 371 units |
| The same where both were usable | -0.1% (-1.0 to +0.7) | -0.5% (-1.4 to +0.4) |
| Gate (picks right at least 80%; engine no worse than naive) | fail (picks right 71%) | fail (picks right 69%) |

- **"It fails there: clear picks right 71% of 38":** now 69% of 29, same verdict. Only 29 of the 456 pairs are clear picks, so the rate is too thin to rank metrics by.
- **"Usable-cell coverage 62% after correction; calibration did not help (58% to 57%)":** usable-cell coverage is 68.9% corrected, and calibration now helps a little (63.3% raw to 68.9%), but it is still well under the 77% to 83% gate the study set for the click-rate default. The coverage gate was judged on Criteo click rate, so this is reported, not judged.
- **"The engine beats naive on GA4":** the gap range now touches zero from below (-1.5 to +0.0), so the engine is no worse than naive, as the gate required. Before it was a tie.
- **Holiday drift as the cause of under-coverage (inferred, not tested):** not retested.
- **The decision "ship conversion rate on GA4 anyway" stands;** nothing in the rerun gives a better metric for a no-impressions, no-spend shape.

**Not rerun:** every Criteo number, the metric comparison (click rate, conversion rate, cost per conversion) and the CPA floor.
