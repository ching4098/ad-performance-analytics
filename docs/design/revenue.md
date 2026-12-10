# Revenue and ROAS

Issue #72. adperf loads conversion value from every platform export and never uses it. This page designs how the engine forecasts a campaign's revenue and ROAS, from the research merged in #96, #98 and #99. It is a design. Nothing here is built.

Written 11 Dec 2026.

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
| Are late orders worth the same as early ones? | **No.** On GA360, orders on days 1 to 29 are worth 1.57× day-0 orders, with intervals clear. GA4 passed the overlap rule by $0.83, but its ratio intervals exclude 1 (1.13×, 1.15×). Using the conversion curve makes a day-0 revenue forecast 18% low on GA360 and 6% low on GA4 | `2026-12-late-order-value.md` |
| Can a value-weighted delay curve forecast revenue totals? | **Pass on all three judged cells.** Weighted error beats "seen so far" (GA360 7-day 13.4% vs 15.0%, GA360 30-day 7.2% vs 15.7%, GA4 7-day 9.0% vs 15.1%). 80% coverage is 81.5%, 77.2% and 79.6%. GA4's 30-day totals could not be judged | `2026-12-revenue-totals.md` |
| Is coverage honest by size? | **No.** Within the passing overall figures, coverage runs from 46% to 93% across money bands | `2026-12-revenue-totals.md` |
| Are day cells better than "seen so far"? | **No.** At age 0, 39.3% error against 33.5% on GA360 | `2026-12-revenue-totals.md` |
| Can the shipped change detector watch revenue? | **Fail.** 10.8% false alarms against a 10% line, 18.2% on the smallest pairs and 7.1% on the largest | `2026-12-revenue-changes.md` |
| Does a size-aware noise term fix it? | **Unproven.** `two_term` passed on 103 holdout series (8.7%, every band 6 to 12%) but landed at 10.2% on the 40 series judged before. One dataset | `2026-12-revenue-noise.md` |

Two limits apply to everything above:

- **One shop, twice.** GA4 and GA360 are both the Google Merchandise Store. The research rule (`docs/roadmap.md`) needs a second business before revenue totals ship.
- **Channels, not campaigns, and no spend.** Neither sample has ad campaigns or spend (`2026-12-revenue-totals.md`, Limits). Campaign revenue is smaller and lumpier.

## Engine design

### A revenue metric with its own curve

`Metric` gains `REVENUE`, a count-like metric over `conversion_value`, and `ROAS` (`conversion_value` over `spend`, higher is better).

The delay curve for revenue is the conversion curve's code fitted on `conversion_value` in place of `conversions`: the share of `h`-day revenue that has arrived by age `a`, per campaign, shrunk to the pooled share. This is `value_own` in `2026-12-revenue-totals.md`. The shrink weight `k` is 50 orders' worth of revenue at the pooled mean value per conversion, as replayed.

Three parts of the count model do not carry over, and the design drops them until a replay says otherwise:

- **The click prior.** For counts, `_delay_point` blends the curve with clicks × a shrunk conversion rate. The replay tested only seen ÷ share. Revenue uses seen ÷ share, and a value-per-click prior is a later research question.
- **Whole-number ranges.** Count ranges are read as whole counts (`2026-12-whole-number-ranges.md`). Revenue ranges are not rounded.
- **The +0.5 log offset.** It is sized for counts. Revenue uses the offset of one average order's worth, so a campaign in yen and one in euros get the same shape of range.

The order curve (conversions × average value) was slightly more accurate but biased low, with sums of 0.960 to 0.977 of actual. The value curve sums to 0.992 to 1.015 (`2026-12-revenue-totals.md`). The design takes the unbiased curve and about a point more error, because a low ROAS forecast cannot be told apart from a bad campaign.

### Calibration by size, in orders' worth

The count calibration bands sizes in events (`SIZE_EDGES` in `_calibration.py`). Revenue bands by **orders' worth**: revenue divided by the campaign's mean value per conversion over its history. This keeps bands free of currency, and it is the unit the change research used (`2026-12-revenue-changes.md`). The edges are set in the Phase 2 criteria, before the run.

Until Phase 2 passes, revenue ranges are honest only on average, and no client shows them.

### ROAS

ROAS = revenue ÷ spend. Spend arrives with no delay, so the engine treats a campaign's spend in the window as known, as `CampaignTotal` already does for cost per conversion (`_totals.py`). The ROAS range is the revenue range divided by spend: `lo = revenue.lo / spend`, `hi = revenue.hi / spend`. It adds no new prediction, so its coverage is the revenue coverage.

ROAS is unavailable when spend is zero or missing, or when revenue is. It is per campaign only. An account ROAS would need the revenue totals summed across campaigns with their correlation, which no replay has tested.

### Currency

- An upload already blocks rows in several currencies (`mixed_currency`, contract 1.12.0), overridable with `--accept`.
- A revenue or ROAS claim is made only for a campaign whose rows all carry one currency. A campaign that changed currency between uploads, or one with an accepted `mixed_currency` block, gets a reason, not a number.
- No conversion between currencies. adperf has no rate source, and a converted number would add error the ranges do not know about.
- Rows with no currency take the export header's, then `--currency`, then the mapping default (`mapping.py`). With none of these, the claim is unavailable and the next step is `adperf ingest upload FILE --currency CODE`.
- Every money number carries its currency code on the wire.

### When an export lacks conversion value

- **No value column.** The revenue and ROAS rows are unavailable with reason `missing_column`, which the contract already has. The next step names the column for that platform, from `src/adperf/mappings/*.yaml` ("Conv. value" on Google Ads, "Purchases conversion value" on Meta, and so on).
- **A value column that is all zero.** Treated as not tracked, with the same reason. Today `DataProfile.present` counts any non-null value, so zeros count as present. Revenue needs non-zero value.
- **Conversions without value.** On Google Ads, conversions can include actions with no value (leads, calls). The curve is weighted by value, so these do not bend it. They do make "value per conversion" smaller than a true average order value, which affects only the orders'-worth unit for size bands and `k`.

### Changes and brief

- **No revenue change claim.** The shipped detector fails on revenue (`2026-12-revenue-changes.md`), and its fix is unproven on a second dataset (`2026-12-revenue-noise.md`). `ChangeDetection` stays on conversions.
- **No ROAS-based recommendation.** Segment ranking on ROAS and a brief ranked by revenue gain are out of scope in #72.
- **Brief lines.** The brief may state a campaign's revenue or ROAS forecast as context next to a conversions-based pick, with its range. It never picks on it.

## Ledger and schema

- `raw.upload_delivery` already holds `conversion_value` and `currency`. No change.
- `engine.estimates` already has `metric` as text, and `events` for the size band. Revenue rows store orders' worth in `events`.
- `engine.estimates` gains `currency VARCHAR`, added by one more entry in `_ALTERS`. The schema stamp changes with it, as for `events`. An existing ledger gains the column on open, empty for older rows.
- `score_memo.actual` scores revenue as it scores conversions. ROAS is scored against final revenue over the window's spend as known at scoring time.

## Contract

`Metric` on the wire is a closed list (`types.py`). Adding `revenue` and `roas` to it would make an old reader fail on a `ForecastClaim` or `Figure` it already reads, which the version rule (`docs/design/contract.md`) calls major. So money claims travel in new types on new fields, and the bump is minor:

- `MoneyMetric = Literal["revenue", "roas"]`.
- `MoneyFigure{metric: MoneyMetric, currency: str, number: Estimated | Settled | Unavailable}`. ROAS carries the revenue currency, so a client never mixes them.
- `CampaignRow.money: list[MoneyFigure]`, empty when the engine makes no money claim.
- `RunPayload.money_claims: list[MoneyClaim]` with `MoneyClaim{subject, metric, currency, number}`.
- Unavailable money rows reuse `missing_column` and the existing codes. Currency reasons (`mixed_currency_campaign`, `no_currency`) are new `ReasonCode` values, so they appear only inside `MoneyFigure` and `MoneyClaim`, never in a list an old reader parses.
- The inspector's `ExplainPayload` needs no new field: its sentences come from `_say.py` with new codes under `headline.*` and `step.*`.

This is the next minor after whatever is current when Phase 4 lands (1.12.0 today). A reader built against the earlier minor ignores the new fields.

## Client surfaces

From issue #72:

- **Overview:** a revenue and a ROAS column, each with its range, beside conversions.
- **Campaign:** a revenue line on the chart, as a total by day 7 and day 30, not as daily points.
- **Inspector (`why`):** the revenue sentence, with the curve's share arrived so far.
- **Terminal interface and script commands:** the same fields through `--json` and `render.py`.

Every money number shows its currency code and the label chosen below.

## Phases

Each phase is one PR and ends in a check a reviewer can verify. Every predictive check is a replay on real public data, with the pass rule written into a findings file and committed before the run. No synthetic data is used for any predictive check; synthetic files test parsing and plumbing only.

| Phase | Scope | Gate |
|---|---|---|
| 1. Revenue curve in the engine | `Metric.REVENUE`, the value-weighted share and shrink in `_delay.py`, `CampaignTotal` over revenue, revenue rows logged to the ledger with `currency` and `events`. No contract or client change | Engine replay on GA360 (7 and 30 days) and GA4 (7 days), not the offline copy. Pass: on each cell, weighted error below "seen so far", sum ratio between 0.95 and 1.05, and 80% coverage between 75% and 85%. The numbers are compared with `2026-12-revenue-totals.md` in a new findings file |
| 2. Calibration in orders' worth | Size bands in orders' worth, no whole-number rounding, the offset of one order's worth | Same replay through the engine with calibration. Pass: every size band with at least 100 scored totals covers 70% to 90%, the band rule of `2026-11-campaign-totals.md`, and the overall rule of Phase 1 still holds |
| 3. Second business | Replay Phases 1 and 2 on a second shop's daily export with conversion value. Blocked until one exists (roadmap items 4 and 5) | The Phase 2 rule, unchanged, on the new data. A fail is reported and the surfaces stay off |
| 4. ROAS and the contract | `Metric.ROAS`, currency rules and reasons, `MoneyFigure`, `MoneyClaim`, the schema regenerated, the next contract minor | ROAS lo and hi equal revenue lo and hi over spend for every claim in the Phase 3 replay ledger. A campaign with zero spend, no value column, all-zero value or two currencies returns the named reason. `tests/test_contract.py` passes |
| 5. Clients | Overview and Campaign columns, the chart line, the inspector sentence, the terminal interface. Rust and TS clients read the new fields | `pnpm check:contract`, `cargo run -p gen-contract -- --check` and the client tests pass. A reader on the previous minor still parses every envelope |

Phases 1 and 2 log revenue claims to the ledger but show nothing, so the track record builds up on real exports while no unproven range is on screen. Phase 4 can be written while Phase 3 waits for data, but merges only after Phase 3 passes, unless the product owner decides otherwise (below).

Revenue change detection is not a phase here. It returns as its own issue once `two_term` has a second revenue dataset (`2026-12-revenue-noise.md`).

## Decisions for the product owner

- **The label.** Each platform reports value under its own attribution window: Amazon's "7 Day Total Sales" is not Meta's "Purchases conversion value". Recommendation: "Reported revenue" and "Reported ROAS", so nobody compares one platform's with another's (issue #72, question 1).
- **Whether value answers need a purchase column.** Meta's "Results" can mix objectives and is mapped to conversions when "Purchases" is missing (issue #72, question 3). Revenue itself does not depend on conversions, but the orders'-worth unit does. Recommendation: require a purchase-type conversion column for revenue, and say so in the reason.
- **Whether ROAS ships before revenue changes.** Recommendation: yes. ROAS adds no new prediction over the revenue totals, while revenue changes failed their rule.
- **Whether surfaces wait for a second business.** The research rule says yes. The alternative is to ship behind a "tested on one shop" flag. Recommendation: wait, and keep logging so the track record is ready.
- **Showing value per conversion.** It is cheap to show, but it is not average order value when conversions include unvalued actions. Recommendation: do not show it in v1.
- **Order against pacing.** Month-end pacing failed its criteria on Conjura (`2026-12-pacing-conjura.md`), and pacing revenue would reuse this curve. Recommendation: this work first.

## Not decided

- **A value-per-click prior** for revenue, the counterpart of the conversion rate prior. A later research question.
- **Spend that is restated later**, for example invalid-click credits. ROAS assumes spend is final when it is uploaded. Real exports with re-uploads will show whether it is.
- **Account ROAS**, which needs summed revenue ranges across campaigns.
