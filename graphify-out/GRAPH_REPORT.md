# Graph Report - quick-check  (2026-12-07)

## Corpus Check
- 287 files · ~256,748 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 20 file(s) not represented in the graph (top: (none) 8, .csv 6, .example 1)

## Summary
- 3779 nodes · 10445 edges · 200 communities (160 shown, 40 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1220 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d13af7d7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Source
- Brief.tsx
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
- _ingest.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- .__init__
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- cost.py
- Jobs
- adperf
- day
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
- ingest_day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _say.py
- state.rs
- json
- _changes.py
- hte.py
- pandas
- Client
- thin_segments.py
- _segments.py
- load_parquet
- test_upload_preview.py
- with
- Done
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- _views.py
- connect
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_brief.py
- app_fixtures.py
- raw.conjura_mmm
- pathlib
- adperf desktop prototype
- devDependencies
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- adperf/__init__.py
- service.rs
- Honest ranges for segment click rate and change detection (24 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- test_http.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- get_source
- Metric
- Results beside the earlier replays
- Snapshot
- ctr_baseline.py
- Implementation reconciliation
- brief_eval.py
- Campaign.tsx
- teads.py
- test_contract.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- _brief.py
- Changes.tsx
- test_service.py
- adperf interface: CLI and desktop app
- serve-smoke
- Public data to fill adperf's gaps (2026-11-24)
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- state.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- startup.rs
- Analysis
- duckdb
- ga360_sample.py
- http.py
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app
- Refusal
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- pytest
- shared.tsx
- test_calibration.py
- get_settings
- test_ledger_split.py
- sklift_uplift.py
- routes.py
- Calibration after the whole-number snap (6 Dec 2026)
- test_app_fixtures.py
- lib.rs
- math
- test_rules_scoring.py
- App screen routes: home, campaign, segments
- Roadmap
- README.md
- FakeBigQuery
- test_unmet.py
- settings
- Envelope
- Overview.tsx
- secrets.py
- first_pass.py
- ga4.py
- route.rs
- schema.py
- Launched
- App.tsx
- api.ts
- test_no_comments.py
- Record.tsx
- tauri.conf.json
- compilerOptions
- First pass on the public datasets (10 Nov 2026)
- Brief.test.tsx
- Final numbers: say so, and answer (6 Dec 2026)
- Service
- _ledger.py
- run_build
- Handler
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- app.py
- ledger.py
- gen-contract.mjs
- adperf engine core: candidate 2, the two-ledger engine
- .client
- fakes.py
- SourceError
- app-checks
- scripts
- default.json
- adperf desktop app
- Data.tsx
- Where a cold answer spends its time, and what a Rust port would buy (7 Dec 2026)
- changes
- with
- adperf-app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- package.json
- steps
- test_mapping.py
- main.tsx
- fixture
- strategy
- permissions
- on
- Failure
- docker-test.sh
- test_a_handler_that_starts_new_queries_after_the_drain_cannot_stop_the_ledger_closing
- io
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- A year of real data: the GA360 replay (25 Nov 2026)
- check.sh script
- commit
- test_rules_engine.py
- @types/react@19.3.3
- typescript@7.0.2
- vite@8.4.1
- _utf8_output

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
- `Method` --references--> `fit_additive()`  [INFERRED]
  docs/findings/2026-11-cost.md → scripts/hte.py
- `Pass rule, fixed before the runs` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-ranges.md → scripts/replay_common.py
- `Reconciliation notes` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-segment-defaults.md → scripts/replay_common.py
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Method` --references--> `tau()`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → scripts/upworthy_creative.py

## Import Cycles
- 1-file cycle: `app/src-tauri/src/service.rs -> app/src-tauri/src/service.rs`
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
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

## Communities (200 total, 40 thin omitted)

### Community 0 - "Source"
Cohesion: 0.30
Nodes (14): Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, Ga4Sample, HfReczoo (+6 more)

### Community 1 - "Brief.tsx"
Cohesion: 0.10
Nodes (29): BriefPayload, FollowUp, Pick, Say, SegmentRef, BriefAnswer, decide(), Decided (+21 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.15
Nodes (18): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+10 more)

### Community 3 - "contract.ts"
Cohesion: 0.03
Nodes (59): AdperfContract, AvailableGroup, Calibrated, Calibration, CapabilitiesPayload, ChangeTotals, Clear, Confidence (+51 more)

### Community 4 - "mapping.py"
Cohesion: 0.13
Nodes (18): _decode(), _empty_frame(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header() (+10 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.19
Nodes (28): _cli(), _fresh_ledger(), _grown(), hold_ledger(), held(), later_minor(), request(), start_service() (+20 more)

### Community 6 - "engine/__init__.py"
Cohesion: 0.12
Nodes (46): The answer cache (6 Dec 2026), Layout, Routes, The three screens are slices of the run, with their own cache keys, Answer, CampaignPayload, HomePayload, SegmentsPayload (+38 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "numpy"
Cohesion: 0.14
Nodes (27): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+19 more)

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
Cohesion: 0.20
Nodes (13): _cell_duplicates(), ingest_rows(), is_loaded(), _normalise(), prepare_upload(), _split_issue(), UploadBlocked, UploadReport (+5 more)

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

### Community 21 - "Jobs"
Cohesion: 0.15
Nodes (3): JobRecord, Jobs, Stopping

### Community 22 - "adperf"
Cohesion: 0.10
Nodes (20): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+12 more)

### Community 23 - "day"
Cohesion: 0.10
Nodes (37): explain_data(), day(), _answers(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell(), _run_days() (+29 more)

### Community 24 - "test_changes.py"
Cohesion: 0.18
Nodes (22): explain_text(), ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign() (+14 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "_types.py"
Cohesion: 0.18
Nodes (23): Shape, Reconciliation notes, The calibration defect (change-detection next-window ranges), DataProfile, Scope, ChangeDetection, DelayForecast, _from_row() (+15 more)

### Community 38 - "test_screens.py"
Cohesion: 0.21
Nodes (20): read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(), test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing(), test_a_campaign_with_no_data_by_the_asked_day_is_not_found_and_queues_nothing() (+12 more)

### Community 46 - "ingest_day"
Cohesion: 0.10
Nodes (25): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+17 more)

### Community 52 - "_say.py"
Cohesion: 0.07
Nodes (54): Honesty, NextStep, Say, Brief, FollowUp, Pick, ChangeReport, PreparedUpload (+46 more)

### Community 53 - "state.rs"
Cohesion: 0.08
Nodes (30): broken_service_json_is_none(), Case, digest_matches_python_for_every_fixture_path(), DirCase, empty_local_app_data_falls_back_to_the_profile(), family(), FILE, Fixture (+22 more)

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_changes.py"
Cohesion: 0.12
Nodes (22): Reconciliation notes (deviations from engine-core.md), Reconciliation notes, call_of(), Change, changes(), moved(), summarise(), _by_day() (+14 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "pandas"
Cohesion: 0.15
Nodes (16): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+8 more)

### Community 58 - "Client"
Cohesion: 0.16
Nodes (27): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+19 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.32
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.10
Nodes (34): Ranking noise (6 Dec 2026), Capability, CutProfile, detect(), has(), check(), min_events(), check() (+26 more)

### Community 61 - "load_parquet"
Cohesion: 0.17
Nodes (12): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), table_exists() (+4 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "with"
Cohesion: 0.06
Nodes (39): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+31 more)

### Community 64 - "Done"
Cohesion: 0.16
Nodes (16): Done, _Older, drop(), log_older(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping() (+8 more)

### Community 65 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "_views.py"
Cohesion: 0.06
Nodes (89): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _job(), _run() (+81 more)

### Community 67 - "connect"
Cohesion: 0.10
Nodes (13): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, Package (+5 more)

### Community 68 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 69 - "test_brief.py"
Cohesion: 0.23
Nodes (10): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(), test_rejected_advice_is_not_shown_again(), test_the_brief_covers_every_recommendation_the_run_made() (+2 more)

### Community 70 - "app_fixtures.py"
Cohesion: 0.12
Nodes (24): approve_top_two(), big_c4(), build(), Case, plain(), stepped(), uneven(), with_as_of() (+16 more)

### Community 72 - "pathlib"
Cohesion: 0.23
Nodes (6): safe_part(), csv_to_parquet(), extract_members(), gunzip(), md5_of(), hf_headers()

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
Cohesion: 0.08
Nodes (39): Method, Reconciliation notes, main(), raw_get(), settle(), warm(), add_ranking_and_totals(), day_totals() (+31 more)

### Community 79 - "service.rs"
Cohesion: 0.08
Nodes (24): a_closed_port_is_stale(), a_wrong_token_is_foreign_not_up(), agent(), CallError, NotRunning, Unreachable, Unreadable, FakeService (+16 more)

### Community 80 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "test_http.py"
Cohesion: 0.13
Nodes (15): TokenBucket, _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_retries_5xx_with_exponential_backoff(), handler() (+7 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "get_source"
Cohesion: 0.09
Nodes (37): get_source(), kuairec_matrix(), parquet_bytes(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month() (+29 more)

### Community 85 - "Metric"
Cohesion: 0.05
Nodes (48): Count ranges read as whole counts (6 Dec 2026), The three engine fixes together (6 Dec 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped (+40 more)

### Community 86 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 87 - "Snapshot"
Cohesion: 0.20
Nodes (11): Next implementation step, Synthesis decision, profile(), _cut_cte(), _entity_col(), _name_col(), Snapshot, _sum_measures() (+3 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "Implementation reconciliation"
Cohesion: 0.16
Nodes (18): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Second round (12 Nov 2026), Structure (Nov 2026), Third and fourth rounds (23 to 24 Nov 2026) (+10 more)

### Community 90 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Campaign.tsx"
Cohesion: 0.08
Nodes (42): CampaignPayload, DaysGroup, Estimated, SegmentCut, SegmentsPayload, ChartDay, DayChart(), cents (+34 more)

### Community 92 - "teads.py"
Cohesion: 0.54
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 93 - "test_contract.py"
Cohesion: 0.27
Nodes (9): Range, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_a_writer_still_rejects_a_field_the_contract_does_not_define(), test_an_envelope_survives_a_round_trip_through_json() (+1 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "_brief.py"
Cohesion: 0.15
Nodes (20): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+12 more)

### Community 97 - "Changes.tsx"
Cohesion: 0.10
Nodes (29): ChangesPayload, Driver, EnvelopeChangesPayload, TooEarlyChange, call(), ChangesAnswer, loadJob(), parseChanges() (+21 more)

### Community 98 - "test_service.py"
Cohesion: 0.12
Nodes (25): _adperf(), _dead_pid(), engine_ledger(), _icacls_names(), _record(), _serve(), _service_env(), _stop_and_reap() (+17 more)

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
Cohesion: 0.15
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "state.py"
Cohesion: 0.26
Nodes (9): only_the_user(), only_the_user_on_windows(), _principals(), secure_dir(), ServiceInfo, state_dir(), StateError, write_info() (+1 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.15
Nodes (23): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _cli(), _filled() (+15 more)

### Community 108 - "startup.rs"
Cohesion: 0.07
Nodes (33): a_live_service_goes_straight_to_running_without_launching(), a_missing_file_launches_then_opens_then_runs(), a_missing_program_fails_with_engine_missing(), a_newer_major_contract_is_a_mismatch_and_not_running(), a_second_service_on_the_ledger_is_data_in_use(), a_stale_file_is_replaced_by_a_launch(), Alive, an_engine_that_never_writes_service_json_times_out() (+25 more)

### Community 109 - "Analysis"
Cohesion: 0.10
Nodes (16): Decisions for the product owner, Answer, Criteo, GA4, Limits, Method, Product decisions left open, Reconciliation notes (+8 more)

### Community 110 - "duckdb"
Cohesion: 0.19
Nodes (16): main(), family(), judge(), main(), scored(), summary(), ga4_next_week(), hold() (+8 more)

### Community 111 - "ga360_sample.py"
Cohesion: 0.22
Nodes (6): _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials()

### Community 112 - "http.py"
Cohesion: 0.10
Nodes (9): Rules, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+1 more)

### Community 113 - "cli.py"
Cohesion: 0.08
Nodes (35): choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _confirmed() (+27 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app"
Cohesion: 0.22
Nodes (9): defaults, if, name, needs, runs-on, timeout-minutes, run, app (+1 more)

### Community 116 - "Refusal"
Cohesion: 0.17
Nodes (21): _answer(), campaign(), changes(), decision(), _dimensions(), events(), home(), job() (+13 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "pytest"
Cohesion: 0.10
Nodes (20): _qini_point(), test_ctr_baseline_on_fixture(), test_ctr_baseline_on_warehouse(), test_evaluate_uplift_on_fixture(), test_numpy_logit_recovers_coefficients(), test_qini_coefficient_hand_computed(), test_qini_curve_hand_computed(), test_qini_reference_points() (+12 more)

### Community 120 - "shared.tsx"
Cohesion: 0.10
Nodes (30): EnvelopeExplainPayload, ExplainPayload, Subject, Answer, ExplainAnswer, isCallError(), parseExplain(), Reply (+22 more)

### Community 121 - "test_calibration.py"
Cohesion: 0.13
Nodes (23): Why the bias is the total ratio, _calibrated_predictions(), _few_campaigns_convert_export(), _is_whole(), _many_small_campaigns_export(), _run(), _skewed_small_campaigns_export(), test_a_baseline_missing_from_some_forecasts_is_left_out_of_the_scorecard() (+15 more)

### Community 122 - "get_settings"
Cohesion: 0.14
Nodes (9): serve_cmd(), service_status(), service_stop(), get_settings(), Settings, stop(), info_path(), read_info() (+1 more)

### Community 123 - "test_ledger_split.py"
Cohesion: 0.23
Nodes (10): _counts(), held_open(), installed(), legacy(), _ok(), test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(), test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(), test_an_existing_install_moves_into_the_ledger_once() (+2 more)

### Community 124 - "sklift_uplift.py"
Cohesion: 0.36
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "routes.py"
Cohesion: 0.09
Nodes (19): FinishedJob, HelloPayload, Job, Probe, probe(), Body, CommitRequest, _committed() (+11 more)

### Community 126 - "Calibration after the whole-number snap (6 Dec 2026)"
Cohesion: 0.14
Nodes (13): Answer, Calibration after the whole-number snap (6 Dec 2026), Change detection on GA360, Criteo before and after, GA360 before and after, Real numbers against the offline ones, Reproduce, The rule (+5 more)

### Community 127 - "test_app_fixtures.py"
Cohesion: 0.15
Nodes (6): built(), committed(), same_payload(), test_payloads_differing_only_in_the_last_float_digit_are_the_same(), test_the_committed_web_fixtures_are_what_the_real_service_serves_now(), test_the_segments_fixtures_cover_a_clear_lead_and_each_way_to_be_unclear()

### Community 128 - "lib.rs"
Cohesion: 0.11
Nodes (19): apply_material(), begin_startup(), blocking_fetch(), call(), CALL_TIMEOUT, decide(), fetch(), Idle (+11 more)

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 130 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 133 - "README.md"
Cohesion: 0.10
Nodes (16): Attribution, Column notes, Data sources, No nulls, One row per analysis, every reason inside, Regenerate the schema, The JSON contract, Versions (+8 more)

### Community 134 - "FakeBigQuery"
Cohesion: 0.18
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "settings"
Cohesion: 0.22
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 137 - "Envelope"
Cohesion: 0.10
Nodes (18): Version rule, Backend, _has_result(), Local, LocalUpload, _refusal_text(), Remote, RemoteUpload (+10 more)

### Community 138 - "Overview.tsx"
Cohesion: 0.13
Nodes (23): CampaignRow, HomePayload, Reason, UnavailableGroup, HomeAnswer, parseHome(), CampaignTable(), Empty() (+15 more)

### Community 139 - "secrets.py"
Cohesion: 0.37
Nodes (10): secret_set(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 140 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 141 - "ga4.py"
Cohesion: 0.57
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 142 - "route.rs"
Cohesion: 0.06
Nodes (35): a_decision_becomes_the_body_the_service_takes(), a_decision_cannot_carry_a_path_or_extra_fields(), a_decision_needs_a_clean_id(), a_decision_note_is_capped_and_plain(), a_decision_takes_only_approved_or_rejected(), Day, day(), Decision (+27 more)

### Community 143 - "schema.py"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 144 - "Launched"
Cohesion: 0.09
Nodes (8): Brings, Dies, Gone, Launched, Launcher, Missing, Never, ServeProcess

### Community 145 - "App.tsx"
Cohesion: 0.11
Nodes (31): beginStartup(), onStartup(), startupState(), windowMaterial(), App(), loadBrief(), ScreensProps, TITLES (+23 more)

### Community 146 - "api.ts"
Cohesion: 0.10
Nodes (24): Computing, EnvelopeCampaignPayload, EnvelopeSegmentsPayload, Failed, Job, StaleAnswer, CallError, CampaignAnswer (+16 more)

### Community 147 - "test_no_comments.py"
Cohesion: 0.23
Nodes (13): _app_files(), app_violations(), c_style_comments(), _is_cli_command(), other_violations(), _python_files(), shell_comments(), test_app_code_carries_no_comments() (+5 more)

### Community 148 - "Record.tsx"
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

### Community 152 - "Brief.test.tsx"
Cohesion: 0.10
Nodes (11): EnvelopeBriefPayload, EnvelopeHomePayload, parseBrief(), bodies, briefCount(), followEnv, fresh(), job (+3 more)

### Community 153 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 154 - "Service"
Cohesion: 0.13
Nodes (12): build_all(), decision_reply(), fetch(), main(), resolved(), settings_in(), Service, ServiceHTTPServer (+4 more)

### Community 155 - "_ledger.py"
Cohesion: 0.10
Nodes (42): Concurrency, Run time and storage, Design, What to do instead, Versions and tests, ScoreTable, commit_upload(), append_estimates() (+34 more)

### Community 156 - "run_build"
Cohesion: 0.10
Nodes (23): Download routes, _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, QueryJobConfig (+15 more)

### Community 157 - "Handler"
Cohesion: 0.17
Nodes (4): exists(), split(), refusal(), Handler

### Community 158 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 159 - "app.py"
Cohesion: 0.17
Nodes (5): EventsPayload, JobChanged, LedgerChanged, _refuse_stopping(), EventLog

### Community 160 - "ledger.py"
Cohesion: 0.20
Nodes (10): fetch(), main(), probe(), seed(), settle(), wait_for_info(), _copy_rows(), LedgerError (+2 more)

### Community 161 - "gen-contract.mjs"
Cohesion: 0.17
Nodes (7): json-schema-to-typescript@16.0.0, here, outPath, schema, schemaPath, text, json-schema-to-typescript

### Community 162 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.20
Nodes (9): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Calibration after the snap (6 Dec 2026), Calibration bias on all-zero strata (6 Dec 2026), Moved from code (27 Nov 2026), Open questions and risks, Problem, Tradeoffs accepted (+1 more)

### Community 164 - "fakes.py"
Cohesion: 0.18
Nodes (9): case(), digest_of(), main(), state_dir_for(), criteo_tsv(), criteo_tsv_gz(), criteo_zip(), handler() (+1 more)

### Community 165 - "SourceError"
Cohesion: 0.27
Nodes (5): SourceError, _lit(), packages_to_parquet(), _truthy(), Upworthy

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
Cohesion: 0.22
Nodes (11): CapabilityRow, EnvelopeCapabilitiesPayload, parseReadiness(), ReadinessAnswer, day(), Capability(), DataScreen(), DataView() (+3 more)

### Community 171 - "Where a cold answer spends its time, and what a Rust port would buy (7 Dec 2026)"
Cohesion: 0.22
Nodes (8): Answer, Checks on the numbers, Startup and imports, Time split per answer kind, Top 10 Python functions by self time, Verdict on a Rust port, What was measured, Where a cold answer spends its time, and what a Rust port would buy (7 Dec 2026)

### Community 172 - "changes"
Cohesion: 0.25
Nodes (8): name, outputs, runs-on, steps, changes, app, id, uses

### Community 175 - "with"
Cohesion: 0.25
Nodes (8): with, cache, cache-dependency-path, components, filters, node-version, package_json_file, workspaces

### Community 177 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 178 - "package.json"
Cohesion: 0.17
Nodes (11): @testing-library/dom@10.4.2, @testing-library/jest-dom@8.0.0, engines, node, name, packageManager, private, type (+3 more)

### Community 179 - "steps"
Cohesion: 0.40
Nodes (6): steps, steps, if, name, run, working-directory

### Community 180 - "test_mapping.py"
Cohesion: 0.26
Nodes (10): _map(), test_generic_japanese_headers_and_cli_currency(), test_google_ads_utf16_with_titles_totals_and_percentages(), test_header_currency_beats_cli_currency(), test_japanese_meta_cp932_with_total_row(), test_meta_export(), test_missing_date_column_is_an_error(), test_normalise_header_extracts_currency() (+2 more)

### Community 181 - "main.tsx"
Cohesion: 0.18
Nodes (9): dependencies, react@19.3.1, react-dom@19.3.1, @tauri-apps/api@2.13.0, @tauri-apps/plugin-os@2.4.0, root, react-dom, @tauri-apps/api (+1 more)

### Community 182 - "fixture"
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

### Community 186 - "Failure"
Cohesion: 0.22
Nodes (9): major(), major_reads_the_first_number(), contract_ok(), Failure, ContractMismatch, DataInUse, EngineExited, EngineMissing (+1 more)

### Community 189 - "io"
Cohesion: 0.48
Nodes (3): _rows(), avazu_zip(), uplift_csv()

### Community 190 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 191 - "A year of real data: the GA360 replay (25 Nov 2026)"
Cohesion: 0.40
Nodes (4): A year of real data: the GA360 replay (25 Nov 2026), Answer, Limits, What this means for the product

### Community 192 - "check.sh script"
Cohesion: 0.83
Nodes (3): run(), check.sh script, skip()

### Community 193 - "commit"
Cohesion: 0.67
Nodes (3): commit(), work(), work()

## Knowledge Gaps
- **38 isolated node(s):** `adperf-app`, `Mica`, `Glass`, `None`, `Approved` (+33 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1153 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ChangeDetection` connect `_types.py` to `engine/__init__.py`, `Change detection for the weekly review`, `Analysis`, `_say.py`, `Metric`, `Snapshot`, `_changes.py`, `_segments.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Are the 59 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 59 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf-app`, `Mica`, `Glass` to the rest of the system?**
  _38 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Brief.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0989247311827957 - nodes in this community are weakly interconnected._
- **Why does `Decision` connect `route.rs` to `lib.rs`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14838709677419354 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `Source`, `.client`, `pathlib`, `ga360_sample.py`, `cli.py`, `.__init__`, `get_source`, `pytest`, `ctr_baseline.py`, `sklift_uplift.py`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._