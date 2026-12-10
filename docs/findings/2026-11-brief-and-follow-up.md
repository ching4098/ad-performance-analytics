# The ranked brief and following up on decisions (24 Nov 2026)

The merged engine makes about 220 recommendations a day on the Criteo replay (6,885 in 31 days), and nothing ranked them or checked whether acting on one helped. This study treats each recommendation as a prediction about the next week, prototypes seven orderings on the replays, ships the one the pre-fixed rule chose as `engine.brief` and `adperf brief`, and scores approved recommendations once their week is known (`engine.follow_ups`).

Every number below comes from the real Criteo and GA4 replays: the recommendations the engine made and the outcomes its own scoring read the next week. No data was generated, injected or altered. The unit tests use small synthetic exports to check code behaviour; no number in this document comes from them.

Reproduce:

```
python scripts/replay_criteo.py --days 37 --horizons "" --cuts x_cat6 --warehouse C.duckdb --out C.json
python scripts/replay_ga4.py --ranking metric=cvr --totals "" --scratch G.duckdb --out G.json
python scripts/brief_eval.py C.duckdb --max-day 23 --out each_day.json            # each day on its own
python scripts/brief_eval.py C.duckdb --max-day 23 --rotate --out approving.json  # approve the top 5 daily
python scripts/brief_eval.py G.duckdb --max-day 77 --out ga4.json                 # and --rotate
python scripts/brief_simulate.py C_copy.duckdb --max-day 23                       # the shipped engine path
```

## Answer

| Question | Answer |
|---|---|
| How is the brief ordered? | Picks whose next-week gain has an 80% range clear of zero come first, largest low end first. The rest follow by confidence. "Gain" is the extra clicks (or conversions) next week if the runner-up segment's forecast volume went to the favoured segment. |
| Does the top 5 beat the uncapped list? | **Yes, on Criteo.** The favoured segment really did better the next week for 96.7% of top-5 items (each day on its own) and 95.8% (approving the top 5 each day, so each piece of advice shows once), against 85.5% for all 4,719 recommendations. The 80% day-bootstrap range of the gain is +8.9 to +13.2 points and +8.1 to +12.5 points. It held in both halves of the days. |
| How much of the expected effect does the top 5 hold? | 16.0% of the day's expected gain (each day on its own) and 6.7% (approving), from 5 of about 200 items. A random 5 holds 3.4%. |
| Which orderings lost? | Expected effect alone and effect x confidence: 89% to 90% precision with each day on its own, and both failed the first half of the days (85.0% against 88.0% uncapped; the 80% range of the difference did not clear zero). Confidence alone (z): 98.3% precision but less effect (11.9%); it passed, and lost the tie-break. A track-record score: 93.3%, and it failed the first half. |
| GA4? | It cannot test the cap. GA4 made 38 recommendations in 92 days, never more than 5 a day, from 5 distinct pieces of advice. It can test the order inside the day: the shipped order put a right pick first on 7 of 8 days (uncapped 71%). It also exposed a failure of the first-choice order (low end alone put the wrong pick first on 7 of 8 days), which the shipped order fixes. |
| Does follow-up work? | **The predictions held on Criteo.** Approving the top 5 each day for days 0 to 23 through the shipped engine gave 120 approvals, 119 of them scored. The favoured segment really did better for 96.6%, the real gain fell inside its 80% range for 78.2%, and the summed gain came out at 29,570 clicks against 29,241 predicted (1.01). GA4 had only 5 distinct pieces of advice, all approved on day 26: 3 held, and all 5 real gains fell inside their ranges. Across all 38 GA4 recommendations the predicted gains summed to 57 conversions and the real gains to 205. |
| What can follow-up show? | Whether the gap the engine predicted between two segments held in the week after the advice, at the forecast volume. It is observational: nobody moved volume in either dataset, so it cannot show what moving volume would cause. |
| The cap | 5, a placeholder. Evidence below: approving the top k each day, precision is 96% at k = 5, 90% at 10 and 86% (the uncapped rate) from 20. |
| Assumes acted | A placeholder. The follow-up says "the move would have brought about N more clicks", which is true whether or not the person acted. |

## Method

**A recommendation is a prediction.** `_recommend` compares the rank-1 and rank-2 segments of a campaign over the last 28 days and recommends the first when their 80% intervals do not overlap and neither is THIN. `SegmentRanking` also logs a forecast of each segment's rate over the next 7 days, scored like any forecast (it resolves 14 days after `as_of`). `_brief.picks` pairs each recommendation with those two forecasts. A `Pick` carries:

- *gap*: favoured rate minus other rate, from the two forecast points (calibrated), in events per unit of exposure. Cost per conversion is inverted, so its gap is conversions per unit of spend.
- *volume*: the other segment's forecast exposure next week (impressions for click rate, clicks for conversion rate, spend for cost per conversion).
- *effect*: gap x volume. The extra events next week if the other segment's volume went to the favoured segment at the favoured segment's rate.
- *effect range*: effect +/- 1.2816 x volume x the gap's standard deviation, which takes each forecast's 80% range as +/- 1.2816 standard deviations and the two as independent.
- *confidence*: the normal probability that the gap is above zero, from the same standard deviation. z is gap / standard deviation.

**Outcome.** The engine's own scores of the two forecasts: each segment's real rate over the week after `as_of`. A pick is *right* when the favoured segment's real rate beat the other's. Its *real effect* is the real gap x the forecast volume.

**Evaluable days.** Criteo delivery stops at day 30, so only picks made on days 0 to 23 have a whole next week; the replay ran to day 37 so that week is scored (the protocol of `2026-11-segment-defaults.md`). GA4 picks made by day 77 (of 91).

**Orderings compared** (per day, top k of the day's judged picks):

| Name | Order by |
|---|---|
| uncapped | every recommendation (precision of the whole list) |
| random | a random order, 200 shuffles per day |
| effect | expected effect |
| z | confidence (z, which does not saturate as the normal probability does) |
| effect x conf | effect x confidence, the workflows doc's proposal |
| effect_lo | the low end of the effect's 80% range |
| track | P(right) from earlier resolved picks in the same z quintile (needs 50 resolved picks; exists from day 15) |
| track x effect | track x effect |
| effect_lo_z (shipped) | effect_lo clipped at zero, ties by z. Added after the GA4 run (see Results) |

**Two regimes.** *Each day on its own*: the top 5 of each day's list, as a person who decides nothing would see it. The same advice recurs day after day, because recommendation ids include the day. *Approving*: each day's top 5 is approved and never shown again, as `engine.brief` does with decided advice. This is the brief's "simulate approving every top-5 item".

**Pass rule, fixed before the runs** (also in `scripts/brief_eval.py`). An ordering passes if its top-5 precision is at least 5 points above the uncapped list's, with the 80% day-bootstrap range of the difference above zero, in both halves of the days. Among passing orderings, the highest top-5 precision wins; within 2 points, the higher share of expected effect. A campaign-clustered bootstrap is reported beside the day bootstrap, because the same campaigns recur across days.

## Results

### Criteo, days 0 to 23, 4,719 judged recommendations

Each day on its own:

| Ordering | Right @1 | @3 | @5 | Expected effect in top 5 | Real effect in top 5 | @5 minus uncapped, 80% range (days) | (campaigns) | First half | Second half |
|---|---|---|---|---|---|---|---|---|---|
| uncapped | | | 85.5% | | | | | 88.0% | 84.1% |
| random | 85.8% | 86.0% | 86.3% | 3.4% | 3.3% | | | 88.4% | 84.2% |
| effect | 75.0% | 86.1% | 89.2% | 18.8% | 20.6% | +0.6 to +6.7 | -3.7 to +11.3 | 85.0% (fail) | 93.3% |
| z | 100% | 98.6% | 98.3% | 11.9% | 13.7% | +10.9 to +14.5 | +9.7 to +15.2 | 96.7% | 100% |
| effect x conf | 79.2% | 86.1% | 90.0% | 18.5% | 19.4% | +1.4 to +7.6 | -3.4 to +11.0 | 85.0% (fail) | 95.0% |
| effect_lo | 91.7% | 95.8% | 96.7% | 16.0% | 16.6% | +8.9 to +13.2 | +7.0 to +14.2 | 93.3% | 100% |
| track | 91.7% | 95.8% | 93.3% | 4.8% | 5.4% | +4.8 to +10.7 | +5.0 to +10.7 | 91.7% (fail) | 95.0% |
| track x effect | 75.0% | 87.5% | 89.2% | 18.7% | 20.5% | +0.4 to +6.9 | -3.9 to +10.6 | 85.0% (fail) | 93.3% |
| effect_lo_z | same as effect_lo on every Criteo day | | | | | | | | |

Approving the top 5 each day (120 approvals, each advice once):

| Ordering | Right @1 | @3 | @5 | Expected effect in top 5 | @5 minus uncapped, 80% range (days) | First half | Second half |
|---|---|---|---|---|---|---|---|
| random | 85.8% | 86.2% | 86.4% | 3.2% | | 88.4% | 84.1% |
| effect | 91.7% | 95.8% | 95.8% | 7.6% | +8.3 to +12.3 | 96.7% | 88.3% (fail: +4.2) |
| z | 87.5% | 94.4% | 95.0% | 5.4% | +7.3 to +11.7 | 96.7% | 95.0% |
| effect x conf | 91.7% | 94.4% | 95.8% | 7.5% | +8.2 to +12.4 | 98.3% | 91.7% |
| effect_lo (= effect_lo_z) | 95.8% | 94.4% | 95.8% | 6.7% | +8.1 to +12.5 | 95.0% | 96.7% |
| track | 91.7% | 95.8% | 91.7% | 3.5% | +3.0 to +8.9 | 88.3% (fail) | 98.3% |
| track x effect | 91.7% | 95.8% | 95.8% | 7.6% | +8.3 to +12.3 | 96.7% | 88.3% (fail) |

(The halves restart the approvals at day 12, so their items differ slightly from the whole run's.)

**The choice.** z and effect_lo pass in both regimes. Effect x conf passes when approving but fails each day on its own. effect_lo and z are within 2 points of each other in both regimes, and effect_lo holds more of the expected effect (16.0% against 11.9%; 6.7% against 5.4%), so the rule picks effect_lo.

**Second seed.** Randomness enters only through the random baseline's shuffles and the bootstraps. Rerunning the approving regime with another seed changed no precision of a ranked ordering and moved the 80% ranges by at most 0.1 points (effect_lo_z: +8.0 to +12.5 against +8.1 to +12.5). Random's top-5 precision moved from 86.4% to 86.2%.

### GA4, days 0 to 77, 38 judged recommendations

| Ordering | Right @1 | @3 | @5 |
|---|---|---|---|
| uncapped | | | 71.1% |
| effect, z, effect x conf, track, track x effect | 87.5% | 95.8% | 71.1% |
| effect_lo | **12.5%** | 58.3% | 71.1% |
| effect_lo_z (shipped) | 87.5% | 95.8% | 71.1% |

Eight days had recommendations (days 26 to 35), each with at most 5, so every ordering's top 5 is the whole list, and the cap cannot be tested. No GA4 pick had an effect range clear of zero: each forecast covers a week of a few conversions, so its range is wide. With every low end negative, ordering by the low end puts the smallest volume first, because a small volume gives a low end near zero. That is a defect of effect_lo, not of GA4, and `effect_lo_z` repairs it: clip the low end at zero, so picks with no sure gain fall back to confidence. On Criteo the two orders are identical on every day (43% of Criteo picks clear zero, so the top 5 never reaches the clipped ones). This repair was made after seeing GA4, on 8 days, so it is a post-hoc fix and GA4's 87.5% at rank 1 is its only test.

### What limits or explains each number

- **The uncapped list is right 85.5% of the time.** This matches `2026-11-segment-defaults.md` (85.4% of 4,780), which judged the same rule on days 0 to 30 with its own harness. Random's 86.3% is slightly above it because random weights days equally and the early days (fewer, larger campaigns) are right more often (88.0% in the first half).
- **Why effect alone fails at rank 1 (75%).** The largest expected effects come from the largest campaigns, where a small gap is multiplied by a large volume. A small gap is the likeliest to reverse next week (inferred from the z ordering: z puts small-gap picks last and is 100% at rank 1).
- **Each day on its own, the top 5 is a handful of campaigns.** Over 24 days the effect_lo top 5 held only 15 distinct pieces of advice (13 campaigns). Its precision there is about 15 decisions, not 120, which is why the campaign-clustered ranges are wider. Approving removes the repeats: 120 distinct pieces of advice from 104 campaigns, and the ranges barely move (+7.6 to +12.8 by campaign).
- **The stated chance of holding is honest on Criteo.** Binned by stated confidence: 66% stated / 66% held (213 picks), 75% / 74% (957), 85% / 85% (1,489), 93% / 89% (736), 97% / 95% (772), and 99.7% / 96.3% (544). Above 95% it overstates, so the brief prints "over 95%" there. On GA4 every pick states 51% to 60% and 71% held: it understates (38 picks).
- **What the cap trades.** Under the shipped order on Criteo:

| k per day | Each day on its own: right | expected effect held | distinct advice in 24 days | Approving k a day: right | approvals | real / predicted effect |
|---|---|---|---|---|---|---|
| 1 | 91.7% | 5.0% | 6 | 100% | 24 | 1.10 |
| 3 | 95.8% | 10.8% | 11 | 95.8% | 72 | 1.04 |
| 5 | 96.7% | 16.0% | 15 | 95.8% | 120 | 1.01 |
| 10 | 96.3% | 26.4% | 34 | 90.4% | 240 | 0.95 |
| 20 | 94.8% | 38.8% | 63 | 85.9% | 446 | 1.01 |
| 50 | 94.3% | 55.5% | 153 | 86.0% | 516 | 1.05 |

  Approving, the supply of sure advice is about 5 to 10 a day: beyond 10, the brief reaches into the unsure part of the list and precision falls to the uncapped rate. 516 distinct pieces of advice exist in 24 days, so k = 20 exhausts them.

### Follow-up

The prediction an approved recommendation makes: "favouring A over B in campaign C should bring about N more clicks next week (80% range lo to hi)", or equivalently "A's click rate about a, B's about b". It is scored when the forecasts' week is scored, from the same `engine.scores`.

**Simulation.** Approve every item of each day's brief (limit 5) from day 0 to day 23 through `engine.brief` and `engine.decide`, then read `engine.follow_ups` on the last replay day (`scripts/brief_simulate.py`).

| | Criteo (shipped engine) | GA4 (shipped engine) | Criteo, all 4,719 recommendations (no cap) | GA4, all 38 |
|---|---|---|---|---|
| Approved | 120 | 5 | | |
| Scored | 119 | 5 | 4,719 | 38 |
| Held (favoured segment really better) | 96.6% | 3 of 5 | 85.5% | 71.1% |
| Real gain inside the predicted 80% range | 78.2% | 5 of 5 | 78.4% | 76.3% |
| Below the range | 12.6% | 0 | | |
| Predicted gain, summed | 29,241 clicks | 2 conversions | 495,250 clicks | 57 conversions |
| Real gain at the forecast volume, summed | 29,570 clicks | -2 conversions | 438,072 clicks | 205 conversions |
| Real / predicted | 1.01 | | 0.88 | 3.6 |

The harness that compared orderings, run in the approving regime on the same order, agrees: 120 approved, 95.8% held, 77.5% inside the range, 29,297 predicted against 29,538 real. The small differences come from the engine also hiding advice whose week was never scored.

**What it shows.** On Criteo the predictions behind approved advice were right in sign about 96% of the time, their 80% ranges held the real gain about 78% of the time (close to the nominal 80%), and the summed gain came out within a few percent of the prediction. Selecting the surest items did not leave the predictions over-optimistic: regression to the mean would make the real gain fall short of the prediction, and it did not on the top 5 (it did across the whole list: 0.88). On GA4 the gaps were larger than predicted (3.6 times across all 38) because the holiday weeks moved conversion rates (inferred; `2026-11-segment-defaults.md` names the same drift), and five approvals are too few to judge.

**What it cannot show.** What moving volume causes. See Limits.

## Limits

- **Observational.** No one in either dataset moved volume between segments. The follow-up compares the predicted gap with the gap that happened while delivery went on unchanged. Moving impressions to a segment can lower its rate (the extra impressions are the marginal ones), and `2026-11-cost.md` found that within a Criteo campaign higher-click-rate contexts are priced higher per impression (slope 0.54 on context field 6). So the clicks gained may cost more than the clicks they replace. The effect is in clicks, not cost.
- **The volume is the forecast volume.** The real effect uses the real gap on the forecast volume, not the real volume.
- **One dataset can test the cap.** GA4 never had more than 5 recommendations a day. Criteo is one breakdown (7 anonymised context values), different advertisers, 24 evaluable days. The first-half failures of several orderings show how much 12 days can move these numbers.
- **The GA4 repair is post-hoc**, tested on 8 days.
- **A recommendation with no next-week forecast is not in the brief or its held-back count.** That happens only when a segment expects no exposure next week. On Criteo days 0 to 23 every one of the 4,805 recommendations had both forecasts. 86 of those forecasts were never scored (a segment with no delivery that week), which is why 4,719 are judged.
- **Units.** The effect counts the ranked metric's events: clicks for click rate, conversions for conversion rate and cost per conversion. A brief mixing click-rate and conversion-rate picks (one account with an impressions cut and a no-impressions cut) would order clicks against conversions. No replay has that mix.
- **Cost of follow-up.** `brief` reads the track record (`engine.scores`) for the approved recommendations, and rebuilds each decision's pick from the estimates of its campaigns on its day. On the 37-day Criteo ledger (330,000 estimates) with 120 decisions, one `brief` takes about 3 seconds. The first version rebuilt every estimate of each decision day and took 27 seconds; nothing else changed between the two (same items, held-back count and follow-ups on day 30).

## What it means for the workflows

- **Daily glance.** `adperf brief` gives the 5 surest large gains with a plain sentence each, the expected gain with its range, the chance it holds, and the id to approve. Everything else is counted, and `adperf run` lists it.
- **Decide.** Each item now shows its expected effect (the "Exists?" column of the rituals table said "without effect size").
- **Follow up.** An approved item leaves the brief and comes back as a follow-up line in the week after its outcome is scored: what was expected, what happened, whether it held. Rejected advice is not shown again either.
- **Trust check.** Follow-ups are not yet a row of `track-record`; that table belongs to the calibration worker's `_calibration.py`.

## Product decisions left open

- **The cap** (5 is a placeholder). Evidence: precision stays at 96% to 97% from 3 to 10 items each day on its own; approving everything shown, it is 96% at 5 and falls to 90% at 10 and to the uncapped 86% from 20. A cap of 5 holds 16% of the day's expected gain from 2.5% of its items.
- **Whether follow-up asks what the person did.** The engine assumes the approved change was made, and the follow-up sentence is worded so that it is true either way ("the move would have brought"). Asking would let the engine compare acted with not acted, which is the only way to measure what acting causes.
- **Whether approved advice may come back.** Today it never returns, even after its follow-up resolves. On Criteo the same advice stays true for weeks, so allowing it back after the follow-up would mostly repeat advice already taken.
- **Whether follow-ups join the track record**, beside the forecast kinds.

## Reconciliation notes

Deviations from `docs/design/engine-core.md`:

- **New public functions `brief`, `follow_ups` and `brief_lines`, and types `Brief`, `Pick` and `FollowUp`** (`engine/__init__.py`, `engine/_brief.py`). They are derived from logged estimates, decisions and scores, and store nothing. A recommendation is unchanged; a `Pick` adds its next-week prediction.
- **`adperf brief [--as-of D] [--limit 5]`**: a new command. `run`'s printing and `ANALYSES` are untouched.
- **Decided advice leaves the brief.** A decision is keyed by recommendation id, which includes the day. The brief matches decided advice by (campaign, favoured segment, other segment) instead, so an approval also hides that advice on later days.
- **Follow-up is a view, not a new prediction row.** The approved recommendation's two segment forecasts are already logged and scored; the follow-up reads their scores. No new `engine.estimates` rows or analysis.
- **`_ledger.current_estimates` takes an optional list of entity keys**, so follow-up rebuilds a decision's pick from its campaigns' estimates only.
- **`decide` is unchanged**, including its `decided_at` default, which reads the clock in the database. No answer depends on it.

## Method note (27 Nov 2026)

In `track`, P(right) uses a uniform prior within each z quintile; the quintile edges come from the resolved history.

## Correction (2026-12-11): GA4 figures rerun on the fixed loader

**No verdict changed.** The GA4 half of this study could not test the cap before and cannot now. The orderings' relative result holds. The GA4 numbers below were low-count: the loader (`replay_ga4.py::load_events`) collapsed every purchase with transaction id `(not set)` into one conversion (4,475 conversions instead of 5,357; see `2026-11-ga4-replay.md`). Criteo numbers are untouched.

Rerun: `replay_ga4.py --ranking metric=cvr --totals ""`, then `brief_eval.py G.duckdb --max-day 77` (and `--rotate`), and the shipped-engine simulation, on today's engine (main at ce35829). The original ran on the engine of its day, so the differences below mix the loader fix with engine changes since. `brief_simulate.py` fails on today's main (`engine.brief_lines` no longer exists); the simulation row was run from a copy outside the repository with only that day-0 print line removed.

| GA4 claim | Original | Rerun |
|---|---|---|
| Recommendations judged | 38, on 8 days (26 to 35), never more than 5 a day | 29, on 9 days (39 to 43, 62, 63, 65, 66), never more than 5 a day |
| Uncapped list right | 71.1% | 69.0% |
| Shipped order (`effect_lo_z`) puts a right pick first | 87.5% (7 of 8 days) | 66.7% (6 of 9 days) |
| `effect_lo` alone puts a right pick first | 12.5% | 22.2% |
| Right at rank 3, shipped / `effect_lo` | 95.8% / 58.3% | 84.2% / 57.9% |
| Picks with an effect range clear of zero | none | none |
| Can the cap be tested? | No (top 5 is the whole list) | No (top 5 is the whole list, difference 0) |
| Engine simulation, approved and scored | 5 and 5 | 5 and 5 |
| Engine simulation, favoured segment really better | 3 of 5 | 4 of 5 |
| Engine simulation, real gain inside the range | 5 of 5 | 4 of 5 |
| Engine simulation, predicted / real gain (conversions) | 2 / -2 | 4 / 28 |
| All picks, held | 71.1% | 69.0% |
| All picks, real gain inside the range | 76.3% | 86.2% |
| All picks, predicted / real gain (conversions) | 57 / 205 (3.6 times) | 96 / 143 (1.5 times) |
| Stated confidence of every pick | 51% to 60%, 71% held | 55% (24 picks) held 66.7%; 62% (5 picks) held 80% |

Verdicts against what the study claimed:

- **The cap cannot be tested on GA4:** unchanged. No day has more than 5 picks.
- **The shipped order fixes the first-choice failure of `effect_lo`:** unchanged. 66.7% against 22.2% at rank 1. The post-hoc repair's one test is now 66.7%, not 87.5%, and `effect_lo_z` ties plain `effect`, `z` and `effect_x_conf` at rank 1 (all 66.7%), as it did.
- **GA4 predictions were far too small (3.6 times), blamed on the holiday weeks:** mixed. Across all 29 picks realised over predicted is 1.5 times and the 80% range holds 86.2% of them. In the approve-top-5 engine simulation (5 approvals) it is 7.7 times (28 realised against 4 predicted). Five approvals are too few to say the gap shrank where it was measured on approvals, so the holiday-drift inference is neither confirmed nor retracted.
- **The stated chance of holding understates on GA4:** unchanged in sign (stated 55% to 62%, held 67% to 80%).
- **`--rotate` regime (approve each day's top 5 once):** 5 picks approved; precision at 5 is 80.0% against 69.0% uncapped, but the day-bootstrap range of the difference is undefined (NaN) with so few days, so it is not judged.
- Criteo rows, the pass rule and the ordering the engine ships are unchanged.
