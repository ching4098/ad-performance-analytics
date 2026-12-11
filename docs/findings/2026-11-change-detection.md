# Change detection for the weekly review

`adperf changes [--since DAY]` now says what moved against the period before, whether each campaign's move is a real shift, within normal variation, or too early to tell, and where it came from (day, segment; and for the total, which campaigns). Every number below comes from the real Criteo and GA4 replays. Nothing was injected, scaled or synthesised. The unit-test fixture (`tests/synthetic.py`, `step=`) checks code behaviour only, and no number here comes from it.

## Answer

The shipped detector is the **day** model. It judges a change against Poisson noise plus how much a campaign's days scatter within a window. Neither detector met every line of the pass rule on Criteo. Under the rule fixed beforehand, the closer one ships with its failure stated.

| Line (pass) | Criteo, day model (shipped) | Criteo, week model | GA4, day model | GA4, week model |
|---|---|---|---|---|
| P1 placebo flag rate (at most 10%) | **7.5%** pass | 4.2% pass | **6.6%** pass | 2.3% pass |
| P2 flags that persist (at least 75%) | **64.3%** fail | 64.7% fail | **78.4%** pass | 86.1% pass |
| P2 ceiling: large moves that persist, any detector | 77.1% | 77.1% | 84.4% | 84.4% |
| P3 traffic-confirmed shifts detected (at least 50%) | **52.8%** pass | 33.0% fail | 53.3% (n=15, not judged) | 53.3% (n=15, not judged) |
| P4 early calls that agree with the matured call (at least 90%) | **98.7%** pass | 99.0% pass | **99.8%** pass | 99.8% pass |
| P5a segment named early = named once matured (at least 80%) | **94.1%** pass | 94.2% pass | **98.5%** pass | 99.5% pass |
| P5b named segment's own change persists (at least 70%) | **63.1%** fail | 63.6% fail | **79.0%** pass | 86.8% pass |
| Flag rate on real comparisons (reported) | 30.7% | 22.4% | 37.0% | 19.6% |

In plain terms:

- **False alarms are under 1 in 10.** Two halves of the same fortnight (alternate days) are flagged as different 7.5% of the time on Criteo and 6.6% on GA4.
- **Late conversions no longer read as drops.** As of a week's last day, the delay-corrected call agrees with the matured call 96.6% of the time on Criteo, and 32.5% of campaigns are told "too early". Comparing what has arrived so far agrees only 72.9% of the time and calls 1,785 false drops (of 9,224 comparisons).
- **Real shifts are found about half the time on Criteo.** When clicks moved 25% or more, the conversion change is flagged in the clicks' direction 52.8% of the time at 100+ conversions: 36% for clicks moves of 25 to 50%, 76% for 50% or more.
- **Persistence fails on Criteo, and the truth caps it.** On Criteo, flagged shifts persist into the next week 64% of the time, against 53% for unflagged changes. Even large matured moves (over 50%, 100+ conversions) persist only 77%, whatever the detector. Criteo's four weeks of clicks are dominated by weekly swings that partly revert. At 300+ conversions, flags persist 75%.
- **A real shift beats the week before as a forecast.** On the shift calls, the logged next-week forecast (the new level) has volume-weighted error 0.36 against 0.68 for "same as the week before" on Criteo, and 0.87 against 1.99 on GA4.

## Method

**Data.** The Criteo replay (`scripts/replay_criteo.py` exports, 7-day restatement, clicks on days 0 to 30, uploads to day 37) and the GA4 replay (`scripts/replay_ga4.py` exports, channels as campaigns, device as the segment, 91 cohort days). Both are ingested by `engine.ingest_rows` as daily uploads. `scripts/changes.py` then runs `ChangeDetection(lag_days=k, noise=…)` through `engine.run` as of e + k for every window end e from day 13 to the last click day, and every maturity k = 0 to 7. It judges the logged answers. `--judge-only` rejudges a ledger without rerunning.

**Footing.** Each campaign-day is read as conversions by day 7 after delivery: the version uploaded at age 7 once matured, else the engine's own early delay forecast (`DelayForecast(7)`), with its spread combined across days using the correlation the campaign total already learns. A young day without a learned delay is unknown, and the call is "too early".

**The test.** z = log((C + 0.5) / (P + 0.5)) / sqrt(2 / (m + 0.5) + rel), where m is the mean of the two windows. A call is a shift when |z| > 1.645, so about 1 in 10 steady campaigns is flagged by chance. It is too early when the call at the low end of the delay range differs from the call at the high end. The two detectors differ only in `rel`:

- **day**: `2 phi / n`, with phi from Var(day) = m + phi m², fitted on matured windows.
- **week**: the variance of log(window / window before) beyond Poisson, fitted on every adjacent pair of matured windows. With no such pair yet (Criteo ends 13 to 19) it falls back to the day model; 39% of its Criteo comparisons did.

Both fits use a median, so that past real shifts do not count as normal variation.

**Decomposition.** Additive contributions: campaigns to the total, days (paired by weekday) and segments to a campaign. Each is shrunk by its own noise as Δ · max(0, 1 − var/Δ²), and is named only when something survives. A day is named only when it holds a third of the change. Immature segment values are the campaign-day's delay-corrected total, split by the segment's share of conversions seen (of clicks when none are seen).

**Ground truth** (fixed in the pass rule, commit 865d35b): persistence into the matured next week; clicks moving 25%+ (traffic-confirmed shifts); a placebo of alternate days over the same 14 matured days (real values, only regrouped); the matured call as truth for early calls.

**Samples.** Window ends step by one day, so the 12,020 Criteo and 474 GA4 matured comparisons overlap and are correlated. Independent weeks are about a seventh of that. GA4 has 6 channels. Its lines are judged only where n ≥ 30, which excludes P3.

### Pass rule, as fixed before the first run (commit 865d35b)

Definitions:

- A **window** is 7 consecutive days. Weeks are aligned to the replay's day 0. A comparison is window W against window W-1 for one campaign (GA4: one channel).
- **Matured** means every day of both windows is at least 7 days old, so each day is read as "conversions by day 7", the engine's early horizon. The matured comparison is made as of W's last day + 7.
- **Persists**: the change from W-1 to W persists when the matured W+1 lies on W's side of the geometric midpoint of W-1 and W.
- **Traffic-confirmed shift**: the campaign's clicks moved by 25% or more between W-1 and W. Clicks arrive without delay and in counts large enough that this is not noise, so conversions are expected to move with them. Size bands are the previous window's matured conversions: 10 to 29, 30 to 99, 100 to 299, 300 and more.
- **Placebo**: the same two calendar weeks, with the 14 days split into alternate days, so each half holds every weekday once. The values are real and only regrouped; any difference between the halves is noise.

A detector passes when it meets P1 to P4 on Criteo. GA4 is judged against the same lines where a line has at least 30 comparisons, and reported otherwise.

| | Line | Pass |
|---|---|---|
| P1 | False alarms: flag rate on placebo pairs (campaigns with 30+ conversions in the pair) | at most 10% |
| P2 | Precision: share of matured flags (max of the two windows 10+ conversions) that persist into W+1 | at least 75% |
| P3 | Detection: traffic-confirmed shifts of 25%+ with 100+ matured conversions in W-1, flagged in the clicks' direction once matured | at least 50% |
| P4 | Maturity: claims made 0 to 6 days after W's end that are not "too early", agreeing with the matured verdict (up, down, steady) | at least 90% |
| P5 | Attribution (judges the decomposition): for flagged shifts with a segment cut, the named main segment is (a) the one named once matured, for claims made early; (b) a segment whose own change persists into W+1 | (a) at least 80%; (b) at least 70% |

Also reported, not judged: P3 by shift size (25 to 50%, 50%+), by size band and by maturity (0 to 7 days after W's end); the "seen so far" comparison beside P4; the flag rate on all real comparisons; the raw largest-change segment beside P5.

Choice: the detector that passes P1 to P4. If both pass, the higher P3. If neither passes, the closer one ships with its failures stated.

## Results, by maturity (Criteo, day model)

| Days after the week's end | Too early | Agree with matured | Seen-so-far agrees | Seen-so-far false drops | P3 detected |
|---|---|---|---|---|---|
| 0 | 32.5% | 96.6% | 72.9% | 1,785 | 42.6% |
| 1 | 25.6% | 97.7% | 81.6% | 1,145 | 44.3% |
| 2 | 19.6% | 98.4% | 88.0% | 717 | 47.0% |
| 3 | 13.9% | 99.0% | 92.5% | 435 | 49.1% |
| 4 | 9.4% | 99.2% | 95.8% | 241 | 49.8% |
| 5 | 5.7% | 99.6% | 97.8% | 123 | 50.8% |
| 6 | 2.4% | 99.7% | 99.4% | 32 | 51.5% |
| 7 (matured) | 0 | (truth) | | | 52.8% |

GA4 at day 0: 29% too early, 99.3% agree, seen-so-far 90.9% with 15 false drops.

P3 by size band, Criteo day model: 29% at 10 to 29 conversions, 48% at 30 to 99, 49% at 100 to 299, 60% at 300+. P2 by band: 58%, 63%, 73%, 75%.

**Scored forecasts** (the next window at the latest level, by call; raw 80% range coverage; volume-weighted error of new level / seen so far / week before):

| | n | Coverage | New level | Seen so far | Week before |
|---|---|---|---|---|---|
| Criteo shift | 881 | 52% | 0.36 | 0.40 | 0.68 |
| Criteo steady | 4,364 | 66% | 0.21 | 0.28 | 0.22 |
| Criteo too early | 2,063 | 63% | 0.29 | 0.35 | 0.33 |
| GA4 shift | 73 | 82% | 0.87 | 0.75 | 1.99 |
| GA4 steady | 239 | 94% | 0.39 | 0.42 | 0.48 |
| GA4 too early | 78 | 91% | 0.44 | 0.46 | 0.72 |

## What each number is limited by

- **P1** rests on the day noise model. It is under 10% on both replays only after a bug fix. The first runs compared SS/(k·var) with the median of chi²ₖ rather than chi²ₖ/k, which fitted phi = 0 (Poisson only) and gave 17% (Criteo) and 24% (GA4) placebo flags. Those runs are discarded. The placebo removes weekly drift by construction, so it measures day noise only.
- **P2** is limited by the truth more than by the detector: 77% is the ceiling on Criteo. A flag that reverts may still have been real (a one-week promotion or budget pause). Persistence calls it a false alarm anyway.
- **P3** is limited by volume. A 25% move at 30 conversions a week is inside Poisson noise (sd of the log ratio about 0.26). Conversions also moved less than clicks: the median conversion ratio on traffic-confirmed shifts was 1.37x.
- **P3 at early maturity** is lower (43% at day 0) because the delay forecast pulls young days toward clicks × the campaign's usual conversion rate. That attenuates a conversion-rate shift until the days mature, and "too early" absorbs the rest.
- **The week model** learns that normal variation is wide: rel 0.33 on GA4 (±160% at 100 conversions, the November to January season) and about 0.09 on Criteo. With that floor it misses most traffic-confirmed shifts. The day model's floor on Criteo is ±39% at 100 conversions.
- **Shrinkage does not improve attribution on these replays.** The named segment persists as often as the raw largest mover: 63.1% against 63.7%. On a hundred-segment export, shrinkage is what keeps small noisy segments out of the sentence.
- **Forecast ranges under-cover on Criteo**, at 52 to 66% raw. The mean-based spread they use needs two matured weeks before the window. Before that (as of days 13 to 19) they fall back to day noise, which is too narrow for a week ahead. Calibration had too few scored forecasts in a 30-day replay to act.
- **Account total to campaign** attribution (P5c) has n = 11 on Criteo and 69 overlapping on GA4: 64% and 78% of named campaigns' moves persist, against 73% and 80% for the raw largest mover. It is reported, not judged.

## What it means for the workflows

- **Weekly review.** "What changed, and is it real" now has an engine answer with a stated false-alarm rate, and it says "too early" instead of reporting late conversions as drops. That was the largest error a naive week-over-week view makes: 1,785 false drops on Criteo at day 0.
- **Investigate.** The path from total to campaign to day or segment exists in `adperf changes` and `adperf explain <id>`. Each step says what moved beyond noise and by how much.
- **The brief.** Real shifts are candidates for the ranked brief. On Criteo the day model flags 31% of campaign-weeks, which is too many to show unranked. The brief's ranking (another worker) should weigh them by the shrunk size of the move.
- **Follow up.** The scored next-window forecast already checks a "real shift" claim against the following week. The track record shows it per call.

## Decisions for the product owner

- Whether `ChangeDetection` joins `ANALYSES` and runs on every `adperf run`. It is left out to avoid changing `run`'s output and the shared tuple; `adperf changes` runs it on demand and logs it.
- Whether "real shift" should mean "beyond day noise" (shipped: catches more, flags 31% of Criteo campaign-weeks) or "beyond usual week-to-week variation" (the week model: flags 22%, misses two thirds of traffic-confirmed shifts).
- Whether to retest P2 on a longer real export. Criteo's 30 days and GA4's single season cannot separate a weak detector from a weakly persistent world.

## Reconciliation notes (deviations from engine-core.md)

- **New module `engine/_changes.py`.** The module map lists four modules. This adds one that owns change detection, because `_analyses.py` is shared with the calibration and ranking work this round.
- **An analysis runs another analysis.** `ChangeDetection` calls `DelayForecast.run` and `_window_correlation`, as `CampaignTotal` does, and uses the raw (uncalibrated) day forecasts, as `CampaignTotal` does.
- **An analysis outside `ANALYSES`.** `engine.changes()` passes `ChangeDetection(window_days=…)` to `run(analyses=…)`, so its answers are logged, deduplicated and scored like the rest. `capabilities` does not list it.
- **`explain` dispatches on the analysis name** for change answers (`_changes.headline`). The other headlines dispatch on metric and commitment.
- **A lagged window logs no forecast.** With `lag_days > 0` the next window is partly known, so only the answer is logged. The CLI always uses lag 0.
- **Public surface additions:** `ChangeDetection`, `changes`, `ChangeReport`, `Change`.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

The GA4 loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion, so the GA4 replay behind this study read 4,475 conversions instead of 5,357 (see `2026-11-ga4-replay.md`). Criteo is untouched. This section reruns `python scripts/changes.py ga4` (all lags and both noise models, 91 cohort days) on the fixed loader with today's engine (main at ce35829). The original ran on the engine of its day, so differences mix the loader fix and engine changes since.

**No GA4 verdict changed.** Every GA4 line that was judged passes as before, and P3 is still not judged (19 comparisons, under 30). Criteo's columns, and with them the choice of the day model, are untouched.

| GA4 line (pass) | Day model, original | Day model, rerun | Week model, original | Week model, rerun |
|---|---|---|---|---|
| P1 placebo flag rate (at most 10%) | 6.6% pass | 6.5% pass | 2.3% pass | 6.5% pass |
| P2 flags that persist (at least 75%) | 78.4% pass | 76.9% pass (n=117) | 86.1% pass | 78.1% pass (n=114) |
| P2 ceiling, large moves that persist | 84.4% | 81.8% | 84.4% | 81.8% |
| P3 traffic-confirmed shifts detected (at least 50%) | 53.3% (n=15, not judged) | 42.1% (n=19, not judged) | 53.3% (n=15, not judged) | 42.1% (n=19, not judged) |
| P4 early calls that agree with matured (at least 90%) | 99.8% pass | 99.7% pass | 99.8% pass | 99.8% pass |
| P5a segment named early = named matured (at least 80%) | 98.5% pass | 96.8% pass | 99.5% pass | 97.0% pass |
| P5b named segment's own change persists (at least 70%) | 79.0% pass | 77.3% pass | 86.8% pass | 77.6% pass |
| Flag rate on real comparisons (reported) | 37.0% | 31.4% | 19.6% | 28.3% |

- **P2 is closer to its line on the day model:** 76.9% against 75%, on 117 flags from 6 overlapping channels. A pass by 2 points on that sample is not stronger than the original's pass by 3. The week model's lead on GA4 shrinks from 7.7 points to 1.2.
- **P3 on GA4 is still not judged and now reads below the line (42.1%, 8 of 19).** It was 53.3% on 15. Neither number is evidence either way.
- **GA4 at day 0 (day model):** the original reported 29% too early, 99.3% agree, seen-so-far 90.9% with 15 false drops. Rerun: 23.2% too early, 99.4% agree, seen-so-far 90.4% with 15 false drops (426 comparisons). The claim that the delay-corrected call beats "seen so far" holds at every maturity: 99.4% to 100% against 90.4% to 99.8%.
- **"A real shift beats the week before as a forecast":** holds on GA4. Weighted error of the new level against the week before is 0.55 against 1.55 (raw point, day model), from 0.87 against 1.99.

Scored next-window forecasts on GA4, day model, raw 80% coverage and weighted error of new level / seen so far / week before:

| Call | n (original, rerun) | Coverage (original, rerun) | Original | Rerun |
|---|---|---|---|---|
| Shift | 73, 72 | 82%, 68.1% | 0.87 / 0.75 / 1.99 | 0.55 / 0.48 / 1.55 |
| Steady | 239, 270 | 94%, 71.5% | 0.39 / 0.42 / 0.48 | 0.35 / 0.38 / 0.41 |
| Too early | 78, 90 | 91%, 72.2% | 0.44 / 0.46 / 0.72 | 0.47 / 0.50 / 0.72 |

The raw coverage on GA4 drops by 14 to 23 points. That is not a change of claim here (the pass rule judges calls, not coverage), but it feeds `2026-11-ranges.md`, where GA4 change-detection coverage is a judged line; see that file's correction. On shift calls the new level still loses to "seen so far" on GA4 (0.55 against 0.48), as it did (0.87 against 0.75).

- **Account total to campaign attribution (P5c, reported, not judged):** 76.9% of named campaigns' moves persist against 73.8% for the raw largest mover (65 comparisons), from 78% against 80% (69). The named campaign now beats the raw largest mover on GA4; it did not.

**Not rerun:** Criteo, the GA4 week-model noise floor (rel 0.33) and the by-size-band P2 and P3 tables.
