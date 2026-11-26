# Delay forecast: zero-so-far days and the horizon (12 Nov 2026)

The engine's delay forecast had two gaps. It skipped campaign-days with no conversion seen yet, which is the normal case for a small advertiser. It also forecast only conversions arriving within 7 days, though a quarter of Criteo conversions arrive later. This study made the forecast cover zero-so-far days, chose between two methods by replay, and measured the forecast at horizons of 7, 14 and 30 days so the product can decide what "final" means.

Reproduce: for each horizon H in 7, 14, 30 run `python scripts/replay_criteo.py --days 30+H --restate-days H --horizons H --cuts total --cells cells-hH.parquet`, then `python scripts/delay_horizons.py --cells 7=... 14=... 30=...`. The candidate comparison used the commit before `5a10135`, where `DelayForecast` took a `method` field.

## Answer

| Question | Answer |
|---|---|
| Can the engine forecast days with nothing seen yet? | Yes. Each such day is forecast from its clicks and the campaign's conversions per click, then updated by the fact that nothing has arrived. Per campaign, the error on these days is half that of "seen so far" at horizons 7 and 14 (50% to 75% against 100%). At horizon 30 it is no better than "seen so far" on this data. |
| Which method? | **Credibility** (gamma-Poisson). It had the lowest corrected volume-weighted error at every horizon: 8.6% against 9.0% for additive at 7 days, 7.8% against 8.0% at 14, 5.1% against 5.4% at 30. It failed one pre-set check by a hair, and additive failed two (see Method choice). |
| Did days that already had conversions get worse? | No, they got better. Volume-weighted error fell at every age and horizon, for example from 17.1% to 13.5% for same-day forecasts at horizon 7 and from 20.1% to 14.9% at horizon 14. Median error fell too. |
| How much of the final count does each horizon hold? | 7 days: 74.0%. 14 days: 86.4%. 30 days: 100% (Criteo stops tracking at 30 days). |
| How soon is a forecast scored, and when does self-correction start? | First score: day 8 at a 7-day horizon, day 15 at 14, day 31 at 30. Calibration starts acting per age 1 to 7 days after that: by day 14, 28 and 45 respectively. |
| Which horizon should be the default? | **30 days as the "final" number**, with the 7-day forecast kept as the early check while the 30-day forecast has no track record. Details and the trade-off are under "What this means for the product". |

## Method

**Data and replay.** Criteo Attribution, 675 campaigns, clicks on days 0 to 30, and conversions arriving up to day 60. Every day's export restates the last H click days, so a forecast at horizon H is scored from the export H days later. Clicks stop at day 30, so the replay runs to day 30 + H, and the later exports only restate old click days with newly arrived conversions. Only the campaign-total cut was loaded. The delay forecast reads that cut alone, and leaving out the `x_cat6` cut keeps the run time down without changing any delay answer.

**Candidates.** Both forecast every recent campaign-day with clicks or a conversion. Both learn from matured days, meaning days re-uploaded at or past the horizon. Let `seen` be the count so far, `share` the campaign's share of the horizon count usually seen by this age, and `E` the day's clicks times the campaign's conversions per click.

- **Additive:** forecast = seen + clicks x the campaign's conversions per click still to come after this age. It ignores what has been seen when it estimates the rest.
- **Credibility:** the day's final count is Poisson(λ), with λ drawn from Gamma(κ, κ/E). What has been seen so far, Poisson(λ x share), updates λ. Forecast = seen + (1 − share)(κ + seen)/(κ/E + share). κ measures how far a day's rate wanders from its campaign's, fitted by moments from matured days. A day with nothing seen at a late age is forecast well below E, and a busy day above it.
- **Old method (kept as the `own_curve` baseline):** seen / share, which is zero when nothing has been seen.

Both candidates shrink each campaign's conversions per click toward the pooled rate by empirical-Bayes pseudo-clicks, worked out from how far campaign rates spread beyond binomial noise. An earlier probe used 50 pseudo-conversions instead. That pulled small, low-rate campaigns up toward the pooled 7.4%, and both methods then overshot the total on zero-so-far days by 1.4 to 1.7 times. Zero-so-far days get their own calibration stratum (`age=Nd,none_seen`).

**Pass/fail criteria, fixed before the full runs:**

- P1: on zero-so-far days, beat "seen so far", with the corrected total within 0.80 to 1.25 of actual.
- P2: on days with conversions, no worse than the old method by more than 1 point of volume-weighted error or 2 points of median error.
- P3: corrected 80% coverage within 75% to 85%.
- Winner: the lowest corrected volume-weighted error over all scored cells.

As first written, P1 required volume-weighted error below 100% on zero-so-far days. A 100%-or-worse score there is not a model failure: a single zero-so-far day mostly ends at 0. For a Poisson count with a mean of 0.3, the expected |X − 0.3| is about 0.44, more than the 0.3 that a forecast of 0 loses. A forecast of 0 therefore wins on absolute error even though it is the wrong expectation. P1 was changed, after the first probe and before the full runs, to judge on totals: the error after summing forecast and outcome per campaign within each age band ("campaign APE"), and the ratio of summed forecast to summed outcome.

**Metrics.** Median APE is |f − a| / max(a, 1), so it is an absolute error when a ≤ 1. Volume-weighted APE (wAPE) is Σ|f − a| / Σa. Coverage is the share of outcomes inside the 80% range. "Corrected" is after self-correction, and "raw" is the model alone.

## Method choice

All scored campaign-days, both candidates. In "Non-zero wAPE corr / old", old is the old method's raw forecast on the same days.

| Horizon | Method | Days scored | wAPE corrected | wAPE raw | Non-zero wAPE corr / old | Zero-so-far campaign APE / sum ratio | Coverage corr (non-zero, zero) |
|---|---|---|---|---|---|---|---|
| 7 | additive | 125,745 | 9.0% | 8.7% | 8.4% / 9.1% | 52.9% / 0.90 | 83.0%, 81.5% |
| 7 | **credibility** | 125,745 | **8.6%** | 8.5% | 7.9% / 9.1% | 54.0% / 0.79 | 81.2%, 83.2% |
| 14 | additive | 218,773 | 8.0% | 7.9% | 7.5% / 8.5% | 66.0% / 0.99 | 82.0%, 80.3% |
| 14 | **credibility** | 218,773 | **7.8%** | 7.8% | 7.3% / 8.5% | 63.7% / 0.89 | 81.6%, 83.3% |
| 30 | additive | 308,875 | 5.4% | 5.4% | 5.2% / 5.3% | 101.1% / 1.16 | 80.3%, 85.5% |
| 30 | **credibility** | 308,875 | **5.1%** | 5.1% | 4.9% / 5.3% | 98.1% / 1.10 | 82.2%, 89.7% |

Neither method passed every check:

- **Credibility** missed P1 at horizon 7. Its corrected total on zero-so-far days is 0.79 of actual, against the 0.80 bound. Its raw total is 0.87, so self-correction caused the miss, not the model.
- **Additive** missed P3 at horizon 14, with 73.6% coverage at age 0. At horizon 30 it also lost to "seen so far" on zero-so-far days (campaign APE 101%).
- **Both** missed P3 at horizon 30 for young ages, for a reason in the data (see Limits).

Credibility was chosen because it had the lowest error everywhere and the smaller failures. That rests on the volume-weighted rule. On zero-so-far totals alone, additive came closer at horizons 7 and 14.

After additive was deleted, the horizon-7 replay was rerun with the shipped `DelayForecast`. It reproduced the credibility row above exactly: 125,745 days scored, 8.6% / 8.5% wAPE, 54.0% / 0.79, and 81.2% / 83.2% coverage. It ran in 137 s alone, at most 13.5 s per day, against 459 s for the two-method run sharing the machine. Rerunning its last day logged nothing new.

## Results: credibility (shipped)

### Days with at least one conversion seen

| Horizon | Age (days) | n | Cov raw | Cov corr | Median APE corr / raw / naive / pooled / old | wAPE corr / raw / naive / pooled / old |
|---|---|---|---|---|---|---|
| 7 | 0 | 10,378 | 78.2% | 80.9% | 21.3% / 21.7% / 38.5% / 43.9% / 31.6% | 13.5% / 13.3% / 40.9% / 37.7% / 17.1% |
| 7 | 1 | 11,650 | 81.6% | 81.8% | 18.0% / 18.6% / 25.0% / 34.7% / 28.2% | 11.5% / 11.3% / 29.9% / 25.3% / 13.5% |
| 7 | 2 | 12,608 | 83.9% | 82.0% | 15.0% / 15.7% / 13.6% / 28.5% / 23.8% | 9.9% / 9.8% / 22.7% / 18.7% / 11.2% |
| 7 | 3-6 | 58,046 | 88.7% | 80.9% | 6.6% / 7.1% / 0.0% / 8.1% / 8.3% | 5.6% / 5.5% / 9.8% / 8.4% / 6.0% |
| 14 | 0 | 7,328 | 73.4% | 75.4% | 23.4% / 23.4% / 50.0% / 45.5% / 32.7% | 14.9% / 14.9% / 49.9% / 44.7% / 20.1% |
| 14 | 1 | 8,369 | 75.6% | 77.5% | 20.7% / 20.9% / 37.5% / 38.7% / 29.8% | 13.6% / 13.5% / 40.5% / 32.9% / 17.2% |
| 14 | 2 | 9,175 | 77.5% | 79.5% | 19.1% / 19.3% / 30.4% / 34.4% / 28.1% | 12.6% / 12.5% / 34.2% / 26.8% / 15.4% |
| 14 | 3-6 | 43,503 | 81.2% | 81.9% | 15.0% / 15.2% / 15.0% / 21.4% / 20.5% | 9.9% / 9.8% / 23.0% / 17.3% / 11.3% |
| 14 | 7-13 | 101,048 | 89.4% | 82.4% | 5.2% / 5.3% / 0.0% / 6.0% / 6.1% | 4.4% / 4.4% / 7.4% / 6.0% / 4.7% |
| 30 | 0 | 411 | 62.3% | 62.3% | 26.7% / 26.7% / 50.0% / 49.5% / 39.4% | 19.2% / 19.2% / 57.1% / 49.6% / 24.2% |
| 30 | 1 | 908 | 65.3% | 65.3% | 25.2% / 25.2% / 50.0% / 40.1% / 33.5% | 17.2% / 17.2% / 49.2% / 39.3% / 20.8% |
| 30 | 2 | 1,406 | 67.3% | 67.3% | 23.6% / 23.6% / 40.0% / 40.4% / 30.9% | 15.4% / 15.4% / 43.6% / 32.6% / 18.8% |
| 30 | 3-6 | 11,012 | 72.9% | 72.9% | 19.4% / 19.4% / 28.6% / 30.9% / 26.8% | 12.7% / 12.7% / 33.0% / 22.9% / 14.3% |
| 30 | 7-13 | 40,676 | 80.5% | 80.5% | 13.7% / 13.7% / 12.5% / 19.4% / 18.0% | 8.9% / 8.9% / 19.6% / 13.2% / 9.6% |
| 30 | 14-29 | 198,804 | 90.1% | 83.3% | 3.4% / 3.6% / 0.0% / 4.2% / 4.0% | 3.4% / 3.5% / 5.3% / 4.2% / 3.6% |

### Days with nothing seen yet ("seen so far" = 0)

| Horizon | Age (days) | n | Outcome sum | Cov raw | Cov corr | Sum ratio corr / raw | Campaign APE corr / raw / naive | wAPE corr / raw |
|---|---|---|---|---|---|---|---|---|
| 7 | 0 | 5,585 | 4,714 | 76.6% | 79.4% | 0.83 / 0.92 | 50.0% / 49.9% / 100% | 97.1% / 99.6% |
| 7 | 1 | 4,982 | 2,733 | 81.7% | 81.5% | 0.80 / 0.88 | 55.7% / 55.5% / 100% | 112.2% / 115.2% |
| 7 | 2 | 4,694 | 1,784 | 86.0% | 82.6% | 0.78 / 0.85 | 63.5% / 63.5% / 100% | 123.8% / 126.9% |
| 7 | 3-6 | 17,802 | 2,814 | 92.6% | 85.0% | 0.73 / 0.77 | 74.5% / 74.6% / 100% | 141.3% / 143.6% |
| 14 | 0 | 3,962 | 4,802 | 71.7% | 73.3% | 0.96 / 0.98 | 59.6% / 59.7% / 100% | 91.5% / 91.9% |
| 14 | 1 | 3,587 | 3,079 | 76.1% | 77.5% | 0.91 / 0.93 | 63.2% / 63.3% / 100% | 102.1% / 102.6% |
| 14 | 2 | 3,447 | 2,268 | 79.1% | 80.1% | 0.89 / 0.92 | 69.9% / 70.3% / 100% | 111.1% / 112.2% |
| 14 | 3-6 | 13,657 | 5,357 | 84.6% | 83.1% | 0.85 / 0.89 | 71.9% / 72.5% / 100% | 123.9% / 125.9% |
| 14 | 7-13 | 24,697 | 2,703 | 94.1% | 86.3% | 0.81 / 0.85 | 92.2% / 93.0% / 100% | 153.9% / 156.1% |
| 30 | 0 | 245 | 381 | 64.9% | 64.9% | 1.08 / 1.08 | 96.3% / 96.3% / 100% | 96.3% / 96.3% |
| 30 | 1 | 404 | 403 | 69.6% | 69.6% | 1.18 / 1.18 | 102.4% / 102.4% / 100% | 108.0% / 108.0% |
| 30 | 2 | 565 | 496 | 71.7% | 71.7% | 1.07 / 1.07 | 99.9% / 99.9% / 100% | 111.6% / 111.6% |
| 30 | 3-6 | 3,516 | 2,045 | 79.6% | 79.6% | 1.09 / 1.09 | 103.6% / 103.6% / 100% | 126.6% / 126.6% |
| 30 | 7-13 | 10,382 | 2,873 | 86.8% | 86.8% | 1.19 / 1.19 | 115.4% / 115.4% / 100% | 159.0% / 159.0% |
| 30 | 14-29 | 40,546 | 2,876 | 95.6% | 91.9% | 1.01 / 1.02 | 113.7% / 114.3% / 100% | 173.3% / 174.6% |

### Explaining the numbers

- **Days with conversions improve most when young.** At age 0, the old method divides a small early count by a small share, which magnifies noise. Credibility leans on clicks times rate until the count says otherwise. Near the horizon the methods converge, because little remains to forecast (3.4% against 3.6% at horizon 30, ages 14 to 29).
- **Zero-so-far totals run low at horizons 7 and 14 (0.73 to 0.96), and lower at older ages.** A day still at zero by day 3 is a selected day. Its campaign often converts late, and the share curve learned from all days says little is still to come. Additive, which ignores the zero, came closer on these totals (0.80 to 1.09). This is the one place it was better.
- **Self-correction lowers totals.** Calibration fits a bias on the log scale. On skewed, small counts that bias sits below 1, so corrected totals fall below raw ones (for example 0.83 against 0.92 at horizon 7, age 0), and corrected wAPE is 0.1 to 0.3 points above raw at horizons 7 and 14. This was already true before this change. Self-correction keeps the ranges honest but costs a little volume accuracy.
- **Horizon 30 coverage at young ages (62% to 80%) is a data limit, not a horizon property.** Clicks stop at day 30, and a 30-day forecast needs a day re-uploaded at age 30 to learn from. When forecasting starts on day 30, exactly one click day has matured. The spread used for ranges falls back to a fixed 0.15, and calibration needs 20 scored forecasts per age. For ages 0 to 13 those were scored only in the last days of the replay, so corrected equals raw there. A real account with months of history would not have this gap at horizon 30. This replay cannot show what coverage it would reach.
- **Zero-so-far forecasts at horizon 30 do not beat "seen so far" per campaign.** Within an age band each campaign has only a few zero days (the 30-day click window again), so the campaign sums are still close to single days. The pooled total is right (1.01 to 1.19).

## Run time and storage

| Horizon | Replay days | Restate window | Total run time | Warehouse |
|---|---|---|---|---|
| 7 | 0-37 | 7 | 459 s | 213 MB |
| 14 | 0-44 | 14 | 718 s | 239 MB |
| 30 | 0-60 | 30 | 1,304 s | 359 MB |

Each candidate run carried two forecasts per campaign-day, one per method. The three runs shared the machine with each other and with other jobs.

- **Fixed.** `append_estimates` used `INSERT OR IGNORE`, and DuckDB checks conflicts row by row on that path. On a copy of a day-22 warehouse it took 11.9 s to append 9,322 estimates to a 140k-row ledger. An anti-join insert of the same rows took 0.16 s. It keeps first-write-wins per `estimate_key` and dedupes within the batch. It was 7.4 s of a 12.9 s run, measured with cProfile.
- **Not fixed.** `scores()` plus `calibrate()` rebuild every scored forecast from all history on every run: 2.1 s plus 0.6 s at 112k scores on day 22, reaching about 55 s per replay day by day 51 of the horizon-30 run. It grows with the ledger. Caching resolved scores would fix it, but a backdated upload can change a resolved score, so the cache needs an invalidation rule. That design is left open.

## Limits

- One dataset with 31 click days. Horizon 30 has far fewer young-age forecasts (411 scored at age 0) than horizons 7 and 14. At horizon 30 the self-correction track record covers less than a month.
- Exposure is clicks. Criteo conversions are click-attributed, so clicks are the right exposure here. A platform that counts view-through conversions may need impressions or spend. A day with no clicks and nothing seen is not forecast. A day with conversions but no click column falls back to the old seen/share forecast.
- The method was chosen on the same replay that is reported. The margins between methods are small (0.2 to 0.4 points), so another dataset could reverse them.
- The age-6 zero-so-far stratum holds about 0.05 conversions per day. Totals there swing on a handful of conversions.

## What this means for the product

1. **Show a forecast on quiet days.** A small advertiser's typical day reads "0 so far". The engine can now say, for example, "about 2 expected (range 0 to 5)", and get the total over their campaigns roughly right. Per day it will often miss, because the honest answer to "will this day convert?" is a probability. Show such forecasts as ranges and as totals over days, not as single-day points.
2. **Make 30 days the "final" number, and use 7 days as the early check.** A 7-day target holds 74% of the final conversions and a 14-day target 86%. Only 30 days, the Criteo attribution window, is final. The rule fixed before the runs picks the shortest horizon holding at least 90% of final whose ranges are honest. Neither 7 nor 14 holds 90%, so the rule gives 30. The cost is time. A 30-day forecast needs the account's dates re-uploaded 30 days on before it can run at all, so a new user waits a month. Its first score comes on day 31, and self-correction reaches every age only by about day 45. A 7-day forecast runs and is scored from day 8 and is fully self-corrected by day 14. Running both is supported: they are separate analyses with separate track records. The first month shows "by day 7", and "final (30 days)" takes over once it has history.
3. **Exports must restate the horizon.** Scoring a 30-day forecast needs an upload that re-includes dates 30 days back. Tell users to export "last 30 days" every time, not "yesterday". This also roughly quadruples the rows stored per upload, compared with an 8-day window.
4. **Follow-ups:** cache scores and calibration (see Run time), and make calibration's bias preserve totals (a ratio of sums rather than a mean of logs) so self-correction stops pulling zero-so-far totals down. Also try a zero-aware share curve, which addresses the late-zero selection effect.

## Reconciliation notes

These are deviations from `docs/design/engine-core.md` (not edited):

- **"The delay forecast skips cells with nothing seen" no longer holds.** Every recent campaign-day with clicks or a conversion is forecast. Zero-so-far days are scored under their own stratum, `age=Nd,none_seen`, so they calibrate apart from other days.
- **The forecast is no longer seen / share.** It is a gamma-Poisson update of clicks times the campaign's rate (see Method). The analysis key moved to `delay_forecast@2[horizon=H]`, so version-1 track records stay separate.
- **Baselines** add `own_curve` (the old seen/share forecast) next to `naive` and `pooled_curve`.
- **`ScorecardRow`** adds `actual_sum` and `forecast_sum`, so totals can be checked where most outcomes are zero.
- **First write wins is enforced by an anti-join insert, not `INSERT OR IGNORE`.** The `UNIQUE` constraint on `estimate_key` is unchanged, and so is the behaviour.
- **The Criteo replay's restate window is a parameter** (`--restate-days`), no longer fixed at 8 days. A horizon H needs a window of at least H, and the script refuses anything shorter.
- **Explanation templates:** a new `delay.rate` step, and a `delay.cost` sentence for days with no conversion yet.

## Method note (27 Nov 2026)

`--cells` joins each forecast to the cell as uploaded on its resolution day. That row exists only because every upload restates at least the horizon (`--restate-days >= H`).
