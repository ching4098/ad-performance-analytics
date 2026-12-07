# Graph Report - tui-screens  (2026-12-08)

## Corpus Check
- 323 files · ~292,052 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 23 file(s) not represented in the graph (top: .csv 9, (none) 8, .example 1)

## Summary
- 4859 nodes · 12842 edges · 224 communities (177 shown, 47 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 1332 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `674f24a7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- Brief.tsx
- uplift_qini.py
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
- run_build
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- pandas
- Job
- adperf
- day
- test_changes.py
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- _changes.py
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
- ingest_day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _say.py
- state.rs
- segment_defaults.py
- ConversionError
- hte.py
- changes.py
- Client
- json
- Service
- hashlib
- test_upload_preview.py
- with
- Done
- view.rs
- _brief.py
- UploadSheet.tsx
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- AdperfContract
- adperf desktop prototype
- package.json
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- adperf/__init__.py
- service.rs
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- get_source
- _calibration.py
- Results beside the earlier replays
- app_fixtures.py
- ctr_baseline.py
- Final numbers: say so, and answer (6 Dec 2026)
- brief_eval.py
- Campaign.tsx
- contract.rs
- changes
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- Screen
- edge.rs
- test_service.py
- adperf interface: CLI and desktop app
- serve-smoke
- Public data to fill adperf's gaps (2026-11-24)
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- Local
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- startup.rs
- Roadmap
- ranking_holdout.py
- run
- http.py
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app
- Service
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- route.rs
- App.tsx
- test_calibration.py
- reducer.rs
- screens.rs
- Action
- _views.py
- jobs.py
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
- Remote
- Changes.tsx
- secrets.py
- adperf engine core: candidate 2, the two-ledger engine
- test_platform_detect.py
- upload.rs
- engine_ledger
- Launched
- gen-contract/src/main.rs
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- test_no_comments.py
- Record.tsx
- tauri.conf.json
- compilerOptions
- First pass on the public datasets (10 Nov 2026)
- test_upworthy.py
- The JSON contract
- Settings
- _ledger.py
- LedgerChangedReason
- Calibration's floor on later windows (25 Nov 2026)
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- Overview.tsx
- duckdb
- job_say
- mod.rs
- reading.rs
- app-checks
- default.json
- adperf desktop app
- Data.tsx
- changes
- with
- adperf-client
- steps
- Calibration after the whole-number snap (6 Dec 2026)
- Shared
- strategy
- permissions
- on
- .__init__
- docker-test.sh
- NothingScored
- io
- adperf terminal interface
- Handler
- check.sh script
- ForecastClaimNumber
- UnclearWhy
- CalibratedState
- FinishedJobState
- IssueCode
- PickVerdict
- ReasonCode
- Rejection
- .fetch
- Screens
- test_rules_scoring.py
- EstimatedFlagsItem
- RankedClaimFlagsItem
- research.py
- FigureMetric
- ForecastClaimMetric
- RankedClaimMetric
- SegmentCutMetric
- HonestyCode
- JobState
- teads.py
- UploadPlatform
- gen-contract

## God Nodes (most connected - your core abstractions)
1. `day()` - 106 edges
2. `Envelope` - 97 edges
3. `ConversionError` - 95 edges
4. `Wire` - 73 edges
5. `Service` - 70 edges
6. `SourceError` - 69 edges
7. `ingest_day()` - 56 edges
8. `Estimate` - 55 edges
9. `connect_ledger()` - 55 edges
10. `AdperfContract` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Limits` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_delay.py
- `Product decisions left open` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_delay.py

## Import Cycles
- 1-file cycle: `app/crates/adperf-client/src/service.rs -> app/crates/adperf-client/src/service.rs`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_views.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/teads_watchtime.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga360_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/open_bandit.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/sklift_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upworthy.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/conjura_mmm.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upload_csv.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (224 total, 47 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.08
Nodes (31): Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm, CriteoAttribution (+23 more)

### Community 1 - "Brief.tsx"
Cohesion: 0.06
Nodes (56): BriefPayload, Computing, Empty, EnvelopeBriefPayload, EnvelopeUploadPreview, Failed, FollowUp, Pick (+48 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.10
Nodes (27): Module shape, Testing, _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), Model (+19 more)

### Community 3 - "contract.ts"
Cohesion: 0.03
Nodes (58): AdperfContract, AvailableGroup, Calibrated, Calibration, CapabilitiesPayload, ChangeTotals, Clear, Confidence (+50 more)

### Community 4 - "mapping.py"
Cohesion: 0.09
Nodes (32): read(), _decode(), detect_platform(), _empty_frame(), _header_keys(), HeaderMatch, load_mapping(), map_export() (+24 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.20
Nodes (27): _cli(), _grown(), history(), hold_ledger(), held(), later_minor(), request(), start_service() (+19 more)

### Community 6 - "_answers.py"
Cohesion: 0.10
Nodes (61): The answer cache (6 Dec 2026), Layout, Routes, The three screens are slices of the run, with their own cache keys, Answer, Time split per answer kind, CampaignPayload, Envelope (+53 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "calibration_bakeoff.py"
Cohesion: 0.18
Nodes (24): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+16 more)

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
Nodes (16): Versions, Structure (Nov 2026), _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded(), _normalise(), prepare_upload() (+8 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "run_build"
Cohesion: 0.09
Nodes (29): Download routes, _relations(), render(), run_build(), sql_files(), StepResult, table_exists(), criteo_tsv() (+21 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "pandas"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "Job"
Cohesion: 0.14
Nodes (6): job(), FinishedJob, Job, JobRecord, Jobs, failed()

### Community 22 - "adperf"
Cohesion: 0.10
Nodes (20): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+12 more)

### Community 23 - "day"
Cohesion: 0.11
Nodes (29): Method, explain_data(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+21 more)

### Community 24 - "test_changes.py"
Cohesion: 0.13
Nodes (28): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point() (+20 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "_changes.py"
Cohesion: 0.06
Nodes (70): Shape, Reconciliation notes, The calibration defect (change-detection next-window ranges), Reconciliation notes, What changed, Analysis, Capability, CutProfile (+62 more)

### Community 38 - "test_screens.py"
Cohesion: 0.19
Nodes (22): Unclear, Campaign, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast() (+14 more)

### Community 46 - "ingest_day"
Cohesion: 0.11
Nodes (35): day(), ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run() (+27 more)

### Community 52 - "_say.py"
Cohesion: 0.08
Nodes (44): Calibration, Honesty, NextStep, NoRecord, Say, FollowUp, Pick, _rate() (+36 more)

### Community 53 - "state.rs"
Cohesion: 0.08
Nodes (31): broken_service_json_is_none(), Case, digest_matches_python_for_every_fixture_path(), DirCase, empty_local_app_data_falls_back_to_the_profile(), family(), FILE, Fixture (+23 more)

### Community 54 - "segment_defaults.py"
Cohesion: 0.18
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "ConversionError"
Cohesion: 0.02
Nodes (55): AvailableGroupKind, Available, AvailableGroupWhat, Answers, Forecasts, ClearState, Clear, ComputingState (+47 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.15
Nodes (16): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+8 more)

### Community 58 - "Client"
Cohesion: 0.13
Nodes (33): Client, _finish_one_recompute(), served(), served_empty(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report() (+25 more)

### Community 59 - "json"
Cohesion: 0.15
Nodes (17): family(), judge(), main(), scored(), summary(), estimates(), evaluate(), main() (+9 more)

### Community 60 - "Service"
Cohesion: 0.15
Nodes (13): _refuse_stopping(), Service, ServiceHTTPServer, _fresh_ledger(), start(), test_an_empty_ledger_through_the_service_prints_the_same_sentence_and_exits_the_same(), test_an_empty_ledger_with_json_through_the_service_fails_the_same_way(), test_an_upload_commit_read_after_the_result_expired_prints_what_the_in_process_cli_prints() (+5 more)

### Community 61 - "hashlib"
Cohesion: 0.17
Nodes (11): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), test_failed_load_rolls_back() (+3 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "with"
Cohesion: 0.06
Nodes (39): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+31 more)

### Community 64 - "Done"
Cohesion: 0.16
Nodes (16): Done, _Older, drop(), log_older(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping() (+8 more)

### Community 65 - "view.rs"
Cohesion: 0.09
Nodes (33): bar(), clip(), Glyphs, group(), left(), right(), spinner(), Spread (+25 more)

### Community 66 - "_brief.py"
Cohesion: 0.12
Nodes (29): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+21 more)

### Community 67 - "UploadSheet.tsx"
Cohesion: 0.06
Nodes (39): Issue, Job, UploadPreview, chooseExport(), Chosen, commitUpload(), onUploadDrag(), onUploadDropped() (+31 more)

### Community 68 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 69 - "test_brief.py"
Cohesion: 0.23
Nodes (10): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(), test_rejected_advice_is_not_shown_again(), test_the_brief_covers_every_recommendation_the_run_made() (+2 more)

### Community 70 - "synthetic.py"
Cohesion: 0.25
Nodes (13): DatedRows, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 72 - "AdperfContract"
Cohesion: 0.06
Nodes (79): AdperfContract, BriefPayload, CampaignPayload, CapabilitiesPayload, ChangesPayload, Computing, Empty, EventsPayload (+71 more)

### Community 73 - "adperf desktop prototype"
Cohesion: 0.40
Nodes (4): adperf desktop prototype, Controls (the dark bar at the top, not part of the app), What it does not test, What to try

### Community 74 - "package.json"
Cohesion: 0.04
Nodes (55): dependencies, react@19.3.1, react-dom@19.3.1, @tauri-apps/api@2.13.0, @tauri-apps/plugin-os@2.4.0, devDependencies, happy-dom@21.0.4, json-schema-to-typescript@16.0.0 (+47 more)

### Community 76 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.09
Nodes (34): Method, Reconciliation notes, add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows() (+26 more)

### Community 79 - "service.rs"
Cohesion: 0.10
Nodes (21): a_closed_port_is_stale(), a_wrong_token_is_foreign_not_up(), agent(), CallError, NotRunning, Unreachable, Unreadable, FakeService (+13 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.05
Nodes (37): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+29 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.09
Nodes (24): TokenBucket, test_an_empty_ledger_raises_the_typed_error_the_cli_still_reports_as_a_value_error(), _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all() (+16 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "get_source"
Cohesion: 0.10
Nodes (34): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number() (+26 more)

### Community 85 - "_calibration.py"
Cohesion: 0.06
Nodes (45): Count ranges read as whole counts (6 Dec 2026), Long real data and the calibration floor (25 Nov 2026), Second round (12 Nov 2026), The three engine fixes together (6 Dec 2026), Reconciliation notes, Run time and storage, Answer, Checks on the numbers (+37 more)

### Community 86 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 87 - "app_fixtures.py"
Cohesion: 0.18
Nodes (22): approve_top_two(), big_c4(), breakdown_only(), build(), build_all(), Case, decision_reply(), fetch() (+14 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.31
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 90 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Campaign.tsx"
Cohesion: 0.06
Nodes (52): CampaignPayload, DaysGroup, EnvelopeCampaignPayload, EnvelopeSegmentsPayload, SegmentCut, SegmentsPayload, CampaignAnswer, parseCampaign() (+44 more)

### Community 92 - "contract.rs"
Cohesion: 0.08
Nodes (59): AnalysisRef, AvailableGroup, AvailableGroupClaimsItem, ForecastClaim, RankedClaim, BriefPayload, CampaignPayload, CampaignRow (+51 more)

### Community 93 - "changes"
Cohesion: 0.13
Nodes (16): Third and fourth rounds (23 to 24 Nov 2026), Reconciliation notes (deviations from engine-core.md), Reconciliation notes, call_of(), Change, ChangeReport, changes(), _delay_history() (+8 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "Screen"
Cohesion: 0.08
Nodes (16): Answer, Brief, Overview, Effect, Fetch, StartService, Load<T>, Model (+8 more)

### Community 97 - "edge.rs"
Cohesion: 0.09
Nodes (21): answer(), ascii_is_chosen_by_the_switch_the_linux_console_or_a_non_utf8_locale(), ascii_with(), call(), CALL_TIMEOUT, each_screen_reads_its_own_route(), event_loop(), FRAME (+13 more)

### Community 98 - "test_service.py"
Cohesion: 0.14
Nodes (22): _adperf(), cli_state(), _dead_pid(), foreign_port(), _icacls_names(), _record(), _serve(), _service_env() (+14 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.13
Nodes (15): adperf interface: CLI and desktop app, Architecture, CLI, Desktop app, Engine work this needs, Flows, One question per screen, Platform decision (+7 more)

### Community 100 - "serve-smoke"
Cohesion: 0.11
Nodes (23): context, dockerfile, target, build, command, image, read_only, tmpfs (+15 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "Local"
Cohesion: 0.16
Nodes (3): Local, RemoteUpload, Upload

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.20
Nodes (17): _cli(), _filled(), test_a_ledger_with_no_scored_forecast_has_nothing_scored_in_both_tables(), test_an_unavailable_number_must_carry_a_reason(), test_brief_and_changes_json_validate_and_match_their_text(), test_capabilities_json_has_one_row_per_analysis_and_scope_with_all_its_reasons(), test_every_wire_literal_lists_exactly_the_engines_values(), test_explain_json_validates_and_its_headline_is_the_texts_first_line() (+9 more)

### Community 108 - "startup.rs"
Cohesion: 0.11
Nodes (20): SUPPORTED_MAJOR, a_live_service_goes_straight_to_running_without_launching(), a_missing_file_launches_then_opens_then_runs(), a_missing_program_fails_with_engine_missing(), a_newer_major_contract_is_a_mismatch_and_not_running(), a_second_service_on_the_ledger_is_data_in_use(), a_stale_file_is_replaced_by_a_launch(), an_engine_that_never_writes_service_json_times_out() (+12 more)

### Community 109 - "Roadmap"
Cohesion: 0.10
Nodes (19): Decisions for the product owner, Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Results: run time (+11 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "run"
Cohesion: 0.22
Nodes (8): Hello, HelloEnvelope, Alive, live(), run(), running(), Settings, Silent

### Community 112 - "http.py"
Cohesion: 0.08
Nodes (12): Excluded sources, Japan, Rules, Scraping policy, CachedResponse, HostRateLimiter, HttpError, PoliteClient (+4 more)

### Community 113 - "cli.py"
Cohesion: 0.07
Nodes (40): load_uplift_frame(), choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd() (+32 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app"
Cohesion: 0.22
Nodes (9): defaults, if, name, needs, runs-on, timeout-minutes, run, app (+1 more)

### Community 116 - "Service"
Cohesion: 0.10
Nodes (41): state_cases(), wrap(), Computing, Empty, Failed, StaleAnswer, _answer(), Body (+33 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "route.rs"
Cohesion: 0.06
Nodes (35): a_decision_becomes_the_body_the_service_takes(), a_decision_cannot_carry_a_path_or_extra_fields(), a_decision_needs_a_clean_id(), a_decision_note_is_capped_and_plain(), a_decision_takes_only_approved_or_rejected(), Day, day(), Decision (+27 more)

### Community 120 - "App.tsx"
Cohesion: 0.08
Nodes (45): beginStartup(), discardUpload(), onStartup(), startupState(), windowMaterial(), App(), loadBrief(), Screens() (+37 more)

### Community 121 - "test_calibration.py"
Cohesion: 0.14
Nodes (22): Why the bias is the total ratio, _calibrated_predictions(), _few_campaigns_convert_export(), _is_whole(), _many_small_campaigns_export(), _run(), _skewed_small_campaigns_export(), test_a_baseline_missing_from_some_forecasts_is_left_out_of_the_scorecard() (+14 more)

### Community 122 - "reducer.rs"
Cohesion: 0.10
Nodes (15): act(), clamp(), fetch(), move_cursor(), RECHECK, take(), update(), a_running_service_asks_for_the_overview_once() (+7 more)

### Community 123 - "screens.rs"
Cohesion: 0.11
Nodes (15): line_with(), a_start_that_failed_says_why_and_whether_to_try_again(), a_window_under_80_by_24_asks_for_a_bigger_one(), b_from_the_overview_lands_on_the_brief(), computing_shows_the_jobs_sentence_and_no_numbers(), failed(), help_lists_the_live_keys_of_the_screen_and_closes_with_esc(), overview() (+7 more)

### Community 124 - "Action"
Cohesion: 0.08
Nodes (27): Action, Back, Down, First, ForceQuit, Go, Help, Last (+19 more)

### Community 125 - "_views.py"
Cohesion: 0.05
Nodes (103): Findings from the spikes, Backend, LocalUpload, _analysis(), _brief(), _capabilities(), _changes(), _explain() (+95 more)

### Community 126 - "jobs.py"
Cohesion: 0.22
Nodes (5): EventsPayload, JobChanged, LedgerChanged, EventLog, Stopping

### Community 127 - "test_app_fixtures.py"
Cohesion: 0.12
Nodes (10): built(), committed(), same_payload(), test_payloads_differing_only_in_the_last_float_digit_are_the_same(), test_the_committed_export_csvs_are_what_the_script_writes(), test_the_committed_state_fixtures_are_what_the_contract_models_write(), test_the_committed_upload_fixtures_are_what_the_real_service_serves_now(), test_the_committed_web_fixtures_are_what_the_real_service_serves_now() (+2 more)

### Community 128 - "src-tauri/src/lib.rs"
Cohesion: 0.08
Nodes (26): HandleError, NotPreviewed, UnknownHandle, apply_material(), blocking_fetch(), call(), CALL_TIMEOUT, choose_export() (+18 more)

### Community 129 - "math"
Cohesion: 0.19
Nodes (23): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+15 more)

### Community 130 - "shared.tsx"
Cohesion: 0.10
Nodes (31): EnvelopeExplainPayload, ExplainPayload, Subject, Answer, ExplainAnswer, isCallError(), parseExplain(), Reply (+23 more)

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "Failure"
Cohesion: 0.12
Nodes (17): major(), major_reads_the_first_number(), contract_ok(), Failure, ContractMismatch, DataInUse, EngineExited, EngineMissing (+9 more)

### Community 133 - "README.md"
Cohesion: 0.12
Nodes (12): Attribution, Column notes, Data sources, Auth model, Run it, The local service, Threat model, Answer (+4 more)

### Community 134 - "FakeBigQuery"
Cohesion: 0.18
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.11
Nodes (20): The ledger is its own file (6 Dec 2026), connect(), init_warehouse(), fake_time(), FakeTime, ledger(), make_client(), factory() (+12 more)

### Community 137 - "Remote"
Cohesion: 0.17
Nodes (5): Version rule, _is_empty(), _refusal_text(), Remote, EmptyLedger

### Community 138 - "Changes.tsx"
Cohesion: 0.13
Nodes (25): ChangesPayload, Driver, EnvelopeChangesPayload, TooEarlyChange, ChangesAnswer, parseChanges(), count(), day() (+17 more)

### Community 139 - "secrets.py"
Cohesion: 0.36
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 140 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.18
Nodes (10): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Calibration after the snap (6 Dec 2026), Calibration bias on all-zero strata (6 Dec 2026), Moved from code (27 Nov 2026), Open questions and risks, Problem, Ranking noise (6 Dec 2026) (+2 more)

### Community 141 - "test_platform_detect.py"
Cohesion: 0.24
Nodes (6): test_a_real_export_is_recognised_by_its_platform_headers(), test_amazon_headers_are_recognised(), test_an_explicit_platform_that_cannot_read_the_file_still_refuses(), test_auto_falls_back_to_generic_when_the_detected_mapping_cannot_read_the_file(), test_shared_headers_a_tie_or_no_match_fall_back_to_generic(), _written()

### Community 142 - "upload.rs"
Cohesion: 0.08
Nodes (39): a_csv_file_is_accepted_with_its_canonical_path(), a_directory_is_refused_even_when_named_like_a_csv(), a_file_over_the_cap_is_refused_and_one_at_the_cap_is_not(), a_handle_the_shell_never_issued_names_nothing(), a_late_reply_to_an_older_preview_cannot_replace_the_newer_upload_id(), a_missing_file_is_refused(), a_new_preview_clears_the_old_upload_id_until_the_service_answers(), a_path_with_a_parent_segment_is_refused_before_it_is_read() (+31 more)

### Community 143 - "engine_ledger"
Cohesion: 0.18
Nodes (6): make(), engine_ledger(), test_a_read_that_outlasts_the_drain_is_interrupted_and_the_ledger_still_closes(), test_stopping_under_traffic_always_releases_the_ledger_and_removes_the_file(), test_the_answers_match_the_engine(), Traffic

### Community 144 - "Launched"
Cohesion: 0.09
Nodes (8): Brings, Dies, Gone, Launched, Launcher, Missing, Never, ServeProcess

### Community 145 - "gen-contract/src/main.rs"
Cohesion: 0.14
Nodes (14): a_finished_job_keeps_its_result(), a_reply_missing_a_required_field_is_refused(), every_committed_fixture_parses_and_writes_back_unchanged(), fixtures(), readers_ignore_fields_they_do_not_know(), the_job_states_and_the_empty_state_land_on_their_own_types(), variant(), drop_title() (+6 more)

### Community 146 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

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

### Community 152 - "test_upworthy.py"
Cohesion: 0.36
Nodes (5): _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(), test_fixture_undeployed_header_lands_with_the_same_columns()

### Community 153 - "The JSON contract"
Cohesion: 0.29
Nodes (6): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Who writes sentences

### Community 154 - "Settings"
Cohesion: 0.07
Nodes (31): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, Retiring the CLI name (+23 more)

### Community 155 - "_ledger.py"
Cohesion: 0.07
Nodes (47): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Next implementation step, Synthesis decision, Concurrency, Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026) (+39 more)

### Community 156 - "LedgerChangedReason"
Cohesion: 0.10
Nodes (13): EventsPayloadEventsItem, JobChanged, LedgerChanged, JobChanged, JobChangedKind, JobChanged, LedgerChanged, LedgerChangedKind (+5 more)

### Community 157 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 158 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 159 - "Overview.tsx"
Cohesion: 0.09
Nodes (24): CampaignRow, EnvelopeHomePayload, Estimated, HomePayload, Reason, UnavailableGroup, HomeAnswer, parseHome() (+16 more)

### Community 160 - "duckdb"
Cohesion: 0.08
Nodes (31): fetch(), main(), probe(), seed(), settle(), wait_for_info(), main(), raw_get() (+23 more)

### Community 164 - "mod.rs"
Cohesion: 0.16
Nodes (6): answer(), fixture(), PORT, reply(), Session, status_served()

### Community 165 - "reading.rs"
Cohesion: 0.11
Nodes (14): Load, Broken, Computing, Empty, Failed, Loading, Ready, Refused (+6 more)

### Community 166 - "app-checks"
Cohesion: 0.18
Nodes (10): if, name, needs, runs-on, concurrency, cancel-in-progress, group, jobs (+2 more)

### Community 168 - "default.json"
Cohesion: 0.33
Nodes (5): description, identifier, permissions, $schema, windows

### Community 169 - "adperf desktop app"
Cohesion: 0.40
Nodes (4): adperf desktop app, Checks, Follow-ups, Run

### Community 170 - "Data.tsx"
Cohesion: 0.14
Nodes (15): CapabilityRow, EnvelopeCapabilitiesPayload, call(), loadJob(), parseReadiness(), ReadinessAnswer, loadChanges(), Capability() (+7 more)

### Community 172 - "changes"
Cohesion: 0.25
Nodes (8): name, outputs, runs-on, steps, changes, app, id, uses

### Community 175 - "with"
Cohesion: 0.25
Nodes (8): with, cache, cache-dependency-path, components, filters, node-version, package_json_file, workspaces

### Community 176 - "adperf-client"
Cohesion: 0.67
Nodes (3): adperf-app, adperf-client, adperf-tui

### Community 179 - "steps"
Cohesion: 0.40
Nodes (6): steps, steps, if, name, run, working-directory

### Community 180 - "Calibration after the whole-number snap (6 Dec 2026)"
Cohesion: 0.14
Nodes (13): Answer, Calibration after the whole-number snap (6 Dec 2026), Change detection on GA360, Criteo before and after, GA360 before and after, Real numbers against the offline ones, Reproduce, The rule (+5 more)

### Community 182 - "Shared"
Cohesion: 0.15
Nodes (9): begin_startup(), discard_upload(), Material, material(), Glass, Mica, None, Shared (+1 more)

### Community 183 - "strategy"
Cohesion: 0.50
Nodes (4): strategy, os, fail-fast, matrix

### Community 184 - "permissions"
Cohesion: 0.50
Nodes (4): permissions, permissions, contents, pull-requests

### Community 185 - "on"
Cohesion: 0.50
Nodes (4): on, pull_request, push, branches

### Community 186 - ".__init__"
Cohesion: 0.10
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 188 - "NothingScored"
Cohesion: 0.15
Nodes (12): NothingScored, NothingScoredKind, NothingScored, Scored, ScoredKind, Scored, TrackRecordPayloadByMadeAt, NothingScored (+4 more)

### Community 189 - "io"
Cohesion: 0.21
Nodes (8): export_csv(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), test_an_earlier_alias_wins_when_two_headers_map_to_one_column(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only(), test_zip_members_cannot_escape_the_destination()

### Community 190 - "adperf terminal interface"
Cohesion: 0.15
Nodes (12): adperf terminal interface, Command map, Decision, Decisions in this page, Entry point and packaging, Measured, Not verified, Open questions for the owner (+4 more)

### Community 191 - "Handler"
Cohesion: 0.12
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

### Community 204 - ".fetch"
Cohesion: 0.67
Nodes (3): _landed(), _runs(), _target()

### Community 205 - "Screens"
Cohesion: 0.12
Nodes (18): Tab, Answer states, Brief (`recommendations` -> `BriefPayload`; writes `decision` -> `Rec`), By context, Campaign (`campaigns/{id}`, `segments/{campaign}`), Changes (`changes` -> `ChangesPayload`), Data (`readiness` -> `CapabilitiesPayload`, `uploads`), Global (no input focused) (+10 more)

### Community 208 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 209 - "EstimatedFlagsItem"
Cohesion: 0.20
Nodes (7): EstimatedFlagsItem, Final, Immature, NoOwnCurve, NoSeasonPrecedent, Thin, Uncalibrated

### Community 210 - "RankedClaimFlagsItem"
Cohesion: 0.20
Nodes (7): RankedClaimFlagsItem, Final, Immature, NoOwnCurve, NoSeasonPrecedent, Thin, Uncalibrated

### Community 212 - "research.py"
Cohesion: 0.33
Nodes (7): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift()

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

### Community 221 - "teads.py"
Cohesion: 0.54
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 224 - "UploadPlatform"
Cohesion: 0.29
Nodes (7): UploadPlatform, Amazon, Auto, Generic, GoogleAds, Meta, Tiktok

## Knowledge Gaps
- **259 isolated node(s):** `Overview`, `Brief`, `Loading`, `Ready`, `Stale` (+254 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1525 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **47 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `StaleAnswerAnswer` connect `AdperfContract` to `contract.rs`, `reading.rs`?**
  _High betweenness centrality (0.114) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Overview`, `Brief`, `Loading` to the rest of the system?**
  _259 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.08142650999793857 - nodes in this community are weakly interconnected._
- **Why does `Startup` connect `adperf terminal interface` to `App.tsx`, `cli.py`, `Local`?**
  _High betweenness centrality (0.097) - this node is a cross-community bridge._
- **Should `Brief.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.056051587301587304 - nodes in this community are weakly interconnected._
- **Why does `Failure` connect `App.tsx` to `adperf terminal interface`?**
  _High betweenness centrality (0.095) - this node is a cross-community bridge._