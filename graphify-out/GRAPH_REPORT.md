# Graph Report - serve  (2026-12-06)

## Corpus Check
- 196 files · ~199,569 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2540 nodes · 7456 edges · 138 communities (104 shown, 34 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 967 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `58209832`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- test_sources.py
- uplift_qini.py
- cli.py
- mapping.py
- run_view
- _answers.py
- Build on authorized and first-party ad data
- calibration_bakeoff.py
- columns
- columns
- columns
- columns
- columns
- pytest
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- Wire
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
- Snapshot
- replay_conjura.py
- json
- _ledger.py
- Settings
- argparse
- test_calibration.py
- thin_segments.py
- .run
- _brief.py
- test_upload_preview.py
- check
- .run
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- _views.py
- pytest
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_ledger_split.py
- adperf app prototype
- run_build
- staging.stg_ga360_sessions
- engine/__init__.py
- updates
- adperf/__init__.py
- routes.py
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- First pass on the public datasets (10 Nov 2026)
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- upload_preview_view
- Metric
- first_pass.py
- ga4.py
- ctr_baseline.py
- pandas
- brief_eval.py
- Results: forecasts per horizon
- hte.py
- test_build.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- test_service.py
- adperf interface: CLI and desktop app
- ranges.py
- Public data to fill adperf's gaps (2026-11-24)
- Say
- Change detection for the weekly review
- get_source
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- Scope
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- ranking_holdout.py
- Judging ads on cost: does the winner change, and is it stable?
- PoliteClient
- Holiday weeks in the next-window forecast (5 Dec 2026)
- _change_report.py
- app.py
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- secrets.py
- Final numbers: say so, and answer (6 Dec 2026)
- Results beside the earlier replays
- Calibration's floor on later windows (25 Nov 2026)
- teads.py
- numpy
- Handler
- math
- Roadmap
- state.py
- _say.py
- README.md
- FakeBigQuery
- test_unmet.py
- conftest.py
- Settings
- Done
- test_final_numbers.py

## God Nodes (most connected - your core abstractions)
1. `day()` - 80 edges
2. `SourceError` - 69 edges
3. `Wire` - 60 edges
4. `Metric` - 47 edges
5. `Service` - 46 edges
6. `Estimate` - 45 edges
7. `connect_ledger()` - 45 edges
8. `Say` - 44 edges
9. `get_source()` - 44 edges
10. `Source` - 43 edges

## Surprising Connections (you probably didn't know these)
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Synthesis decision` --references--> `Settled`  [INFERRED]
  docs/design/interface.md → src/adperf/contract/types.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Rules` --references--> `StopCrawling`  [INFERRED]
  docs/scraping-policy.md → src/adperf/http.py
- `Results: run time` --references--> `Score`  [INFERRED]
  docs/findings/2026-11-two-horizons.md → src/adperf/engine/_types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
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

## Communities (138 total, 34 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.05
Nodes (37): Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm, CriteoAttribution (+29 more)

### Community 1 - "test_sources.py"
Cohesion: 0.16
Nodes (20): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load() (+12 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.12
Nodes (24): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+16 more)

### Community 3 - "cli.py"
Cohesion: 0.08
Nodes (33): analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _confirmed(), _day() (+25 more)

### Community 4 - "mapping.py"
Cohesion: 0.06
Nodes (39): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+31 more)

### Community 5 - "run_view"
Cohesion: 0.27
Nodes (9): Range, RunPayload, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_an_envelope_survives_a_round_trip_through_json() (+1 more)

### Community 6 - "_answers.py"
Cohesion: 0.14
Nodes (34): The answer cache (6 Dec 2026), Auth model, Layout, Run it, The local service, Threat model, Answer, AvailableGroup (+26 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "calibration_bakeoff.py"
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

### Community 14 - "pytest"
Cohesion: 0.16
Nodes (12): _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_retries_5xx_with_exponential_backoff(), handler(), test_robots_enforced_in_scrape_mode() (+4 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "Wire"
Cohesion: 0.14
Nodes (32): Versions, Concurrency, Routes, _analysis(), _brief(), _capabilities(), _changes(), _explain() (+24 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "cost.py"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "day"
Cohesion: 0.13
Nodes (30): explain_data(), day(), test_changes_cli_golden(), _answers(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+22 more)

### Community 24 - "test_changes.py"
Cohesion: 0.14
Nodes (27): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point() (+19 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "ingest_day"
Cohesion: 0.11
Nodes (23): ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(), test_a_different_analysis_set_is_a_different_question() (+15 more)

### Community 52 - "Snapshot"
Cohesion: 0.13
Nodes (23): Next implementation step, Run time and storage, Design, finish(), profile(), append_estimates(), append_upload(), _count() (+15 more)

### Community 53 - "replay_conjura.py"
Cohesion: 0.22
Nodes (13): channel_checks(), _clicks_persist(), delay_points(), ingest(), load_cuts(), main(), naive_floor(), pick_series() (+5 more)

### Community 54 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_ledger.py"
Cohesion: 0.11
Nodes (46): Reconciliation notes, The calibration defect (change-detection next-window ranges), Method, CutProfile, DataProfile, has(), check(), min_events() (+38 more)

### Community 56 - "Settings"
Cohesion: 0.13
Nodes (10): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, The ledger is its own file (6 Dec 2026) (+2 more)

### Community 57 - "argparse"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "test_calibration.py"
Cohesion: 0.24
Nodes (13): _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_later_window_count_range_reads_as_whole_counts(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count() (+5 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.22
Nodes (12): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+4 more)

### Community 60 - ".run"
Cohesion: 0.18
Nodes (9): _additive_expectation(), _beta_binomial_interval(), _discounted(), _dispersion(), _gamma_poisson_interval(), _paired(), _prior_strength(), _relative_drift() (+1 more)

### Community 61 - "_brief.py"
Cohesion: 0.11
Nodes (24): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+16 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - ".run"
Cohesion: 0.18
Nodes (14): Reconciliation notes, _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season(), _known_by_day() (+6 more)

### Community 65 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "_views.py"
Cohesion: 0.08
Nodes (60): AnalysisRef, Calibration, CapabilityRow, ChangeBase, ChangeTotals, Computing, Confidence, Driver (+52 more)

### Community 67 - "pytest"
Cohesion: 0.12
Nodes (15): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_cache_serves_repeat_gets(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host(), test_secret_comes_from_env_first() (+7 more)

### Community 68 - "load_parquet"
Cohesion: 0.07
Nodes (27): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Ranking noise (6 Dec 2026), Tradeoffs accepted, Usage (caller's view) (+19 more)

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.22
Nodes (13): Campaign, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 72 - "test_ledger_split.py"
Cohesion: 0.23
Nodes (10): _counts(), held_open(), installed(), legacy(), _ok(), test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(), test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(), test_an_existing_install_moves_into_the_ledger_once() (+2 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "run_build"
Cohesion: 0.21
Nodes (14): _relations(), render(), run_build(), sql_files(), StepResult, table_exists(), _status(), test_build_skips_everything_on_empty_warehouse() (+6 more)

### Community 76 - "engine/__init__.py"
Cohesion: 0.10
Nodes (43): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Second round (12 Nov 2026), Structure (Nov 2026), Synthesis decision (+35 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.13
Nodes (22): Method, Reconciliation notes, add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows() (+14 more)

### Community 79 - "routes.py"
Cohesion: 0.12
Nodes (28): Service, _answer(), Body, changes(), commit(), work(), CommitRequest, decision() (+20 more)

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.13
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "upload_preview_view"
Cohesion: 0.39
Nodes (8): MatchedField, NextStep, _again(), unmet(), _upload(), upload_preview(), upload_steps(), upload_preview_view()

### Community 85 - "Metric"
Cohesion: 0.09
Nodes (28): Count ranges read as whole counts (6 Dec 2026), The three engine fixes together (6 Dec 2026), Reconciliation notes, Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026), Not measured, Versions and tests (+20 more)

### Community 86 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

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

### Community 91 - "Results: forecasts per horizon"
Cohesion: 0.67
Nodes (3): Criteo, GA4, Results: forecasts per horizon

### Community 92 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 93 - "test_build.py"
Cohesion: 0.12
Nodes (13): Download routes, FakeBigQuery, QueryJobConfig, ScalarQueryParameter, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta() (+5 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 98 - "test_service.py"
Cohesion: 0.13
Nodes (26): _adperf(), Client, engine_ledger(), _icacls_names(), _serve(), served(), start(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused() (+18 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "ranges.py"
Cohesion: 0.26
Nodes (7): main(), main(), family(), judge(), main(), scored(), summary()

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Say"
Cohesion: 0.12
Nodes (21): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Version rule, Who writes sentences, The contract (+13 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "get_source"
Cohesion: 0.14
Nodes (17): get_source(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_validates_dates(), test_meta_token_goes_in_header_not_url() (+9 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.11
Nodes (26): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows(), LedgerError (+18 more)

### Community 108 - "Scope"
Cohesion: 0.10
Nodes (21): Third and fourth rounds (23 to 24 Nov 2026), Reconciliation notes, Answer, Limits, Product decisions left open, Reconciliation notes, Results: run time, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026) (+13 more)

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 112 - "PoliteClient"
Cohesion: 0.09
Nodes (11): CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling, TokenBucket (+3 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "_change_report.py"
Cohesion: 0.29
Nodes (8): Reconciliation notes (deviations from engine-core.md), call_of(), Change, ChangeReport, changes(), moved(), summarise(), _shrunk()

### Community 116 - "app.py"
Cohesion: 0.18
Nodes (3): EventsPayload, EventLog, ServiceHTTPServer

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "secrets.py"
Cohesion: 0.37
Nodes (10): secret_set(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 122 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 124 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 126 - "teads.py"
Cohesion: 0.44
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 127 - "numpy"
Cohesion: 0.27
Nodes (9): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _synthetic_uplift() (+1 more)

### Community 128 - "Handler"
Cohesion: 0.18
Nodes (5): exists(), resolve(), Route, split(), Handler

### Community 129 - "math"
Cohesion: 0.09
Nodes (37): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+29 more)

### Community 130 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 131 - "state.py"
Cohesion: 0.38
Nodes (7): only_the_user(), only_the_user_on_windows(), _principals(), secure_dir(), state_dir(), StateError, write_info()

### Community 132 - "_say.py"
Cohesion: 0.17
Nodes (21): Shape, _to_row(), change_headline(), change_pct(), change_summary(), _days(), effect(), explanation_of() (+13 more)

### Community 133 - "README.md"
Cohesion: 0.12
Nodes (12): Attribution, Column notes, Data sources, Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap (+4 more)

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 136 - "conftest.py"
Cohesion: 0.25
Nodes (7): fake_time(), FakeTime, ledger(), make_client(), factory(), settings(), warehouse()

### Community 138 - "Settings"
Cohesion: 0.13
Nodes (12): serve_cmd(), service_status(), service_stop(), get_settings(), Settings, _call(), hello(), stop() (+4 more)

### Community 139 - "Done"
Cohesion: 0.38
Nodes (7): Done, work(), hold(), write(), test_a_running_job_keeps_the_service_from_idling(), hold(), slow()

### Community 141 - "test_final_numbers.py"
Cohesion: 0.36
Nodes (8): _delay_and_totals(), test_a_final_number_stays_exact_after_calibration_acts(), test_a_forecast_for_final_numbers_is_scored_as_exactly_right(), test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(), test_restated_days_that_did_not_change_are_answered_as_final_numbers(), test_restated_days_that_grew_are_not_called_final(), _unmet(), _upload_each_day_once()

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 741 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Service` connect `routes.py` to `Handler`, `test_service.py`, `cli.py`, `Settings`, `app.py`, `app.py`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.05326797385620915 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `test_sources.py`, `pytest`, `cli.py`, `get_source`, `ctr_baseline.py`, `test_build.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12091038406827881 - nodes in this community are weakly interconnected._
- **Why does `SegmentRanking` connect `_ledger.py` to `Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)`, `math`, `engine/__init__.py`, `adperf/__init__.py`, `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `Snapshot`, `Metric`, `.run`, `_brief.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07985193019566367 - nodes in this community are weakly interconnected._