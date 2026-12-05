# Graph Report - upload-preview  (2026-12-06)

## Corpus Check
- 180 files · ~187,638 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2226 nodes · 6335 edges · 129 communities (100 shown, 29 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 774 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `780bbde1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- get_source
- uplift_qini.py
- cli.py
- mapping.py
- test_contract.py
- _pooled_share_by_age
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
- Wire
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- pandas
- secrets.py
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
- day
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- _ledger.py
- First pass on the public datasets (10 Nov 2026)
- segment_defaults.py
- _types.py
- replay_conjura.py
- argparse
- ingest_day
- json
- _segments.py
- _changes.py
- test_upload_preview.py
- check
- adperf engine core: candidate 2, the two-ledger engine
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- run_build
- pytest
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- Estimate
- adperf app prototype
- staging.stg_ga360_sessions
- _brief.py
- updates
- adperf/__init__.py
- engine/__init__.py
- Calibration by metric type and cell size (24 Nov 2026)
- ranking_holdout.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- _calibration.py
- conftest.py
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- delay_horizons.py
- brief_eval.py
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- hte.py
- fakes.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- _views.py
- test_rules_scoring.py
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- Unavailable
- first_pass.py
- Change detection for the weekly review
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- test_views.py
- Results beside the earlier replays
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Count ranges read as whole counts (6 Dec 2026)
- Judging ads on cost: does the winner change, and is it stable?
- http.py
- Score
- Holiday weeks in the next-window forecast (5 Dec 2026)
- correct
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- Final numbers: say so, and answer (6 Dec 2026)
- ranges.py
- Pick
- test_explain_golden.py
- ga4.py
- duckdb
- numpy
- test_unmet.py
- math
- Roadmap
- connect
- _say.py
- README.md
- test_ga360_sample.py
- Architecture
- Calibration's floor on later windows (25 Nov 2026)
- Results

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 69 edges
2. `day()` - 62 edges
3. `Wire` - 52 edges
4. `Metric` - 47 edges
5. `Estimate` - 45 edges
6. `get_source()` - 44 edges
7. `Source` - 43 edges
8. `DelayForecast` - 39 edges
9. `connect()` - 38 edges
10. `Finding` - 37 edges

## Surprising Connections (you probably didn't know these)
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Method` --references--> `tau()`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → scripts/upworthy_creative.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Who writes sentences` --references--> `Say`  [INFERRED]
  docs/design/contract.md → src/adperf/contract/types.py
- `Synthesis decision` --references--> `Settled`  [INFERRED]
  docs/design/interface.md → src/adperf/contract/types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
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
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`

## Communities (129 total, 29 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.05
Nodes (37): Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm, CriteoAttribution (+29 more)

### Community 1 - "get_source"
Cohesion: 0.13
Nodes (26): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_meta_token_goes_in_header_not_url() (+18 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.12
Nodes (24): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+16 more)

### Community 3 - "cli.py"
Cohesion: 0.09
Nodes (29): analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _day(), _decide() (+21 more)

### Community 4 - "mapping.py"
Cohesion: 0.06
Nodes (39): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+31 more)

### Community 5 - "test_contract.py"
Cohesion: 0.27
Nodes (9): Range, RunPayload, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_an_envelope_survives_a_round_trip_through_json() (+1 more)

### Community 6 - "_pooled_share_by_age"
Cohesion: 0.20
Nodes (12): Third and fourth rounds (23 to 24 Nov 2026), Reconciliation notes, What changed, _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _final_platforms() (+4 more)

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

### Community 14 - "test_http.py"
Cohesion: 0.16
Nodes (12): _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_retries_5xx_with_exponential_backoff(), handler(), test_robots_enforced_in_scrape_mode() (+4 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "Wire"
Cohesion: 0.16
Nodes (28): Versions, _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _run() (+20 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "pandas"
Cohesion: 0.18
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "secrets.py"
Cohesion: 0.30
Nodes (11): secret_set(), secret_status(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring() (+3 more)

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.12
Nodes (27): Method, explain_data(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+19 more)

### Community 24 - "test_changes.py"
Cohesion: 0.18
Nodes (21): ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts() (+13 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.13
Nodes (15): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+7 more)

### Community 46 - "day"
Cohesion: 0.42
Nodes (9): day(), _delay_and_totals(), test_a_final_number_stays_exact_after_calibration_acts(), test_a_forecast_for_final_numbers_is_scored_as_exactly_right(), test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(), test_restated_days_that_did_not_change_are_answered_as_final_numbers(), test_restated_days_that_grew_are_not_called_final(), _unmet() (+1 more)

### Community 52 - "_ledger.py"
Cohesion: 0.13
Nodes (22): Next implementation step, Reconciliation notes, profile(), _by_day(), _date(), _in_season(), _last_year(), append_estimates() (+14 more)

### Community 53 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 54 - "segment_defaults.py"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_types.py"
Cohesion: 0.14
Nodes (28): Second round (12 Nov 2026), Shape, The calibration defect (change-detection next-window ranges), Reconciliation notes, Reconciliation notes, ChangeDetection, LastYear, DelayForecast (+20 more)

### Community 56 - "replay_conjura.py"
Cohesion: 0.22
Nodes (13): channel_checks(), _clicks_persist(), delay_points(), ingest(), load_cuts(), main(), naive_floor(), pick_series() (+5 more)

### Community 57 - "argparse"
Cohesion: 0.19
Nodes (10): Reconciliation notes (deviations from engine-core.md and the brief), main(), answers(), call_of(), exports(), judge(), main(), matured_days() (+2 more)

### Community 58 - "ingest_day"
Cohesion: 0.21
Nodes (16): ingest_day(), _calibrated_predictions(), _is_whole(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_count_range_reads_as_whole_counts_raw_and_corrected(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_later_window_count_range_reads_as_whole_counts() (+8 more)

### Community 59 - "json"
Cohesion: 0.22
Nodes (12): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+4 more)

### Community 60 - "_segments.py"
Cohesion: 0.09
Nodes (34): CutProfile, DataProfile, has(), check(), min_events(), check(), min_segments(), check() (+26 more)

### Community 61 - "_changes.py"
Cohesion: 0.16
Nodes (16): Reconciliation notes (deviations from engine-core.md), call_of(), Change, changes(), moved(), summarise(), _call(), _chi2_median() (+8 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.22
Nodes (8): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Ranking noise (6 Dec 2026), Tradeoffs accepted, Usage (caller's view)

### Community 65 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "run_build"
Cohesion: 0.17
Nodes (12): _relations(), render(), run_build(), sql_files(), StepResult, table_exists(), test_build_skips_everything_on_empty_warehouse(), _handler() (+4 more)

### Community 67 - "pytest"
Cohesion: 0.13
Nodes (16): test_ctr_baseline_on_fixture(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_cache_serves_repeat_gets(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+8 more)

### Community 68 - "load_parquet"
Cohesion: 0.10
Nodes (19): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number (+11 more)

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.27
Nodes (12): day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_engine_commands() (+4 more)

### Community 72 - "Estimate"
Cohesion: 0.19
Nodes (14): PickSide, SegmentRef, Subject, _to_row(), settled(), Estimate, _flags(), forecast_claim() (+6 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 76 - "_brief.py"
Cohesion: 0.15
Nodes (22): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+14 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.13
Nodes (21): Method, Reconciliation notes, add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows() (+13 more)

### Community 79 - "engine/__init__.py"
Cohesion: 0.10
Nodes (40): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Structure (Nov 2026), Synthesis decision, Reconciliation notes, Analysis (+32 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 85 - "_calibration.py"
Cohesion: 0.20
Nodes (13): calibrate(), Calibration, _cell_edge(), _floor(), _h(), _inv(), _is_rate(), _scale() (+5 more)

### Community 86 - "conftest.py"
Cohesion: 0.26
Nodes (6): con(), fake_time(), FakeTime, make_client(), factory(), settings()

### Community 87 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 89 - "delay_horizons.py"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 90 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "hte.py"
Cohesion: 0.24
Nodes (10): Method, Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict() (+2 more)

### Community 93 - "fakes.py"
Cohesion: 0.10
Nodes (23): Download routes, criteo_tsv(), criteo_tsv_gz(), criteo_zip(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter, install_fake_bigquery() (+15 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 96 - "_views.py"
Cohesion: 0.13
Nodes (36): AnalysisRef, AvailableGroup, CapabilityRow, ChangeBase, ChangeTotals, Driver, Envelope, InRange (+28 more)

### Community 97 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.14
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Unavailable"
Cohesion: 0.23
Nodes (12): No nulls, One row per analysis, every reason inside, Package, Regenerate the schema, The JSON contract, Version rule, Who writes sentences, The contract (+4 more)

### Community 103 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (13): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+5 more)

### Community 107 - "test_views.py"
Cohesion: 0.19
Nodes (17): _cli(), _filled(), test_a_ledger_with_no_scored_forecast_has_nothing_scored_in_both_tables(), test_an_unavailable_number_must_carry_a_reason(), test_brief_and_changes_json_validate_and_match_their_text(), test_capabilities_json_has_one_row_per_analysis_and_scope_with_all_its_reasons(), test_every_wire_literal_lists_exactly_the_engines_values(), test_explain_json_validates_and_its_headline_is_the_texts_first_line() (+9 more)

### Community 108 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.33
Nodes (6): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Run time

### Community 110 - "Count ranges read as whole counts (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026), Not measured, Versions and tests, What the numbers say

### Community 111 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.18
Nodes (10): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Not done, Results, The market already prices segments in, partly (Q4) (+2 more)

### Community 112 - "http.py"
Cohesion: 0.06
Nodes (20): Rules, CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn() (+12 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "correct"
Cohesion: 0.27
Nodes (9): Count ranges read as whole counts (6 Dec 2026), Long real data and the calibration floor (25 Nov 2026), The three engine fixes together (6 Dec 2026), A year of real data: the GA360 replay (25 Nov 2026), Answer, Limits, What this means for the product, Where the rule lives (+1 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 123 - "Pick"
Cohesion: 0.14
Nodes (14): Confidence, Effect, FollowUp, Pick, Volume, FollowUp, Pick, confidence() (+6 more)

### Community 124 - "test_explain_golden.py"
Cohesion: 0.27
Nodes (8): explain_text(), Campaign, CellScale, test_a_day_with_nothing_seen_yet_is_forecast_from_its_clicks(), _kind(), _one_of_each_kind(), _scenarios(), test_every_kind_of_explanation_reads_as_it_always_has()

### Community 125 - "ga4.py"
Cohesion: 0.57
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 126 - "duckdb"
Cohesion: 0.36
Nodes (7): main(), con(), curve(), drivers(), model(), overview(), rows()

### Community 127 - "numpy"
Cohesion: 0.27
Nodes (9): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _synthetic_uplift() (+1 more)

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 130 - "Roadmap"
Cohesion: 0.11
Nodes (17): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026), Decisions for the product owner (+9 more)

### Community 131 - "connect"
Cohesion: 0.11
Nodes (8): init(), get_settings(), Settings, connect(), init_warehouse(), fresh(), test_schema_setup_can_run_again(), test_unknown_dimensions_are_refused_unless_file_local()

### Community 132 - "_say.py"
Cohesion: 0.14
Nodes (31): Calibration, Honesty, MatchedField, NextStep, NoRecord, Say, ChangeReport, _again() (+23 more)

### Community 133 - "README.md"
Cohesion: 0.18
Nodes (6): Attribution, Column notes, Data sources, Excluded sources, Japan, Scraping policy

### Community 134 - "test_ga360_sample.py"
Cohesion: 0.14
Nodes (6): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter, test_lands_one_file_per_day_after_a_dry_run(), test_validates_dates()

### Community 136 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 137 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 145 - "Results"
Cohesion: 0.50
Nodes (4): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 685 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HttpError` connect `http.py` to `pytest`, `cli.py`, `test_http.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.05259768140832975 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `get_source`, `run_build`, `pytest`, `cli.py`, `test_ga360_sample.py`, `http.py`, `fakes.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `get_source` be split into smaller, more focused modules?**
  _Cohesion score 0.13368983957219252 - nodes in this community are weakly interconnected._
- **Why does `SegmentRanking` connect `_types.py` to `Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)`, `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `_brief.py`, `engine/__init__.py`, `test_engine.py`, `_ledger.py`, `How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)`, `_segments.py`, `Honest ranges for segment click rate and change detection (24 Nov 2026)`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._