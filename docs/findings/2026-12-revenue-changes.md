# Can the change detector watch revenue? Conjura (10 Dec 2026)

This is the third research rule of issue #72. It asks whether the engine's change detector, the shipped day-noise model, can flag moves in a brand's revenue without too many false alarms, and how often it catches a real 20% shift.

The detector counts conversions (`src/adperf/engine/_changes.py`). This replay calls its own noise functions (`_day_dispersion`, `Z_FLAG`) offline, in `scripts/revenue_changes.py`, and does not change engine code.

## Criteria, fixed before the run

Written on 10 Dec 2026, before any revenue comparison was computed.

**Data.** The Conjura series: brand daily purchases (`all_purchases`) and revenue (`net_value`, merchandise value after discount). These are the same fields `scripts/replay_conjura.py` maps to `conversions` and `conversion_value`. The values are final, so there is no delay.

**Sample.** The 40 series that `2026-11-conjura-replay.md` drew (`pick_series(..., 40, seed 0)`), so the purchase results can be compared with that run. All 143 series are reported as a check, not judged.

**Revenue as a count.** The detector's noise model is built for counts: a Poisson term plus fitted day-to-day overdispersion. Revenue is put on that scale by dividing each day's revenue by the series' average order value. That average is total revenue over total purchases in the same 91-day history the detector uses for noise, so there is no look-ahead. One unit then means "one average order's worth".

**Detector.** As shipped, per window end, with 7-day windows and ends stepping by 7 days from day 13:
- The overdispersion `phi` is fitted with `_day_dispersion` on all sampled series' daily values before the current window: the 91 days before the previous window, plus the previous window itself (98 days), as the engine does.
- The variance term is `rel = 2·phi/7`.
- `z = log((cur+½)/(prev+½)) / sqrt(2/(m+½) + rel)`, where `m` is the mean of the two windows.
- A comparison is flagged when `|z| > Z_FLAG` (the 90% level).

**Placebo, P1.** Over the 14 days of the two windows, the even days are set against the odd days. Each half holds every weekday once, and there is no real change between them, so every flag is a false alarm. Only pairs with at least 30 units in total are kept, as in `scripts/changes.py`.

**Injected shifts.** The odd-day half is multiplied by 1.2, then by 0.8. A detection is a flag in the right direction.

**Check on the copy.** On purchases, the offline P1 must land within 1 point of the engine replay's 10.2% (n 5,390). Otherwise the revenue result is not trusted.

**Rule (from issue #72).**
- **Pass:** revenue P1 is at or below 10%, on at least 1,000 placebo pairs.
- **Reported:** the detection rate of ±20% shifts overall and by size of the pair; the same for purchases; and the flag rate on real week-on-week comparisons.

## Answer

**Fail, narrowly, and for a reason that shows by size.** On the judged 40 series, the detector raises false alarms on 10.8% of revenue placebo pairs, against a 10% line (n 5,294, sampling error about ±0.8 points). The offline copy is faithful: on purchases it gives 9.7%, against the engine replay's 10.2%.

| 40 series, seed 0 | False alarms (P1) | Finds +20% | Finds −20% | Flags on real weeks |
|---|---|---|---|---|
| Purchases | 9.7% | 45.2% | 58.3% | 34.6% |
| **Revenue** | **10.8%** | 35.6% | 46.8% | 31.8% |

The overall rate hides the real problem: **revenue false alarms depend on size.**

| Pair size (average orders' worth over 14 days) | Revenue P1, 40 series | Revenue P1, all 143 | Purchases P1, all 143 |
|---|---|---|---|
| 30–100 | 18.2% (n 88) | 14.8% (n 532) | 6.6% |
| 100–300 | 15.7% (n 1,228) | 13.6% (n 4,308) | 9.2% |
| 300–1k | 12.0% (n 1,638) | 9.8% (n 6,170) | 9.6% |
| 1k and up | 7.1% (n 2,340) | 5.2% (n 7,667) | 7.8% |

Small brands get too many false alarms on revenue, and large brands too few. Across all 143 series the overall rate is 8.9%, which would pass, only because large pairs dominate. Whether the rule passes depends on the brand mix, not on the detector being right.

**Why (a hypothesis, not tested here).** The detector's noise model is a Poisson term for counts plus day-to-day overdispersion, `phi`, fitted on all series together. Revenue in "orders' worth" has extra noise that a count does not: order values vary. That noise is relatively large in a small window and negligible in a big one. The Poisson term misses it in small windows, so they over-alarm. Fitting one `phi` on all series together pushes it up to cover that noise, and then large windows, which do not need it, under-alarm. The same flaw appears in the revenue totals' ranges (`2026-12-revenue-totals.md`), where coverage swings by size.

**Detection.** Revenue finds a 20% shift less often than purchases do, because revenue is noisier:
- 36% of rises and 47% of falls on the 40 series, against 45% and 58% for purchases;
- 30% and 40% across all 143 series.

In the smallest pairs it finds about one in five shifts, barely above the false-alarm rate.

## Results

Produced by `python scripts/revenue_changes.py`. The judged run uses the default, 40 series with seed 0; the all-series check uses `--series 0`.

### 40 series, seed 0 (judged)

| Measure | P1 | Pairs | Finds +20% | Finds −20% | Real flags | Median rel |
|---|---|---|---|---|---|---|
| purchases | 9.7% | 5,294 | 45.2% | 58.3% | 34.6% | 0.0084 |
| revenue | 10.8% | 5,294 | 35.6% | 46.8% | 31.8% | 0.0137 |

- Purchases by pair size, P1 / +20% / −20%:
  - 30-100: 10.9 / 25.0 / 19.6% (n 92)
  - 100-300: 10.2 / 28.3 / 35.0% (n 1,229)
  - 300-1k: 9.8 / 41.1 / 54.5% (n 1,630)
  - ≥ 1k: 9.4 / 57.7 / 74.6% (n 2,343)
- Revenue by pair size:
  - 30-100: 18.2 / 22.7 / 21.6% (n 88)
  - 100-300: 15.7 / 27.4 / 31.5% (n 1,228)
  - 300-1k: 12.0 / 35.3 / 44.9% (n 1,638)
  - ≥ 1k: 7.1 / 40.6 / 57.1% (n 2,340)
- The copy gives 5,294 placebo pairs on purchases against the engine replay's 5,390. The likely cause, not checked: the engine fills a series' missing days with zeros, while the copy skips windows where a series has not yet started.

### All 143 series (check, not judged)

| Measure | P1 | Pairs | Finds +20% | Finds −20% | Real flags | Median rel |
|---|---|---|---|---|---|---|
| purchases | 8.7% | 18,676 | 41.4% | 54.0% | 31.4% | 0.0095 |
| revenue | 8.9% | 18,677 | 29.7% | 39.9% | 28.0% | 0.0171 |

This run mixes "All Territories" roll-ups with their own countries in one pooled `phi`, as the engine would for an account that held both.

## What this means for the product

1. **Do not switch the shipped detector to revenue as it is.** It would over-alarm on small brands and campaigns, and an account with many small campaigns would see mostly those. It would also miss most real 20% moves.
2. **The fix to try is a size-aware noise term.** Two options are worth testing:
   - Fit the day variance as `a·m + phi·m²`, with the `a` term free rather than fixed at 1. That lets order-value noise scale with the window.
   - Scale the Poisson term by `1 + CV²` of order value, where per-order values exist. GA4 and GA360 have them; Conjura does not.

   Either needs its own criteria and a run on fresh series or another dataset. This run's 40 series are now used.
3. **Revenue and its ranges share one missing piece: calibration by size in money.** Fixing it once, in the engine's noise and calibration code, would serve the totals and the detector.

## Limits

- **Brands, not campaigns.** Conjura revenue is per brand and per territory, across all channels. Campaign revenue would be smaller and noisier, which is the region where this fails worst.
- **Final values only.** Conjura has no late revenue, so this tests noise, not delay.
- **Offline copy.** The copy reproduces the engine's purchase result within half a point, but it is not the engine. A revenue detector in the engine needs its own replay.
- **One placebo.** Alternate days balance weekdays but not promotions inside the fortnight, which the conversion finding noted pushes purchase P1 up too.

## Reproduce

```
python scripts/revenue_changes.py [--series 40] [--seed 0] [--json]
python scripts/revenue_changes.py --series 0
```

Run it from `scripts/` with `PYTHONPATH=src`, on a warehouse with `staging.stg_conjura_mmm_daily` (`2026-11-conjura-replay.md`).
