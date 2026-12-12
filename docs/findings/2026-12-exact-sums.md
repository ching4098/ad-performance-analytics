# Float sums are exact and order-free (13 Dec 2026)

DuckDB adds the rows of a group in a different order on each run, so a `sum` over DOUBLE differs in its last bits between runs. At ad level, totals' spend differed by up to 2e-15 relative on main. Sorting each group before summing fixed it but cost 25% on a cold 12-answer run.

## Answer

`engine/_exact.py` has one function, `exact_sum(expr)`. It multiplies the value by 2^70 (a power of two, so exact), casts to HUGEINT, sums the integers (integer addition does not depend on order), casts back to DOUBLE and divides by 2^70. Every aggregate in `engine/_ledger.py` goes through it: the ten measures in `_sum_measures`, clicks and conversions in `cut_stats`, and the numerator and denominator in `_fill_memo`. `tests/test_exact_sums.py` fails if any string in `src/adperf/engine` (`*.py` and `*.sql`, any depth) holds a raw `sum(`, `avg(` or similar outside `_exact.py`.

## The scale

Measured on a copy of the mem21 ledger (1,028,506 delivery rows, no currency recorded):

| Measure | Values | Max per row | Column total | Lowest set bit |
|---|---|---|---|---|
| impressions | whole numbers | 28,646 | 235,873,204 | 2^0 |
| clicks | whole numbers | 10,416 | 84,973,314 | 2^0 |
| conversions | whole numbers | 885 | 3,849,730 | 2^0 |
| spend | full-precision doubles, min 1e-5 | 8.72 | 68,782.55 | 2^-69 |
| conversion_value, video_* | all null | | | |

The values `_fill_memo` sums are the numerator and denominator of the five metrics: conversions, clicks, impressions and spend, so the same four columns.

A scale of 2^70 represents every value above exactly: the smallest spend, 1e-5, has its lowest set bit at 2^-69. Scale 2^80 would also be exact but leaves room for a group total of only 1.4e14. Scale 2^70 leaves 1.4e17, and the real column totals are at most 2.4e8. A value finer than 2^-70 (about 8.5e-22) is rounded to the nearest 2^-70, which moves a group total by at most 4e-22 per row; the result is still deterministic, because each value rounds on its own. On this ledger the whole-column spend sum with 2^64, 2^70 and 2^80 equals `math.fsum` exactly; 2^48 is off by 1.5e-11 and 2^40 by 1.3e-9.

## Failure mode

A value that is NaN, infinite or beyond about 1.4e17 per row makes the cast fail with DuckDB's "out of range" conversion error. A group whose total passes about 1.4e17 fails with "Overflow in HUGEINT addition". Neither returns a number. `tests/test_exact_sums.py` covers NaN, both infinities, one huge value, and an overflowing total.

## Cost

Cold 12-answer sequence on a scratch copy of the mem21 ledger, three interleaved runs each:

| | Run 1 | Run 2 | Run 3 | Mean |
|---|---|---|---|---|
| main | 68.8 s | 68.4 s | 67.8 s | 68.3 s |
| exact sums | 69.1 s | 71.0 s | 69.4 s | 69.8 s |

That is +2%, against +25% for the sorted version. The 12-answer hash is `ccbfac30b4ae9bdb` on all three runs of this branch. Main gives `4c0dae1ab9471dca` on its three runs, but only because the row order happened to repeat; the sums differ from this branch in the last bits, since this branch sums exactly and rounds once, and main rounds after every addition.

The single rounding is DuckDB's HUGEINT to DOUBLE cast, and that cast is not always correctly rounded: in review it was 1 ulp off `math.fsum` for 295 of 10006 small negative group totals and 5 of 9994 positive ones (for example `exact_sum` of -1e-5 gives -9.999999999999999e-06). The cast is a pure function of the integer sum, so the answer is still the same whatever the row order. This change promises that, and a result within an ulp of the true sum; it does not promise the correctly rounded sum.
