# Revenue and ROAS

Issue #72. adperf loads conversion value from every platform export and never uses it. This page designs how the engine forecasts a campaign's revenue and ROAS, from the research merged in #96, #98 and #99. It is a design. Nothing here is built.

Written 11 Dec 2026. Revised the same day after review on PR #100.

## What the person gets

For each campaign whose export carries conversion value in one currency:

- **Revenue by day 7 and by day 30**, each with an 80% range, the way conversions are forecast today. "Seen so far" sits beside it.
- **ROAS by day 7 and by day 30**: the revenue forecast over spend, with the same range divided by spend.
- **A sentence in the inspector** (`why`) that says how much revenue is still expected to arrive and why: late orders are worth more than same-day orders.
- **Totals only.** No revenue forecast per day.
- **No revenue or ROAS changes, and no ROAS-based advice, in this design.** The change detector failed on revenue (below), and ranking segments on ROAS has not been tested.

A campaign without conversion value, without spend, or with more than one currency gets a reason and a next step, never a blank or a zero.

## What the research settled

| Question | Answer | Finding |
|---|---|---|
| Are late orders worth the same as early ones? | **No.** On GA360, orders on days 1 to 29 are worth 1.57× day-0 orders, with intervals clear. GA4 passed the overlap rule by $0.83, but its ratio intervals exclude 1 (1.13×, 1.15×). Without orders above the 99th percentile the gap holds on GA360 but mostly disappears on GA4. Using the conversion curve makes a day-0 revenue forecast 18% low on GA360 and 6% low on GA4 | `2026-12-late-order-value.md` |
| Can a value-weighted delay curve forecast revenue totals? | **Pass on all three judged cells.** Weighted error beats "seen so far" (GA360 7-day 13.4% vs 15.0%, GA360 30-day 7.2% vs 15.7%, GA4 7-day 9.0% vs 15.1%). 80% coverage is 81.5%, 77.2% and 79.6%. GA4's 30-day totals could not be judged | `2026-12-revenue-totals.md` |
| Is coverage honest by size? | **No.** Within the passing overall figures, coverage runs from 46% to 93% across money bands | `2026-12-revenue-totals.md` |
| Are day cells better than "seen so far"? | **No on GA360, mixed on GA4.** At age 0, 39.3% error against 33.5% on GA360. On GA4 at age 0 the curve is better (32.0% vs 35.8%), and worse from age 3 (15.4% vs 12.6%) | `2026-12-revenue-totals.md` |
| Can the shipped change detector watch revenue? | **Fail.** 10.8% false alarms against a 10% line, 18.2% on the smallest pairs and 7.1% on the largest | `2026-12-revenue-changes.md` |
| Does a size-aware noise term fix it? | **Unproven.** `two_term` passed on 103 holdout series (8.7%, every band 6 to 12%). On the 40 series judged before it landed at 10.2% for revenue, and its purchase guard was 10.0%, just above the line. One dataset | `2026-12-revenue-noise.md` |

Two limits apply to everything above:

- **One shop, twice, in one currency.** GA4 and GA360 are both the Google Merchandise Store, in US dollars. The research rule (`docs/roadmap.md`) needs a second business before revenue totals ship.
- **Channels, not campaigns, and no spend.** Neither sample has ad campaigns or spend (`2026-12-revenue-totals.md`, Limits). Campaign revenue is smaller and lumpier.

## Engine design

### A revenue metric with its own curve

`Metric` gains `REVENUE`, a count-like metric over `conversion_value`, and `ROAS` (`conversion_value` over `spend`, higher is better).

The delay curve for revenue is the conversion curve's code fitted on `conversion_value` in place of `conversions`: the share of `h`-day revenue that has arrived by age `a`, per campaign, shrunk to the pooled share. This is `value_own` in `2026-12-revenue-totals.md`. The shrink weight `k` is 50 orders' worth of revenue at the pooled mean value per conversion, as replayed.

The order curve (conversions × average value) was slightly more accurate but biased low, with sums of 0.960 to 0.977 of actual. The value curve sums to 0.992 to 1.015 (`2026-12-revenue-totals.md`). The design takes the unbiased curve and about a point more error, because a low ROAS forecast cannot be told apart from a bad campaign.

### Analysis keys, kept apart from conversions

Calibration groups scores by analysis key and stratum, and pools size-band factors by analysis key alone (`_calibration.py`, `calibrate` and `scorecard`). A revenue row under a conversion key would change the conversion ranges on screen today. So revenue has its own keys:

- `revenue_forecast` version 1, `horizon=7` and `horizon=30`: the day cells a total is built from. Logged, never shown.
- `revenue_total` version 1, `horizon=7` and `horizon=30`: the campaign totals.

No revenue row is ever logged under `delay_forecast` or `campaign_total`, so revenue never shares a calibration group or a size-band pool with conversions. A test pins it: calibrating a score table that holds both gives the conversion keys the same factors as calibrating the conversion rows alone.

The revenue analyses are not in `ANALYSES` (`_analyses.py`) until Phase 5. Before that they run only when a replay passes them to `run(..., analyses=...)`. So `adperf run`, the track record and every client see no revenue row before Phase 5.

ROAS has no key of its own. It is derived from the `revenue_total` estimate and the window's spend (below), so it is never calibrated or scored apart from revenue.

### Revenue in orders' worth inside the model

The count model has terms whose meaning depends on the unit. With value in place of counts they would change with the currency:

- the +0.5 offset in the log ranges and the spread (`_delay.py`);
- the variance term `own_curve - seen` over `(point + 0.5)²`;
- the `seen >= 1` stratum split (`age={a}d` against `age={a}d,none_seen`);
- `_window_correlation`, learned from conversion restatements (`_totals.py`);
- whole-number ranges (`2026-12-whole-number-ranges.md`) and the click prior in `_delay_point`.

The `restated_history` requirement is not on this list. It counts restated conversions (`_capability.py`), not value, so it does not change with the currency, and revenue keeps it as is.

So the revenue model works in **orders' worth**: revenue divided by the campaign's mean value per conversion over its history, the unit the change research used (`2026-12-revenue-changes.md`). Every term above is then in the same unit as for counts. The point and range are multiplied back into money at the end. `_window_correlation` is learned on revenue restatements in orders' worth, not reused from conversions. Two parts still do not carry over:

- **The click prior.** The replay tested only seen ÷ share, so revenue uses that. A value-per-click prior is a later research question.
- **Whole-number ranges.** Revenue ranges are not rounded.

In orders' worth, `own_curve - seen` is a Poisson-sized variance. `2026-12-revenue-noise.md` fitted a count coefficient of about 1.93 for revenue in that unit, so raw revenue ranges are expected to run narrow on small campaigns. Calibration by size (Phase 2) is what corrects that.

Both replay datasets are in US dollars, so no real data tests other currencies. Phase 1 checks scale instead: GA360 with every value multiplied by 100 must give the same ranges divided by 100 and the same coverage.

### Requirements

The revenue analyses require non-zero `conversion_value` (a new requirement that reports `missing_column`) and the delay forecast's existing `restated_history` on conversions. They do not use `min_events` for `conversion_value`: `min_events` counts clicks for any column other than `conversions` (`_capability.py`), so it would test the wrong thing.

### Calibration by size, in orders' worth

Revenue bands by orders' worth with the engine's existing edges (`SIZE_EDGES` in `_calibration.py`): under 1, 1 to 5, 5 to 25, 25 to 100, 100 to 1,000, and 1,000 and up. The edges are fixed here, before any revenue result in orders' worth is computed. No client shows a revenue range until Phase 2 passes.

### ROAS

ROAS = revenue ÷ spend. Spend arrives with no delay, so the engine treats a campaign's spend in the window, as known on the forecast day, as fixed. `CampaignTotal` already does this for cost per conversion (`_totals.py`). The ROAS range is the revenue range divided by that spend: `lo = revenue.lo / spend`, `hi = revenue.hi / spend`. ROAS is computed in the views from the `revenue_total` estimate, carries that estimate's id, and adds no prediction.

Its coverage equals the revenue coverage only if spend is not restated after the forecast. The track record scores revenue, not ROAS, so it never claims a ROAS coverage it has not measured. Restated spend is listed under Not decided.

ROAS is unavailable when spend is zero or missing, or when revenue is. It is per campaign only. An account ROAS would need the revenue totals summed across campaigns with their correlation, which no replay has tested.

### Currency

- An upload already blocks rows in several currencies (`mixed_currency`, contract 1.12.0), overridable with `--accept`.
- A revenue or ROAS claim is made only for a campaign whose rows all carry one currency. A campaign that changed currency between uploads, or one with an accepted `mixed_currency` block, gets a reason, not a number.
- No conversion between currencies. adperf has no rate source, and a converted number would add error the ranges do not know about.
- Rows with no currency take the export header's, then `--currency`, then the mapping default (`mapping.py`). With none of these, the claim is unavailable and the next step is `adperf ingest upload FILE --currency CODE`.
- Every money number carries its currency code on the wire.

### When an export lacks conversion value

- **No value column.** The revenue and ROAS figures are unavailable with the money reason `missing_column`. The next step names the column for that platform, from `src/adperf/mappings/*.yaml` ("Conv. value" on Google Ads, "Purchases conversion value" on Meta, and so on).
- **A value column that is all zero.** Treated as not tracked, with the same reason. Today `DataProfile.present` counts any non-null value, so zeros count as present. Revenue needs non-zero value.
- **Conversions without value.** On Google Ads, conversions can include actions with no value (leads, calls). The curve is weighted by value, so these do not bend it. They do make value per conversion smaller than a true average order value, which changes the orders'-worth unit. The unit only needs to be stable for one campaign, so this moves size bands, not the point.

### Changes and brief

- **No revenue change claim.** The shipped detector fails on revenue (`2026-12-revenue-changes.md`), and its fix is unproven on a second dataset (`2026-12-revenue-noise.md`). `ChangeDetection` stays on conversions.
- **No ROAS-based recommendation.** Segment ranking on ROAS and a brief ranked by revenue gain are out of scope in #72.
- **No brief change.** Whether the brief mentions revenue or ROAS at all is an open decision below. No phase here changes it.

## Ledger and schema

- `raw.upload_delivery` already holds `conversion_value` and `currency`. No change.
- `engine.estimates` already has `metric` as text, and `events` for the size band. Revenue rows store orders' worth in `events`.
- `engine.estimates` gains `currency VARCHAR`, added by one more entry in `_ALTERS`. The schema stamp changes with it, as for `events`. An existing ledger gains the column on open, empty for older rows.
- `score_memo.actual` scores revenue as it scores conversions. ROAS is not scored.

## Contract

`Metric` and `ReasonCode` on the wire are closed lists (`types.py`), and so are their Rust and TS copies. Adding values to them would make an old reader fail on a `ForecastClaim`, `Figure` or `Reason` it already reads, which the version rule (`docs/design/contract.md`) calls major. So money travels in new types on new fields, and the bump is minor:

- `MoneyMetric = Literal["revenue", "roas"]`.
- `MoneyReasonCode = Literal["missing_column", "no_value", "no_spend", "no_currency", "mixed_currency_campaign", "single_upload", "needs_restated_history"]`, its own closed list.
- `MoneyReason{code: MoneyReasonCode, say, next_steps, reminders}`. `reminders: list[Reminder]` is the field `Reason` has carried since 1.10, so the money forms of `single_upload` and `needs_restated_history` keep their reminder day.
- `MoneyUnavailable{state: "unavailable", reasons: list[MoneyReason]}` (at least one).
- `MoneyFigure{metric: MoneyMetric, currency: str, number: Estimated | Settled | MoneyUnavailable}`. ROAS carries the revenue currency, so a client never mixes them.
- `CampaignRow.money: list[MoneyFigure]` for Overview, `CampaignPayload.money: list[MoneyFigure]` for the Campaign screen, and `RunPayload.money_claims: list[MoneyClaim]` with `MoneyClaim{subject, metric, currency, number}`. Each is empty when the engine makes no money claim.
- `ReasonCode` does not change. `tests/test_contract.py` pins its values at the 1.12.0 list, so a money reason cannot leak into `UnavailableGroup`, `CapabilityRow` or `ChangesPayload.unmet`.
- The inspector's `ExplainPayload` needs no new field: its sentences come from `_say.py` with new codes under `headline.*` and `step.*`.

This is the next minor after whatever is current when Phase 4 lands (1.12.0 today). A reader built against the earlier minor ignores the new fields.

## Client surfaces

From issue #72:

- **Overview:** a revenue and a ROAS column from `CampaignRow.money`, each with its range, beside conversions.
- **Campaign:** a revenue line on the chart from `CampaignPayload.money`, as a total by day 7 and day 30, not as daily points.
- **Inspector (`why`):** the revenue sentence, with the curve's share arrived so far.
- **Terminal interface and script commands:** the same fields through `--json` and `render.py`.

Every money number shows its currency code and the label chosen below.

## The second dataset

Phase 3 needs a second business. Roadmap items 4 and 5 ask for a real export but do not promise these, so they are stated here. The export must have:

- daily conversion value per campaign, by delivery date, from an online shop;
- several uploads of the same dates with their known-at days, enough for the delay forecast's restated-history requirement (`restated_history(h, 200.0)` in `_delay.py`) at both horizons;
- spend in the same rows;
- one currency per campaign, ideally not US dollars;
- a conversion column of purchases, not mixed objectives.

## Phases

Each phase is one PR and ends in a check a reviewer can verify. Every predictive check is a replay on real public data or a real export, with the pass rule written into a findings file and committed before the run. No synthetic data is used for any predictive check; synthetic files test parsing and plumbing only. Rules marked **new** are not in an earlier finding.

| Phase | Scope | Gate |
|---|---|---|
| 1. Revenue curve in the engine | `Metric.REVENUE`, the `revenue_forecast` and `revenue_total` analyses in orders' worth, the value-weighted share and shrink, revenue rows logged with `currency` and `events`. Not in `ANALYSES`. No contract or client change | (a) The conversion replays on GA360 and GA4 give byte-identical conversion estimates and calibration before and after the change (**new**). (b) Engine replay on GA360 (7 and 30 days) and GA4 (7 days), judging raw ranges. Pass on each cell: weighted error below "seen so far", and 80% coverage between 75% and 85% (`2026-12-revenue-totals.md`); and the sum ratio between 0.98 and 1.02 (**new**; the offline value curve scored 0.992 to 1.015 and the rejected order curve 0.960 to 0.977). A cell with fewer than 100 scored totals is inconclusive. (c) GA360 with value × 100 gives the same ranges divided by 100 and the same coverage (**new**). Results in a new findings file, compared with `2026-12-revenue-totals.md` |
| 2. Calibration in orders' worth | Size bands in orders' worth with the edges above, calibration of the `revenue_total` keys | Same replay. Pass on each cell: **calibrated** coverage, as the engine applies it and fitted only on scores resolved before each forecast day, of 70% to 90% in every band with at least 100 totals. The band range and minimum come from `2026-11-campaign-totals.md`, which judged raw ranges; judging calibrated coverage is **new**, because this phase delivers the calibration. Raw coverage by band is reported beside it, and the Phase 1 rule still holds on raw ranges. **New:** a cell with fewer than three such bands is inconclusive, at least two of the three cells must be conclusive, and bands under 100 totals are reported with their coverage |
| 3. Second business | Replay Phases 1 and 2 on the second dataset described above. Blocked until one exists | The Phase 1 and Phase 2 rules, unchanged, on the new data. A fail is reported and the surfaces stay off |
| 4. ROAS and the contract | `Metric.ROAS`, the currency rules, the money types and reasons, the schema regenerated, the next contract minor | On the Phase 3 dataset, which has spend: at least 100 ROAS figures (**new**), and every ROAS lo and hi equals the revenue lo and hi over the spend known on the forecast day. A campaign with zero spend, no value column, all-zero value, no currency or two currencies returns the named money reason. `tests/test_contract.py` passes, with `ReasonCode` unchanged |
| 5. Clients | The revenue analyses join `ANALYSES`. The views send `revenue_forecast` and `revenue_total` estimates only to the money fields, never through `forecast_claim` or into `groups`, `CapabilityRow` or `UnavailableGroup`; their unavailability travels only as `MoneyUnavailable`. `RunReport.totals` stays on `campaign_total`, and `run_view` skips the revenue keys by name, because `forecast_claim` writes the metric under a `type: ignore` that would let `revenue` reach the closed `Metric` list. Overview and Campaign money fields, the chart line, the inspector sentence, the terminal interface. Rust and TS clients read the new fields | `pnpm check:contract`, `cargo run -p gen-contract -- --check` and the client tests pass. A reader on the previous minor still parses every envelope, including one with money reasons. A test runs `run_view` and the capabilities view on a ledger with revenue estimates and finds no money metric or money reason outside the money fields |

Phase 4 can be written while Phase 3 waits for data, and merges only after Phase 3 passes. Revenue change detection is not a phase here. It returns as its own issue once `two_term` has a second revenue dataset (`2026-12-revenue-noise.md`).

## Decisions for the product owner

- **The label.** Each platform reports value under its own attribution window: Amazon's "7 Day Total Sales" is not Meta's "Purchases conversion value". Recommendation: "Reported revenue" and "Reported ROAS", so nobody compares one platform's with another's (issue #72, question 1).
- **Whether value answers need a purchase column.** Meta's "Results" can mix objectives and is mapped to conversions when "Purchases" is missing (issue #72, question 3). Revenue itself does not depend on conversions, but the orders'-worth unit does. Recommendation: require a purchase-type conversion column for revenue, and say so in the reason.
- **Whether surfaces wait for a second business.** The research rule in `docs/roadmap.md` says they do, and this design follows it. Shipping on one shop would mean changing that rule, not making an exception to it. Recommendation: wait.
- **Whether the brief mentions revenue or ROAS.** For example a campaign's revenue forecast as context next to a conversions-based pick, never as the reason for the pick. If yes, it needs its own phase and gate after Phase 5. Recommendation: not in v1.
- **Showing value per conversion.** It is cheap to show, but it is not average order value when conversions include unvalued actions. Recommendation: do not show it in v1.
- **Order against pacing.** Month-end pacing failed its criteria on Conjura (`2026-12-pacing-conjura.md`), and pacing revenue would reuse this curve. Recommendation: this work first.

## Not decided

- **A value-per-click prior** for revenue, the counterpart of the conversion rate prior. A later research question.
- **Spend that is restated later**, for example invalid-click credits. ROAS assumes spend is final on the forecast day. Real exports with re-uploads will show whether it is, and if not, ROAS needs its own range and score.
- **Account ROAS**, which needs summed revenue ranges across campaigns.
