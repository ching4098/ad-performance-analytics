# What widened GA4 ranges since November? (11 Dec 2026)

The GA4 rerun (PR #101, "Engine drift, stated once" in `2026-11-ga4-replay.md`) found that today's engine gives wider GA4 ranges than the November engine, with the loader held fixed. On the old loader, the shipped campaign-total range's raw 80% coverage went from 81.5% (November, `2026-11-campaign-totals.md`) to 89.5% (main), which takes it outside its 75% to 85% rule. This note finds the commit or commits that moved it, says whether each move was intended, and checks whether Criteo moved too.

## Method and criteria (written before any run)

**Measure.** Campaign-total raw 80% coverage on GA4: the `campaign_total` row of `scripts/replay_ga4.py` at its defaults (91 days, horizon 7, learned totals), the figure the November finding judged. Each run also records the delay-forecast corrected coverage at age 0, for context only.

**Loader held fixed.** Every run uses the old loader, the one the November figure came from: commits before `ce35829` (#98) run their own `scripts/replay_ga4.py` unchanged. Commits from `ce35829` on get one patch: the purchase dedup key goes back to `coalesce(transaction_id, user_pseudo_id || '@' || event_ts)`, so `(not set)` purchases collapse as they did in November. This is reviewer B's patch from the PR #101 review.

**Engine at each step.** Each step is a detached worktree of one commit outside the repo, run with its own `src/` first on `PYTHONPATH` and its own scripts, against the main checkout's `data/warehouse.duckdb`. The Python environment is today's (`.venv`), so dependency versions are held at today's, not each commit's.

**Endpoints first.** The bisect is valid only if both endpoints reproduce: `98c71ca` (the commit that shipped learned-forward totals and reported 81.5%) must give 81.5% within 0.5 points, and main (`d0e6240`) with the patch must give 89.5% within 0.5 points. If an endpoint does not reproduce, that is reported, and the bisect uses the reproduced values.

**Bisect.** Binary search over main's first-parent history from `98c71ca` to `d0e6240`, then into a merged branch when a merge commit carries the step. One replay at a time, nothing in parallel, and stop if free memory falls under 1.5 GB.

**What counts as a cause.** A commit causes drift if campaign-total raw coverage changes by 1.0 point or more across it (parent to commit). Smaller steps are listed but not called causes. If the causes found sum to less than 80% of the full 8-point move, the bisect is incomplete and says so.

**Intended or regression.** A step is intended if the commit message, its PR, or the finding or design doc it cites says ranges get wider (or coverage goes up) as a direct effect of the change, or the widening is the stated aim. It is a regression if the widening is not stated and not a direct consequence of the stated change, or it contradicts the stated aim (for example, a perf or refactor commit that changes numbers).

**Criteo.** Run the campaign-totals Criteo replay once on main and once on `98c71ca`, with the command from `2026-11-campaign-totals.md`: `python scripts/replay_criteo.py --days 37 --restate-days 7 --horizons 7 --cuts total --totals learned,independent`. `98c71ca` must reproduce 76.5% raw (learned) within 0.5 points. The drift shows on Criteo if learned raw coverage differs between the two by 2.0 points or more; the shipped range passes on Criteo if main is inside 75% to 85%.

## Answer

**One commit moved it all: `8b7f2c7` "fix(calibration): count ranges read as whole counts", merged into main by PR #7 (engine-fixes) at `fb37b33`.** Across that merge, GA4 campaign-total raw coverage goes from 81.5% to 89.5%, the full 8.0 points. No other measured step moves it. The spans either side (`98c71ca` to `87aa04e`, and `d2a21b3` to main) have endpoints that agree, which shows a net change of zero over each span. The commits inside were not each measured, so offsetting moves inside a span would not show. One of them is `827b494` ("Calibrate ranges by cell size and on the event count; split short-history totals", 24 Nov), which rewrote `_calibration.py`.

**`8b7f2c7` is intended.** Since `8b7f2c7` a count forecast logs its raw range with the lower end rounded down and the upper end rounded up, `correct()` returns a whole-number range, and `calibrate()` is refitted against the edge of each whole-number cell. So the commit changes the ranges the engine serves, raw and corrected, not only how they are scored. Corrected coverage moves at the same step: GA4 campaign totals from 75.4% to 79.5%, delay forecasts at age 0 from 80.4% to 77.6%. Only the point forecast and the continuous raw range are unchanged: raw median error is 8.6% for campaign totals and 25.1% at age 0 at every commit in the table. Snapping the served ranges is the commit's stated aim. The 81.5% judged in November was the continuous range. `2026-12-whole-number-ranges.md` already reports that the same ranges read as whole counts covered 89.5% ("GA4 campaign totals, 390: before raw 89.5%, after raw 89.5%"), and the commit message says "ranges one step wider, raw coverage in three strata". What was missed is carrying the consequence back to `2026-11-campaign-totals.md`. Read as whole numbers, which is how a person reads a count range, the shipped range was probably already at 89.5% on GA4 in November, and so outside its 75% to 85% rule there. That is inferred, not measured. The 89.5% whole-count reading came from a December engine near `87aa04e`, not from `98c71ca`, and `98c71ca`'s logged ranges were not re-read as whole counts. The inference rests on raw coverage and raw median error being the same at `98c71ca` and `87aa04e` in the table below. The rule was judged on a fractional range nobody sees. Only the overall 75% to 85% part of the November rule is re-judged here. Its other part, 70% to 90% in each size band with at least 100 totals, is not, because the engine's size bands (under 1, 1 to 5, 5 to 25, 25 to 100, 100 to 1,000, over 1,000) do not match the November bands (0, 1 to 5, 6 to 25, 26 to 100, over 100).

**Criteo moved by the same 8 points** (learned-forward raw 76.5% to 84.5%), still inside its band, but at 89.7% for totals with a full matured history. **The Criteo cause is unknown.** It was not bisected, and the evidence does not point to `8b7f2c7` alone (see "Criteo").

**`8b7f2c7` is not a regression, so no revert.** The whole-number rule is right: a count range "7.3 to 12.6" is read as 8 to 12 or 7 to 13, and an outcome equal to the count already seen must not miss. The fix, if one is wanted, is to the campaign-total range itself on small totals (see "What a fix would be"). This verdict covers `8b7f2c7` only. Two later moves in the table were neither bisected nor judged, and stay open as possible regressions: delay age-0 corrected coverage falling from 77.6% (`d2a21b3`) to 70.3% (main), 9.7 points below nominal 80%; and the 1-to-5 delay band, corrected, falling from 96.2% to 92.1%.

## Bisect

GA4, `scripts/replay_ga4.py` defaults, old loader at every step. Campaign total: 390 scored totals. Delay bands are corrected and raw coverage of the 7-day delay forecast by expected size (`scorecard_by_size`, all ages pooled; `98c71ca`'s script does not write that table).

| Step | Commit | Campaign total raw | Campaign total corrected | Delay, size under 1 (n 472), raw / corrected | Delay, size 1 to 5 (n 1,070), raw / corrected | Delay age 0 (n 317), raw / corrected |
|---|---|---|---|---|---|---|
| November (shipped totals) | `98c71ca` | **81.5%** | 76.4% | n/a | n/a | 88.6% / 82.0% |
| Before PR #7 | `87aa04e` | 81.5% | 75.4% | 96.8% / 86.4% | 94.5% / 75.7% | 88.6% / 80.4% |
| PR #7, final-numbers merged | `d8d4d9a` | 81.5% | 75.4% | 96.8% / 86.4% | 94.5% / 75.7% | 88.6% / 80.4% |
| PR #7, whole counts merged | `fb37b33` | **89.5%** | 79.5% | 99.6% / 98.9% | 97.9% / 96.2% | 93.7% / 77.6% |
| PR #7 merged into main | `23d709b` | 89.5% | 79.5% | 99.6% / 98.9% | 97.9% / 96.2% | 93.7% / 77.6% |
| PR #26 (replay-caps) | `d2a21b3` | 89.5% | 79.5% | 99.6% / 98.9% | 97.9% / 96.2% | 93.7% / 77.6% |
| main | `d0e6240` | **89.5%** | 79.0% | 99.6% / 98.9% | 97.9% / 92.1% | 93.7% / 70.3% |

- Both endpoints reproduce exactly: 81.5% at `98c71ca`, 89.5% at main with the old loader (the PR #101 figure).
- `d8d4d9a` and `fb37b33` differ only by `8b7f2c7` (its parent `04cbca7` adds a test and no engine code), so the step is that commit.
- The delay-band widening quoted in PR #101 (under 1: 82.4% to 98.6%; 1 to 5: 74.7% to 92.3%, from the study's own script) has the same source. In this table the under-1 band goes 86.4% to 98.9% and the 1-to-5 band 75.7% to 96.2% at `fb37b33`. Between `d2a21b3` and main, the 1-to-5 band falls back to 92.1% corrected, and age-0 corrected falls from 77.6% to 70.3%. The calibration PRs in that span (#27, #30, #64) are candidates, but the steps were not bisected, so which commit moved these numbers, and whether the move is intended, is open.
- Why whole numbers widen GA4 so much: GA4 total ranges are narrow (median corrected width 9 conversions, `2026-12-whole-number-ranges.md`), so rounding each end outward adds up to two conversions to a range about 9 wide. Delay forecasts under 5 conversions are mostly one or two whole numbers wide after rounding and cannot be narrower; that finding measured 97.4% coverage for GA4 delay ranges one conversion wide.

## Criteo

**The drift shows on Criteo too: learned-forward raw coverage 76.5% (November) to 84.5% (main), 8.0 points, past the 2-point line. The shipped range still passes its 75% to 85% rule on Criteo, by 0.5 points.** The independent sum moved more, 66.5% to 78.5%, so on today's engine it is inside the band on Criteo as well.

Same command at both commits (`--days 37 --restate-days 7 --horizons 7 --cuts total --totals learned,independent`), 20,102 scored totals each.

| Range | `98c71ca` raw / corrected | main `d0e6240` raw / corrected |
|---|---|---|
| Learned forward (shipped), all totals | **76.5%** / 83.7% | **84.5%** / 84.5% |
| of which 14 or more matured days (n 11,359) | not split | 89.7% / 87.9% |
| of which short history (n 8,743) | not split | 77.8% / 80.2% |
| Independent sum | 66.5% / 78.5% | 78.5% / 82.1% |
| Learned forward, cost per conversion (n 19,094) | 76.1% / 84.0% | 84.0% / 83.0% (pooled from 89.3% raw on 10,631 and 77.4% on 8,463) |

- `98c71ca` reproduces the November figures exactly (76.5% and 66.5%).
- Main splits the learned range into long and short history (from `827b494`, 24 Nov); the "all totals" row pools the two by count, so it is comparable with November's single row.
- Raw median error is the same at both commits (10.3% independent; learned 9.4% and 11.4% by stratum against 10.3% pooled in November), so again the range moved, not the point.
- **The cause on Criteo is unknown.** It was not bisected; one Criteo replay took 77 minutes on the November engine. `8b7f2c7` is one candidate: the pattern looks like GA4's (raw coverage up, point unchanged). But the only direct evidence points the other way. `2026-12-whole-number-ranges.md` measured Criteo campaign totals read as whole counts at 79.8% raw, both before and after the snap (11,445 totals, a different run setup). If snapping were the whole story, that reading would sit near main's 84.5%. `827b494` is another candidate: it split the learned Criteo range into long and short history inside the same window, and today the two halves cover 89.7% and 77.8%.
- With 14 or more matured days, the case the learned correlation was built for, the shipped range now covers 89.7% raw on Criteo, above the band. The pooled figure passes only because short-history totals sit near 78%.

## What a fix would be (not done here)

No engine change in this PR. The options, for whoever picks up the campaign-total rule:

1. **Restate the rule in whole numbers and re-decide the option.** Rerun the four-option comparison of `2026-11-campaign-totals.md` scoring whole-number ranges on both replays, judging both parts of the rule: 75% to 85% overall, and 70% to 90% in each size band with at least 100 totals. On GA4 with the fixed loader the independent sum gave 82.9% raw and learned-forward 86.2% (PR #101), so the choice may change. The comonotone and in-sample options no longer exist in code, so only `learned` and `independent` can be rerun.
2. **Accept the lattice floor for small totals.** As for delay forecasts, a range of 9 conversions cannot be narrower than its whole-number cell. A size-band rule (judge only totals over 25 against 75% to 85%) would separate the lattice from the correlation.

## Not checked

- The 30-day forecast's 20-point rise and the weighted 78.58% to 84.20% in `2026-12-final-numbers.md` were not bisected. Both are delay-forecast coverage, which whole numbers widened in this table, so `8b7f2c7` is a candidate, but that is not measured.
- Which commit moved Criteo: only the two endpoints were run.
- The steps inside the agreeing spans (`98c71ca` to `87aa04e`, which holds `827b494`, and `d2a21b3` to main) were not each measured.
- The size-band part of the November campaign-total rule (70% to 90% per band) was not re-judged.
- Steps between `d2a21b3` and main that lowered corrected coverage (age 0 to 70.3%, the 1-to-5 band to 92.1%) were not isolated or judged.
- Each commit ran on today's Python environment, not its own pinned dependencies. Both endpoints reproduced their published figures exactly, so this did not move the endpoints. Whether it moved any intermediate commit is not known.
- The memory gate was raised from 1.5 GB to 5 GB before the main-engine Criteo run, because another test run shared the machine. That run waited until more than 5 GB was free.
- Two GA4 steps (`d8d4d9a`, `fb37b33`) ran at the same time by mistake, against the one-at-a-time rule. They wrote separate scratch files, and their results match their neighbours exactly (`87aa04e` and `23d709b`). A clean rerun of that pair, one at a time, was not done: free memory stayed under the 5 GB gate (2.8 GB when checked on 11 Dec).
