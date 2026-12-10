# Roadmap

Rewritten 24 Nov 2026 from the record in `docs/findings/` and `docs/design/`. Personal, non-commercial project.

## What the project is now

adperf began as a lab for studying ad performance from public datasets, scraped libraries and self-generated attention data. The work since then narrowed it. adperf is now an engine that takes a person's ad platform exports and answers four questions: where will each campaign land, which segment does better inside a campaign, what changed and is it real, and what should I do. It logs every answer and scores it later against what happened.

Its users run ads and export data: an in-house marketer, a small agency, an analyst. Their data arrives as daily or weekly exports with one or two breakdowns. How they use the product is in `docs/design/workflows.md`.

## Done

- **Data foundation.** DuckDB warehouse with `raw`, `staging` and `marts` schemas, a load log keyed on file checksum, a polite HTTP client, a source registry, and loaders for the public datasets. The CSV upload path maps Google Ads, Meta, TikTok and Amazon exports, in English and Japanese, onto one schema. Tokens live in the OS credential store.
- **Engine core.** A ledger of dated uploads, so any answer can be reproduced as of an earlier day. Delay-corrected campaign totals with 80% ranges, at 7 and 30 days. Segment ranking inside one campaign. Calibration by forecast age and cell size. The brief, with follow-up on approved recommendations. Change detection. The track record. Commands: `run`, `explain`, `brief`, `changes`, `track-record`, `capabilities`, `recommend approve` and `reject`. Design in `docs/design/engine-core.md`, with each reconciliation round.
- **Research rounds.** Sixteen findings files in `docs/findings/`. They cover the first pass on public data, campaign totals, delay horizons, calibration, segment defaults, thin segments, cost, the brief, change detection, and replays on Criteo and GA4. Each used a pass rule fixed before the run, and reports failures as plainly as passes.
- **CI.** GitHub Actions runs `ruff check`, `ruff format --check`, `mypy` and `pytest` on Python 3.12 and 3.15. Dependabot opens weekly updates.

## Next

Items 1 to 3 build on each other. Items 4 and 5 can start in parallel. Item 6 can start once PR #49 merges.

1. **The service and the JSON contract.** One local service owns the DuckDB file, and the terminal interface, the script commands and the app are all clients. Every command gains `--json`, and `upload` previews the mapping before it writes. Design in `docs/design/interface.md`. The service exists, and PR #49 closes its open gaps as contract 1.10.0.
2. **Pacing, reports and annotations.** Pacing forecasts to the end of the period. Reports export a period's totals, changes and decisions in plain sentences. Annotations let a person mark a date such as "budget doubled", so changes near it are explained first. These reuse the totals, the brief and change detection (`docs/design/workflows.md`).
3. **The app.** A prototype in HTML first, then the shipped app. The first screen, the platform and the name are open (see the decisions below).
4. **A real export.** The mapper has only seen synthetic files. One anonymised export from the product owner is needed. No public dataset stands in for it.
5. **Longer real data.** Criteo covers 30 days and GA4 one season. They cannot separate a weak change detector from a world where shifts do not persist, and the 30-day forecast learned late on GA4. A longer export retests both.
6. **Abnormal input.** Every entry point refuses bad input in one typed way, early, in words that name the fix. Twelve phases, each gated by the abnormal-input sweep's baseline list shrinking for its entry points. They are the baseline, the refusal type and upload reader (crashes), the upload level with explicit override (#65), the inputs and Python routes with the schema limits and clients (#68 items 1 to 3, two phases), the script commands (#66, #68 items 3 and 4, #71), retracting an upload (#65, two phases), ledger states and schema migration (two phases), the clients, then the lock. A retracted upload is one you mark as a mistake: adperf stops using it from that day on but keeps it on record, so earlier answers and scores stay as they were. Phase 1 starts after PR #49 merges, and each phase that changes the contract takes the next minor. Design and phase table in `docs/design/abnormal-input.md`.
7. **Revenue and ROAS (#72).** Revenue by day 7 and 30 on a value-weighted delay curve, and ROAS from it, in five phases; revenue changes stay off after failing their rule. Design in `docs/design/revenue.md`.

Open engine gaps, from `docs/design/engine-core.md`: segment click-rate ranges and change-detection ranges still under-cover on Criteo, and totals that expect under one event cannot reach 80% coverage. `_pooled_share_by_age` is still duplicated.

## The research rule

Nothing predictive or analytical runs on made-up data. A forecast, a ranking, a calibration or a detector is built and scored on real data: public datasets, or a real export. Synthetic files are allowed for tests of parsing and plumbing, and nowhere else. A result that holds on one dataset gets a second one before it ships, and a failed pass rule is reported with the failure stated.

## Dropped

The earlier plan had a phase for self-generated attention data (a video player experiment, a browser extension) and a phase for a toy game with rewarded ads. The record superseded both. The findings answer the attention and watch-time questions from public data (`2026-11-teads-watchtime.md`, `2026-11-who-when-where.md`), and the product moved to answering questions from a person's own exports. Public-API creative libraries, scraping and a connected-accounts layer were part of the old phases too. They are not scheduled. The scraping policy in `docs/scraping-policy.md` still holds if any returns.

## Decisions for the product owner

From `docs/design/workflows.md`, `docs/design/interface.md` and the findings.

- **The word for "final".** The 30-day forecast is labelled with a placeholder (`horizon_name`). The early number is 71% to 73% of the 30-day number on Criteo, so the two labels must differ.
- **30-day re-exports.** The 30-day forecast needs the same dates uploaded again at least 30 days after delivery. Should the product ask people to re-export, and when? With a 7-day upload window the 30-day forecast never runs.
- **Brief size.** The cap of five is a placeholder. On Criteo, precision was 96% at five, 90% at ten, and 86% (the uncapped rate) from twenty.
- **The follow-up assumption.** Follow-up now assumes an approved recommendation was carried out, and says what the move would have brought. Should it ask the person what they did?
- **Change detection cadence.** Does `ChangeDetection` run on every `adperf run`, or on demand as `adperf changes` does today? And on what schedule does a person review changes?
- **What "real" means.** "Beyond day noise" flags 31% of Criteo campaign-weeks and finds more shifts. "Beyond usual week-to-week variation" flags 22% and misses two thirds of traffic-confirmed shifts.
- **Short-history totals.** Show totals only after 14 matured days, or widen them earlier. Related: whether the track record judges cells that expect under one event, or shows them as "too small to range".
- **Segments in v1.** Most segment answers are too close to call. Does the Segments screen ship in v1?
- **The first screen.** Does the brief replace Overview as the first screen?
- **The platform.** Native SwiftUI needs a Mac to build and gives real Liquid Glass. Tauri runs on Windows and Mac with imitated glass.
- **The name.**

## Out of scope

Spend or performance for other advertisers' commercial ads outside the EU, any official API for Japanese commercial ads, LY/LINE/Kakao/Naver APIs (they need a company contract), scraping LinkedIn (its terms forbid it), and anything that requires getting past a login, a CAPTCHA or a bot challenge.

## Parked product ideas

Agreed in discussion on 11 Nov 2026. Not scheduled. Place them in the product flow
(data in, map, check, detect capabilities, model, explain, recommend,
self-correct).

- **LLM-assisted data cleaning.** The user connects their own LLM API key, and the app
  uses it to turn messy files into the common schema: guess column meanings, propose
  mappings, normalise labels and dates. It suggests and the user confirms; confirmed
  mappings are saved so the same format never needs the LLM again. The key stays with the
  user, so cost and data privacy are theirs to control.
