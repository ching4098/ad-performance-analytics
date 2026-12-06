# Calibration bias on all-zero strata (6 Dec 2026)

## Answer

`_total_ratio` floored both sums at 1e-9. A stratum whose outcomes were all zero got a bias from the floor, not a fit. The ratio is now `(sum of outcomes + 1) / (sum of raw points + 1)`, one conversion of prior on each side, `PSEUDO_TOTAL = 1.0`. The shrink weight `n / (n + 30)` is unchanged. Four versions are bumped, because the same inputs can now give different output: `delay_forecast` to 5, `campaign_total` to 4, `change` to 6 and `segment_ranking` to 6. `segment_ranking` is included because its cost-per-conversion ranking fits its bias through the same function; no replay exercises that path, so it has no measured effect here. Nothing-seen strata move a lot. Seen strata, campaign totals and change detection move by tiny biases and a handful of whole-number range flips (counts under Real replays).

## The defect

In the GA360 replay after the totals fix, strata with `none_seen` in the name and at least 20 scored forecasts had these biases (`engine.estimates.cal_bias`, delay forecasts):

| | strata | estimates | bias min | bias max | bias below 0.01 |
|---|---|---|---|---|---|
| Before (`delay_forecast@4`) | 37 | 35,382 | 1.75e-9 | 4.58 | 3,408 in 26 strata |
| After (`delay_forecast@5`) | 37 | 35,382 | 0.174 | 3.00 | 0 |

The 26 strata are 651 estimates at the 7-day horizon and 2,757 at the 30-day horizon. The test in `tests/test_calibration.py` builds a stratum where nothing ever converted and asserts its bias lies between 0.1 and 1.0. It fails on main and passes here.

The change does not remove every extreme bias. Stratum `age=29d,none_seen` still sits near the top of the range: 58 estimates are above 2.9 (maximum 3.005), where 410 were above 2.9 before (maximum 4.58). Nothing-seen estimates with a bias above 2 go from 840 to 359.

## Choosing the pseudo-count

Offline, on the logged scores of both replays (the prior worker's simulation harness, re-run with this change as the candidate), k in {0.5, 1, 2} against the 1e-9 floor. At the printed precision only the nothing-seen strata move; the real replays below show what else moves at full precision.

| GA360 nothing-seen | 7-day sum ratio | 30-day sum ratio | 7-day weighted error | 30-day weighted error |
|---|---|---|---|---|
| floor (main) | 0.937 | 1.017 | 169.5% | 172.1% |
| k = 0.5 | 0.976 | 1.058 | 173.3% | 175.2% |
| k = 1 | 1.000 | 1.081 | 175.4% | 177.0% |
| k = 2 | 1.035 | 1.117 | 178.5% | 179.8% |
| raw forecast | | | 214.9% | 229.3% |

k = 1 is one unit of the quantity being summed. For conversion and click counts that is one conversion or click. It makes the 7-day sum ratio exactly 1.000 and keeps the 30-day over-forecast at 8%. The floored fit looks better on error (172% against 177%) because it forecasts nearly zero for rows whose outcome is zero. That is not a better forecast of the strata that later convert.

## Real replays

The numbers below are from full replays with this change. The simulation reproduced them to the printed digit.

GA360 nothing-seen, corrected against the post-totals-fix run (before):

| | before | after |
|---|---|---|
| 7-day coverage | 99.7% | 99.7% |
| 30-day coverage | 99.5% | 99.5% |
| 7-day sum ratio | 0.937 | 1.000 |
| 30-day sum ratio | 1.017 | 1.081 |
| 7-day weighted error | 169.5% | 175.4% |
| 30-day weighted error | 172.1% | 177.0% |

Corrected beats the raw forecast on both (raw 214.9% and 229.3%). It loses to the "seen so far" baseline, which scores 100% there because the actual is mostly zero.

Seen strata, campaign totals and change detection move only slightly. The before and after ledgers were joined on full estimate identity (same platform, entity, dates and as-of day). Counts of estimates whose bias changed, and of estimates whose whole-number range bounds (`lo`, `hi`) flipped:

| | estimates | bias changed | range flips | largest relative bias change |
|---|---|---|---|---|
| GA360 `campaign_total`, conversions | 2,527 | 2,418 | 0 | 2.8e-5 |
| GA360 `delay_forecast` 7-day, seen | 9,367 | 9,130 | 1 | 2.4e-4 |
| GA360 `delay_forecast` 30-day, seen | 38,638 | 36,315 | 17 | 1.1e-3 |
| GA360 `change`, window 7, noise day | 2,527 | 2,344 | 2 | 1.9e-4 |
| GA360 `change`, window 7, noise week | 2,527 | 2,354 | 6 | 3.3e-4 |
| Criteo `campaign_total`, conversions | 16,121 | 6,049 | 69 | 2.1e-7 |
| Criteo `campaign_total`, cost per conversion | 15,545 | 6,445 | not counted | 2.8e-3 |
| Criteo `delay_forecast` 7-day, seen | 82,283 | 65,696 | 1 | 2.3e-6 |

The largest point shift is 0.0025 conversions in a GA360 total, 0.0225 in a GA360 change forecast and 0.0017 in a Criteo cost-per-conversion total. Rate metrics (click rate, conversion rate) keep a bias of 1 and do not move.

Campaign totals, two figures from two sources. 6.13 against raw 6.14 is the weighted error of the 2,436 conversions-stratum totals. It comes from the offline simulation over the scores pickle and from `_ledger.scores` on the replay ledgers; both give 6.129 against 6.143 and a sum ratio of 0.988, before and after. 6.08 against 6.09 comes from running `ev.py` over the same scores pickle without a stratum filter: it also scores 42 `conversions,short_history` totals, so n is 2,478 and the error is a little lower. The two do not disagree. 6.13 against 6.14 is the conversions stratum; 6.08 against 6.09 is all campaign totals in that pickle.

Criteo (7-day): nothing-seen weighted error 122.1% before, 122.0% after, against 117.7% for the raw forecast. Sum ratio 0.936 before, 0.935 after. The nothing-seen bias range moves from 0.888 to 1.547 before to 0.889 to 1.534 after, and 147 of 29,623 nothing-seen estimates change bias by more than 1% (largest 3.6%), with 5 range flips.

## Where corrected is worse than raw

On Criteo, corrected is worse than raw in nothing-seen strata (122.0% against 117.7%). This change does not cause it: it was 122.1% before. The 1e-9 floor was never reached in Criteo, so the new fit moves that dataset only slightly (see above).

## What is not claimed

The 30-day nothing-seen forecast now over-forecasts by 8% in total on GA360 where it over-forecast by 1.7% before. That swap is the price of a fit that cannot go to zero. A smaller pseudo-count lowers it and brings back strata with biases near zero.

## The pseudo-count is not scale-free for cost per conversion

`_total_ratio` is also used for cost per conversion, where the quantity summed is money, not a count. Adding 1 to both sums is then a prior of one currency unit, and it matters when the cost per conversion is small. `scale.py` fits 50 scores with a weight of 50/80 and a true ratio of 1.5 (ideal bias 1.2884):

| Cost per conversion | Bias | Error against ideal |
|---|---|---|
| 0.02 | 1.1497 | -10.8% |
| 2 | 1.2858 | -0.2% |
| 20 | 1.2882 | under 0.02% |

With a true ratio of 0.7 and a cost per conversion of 3, the bias is 0.8016 against an ideal 0.8002; at 30 and above it equals the ideal to four digits. Below a cost per conversion of about 3 the ratio is over-smoothed toward 1. At real cost per conversion levels the effect is negligible: the largest Criteo cost-per-conversion bias change is 0.28%. The "one conversion of prior" reasoning holds for counts only.

## Reproduce

The synthetic fixture test in `tests/test_calibration.py` shows the bias collapse on main. Replays: `scripts/replay_criteo.py` and `scripts/replay_ga360.py`, then `scripts/changes.py ga360`, with the offline simulation over `_ledger.scores`.
