# Graph Report - json-contract  (2026-12-06)

## Corpus Check
- 163 files · ~169,233 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 1962 nodes · 5301 edges · 112 communities (84 shown, 28 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 600 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d4cdc72a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- test_sources.py
- numpy
- cli.py
- mapping.py
- Structure (Nov 2026)
- _changes.py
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
- _ledger.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Roadmap
- hte.py
- run_changes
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
- staging.stg_ga4_events
- staging.stg_kuairec_watch
- stg_lambda_memorability.sql
- staging.stg_teads_watchtime
- staging.stg_upload_delivery
- stg_uplift_hillstrom.sql
- stg_uplift_lenta.sql
- diagnostics
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- ctr_baseline.py
- get_source
- _ingest.py
- _types.py
- Research questions on the public data (10 Nov 2026)
- changes.py
- pytest
- json
- _capability.py
- Snapshot
- test_segment_ranking.py
- check
- PoliteClient
- _calibration.py
- run_build
- httpx
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- engine/__init__.py
- adperf app prototype
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- staging.stg_ga360_sessions
- test_build.py
- updates
- replay_conjura.py
- test_no_comments.py
- secrets.py
- Calibration by metric type and cell size (24 Nov 2026)
- Metric
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- Architecture
- duckdb
- conftest.py
- Judging ads on cost: does the winner change, and is it stable?
- test_mapping.py
- pandas
- Settings
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- TokenBucket
- install_fake_sklift
- How people use adperf: jobs, rituals and the research they still need
- ga4.py
- connect
- adperf engine core: candidate 2, the two-ledger engine
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- Change detection for the weekly review
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- http.py
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Holiday weeks in the next-window forecast (5 Dec 2026)
- README.md
- staging.stg_upworthy_packages
- math
- Pick
- ranges.py
- FakeBigQuery

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 69 edges
2. `get_source()` - 44 edges
3. `Source` - 43 edges
4. `day()` - 42 edges
5. `Metric` - 41 edges
6. `DelayForecast` - 38 edges
7. `Finding` - 36 edges
8. `Capability` - 35 edges
9. `ChangeDetection` - 34 edges
10. `Snapshot` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `fit_additive()`  [INFERRED]
  docs/findings/2026-11-cost.md → scripts/hte.py
- `Pass rule, fixed before the runs` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-ranges.md → scripts/replay_common.py
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_explain.py -> src/adperf/engine/__init__.py`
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
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`

## Communities (112 total, 28 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.05
Nodes (40): all_sources(), Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm (+32 more)

### Community 1 - "test_sources.py"
Cohesion: 0.13
Nodes (22): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load() (+14 more)

### Community 2 - "numpy"
Cohesion: 0.06
Nodes (59): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+51 more)

### Community 3 - "cli.py"
Cohesion: 0.11
Nodes (23): analyze_ctr(), analyze_uplift(), brief_cmd(), capabilities_cmd(), changes_cmd(), _day(), _decide(), explain_cmd() (+15 more)

### Community 4 - "mapping.py"
Cohesion: 0.14
Nodes (17): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+9 more)

### Community 5 - "Structure (Nov 2026)"
Cohesion: 0.14
Nodes (18): Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Second round (12 Nov 2026), Structure (Nov 2026), Third and fourth rounds (23 to 24 Nov 2026), Product decisions left open, Reconciliation notes (+10 more)

### Community 6 - "_changes.py"
Cohesion: 0.18
Nodes (15): Reconciliation notes, _call(), _chi2_median(), _date(), _day_dispersion(), _fit_excess(), _in_season(), _known_by_day() (+7 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "calibration_bakeoff.py"
Cohesion: 0.13
Nodes (30): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+22 more)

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
Cohesion: 0.16
Nodes (12): _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_retries_5xx_with_exponential_backoff(), handler(), test_robots_enforced_in_scrape_mode() (+4 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "_ledger.py"
Cohesion: 0.19
Nodes (15): Shape, Reconciliation notes, Run time and storage, append_estimates(), _count(), current_estimates(), decisions(), get_estimate() (+7 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 20 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 21 - "run_changes"
Cohesion: 0.20
Nodes (9): channel_checks(), _clicks_persist(), ingest(), load_cuts(), naive_floor(), run_changes(), _script(), totals_check() (+1 more)

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.13
Nodes (29): Method, day(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+21 more)

### Community 24 - "test_changes.py"
Cohesion: 0.15
Nodes (23): ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts() (+15 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "diagnostics"
Cohesion: 0.13
Nodes (9): Method, Reconciliation notes, by_month(), calibration_path(), delay_profile(), load_sessions(), diagnostics(), load_events() (+1 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.31
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - "get_source"
Cohesion: 0.21
Nodes (11): get_source(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_validates_dates(), test_meta_token_goes_in_header_not_url() (+3 more)

### Community 54 - "_ingest.py"
Cohesion: 0.17
Nodes (15): _cell_duplicates(), ingest_export(), ingest_rows(), _name_the_split(), UploadBlocked, UploadReport, append_upload(), upload_quality() (+7 more)

### Community 55 - "_types.py"
Cohesion: 0.12
Nodes (31): Reconciliation notes, _upload_ids(), ChangeDetection, DelayForecast, _from_row(), _additive_expectation(), _beta_binomial_interval(), _counted() (+23 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.07
Nodes (27): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+19 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "pytest"
Cohesion: 0.16
Nodes (12): ingest_day(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(), test_totals_made_on_a_short_history_are_calibrated_apart(), _tiny_campaign_export() (+4 more)

### Community 59 - "json"
Cohesion: 0.31
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_capability.py"
Cohesion: 0.14
Nodes (17): CutProfile, DataProfile, has(), check(), min_events(), check(), min_segments(), check() (+9 more)

### Community 61 - "Snapshot"
Cohesion: 0.25
Nodes (8): Next implementation step, profile(), _by_day(), _cut_cte(), _entity_col(), _name_col(), Snapshot, _sum_measures()

### Community 62 - "test_segment_ranking.py"
Cohesion: 0.24
Nodes (14): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+6 more)

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "PoliteClient"
Cohesion: 0.20
Nodes (5): Rules, HttpError, PoliteClient, RobotsDisallowed, StopCrawling

### Community 65 - "_calibration.py"
Cohesion: 0.06
Nodes (41): Long real data and the calibration floor (25 Nov 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped, 30-day forecast (days with a conversion seen) (+33 more)

### Community 66 - "run_build"
Cohesion: 0.18
Nodes (11): _relations(), render(), run_build(), sql_files(), StepResult, test_build_skips_everything_on_empty_warehouse(), _handler(), test_confirmatory_set_needs_its_own_option() (+3 more)

### Community 67 - "httpx"
Cohesion: 0.19
Nodes (10): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_cache_serves_repeat_gets(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series() (+2 more)

### Community 68 - "load_parquet"
Cohesion: 0.12
Nodes (16): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, The calibration defect (change-detection next-window ranges), What it means for the product (+8 more)

### Community 69 - "test_brief.py"
Cohesion: 0.22
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.20
Nodes (15): DatedRows, Campaign, CellScale, day_exports(), _final(), _seen(), slow_campaign_export(), _run() (+7 more)

### Community 72 - "engine/__init__.py"
Cohesion: 0.11
Nodes (32): Synthesis decision, Method, Reconciliation notes, Reconciliation notes (deviations from engine-core.md), picks(), Analysis, Capability, detect() (+24 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 76 - "test_build.py"
Cohesion: 0.22
Nodes (11): FakeBigQuery, ScalarQueryParameter, install_fake_bigquery(), _status(), test_ctr_events_mart(), test_delivery_mart(), test_lambda_memorability_staging_over_fixture_rows(), test_other_staging_views() (+3 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "replay_conjura.py"
Cohesion: 0.25
Nodes (16): add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), write_result(), delay_points() (+8 more)

### Community 79 - "test_no_comments.py"
Cohesion: 0.26
Nodes (7): _is_cli_command(), other_violations(), _python_files(), test_code_carries_no_comments(), violations(), _step_codes_in_engine_source(), test_every_step_an_analysis_can_log_has_a_sentence_in_explain()

### Community 80 - "secrets.py"
Cohesion: 0.36
Nodes (10): secret_status(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret() (+2 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "Metric"
Cohesion: 0.19
Nodes (16): Reconciliation notes, segment_ranking(), brief_lines(), _effect_words(), _gained(), _rate(), _sd(), _days() (+8 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 85 - "duckdb"
Cohesion: 0.15
Nodes (15): main(), main(), con(), criteo(), kuairec(), lam(), rows(), taobao() (+7 more)

### Community 86 - "conftest.py"
Cohesion: 0.26
Nodes (6): con(), fake_time(), FakeTime, make_client(), factory(), settings()

### Community 87 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 88 - "test_mapping.py"
Cohesion: 0.26
Nodes (10): _map(), test_generic_japanese_headers_and_cli_currency(), test_google_ads_utf16_with_titles_totals_and_percentages(), test_header_currency_beats_cli_currency(), test_japanese_meta_cp932_with_total_row(), test_meta_export(), test_missing_date_column_is_an_error(), test_normalise_header_extracts_currency() (+2 more)

### Community 89 - "pandas"
Cohesion: 0.19
Nodes (13): band(), capture(), errors(), load(), main(), pct(), table(), init_warehouse() (+5 more)

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "TokenBucket"
Cohesion: 0.25
Nodes (4): HostRateLimiter, TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 93 - "install_fake_sklift"
Cohesion: 0.20
Nodes (8): Download routes, QueryJobConfig, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_uplift_mart(), test_sklift_fetch_and_load()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "ga4.py"
Cohesion: 0.57
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 96 - "connect"
Cohesion: 0.25
Nodes (4): build(), init(), query(), connect()

### Community 98 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.25
Nodes (7): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.13
Nodes (14): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+6 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.17
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 108 - "http.py"
Cohesion: 0.18
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "README.md"
Cohesion: 0.20
Nodes (6): Attribution, Column notes, Data sources, Excluded sources, Japan, Scraping policy

### Community 129 - "math"
Cohesion: 0.06
Nodes (48): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+40 more)

### Community 132 - "Pick"
Cohesion: 0.12
Nodes (19): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method note (27 Nov 2026), Product decisions left open, Reconciliation notes (+11 more)

### Community 133 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 657 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `adperf` connect `adperf` to `README.md`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.05055724417426545 - nodes in this community are weakly interconnected._
- **Why does `SegmentRanking` connect `_types.py` to `math`, `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `engine/__init__.py`, `Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)`, `Metric`, `test_engine.py`, `_capability.py`, `Snapshot`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13227513227513227 - nodes in this community are weakly interconnected._
- **Why does `PoliteClient` connect `PoliteClient` to `SourceError`, `http.py`, `Architecture`, `conftest.py`, `Settings`, `TokenBucket`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._