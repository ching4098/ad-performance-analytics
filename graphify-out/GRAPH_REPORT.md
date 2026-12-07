# Graph Report - app-upload  (2026-12-07)

## Corpus Check
- 297 files · ~264,141 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 23 file(s) not represented in the graph (top: .csv 9, (none) 8, .example 1)

## Summary
- 3779 nodes · 10445 edges · 196 communities (157 shown, 39 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1220 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ecbee6ea`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- api.ts
- uplift_qini.py
- contract.ts
- mapping.py
- test_cli_client.py
- engine/__init__.py
- Build on authorized and first-party ad data
- numpy
- columns
- columns
- columns
- columns
- columns
- engine/__init__.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- SourceError
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- cost.py
- app.py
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
- day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _say.py
- state.rs
- segment_defaults.py
- .run
- hte.py
- pandas
- test_service.py
- duckdb
- Moved from code (27 Nov 2026)
- load_parquet
- test_upload_preview.py
- with
- Launched
- test_no_comments.py
- types.py
- Architecture
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- _files.py
- adperf desktop prototype
- devDependencies
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- adperf/__init__.py
- service.rs
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- test_http.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- get_source
- _calibration.py
- Results beside the earlier replays
- app_fixtures.py
- ctr_baseline.py
- Snapshot
- brief_eval.py
- UploadSheet.tsx
- build.py
- run
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- ensure_schema
- Changes.tsx
- Popen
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
- Overview.test.tsx
- ranking_holdout.py
- Ga360Sample
- http.py
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app
- routes.py
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- _change_report.py
- fakes.py
- io
- ledger.py
- test_ledger_split.py
- SkliftUplift
- backend.py
- Calibration after the whole-number snap (6 Dec 2026)
- test_app_fixtures.py
- lib.rs
- math
- format.ts
- App screen routes: home, campaign, segments
- Failure
- README.md
- sys
- test_unmet.py
- conftest.py
- Envelope
- Campaign.tsx
- secrets.py
- Running
- ga4.py
- route.rs
- Calibration bias on all-zero strata (6 Dec 2026)
- shared.tsx
- App.tsx
- Record.tsx
- Startup
- Handler
- tauri.conf.json
- compilerOptions
- First pass on the public datasets (10 Nov 2026)
- service_dir_fixture.py
- Data.tsx
- Service
- _ledger.py
- run_build
- .__init__
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- get_settings
- gen-contract.mjs
- Calibration's floor on later windows (25 Nov 2026)
- .client
- service_dir_fixture.py
- Rejection
- app-checks
- scripts
- default.json
- adperf desktop app
- dependencies
- _views.py
- changes
- with
- adperf-app
- The local service
- UploadPlatform
- steps
- _result_command
- pytest
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- strategy
- permissions
- on
- docker-test.sh
- The JSON contract
- test_rules_src.py
- Upload
- CallError
- @types/react@19.3.3
- AtomicBool
- Mutex

## God Nodes (most connected - your core abstractions)
1. `day()` - 106 edges
2. `Envelope` - 92 edges
3. `Wire` - 71 edges
4. `SourceError` - 69 edges
5. `Service` - 62 edges
6. `ingest_day()` - 56 edges
7. `Estimate` - 55 edges
8. `connect_ledger()` - 54 edges
9. `Say` - 45 edges
10. `Metric` - 44 edges

## Surprising Connections (you probably didn't know these)
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Limits` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_delay.py

## Import Cycles
- 1-file cycle: `app/src-tauri/src/service.rs -> app/src-tauri/src/service.rs`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/_views.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/teads_watchtime.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga360_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/open_bandit.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/sklift_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upworthy.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/conjura_mmm.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upload_csv.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (196 total, 39 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.29
Nodes (11): Capability, register(), Route, Source, CriteoUplift, HfReczoo, KuaiRec, LambdaMemorability (+3 more)

### Community 1 - "api.ts"
Cohesion: 0.10
Nodes (29): BriefPayload, FollowUp, Pick, Say, SegmentRef, BriefAnswer, decide(), Decided (+21 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (26): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+18 more)

### Community 3 - "contract.ts"
Cohesion: 0.03
Nodes (59): AdperfContract, AvailableGroup, Calibrated, Calibration, CapabilitiesPayload, ChangeTotals, Clear, Confidence (+51 more)

### Community 4 - "mapping.py"
Cohesion: 0.10
Nodes (27): _decode(), _empty_frame(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header() (+19 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.18
Nodes (29): _cli(), _fresh_ledger(), _grown(), history(), hold_ledger(), held(), later_minor(), request() (+21 more)

### Community 6 - "engine/__init__.py"
Cohesion: 0.13
Nodes (43): The answer cache (6 Dec 2026), Layout, Routes, The three screens are slices of the run, with their own cache keys, Answer, Envelope, SegmentsPayload, _analyses() (+35 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "numpy"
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

### Community 14 - "engine/__init__.py"
Cohesion: 0.12
Nodes (35): Versions, Concurrency, Capability, _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded(), _normalise() (+27 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.16
Nodes (22): _kind(), _one_of_each_kind(), _scenarios(), test_every_kind_of_explanation_reads_as_it_always_has(), fresh(), Cell, _ctr_forecasts(), _exact_click_rate_upload() (+14 more)

### Community 20 - "cost.py"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "app.py"
Cohesion: 0.10
Nodes (5): LedgerChanged, JobRecord, Jobs, failed(), job_say()

### Community 22 - "adperf"
Cohesion: 0.10
Nodes (20): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+12 more)

### Community 23 - "day"
Cohesion: 0.11
Nodes (30): Method, explain_data(), explain_text(), _answers(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+22 more)

### Community 24 - "test_changes.py"
Cohesion: 0.18
Nodes (21): ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts() (+13 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "_changes.py"
Cohesion: 0.09
Nodes (52): Reconciliation notes, The calibration defect (change-detection next-window ranges), Reconciliation notes, CutProfile, DataProfile, has(), check(), min_events() (+44 more)

### Community 38 - "test_screens.py"
Cohesion: 0.21
Nodes (20): read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(), test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing(), test_a_campaign_with_no_data_by_the_asked_day_is_not_found_and_queues_nothing() (+12 more)

### Community 46 - "day"
Cohesion: 0.10
Nodes (25): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+17 more)

### Community 52 - "_say.py"
Cohesion: 0.12
Nodes (34): NextStep, Say, _again(), brief_notes(), change_headline(), change_path(), change_pct(), change_summary() (+26 more)

### Community 53 - "state.rs"
Cohesion: 0.08
Nodes (32): default_serve_program(), serve_program_prefers_the_env_var_then_the_repo_venv(), broken_service_json_is_none(), Case, digest_matches_python_for_every_fixture_path(), DirCase, empty_local_app_data_falls_back_to_the_profile(), family() (+24 more)

### Community 54 - "segment_defaults.py"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - ".run"
Cohesion: 0.27
Nodes (10): _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season(), _known_by_day(), _last_year(), _next_spread() (+2 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "pandas"
Cohesion: 0.15
Nodes (16): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+8 more)

### Community 58 - "test_service.py"
Cohesion: 0.16
Nodes (27): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+19 more)

### Community 59 - "duckdb"
Cohesion: 0.13
Nodes (21): main(), family(), judge(), main(), scored(), summary(), con(), curve() (+13 more)

### Community 60 - "Moved from code (27 Nov 2026)"
Cohesion: 0.19
Nodes (10): Calibration after the snap (6 Dec 2026), Calibration bias on all-zero strata (6 Dec 2026), Moved from code (27 Nov 2026), Ranking noise (6 Dec 2026), _additive_expectation(), _discounted(), _dispersion(), _paired() (+2 more)

### Community 61 - "load_parquet"
Cohesion: 0.18
Nodes (10): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), test_failed_load_rolls_back() (+2 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "with"
Cohesion: 0.06
Nodes (39): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+31 more)

### Community 64 - "Launched"
Cohesion: 0.16
Nodes (16): Done, _Older, drop(), log_older(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping() (+8 more)

### Community 65 - "test_no_comments.py"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "types.py"
Cohesion: 0.07
Nodes (81): AnalysisRef, AvailableGroup, Calibration, CampaignPayload, CampaignRow, CapabilityRow, ChangeBase, ChangeTotals (+73 more)

### Community 67 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 68 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 69 - "test_brief.py"
Cohesion: 0.17
Nodes (19): day(), _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(), test_rejected_advice_is_not_shown_again() (+11 more)

### Community 70 - "synthetic.py"
Cohesion: 0.22
Nodes (14): Campaign, CellScale, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli() (+6 more)

### Community 72 - "_files.py"
Cohesion: 0.30
Nodes (6): CriteoAttribution, csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of()

### Community 73 - "adperf desktop prototype"
Cohesion: 0.40
Nodes (4): adperf desktop prototype, Controls (the dark bar at the top, not part of the app), What it does not test, What to try

### Community 74 - "devDependencies"
Cohesion: 0.14
Nodes (13): devDependencies, happy-dom@21.0.4, @tauri-apps/cli@2.13.0, @testing-library/react@16.3.3, @types/node@26.6.11, @types/react-dom@19.3.0, @vitejs/plugin-react@6.3.1, vitest@5.1.2 (+5 more)

### Community 76 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.12
Nodes (30): main(), add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), write_result() (+22 more)

### Community 79 - "service.rs"
Cohesion: 0.08
Nodes (26): a_closed_port_is_stale(), a_wrong_token_is_foreign_not_up(), agent(), CallError, NotRunning, Unreachable, Unreadable, FakeService (+18 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.05
Nodes (41): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results, Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared (+33 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "test_http.py"
Cohesion: 0.08
Nodes (25): TokenBucket, test_version_must_be_a_number(), test_a_writer_still_rejects_a_field_the_contract_does_not_define(), _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries() (+17 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "get_source"
Cohesion: 0.10
Nodes (34): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_lands_one_file_per_day_after_a_dry_run() (+26 more)

### Community 85 - "_calibration.py"
Cohesion: 0.11
Nodes (27): Count ranges read as whole counts (6 Dec 2026), The three engine fixes together (6 Dec 2026), Run time and storage, Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026), Not measured, Versions and tests (+19 more)

### Community 86 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 87 - "app_fixtures.py"
Cohesion: 0.21
Nodes (16): approve_top_two(), big_c4(), build(), build_all(), Case, decision_reply(), fetch(), main() (+8 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.26
Nodes (9): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask() (+1 more)

### Community 89 - "Snapshot"
Cohesion: 0.07
Nodes (38): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Next implementation step (+30 more)

### Community 90 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "UploadSheet.tsx"
Cohesion: 0.08
Nodes (42): CampaignPayload, DaysGroup, Estimated, SegmentCut, SegmentsPayload, ChartDay, DayChart(), cents (+34 more)

### Community 92 - "build.py"
Cohesion: 0.16
Nodes (9): _relations(), render(), sql_files(), StepResult, _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window() (+1 more)

### Community 93 - "run"
Cohesion: 0.27
Nodes (8): RunPayload, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_an_envelope_survives_a_round_trip_through_json(), test_schema_has_no_null_anywhere()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "ensure_schema"
Cohesion: 0.11
Nodes (23): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+15 more)

### Community 97 - "Changes.tsx"
Cohesion: 0.10
Nodes (29): ChangesPayload, Driver, EnvelopeChangesPayload, TooEarlyChange, call(), ChangesAnswer, loadJob(), parseChanges() (+21 more)

### Community 98 - "Popen"
Cohesion: 0.12
Nodes (25): _adperf(), _dead_pid(), engine_ledger(), _icacls_names(), _record(), _serve(), _service_env(), _stop_and_reap() (+17 more)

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
Cohesion: 0.29
Nodes (6): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Run time

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "Settings"
Cohesion: 0.10
Nodes (22): Two DuckDB files, Package, serve_cmd(), service_stop(), Settings, HelloPayload, Probe, probe() (+14 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.15
Nodes (23): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _cli(), _filled() (+15 more)

### Community 108 - "startup.rs"
Cohesion: 0.09
Nodes (34): a_live_service_goes_straight_to_running_without_launching(), a_missing_file_launches_then_opens_then_runs(), a_missing_program_fails_with_engine_missing(), a_newer_major_contract_is_a_mismatch_and_not_running(), a_second_service_on_the_ledger_is_data_in_use(), a_stale_file_is_replaced_by_a_launch(), Alive, an_engine_that_never_writes_service_json_times_out() (+26 more)

### Community 109 - "Overview.test.tsx"
Cohesion: 0.18
Nodes (10): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Results: run time, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026) (+2 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.16
Nodes (15): Method, Reconciliation notes, ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly() (+7 more)

### Community 111 - "Ga360Sample"
Cohesion: 0.17
Nodes (8): _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials(), _days(), Ga4Sample

### Community 112 - "http.py"
Cohesion: 0.09
Nodes (9): Rules, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+1 more)

### Community 113 - "cli.py"
Cohesion: 0.07
Nodes (37): choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _confirmed() (+29 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app"
Cohesion: 0.22
Nodes (9): defaults, if, name, needs, runs-on, timeout-minutes, run, app (+1 more)

### Community 116 - "routes.py"
Cohesion: 0.12
Nodes (37): Computing, Failed, JobsPayload, StaleAnswer, _answer(), Body, campaign(), changes() (+29 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "_change_report.py"
Cohesion: 0.29
Nodes (8): Reconciliation notes (deviations from engine-core.md), call_of(), Change, ChangeReport, changes(), moved(), summarise(), _shrunk()

### Community 120 - "fakes.py"
Cohesion: 0.10
Nodes (30): EnvelopeExplainPayload, ExplainPayload, Subject, Answer, ExplainAnswer, isCallError(), parseExplain(), Reply (+22 more)

### Community 121 - "io"
Cohesion: 0.13
Nodes (23): Why the bias is the total ratio, _calibrated_predictions(), _few_campaigns_convert_export(), _is_whole(), _many_small_campaigns_export(), _run(), _skewed_small_campaigns_export(), test_a_baseline_missing_from_some_forecasts_is_left_out_of_the_scorecard() (+15 more)

### Community 122 - "ledger.py"
Cohesion: 0.39
Nodes (4): _copy_rows(), LedgerError, LedgerInUse, _move_from_warehouse()

### Community 123 - "test_ledger_split.py"
Cohesion: 0.15
Nodes (15): The ledger is its own file (6 Dec 2026), connect(), init_warehouse(), table_exists(), _counts(), held_open(), installed(), legacy() (+7 more)

### Community 124 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "backend.py"
Cohesion: 0.14
Nodes (14): Version rule, _has_result(), LocalUpload, _refusal_text(), Remote, RemoteUpload, Upload, FinishedJob (+6 more)

### Community 126 - "Calibration after the whole-number snap (6 Dec 2026)"
Cohesion: 0.14
Nodes (13): Answer, Calibration after the whole-number snap (6 Dec 2026), Change detection on GA360, Criteo before and after, GA360 before and after, Real numbers against the offline ones, Reproduce, The rule (+5 more)

### Community 127 - "test_app_fixtures.py"
Cohesion: 0.15
Nodes (6): built(), committed(), same_payload(), test_payloads_differing_only_in_the_last_float_digit_are_the_same(), test_the_committed_web_fixtures_are_what_the_real_service_serves_now(), test_the_segments_fixtures_cover_a_clear_lead_and_each_way_to_be_unclear()

### Community 128 - "lib.rs"
Cohesion: 0.10
Nodes (19): apply_material(), begin_startup(), blocking_fetch(), call(), CALL_TIMEOUT, decide(), fetch(), Idle (+11 more)

### Community 129 - "math"
Cohesion: 0.21
Nodes (21): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+13 more)

### Community 130 - "format.ts"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "Failure"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 133 - "README.md"
Cohesion: 0.12
Nodes (11): Attribution, Column notes, Data sources, No nulls, One row per analysis, every reason inside, Regenerate the schema, The JSON contract, Who writes sentences (+3 more)

### Community 134 - "sys"
Cohesion: 0.18
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.25
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 137 - "Envelope"
Cohesion: 0.09
Nodes (23): Backend, Local, _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line() (+15 more)

### Community 138 - "Campaign.tsx"
Cohesion: 0.13
Nodes (23): CampaignRow, HomePayload, Reason, UnavailableGroup, HomeAnswer, parseHome(), CampaignTable(), Empty() (+15 more)

### Community 139 - "secrets.py"
Cohesion: 0.36
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 140 - "Running"
Cohesion: 0.29
Nodes (3): last_error_line(), Running, the_last_error_line_is_read_from_the_log()

### Community 141 - "ga4.py"
Cohesion: 0.57
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 142 - "route.rs"
Cohesion: 0.06
Nodes (35): a_decision_becomes_the_body_the_service_takes(), a_decision_cannot_carry_a_path_or_extra_fields(), a_decision_needs_a_clean_id(), a_decision_note_is_capped_and_plain(), a_decision_takes_only_approved_or_rejected(), Day, day(), Decision (+27 more)

### Community 143 - "Calibration bias on all-zero strata (6 Dec 2026)"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 144 - "shared.tsx"
Cohesion: 0.08
Nodes (9): Brings, Dies, Gone, Launched, Launcher, Missing, Never, ServeProcess (+1 more)

### Community 145 - "App.tsx"
Cohesion: 0.11
Nodes (31): beginStartup(), onStartup(), startupState(), windowMaterial(), App(), loadBrief(), ScreensProps, TITLES (+23 more)

### Community 146 - "Record.tsx"
Cohesion: 0.10
Nodes (24): Computing, EnvelopeCampaignPayload, EnvelopeSegmentsPayload, Failed, Job, StaleAnswer, CallError, CampaignAnswer (+16 more)

### Community 147 - "Startup"
Cohesion: 0.17
Nodes (15): _app_files(), app_violations(), c_style_comments(), _is_cli_command(), other_violations(), _python_files(), shell_comments(), test_app_code_carries_no_comments() (+7 more)

### Community 148 - "Handler"
Cohesion: 0.12
Nodes (25): AnalysisRef, EnvelopeTrackRecordPayload, TrackRecordPayload, TrackRecordRow, parseTrackRecord(), TrackRecordAnswer, Screens(), onePercent() (+17 more)

### Community 149 - "tauri.conf.json"
Cohesion: 0.11
Nodes (17): app, security, windows, build, beforeBuildCommand, beforeDevCommand, devUrl, frontendDist (+9 more)

### Community 150 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, noFallthroughCasesInSwitch (+9 more)

### Community 151 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 152 - "service_dir_fixture.py"
Cohesion: 0.10
Nodes (11): EnvelopeBriefPayload, EnvelopeHomePayload, parseBrief(), bodies, briefCount(), followEnv, fresh(), job (+3 more)

### Community 153 - "Data.tsx"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 154 - "Service"
Cohesion: 0.14
Nodes (7): _refuse_stopping(), Service, _prepared(), start(), make(), start(), test_service_json_appears_last_holds_the_token_and_is_user_only()

### Community 155 - "_ledger.py"
Cohesion: 0.10
Nodes (34): Shape, Reconciliation notes, Design, Result of the fixes (7 Dec 2026), Time split per answer kind, What to do instead, finish(), scorecard_table() (+26 more)

### Community 156 - "run_build"
Cohesion: 0.11
Nodes (24): Download routes, run_build(), criteo_tsv(), criteo_tsv_gz(), criteo_zip(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter (+16 more)

### Community 157 - ".__init__"
Cohesion: 0.15
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 158 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 159 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.16
Nodes (5): EventsPayload, JobChanged, EventLog, Stopping, ServiceHTTPServer

### Community 160 - "get_settings"
Cohesion: 0.13
Nodes (17): fetch(), main(), probe(), seed(), settle(), wait_for_info(), raw_get(), settle() (+9 more)

### Community 161 - "gen-contract.mjs"
Cohesion: 0.17
Nodes (7): json-schema-to-typescript@16.0.0, here, outPath, schema, schemaPath, text, json-schema-to-typescript

### Community 162 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 163 - ".client"
Cohesion: 0.23
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 164 - "service_dir_fixture.py"
Cohesion: 0.39
Nodes (4): case(), digest_of(), main(), state_dir_for()

### Community 165 - "Rejection"
Cohesion: 0.24
Nodes (5): SourceError, ConjuraMmm, packages_to_parquet(), _truthy(), Upworthy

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

### Community 170 - "dependencies"
Cohesion: 0.22
Nodes (11): CapabilityRow, EnvelopeCapabilitiesPayload, parseReadiness(), ReadinessAnswer, day(), Capability(), DataScreen(), DataView() (+3 more)

### Community 171 - "_views.py"
Cohesion: 0.25
Nodes (7): Answer, Checks on the numbers, Startup and imports, Top 10 Python functions by self time, Verdict on a Rust port, What was measured, Where a cold answer spends its time, and what a Rust port would buy (7 Dec 2026)

### Community 172 - "changes"
Cohesion: 0.25
Nodes (8): name, outputs, runs-on, steps, changes, app, id, uses

### Community 175 - "with"
Cohesion: 0.25
Nodes (8): with, cache, cache-dependency-path, components, filters, node-version, package_json_file, workspaces

### Community 177 - "The local service"
Cohesion: 0.50
Nodes (4): Auth model, Run it, The local service, Threat model

### Community 178 - "UploadPlatform"
Cohesion: 0.17
Nodes (11): @testing-library/dom@10.4.2, @testing-library/jest-dom@8.0.0, engines, node, name, packageManager, private, type (+3 more)

### Community 179 - "steps"
Cohesion: 0.40
Nodes (6): steps, steps, if, name, run, working-directory

### Community 181 - "pytest"
Cohesion: 0.18
Nodes (9): dependencies, react@19.3.1, react-dom@19.3.1, @tauri-apps/api@2.13.0, @tauri-apps/plugin-os@2.4.0, root, react-dom, @tauri-apps/api (+1 more)

### Community 182 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.40
Nodes (3): cli_state(), foreign_port(), silent_port()

### Community 183 - "strategy"
Cohesion: 0.50
Nodes (4): strategy, os, fail-fast, matrix

### Community 184 - "permissions"
Cohesion: 0.50
Nodes (4): permissions, permissions, contents, pull-requests

### Community 185 - "on"
Cohesion: 0.50
Nodes (4): on, pull_request, push, branches

### Community 189 - "test_rules_src.py"
Cohesion: 0.23
Nodes (7): _rows(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), test_an_earlier_alias_wins_when_two_headers_map_to_one_column(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_zip_members_cannot_escape_the_destination()

### Community 190 - "Upload"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 192 - "CallError"
Cohesion: 0.83
Nodes (3): run(), check.sh script, skip()

## Knowledge Gaps
- **38 isolated node(s):** `Failed`, `Running`, `Starting`, `Launching`, `Looking` (+33 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1154 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **39 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `day()` connect `test_brief.py` to `get_settings`, `Launched`, `Popen`, `test_service.py`, `test_cli_client.py`, `synthetic.py`, `test_screens.py`, `connect_ledger`, `day`, `test_segment_ranking.py`, `day`, `app_fixtures.py`, `test_changes.py`, `io`, `Service`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Are the 59 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 59 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Failed`, `Running`, `Starting` to the rest of the system?**
  _38 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `api.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.0989247311827957 - nodes in this community are weakly interconnected._
- **Why does `get_settings()` connect `get_settings` to `pathlib`, `math`, `test_cli_client.py`, `numpy`, `Envelope`, `conftest.py`, `ga4.py`, `engine/__init__.py`, `SourceError`, `test_segment_ranking.py`, `cost.py`, `Service`, `Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)`, `hte.py`, `pandas`, `duckdb`, `adperf/__init__.py`, `Settings`, `connect_ledger`, `http.py`, `cli.py`, `ledger.py`, `test_ledger_split.py`, `backend.py`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._
- **Why does `install_fake_sklift()` connect `run_build` to `get_source`, `synthetic.py`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._