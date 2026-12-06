# Graph Report - cli-client  (2026-12-06)

## Corpus Check
- 199 files · ~204,812 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2676 nodes · 7963 edges · 157 communities (122 shown, 35 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 1054 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fc9590ce`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- test_sources.py
- uplift_qini.py
- cli.py
- mapping.py
- test_cli_client.py
- engine/__init__.py
- Build on authorized and first-party ad data
- calibration_bakeoff.py
- columns
- columns
- columns
- columns
- columns
- test_http.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- render.py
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
- Honest ranges for segment click rate and change detection (24 Nov 2026)
- staging.stg_criteo_attribution
- CLAUDE.md
- research/README.md
- adperf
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
- replay_conjura.py
- json
- _types.py
- hte.py
- adperf/__init__.py
- test_calibration.py
- thin_segments.py
- _segments.py
- _ledger.py
- test_upload_preview.py
- check
- _changes.py
- First pass on the public datasets (10 Nov 2026)
- _views.py
- test_rules_src.py
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_ledger_split.py
- adperf app prototype
- run_build
- staging.stg_ga360_sessions
- _change_report.py
- updates
- replay_ga360.py
- routes.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- ga360_sample.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- _ingest.py
- Metric
- Handler
- ga4.py
- ctr_baseline.py
- pandas
- brief_eval.py
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- get_settings
- install_fake_sklift
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- .client
- diagnostics
- test_service.py
- adperf interface: CLI and desktop app
- ranges.py
- Public data to fill adperf's gaps (2026-11-24)
- Unavailable
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- pytest
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- Snapshot
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- ranking_holdout.py
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- PoliteClient
- The ranked brief and following up on decisions (24 Nov 2026)
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app.py
- SourceError
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- SkliftUplift
- Final numbers: say so, and answer (6 Dec 2026)
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- Results beside the earlier replays
- Analysis
- Calibration's floor on later windows (25 Nov 2026)
- Service
- duckdb
- numpy
- test_rules_scoring.py
- math
- Roadmap
- test_final_numbers.py
- Say
- README.md
- FakeBigQuery
- test_unmet.py
- conftest.py
- Envelope
- config.py
- secrets.py
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_no_comments.py
- first_pass.py
- CachedResponse
- RunPayload
- zipfile
- client.py
- .__init__
- Architecture
- adperf engine core: candidate 2, the two-ledger engine
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- _result_command

## God Nodes (most connected - your core abstractions)
1. `day()` - 81 edges
2. `Envelope` - 75 edges
3. `SourceError` - 69 edges
4. `Wire` - 61 edges
5. `connect_ledger()` - 49 edges
6. `Say` - 47 edges
7. `Metric` - 47 edges
8. `ingest_day()` - 47 edges
9. `Service` - 45 edges
10. `Estimate` - 45 edges

## Surprising Connections (you probably didn't know these)
- `Who writes sentences` --references--> `Say`  [INFERRED]
  docs/design/contract.md → src/adperf/contract/types.py
- `Synthesis decision` --references--> `Settled`  [INFERRED]
  docs/design/interface.md → src/adperf/contract/types.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Built version, replayed` --references--> `SegmentRanking`  [INFERRED]
  docs/findings/2026-11-thin-segments.md → src/adperf/engine/_segments.py
- `What it means for adperf` --references--> `SegmentRanking`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → src/adperf/engine/_segments.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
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

## Communities (157 total, 35 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.17
Nodes (22): all_sources(), Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, csv_to_parquet() (+14 more)

### Community 1 - "test_sources.py"
Cohesion: 0.12
Nodes (24): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), FakeBigQuery, ScalarQueryParameter, install_fake_bigquery(), kuairec_matrix(), parquet_bytes() (+16 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.10
Nodes (27): uplift(), _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model (+19 more)

### Community 3 - "cli.py"
Cohesion: 0.07
Nodes (40): choose(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _confirmed() (+32 more)

### Community 4 - "mapping.py"
Cohesion: 0.11
Nodes (26): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+18 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.19
Nodes (20): _cli(), _fresh_ledger(), history(), hold_ledger(), held(), start_service(), start(), test_a_decision_that_outlives_the_wait_prints_the_recommendation_as_recorded() (+12 more)

### Community 6 - "engine/__init__.py"
Cohesion: 0.21
Nodes (24): The answer cache (6 Dec 2026), Layout, Answer, _analyses(), _analysis_names(), answer(), answer_brief(), answer_capabilities() (+16 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "calibration_bakeoff.py"
Cohesion: 0.25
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

### Community 14 - "test_http.py"
Cohesion: 0.08
Nodes (25): TokenBucket, _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately() (+17 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "render.py"
Cohesion: 0.20
Nodes (18): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _job(), _run() (+10 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "cost.py"
Cohesion: 0.18
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "Jobs"
Cohesion: 0.13
Nodes (7): FinishedJob, Job, JobRecord, Jobs, _job_envelope(), _outcome_envelope(), failed()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "day"
Cohesion: 0.12
Nodes (32): Method, explain_data(), day(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores() (+24 more)

### Community 24 - "test_changes.py"
Cohesion: 0.18
Nodes (21): ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts() (+13 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "ingest_day"
Cohesion: 0.11
Nodes (23): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+15 more)

### Community 52 - "_say.py"
Cohesion: 0.15
Nodes (20): Pick, _rate(), _sd(), change_headline(), change_pct(), change_summary(), _days(), effect() (+12 more)

### Community 53 - "replay_conjura.py"
Cohesion: 0.22
Nodes (13): channel_checks(), _clicks_persist(), delay_points(), ingest(), load_cuts(), main(), naive_floor(), pick_series() (+5 more)

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_types.py"
Cohesion: 0.15
Nodes (26): Reconciliation notes, The calibration defect (change-detection next-window ranges), Reconciliation notes, DataProfile, Scope, ChangeDetection, DelayForecast, _from_row() (+18 more)

### Community 56 - "hte.py"
Cohesion: 0.24
Nodes (10): Method, Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict() (+2 more)

### Community 57 - "adperf/__init__.py"
Cohesion: 0.19
Nodes (10): Reconciliation notes (deviations from engine-core.md and the brief), main(), answers(), call_of(), exports(), judge(), main(), matured_days() (+2 more)

### Community 58 - "test_calibration.py"
Cohesion: 0.24
Nodes (13): _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_later_window_count_range_reads_as_whole_counts(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count() (+5 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.22
Nodes (12): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+4 more)

### Community 60 - "_segments.py"
Cohesion: 0.12
Nodes (31): CutProfile, has(), check(), min_events(), check(), min_segments(), check(), _missing_cut() (+23 more)

### Community 61 - "_ledger.py"
Cohesion: 0.08
Nodes (48): Synthesis decision, Follow-up, Method, Reconciliation notes, Run time and storage, Design, compute(), finish() (+40 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "_changes.py"
Cohesion: 0.20
Nodes (14): Reconciliation notes, _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season(), _known_by_day() (+6 more)

### Community 65 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 66 - "_views.py"
Cohesion: 0.10
Nodes (58): AnalysisRef, AvailableGroup, CapabilityRow, ChangeBase, ChangeTotals, Computing, Confidence, Driver (+50 more)

### Community 67 - "test_rules_src.py"
Cohesion: 0.22
Nodes (8): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_an_earlier_alias_wins_when_two_headers_map_to_one_column(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only()

### Community 68 - "load_parquet"
Cohesion: 0.15
Nodes (13): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), init_warehouse() (+5 more)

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

### Community 74 - "run_build"
Cohesion: 0.23
Nodes (12): _relations(), render(), run_build(), sql_files(), StepResult, _status(), test_build_skips_everything_on_empty_warehouse(), test_ctr_events_mart() (+4 more)

### Community 76 - "_change_report.py"
Cohesion: 0.29
Nodes (8): Reconciliation notes (deviations from engine-core.md), call_of(), Change, ChangeReport, changes(), moved(), summarise(), _shrunk()

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "replay_ga360.py"
Cohesion: 0.20
Nodes (17): add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), segment_ranking(), write_result() (+9 more)

### Community 79 - "routes.py"
Cohesion: 0.17
Nodes (23): Failed, _answer(), changes(), commit(), work(), decision(), work(), _dimensions() (+15 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.13
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "ga360_sample.py"
Cohesion: 0.33
Nodes (4): _days(), _landed(), _runs(), _target()

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "_ingest.py"
Cohesion: 0.15
Nodes (24): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Second round (12 Nov 2026), Shape, Structure (Nov 2026) (+16 more)

### Community 85 - "Metric"
Cohesion: 0.08
Nodes (28): Count ranges read as whole counts (6 Dec 2026), Moved from code (27 Nov 2026), Ranking noise (6 Dec 2026), The ledger is its own file (6 Dec 2026), The three engine fixes together (6 Dec 2026), Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026) (+20 more)

### Community 86 - "Handler"
Cohesion: 0.16
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 87 - "ga4.py"
Cohesion: 0.57
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 88 - "ctr_baseline.py"
Cohesion: 0.31
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "pandas"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 90 - "brief_eval.py"
Cohesion: 0.32
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Criteo, GA4, Limits, Results: forecasts per horizon, Results: run time, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)

### Community 92 - "get_settings"
Cohesion: 0.21
Nodes (8): Two DuckDB files, service_stop(), Settings, stop(), info_path(), read_info(), remove_info(), state_dir()

### Community 93 - "install_fake_sklift"
Cohesion: 0.18
Nodes (8): Download routes, QueryJobConfig, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_uplift_mart(), test_sklift_fetch_and_load()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - ".client"
Cohesion: 0.18
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 97 - "diagnostics"
Cohesion: 0.15
Nodes (9): A year of real data: the GA360 replay (25 Nov 2026), Answer, Limits, Method, Reconciliation notes, What this means for the product, diagnostics(), load_events() (+1 more)

### Community 98 - "test_service.py"
Cohesion: 0.06
Nodes (64): Done, _adperf(), cli_state(), Client, _dead_pid(), engine_ledger(), foreign_port(), _icacls_names() (+56 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Unavailable"
Cohesion: 0.26
Nodes (11): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Version rule, Who writes sentences, The contract (+3 more)

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.18
Nodes (10): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Not done, Results, The market already prices segments in, partly (Q4) (+2 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "pytest"
Cohesion: 0.15
Nodes (16): get_source(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_validates_dates(), test_meta_token_goes_in_header_not_url() (+8 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.11
Nodes (26): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows(), LedgerError (+18 more)

### Community 108 - "Snapshot"
Cohesion: 0.13
Nodes (18): Next implementation step, What changed, profile(), _by_day(), _delay_history(), _delay_point(), _delay_share(), _DelayHistory (+10 more)

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 112 - "PoliteClient"
Cohesion: 0.20
Nodes (5): Rules, HttpError, PoliteClient, RobotsDisallowed, StopCrawling

### Community 113 - "The ranked brief and following up on decisions (24 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, GA4, days 0 to 77, 38 judged recommendations, Limits, Method note (27 Nov 2026), Product decisions left open, Reconciliation notes, Results (+3 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app.py"
Cohesion: 0.15
Nodes (6): Concurrency, EventsPayload, JobChanged, LedgerChanged, EventLog, job_say()

### Community 116 - "SourceError"
Cohesion: 0.08
Nodes (7): SourceError, ConjuraMmm, _credentials(), _days(), packages_to_parquet(), _truthy(), Upworthy

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 122 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 123 - "Analysis"
Cohesion: 0.18
Nodes (6): Third and fourth rounds (23 to 24 Nov 2026), Product decisions left open, Reconciliation notes, Decisions for the product owner, Analysis, horizon_name()

### Community 124 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 125 - "Service"
Cohesion: 0.11
Nodes (8): _refuse_stopping(), Service, Body, CommitRequest, DecisionRequest, _prepared(), PreviewRequest, ServiceHTTPServer

### Community 126 - "duckdb"
Cohesion: 0.36
Nodes (7): main(), con(), curve(), drivers(), model(), overview(), rows()

### Community 127 - "numpy"
Cohesion: 0.42
Nodes (6): con(), delay(), groups(), quit_curve(), rows(), _spearman()

### Community 128 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 129 - "math"
Cohesion: 0.21
Nodes (21): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+13 more)

### Community 130 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 131 - "test_final_numbers.py"
Cohesion: 0.21
Nodes (14): explain_text(), _kind(), _one_of_each_kind(), _scenarios(), test_every_kind_of_explanation_reads_as_it_always_has(), fresh(), _delay_and_totals(), test_a_final_number_stays_exact_after_calibration_acts() (+6 more)

### Community 132 - "Say"
Cohesion: 0.13
Nodes (21): Calibration, NextStep, NoRecord, Say, Brief, FollowUp, _again(), brief_notes() (+13 more)

### Community 133 - "README.md"
Cohesion: 0.14
Nodes (10): Attribution, Column notes, Data sources, Auth model, Run it, The local service, Threat model, Excluded sources (+2 more)

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.25
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 137 - "Envelope"
Cohesion: 0.12
Nodes (18): Versions, Routes, Backend, Local, LocalUpload, _refusal_text(), Remote, RemoteUpload (+10 more)

### Community 138 - "config.py"
Cohesion: 0.35
Nodes (7): only_the_user(), only_the_user_on_windows(), pid_alive(), _principals(), secure_dir(), StateError, write_info()

### Community 139 - "secrets.py"
Cohesion: 0.36
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 140 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 141 - "test_no_comments.py"
Cohesion: 0.26
Nodes (7): _is_cli_command(), other_violations(), _python_files(), test_code_carries_no_comments(), violations(), _step_codes_in_engine_source(), test_every_step_an_analysis_can_log_has_a_sentence_in_explain()

### Community 142 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 143 - "CachedResponse"
Cohesion: 0.26
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 144 - "RunPayload"
Cohesion: 0.31
Nodes (8): RunPayload, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_an_envelope_survives_a_round_trip_through_json(), test_schema_has_no_null_anywhere()

### Community 145 - "zipfile"
Cohesion: 0.33
Nodes (5): _rows(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), test_zip_members_cannot_escape_the_destination()

### Community 146 - "client.py"
Cohesion: 0.27
Nodes (4): HelloPayload, Probe, probe(), ServiceInfo

### Community 148 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 149 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.29
Nodes (6): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view)

### Community 151 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 748 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **35 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Service` connect `Service` to `test_service.py`, `cli.py`, `test_cli_client.py`, `routes.py`, `client.py`, `app.py`, `Jobs`, `Handler`, `get_settings`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 42 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 42 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12298387096774194 - nodes in this community are weakly interconnected._
- **Why does `SegmentRanking` connect `_types.py` to `engine/__init__.py`, `Snapshot`, `replay_ga360.py`, `Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)`, `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `_say.py`, `day`, `How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)`, `_segments.py`, `_ledger.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10299003322259136 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `pathlib`, `.client`, `test_sources.py`, `cli.py`, `test_rules_src.py`, `pytest`, `secrets.py`, `test_http.py`, `ga360_sample.py`, `SkliftUplift`, `ctr_baseline.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._