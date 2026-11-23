# Campaign totals: lead with the delay-corrected total (23 Nov 2026)

The delay forecast answers per campaign-day. A person asks per campaign: "how many conversions did the last week bring, once the late ones arrive, and what did each cost?" This change adds that total, logs and scores it like every other forecast, and makes it the first thing `adperf run` prints. The point is the sum of the day forecasts. The hard part is the range. A campaign's days miss in the same direction, so their ranges cannot be combined as if independent.

Reproduce: `python scripts/replay_criteo.py --days 37 --restate-days 7 --horizons 7 --cuts total --totals learned,independent` and `python scripts/replay_ga4.py` (add `--totals learned,independent` for the comparator). The four-option comparison ran on commit `Prototype campaign totals with four ways to build the range`, where `CampaignTotal.together` also took `forward` (shipped, now called `learned`), `learned` (in-sample) and `comonotone`.

## Answer

| Question | Answer |
|---|---|
| What ships? | `CampaignTotal` (`campaign_total@1[horizon=7]`), in `ANALYSES`. Per campaign: conversions over the recent unmatured days, once late ones arrive, with an 80% range. Also cost per conversion when the upload has spend and at least one conversion has been seen. Both are scored, with `naive` = what has been seen so far. |
| Is the total better than "seen so far"? | Yes, by a wide margin. Volume-weighted error 6.0% against 18.6% on Criteo (20,102 totals) and 7.7% against 13.7% on GA4 (390). Cost per conversion: 22.9% against 31.4% on Criteo. Summed forecasts land at 0.997 (Criteo) and 1.018 (GA4) of the summed outcomes. |
| Which range? | **Days' ranges combined with a correlation learned forward from matured days**. The delay is fitted on the older half of matured days, and the newer half is replayed as forecasts. It is the only option whose raw 80% range covered 75% to 85% on both replays: 76.5% on Criteo, 81.5% on GA4. Cost per conversion covered 76.1% on Criteo. |
| Why not the independent sum? | It is too narrow. It covered 66.5% on Criteo, and 70.8% even once history is long. Day errors within a campaign correlate at about 0.25 on Criteo and 0.13 on GA4, measured from scored day forecasts. |
| Did it pass every pre-set check? | No. It failed the size-band check on Criteo. Totals of 26 to 100 conversions were covered 68.5% of the time, against a 70% floor. It also covers only 66.7% in the first two weeks, before 14 matured days exist (see Limits). Self-correction brings the corrected coverage to 83.7% (Criteo) and 76.4% (GA4). |
| What changed in `adperf run`? | It prints the totals first, largest campaign first, conversions then cost per conversion. The summary line and the day forecasts follow. |

## Method

**Data.** Both replays at horizon 7. Criteo Attribution has 675 campaigns and click days 0 to 30. It ran to day 37 with the total cut only, so every total made on days 7 to 30 resolves. GA4 has 6 channels as campaigns over 92 days, as in `docs/findings/2026-11-ga4-replay.md`. GA4 has no spend, so cost per conversion is tested on Criteo only.

**The total.** A campaign's total covers the days the delay forecast covered on that run: days `as_of - 6` to `as_of` with clicks or a conversion. Point = Σ day points. Seen = Σ seen. Each day's spread in conversions is read back from its own range: `s = (point + 0.5) · log((hi + 0.5)/(point + 0.5)) / z80`. With one correlation ρ between any two days, `Var(total) = (1 − ρ) Σ s² + ρ (Σ s)²`. The range is log-normal in `total + 0.5`, and never below what has been seen. Cost per conversion is `spend / total`, and its range is `spend / hi` to `spend / lo`. The target is the forecast days, and it resolves on `as_of + 7`, when the newest day reaches the horizon.

**Outcome.** The scorer sums the target's days at their latest version on the resolution day. With a 7-day restate window, that version is each day's count at age 7, the same value the day forecasts are scored on. So the total's outcome equals the sum of its days' outcomes. With a longer restate window, the older days would be read past age 7 (see Limits).

**Options for the range.**

- **Independent:** ρ = 0.
- **Comonotone:** the range is [Σ lo, Σ hi], as if all days missed as one (ρ = 1, roughly).
- **Learned in-sample:** ρ is learned from the snapshot's matured days. Each window of 7 matured days is forecast as if on its last day, by the delay model fitted on those same days. ρ is fitted by moments on standardised log errors: the mean product of two different days' errors over the mean squared error.
- **Learned forward (shipped):** as in-sample, but the delay is fitted on the older half of matured days, and windows from the newer half are scored. It needs 14 matured days and falls back to in-sample before then.
- **Learned from scored history (offline only):** ρ is estimated, as of each day, from the scored day forecasts of totals already resolved. This ran on the replays' per-forecast rows. It is not built (see Product decisions).

All five use the same point, so they differ only in range width.

**Criteria, fixed before the runs.** An option passes if its raw 80% range covers the outcome 75% to 85% of the time overall on each replay, and 70% to 90% in each size band (outcome 0, 1 to 5, 6 to 25, 26 to 100, over 100) with at least 100 totals. Of the options that pass, the narrowest by median log width wins. Raw is judged, not corrected. Self-correction needs 20 scored totals per stratum, and a one-campaign account produces one total a day, so it waits weeks for that.

## Results

### Re-aggregated per-forecast rows (offline)

The day forecasts of the baseline replays were grouped per (as_of, campaign). Only totals made after some history had resolved are counted: 15,398 on Criteo and 384 on GA4. Raw coverage:

| Option | Criteo | GA4 | Median log width (Criteo / GA4) |
|---|---|---|---|
| Independent | 68.6% | 77.3% | 0.252 / 0.243 |
| Comonotone | 91.7% | 98.2% | 0.489 / 0.455 |
| ρ from scored history, standardised errors | **83.9%** | **81.5%** | 0.349 / 0.275 |
| ρ from scored history, count errors | 82.3% | 84.1% | 0.337 / 0.286 |
| ρ fixed at Criteo's 0.245 | 83.1% | 92.4% | 0.343 / 0.333 |
| ρ fixed at GA4's 0.131 | 78.2% | 86.7% | 0.306 / 0.297 |

The in-sample correlation of day errors is 0.245 on Criteo and 0.131 on GA4. A constant fitted on one dataset over-covers or under-covers on the other, so ρ must be learned per account.

### Full replays with the analysis in the engine

All totals made, scored when resolved. Raw / corrected coverage:

| Option | Criteo conversions (20,102) | Criteo cost per conversion (19,094) | GA4 conversions (390) | Median log width (Criteo / GA4) |
|---|---|---|---|---|
| Independent | 66.5% / 78.5% | 63.9% / 78.3% | 78.2% / 76.7% | 0.251 / 0.253 |
| Comonotone | 91.3% / 81.9% | 88.8% / 82.6% | 98.2% / 75.6% | 0.493 / 0.477 |
| Learned in-sample | 73.7% / 82.0% | 71.1% / 81.8% | 82.3% / 75.1% | 0.290 / 0.283 |
| **Learned forward (shipped)** | **76.5% / 83.7%** | 73.7% / 83.6% | **81.5% / 76.4%** | 0.310 / 0.298 |

The rerun of the shipped default reproduced the prototype's forward rows exactly. After the 1e-9 fix to the cost bounds (explained below), cost per conversion covers **76.1% / 84.0%**, the same as conversions on those totals. Conversions are unchanged at 76.5% / 83.7%. Rerunning the last day logged nothing new on either replay. The day forecasts' scorecard is unchanged from `2026-11-delay-horizons.md`, for example age 2d: 12,608 scored, 83.9% / 82.0%.

**Raw coverage of the shipped option by outcome size:**

| Replay | 0 | 1-5 | 6-25 | 26-100 | over 100 |
|---|---|---|---|---|---|
| Criteo | 89.2% (824) | 88.4% (3,636) | 75.0% (7,552) | **68.5%** (4,642) | 75.1% (3,448) |
| GA4 | 100% (2) | 100% (38) | 81.3% (139) | 83.3% (162) | 61.2% (49) |

**Criteo by period.** Forward ρ needs 14 matured days, so it starts with totals made on 21 January. Before that, every learned option uses in-sample ρ.

| Option | Raw, made 8-20 Jan (8,743) | Raw, made 21 Jan on (11,359) | Corrected, 21 Jan on |
|---|---|---|---|
| Independent | 60.8% | 70.8% | 85.0% |
| Comonotone | 90.3% | 92.0% | 78.8% |
| Learned in-sample | 66.7% | 79.2% | 88.2% |
| Learned forward | 66.7% | **84.1%** | 91.1% |

**Learned ρ over time.** On Criteo, forward ρ sits at 0.24 to 0.26 from 21 January on. That matches the 0.245 from scored history. In-sample ρ rises only from 0 to 0.15. On GA4 (6 channels), forward ρ swings from 0.00 to 0.26, and it ends at 0.26.

**Accuracy (identical for all options).**

| | Criteo conversions | Criteo cost per conversion | GA4 conversions |
|---|---|---|---|
| wAPE raw / corrected | 5.96% / 6.07% | 22.9% / 22.8% | 7.66% / 7.69% |
| wAPE seen so far | 18.6% | 31.4% | 13.7% |
| wAPE Σ own_curve / Σ pooled_curve | 6.58% / 14.2% | n/a | 7.51% / **7.33%** |
| Median relative error, engine / seen so far | 10.3% / 14.9% | 9.8% / 18.8% | 8.6% / 11.1% |
| Σ forecast / Σ actual | 0.997 | n/a (a sum of ratios) | 1.018 |

### Explaining the numbers

- **Why the days miss together.** A campaign's rate and delay curve come from its own history. When this week's rate or delay differs from that history, every recent day is off in the same direction. A day's own range covers its Poisson noise and the scatter of single days. It does not cover a shift shared across the week.
- **In-sample learning reads ρ low, about half.** The campaign's rate is fitted on the very days it is then scored on, so the rate absorbs the error those days share. The forward split removes that, and its 0.25 on Criteo matches what scored history shows. That fit is out of sample. This is the main finding behind the default.
- **Coverage is poor in the first two weeks for every option except comonotone.** The day forecasts are themselves worse early, with fewer matured days behind the rate and the curve. With less than 14 matured days the forward split is not possible, and in-sample ρ is near 0. Comonotone covers early, but it is too wide later (92%).
- **Calibration over-corrects after the switch.** From 21 January the forward range is honest raw (84.1%). But the calibration fitted on the narrow early ranges still widens them, to 91.1% corrected. This is a non-stationary raw method meeting a calibration that averages over all history. It shrinks as history grows. On GA4, calibration pulls every option to 75% to 77%.
- **Mid-sized totals under-cover on Criteo (68.5% at 26 to 100).** One ρ is fitted for all campaigns, but shared error matters most where day noise is small relative to the total. Small totals over-cover (88% to 89%), because Poisson noise dominates and the day ranges already carry it. A ρ that depends on size or campaign would fix it, at the cost of a noisier estimate.
- **GA4 over 100 (61%, 49 totals) is one or two channels.** The over-100 band holds the largest channels, and their weekly rate moves more than six channels can teach. With 49 totals it is reported, not judged.
- **GA4: summing the old seen/share forecasts beats the engine on totals (7.3% against 7.7% wAPE).** On GA4 the per-day credibility forecast is not better than the pooled curve once summed. The totals inherit the day model. This is evidence for the delay-forecast owner, not something the total can fix.
- **Cost per conversion covered 73.7% against 76.1% for conversions on the same 19,094 totals. A rounding error caused the gap, not the model.** Spend is fixed once delivered (its outcome equals its forecast to 4 decimals at the 1st and 99th percentile), so the cost range is the conversions range inverted. All 457 totals where the two disagreed ended at exactly what had been seen. That count is the range's lower bound, so the cost lands exactly on `spend / lo`, and the scorer's ratio of sums rounds just past it. The shipped code widens the cost bounds by a relative 1e-9 (see the rerun below). Cost per conversion is scored on the same outcome as conversions, so the two are not independent evidence.

## Run time

On a copy of the Criteo warehouse at 30 January: `CampaignTotal.run` 1.29 s. Of that, 0.68 s reruns the delay forecast, 0.31 s reads restatements, and 0.15 s learns ρ. Scores and calibration take 2.45 s, as before. The whole replay went from 172 s to 280 to 318 s with the shipped total (378 s with the independent comparator too). The machine was shared with other replays, and scoring grows with the extra rows.

## Limits

- Both replays restate exactly 7 days, so a total's older days are read at age 7. With a 30-day restate window, the scorer would read older days at ages 8 to 13, past the horizon. The total's outcome would then run slightly above the sum of its days' horizon counts. Calibration would absorb this as bias.
- ρ is one number per account, pooled across campaigns and sizes. That is why the 26-100 band under-covers.
- Forward ρ is noisy on few campaigns (GA4: 0.00 to 0.26 over the replay).
- The criteria and the shipped option were chosen on the same replays that are reported.
- The total uses the per-day ranges as `DelayForecast` builds them (log-normal in count + 0.5). If that construction changes, the total's spread read-back must change with it.

## Product decisions left open

- **Should ρ come from scored history?** It covered best offline (83.9% / 81.5%), and it is honest by construction. But an analysis cannot read scores. That is calibration's job in the design. Doing it means a calibration term per analysis beyond bias and widen.
- **Should the account total (all campaigns) lead instead?** It needs a cross-campaign correlation, which this study did not measure.
- **The wording of "final"** stays with the horizon decision. The total follows `DelayForecast`'s horizon, whatever it is set to.
- **Re-export cadence.** Every total needs the 7 most recent days restated on each upload, and a 7-day restate scores them cleanly (see Limits). This does not decide whether users must re-export 30 days.

## Reconciliation notes

These are deviations from `docs/design/engine-core.md` (not edited):

- **Cost per conversion is now logged as its own prediction.** The design said CPA "is shown but not logged as its own prediction in exchange for never scoring one outcome twice". The campaign total logs it, in stratum `cost_per_conversion`. Its outcome shares the conversion count with the `conversions` stratum, so the two are not independent evidence.
- **A count target over several days or cells is summed when scored.** `_ledger.scores` divided a count by the number of rows it read, a hidden `/ count(*)` from a `1.0` denominator. Single-day, single-cell targets were unaffected, which covers every earlier forecast on the replays. A campaign whose total cut has several ad rows would have been scored low.
- **A third analysis**, `campaign_total@1[horizon=H]`, sits in `ANALYSES`. Its strata are `conversions` and `cost_per_conversion`. It reads its days from `DelayForecast.run` and does not change that forecast.
- **`RunReport.totals`** returns the campaign totals, largest first, and `adperf run` prints them before the summary line. The second-round note "`adperf run` lists segment forecasts before delay forecasts" still holds for the lines after the totals.
- **`explain` headlines** name a day range ("06 Jan to 12 Jan") when the target spans several days, and have a cost-per-conversion form.
- **Replay scripts** take `--totals` (CampaignTotal options). `replay_ga4.py`'s summary table no longer crashes on rows without a `pooled_curve` baseline.
