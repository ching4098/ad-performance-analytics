# Graph Report - ad-performance-analytics  (2026-11-24)

## Corpus Check
- 121 files · ~130,579 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1838 nodes · 4323 edges · 120 communities (75 shown, 45 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 526 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4b9bdc4e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- config.py
- _changes.py
- Build on authorized and first-party ad data
- conftest.py
- columns
- columns
- columns
- columns
- columns
- test_http.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- calibration_bakeoff.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Phases
- cost.py
- SkliftUplift
- adperf
- test_engine.py
- .__init__
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- LoadResult
- staging.stg_criteo_attribution
- CLAUDE.md
- research/README.md
- adperf
- staging.stg_ga4_events
- staging.stg_kuairec_watch
- staging.stg_lambda_memorability
- staging.stg_teads_watchtime
- staging.stg_upload_delivery
- stg_uplift_hillstrom.sql
- stg_uplift_lenta.sql
- json
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- ctr_baseline.py
- .__init__
- ingest_export
- _ledger.py
- Research questions on the public data (10 Nov 2026)
- changes.py
- warehouse.py
- json
- _analyses.py
- Snapshot
- hte.py
- decide
- brief_eval.py
- Finding
- get_source
- hf_reczoo.py
- hf_hub.py
- .__init__
- ._send
- install_fake_sklift
- brief
- day_exports
- Settings
- Pick
- Judging ads on cost: does the winner change, and is it stable?
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- pandas
- test_changes.py
- fakes.py
- Calibration by metric type and cell size (24 Nov 2026)
- _window_correlation
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- SegmentRanking
- Estimate
- test_brief.py
- What the numbers say
- Architecture
- numpy
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- test_calibration.py
- FakeBigQuery
- How people use adperf: jobs, rituals and the research they still need
- engine/__init__.py
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- _cell
- Metric
- Change detection for the weekly review
- test_segment_ranking.py
- TokenBucket
- FollowUp
- PlatformMapping
- Results

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 40 edges
2. `day()` - 37 edges
3. `Metric` - 36 edges
4. `Source` - 36 edges
5. `Shape` - 34 edges
6. `SegmentRanking` - 32 edges
7. `DelayForecast` - 32 edges
8. `ChangeDetection` - 31 edges
9. `Snapshot` - 30 edges
10. `Breakdown` - 30 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `track_record()`  [INFERRED]
  docs/findings/2026-11-ga4-replay.md → src/adperf/engine/__init__.py
- `Limits` --references--> `track_record()`  [INFERRED]
  docs/findings/2026-11-two-horizons.md → src/adperf/engine/__init__.py
- `Answer` --references--> `ranking_metric()`  [INFERRED]
  docs/findings/2026-11-segment-defaults.md → src/adperf/engine/_analyses.py
- `Method choice` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_analyses.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/teads_watchtime.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/open_bandit.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/sklift_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upload_csv.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga4_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_attribution.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/meta_ad_library.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (120 total, 45 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.14
Nodes (13): MappedExport, Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, HfReczoo (+5 more)

### Community 1 - "test_sources.py"
Cohesion: 0.13
Nodes (19): get_source(), kuairec_matrix(), parquet_bytes(), test_meta_token_goes_in_header_not_url(), test_teads_from_local_file(), _hf_parquet_handler(), handler(), test_criteo_uplift_fetch_and_load() (+11 more)

### Community 2 - "numpy"
Cohesion: 0.09
Nodes (23): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), Model, NumpyLogit, NumpyRidge, perfect_score() (+15 more)

### Community 3 - "cli.py"
Cohesion: 0.08
Nodes (31): load_uplift_frame(), analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _day() (+23 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (28): _decode(), HeaderMatch, load_mapping(), map_export(), MappingError, match_header(), normalise_header(), normalise_value() (+20 more)

### Community 5 - "config.py"
Cohesion: 0.10
Nodes (18): con(), criteo(), kuairec(), lam(), rows(), taobao(), channels(), con() (+10 more)

### Community 6 - "_changes.py"
Cohesion: 0.07
Nodes (21): Reconciliation notes (deviations from engine-core.md), _beta_binomial_interval(), _gamma_poisson_interval(), _log_interval(), _call(), call_of(), change_pct(), _chi2_median() (+13 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "conftest.py"
Cohesion: 0.21
Nodes (6): con(), fake_time(), FakeTime, make_client(), factory(), settings()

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
Cohesion: 0.13
Nodes (17): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+9 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.09
Nodes (27): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+19 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Open Bandit: the causal result, Results by dataset, TaobaoAd: display ads, observational (+4 more)

### Community 17 - "calibration_bakeoff.py"
Cohesion: 0.16
Nodes (16): _apply(), band(), design(), family(), _fit_group(), gate_rows(), load(), main() (+8 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Phases"
Cohesion: 0.14
Nodes (13): Cost: free by default, Do these now (long lead times), Out of scope, Parked product ideas, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data (+5 more)

### Community 20 - "cost.py"
Cohesion: 0.12
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 22 - "adperf"
Cohesion: 0.12
Nodes (16): adperf, Code knowledge graph (graphify), Commands, Data routes, Keep it current, Layout, Licences, Pull the public data (+8 more)

### Community 23 - "test_engine.py"
Cohesion: 0.18
Nodes (23): Method, RunReport, day(), _answers(), _by_horizon(), _forget_remembered_scores(), _run_days(), _segment_answers() (+15 more)

### Community 24 - ".__init__"
Cohesion: 0.15
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 46 - "json"
Cohesion: 0.11
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.21
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 54 - "ingest_export"
Cohesion: 0.12
Nodes (14): _cell_duplicates(), ingest_export(), ingest_rows(), _name_the_split(), run(), UploadBlocked, UploadReport, append_upload() (+6 more)

### Community 55 - "_ledger.py"
Cohesion: 0.09
Nodes (25): Shape, Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Run time, Method (+17 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.14
Nodes (12): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+4 more)

### Community 57 - "changes.py"
Cohesion: 0.13
Nodes (9): main(), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+1 more)

### Community 58 - "warehouse.py"
Cohesion: 0.06
Nodes (28): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Implementation reconciliation, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view), daily_exports() (+20 more)

### Community 59 - "json"
Cohesion: 0.17
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_analyses.py"
Cohesion: 0.10
Nodes (22): CutProfile, DataProfile, DefaultSegmentRanking, has(), check(), min_events(), check(), min_segments() (+14 more)

### Community 61 - "Snapshot"
Cohesion: 0.15
Nodes (11): Next implementation step, Synthesis decision, Reconciliation notes, _by_day(), _cut_cte(), _entity_col(), _inputs_by_day(), _name_col() (+3 more)

### Community 62 - "hte.py"
Cohesion: 0.20
Nodes (10): Method, Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict() (+2 more)

### Community 63 - "decide"
Cohesion: 0.17
Nodes (9): Reconciliation notes, Brief, brief_lines(), decide(), _gained(), append_estimates(), _count(), current_estimates() (+1 more)

### Community 64 - "brief_eval.py"
Cohesion: 0.14
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 65 - "Finding"
Cohesion: 0.08
Nodes (15): Analysis, calibrate(), Calibration, correct(), _h(), _inv(), _scale(), scorecard() (+7 more)

### Community 66 - "get_source"
Cohesion: 0.16
Nodes (13): _relations(), render(), run_build(), sql_files(), StepResult, test_ctr_baseline_on_warehouse(), _status(), test_build_skips_everything_on_empty_warehouse() (+5 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.17
Nodes (5): main(), csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.15
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 69 - ".__init__"
Cohesion: 0.08
Nodes (6): SourceError, _credentials(), _days(), Ga4Sample, OpenBandit, _sklift_datasets()

### Community 70 - "._send"
Cohesion: 0.15
Nodes (4): HttpError, PoliteClient, RobotsDisallowed, StopCrawling

### Community 71 - "install_fake_sklift"
Cohesion: 0.22
Nodes (9): Download routes, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_uplift_mart(), test_ga4_validates_dates_and_project() (+1 more)

### Community 72 - "brief"
Cohesion: 0.13
Nodes (17): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Product decisions left open, Results, The ranked brief and following up on decisions (24 Nov 2026) (+9 more)

### Community 73 - "day_exports"
Cohesion: 0.15
Nodes (13): DatedRows, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 76 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.18
Nodes (10): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Not done, Results, The market already prices segments in, partly (Q4) (+2 more)

### Community 77 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 78 - "pandas"
Cohesion: 0.36
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 79 - "test_changes.py"
Cohesion: 0.18
Nodes (9): _by_campaign(), _ingest(), test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(), test_a_shift_is_called_real_and_traced_to_its_segment_and_steady_ones_are_not(), test_a_young_week_is_read_once_late_conversions_arrive_not_as_a_drop(), test_changes_cli_golden(), test_without_a_learned_delay_a_young_window_is_too_early(), test_nothing_outside_the_engine_imports_its_private_modules() (+1 more)

### Community 80 - "fakes.py"
Cohesion: 0.29
Nodes (7): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), test_criteo_fetch_and_load(), handler(), test_criteo_zip_override(), handler()

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.13
Nodes (14): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+6 more)

### Community 82 - "_window_correlation"
Cohesion: 0.21
Nodes (6): _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _relative_drift(), _window_correlation()

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "SegmentRanking"
Cohesion: 0.09
Nodes (14): Second round (12 Nov 2026), Answer, Built version, replayed, Limits, Reconciliation notes, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product (+6 more)

### Community 85 - "Estimate"
Cohesion: 0.15
Nodes (11): The contract, Method, picks(), _entity_key(), _recommend(), _with_verdicts(), _to_row(), _digest() (+3 more)

### Community 86 - "test_brief.py"
Cohesion: 0.22
Nodes (8): _campaign(), _ingest(), _reshaped(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest()

### Community 87 - "What the numbers say"
Cohesion: 0.15
Nodes (13): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+5 more)

### Community 89 - "Architecture"
Cohesion: 0.12
Nodes (12): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Attribution, Data sources (+4 more)

### Community 90 - "numpy"
Cohesion: 0.29
Nodes (7): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift()

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "test_calibration.py"
Cohesion: 0.26
Nodes (6): ingest_day(), _run(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(), test_totals_made_on_a_short_history_are_calibrated_apart(), _tiny_export()

### Community 93 - "FakeBigQuery"
Cohesion: 0.20
Nodes (4): FakeBigQuery, QueryJobConfig, ScalarQueryParameter, test_ga4_exports_one_file_per_day()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 98 - "engine/__init__.py"
Cohesion: 0.16
Nodes (13): Reconciliation notes, _days(), explain(), fmt(), Explanation, _money(), _n(), _pct() (+5 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.17
Nodes (11): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+3 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 101 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.15
Nodes (10): Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon, Results: run time (+2 more)

### Community 102 - "_cell"
Cohesion: 0.20
Nodes (7): _cell(), _one_cell(), _solo(), test_a_cell_uploaded_three_times_reads_back_as_it_was_on_each_date(), test_a_device_file_and_a_total_file_are_never_summed(), test_rows_colliding_on_a_cell_are_refused_with_the_fix(), test_same_upload_twice_writes_once()

### Community 103 - "Metric"
Cohesion: 0.20
Nodes (7): Reconciliation notes, _counted(), _rate(), _sd(), _is_rate(), Interval, Metric

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "test_segment_ranking.py"
Cohesion: 0.50
Nodes (7): _ranked(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions(), test_cost_ranking_compares_segments_within_one_campaign(), test_explain_text_of_a_default_ranking_answer(), test_without_impressions_segments_are_ranked_by_conversion_rate(), _upload()

### Community 106 - "TokenBucket"
Cohesion: 0.38
Nodes (3): TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 109 - "Results"
Cohesion: 0.50
Nodes (4): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 817 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **45 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DelayForecast` connect `_ledger.py` to `Finding`, `engine/__init__.py`, `Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)`, `_changes.py`, `Metric`, `Delay forecast: zero-so-far days and the horizon (12 Nov 2026)`, `SegmentRanking`, `test_engine.py`, `_analyses.py`, `Snapshot`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `SourceError` (e.g. with `CriteoAttribution` and `Ga4Sample`) actually correct?**
  _`SourceError` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `base.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14030612244897958 - nodes in this community are weakly interconnected._
- **Why does `Delay forecast: zero-so-far days and the horizon (12 Nov 2026)` connect `Delay forecast: zero-so-far days and the horizon (12 Nov 2026)` to `_ledger.py`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.08787878787878788 - nodes in this community are weakly interconnected._