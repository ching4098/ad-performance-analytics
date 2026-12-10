# A size-aware noise term for revenue change detection: Conjura holdout (10 Dec 2026)

`2026-12-revenue-changes.md` found that the shipped day-noise detector, applied to revenue, gives false alarms that depend on size: 18% on the smallest pairs, 7% on the largest. The likely cause is order-value noise. It scales with the window, like a count's, but is larger than one, and the model fixes the count part at exactly Poisson. This round tests two noise terms that let it scale.

## Criteria, fixed before the run

Written on 10 Dec 2026, before either candidate was run.

**Data.** The 103 Conjura series **not** in the 40 that were judged before (seed 0). Their overall baseline numbers were seen in the earlier all-series check. Their results under either candidate have not been. Revenue is in "average orders' worth", as before. Windows, steps, the alternate-day placebo, the 30-unit floor and the ±20% injections are unchanged.

**One dataset only.** GA360 gives 121 placebo pairs at channel or channel × device level, and GA4 fewer, so neither can judge. **This round picks a candidate. It cannot ship one.** Shipping needs a second dataset.

**Models.** The variance of the window log ratio is `2a/(m+½) + 2φ/7`.
- **`base`** (shipped): `a = 1`. `φ` is fitted on all series together with `_day_dispersion`.
- **`two_term`:** `a` and `φ` are both fitted on all series together. The fit splits the history windows at their median daily mean and matches the engine's scaled median of within-window variance in each half. It solves `a` on the lower half and `φ` on the upper, alternating until stable. `a` is not below 0.
- **`per_series`:** `a = 1`. Each series has its own `φ`, fitted on its own history with `_day_dispersion` and shrunk to the pooled `φ` by `w = windows / (windows + 13)`. That is weight one half with a full 91 days.

**Rule.**
- **Revenue:** overall placebo false alarms at or below 10%, **and** every size band with at least 200 pairs between 6% and 12%.
- **Guard:** purchase false alarms at or below 10% overall on the same series, so the fix does not break counts.
- **Choice:** if both pass, the one with the higher mean detection of ±20% revenue shifts is chosen.
- `base` is reported for reference. It is expected to fail by band.

## Results

Command: `cd scripts && PYTHONPATH=../src python revenue_noise.py`. 103 holdout series, about 13,380 placebo pairs per measure. P1 is the share of alternate-day placebo pairs flagged. "Finds" is detection of an injected shift.

| Model | Measure | P1 | Finds +20% | Finds −20% | Median a | Median φ |
|---|---|---|---|---|---|---|
| base | purchases | 8.7% | 40.7% | 53.4% | 1.00 | 0.0344 |
| base | revenue | 8.8% | 28.2% | 38.2% | 1.00 | 0.0646 |
| two_term | purchases | 8.8% | 42.1% | 53.8% | 1.17 | 0.0291 |
| two_term | revenue | 8.7% | 33.6% | 42.2% | 1.93 | 0.0386 |
| per_series | purchases | 7.5% | 40.1% | 51.6% | 1.00 | 0.0360 |
| per_series | revenue | 7.4% | 29.9% | 39.7% | 1.00 | 0.0670 |

Revenue P1 by size band (pairs):

| Model | 30–100 (452) | 100–300 (3,077) | 300–1k (4,546) | ≥ 1k (5,305) | Verdict |
|---|---|---|---|---|---|
| base | 13.9% | 13.0% | 9.5% | 5.3% | fails (bands) |
| two_term | 6.4% | 9.0% | 9.6% | 7.9% | **passes** |
| per_series | 10.4% | 9.6% | 7.7% | 5.7% | fails (≥ 1k below 6%) |

**By the fixed rule, `two_term` is chosen.** It is the only model whose revenue false alarms stay inside 6–12% in every band, and it raises detection of ±20% revenue shifts from 28%/38% to 34%/42%. The fitted `a` for revenue is 1.93, so order-value noise roughly doubles the count variance. That is consistent with a `1 + CV²` term, but order-value CV was not measured here. Purchases fit `a` = 1.17, close to Poisson as expected.

### Post-hoc check on the 40 series judged before (not part of the rule)

Run after the verdict above, on the series the earlier finding judged:

| Model | Revenue P1 | Purchase P1 | Revenue P1 by band (30–100 / 100–300 / 300–1k / ≥ 1k) |
|---|---|---|---|
| base | 10.8% | 9.7% | 18.2% / 15.7% / 12.0% / 7.1% |
| two_term | 10.2% | 10.0% (just above 10%) | 9.1% / 9.4% / 11.1% / 10.0% |
| per_series | 8.6% | 8.6% | 10.2% / 12.3% / 8.1% / 7.0% |

On these series, `two_term` flattens the size gradient again: every band is within 6–12%. But its overall rate is 10.2% for revenue and just over 10% for purchases, so it would fail the overall and guard parts of the rule. This set's pooled `φ` is lower (0.027 vs 0.039 for revenue), and revenue false alarms sit 1.2 to 2.0 points higher than on the holdout (`base` 2.0, `two_term` 1.5, `per_series` 1.2).

## What this means

- **The size problem is the variance shape, not the level.** A free count coefficient fixes the band gradient on both sets. A per-series `φ` does not fix it. A likely reason, not tested here, is that the gradient is within series, not between them.
- **The overall level still varies by 1.2 to 2.0 points between series sets.** The shipped model varies the most (8.8% vs 10.8% for `base`). A size-aware term alone will not keep every set under 10%.
- **Not ready to ship.** This is one dataset, and the post-hoc set misses the overall line. Before an engine change: test `two_term` on a second revenue dataset, and decide whether the 10% line should hold per set or pooled. Raising `Z_FLAG` slightly for revenue alone would also be an option to test.
- The engine is unchanged. `scripts/revenue_noise.py` reuses `_day_dispersion`, `_fit_excess` and `_chi2_median` from `_changes.py`.
