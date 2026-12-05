# How people use adperf: jobs, rituals and the research they still need

This document has two parts. The first reads the project's record (findings, design docs, commits) to say why adperf looks the way it does and where the evidence points next. The second designs how a person uses the product to manage and investigate their advertising, and names the research each workflow still needs.

## Part 1: what the record says

### The rule the project kept

From the first engine design onwards, every claim the product makes must be logged and later scored against what happened (`docs/design/engine-core.md`, Problem and Shape). Each research round has followed that rule. When a result held on one dataset, the next step was a second dataset: the GA4 replay was commissioned because "every claim about the engine rests on one dataset, Criteo" (`2026-11-ga4-replay.md`). When a number looked too good, it was rerun on more splits (`2026-11-who-when-where.md`). The project has repeatedly chosen honest uncertainty over more answers. The thin-segments work kept the thin share at 85% rather than ship pooling that made recommendations wrong 30% of the time (`2026-11-thin-segments.md`).

### What is settled

| Claim | Evidence | Status |
|---|---|---|
| Delay-corrected campaign totals beat "seen so far" with honest ranges | Criteo (6.2% vs 19.0% error, 78% coverage) and GA4 (7.7% vs 13.7%) | Holds on two datasets |
| The best ad depends on context and time, not demographics | Six datasets; KuaiRec and TaobaoAd nulls on demographics (`2026-11-who-when-where.md`) | Holds |
| Segment comparisons work on click rate inside one campaign; not on conversions | 28% thin vs 85%; per-segment picks +12% on click rate (`2026-11-segment-defaults.md`) | Holds on Criteo only |
| Cost changes the winner, mostly through campaign cheapness | `2026-11-cost.md` | Criteo only; cross-advertiser |

### Where the record converges on one gap: calibration

Three independent findings point at the same weakness. This is an inference from the record, not a statement any one finding makes.

1. The calibration scale is `log(x + 0.5)`, built for counts and "nearly inert for bias on rates" (`engine-core.md`, round two; `2026-11-thin-segments.md`).
2. One calibration setting per forecast age is too coarse: GA4 ranges over-cover small cells (92%) and are right for larger ones (78%) (`2026-11-ga4-replay.md`).
3. Segment click-rate ranges cover 69.5% against 80% on the merged engine (replay of `fbbec45`), and the campaign total covers 68.5% for totals of 26 to 100 conversions (`2026-11-campaign-totals.md`).

Every user-facing promise in `interface.md` ("80% range", the track record's honesty labels) depends on calibration. So calibration by metric type and cell size is the first research direction.

### What the record does not answer

- Whether real exports look like the fixtures. The mapper has only seen synthetic files (`engine-core.md` grounding; the interface doc lists upload preview as engine work).
- What a person does with an answer. No finding measures whether acting on a recommendation helped. The engine logs decisions (`engine.decisions`) but never scores them.
- How many recommendations a person can act on. The merged engine produced 6,885 in 31 days on Criteo (replay of `fbbec45`), about 220 a day. Nothing ranks them.
- Why something changed. Every analysis answers "where will this land". None answers "what moved since last week, and is it real".
- `docs/roadmap.md` still describes phases (attention data, a toy game) that the work has moved past. That is a gap in the record itself.

## Part 2: how people use it

### Who and when

The user is anyone running ads who exports data: an in-house marketer, a small agency, an analyst. The research says their data arrives as daily or weekly exports with one or two breakdowns (`engine-core.md`, task). Their time with the tool is short and periodic.

### Two shapes

**Shape A: the dashboard.** The person opens Overview and pulls: scans campaigns, opens segments, reads recommendations. This is what `interface.md` and the prototype implement today.

**Shape B: the brief.** After each upload the engine writes a short, ranked brief. It holds at most five items, each one a decision or a change worth knowing about, ordered by the low end of its effect range, then confidence. Everything else stays one click away in the Shape A screens.

**Pick: Shape B on top of Shape A.** The deciding evidence is the 220 recommendations a day. A pull-only dashboard leaves the triage to the person, and the record shows they would face hundreds of mostly-thin items. The brief has one owner for "what deserves attention" (the engine, scored like any forecast). The screens stay the one way to look anything up. This adds one surface, the brief, and no second way to do an existing task.

### The rituals

| Ritual | When | The question | What the engine must provide | Exists? |
|---|---|---|---|---|
| **Daily glance** | After each upload, under a minute | Is anything off, and where will this end up? | The brief: campaign totals with ranges, at most five ranked items | Totals yes; ranking no |
| **Weekly review** | Once a week, 15 minutes | What changed, why, and what should I change? | Change decomposition between weeks with a noise floor; ranked recommendations | No |
| **Investigate** | When a number surprises them | Why did this move? Is it real? | Drill from a total to campaign, day, segment; "this is within normal variation" vs "this is a real shift" | Drill-down partly (Why inspector); real-vs-noise no |
| **Decide** | When a recommendation is shown | Should I act on this? | One recommendation with the gap visible and its expected effect | Yes, without effect size |
| **Follow up** | 1 to 2 weeks after a decision | Did the change I made help? | Score approved recommendations against what happened next | No |
| **Trust check** | Occasionally | Can I believe these ranges? | Track record by forecast kind and cell size | Partly; not by cell size |
| **Report** | Monthly, or for a client | What do I tell my boss or client? | An export of the period's totals, changes and decisions with plain sentences | No |
| **Plan** | Monthly | Where will the month land if nothing changes? | Pacing: forecast to the end of the period | No (only 7 and 30 days after delivery) |

### Workflow details

1. **The brief ranks by the low end of the effect range, then confidence.** An item's score is the low end of the 80% range on its expected change in conversions or cost (from the forecast), clipped at zero. Ties go to the item whose gap over the alternative is more standard deviations wide. Items too thin or too close never enter. The cap is five, and the brief says how many more were held back.
2. **Investigation is a path, not a screen.** Total, then the campaign that moved, then the day or segment that moved it. Each step shows "within normal variation" or "a real shift" from the same ranges the forecasts use. The inspector stays the "why" surface.
3. **Follow-up closes the loop on decisions.** An approved recommendation becomes a prediction: "favouring Video B on mobile should raise click rate from 1.7% to about 2.1%". It is scored like any other, and its result appears in the brief and the track record. This is self-correction for advice, not just forecasts.
4. **Annotations.** A person can mark a date ("budget doubled", "site outage"). Changes near an annotation are explained by it first, and the engine does not recommend against a change the person made on purpose.

## The next work, in order

Each item can be settled by experiment on the replays, so each is a research task with a pass rule fixed before running.

1. **Calibration by metric type and cell size.** A logit or rate-aware scale for rates, and strata by cell size. Pass: segment click-rate coverage and campaign-total coverage within 75 to 85% on Criteo and GA4, in every size band with enough forecasts.
2. **Ranked brief and decision follow-up.** Rank recommendations by the low end of their effect range, then confidence, and cap them. Score approved recommendations in the replay by simulating the decision. Pass: precision of the top five per day well above the uncapped list, and a measured effect for followed advice.
3. **Change detection for the weekly review.** Decompose a week-over-week change in a campaign's total into campaigns, days and segments, with a noise floor from the forecast ranges. Pass: on replays with injected shifts of known size, real shifts are flagged and unchanged weeks mostly are not, at a stated false-alarm rate.
4. **A real export.** Needs one anonymised export from the product owner. No public dataset stands in for it.
5. **Pacing to period end, reporting, annotations.** Build after 1 to 3, since they reuse those parts.

## Decisions for the product owner

- Whether the brief replaces Overview as the first screen.
- The cap on brief items (five is a proposal).
- Whether follow-up asks the person what they actually did, or assumes an approved recommendation was carried out.
- Rewriting `docs/roadmap.md` around these rituals.
