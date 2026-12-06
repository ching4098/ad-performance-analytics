# Graph Report - job-result  (2026-12-06)

## Corpus Check
- 202 files · ~211,373 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2783 nodes · 8502 edges · 150 communities (117 shown, 33 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1204 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f0a516f6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- test_upworthy.py
- uplift_qini.py
- cli.py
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
- render.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- Upworthy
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
- _say.py
- json
- _ledger.py
- hte.py
- changes.py
- Client
- thin_segments.py
- _segments.py
- _changes.py
- test_upload_preview.py
- check
- Done
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- _views.py
- Refusal
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_ledger_split.py
- adperf app prototype
- Job
- staging.stg_ga360_sessions
- First pass on the public datasets (10 Nov 2026)
- updates
- duckdb
- routes.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- _ingest.py
- Metric
- Handler
- config.py
- ctr_baseline.py
- pandas
- brief_eval.py
- Score
- research.py
- test_contract.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- get_source
- Results beside the earlier replays
- test_service.py
- adperf interface: CLI and desktop app
- run_build
- Public data to fill adperf's gaps (2026-11-24)
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- _files.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- Snapshot
- Structure (Nov 2026)
- ranking_holdout.py
- SourceError
- http.py
- ledger.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app.py
- engine_ledger
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- .__init__
- Final numbers: say so, and answer (6 Dec 2026)
- test_calibration.py
- test_rules_src.py
- SegmentRanking
- SkliftUplift
- Service
- first_pass.py
- engine/__init__.py
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- math
- Scraping policy
- App screen routes: home, campaign, segments
- _utf8_output
- README.md
- test_ga360_sample.py
- test_unmet.py
- conftest.py
- Envelope
- state.py
- secrets.py
- teads.py
- .client
- _result_command
- test_rules_scoring.py
- hashlib
- ranges.py
- Architecture
- Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026)
- get_settings
- _Older

## God Nodes (most connected - your core abstractions)
1. `day()` - 90 edges
2. `Envelope` - 88 edges
3. `Wire` - 71 edges
4. `SourceError` - 69 edges
5. `Service` - 58 edges
6. `Estimate` - 54 edges
7. `ingest_day()` - 51 edges
8. `connect_ledger()` - 50 edges
9. `Say` - 48 edges
10. `Metric` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `fit_additive()`  [INFERRED]
  docs/findings/2026-11-cost.md → scripts/hte.py
- `Pass rule, fixed before the runs` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-ranges.md → scripts/replay_common.py
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Method` --references--> `tau()`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → scripts/upworthy_creative.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py

## Import Cycles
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
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (150 total, 33 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.31
Nodes (10): Capability, register(), Route, Source, CriteoUplift, KuaiRec, LambdaMemorability, MetaAdLibrary (+2 more)

### Community 1 - "test_upworthy.py"
Cohesion: 0.36
Nodes (5): _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(), test_fixture_undeployed_header_lands_with_the_same_columns()

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (26): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+18 more)

### Community 3 - "cli.py"
Cohesion: 0.07
Nodes (37): choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _confirmed() (+29 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (37): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+29 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.17
Nodes (29): _cli(), _fresh_ledger(), _grown(), history(), hold_ledger(), held(), later_minor(), request() (+21 more)

### Community 6 - "_answers.py"
Cohesion: 0.18
Nodes (34): The answer cache (6 Dec 2026), Layout, Answer, _analyses(), _analysis_names(), answer(), answer_brief(), answer_campaign() (+26 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "numpy"
Cohesion: 0.22
Nodes (19): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+11 more)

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

### Community 14 - "render.py"
Cohesion: 0.15
Nodes (24): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _job(), _run() (+16 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "Upworthy"
Cohesion: 0.38
Nodes (3): packages_to_parquet(), _truthy(), Upworthy

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "cost.py"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "Jobs"
Cohesion: 0.11
Nodes (3): EventLog, Jobs, failed()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.12
Nodes (28): Method, RunReport, explain_data(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores() (+20 more)

### Community 24 - "test_changes.py"
Cohesion: 0.11
Nodes (31): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point() (+23 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 38 - "test_screens.py"
Cohesion: 0.20
Nodes (21): Campaign, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(), test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing() (+13 more)

### Community 46 - "day"
Cohesion: 0.11
Nodes (34): day(), ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run() (+26 more)

### Community 52 - "_brief.py"
Cohesion: 0.11
Nodes (25): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+17 more)

### Community 53 - "_say.py"
Cohesion: 0.09
Nodes (47): Calibration, Honesty, NextStep, NoRecord, Say, ChangeReport, _to_row(), _again() (+39 more)

### Community 54 - "json"
Cohesion: 0.14
Nodes (15): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+7 more)

### Community 55 - "_ledger.py"
Cohesion: 0.17
Nodes (28): Shape, Reconciliation notes, Reconciliation notes (deviations from engine-core.md), The calibration defect (change-detection next-window ranges), call_of(), moved(), summarise(), ChangeDetection (+20 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "Client"
Cohesion: 0.14
Nodes (25): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+17 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.32
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.12
Nodes (27): Analysis, Capability, CutProfile, DataProfile, detect(), has(), check(), min_events() (+19 more)

### Community 61 - "_changes.py"
Cohesion: 0.19
Nodes (15): Reconciliation notes, _by_day(), _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season() (+7 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "Done"
Cohesion: 0.24
Nodes (15): Done, drop(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping(), slow(), test_a_running_job_keeps_the_service_from_idling() (+7 more)

### Community 65 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.20
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 66 - "_views.py"
Cohesion: 0.08
Nodes (70): Versions, AnalysisRef, CampaignPayload, CampaignRow, CapabilityRow, ChangeBase, ChangeTotals, Clear (+62 more)

### Community 67 - "Refusal"
Cohesion: 0.13
Nodes (14): Body, commit(), work(), CommitRequest, _committed(), decision(), work(), DecisionRequest (+6 more)

### Community 68 - "load_parquet"
Cohesion: 0.18
Nodes (12): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), table_exists() (+4 more)

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.25
Nodes (13): DatedRows, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 72 - "test_ledger_split.py"
Cohesion: 0.23
Nodes (10): _counts(), held_open(), installed(), legacy(), _ok(), test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(), test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(), test_an_existing_install_moves_into_the_ledger_once() (+2 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "Job"
Cohesion: 0.21
Nodes (8): Version rule, Concurrency, The three screens are slices of the run, with their own cache keys, FinishedJob, Job, LedgerChanged, JobRecord, job_say()

### Community 76 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "duckdb"
Cohesion: 0.12
Nodes (31): main(), add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), segment_ranking() (+23 more)

### Community 79 - "routes.py"
Cohesion: 0.22
Nodes (20): _answer(), campaign(), changes(), events(), hello(), home(), job(), jobs() (+12 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.09
Nodes (23): TokenBucket, test_a_writer_still_rejects_a_field_the_contract_does_not_define(), _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all() (+15 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "_ingest.py"
Cohesion: 0.20
Nodes (15): _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded(), _normalise(), prepare_upload(), PreparedUpload, _split_issue() (+7 more)

### Community 85 - "Metric"
Cohesion: 0.06
Nodes (37): Count ranges read as whole counts (6 Dec 2026), The three engine fixes together (6 Dec 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped (+29 more)

### Community 86 - "Handler"
Cohesion: 0.15
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 87 - "config.py"
Cohesion: 0.20
Nodes (9): raw_get(), settle(), warm(), channels(), con(), countries(), delay(), overview() (+1 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "pandas"
Cohesion: 0.16
Nodes (12): Method, Reconciliation notes, band(), capture(), errors(), load(), main(), pct() (+4 more)

### Community 90 - "brief_eval.py"
Cohesion: 0.32
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Score"
Cohesion: 0.08
Nodes (20): Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon, Results: run time (+12 more)

### Community 92 - "research.py"
Cohesion: 0.33
Nodes (7): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift()

### Community 93 - "test_contract.py"
Cohesion: 0.12
Nodes (20): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Who writes sentences, The contract, Estimated (+12 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "get_source"
Cohesion: 0.11
Nodes (33): get_source(), criteo_tsv(), criteo_tsv_gz(), criteo_zip(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run() (+25 more)

### Community 97 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 98 - "test_service.py"
Cohesion: 0.14
Nodes (24): _adperf(), cli_state(), _dead_pid(), foreign_port(), _icacls_names(), _record(), _serve(), _service_env() (+16 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "run_build"
Cohesion: 0.10
Nodes (23): Download routes, _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, QueryJobConfig (+15 more)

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

### Community 105 - "_files.py"
Cohesion: 0.22
Nodes (9): safe_part(), CriteoAttribution, csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of(), hf_headers() (+1 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.20
Nodes (18): connect_ledger(), _cli(), _filled(), test_a_ledger_with_no_scored_forecast_has_nothing_scored_in_both_tables(), test_an_unavailable_number_must_carry_a_reason(), test_brief_and_changes_json_validate_and_match_their_text(), test_capabilities_json_has_one_row_per_analysis_and_scope_with_all_its_reasons(), test_every_wire_literal_lists_exactly_the_engines_values() (+10 more)

### Community 108 - "Snapshot"
Cohesion: 0.10
Nodes (29): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Next implementation step (+21 more)

### Community 109 - "Structure (Nov 2026)"
Cohesion: 0.24
Nodes (12): Structure (Nov 2026), Third and fourth rounds (23 to 24 Nov 2026), What changed, _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _final_platforms() (+4 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "SourceError"
Cohesion: 0.15
Nodes (9): SourceError, _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials(), _days() (+1 more)

### Community 112 - "http.py"
Cohesion: 0.09
Nodes (8): CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling, _with_params()

### Community 113 - "ledger.py"
Cohesion: 0.39
Nodes (4): _copy_rows(), LedgerError, LedgerInUse, _move_from_warehouse()

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 116 - "engine_ledger"
Cohesion: 0.18
Nodes (6): make(), engine_ledger(), test_a_read_that_outlasts_the_drain_is_interrupted_and_the_ledger_still_closes(), test_stopping_under_traffic_always_releases_the_ledger_and_removes_the_file(), test_the_answers_match_the_engine(), Traffic

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "test_calibration.py"
Cohesion: 0.24
Nodes (13): _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_later_window_count_range_reads_as_whole_counts(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count() (+5 more)

### Community 122 - "test_rules_src.py"
Cohesion: 0.16
Nodes (10): test_ctr_baseline_on_fixture(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_teads_from_local_file(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome() (+2 more)

### Community 123 - "SegmentRanking"
Cohesion: 0.10
Nodes (19): Answer, Built version, replayed, Limits, Method, Reconciliation notes, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product (+11 more)

### Community 124 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "Service"
Cohesion: 0.23
Nodes (5): _refuse_stopping(), Service, start(), start(), test_service_json_appears_last_holds_the_token_and_is_user_only()

### Community 126 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 127 - "engine/__init__.py"
Cohesion: 0.17
Nodes (21): Design, Change, changes(), campaign_accounts(), current_estimates(), decisions(), ensure_delivery_table(), ensure_schema() (+13 more)

### Community 128 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 130 - "Scraping policy"
Cohesion: 0.40
Nodes (4): Excluded sources, Japan, Rules, Scraping policy

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 133 - "README.md"
Cohesion: 0.12
Nodes (12): Attribution, Column notes, Data sources, Auth model, Run it, The local service, Threat model, Answer (+4 more)

### Community 134 - "test_ga360_sample.py"
Cohesion: 0.16
Nodes (5): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter, test_validates_dates()

### Community 136 - "conftest.py"
Cohesion: 0.25
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 137 - "Envelope"
Cohesion: 0.10
Nodes (21): Routes, Backend, _has_result(), Local, LocalUpload, _refusal_text(), Remote, RemoteUpload (+13 more)

### Community 138 - "state.py"
Cohesion: 0.18
Nodes (16): service_stop(), Probe, probe(), stop(), info_path(), only_the_user(), only_the_user_on_windows(), pid_alive() (+8 more)

### Community 139 - "secrets.py"
Cohesion: 0.47
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 140 - "teads.py"
Cohesion: 0.54
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 143 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 144 - "hashlib"
Cohesion: 0.33
Nodes (5): _digest(), Revision, revision(), _source_fingerprint(), _schema_stamp()

### Community 145 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 146 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 147 - "Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026)"
Cohesion: 0.33
Nodes (5): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Do it less (measured before and after), Numbers, What is not claimed, What limits the number

### Community 148 - "get_settings"
Cohesion: 0.15
Nodes (9): Two DuckDB files, Moved from code (27 Nov 2026), Ranking noise (6 Dec 2026), The ledger is its own file (6 Dec 2026), init(), get_settings(), Settings, connect() (+1 more)

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 758 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Envelope` connect `Envelope` to `_views.py`, `Refusal`, `_answers.py`, `state.py`, `Job`, `render.py`, `routes.py`, `app.py`, `Handler`, `test_contract.py`, `engine/__init__.py`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 55 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 55 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `pathlib`, `get_source`, `test_upworthy.py`, `cli.py`, `test_ga360_sample.py`, `_files.py`, `.client`, `Upworthy`, `.__init__`, `ctr_baseline.py`, `test_rules_src.py`, `SkliftUplift`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07287093942054433 - nodes in this community are weakly interconnected._
- **Why does `First pass on the public datasets (10 Nov 2026)` connect `First pass on the public datasets (10 Nov 2026)` to `Research questions on the public data (10 Nov 2026)`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._