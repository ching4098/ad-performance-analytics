# Graph Report - client-crate  (2026-12-07)

## Corpus Check
- 309 files · ~276,393 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 23 file(s) not represented in the graph (top: .csv 9, (none) 8, .example 1)

## Summary
- 4537 nodes · 12146 edges · 222 communities (181 shown, 41 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 1256 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `efb7910f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- Brief.tsx
- numpy
- contract.ts
- mapping.py
- test_cli_client.py
- _answers.py
- Build on authorized and first-party ad data
- calibration_bakeoff.py
- columns
- columns
- columns
- columns
- columns
- _ingest.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- _changes.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- pandas
- config.py
- adperf
- test_engine.py
- test_changes.py
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- _types.py
- staging.stg_criteo_attribution
- CLAUDE.md
- research/README.md
- adperf
- test_screens.py
- staging.stg_ga4_events
- staging.stg_kuairec_watch
- stg_lambda_memorability.sql
- staging.stg_teads_watchtime
- staging.stg_upload_delivery
- stg_uplift_hillstrom.sql
- stg_uplift_lenta.sql
- day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _say.py
- state.rs
- json
- ConversionError
- hte.py
- changes.py
- Client
- duckdb
- _segments.py
- load_parquet
- test_upload_preview.py
- with
- Done
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- engine/__init__.py
- api.ts
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- AdperfContract
- adperf desktop prototype
- devDependencies
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- adperf/__init__.py
- service.rs
- Honest ranges for segment click rate and change detection (24 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- get_source
- Metric
- correct
- app_fixtures.py
- ctr_baseline.py
- .run
- brief_eval.py
- Campaign.tsx
- contract.rs
- client.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- Pick
- StartupView.tsx
- test_service.py
- adperf interface: CLI and desktop app
- serve-smoke
- Public data to fill adperf's gaps (2026-11-24)
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- Settings
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- startup.rs
- Analysis
- ranking_holdout.py
- Upworthy
- PoliteClient
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app
- routes.py
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- route.rs
- App.tsx
- test_calibration.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- connect
- SkliftUplift
- types.py
- contract_fixtures.rs
- test_app_fixtures.py
- src-tauri/src/lib.rs
- math
- shared.tsx
- App screen routes: home, campaign, segments
- Failure
- README.md
- FakeBigQuery
- test_unmet.py
- conftest.py
- Envelope
- Overview.tsx
- secrets.py
- Running
- The local service
- upload.rs
- schema.py
- Launched
- gen-contract/src/main.rs
- format.ts
- test_no_comments.py
- Record.tsx
- tauri.conf.json
- compilerOptions
- First pass on the public datasets (10 Nov 2026)
- served_empty
- The JSON contract
- state.py
- _ledger.py
- LedgerChangedReason
- delay_horizons.py
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- LedgerInUse
- serve_smoke.py
- gen-contract.mjs
- run_build
- _files.py
- Overrides
- Service
- app-checks
- scripts
- default.json
- adperf desktop app
- Data.tsx
- Estimate
- changes
- with
- adperf-app
- _Older
- package.json
- steps
- dependencies
- Shared
- strategy
- permissions
- on
- .__init__
- docker-test.sh
- NothingScored
- io
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- Handler
- check.sh script
- ForecastClaimNumber
- UnclearWhy
- CalibratedState
- _utf8_output
- serve_cmd
- FinishedJobState
- IssueCode
- PickVerdict
- ReasonCode
- Rejection
- SourceError
- test_rules_src.py
- EstimatedFlagsItem
- RankedClaimFlagsItem
- FigureMetric
- ForecastClaimMetric
- RankedClaimMetric
- SegmentCutMetric
- HonestyCode
- JobState
- duckdb
- test_upworthy.py
- UploadPlatform
- @vitejs/plugin-react
- typescript@7.0.2
- gen-contract

## God Nodes (most connected - your core abstractions)
1. `day()` - 106 edges
2. `Envelope` - 95 edges
3. `ConversionError` - 95 edges
4. `Wire` - 73 edges
5. `SourceError` - 69 edges
6. `Service` - 67 edges
7. `ingest_day()` - 56 edges
8. `Estimate` - 55 edges
9. `connect_ledger()` - 55 edges
10. `AdperfContract` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Reconciliation notes` --references--> `ScorecardRow`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_types.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Limits` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_delay.py

## Import Cycles
- 1-file cycle: `app/crates/adperf-client/src/service.rs -> app/crates/adperf-client/src/service.rs`
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/teads_watchtime.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga360_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/open_bandit.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/sklift_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upworthy.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/conjura_mmm.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upload_csv.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga4_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_attribution.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/meta_ad_library.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (222 total, 41 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.26
Nodes (15): all_sources(), Capability, register(), Route, Source, ConjuraMmm, CriteoAttribution, CriteoUplift (+7 more)

### Community 1 - "Brief.tsx"
Cohesion: 0.08
Nodes (32): BriefPayload, FollowUp, Pick, Say, SegmentRef, BriefAnswer, decide(), Decided (+24 more)

### Community 2 - "numpy"
Cohesion: 0.11
Nodes (25): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+17 more)

### Community 3 - "contract.ts"
Cohesion: 0.03
Nodes (58): AdperfContract, AvailableGroup, Calibrated, Calibration, CapabilitiesPayload, ChangeTotals, Clear, Confidence (+50 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (39): read(), _decode(), detect_platform(), _empty_frame(), _header_keys(), HeaderMatch, load_mapping(), map_export() (+31 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.20
Nodes (27): _cli(), _grown(), history(), hold_ledger(), held(), later_minor(), request(), start_service() (+19 more)

### Community 6 - "_answers.py"
Cohesion: 0.14
Nodes (40): The answer cache (6 Dec 2026), Layout, Answer, SegmentsPayload, _analyses(), _analysis_names(), answer(), answer_brief() (+32 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "calibration_bakeoff.py"
Cohesion: 0.16
Nodes (25): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+17 more)

### Community 9 - "columns"
Cohesion: 0.08
Nodes (23): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+15 more)

### Community 10 - "columns"
Cohesion: 0.06
Nodes (33): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+25 more)

### Community 11 - "columns"
Cohesion: 0.07
Nodes (27): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+19 more)

### Community 12 - "columns"
Cohesion: 0.07
Nodes (28): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+20 more)

### Community 13 - "columns"
Cohesion: 0.07
Nodes (26): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+18 more)

### Community 14 - "_ingest.py"
Cohesion: 0.18
Nodes (18): Versions, Shape, Structure (Nov 2026), detect(), _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded() (+10 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "_changes.py"
Cohesion: 0.19
Nodes (15): Reconciliation notes, _by_day(), _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season() (+7 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "pandas"
Cohesion: 0.18
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "config.py"
Cohesion: 0.08
Nodes (10): EventsPayload, JobChanged, LedgerChanged, EventLog, JobRecord, Jobs, Stopping, failed() (+2 more)

### Community 22 - "adperf"
Cohesion: 0.10
Nodes (20): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+12 more)

### Community 23 - "test_engine.py"
Cohesion: 0.11
Nodes (37): explain_data(), day(), _answers(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell(), _run_days() (+29 more)

### Community 24 - "test_changes.py"
Cohesion: 0.12
Nodes (29): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign() (+21 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "_types.py"
Cohesion: 0.15
Nodes (28): Reconciliation notes, Reconciliation notes (deviations from engine-core.md), The calibration defect (change-detection next-window ranges), Reconciliation notes, Method, call_of(), moved(), summarise() (+20 more)

### Community 38 - "test_screens.py"
Cohesion: 0.19
Nodes (22): Unclear, Campaign, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast() (+14 more)

### Community 46 - "day"
Cohesion: 0.11
Nodes (24): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+16 more)

### Community 52 - "_say.py"
Cohesion: 0.14
Nodes (31): NextStep, Say, _again(), brief_notes(), change_headline(), change_path(), change_pct(), change_summary() (+23 more)

### Community 53 - "state.rs"
Cohesion: 0.09
Nodes (31): broken_service_json_is_none(), Case, digest_matches_python_for_every_fixture_path(), DirCase, empty_local_app_data_falls_back_to_the_profile(), family(), FILE, Fixture (+23 more)

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "ConversionError"
Cohesion: 0.02
Nodes (55): AvailableGroupKind, Available, AvailableGroupWhat, Answers, Forecasts, ClearState, Clear, ComputingState (+47 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "Client"
Cohesion: 0.13
Nodes (32): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+24 more)

### Community 59 - "duckdb"
Cohesion: 0.19
Nodes (14): family(), judge(), main(), scored(), summary(), estimates(), evaluate(), main() (+6 more)

### Community 60 - "_segments.py"
Cohesion: 0.09
Nodes (35): Ranking noise (6 Dec 2026), Capability, CutProfile, DataProfile, has(), check(), min_events(), check() (+27 more)

### Community 61 - "load_parquet"
Cohesion: 0.16
Nodes (12): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), table_exists() (+4 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "with"
Cohesion: 0.06
Nodes (39): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+31 more)

### Community 64 - "Done"
Cohesion: 0.25
Nodes (14): Done, drop(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping(), slow(), test_a_running_job_keeps_the_service_from_idling() (+6 more)

### Community 65 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "engine/__init__.py"
Cohesion: 0.12
Nodes (32): Reason, Change, ChangeReport, changes(), ensure_schema(), snapshot(), DatedRows, decide() (+24 more)

### Community 67 - "api.ts"
Cohesion: 0.05
Nodes (59): Computing, Empty, EnvelopeUploadPreview, Failed, Issue, Job, StaleAnswer, UploadPreview (+51 more)

### Community 68 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 69 - "test_brief.py"
Cohesion: 0.23
Nodes (10): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(), test_rejected_advice_is_not_shown_again(), test_the_brief_covers_every_recommendation_the_run_made() (+2 more)

### Community 70 - "synthetic.py"
Cohesion: 0.13
Nodes (22): day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_engine_commands() (+14 more)

### Community 72 - "AdperfContract"
Cohesion: 0.06
Nodes (79): AdperfContract, BriefPayload, CampaignPayload, CapabilitiesPayload, ChangesPayload, Computing, Empty, EventsPayload (+71 more)

### Community 73 - "adperf desktop prototype"
Cohesion: 0.40
Nodes (4): adperf desktop prototype, Controls (the dark bar at the top, not part of the app), What it does not test, What to try

### Community 74 - "devDependencies"
Cohesion: 0.15
Nodes (13): devDependencies, happy-dom@21.0.4, @testing-library/dom@10.4.2, @testing-library/react@16.3.3, @types/react@19.3.3, @types/react-dom@19.3.0, vite@8.4.1, vitest@5.1.2 (+5 more)

### Community 76 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.09
Nodes (36): Method, Reconciliation notes, main(), add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size() (+28 more)

### Community 79 - "service.rs"
Cohesion: 0.08
Nodes (24): a_closed_port_is_stale(), a_wrong_token_is_foreign_not_up(), agent(), CallError, NotRunning, Unreachable, Unreadable, FakeService (+16 more)

### Community 80 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.09
Nodes (24): TokenBucket, test_numpy_logit_recovers_coefficients(), _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all() (+16 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "get_source"
Cohesion: 0.10
Nodes (35): get_source(), criteo_tsv(), criteo_tsv_gz(), criteo_zip(), install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse() (+27 more)

### Community 85 - "Metric"
Cohesion: 0.06
Nodes (44): Answer, Calibration after the whole-number snap (6 Dec 2026), Change detection on GA360, Criteo before and after, GA360 before and after, Real numbers against the offline ones, Reproduce, The rule (+36 more)

### Community 86 - "correct"
Cohesion: 0.05
Nodes (46): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Calibration after the snap (6 Dec 2026), Calibration bias on all-zero strata (6 Dec 2026), Count ranges read as whole counts (6 Dec 2026), Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026) (+38 more)

### Community 87 - "app_fixtures.py"
Cohesion: 0.13
Nodes (22): approve_top_two(), big_c4(), breakdown_only(), build(), build_all(), Case, decision_reply(), fetch() (+14 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - ".run"
Cohesion: 0.16
Nodes (15): Third and fourth rounds (23 to 24 Nov 2026), Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits, What changed, _delay_history(), _delay_point() (+7 more)

### Community 90 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Campaign.tsx"
Cohesion: 0.06
Nodes (62): CampaignPayload, CampaignRow, ChangesPayload, DaysGroup, Driver, EnvelopeCampaignPayload, Estimated, HomePayload (+54 more)

### Community 92 - "contract.rs"
Cohesion: 0.08
Nodes (59): AnalysisRef, AvailableGroup, AvailableGroupClaimsItem, ForecastClaim, RankedClaim, BriefPayload, CampaignPayload, CampaignRow (+51 more)

### Community 93 - "client.py"
Cohesion: 0.20
Nodes (10): RunPayload, test_the_remote_client_raises_the_engines_error_for_an_empty_answer(), _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_a_writer_still_rejects_a_field_the_contract_does_not_define() (+2 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "Pick"
Cohesion: 0.11
Nodes (23): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+15 more)

### Community 97 - "StartupView.tsx"
Cohesion: 0.26
Nodes (11): Failure, Material, Startup, Step, details(), Heading(), Starting(), StartupView() (+3 more)

### Community 98 - "test_service.py"
Cohesion: 0.12
Nodes (23): _adperf(), _dead_pid(), engine_ledger(), _icacls_names(), _record(), _serve(), _service_env(), _stop_and_reap() (+15 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.12
Nodes (16): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+8 more)

### Community 100 - "serve-smoke"
Cohesion: 0.11
Nodes (23): context, dockerfile, target, build, command, image, read_only, tmpfs (+15 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "Settings"
Cohesion: 0.13
Nodes (10): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, Package (+2 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+5 more)

### Community 107 - "connect_ledger"
Cohesion: 0.11
Nodes (27): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Design, Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows() (+19 more)

### Community 108 - "startup.rs"
Cohesion: 0.10
Nodes (30): a_live_service_goes_straight_to_running_without_launching(), a_missing_file_launches_then_opens_then_runs(), a_missing_program_fails_with_engine_missing(), a_newer_major_contract_is_a_mismatch_and_not_running(), a_second_service_on_the_ledger_is_data_in_use(), a_stale_file_is_replaced_by_a_launch(), Alive, an_engine_that_never_writes_service_json_times_out() (+22 more)

### Community 109 - "Analysis"
Cohesion: 0.07
Nodes (21): Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon, Results: run time (+13 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "Upworthy"
Cohesion: 0.38
Nodes (3): packages_to_parquet(), _truthy(), Upworthy

### Community 112 - "PoliteClient"
Cohesion: 0.09
Nodes (9): Rules, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+1 more)

### Community 113 - "cli.py"
Cohesion: 0.10
Nodes (27): choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), capabilities_cmd(), changes_cmd(), _confirmed(), _day() (+19 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app"
Cohesion: 0.22
Nodes (9): defaults, if, name, needs, runs-on, timeout-minutes, run, app (+1 more)

### Community 116 - "routes.py"
Cohesion: 0.10
Nodes (40): state_cases(), job(), wrap(), Computing, JobsPayload, StaleAnswer, _answer(), Body (+32 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "route.rs"
Cohesion: 0.06
Nodes (35): a_decision_becomes_the_body_the_service_takes(), a_decision_cannot_carry_a_path_or_extra_fields(), a_decision_needs_a_clean_id(), a_decision_note_is_capped_and_plain(), a_decision_takes_only_approved_or_rejected(), Day, day(), Decision (+27 more)

### Community 120 - "App.tsx"
Cohesion: 0.09
Nodes (43): beginStartup(), call(), discardUpload(), loadJob(), onStartup(), startupState(), windowMaterial(), App() (+35 more)

### Community 121 - "test_calibration.py"
Cohesion: 0.13
Nodes (23): Why the bias is the total ratio, _calibrated_predictions(), _few_campaigns_convert_export(), _is_whole(), _many_small_campaigns_export(), _run(), _skewed_small_campaigns_export(), test_a_baseline_missing_from_some_forecasts_is_left_out_of_the_scorecard() (+15 more)

### Community 122 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 123 - "connect"
Cohesion: 0.22
Nodes (6): The ledger is its own file (6 Dec 2026), build(), init(), query(), connect(), init_warehouse()

### Community 124 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "types.py"
Cohesion: 0.06
Nodes (89): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _job(), _run() (+81 more)

### Community 126 - "contract_fixtures.rs"
Cohesion: 0.40
Nodes (7): a_finished_job_keeps_its_result(), a_reply_missing_a_required_field_is_refused(), every_committed_fixture_parses_and_writes_back_unchanged(), fixtures(), readers_ignore_fields_they_do_not_know(), the_job_states_and_the_empty_state_land_on_their_own_types(), variant()

### Community 127 - "test_app_fixtures.py"
Cohesion: 0.12
Nodes (10): built(), committed(), same_payload(), test_payloads_differing_only_in_the_last_float_digit_are_the_same(), test_the_committed_export_csvs_are_what_the_script_writes(), test_the_committed_state_fixtures_are_what_the_contract_models_write(), test_the_committed_upload_fixtures_are_what_the_real_service_serves_now(), test_the_committed_web_fixtures_are_what_the_real_service_serves_now() (+2 more)

### Community 128 - "src-tauri/src/lib.rs"
Cohesion: 0.08
Nodes (25): HandleError, NotPreviewed, UnknownHandle, apply_material(), blocking_fetch(), call(), CALL_TIMEOUT, choose_export() (+17 more)

### Community 129 - "math"
Cohesion: 0.14
Nodes (26): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+18 more)

### Community 130 - "shared.tsx"
Cohesion: 0.09
Nodes (28): EnvelopeExplainPayload, ExplainPayload, Reason, Subject, Answer, ExplainAnswer, isCallError(), parseExplain() (+20 more)

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "Failure"
Cohesion: 0.22
Nodes (9): major(), major_reads_the_first_number(), contract_ok(), Failure, ContractMismatch, DataInUse, EngineExited, EngineMissing (+1 more)

### Community 133 - "README.md"
Cohesion: 0.20
Nodes (6): Attribution, Column notes, Data sources, Excluded sources, Japan, Scraping policy

### Community 134 - "FakeBigQuery"
Cohesion: 0.11
Nodes (8): case(), digest_of(), main(), state_dir_for(), bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.23
Nodes (8): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse(), make()

### Community 137 - "Envelope"
Cohesion: 0.08
Nodes (23): Version rule, Backend, _has_result(), _is_empty(), Local, LocalUpload, _refusal_text(), Remote (+15 more)

### Community 138 - "Overview.tsx"
Cohesion: 0.07
Nodes (23): EnvelopeBriefPayload, EnvelopeChangesPayload, EnvelopeHomePayload, @testing-library/jest-dom@8.0.0, ChangesAnswer, HomeAnswer, parseBrief(), parseChanges() (+15 more)

### Community 139 - "secrets.py"
Cohesion: 0.37
Nodes (10): secret_set(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 140 - "Running"
Cohesion: 0.29
Nodes (3): last_error_line(), Running, the_last_error_line_is_read_from_the_log()

### Community 141 - "The local service"
Cohesion: 0.29
Nodes (7): Auth model, Concurrency, Routes, Run it, The local service, The three screens are slices of the run, with their own cache keys, Threat model

### Community 142 - "upload.rs"
Cohesion: 0.09
Nodes (36): a_csv_file_is_accepted_with_its_canonical_path(), a_directory_is_refused_even_when_named_like_a_csv(), a_file_over_the_cap_is_refused_and_one_at_the_cap_is_not(), a_handle_the_shell_never_issued_names_nothing(), a_late_reply_to_an_older_preview_cannot_replace_the_newer_upload_id(), a_missing_file_is_refused(), a_new_preview_clears_the_old_upload_id_until_the_service_answers(), a_path_with_a_parent_segment_is_refused_before_it_is_read() (+28 more)

### Community 143 - "schema.py"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 144 - "Launched"
Cohesion: 0.09
Nodes (8): Brings, Dies, Gone, Launched, Launcher, Missing, Never, ServeProcess

### Community 145 - "gen-contract/src/main.rs"
Cohesion: 0.20
Nodes (7): drop_title(), generate(), HEADER, main(), names_a_finished_job(), rustfmt(), tolerate_unknown_fields()

### Community 146 - "format.ts"
Cohesion: 0.10
Nodes (24): EnvelopeSegmentsPayload, SegmentCut, SegmentsPayload, parseSegments(), SegmentsAnswer, cents, Metric, METRIC_NAMES (+16 more)

### Community 147 - "test_no_comments.py"
Cohesion: 0.17
Nodes (15): _app_files(), app_violations(), c_style_comments(), _is_cli_command(), other_violations(), _python_files(), shell_comments(), test_app_code_carries_no_comments() (+7 more)

### Community 148 - "Record.tsx"
Cohesion: 0.13
Nodes (23): AnalysisRef, EnvelopeTrackRecordPayload, TrackRecordPayload, TrackRecordRow, parseTrackRecord(), TrackRecordAnswer, onePercent(), wholePercent() (+15 more)

### Community 149 - "tauri.conf.json"
Cohesion: 0.11
Nodes (17): app, security, windows, build, beforeBuildCommand, beforeDevCommand, devUrl, frontendDist (+9 more)

### Community 150 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, noFallthroughCasesInSwitch (+9 more)

### Community 151 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 152 - "served_empty"
Cohesion: 0.29
Nodes (5): cli_state(), foreign_port(), served_empty(), silent_port(), test_the_raw_upload_route_defaults_to_auto_and_the_fallback_is_not_called_detected()

### Community 153 - "The JSON contract"
Cohesion: 0.33
Nodes (5): No nulls, One row per analysis, every reason inside, Regenerate the schema, The JSON contract, Who writes sentences

### Community 154 - "state.py"
Cohesion: 0.23
Nodes (10): only_the_user(), only_the_user_on_windows(), pid_alive(), _principals(), secure_dir(), ServiceInfo, state_dir(), StateError (+2 more)

### Community 155 - "_ledger.py"
Cohesion: 0.11
Nodes (31): Next implementation step, Synthesis decision, profile(), append_upload(), campaign_accounts(), _count(), _cut_cte(), decisions() (+23 more)

### Community 156 - "LedgerChangedReason"
Cohesion: 0.10
Nodes (13): EventsPayloadEventsItem, JobChanged, LedgerChanged, JobChanged, JobChangedKind, JobChanged, LedgerChanged, LedgerChangedKind (+5 more)

### Community 157 - "delay_horizons.py"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 158 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 159 - "LedgerInUse"
Cohesion: 0.40
Nodes (4): _ledger_held(), _reportable(), _startup_failed(), LedgerInUse

### Community 160 - "serve_smoke.py"
Cohesion: 0.27
Nodes (9): fetch(), main(), probe(), seed(), settle(), wait_for_info(), raw_get(), settle() (+1 more)

### Community 161 - "gen-contract.mjs"
Cohesion: 0.17
Nodes (7): json-schema-to-typescript@16.0.0, here, outPath, schema, schemaPath, text, json-schema-to-typescript

### Community 162 - "run_build"
Cohesion: 0.10
Nodes (22): Download routes, _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, QueryJobConfig (+14 more)

### Community 163 - "_files.py"
Cohesion: 0.15
Nodes (9): safe_part(), csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of(), hf_headers(), HfHubSource (+1 more)

### Community 164 - "Overrides"
Cohesion: 0.40
Nodes (3): DimensionName, Header, Overrides

### Community 165 - "Service"
Cohesion: 0.16
Nodes (13): get_settings(), _refuse_stopping(), Service, _fresh_ledger(), start(), test_an_empty_ledger_through_the_service_prints_the_same_sentence_and_exits_the_same(), test_an_empty_ledger_with_json_through_the_service_fails_the_same_way(), test_an_upload_commit_read_after_the_result_expired_prints_what_the_in_process_cli_prints() (+5 more)

### Community 166 - "app-checks"
Cohesion: 0.18
Nodes (10): if, name, needs, runs-on, concurrency, cancel-in-progress, group, jobs (+2 more)

### Community 167 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, check:contract, dev, gen:contract, tauri, test, typecheck

### Community 168 - "default.json"
Cohesion: 0.33
Nodes (5): description, identifier, permissions, $schema, windows

### Community 169 - "adperf desktop app"
Cohesion: 0.40
Nodes (4): adperf desktop app, Checks, Follow-ups, Run

### Community 170 - "Data.tsx"
Cohesion: 0.20
Nodes (10): CapabilityRow, EnvelopeCapabilitiesPayload, parseReadiness(), ReadinessAnswer, Capability(), DataScreenProps, DataView(), loadReadiness() (+2 more)

### Community 171 - "Estimate"
Cohesion: 0.14
Nodes (18): Answer, Checks on the numbers, Startup and imports, Time split per answer kind, Top 10 Python functions by self time, Verdict on a Rust port, What to do instead, What was measured (+10 more)

### Community 172 - "changes"
Cohesion: 0.25
Nodes (8): name, outputs, runs-on, steps, changes, app, id, uses

### Community 175 - "with"
Cohesion: 0.25
Nodes (8): with, cache, cache-dependency-path, components, filters, node-version, package_json_file, workspaces

### Community 178 - "package.json"
Cohesion: 0.17
Nodes (11): @tauri-apps/cli@2.13.0, @types/node@26.6.11, engines, node, name, packageManager, private, type (+3 more)

### Community 179 - "steps"
Cohesion: 0.40
Nodes (6): steps, steps, if, name, run, working-directory

### Community 181 - "dependencies"
Cohesion: 0.29
Nodes (7): dependencies, react@19.3.1, react-dom@19.3.1, @tauri-apps/api@2.13.0, @tauri-apps/plugin-os@2.4.0, @tauri-apps/api, @tauri-apps/plugin-os

### Community 182 - "Shared"
Cohesion: 0.13
Nodes (10): begin_startup(), discard_upload(), Idle, Material, material(), Glass, Mica, None (+2 more)

### Community 183 - "strategy"
Cohesion: 0.50
Nodes (4): strategy, os, fail-fast, matrix

### Community 184 - "permissions"
Cohesion: 0.50
Nodes (4): permissions, permissions, contents, pull-requests

### Community 185 - "on"
Cohesion: 0.50
Nodes (4): on, pull_request, push, branches

### Community 188 - "NothingScored"
Cohesion: 0.15
Nodes (12): NothingScored, NothingScoredKind, NothingScored, Scored, ScoredKind, Scored, TrackRecordPayloadByMadeAt, NothingScored (+4 more)

### Community 189 - "io"
Cohesion: 0.33
Nodes (5): export_csv(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), test_zip_members_cannot_escape_the_destination()

### Community 190 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 191 - "Handler"
Cohesion: 0.16
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 192 - "check.sh script"
Cohesion: 0.83
Nodes (3): run(), check.sh script, skip()

### Community 193 - "ForecastClaimNumber"
Cohesion: 0.15
Nodes (13): CapabilityRowAvailability, Supported, Unavailable, ForecastClaimNumber, Estimated, Settled, Unavailable, Settled (+5 more)

### Community 194 - "UnclearWhy"
Cohesion: 0.14
Nodes (11): Clear, SegmentCutLead, Clear, Unclear, Unclear, UnclearState, Unclear, UnclearWhy (+3 more)

### Community 196 - "CalibratedState"
Cohesion: 0.14
Nodes (10): Calibrated, CalibratedState, Calibrated, Calibration, ExplainPayloadTrackRecord, Calibrated, NoRecord, NoRecord (+2 more)

### Community 198 - "serve_cmd"
Cohesion: 0.23
Nodes (10): serve_cmd(), service_status(), service_stop(), HelloPayload, Probe, probe(), stop(), info_path() (+2 more)

### Community 199 - "FinishedJobState"
Cohesion: 0.12
Nodes (10): FinishedJob, FinishedJobKind, CommitUpload, Decide, Recompute, FinishedJobState, Done, Failed (+2 more)

### Community 200 - "IssueCode"
Cohesion: 0.14
Nodes (11): IssueCode, BackfillDrift, CutMismatch, DateGaps, DroppedRows, ImpossibleCounts, MixedCurrency, RestatedDown (+3 more)

### Community 201 - "PickVerdict"
Cohesion: 0.13
Nodes (8): PickVerdict, Approved, Pending, Rejected, RecVerdict, Approved, Pending, Rejected

### Community 202 - "ReasonCode"
Cohesion: 0.14
Nodes (11): ReasonCode, MetricSubstituted, MissingColumn, NeedsRestatedHistory, NeedsSegment, NoCut, NoUploads, SingleUpload (+3 more)

### Community 203 - "Rejection"
Cohesion: 0.15
Nodes (13): a_dropped_file_is_reported_as_a_handle_or_a_reason(), Dropped, Chosen, Rejected, Rejection, Missing, NotAFile, ParentSegment (+5 more)

### Community 204 - "SourceError"
Cohesion: 0.14
Nodes (8): SourceError, _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials(), _days()

### Community 205 - "test_rules_src.py"
Cohesion: 0.24
Nodes (7): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only()

### Community 209 - "EstimatedFlagsItem"
Cohesion: 0.20
Nodes (7): EstimatedFlagsItem, Final, Immature, NoOwnCurve, NoSeasonPrecedent, Thin, Uncalibrated

### Community 210 - "RankedClaimFlagsItem"
Cohesion: 0.20
Nodes (7): RankedClaimFlagsItem, Final, Immature, NoOwnCurve, NoSeasonPrecedent, Thin, Uncalibrated

### Community 214 - "FigureMetric"
Cohesion: 0.22
Nodes (6): FigureMetric, Clicks, Conversions, Cpa, Ctr, Cvr

### Community 215 - "ForecastClaimMetric"
Cohesion: 0.22
Nodes (6): ForecastClaimMetric, Clicks, Conversions, Cpa, Ctr, Cvr

### Community 216 - "RankedClaimMetric"
Cohesion: 0.22
Nodes (6): RankedClaimMetric, Clicks, Conversions, Cpa, Ctr, Cvr

### Community 217 - "SegmentCutMetric"
Cohesion: 0.22
Nodes (6): SegmentCutMetric, Clicks, Conversions, Cpa, Ctr, Cvr

### Community 219 - "HonestyCode"
Cohesion: 0.25
Nodes (5): HonestyCode, AboutRight, TooFewToJudge, TooNarrow, TooWide

### Community 220 - "JobState"
Cohesion: 0.25
Nodes (5): JobState, Done, Failed, Queued, Running

### Community 221 - "duckdb"
Cohesion: 0.14
Nodes (19): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+11 more)

### Community 223 - "test_upworthy.py"
Cohesion: 0.36
Nodes (5): _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(), test_fixture_undeployed_header_lands_with_the_same_columns()

### Community 224 - "UploadPlatform"
Cohesion: 0.29
Nodes (7): UploadPlatform, Amazon, Auto, Generic, GoogleAds, Meta, Tiktok

## Knowledge Gaps
- **225 isolated node(s):** `ContractMismatch`, `DataInUse`, `EngineExited`, `EngineMissing`, `TimedOut` (+220 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1402 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `day()` connect `test_engine.py` to `serve_smoke.py`, `Done`, `test_service.py`, `test_brief.py`, `synthetic.py`, `test_cli_client.py`, `test_screens.py`, `conftest.py`, `connect_ledger`, `day`, `_Older`, `app_fixtures.py`, `test_changes.py`, `test_calibration.py`, `Client`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Are the 62 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 62 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ContractMismatch`, `DataInUse`, `EngineExited` to the rest of the system?**
  _225 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Brief.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.08408408408408409 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `pathlib`, `test_upworthy.py`, `_files.py`, `test_rules_src.py`, `Upworthy`, `cli.py`, `pytest`, `get_source`, `ctr_baseline.py`, `.__init__`, `SkliftUplift`, `LedgerInUse`?**
  _High betweenness centrality (0.013) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.11153846153846154 - nodes in this community are weakly interconnected._
- **Why does `CampaignTotal` connect `_types.py` to `engine/__init__.py`, `adperf interface: CLI and desktop app`, `Campaign totals: lead with the delay-corrected total (23 Nov 2026)`, `Estimate`, `Metric`, `.run`, `_ledger.py`, `_segments.py`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._