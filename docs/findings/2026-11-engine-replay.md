# Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)

The engine core (`src/adperf/engine/`, design in `docs/design/engine-core.md`) was run over 31 days of Criteo Attribution data, fed in one day at a time the way a client would upload daily exports. Each day's upload restated the last 8 click days in two cuts, campaign totals and campaign by one context field (`x_cat6`), with conversions counted only once they had arrived.

Reproduce with `python scripts/replay_criteo.py` (needs `data/derived/criteo_*.parquet`, built from the Criteo source by `python scripts/derive_criteo.py`). Output: `logs/an/replay_criteo.json`.

## Answer

| Question | Answer |
|---|---|
| Are the uncertainty ranges honest? | Yes after self-correction: 78.5% to 79.5% of outcomes fell inside the 80% ranges for forecasts 0 to 5 days old, 75.4% at 6 days. |
| Does it beat simple baselines? | On volume-weighted error, yes at every age, by a wide margin early (17% against 40% for "seen so far" on the day of delivery). On the median campaign-day, "seen so far" wins from day 1 on, because most cells are tiny and get no more conversions. |
| Does self-correction help? | It fixed the ranges, not the point forecasts. Raw ranges were too wide (81% to 92% coverage), and calibration narrowed them to about 79%. Point error barely moved, because the raw forecasts had no systematic bias to remove. |
| Can it answer per segment? | It can, but on this data mostly not usefully: 85% of 130,144 segment-ranking answers were too thin to act on, and only 53 recommendations in 31 days cleared the non-overlapping-interval rule. |
| Is time travel leak-free? | Yes. Changing every upload after day 6 leaves day 6's answers and ids unchanged (tested), and deliberately breaking the as-of filter makes that test fail. Rerunning the last day logged nothing new. |

## Scorecard

Delay forecast, target = conversions by day 7 after delivery. Age = days since delivery when the forecast was made. Errors are absolute percentage errors.

| Age | Forecasts scored | Coverage raw | Coverage corrected | Median error: engine / seen so far / pooled curve | Volume-weighted error: engine / seen so far / pooled curve |
|---|---|---|---|---|---|
| 0 d | 7,412 | 81.4% | 79.1% | 31.9% / 40.0% / 44.0% | 16.8% / 40.5% / 37.6% |
| 1 d | 8,433 | 82.3% | 79.0% | 28.2% / 25.0% / 34.2% | 13.2% / 29.5% / 25.2% |
| 2 d | 9,272 | 85.5% | 78.9% | 23.3% / 14.2% / 28.4% | 10.9% / 22.3% / 18.6% |
| 3 d | 10,016 | 85.4% | 78.9% | 17.1% / 4.4% / 19.6% | 9.1% / 16.6% / 13.9% |
| 4 d | 10,687 | 86.8% | 79.5% | 11.9% / 0.0% / 12.9% | 6.9% / 11.5% / 9.8% |
| 5 d | 11,378 | 88.8% | 78.5% | 7.5% / 0.0% / 7.9% | 4.9% / 7.4% / 6.5% |
| 6 d | 12,034 | 91.5% | 75.4% | 3.6% / 0.0% / 3.8% | 3.0% / 3.6% / 3.6% |

Self-correction first acted on 6-day-old forecasts on day 8, and one day later for each younger age, reaching same-day forecasts on day 14. That timing is what a leak-free system must show: a 7-day target cannot be scored before day 7, and calibration waits for 20 scored forecasts per group.

## What limits these numbers

- **One dataset, about 24 forecast days.** Forecasts start on day 7, the first day with re-uploaded history.
- **The target is conversions by day 7, not the final count.** Criteo shows a quarter of conversions arrive after a week, so "final" needs a longer horizon or a per-platform attribution window.
- **Cells with zero conversions so far get no forecast.** The scorecard therefore never measures the case where nothing has arrived yet but late conversions will. That matters most for small advertisers.
- **Medians and volume-weighted errors disagree** because most campaign-days are tiny. Spend decisions follow volume, so the weighted error is the one a user feels; the median says tiny cells should simply show the count seen so far.
- **The context field is anonymised**, so the segment answers prove the mechanics, not an ad insight.

## What this means for the roadmap

1. **The core loop works.** Upload, as-of answers, logged forecasts, scoring and calibration run end to end on export-shaped data, with honest ranges and no leakage. The product can be built on this design.
2. **Lead with delay-corrected totals.** That is where the engine clearly beats what a user sees in their ad platform today, most on recent days and on the bigger campaigns.
3. **Per-segment answers need volume, pooling or longer windows.** On Criteo's campaign by context cells, 85% were too thin. Options: rank at coarser levels first, pool across similar campaigns, lengthen the window, and say "not enough data yet" plainly, which the engine already does.
4. **Self-correction's first job is honest uncertainty.** Here it fixed the ranges, not the points. Showing the track record ("of 212 earlier forecasts made 1 day in, 79% landed in range") is a product feature in its own right.
5. **Open product decisions:** the forecast horizon (7 days, 14, or the platform's attribution window), what to show for zero-so-far cells, and how to set `--known-at` for files that carry no export date.
6. **Engineering follow-ups:** score segment rankings as next-window forecasts, forecast zero-so-far cells, cache scores and calibration (runs reach about 17 seconds by day 30 because both are recomputed every run), rename the old source `Capability` enum, and add the cross-upload quality checks.
