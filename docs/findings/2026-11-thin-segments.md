# Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)

In the Criteo replay, 85% of per-segment ranking answers were THIN (under 30 conversions in the cell), and only 53 recommendations cleared the non-overlap rule in 31 days. This study scored segment answers against what happened the next week, tried structurally different remedies, and built what survived into `SegmentRanking`.

Reproduce: `python scripts/replay_criteo.py --ranking <fields> --warehouse W.duckdb --out W.json` per contender, then `python scripts/thin_segments.py --derived data/derived name=W.duckdb ...`. The losing contenders were `SegmentRanking` options at commit `91246d0`.

## Answer

| Question | Answer |
|---|---|
| Does pooling make more answers usable, honestly? | No. Hierarchical pooling cut THIN from 85% to 79% and raised recommendations from 53 to 89, but rank 1 had the higher rate the next week in only 70% of them, against 87% for the current method. |
| Does coarser-first ranking? | No. THIN fell to 44%, but answers given at the campaign or segment level covered the next week's cell rate only 64% to 66% of the time before correction, and its recommendations were right 74% of the time. |
| Do longer windows? | Slowly. On day 30, 91% of cells are under 30 conversions with a 7-day window, 85% with 14 days and 76% with 28. A 56-day window could not be tested on 31 days of data. |
| Were the current ranges honest? | Not as statements about next week. Usable cells landed inside 47% of the time (nominal 80%), cells with 20k+ clicks only 16%. Two causes: recent days missing late conversions (actual/forecast 1.09 on days 8 to 23) and real week-to-week drift (1.5 to 8 times binomial noise). |
| What was built? | Rates that count recent clicks at their usual matured share (bias 1.09 to 0.99), and next-week forecasts that carry the learned drift (corrected coverage 82% for big cells, 80% overall). Pooling stays as it was. |
| Do per-segment picks beat one global pick? | Not for conversion rate: +0% (80% range -2.0 to +2.1 points) for the built method. For click-through rate, yes: +8%, range +4.5 to +6.6 points, from 164 segment-days. |

None of the contenders passed the honesty gate fixed before the full runs. Under that rule, the build fixes honesty first and leaves the THIN share where it was.

## Method

**Making segment answers scoreable.** Each ranking cell now produces two findings. The ranking answer is unchanged in kind: the cell's rate over the 28-day window with an 80% interval, ranked within the segment, and the only input to the recommendation rule. The second is a forecast of the same cell's rate over the next 7 days, with a `Commitment`: target window `as_of+1 .. as_of+7`, resolved on `as_of+14` so the last day has had 7 days to convert. Its baselines are `naive` (the cell's raw rate, what the ad platform shows) and `segment` (the segment's overall rate). Its interval is a Beta-binomial predictive interval at the expected number of next-week clicks. It is calibrated per stratum (`thin`, `usable`) like any forecast.

Two findings instead of one, because the two claims differ. "This cell's rate over the window" and "this cell's realised rate next week" have different uncertainty: next week adds the noise of a week's clicks and real drift. Scoring the window's interval against next week's rate would read every thin cell as dishonest by construction. Logging the predictive interval as the ranking answer would make the recommendation rule compare next-week noise.

**Late conversions.** The target is conversions within 7 days of the click, the same outcome the delay forecast scores. Three inputs were compared. `raw` uses the counts as uploaded. `matured` drops the last 7 days. `delay_adjusted` counts each recent day's clicks at the pooled share of conversions usually in by that age. On days 8 to 23 (the delay curve exists from day 8):

| Input | Actual / forecast | Click-weighted error | Corrected coverage (all / 3k+ clicks) | THIN share |
|---|---|---|---|---|
| raw | 1.092 | 25.0% | 80.3% / 70.8% | 81.7% |
| matured | 0.988 | 25.9% | 73.8% / 51.0% | 85.6% |
| delay_adjusted | 0.993 | 24.5% | 81.0% / 75.0% | 81.7% |
| delay_adjusted + drift | 0.993 | 24.5% | 82.4% / 82.0% | 81.7% |

Delay adjustment removes the bias without discarding a quarter of the window. Matured is unbiased but thinner and, without drift, worse covered. A click-based metric (CTR) was also run, as a check free of late conversions.

**Contenders.**

- *Base.* The current method: cell shrunk toward entity rate x segment rate, prior strength learned by method of moments, THIN if under 30 own conversions.
- *Pooled (hierarchical).* The entity's rate is itself shrunk toward campaigns of similar volume (fifths by clicks), with learned strength, and the prior counts as evidence: THIN if the posterior's alpha (own plus pseudo conversions) is under 30.
- *Coarse-first.* Unpooled rate at the finest level with 30 conversions: the cell, else the campaign across segments, else the segment across campaigns (THIN). The level used is reported.
- *Drift.* Added after a 9-day smoke run showed coverage of 45% to 72%, before any full result. The posterior keeps its mean and gains the relative variance between the older and newer halves of the window. Tried on the ranking interval itself, and with pooling.

**Criteria, fixed before the full runs.** (1) Input: actual/forecast closest to 1, then lower weighted error. (2) Honesty gate: forecast coverage after calibration 77% to 83%; mid-PIT coverage of the ranking posterior on usable answers 75% to 85%; recommended rank 1 has the higher next-week rate in at least 80% of judged cases. (3) Engine click-weighted error no worse than naive. (4) Among passers, lowest THIN share wins. (5) If none passes, build what fixes honesty first. Picks against a global pick are reported, not gated.

Truth for scoring comes from the Criteo source (conversions within 7 days of the click), which matches the engine's own outcome rule because each replayed upload restates 7 days back. Forecasts made up to day 23 have a full truth week; the engine itself can resolve only those made up to day 16 inside a 30-day replay.

## Results

Replay of 31 days, 130,144 ranking answers per CVR contender, about 96,000 forecasts scored (days 0 to 23).

| | Base | Pooled | Coarse | Drift on ranking | Pooled + drift | **Built** | CTR (base) |
|---|---|---|---|---|---|---|---|
| THIN share of answers | 84.8% | 79.0% | 44.3% | 84.8% | 96.5% | 84.8% | 27.9% |
| THIN share of clicks | 28.6% | 26.5% | 8.6% | 28.6% | 60.1% | 28.6% | 0.6% |
| Recommendations (31 days, distinct) | 53 | 89 | 63 | 0 | 2 | 62 | 96 |
| Rank 1 higher next week | 87% of 38 | 70% of 69 | 74% of 47 | none | 0 of 2 | 86% of 42 | 89% of 64 |
| Coverage raw / corrected, all | 71.7 / 77.3% | 69.3 / 77.5% | 59.0 / 70.5% | 75.4 / 79.5% | 72.7 / 79.7% | 75.4 / 79.5% | 61.4 / 67.6% |
| Coverage raw / corrected, usable | 46.7 / 71.3% | 49.8 / 69.8% | 60.8 / 77.5% | 64.8 / 79.5% | 62.7 / 86.0% | 64.8 / 79.5% | 56.8 / 64.8% |
| Coverage after calibration acted (days 15-23) | 85.2% | 90.7% | 89.8% | 85.4% | 91.3% | 85.4% | 74.3% |
| Posterior mid-PIT coverage, usable | 47.9% | 51.8% | 61.8% | 65.6% | 63.5% | 48.8% ranking, 65.6% forecast | 58.6% |
| Actual / forecast (days 0-23) | 1.172 | 1.084 | 0.958 | 1.086 | 1.084 | 1.086 | 1.028 |
| Median abs. error, engine / naive (rate points) | 1.91 / 1.36 | 1.72 / 1.36 | 3.34 / 1.36 | 1.98 / 1.36 | 1.72 / 1.36 | 1.98 / 1.36 | 3.65 / 3.76 |
| Click-weighted error, engine / naive | 28.5 / 29.3% | 28.1 / 29.3% | 35.0 / 29.3% | 28.7 / 29.3% | 28.1 / 29.3% | 28.7 / 29.3% | 6.8 / 7.0% |
| Per-segment pick vs global pick | +1.0% | +5.1% | +2.4% | -0.1% | -41.7% | -0.1% | +8.2% |

Except for the drift-on-ranking column, every contender uses delay-adjusted input. The built column's ranking side is the delay-adjusted contender and its forecast side is the drift contender, by construction. A replay of the built code confirms it (see "Built version, replayed").

What limits or explains each number:

- **THIN share.** It counts answers, and most answers are tiny cells: 3,400 of about 4,400 campaign x context cells hold under 30 conversions over a month. By clicks only 29% is thin, so most of the spend already has usable answers. Pooled moves the THIN line rather than the data. Its prior is worth about 160 clicks, or 8 conversions, because cells really do differ from the additive expectation. Coarse moves the THIN line by answering a different question.
- **Recommendations.** More recommendations are worth nothing if they are wrong. Pooling's extra 36 come mostly from cells whose own data is thin and whose rank comes from the campaign's overall rate. Next week those picks were right 70% of the time. The 80% interval rule implies better than 80%.
- **Coverage, raw.** Usable cells are where the method was dishonest: 47% raw. Thin cells look fine (75%) partly because their outcomes are discrete. A cell expecting 5 clicks next week can only land on 0, 20% or 40%, and an inclusive interval over a few values over-covers. The mid-PIT check removes that effect and agrees on usable cells (48%).
- **Coverage, corrected.** Calibration widened intervals and brought overall coverage to 77% to 80%. On the days it had acted (15 to 23) it over-covered (85% to 91%). It fits one widening per stratum, mostly from thin cells, and the engine scores its log-scale offset (`log(x + 0.5)`), built for counts, on rates around 5%. Treat these as direction, not precision: only 9 days were calibrated.
- **Error against naive.** The median favours the raw rate because most cells have zero conversions both before and after, so the raw rate of 0% is exactly right. Weighted by clicks the engine is slightly better (28.7% against 29.3%). The `segment` baseline is far worse (79.5%), so cells genuinely differ within a segment.
- **Picks.** Per segment and day, the best usable answer was compared with the one campaign that has the best smoothed overall rate. Both were valued at their realised rate in that segment the next week. Units where either had no clicks next week drop out, which leaves 141 segment-days for CVR. Criteo has 7 context segments, so this is a small sample. Pooled's +5.1% looks good, but its rank-1 picks lose head-to-head to rank 2 too often to trust its recommendations. CTR's +8% is the only clear per-segment gain.
- **Drift on the ranking interval.** It was honest-er (posterior coverage 66%) but cleared zero recommendations, while the base method's recommendations were right 87% of the time. Drift that hits a whole segment moves both campaigns being compared, so it largely cancels in a comparison, and an absolute-drift interval is too wide for that use. That is why the build puts drift only on the next-week forecast.

## Built version, replayed

The built `SegmentRanking` (commit `4bc88db`) was replayed over the same 31 days. Every row of the built column above came back identical: 130,144 answers, 84.8% THIN, 62 recommendations, 86% of 42 right the next week, coverage 75.4% raw and 79.5% corrected (usable cells 64.8% and 79.5%), click-weighted error 28.7% against 29.3% naive, and per-segment picks -0.1% against a global pick.

The engine's own track record, which can resolve only forecasts made up to day 16, reads `segment_ranking@2[metric=cvr,window=28]`: `usable` 7,007 scored, 65.3% raw and 73.6% corrected; `thin` 58,641 scored, 76.1% and 77.5%. Calibration first acted on day 14 for both strata. The harness numbers are higher for usable cells because they include days 17 to 23, when calibration had more history.

Mid-PIT coverage of the built forecast's own Beta (with drift) on usable cells is 65.6%, against 48.8% for the ranking posterior. Before calibration, the drift term closes about half of the gap to 80%. Calibration closes the rest.

## Limits

- One dataset, one breakdown (an anonymised context field with 7 values), 31 days. Forecasts with a full truth week exist only for days 0 to 23, and calibration acted on 9 of them.
- The drift is one number per breakdown and day, weighted toward big cells. Small cells may drift differently, and 82% coverage on big cells does not prove the same for medium ones (the drift contender's mid-PIT coverage, before calibration, was 63% to 64% for cells with 500 to 20k clicks).
- The posterior coverage of usable ranking answers stays at 49% when the claim is about next week. The ranking interval is honest only as a statement about the window. Explanations must keep saying "over the last 28 days".
- "Favour campaign A over campaign B in a segment" is the engine's question, but Criteo campaigns are different advertisers. The pick test measures ranking skill, not a real budget decision.
- Coverage of the delay-adjusted input depends on the pooled delay curve. Before day 8 there is no curve, the input is raw, and those days carry the 1.17 bias.

## What it means for the product

1. **Lead per-segment answers with the click-weighted view.** "85% of answers are thin" is true of answer counts, but only 29% of clicks sit in thin cells. Show the cells where the money is and summarise the tail as "not enough data yet".
2. **Do not pool or coarsen to manufacture answers.** Both raise the answer count and lower the hit rate of the advice. Coarse answers also say something about the campaign, not the segment.
3. **Offer click-based rankings when conversions are thin.** CTR answers are 72% usable, their recommendations were right 89% of the time, and per-segment picks beat a global pick by 8%. Conversion-rate answers did not beat a global pick on this data.
4. **Separate "has been" from "will be".** The ranking range describes the window. The next-week range must be wider, because rates drift. The scorecard now measures the second one.
5. **Longer windows help slowly** (91% to 76% thin from 7 to 28 days). Test 56 or 90 days on a longer dataset before promising them.

## Reconciliation notes

Deviations from `docs/design/engine-core.md`:

- **Two findings per ranking cell.** The design's follow-up was to log "a ranking answer's rate as a forecast of the same cell's rate in a later window". The ranking answer stays unscored and a separate forecast finding, same subject and metric, carries the `Commitment`. The two have different estimate keys because the key includes the target window. The reason is in Method.
- **`segment_ranking` is version 2** (`segment_ranking@2[metric=cvr,window=28]`), because answers now come with forecasts and use delay-adjusted denominators. Strata are `thin` and `usable`.
- **`correct()` floors only counts.** The naive floor ("never below what is already seen") applied to rates would pin a corrected rate at the raw rate.
- **Calibration scale.** `calibrate` and `correct` work in `log(x + 0.5)`, which suits counts. For rates near 5% the bias multiplier is almost inert and the widening is roughly linear. A rate-aware scale (logit) is a follow-up.
- **`explain`** has a headline for rate forecasts, and templates for the new step codes `ranking.matured`, `ranking.drift` and `ranking.forecast`.
- **The CLI's forecast count includes segment-rate forecasts**, and `adperf run` lists them before the delay forecasts. The CLI test now finds the delay line by its text. Ordering the list by what the user acts on is a follow-up.
- **`engine` exports `Metric`**, so a `SegmentRanking` with another metric can be built through the public surface (the replay script's `--ranking metric=ctr`).
- **`_pooled_share_by_age` repeats part of `DelayForecast`'s curve.** It was left separate because another change edits `DelayForecast`. Merge the two once both land.
- **`scripts/replay_criteo.py`** takes `--derived`, `--warehouse`, `--out` and `--ranking`, and logs recommendation ids per day.
