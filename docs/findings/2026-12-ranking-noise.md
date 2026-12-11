# Does the window's ranking interval carry the noise factor? (6 Dec 2026)

`segment_ranking@4` counts a forecast's trials `dispersion` times fewer (alternate days of each cell against each other, at least 1; about 1.2 on Criteo). The window's own interval, which decides each campaign's leader and every recommendation through the non-overlap rule, did not. This study measures whether that leader call holds on the next week's real data, widens the interval by the same factor, and checks the calls that remain.

## Answer

| Question | Answer | Evidence |
|---|---|---|
| Was the window interval too narrow? | **Yes.** Its median width grows 10% for click rate, 26% for conversion rate and 28% for cost per conversion once the factor applies. Dispersion is fitted per metric and scope, so it is not 1.2 everywhere. | Criteo, median after/before width over 135,564 / 130,144 / 135,564 answers. |
| Did the fix change which calls clear the rule? | **Yes, 10.2% fewer.** Leader calls (a rank 1 segment clear of rank 2, neither thin) fall from 7,803 to 7,083, equal to the replays' recommendation counts. No call appears that was not there. | Criteo replay days 0 to 30, 675 campaigns, 3 metrics. |
| Do the remaining calls hold out of sample more often? | **Yes, slightly.** The rank 1 segment beats rank 2 in the next real 7 days on 86.3% of the remaining calls, against 85.4% before. The calls removed held on 76.9%. A removed call is not a wrong call: it held three times in four. It was a weaker one. | 5,370 scorable calls before, 4,817 after, 553 removed. |
| Do the remaining calls reverse confidently less often? | **Yes.** A confident reversal (the next week's gap points the other way at z beyond 1.28) happens on 5.1% of remaining calls, against 5.4% before and 8.1% among the removed. | Same calls. |
| Does GA4 agree? | **It cannot say.** 46 calls fall to 43 and the 3 removed all held, but 43 calls over 91 days from 6 channels is too few to judge. | GA4 replay, 91 days. |
| Shipped? | **Yes, `segment_ranking@5`.** The fix did not make out-of-sample calls worse in any metric. | Per-metric table below. |

## Method

**Replays.** `scripts/replay_criteo.py` (30 days, 7-day restatement, cuts total and `x_cat6`, rankings on click rate, conversion rate and cost per conversion, no delay forecasts) at `3181f0f` and at this change. `scripts/replay_ga4.py` defaults (91 days) before and after. Both read the main checkout's `data/` read-only.

**Scoring** (`scripts/ranking_holdout.py`). A leader call is the rule `_recommend` applies: rank 1's interval clear of rank 2's, neither flagged thin. For each call on as-of day t, the outcome is the two segments' real rates over days t+1 to t+7 from the Criteo source: clicks per impression, conversions per click (every conversion, by click day), spend per conversion. The call holds when rank 1's realised rate is better. A confident reversal is a realised gap against the call with z beyond 1.28 under that week's binomial (Poisson for cost) noise. Calls are matched between runs by day, campaign and segment pair. Point estimates are unchanged, so ranks and pairs are identical and the fixed calls are a subset of the old ones.

## Results (Criteo)

| Metric | Calls every day: before / after | Scorable calls before | After | Removed | Held before | Held after | Held, removed | Reversed before / after / removed |
|---|---|---|---|---|---|---|---|---|
| Click rate | 6,885 / 6,271 | 4,780 | 4,299 | 481 | 85.4% | 86.3% | 77.5% | 5.3% / 5.1% / 7.1% |
| Conversion rate | 577 / 489 | 363 | 306 | 57 | 76.0% | 77.5% | 68.4% | 10.2% / 9.2% / 15.8% |
| Cost per conversion | 341 / 323 | 227 | 212 | 15 | 98.7% | 99.5% | 86.7% | 0.9% / 0.0% / 13.3% |
| All | 7,803 / 7,083 | 5,370 | 4,817 | 553 | 85.4% | 86.3% | 76.9% | 5.4% / 5.1% / 8.1% |

Scorable means a full next week exists in the source (as-of days 0 to 23) and both segments have a rate. On one as-of day in seven (so the outcome weeks do not overlap): 758 calls hold 84.3% before and 673 hold 85.4% after; the 85 removed hold 75.3%.

## Limits of the number

- **Hold rate is not coverage.** A leader call is a claim about order, and the 80% level is a claim about a range. A call that holds 86% of the time is not an 80% claim met. Neither can be read off the other.
- **The outcome is itself a draw.** The next week's two realised rates carry binomial noise, so a true leader with a small gap loses some weeks even if the call was right. No rule scores 100%. The confident-reversal rate is the part less limited by this: it counts only realised gaps beyond that noise.
- **Overlap.** Windows are 28 days and as-of days are daily, so one campaign's pair is called on many consecutive days with almost the same evidence. The 5,370 calls are not 5,370 independent trials. The one-in-seven subset has disjoint outcome weeks, not disjoint windows, and is the better guide to the sign of the change, not its size. The confidence intervals in `ranking_holdout.py` assume independence and are too tight.
- **Thirty days.** One Criteo month, with a click rate rising from about 35% to 37%. A trend carries the old leader further ahead and helps every hold rate. Nothing here tests a reversal season.
- **The gain is small.** 85.4% to 86.3% is within what the overlap above could produce on its own. The sign agrees in every metric and every subset, and the removed calls hold less often than the kept ones in each, but this study supports "not worse and slightly better", not a measured benefit.
- **GA4 and Conjura.** GA4 has 46 calls. Conjura was not run.

## Reconciliation notes

- **Where the factor lives.** `_discounted(a, b, dispersion)` gives the effective posterior once. The window interval and the forecast both read it, so the two cannot disagree. The point still uses the undiscounted counts. The two shapes considered (a discounted pair of columns, or a per-row posterior type) are in the session scratch; the first was chosen because the window interval is a vectorised column operation with two readers.
- **`segment_ranking@5`.** Calibration of the forecast ranges restarts, as it did at version 4, because estimate keys include the version. `tests/fixtures/golden_brief.txt` changes only in the recommendation ids (four lines); nothing else in the brief moves.
- **Not done.** No `ranking.*` step tells a reader the window range was widened for noisier-than-binomial counts; the forecast's `ranking.drift` step still carries `dispersion`. Adding one would change every stored explanation.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Criteo is untouched. `scripts/ranking_holdout.py --source ga4` scores a GA4 replay's leader calls against the loader's next-week conversions, so it carried the same error twice, in the replay and in the truth. This section reruns the GA4 replay (`replay_ga4.py` defaults) and `ranking_holdout.py --source ga4` on the fixed loader with today's engine (main at ce35829). The old-loader column is the same engine with the old purchase partition.

**No verdict changed: GA4 still cannot say.** 29 calls over 91 days from 6 channels is too few to judge.

| GA4 leader calls | Original (engine before / after the noise change) | Today's engine, old loader | Rerun |
|---|---|---|---|
| Calls, every day | 46 / 43 | 43 | 29 |
| Calls scored against the next 7 days | not listed | 35 | 29 |
| Calls that held | 3 removed by the change all held | 23 of 35 (65.7%) | 20 of 29 (69.0%) |
| Confidently reversed | not listed | 6 | 4 |
| Weekly calls (every 7th day) | not listed | 0 | 5, of which 4 held |

- **"46 calls fall to 43 and the 3 removed all held":** the before-and-after of the noise change is not rerun (it needs an engine checkout at `3181f0f`). On the fixed loader the engine as it is today makes 29 calls, not 43.
- **Hold rate 69% (80% interval 57% to 79%):** close to the 65.7% under the old loader; 29 overlapping calls cannot separate them.
- `ranking_holdout.py` needs `before=`. The first chained run passed only `after=` and the script refused it with `KeyError: 'before'`, so that was a misuse, not a crash. The figures come from the later `before=` run. The script is not changed here.
- The Criteo rows and the interval widening itself are unaffected.
