# Graph Report - job-result  (2026-12-06)

## Corpus Check
- 203 files · ~214,247 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2803 nodes · 8379 edges · 156 communities (115 shown, 41 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 1112 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6ef67796`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- get_source
- uplift_qini.py
- typer
- mapping.py
- test_cli_client.py
- _answers.py
- Build on authorized and first-party ad data
- numpy
- columns
- columns
- columns
- columns
- columns
- Estimate
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- SourceError
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- cost.py
- Jobs
- adperf
- test_engine.py
- test_changes.py
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- Honest ranges for segment click rate and change detection (24 Nov 2026)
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
- _brief.py
- pandas
- json
- _segments.py
- hte.py
- changes.py
- test_service.py
- thin_segments.py
- _segments.py
- Analysis
- test_upload_preview.py
- check
- Estimate
- SegmentRanking
- _views.py
- state.py
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_ledger_split.py
- adperf app prototype
- replay_conjura.py
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- duckdb
- routes.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- adperf engine core: candidate 2, the two-ledger engine
- engine/__init__.py
- Metric
- Handler
- numpy
- ctr_baseline.py
- pandas
- brief_eval.py
- Roadmap
- duckdb
- test_contract.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- fakes.py
- Results beside the earlier replays
- fixture
- adperf interface: CLI and desktop app
- install_fake_sklift
- Public data to fill adperf's gaps (2026-11-24)
- Results
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- _files.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- Snapshot
- Implementation reconciliation
- ranking_holdout.py
- ga360_sample.py
- http.py
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app.py
- First pass on the public datasets (10 Nov 2026)
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- Final numbers: say so, and answer (6 Dec 2026)
- test_calibration.py
- httpx
- ranges.py
- SkliftUplift
- Service
- first_pass.py
- _change_report.py
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- math
- The JSON contract
- App screen routes: home, campaign, segments
- _utf8_output
- README.md
- test_ga360_sample.py
- test_unmet.py
- conftest.py
- Envelope
- get_settings
- secrets.py
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- HfHubSource
- _Older
- test_rules_scoring.py
- Results: credibility (shipped)
- connect

## God Nodes (most connected - your core abstractions)
1. `day()` - 90 edges
2. `Envelope` - 74 edges
3. `Wire` - 71 edges
4. `SourceError` - 69 edges
5. `Estimate` - 54 edges
6. `Service` - 51 edges
7. `ingest_day()` - 51 edges
8. `connect_ledger()` - 50 edges
9. `Metric` - 48 edges
10. `get_source()` - 44 edges

## Surprising Connections (you probably didn't know these)
- `Long real data and the calibration floor (25 Nov 2026)` --references--> `correct()`  [INFERRED]
  docs/design/engine-core.md → src/adperf/engine/_calibration.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Reconciliation notes` --references--> `ScorecardRow`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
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
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (156 total, 41 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.29
Nodes (14): Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, Ga4Sample, HfReczoo (+6 more)

### Community 1 - "get_source"
Cohesion: 0.11
Nodes (31): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_lands_one_file_per_day_after_a_dry_run() (+23 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.12
Nodes (24): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+16 more)

### Community 3 - "typer"
Cohesion: 0.10
Nodes (17): analyze_ctr(), analyze_uplift(), build(), fetch(), init(), load(), _parse_options(), query() (+9 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (37): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+29 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.15
Nodes (27): _cli(), _fresh_ledger(), _grown(), history(), hold_ledger(), held(), later_minor(), request() (+19 more)

### Community 6 - "_answers.py"
Cohesion: 0.11
Nodes (54): The answer cache (6 Dec 2026), Layout, Answer, Envelope, _analyses(), _analysis_names(), answer(), answer_brief() (+46 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "numpy"
Cohesion: 0.23
Nodes (18): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+10 more)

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

### Community 14 - "Estimate"
Cohesion: 0.07
Nodes (44): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+36 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "SourceError"
Cohesion: 0.15
Nodes (5): SourceError, ConjuraMmm, packages_to_parquet(), _truthy(), Upworthy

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
Cohesion: 0.11
Nodes (4): JobRecord, Jobs, failed(), job_say()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.11
Nodes (30): Method, RunReport, explain_data(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores() (+22 more)

### Community 24 - "test_changes.py"
Cohesion: 0.18
Nodes (22): explain_text(), ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign() (+14 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 38 - "test_screens.py"
Cohesion: 0.20
Nodes (21): Unclear, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(), test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing() (+13 more)

### Community 46 - "day"
Cohesion: 0.11
Nodes (36): day(), ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run() (+28 more)

### Community 52 - "_brief.py"
Cohesion: 0.12
Nodes (36): Calibrated, Calibration, Honesty, NextStep, NoRecord, Say, _again(), brief_notes() (+28 more)

### Community 53 - "pandas"
Cohesion: 0.14
Nodes (13): Method, Reconciliation notes, band(), capture(), errors(), load(), main(), pct() (+5 more)

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_segments.py"
Cohesion: 0.18
Nodes (22): Reconciliation notes, The calibration defect (change-detection next-window ranges), call_of(), moved(), summarise(), ChangeDetection, DelayForecast, _from_row() (+14 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "test_service.py"
Cohesion: 0.14
Nodes (27): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+19 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.31
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.15
Nodes (25): Capability, CutProfile, DataProfile, detect(), has(), check(), min_events(), check() (+17 more)

### Community 61 - "Analysis"
Cohesion: 0.10
Nodes (13): Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon, Results: run time (+5 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "Estimate"
Cohesion: 0.24
Nodes (15): Done, drop(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping(), slow(), test_a_running_job_keeps_the_service_from_idling() (+7 more)

### Community 65 - "SegmentRanking"
Cohesion: 0.10
Nodes (18): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product, _additive_expectation() (+10 more)

### Community 66 - "_views.py"
Cohesion: 0.07
Nodes (84): No nulls, Package, Versions, The contract, _headline_line(), _run(), AnalysisRef, AvailableGroup (+76 more)

### Community 67 - "state.py"
Cohesion: 0.26
Nodes (9): only_the_user(), only_the_user_on_windows(), pid_alive(), _principals(), secure_dir(), ServiceInfo, state_dir(), StateError (+1 more)

### Community 68 - "load_parquet"
Cohesion: 0.07
Nodes (31): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Ranking noise (6 Dec 2026), The ledger is its own file (6 Dec 2026), Tradeoffs accepted (+23 more)

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.22
Nodes (14): Campaign, CellScale, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli() (+6 more)

### Community 72 - "test_ledger_split.py"
Cohesion: 0.23
Nodes (10): _counts(), held_open(), installed(), legacy(), _ok(), test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(), test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(), test_an_existing_install_moves_into_the_ledger_once() (+2 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "replay_conjura.py"
Cohesion: 0.18
Nodes (8): Download routes, QueryJobConfig, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_ga4_validates_dates_and_project()

### Community 76 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "duckdb"
Cohesion: 0.14
Nodes (28): add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), write_result(), channel_checks() (+20 more)

### Community 79 - "routes.py"
Cohesion: 0.13
Nodes (35): Failed, _answer(), Body, campaign(), changes(), commit(), work(), CommitRequest (+27 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.15
Nodes (13): _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_retries_5xx_with_exponential_backoff(), handler() (+5 more)

### Community 83 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "engine/__init__.py"
Cohesion: 0.18
Nodes (18): _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded(), _normalise(), prepare_upload(), PreparedUpload, _split_issue() (+10 more)

### Community 85 - "Metric"
Cohesion: 0.08
Nodes (35): Count ranges read as whole counts (6 Dec 2026), Shape, The three engine fixes together (6 Dec 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left (+27 more)

### Community 87 - "numpy"
Cohesion: 0.27
Nodes (9): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _synthetic_uplift() (+1 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "pandas"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 90 - "brief_eval.py"
Cohesion: 0.32
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 92 - "duckdb"
Cohesion: 0.11
Nodes (17): main(), raw_get(), settle(), warm(), main(), channels(), con(), countries() (+9 more)

### Community 93 - "test_contract.py"
Cohesion: 0.10
Nodes (14): _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_a_writer_still_rejects_a_field_the_contract_does_not_define(), test_an_envelope_survives_a_round_trip_through_json(), test_schema_has_no_null_anywhere(), test_schema_setup_can_run_again(), test_unknown_dimensions_are_refused_unless_file_local() (+6 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "fakes.py"
Cohesion: 0.39
Nodes (7): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), test_criteo_fetch_and_load(), handler(), test_criteo_zip_override(), handler()

### Community 97 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 98 - "fixture"
Cohesion: 0.14
Nodes (23): _adperf(), cli_state(), _dead_pid(), foreign_port(), _icacls_names(), _record(), _serve(), _service_env() (+15 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "install_fake_sklift"
Cohesion: 0.16
Nodes (16): _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, ScalarQueryParameter, _status() (+8 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Results"
Cohesion: 0.17
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "_files.py"
Cohesion: 0.25
Nodes (6): csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of(), hf_headers()

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Limits, Method, Method choice, Method note (27 Nov 2026), Reconciliation notes, What this means for the product

### Community 107 - "connect_ledger"
Cohesion: 0.11
Nodes (27): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Design, Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows() (+19 more)

### Community 108 - "Snapshot"
Cohesion: 0.12
Nodes (23): Next implementation step, Synthesis decision, Run time and storage, profile(), _by_day(), append_estimates(), append_upload(), campaign_accounts() (+15 more)

### Community 109 - "Implementation reconciliation"
Cohesion: 0.15
Nodes (19): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Second round (12 Nov 2026), Structure (Nov 2026), Third and fourth rounds (23 to 24 Nov 2026) (+11 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "ga360_sample.py"
Cohesion: 0.17
Nodes (7): _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials(), _days()

### Community 112 - "http.py"
Cohesion: 0.08
Nodes (12): Rules, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+4 more)

### Community 113 - "cli.py"
Cohesion: 0.12
Nodes (20): choose(), brief_cmd(), capabilities_cmd(), changes_cmd(), _confirmed(), _day(), _decide(), _emit() (+12 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app.py"
Cohesion: 0.15
Nodes (6): Concurrency, JobChanged, LedgerChanged, EventLog, Stopping, ServiceHTTPServer

### Community 116 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "test_calibration.py"
Cohesion: 0.27
Nodes (12): _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_later_window_count_range_reads_as_whole_counts(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_an_outcome_equal_to_the_count_already_seen_is_never_just_outside_the_corrected_range() (+4 more)

### Community 122 - "httpx"
Cohesion: 0.15
Nodes (9): test_ctr_baseline_on_fixture(), test_version_must_be_a_number(), test_cache_serves_repeat_gets(), test_rate_limit_is_per_host(), test_secret_comes_from_env_first(), test_teads_from_local_file(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only() (+1 more)

### Community 123 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 124 - "SkliftUplift"
Cohesion: 0.36
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "Service"
Cohesion: 0.13
Nodes (5): _refuse_stopping(), Service, _prepared(), _require_campaign(), why()

### Community 126 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 127 - "_change_report.py"
Cohesion: 0.19
Nodes (17): Reconciliation notes, _upload_ids(), _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season() (+9 more)

### Community 128 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 130 - "The JSON contract"
Cohesion: 0.33
Nodes (5): One row per analysis, every reason inside, Regenerate the schema, The JSON contract, Version rule, Who writes sentences

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "_utf8_output"
Cohesion: 0.18
Nodes (6): make(), engine_ledger(), test_a_read_that_outlasts_the_drain_is_interrupted_and_the_ledger_still_closes(), test_stopping_under_traffic_always_releases_the_ledger_and_removes_the_file(), test_the_answers_match_the_engine(), Traffic

### Community 133 - "README.md"
Cohesion: 0.14
Nodes (10): Attribution, Column notes, Data sources, Auth model, Run it, The local service, Threat model, Excluded sources (+2 more)

### Community 134 - "test_ga360_sample.py"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.25
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 137 - "Envelope"
Cohesion: 0.07
Nodes (31): Routes, The three screens are slices of the run, with their own cache keys, Backend, Local, LocalUpload, _refusal_text(), Remote, RemoteUpload (+23 more)

### Community 138 - "get_settings"
Cohesion: 0.16
Nodes (11): serve_cmd(), service_status(), service_stop(), get_settings(), Settings, Probe, probe(), stop() (+3 more)

### Community 139 - "secrets.py"
Cohesion: 0.37
Nodes (10): secret_set(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 140 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 143 - "test_rules_scoring.py"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 144 - "Results: credibility (shipped)"
Cohesion: 0.50
Nodes (4): Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Explaining the numbers, Results: credibility (shipped)

### Community 148 - "connect"
Cohesion: 0.17
Nodes (7): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 782 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ChangeDetection` connect `_segments.py` to `_answers.py`, `Change detection for the weekly review`, `Snapshot`, `Implementation reconciliation`, `_brief.py`, `Metric`, `_segments.py`, `Analysis`, `_change_report.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 41 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 41 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `get_source` be split into smaller, more focused modules?**
  _Cohesion score 0.10609756097560975 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `Service` to `state.py`, `_utf8_output`, `test_cli_client.py`, `test_screens.py`, `get_settings`, `routes.py`, `cli.py`, `app.py`, `Jobs`, `Handler`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12091038406827881 - nodes in this community are weakly interconnected._
- **Why does `correct()` connect `Metric` to `Results beside the earlier replays`, `Implementation reconciliation`, `pandas`, `_segments.py`, `Analysis`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._