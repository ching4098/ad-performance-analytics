# Graph Report - json-cli  (2026-12-06)

## Corpus Check
- 179 files · ~186,152 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2207 nodes · 6218 edges · 145 communities (105 shown, 40 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 728 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d902b5fc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- uplift_qini.py
- cli.py
- mapping.py
- test_contract.py
- .run
- Build on authorized and first-party ad data
- numpy
- columns
- columns
- columns
- columns
- columns
- test_http.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- types.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- pandas
- SourceError
- adperf
- day
- day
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
- test_final_numbers.py
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- ctr_baseline.py
- pytest
- json
- _changes.py
- datetime
- changes.py
- ingest_day
- thin_segments.py
- _segments.py
- Snapshot
- _files.py
- check
- CachedResponse
- Metric
- run_build
- test_rules_src.py
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- test_segment_ranking.py
- adperf app prototype
- .__init__
- staging.stg_ga360_sessions
- Pick
- updates
- duckdb
- engine/__init__.py
- .__init__
- Calibration by metric type and cell size (24 Nov 2026)
- connect
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- SkliftUplift
- _calibration.py
- conftest.py
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- Ga360Sample
- delay_horizons.py
- test_no_comments.py
- README.md
- hte.py
- install_fake_sklift
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- _views.py
- test_rules_scoring.py
- _credentials
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- Unavailable
- teads.py
- Change detection for the weekly review
- _change_report.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- test_views.py
- Results beside the earlier replays
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Count ranges read as whole counts (6 Dec 2026)
- Judging ads on cost: does the winner change, and is it stable?
- PoliteClient
- Score
- Holiday weeks in the next-window forecast (5 Dec 2026)
- correct
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- hf_hub.py
- Final numbers: say so, and answer (6 Dec 2026)
- secrets.py
- http.py
- Pick
- synthetic.py
- ingest_seasonal_history
- adperf engine core: candidate 2, the two-ledger engine
- research.py
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- math
- Roadmap
- Settings
- _say.py
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- FakeBigQuery
- test_upworthy.py
- Architecture
- Calibration's floor on later windows (25 Nov 2026)
- Scraping policy
- _settled

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 69 edges
2. `day()` - 61 edges
3. `Wire` - 49 edges
4. `Metric` - 46 edges
5. `Estimate` - 45 edges
6. `get_source()` - 44 edges
7. `Source` - 43 edges
8. `DelayForecast` - 39 edges
9. `Finding` - 37 edges
10. `connect()` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Who writes sentences` --references--> `Say`  [INFERRED]
  docs/design/contract.md → src/adperf/contract/types.py
- `Synthesis decision` --references--> `Settled`  [INFERRED]
  docs/design/interface.md → src/adperf/contract/types.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Limits` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_delay.py

## Import Cycles
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_say.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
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

## Communities (145 total, 40 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.26
Nodes (14): all_sources(), Capability, register(), Route, Source, CriteoUplift, Ga4Sample, HfReczoo (+6 more)

### Community 1 - "test_sources.py"
Cohesion: 0.15
Nodes (20): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler() (+12 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.10
Nodes (27): uplift(), _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model (+19 more)

### Community 3 - "cli.py"
Cohesion: 0.12
Nodes (19): analyze_ctr(), analyze_uplift(), build(), _decide(), explain_cmd(), fetch(), _friendly_errors(), ingest_upload() (+11 more)

### Community 4 - "mapping.py"
Cohesion: 0.10
Nodes (27): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+19 more)

### Community 5 - "test_contract.py"
Cohesion: 0.21
Nodes (12): Envelope, Range, RunPayload, explain_view(), track_record_view(), _envelope(), _estimated(), _null_paths() (+4 more)

### Community 6 - ".run"
Cohesion: 0.12
Nodes (17): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Second round (12 Nov 2026), Structure (Nov 2026), Third and fourth rounds (23 to 24 Nov 2026), Reconciliation notes (+9 more)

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

### Community 14 - "test_http.py"
Cohesion: 0.11
Nodes (21): TokenBucket, _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately() (+13 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "types.py"
Cohesion: 0.19
Nodes (21): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _run(), _table() (+13 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.20
Nodes (9): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026), Decisions for the product owner (+1 more)

### Community 20 - "pandas"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "SourceError"
Cohesion: 0.23
Nodes (5): SourceError, ConjuraMmm, packages_to_parquet(), _truthy(), Upworthy

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "day"
Cohesion: 0.13
Nodes (25): explain_data(), explain_text(), _answers(), _c1_rows_as_campaign_solo(), _cell(), _one_cell(), _run_days(), _segment_answers() (+17 more)

### Community 24 - "day"
Cohesion: 0.34
Nodes (13): day(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(), test_a_large_steady_campaign_is_not_given_small_campaigns_swings(), test_a_move_before_two_matured_windows_widens_next_window_ranges(), test_a_one_day_spike_in_one_campaign_does_not_widen_every_range() (+5 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "test_final_numbers.py"
Cohesion: 0.36
Nodes (8): _delay_and_totals(), test_a_final_number_stays_exact_after_calibration_acts(), test_a_forecast_for_final_numbers_is_scored_as_exactly_right(), test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(), test_restated_days_that_did_not_change_are_answered_as_final_numbers(), test_restated_days_that_grew_are_not_called_final(), _unmet(), _upload_each_day_once()

### Community 52 - "ctr_baseline.py"
Cohesion: 0.31
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - "pytest"
Cohesion: 0.15
Nodes (18): get_source(), test_ctr_baseline_on_warehouse(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month() (+10 more)

### Community 54 - "json"
Cohesion: 0.14
Nodes (15): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+7 more)

### Community 55 - "_changes.py"
Cohesion: 0.14
Nodes (30): The calibration defect (change-detection next-window ranges), Reconciliation notes, _upload_ids(), _call(), ChangeDetection, LastYear, _z(), _delay_point() (+22 more)

### Community 56 - "datetime"
Cohesion: 0.15
Nodes (9): brief_cmd(), capabilities_cmd(), changes_cmd(), _day(), _emit(), run_cmd(), track_record_cmd(), version_cmd() (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "ingest_day"
Cohesion: 0.21
Nodes (16): ingest_day(), _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_later_window_count_range_reads_as_whole_counts() (+8 more)

### Community 59 - "thin_segments.py"
Cohesion: 0.32
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.17
Nodes (22): CutProfile, DataProfile, has(), check(), min_events(), check(), min_segments(), check() (+14 more)

### Community 61 - "Snapshot"
Cohesion: 0.12
Nodes (22): Next implementation step, Reconciliation notes, profile(), _by_day(), _chi2_median(), _date(), _day_dispersion(), _fit_excess() (+14 more)

### Community 62 - "_files.py"
Cohesion: 0.30
Nodes (6): CriteoAttribution, csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "CachedResponse"
Cohesion: 0.26
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 65 - "Metric"
Cohesion: 0.18
Nodes (10): _additive_expectation(), _beta_binomial_interval(), _counted(), _discounted(), _dispersion(), _gamma_poisson_interval(), _paired(), _prior_strength() (+2 more)

### Community 66 - "run_build"
Cohesion: 0.16
Nodes (16): _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, ScalarQueryParameter, _status() (+8 more)

### Community 67 - "test_rules_src.py"
Cohesion: 0.24
Nodes (6): test_ctr_baseline_on_fixture(), test_secret_comes_from_env_first(), test_teads_from_local_file(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only(), test_zip_members_cannot_escape_the_destination()

### Community 68 - "load_parquet"
Cohesion: 0.18
Nodes (10): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, test_failed_load_rolls_back(), test_init_creates_schemas_and_log() (+2 more)

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.20
Nodes (17): Method, DatedRows, day_exports(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_engine_commands() (+9 more)

### Community 72 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 76 - "Pick"
Cohesion: 0.16
Nodes (21): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+13 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "duckdb"
Cohesion: 0.05
Nodes (64): Method, Reconciliation notes, cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main() (+56 more)

### Community 79 - "engine/__init__.py"
Cohesion: 0.09
Nodes (46): Shape, Synthesis decision, Reconciliation notes, Reconciliation notes, Run time and storage, Versions and tests, scorecard(), Capability (+38 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.13
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "connect"
Cohesion: 0.18
Nodes (9): init(), get_settings(), qualified(), connect(), init_warehouse(), table_exists(), fresh(), test_schema_setup_can_run_again() (+1 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 85 - "_calibration.py"
Cohesion: 0.19
Nodes (12): calibrate(), Calibration, _cell_edge(), _floor(), _h(), _inv(), _is_rate(), _scale() (+4 more)

### Community 86 - "conftest.py"
Cohesion: 0.26
Nodes (6): con(), fake_time(), FakeTime, make_client(), factory(), settings()

### Community 87 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 88 - "Ga360Sample"
Cohesion: 0.33
Nodes (5): _days(), Ga360Sample, _landed(), _runs(), _target()

### Community 89 - "delay_horizons.py"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 90 - "test_no_comments.py"
Cohesion: 0.17
Nodes (10): _rows(), avazu_zip(), uplift_csv(), _is_cli_command(), other_violations(), _python_files(), test_code_carries_no_comments(), violations() (+2 more)

### Community 91 - "README.md"
Cohesion: 0.15
Nodes (8): Attribution, Column notes, Data sources, Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 93 - "install_fake_sklift"
Cohesion: 0.24
Nodes (6): Download routes, QueryJobConfig, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.07
Nodes (27): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+19 more)

### Community 96 - "_views.py"
Cohesion: 0.11
Nodes (48): AnalysisRef, AvailableGroup, CapabilityRow, ChangeBase, ChangeTotals, Confidence, Driver, Effect (+40 more)

### Community 97 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.14
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.13
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Unavailable"
Cohesion: 0.21
Nodes (13): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Version rule, Versions, Who writes sentences (+5 more)

### Community 103 - "teads.py"
Cohesion: 0.17
Nodes (18): con(), criteo(), kuairec(), lam(), rows(), taobao(), channels(), con() (+10 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "_change_report.py"
Cohesion: 0.27
Nodes (9): Reconciliation notes (deviations from engine-core.md), call_of(), Change, ChangeReport, changes(), moved(), summarise(), _shrunk() (+1 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.17
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "test_views.py"
Cohesion: 0.15
Nodes (16): _cli(), _filled(), test_a_ledger_with_no_scored_forecast_has_nothing_scored_in_both_tables(), test_brief_and_changes_json_validate_and_match_their_text(), test_capabilities_json_has_one_row_per_analysis_and_scope_with_all_its_reasons(), test_every_wire_literal_lists_exactly_the_engines_values(), test_explain_json_validates_and_its_headline_is_the_texts_first_line(), test_run_json_carries_every_total_and_the_first_show_of_each_group() (+8 more)

### Community 108 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 110 - "Count ranges read as whole counts (6 Dec 2026)"
Cohesion: 0.33
Nodes (5): Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026), Not measured, What the numbers say

### Community 111 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "correct"
Cohesion: 0.27
Nodes (9): Count ranges read as whole counts (6 Dec 2026), Long real data and the calibration floor (25 Nov 2026), The three engine fixes together (6 Dec 2026), A year of real data: the GA360 replay (25 Nov 2026), Answer, Limits, What this means for the product, Where the rule lives (+1 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 119 - "hf_hub.py"
Cohesion: 0.18
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "secrets.py"
Cohesion: 0.47
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 122 - "http.py"
Cohesion: 0.24
Nodes (3): HttpError, RobotsDisallowed, StopCrawling

### Community 124 - "synthetic.py"
Cohesion: 0.26
Nodes (8): Campaign, CellScale, _final(), _seen(), _kind(), _one_of_each_kind(), _scenarios(), test_every_kind_of_explanation_reads_as_it_always_has()

### Community 125 - "ingest_seasonal_history"
Cohesion: 0.31
Nodes (8): ingest_seasonal_history(), conversions(), frame(), _season_forecasts(), test_a_holiday_forecast_moves_as_the_same_weeks_moved_a_year_earlier(), test_a_holiday_week_without_a_year_of_history_keeps_its_level_and_says_so(), test_outside_the_holiday_season_last_years_moves_are_ignored(), _this_window()

### Community 126 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.22
Nodes (8): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Ranking noise (6 Dec 2026), Tradeoffs accepted, Usage (caller's view)

### Community 127 - "research.py"
Cohesion: 0.42
Nodes (6): con(), delay(), groups(), quit_curve(), rows(), _spearman()

### Community 128 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 130 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 132 - "_say.py"
Cohesion: 0.14
Nodes (31): Calibration, Honesty, NextStep, NoRecord, Say, FollowUp, _again(), brief_notes() (+23 more)

### Community 133 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 135 - "test_upworthy.py"
Cohesion: 0.36
Nodes (5): _handler(), test_confirmatory_set_needs_its_own_option(), test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(), test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(), test_fixture_undeployed_header_lands_with_the_same_columns()

### Community 136 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 137 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 138 - "Scraping policy"
Cohesion: 0.40
Nodes (4): Excluded sources, Japan, Rules, Scraping policy

### Community 139 - "_settled"
Cohesion: 0.40
Nodes (3): FollowUp, _follow_up(), _settled()

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 691 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `adperf` connect `adperf` to `README.md`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1452991452991453 - nodes in this community are weakly interconnected._
- **Why does `Shape` connect `engine/__init__.py` to `_views.py`, `base.py`, `Score`, `correct`, `_calibration.py`, `_changes.py`, `_segments.py`, `Snapshot`, `adperf engine core: candidate 2, the two-ledger engine`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10299003322259136 - nodes in this community are weakly interconnected._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11522048364153627 - nodes in this community are weakly interconnected._