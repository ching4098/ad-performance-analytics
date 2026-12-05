# Graph Report - ef-final  (2026-12-06)

## Corpus Check
- 165 files · ~171,111 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 1978 nodes · 5359 edges · 115 communities (84 shown, 31 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 602 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `93210395`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- test_sources.py
- uplift_qini.py
- cli.py
- mapping.py
- first_pass.py
- _change_report.py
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
- Estimate
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Roadmap
- cost.py
- run_changes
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
- segment_defaults.py
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- test_segment_ranking.py
- get_source
- engine/__init__.py
- _ledger.py
- Research questions on the public data (10 Nov 2026)
- changes.py
- ingest_day
- json
- _segments.py
- Snapshot
- .run
- check
- brief_eval.py
- _calibration.py
- run_build
- test_rules_src.py
- load_parquet
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- Metric
- adperf app prototype
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- staging.stg_ga360_sessions
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- updates
- replay_conjura.py
- First pass on the public datasets (10 Nov 2026)
- CachedResponse
- Calibration by metric type and cell size (24 Nov 2026)
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- Architecture
- duckdb
- settings
- .__init__
- correct
- pandas
- test_rules_scoring.py
- README.md
- numpy
- install_fake_sklift
- How people use adperf: jobs, rituals and the research they still need
- Results beside the earlier replays
- test_final_numbers.py
- Settings
- adperf engine core: candidate 2, the two-ledger engine
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- Calibration's floor on later windows (25 Nov 2026)
- Score
- Change detection for the weekly review
- Final numbers: say so, and answer (6 Dec 2026)
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- by_month
- PoliteClient
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Holiday weeks in the next-window forecast (5 Dec 2026)
- staging.stg_upworthy_packages
- math
- ranges.py
- FakeBigQuery

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 69 edges
2. `day()` - 48 edges
3. `get_source()` - 44 edges
4. `Source` - 43 edges
5. `Metric` - 41 edges
6. `DelayForecast` - 39 edges
7. `Finding` - 37 edges
8. `Capability` - 35 edges
9. `ChangeDetection` - 34 edges
10. `Snapshot` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Pass rule, fixed before the runs` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-ranges.md → scripts/replay_common.py
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Method` --references--> `tau()`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → scripts/upworthy_creative.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `The cause` --references--> `correct()`  [INFERRED]
  docs/findings/2026-11-calibration-floor.md → src/adperf/engine/_calibration.py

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

## Communities (115 total, 31 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.05
Nodes (37): Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm, CriteoAttribution (+29 more)

### Community 1 - "test_sources.py"
Cohesion: 0.14
Nodes (20): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler() (+12 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (25): uplift(), _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model (+17 more)

### Community 3 - "cli.py"
Cohesion: 0.07
Nodes (40): analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _day(), _decide() (+32 more)

### Community 4 - "mapping.py"
Cohesion: 0.06
Nodes (39): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+31 more)

### Community 5 - "first_pass.py"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 6 - "_change_report.py"
Cohesion: 0.23
Nodes (11): Reconciliation notes (deviations from engine-core.md), call_of(), Change, change_pct(), ChangeReport, changes(), headline(), moved() (+3 more)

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
Cohesion: 0.10
Nodes (22): TokenBucket, _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately() (+14 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "Estimate"
Cohesion: 0.22
Nodes (9): Reconciliation notes, Run time and storage, append_estimates(), _count(), get_estimate(), record_decision(), _to_row(), _digest() (+1 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 20 - "cost.py"
Cohesion: 0.07
Nodes (40): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+32 more)

### Community 21 - "run_changes"
Cohesion: 0.20
Nodes (9): channel_checks(), _clicks_persist(), ingest(), load_cuts(), naive_floor(), run_changes(), _script(), totals_check() (+1 more)

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "day"
Cohesion: 0.13
Nodes (30): Method, RunReport, day(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores() (+22 more)

### Community 24 - "test_changes.py"
Cohesion: 0.15
Nodes (23): ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts() (+15 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "segment_defaults.py"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "test_segment_ranking.py"
Cohesion: 0.13
Nodes (21): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask() (+13 more)

### Community 53 - "get_source"
Cohesion: 0.13
Nodes (20): get_source(), test_ctr_baseline_on_warehouse(), test_fetch_verifies_lands_parquet_and_stages(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_validates_dates() (+12 more)

### Community 54 - "engine/__init__.py"
Cohesion: 0.12
Nodes (33): Shape, Structure (Nov 2026), Synthesis decision, Reconciliation notes, Analysis, Capability, detect(), _cell_duplicates() (+25 more)

### Community 55 - "_ledger.py"
Cohesion: 0.16
Nodes (25): The calibration defect (change-detection next-window ranges), Reconciliation notes, _call(), ChangeDetection, LastYear, _z(), DelayForecast, _from_row() (+17 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.13
Nodes (13): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+5 more)

### Community 57 - "changes.py"
Cohesion: 0.23
Nodes (9): Reconciliation notes (deviations from engine-core.md and the brief), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "ingest_day"
Cohesion: 0.27
Nodes (9): ingest_day(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(), test_totals_made_on_a_short_history_are_calibrated_apart(), _tiny_campaign_export() (+1 more)

### Community 59 - "json"
Cohesion: 0.31
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.09
Nodes (28): CutProfile, DataProfile, has(), check(), min_events(), check(), min_segments(), check() (+20 more)

### Community 61 - "Snapshot"
Cohesion: 0.12
Nodes (23): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Next implementation step, Second round (12 Nov 2026), profile(), _by_day() (+15 more)

### Community 62 - ".run"
Cohesion: 0.20
Nodes (12): Third and fourth rounds (23 to 24 Nov 2026), Reconciliation notes, What changed, _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _final_platforms() (+4 more)

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 65 - "_calibration.py"
Cohesion: 0.30
Nodes (10): calibrate(), Calibration, _h(), _is_rate(), _scale(), scorecard(), _sides(), size_band() (+2 more)

### Community 66 - "run_build"
Cohesion: 0.16
Nodes (17): _relations(), render(), run_build(), sql_files(), StepResult, table_exists(), FakeBigQuery, ScalarQueryParameter (+9 more)

### Community 67 - "test_rules_src.py"
Cohesion: 0.20
Nodes (8): test_ctr_baseline_on_fixture(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_version_must_be_a_number(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only(), test_zip_members_cannot_escape_the_destination()

### Community 68 - "load_parquet"
Cohesion: 0.10
Nodes (19): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number (+11 more)

### Community 69 - "test_brief.py"
Cohesion: 0.22
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "synthetic.py"
Cohesion: 0.20
Nodes (15): DatedRows, Campaign, CellScale, day_exports(), _final(), _seen(), slow_campaign_export(), _run() (+7 more)

### Community 72 - "Metric"
Cohesion: 0.09
Nodes (36): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+28 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 76 - "How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)"
Cohesion: 0.18
Nodes (10): Answer, How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026), Limits, Method, Pairs that differ in one field, Repeated creatives, Results, Spread by what the test varied (+2 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "replay_conjura.py"
Cohesion: 0.22
Nodes (18): main(), add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), segment_ranking() (+10 more)

### Community 79 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.14
Nodes (14): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+6 more)

### Community 80 - "CachedResponse"
Cohesion: 0.26
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.20
Nodes (9): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026), Decisions for the product owner (+1 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 85 - "duckdb"
Cohesion: 0.17
Nodes (15): main(), channels(), con(), countries(), delay(), overview(), rows(), main() (+7 more)

### Community 86 - "settings"
Cohesion: 0.23
Nodes (6): con(), fake_time(), FakeTime, make_client(), factory(), settings()

### Community 88 - "correct"
Cohesion: 0.28
Nodes (8): Long real data and the calibration floor (25 Nov 2026), A year of real data: the GA360 replay (25 Nov 2026), Answer, Limits, What this means for the product, correct(), _floor(), _inv()

### Community 89 - "pandas"
Cohesion: 0.13
Nodes (14): Method, Reconciliation notes, band(), capture(), errors(), load(), main(), pct() (+6 more)

### Community 90 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 91 - "README.md"
Cohesion: 0.12
Nodes (11): Attribution, Column notes, Data sources, Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap (+3 more)

### Community 92 - "numpy"
Cohesion: 0.19
Nodes (15): Reconciliation notes, con(), delay(), groups(), quit_curve(), rows(), _spearman(), _chi2_median() (+7 more)

### Community 93 - "install_fake_sklift"
Cohesion: 0.24
Nodes (6): Download routes, QueryJobConfig, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Results beside the earlier replays"
Cohesion: 0.22
Nodes (9): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected), Lower bounds a fraction above a whole count, Other numbers (+1 more)

### Community 96 - "test_final_numbers.py"
Cohesion: 0.39
Nodes (7): _delay_and_totals(), test_a_forecast_for_final_numbers_is_scored_as_exactly_right(), test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(), test_restated_days_that_did_not_change_are_answered_as_final_numbers(), test_restated_days_that_grew_are_not_called_final(), _unmet(), _upload_each_day_once()

### Community 98 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.25
Nodes (7): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Moved from code (27 Nov 2026), Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.14
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.13
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.17
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 108 - "PoliteClient"
Cohesion: 0.20
Nodes (5): Rules, HttpError, PoliteClient, RobotsDisallowed, StopCrawling

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+2 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 133 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 662 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SegmentRanking` connect `_ledger.py` to `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `Metric`, `Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)`, `How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)`, `replay_conjura.py`, `engine/__init__.py`, `day`, `_segments.py`, `Snapshot`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.05035460992907802 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `test_sources.py`, `test_rules_src.py`, `cli.py`, `pytest`, `test_segment_ranking.py`, `get_source`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1402116402116402 - nodes in this community are weakly interconnected._
- **Why does `adperf` connect `adperf` to `README.md`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._