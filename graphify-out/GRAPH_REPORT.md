# Graph Report - ga360-rerun  (2026-12-06)

## Corpus Check
- 203 files · ~213,042 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2777 nodes · 8416 edges · 146 communities (113 shown, 33 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1178 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `36f3df79`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- test_upworthy.py
- uplift_qini.py
- cli.py
- _ingest.py
- test_cli_client.py
- engine/__init__.py
- Build on authorized and first-party ad data
- numpy
- columns
- columns
- columns
- columns
- columns
- _changes.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- SourceError
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- pandas
- Jobs
- adperf
- day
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
- ingest_day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _say.py
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- json
- _ledger.py
- hte.py
- changes.py
- served
- thin_segments.py
- _segments.py
- Traffic
- zipfile
- check
- Done
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- _views.py
- Results
- hashlib
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_ledger_split.py
- adperf app prototype
- The GA360 year, rerun on the current engine (6 Dec 2026)
- staging.stg_ga360_sessions
- datetime
- updates
- adperf/__init__.py
- routes.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- ensure_schema
- Metric
- Handler
- First pass on the public datasets (10 Nov 2026)
- ctr_baseline.py
- delay_horizons.py
- brief_eval.py
- Score
- .run
- RunPayload
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- get_source
- Results beside the earlier replays
- test_service.py
- adperf interface: CLI and desktop app
- run_build
- Public data to fill adperf's gaps (2026-11-24)
- test_final_numbers.py
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- _files.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- Snapshot
- Structure (Nov 2026)
- ranking_holdout.py
- ga360_sample.py
- Settings
- The ranked brief and following up on decisions (24 Nov 2026)
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app.py
- OpenBandit
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- .__init__
- Final numbers: say so, and answer (6 Dec 2026)
- test_calibration.py
- test_rules_src.py
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- SkliftUplift
- Service
- duckdb
- Roadmap
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- math
- LedgerInUse
- App screen routes: home, campaign, segments
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- README.md
- fakes.py
- test_unmet.py
- check_screens.py
- Envelope
- state.py
- secrets.py
- _result_command
- HfHubSource
- AnalysisKey
- schema.py
- _Older
- _prepared

## God Nodes (most connected - your core abstractions)
1. `day()` - 90 edges
2. `Envelope` - 86 edges
3. `Wire` - 71 edges
4. `SourceError` - 69 edges
5. `Service` - 57 edges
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
- `Who writes sentences` --references--> `Say`  [INFERRED]
  docs/design/contract.md → src/adperf/contract/types.py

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

## Communities (146 total, 33 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.27
Nodes (14): all_sources(), Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, Ga4Sample (+6 more)

### Community 1 - "test_upworthy.py"
Cohesion: 0.36
Nodes (5): _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(), test_fixture_undeployed_header_lands_with_the_same_columns()

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (26): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+18 more)

### Community 3 - "cli.py"
Cohesion: 0.11
Nodes (20): analyze_ctr(), analyze_uplift(), build(), _confirmed(), _decide(), fetch(), init(), load() (+12 more)

### Community 4 - "_ingest.py"
Cohesion: 0.07
Nodes (42): _cell_duplicates(), commit_upload(), ingest_rows(), is_loaded(), _normalise(), prepare_upload(), PreparedUpload, _split_issue() (+34 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.12
Nodes (27): _cli(), _fresh_ledger(), history(), hold_ledger(), held(), start_service(), test_a_decision_that_outlives_the_wait_prints_the_recommendation_as_recorded(), test_a_failed_recompute_is_printed_and_exits_non_zero() (+19 more)

### Community 6 - "engine/__init__.py"
Cohesion: 0.13
Nodes (46): The answer cache (6 Dec 2026), Layout, The three screens are slices of the run, with their own cache keys, Answer, _analyses(), _analysis_names(), answer(), answer_brief() (+38 more)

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

### Community 14 - "_changes.py"
Cohesion: 0.17
Nodes (16): Reconciliation notes, _by_day(), _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season() (+8 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "SourceError"
Cohesion: 0.16
Nodes (5): SourceError, ConjuraMmm, packages_to_parquet(), _truthy(), Upworthy

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "pandas"
Cohesion: 0.18
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "Jobs"
Cohesion: 0.10
Nodes (5): EventLog, JobRecord, Jobs, failed(), job_say()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "day"
Cohesion: 0.13
Nodes (31): Method, RunReport, explain_data(), day(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell() (+23 more)

### Community 24 - "test_changes.py"
Cohesion: 0.12
Nodes (29): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign() (+21 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 38 - "test_screens.py"
Cohesion: 0.19
Nodes (22): Unclear, Campaign, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast() (+14 more)

### Community 46 - "ingest_day"
Cohesion: 0.11
Nodes (24): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+16 more)

### Community 52 - "_say.py"
Cohesion: 0.07
Nodes (59): Calibration, Honesty, NextStep, NoRecord, Say, Brief, FollowUp, Pick (+51 more)

### Community 53 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.22
Nodes (7): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Reconciliation notes, Run time

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_ledger.py"
Cohesion: 0.19
Nodes (26): Shape, Reconciliation notes, The calibration defect (change-detection next-window ranges), _rate(), _sd(), call_of(), moved(), summarise() (+18 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "served"
Cohesion: 0.13
Nodes (29): Client, engine_ledger(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+21 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.32
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.14
Nodes (27): Capability, CutProfile, DataProfile, detect(), has(), check(), min_events(), check() (+19 more)

### Community 62 - "zipfile"
Cohesion: 0.15
Nodes (12): _rows(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), _is_cli_command(), other_violations(), _python_files(), test_code_carries_no_comments() (+4 more)

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "Done"
Cohesion: 0.25
Nodes (14): Done, drop(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping(), slow(), test_a_running_job_keeps_the_service_from_idling() (+6 more)

### Community 65 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 66 - "_views.py"
Cohesion: 0.07
Nodes (89): Versions, Routes, RemoteUpload, _analysis(), _brief(), _capabilities(), _changes(), _explain() (+81 more)

### Community 67 - "Results"
Cohesion: 0.50
Nodes (4): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results

### Community 68 - "hashlib"
Cohesion: 0.14
Nodes (14): _schema_stamp(), _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified() (+6 more)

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

### Community 74 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 76 - "datetime"
Cohesion: 0.15
Nodes (13): choose(), brief_cmd(), capabilities_cmd(), changes_cmd(), _day(), _emit(), explain_cmd(), _friendly_errors() (+5 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.09
Nodes (36): Method, Reconciliation notes, main(), add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size() (+28 more)

### Community 79 - "routes.py"
Cohesion: 0.15
Nodes (29): Failed, _answer(), campaign(), changes(), commit(), work(), decision(), work() (+21 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.09
Nodes (23): TokenBucket, _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately() (+15 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "ensure_schema"
Cohesion: 0.10
Nodes (30): Follow-up, Method, Reconciliation notes, brief(), _decided_picks(), follow_ups(), picks(), _picks_on() (+22 more)

### Community 85 - "Metric"
Cohesion: 0.08
Nodes (36): Count ranges read as whole counts (6 Dec 2026), Second round (12 Nov 2026), The three engine fixes together (6 Dec 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left (+28 more)

### Community 86 - "Handler"
Cohesion: 0.16
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 87 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "delay_horizons.py"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 90 - "brief_eval.py"
Cohesion: 0.32
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Score"
Cohesion: 0.12
Nodes (13): Third and fourth rounds (23 to 24 Nov 2026), Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon (+5 more)

### Community 92 - ".run"
Cohesion: 0.18
Nodes (10): Moved from code (27 Nov 2026), Ranking noise (6 Dec 2026), The ledger is its own file (6 Dec 2026), _additive_expectation(), _discounted(), _dispersion(), _paired(), _prior_strength() (+2 more)

### Community 93 - "RunPayload"
Cohesion: 0.14
Nodes (20): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Version rule, Who writes sentences, The contract (+12 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "get_source"
Cohesion: 0.12
Nodes (28): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere() (+20 more)

### Community 97 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 98 - "test_service.py"
Cohesion: 0.14
Nodes (22): _adperf(), cli_state(), _dead_pid(), foreign_port(), _icacls_names(), _record(), _serve(), _service_env() (+14 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "run_build"
Cohesion: 0.10
Nodes (23): Download routes, _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, QueryJobConfig (+15 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "test_final_numbers.py"
Cohesion: 0.36
Nodes (8): _delay_and_totals(), test_a_final_number_stays_exact_after_calibration_acts(), test_a_forecast_for_final_numbers_is_scored_as_exactly_right(), test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(), test_restated_days_that_did_not_change_are_answered_as_final_numbers(), test_restated_days_that_grew_are_not_called_final(), _unmet(), _upload_each_day_once()

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "_files.py"
Cohesion: 0.23
Nodes (8): safe_part(), csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of(), hf_headers(), HfReczoo

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.12
Nodes (26): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Design, Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows() (+18 more)

### Community 108 - "Snapshot"
Cohesion: 0.11
Nodes (25): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Next implementation step (+17 more)

### Community 109 - "Structure (Nov 2026)"
Cohesion: 0.26
Nodes (11): Structure (Nov 2026), Reconciliation notes (deviations from engine-core.md), What changed, _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _final_platforms() (+3 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.21
Nodes (15): family(), judge(), main(), scored(), summary(), ga4_next_week(), hold(), leader_pairs() (+7 more)

### Community 111 - "ga360_sample.py"
Cohesion: 0.22
Nodes (6): _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials()

### Community 112 - "Settings"
Cohesion: 0.05
Nodes (23): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, Settings (+15 more)

### Community 113 - "The ranked brief and following up on decisions (24 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, GA4, days 0 to 77, 38 judged recommendations, Limits, Method note (27 Nov 2026), Product decisions left open, Results, The ranked brief and following up on decisions (24 Nov 2026) (+2 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app.py"
Cohesion: 0.21
Nodes (4): Concurrency, JobChanged, LedgerChanged, Stopping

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
Cohesion: 0.24
Nodes (7): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only()

### Community 123 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 124 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "Service"
Cohesion: 0.17
Nodes (6): Service, ServiceHTTPServer, start(), make(), start(), test_service_json_appears_last_holds_the_token_and_is_user_only()

### Community 126 - "duckdb"
Cohesion: 0.14
Nodes (20): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+12 more)

### Community 127 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 128 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 129 - "math"
Cohesion: 0.13
Nodes (28): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+20 more)

### Community 130 - "LedgerInUse"
Cohesion: 0.29
Nodes (5): _ledger_held(), _reportable(), _startup_failed(), LedgerError, LedgerInUse

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

### Community 132 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 133 - "README.md"
Cohesion: 0.13
Nodes (11): Attribution, Column notes, Data sources, Auth model, Run it, The local service, Threat model, Excluded sources (+3 more)

### Community 134 - "fakes.py"
Cohesion: 0.12
Nodes (10): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter, test_validates_dates() (+2 more)

### Community 136 - "check_screens.py"
Cohesion: 0.47
Nodes (3): raw_get(), settle(), warm()

### Community 137 - "Envelope"
Cohesion: 0.10
Nodes (13): Backend, Local, LocalUpload, _refusal_text(), Remote, Upload, Envelope, Rec (+5 more)

### Community 138 - "state.py"
Cohesion: 0.18
Nodes (15): serve_cmd(), service_stop(), stop(), info_path(), only_the_user(), only_the_user_on_windows(), pid_alive(), _principals() (+7 more)

### Community 139 - "secrets.py"
Cohesion: 0.37
Nodes (10): secret_set(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 142 - "AnalysisKey"
Cohesion: 0.16
Nodes (3): Analysis, _finalise(), AnalysisKey

### Community 143 - "schema.py"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 156 - "_prepared"
Cohesion: 0.17
Nodes (6): _refuse_stopping(), Body, CommitRequest, DecisionRequest, _prepared(), PreviewRequest

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 771 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SourceError` connect `SourceError` to `pathlib`, `get_source`, `LedgerInUse`, `cli.py`, `test_upworthy.py`, `fakes.py`, `_files.py`, `HfHubSource`, `ga360_sample.py`, `pytest`, `OpenBandit`, `.__init__`, `ctr_baseline.py`, `test_rules_src.py`, `SkliftUplift`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Are the 53 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 53 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `Service` to `cli.py`, `test_cli_client.py`, `test_screens.py`, `state.py`, `routes.py`, `Settings`, `app.py`, `Jobs`, `Handler`, `served`, `_prepared`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10810810810810811 - nodes in this community are weakly interconnected._
- **Why does `Envelope` connect `Envelope` to `_views.py`, `engine/__init__.py`, `routes.py`, `app.py`, `_say.py`, `ensure_schema`, `Jobs`, `Handler`, `RunPayload`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._