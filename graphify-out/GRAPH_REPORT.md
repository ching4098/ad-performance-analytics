# Graph Report - ad-performance-analytics  (2026-12-05)

## Corpus Check
- 163 files · ~168,985 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1987 nodes · 5239 edges · 130 communities (78 shown, 52 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 572 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3ed68f36`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- SourceError
- test_sources.py
- uplift_qini.py
- cli.py
- mapping.py
- duckdb
- _changes.py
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
- _ledger.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Roadmap
- pandas
- replay_conjura.py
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
- get_source
- _ingest.py
- _ledger.py
- Research questions on the public data (10 Nov 2026)
- changes.py
- synthetic.py
- json
- _capability.py
- ChangeDetection
- test_local_sources.py
- check
- brief_eval.py
- _calibration.py
- get_source
- test_rules_src.py
- load_parquet
- test_brief.py
- day_exports
- raw.conjura_mmm
- _types.py
- adperf app prototype
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- staging.stg_ga360_sessions
- How much do creatives differ inside a randomised test? The Upworthy archive (5 Dec 2026)
- updates
- replay_ga360.py
- Calibration by metric type and cell size (24 Nov 2026)
- _explain.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- README.md
- duckdb
- pandas
- test_rules_scoring.py
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- research.py
- install_fake_sklift
- How people use adperf: jobs, rituals and the research they still need
- adperf engine core: candidate 2, the two-ledger engine
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- Change detection for the weekly review
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- http.py
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- Holiday weeks in the next-window forecast (5 Dec 2026)
- Scraping policy
- staging.stg_upworthy_packages
- test_learners_rank_responsive_units_first
- math
- The ranked brief and following up on decisions (24 Nov 2026)
- ranges.py
- FakeBigQuery

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 61 edges
2. `get_source()` - 44 edges
3. `day()` - 42 edges
4. `Metric` - 41 edges
5. `Source` - 41 edges
6. `Finding` - 36 edges
7. `Snapshot` - 33 edges
8. `Shape` - 32 edges
9. `Capability` - 32 edges
10. `DelayForecast` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `tau()`  [INFERRED]
  docs/findings/2026-12-upworthy-creative.md → scripts/upworthy_creative.py
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Reconciliation notes (deviations from engine-core.md)` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `The contract` --references--> `Verdict`  [INFERRED]
  docs/design/interface.md → src/adperf/engine/_types.py
- `Method` --references--> `Commitment`  [INFERRED]
  docs/findings/2026-11-thin-segments.md → src/adperf/engine/_types.py

## Import Cycles
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 4-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 4-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 4-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_explain.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 5-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_explain.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`

## Communities (130 total, 52 thin omitted)

### Community 0 - "SourceError"
Cohesion: 0.05
Nodes (37): Capability, register(), Route, safe_part(), Source, SourceError, ConjuraMmm, CriteoAttribution (+29 more)

### Community 1 - "test_sources.py"
Cohesion: 0.15
Nodes (18): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load() (+10 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (25): uplift(), _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model (+17 more)

### Community 3 - "cli.py"
Cohesion: 0.05
Nodes (56): analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _day(), _decide() (+48 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (37): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+29 more)

### Community 5 - "duckdb"
Cohesion: 0.57
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 6 - "_changes.py"
Cohesion: 0.11
Nodes (25): Reconciliation notes, call_of(), Change, change_pct(), ChangeReport, changes(), headline(), moved() (+17 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "numpy"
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
Cohesion: 0.13
Nodes (18): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+10 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "_ledger.py"
Cohesion: 0.20
Nodes (11): Shape, What the record does not answer, Run time and storage, append_estimates(), _count(), decisions(), _parse_verdict(), record_decision() (+3 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 20 - "pandas"
Cohesion: 0.07
Nodes (41): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+33 more)

### Community 21 - "replay_conjura.py"
Cohesion: 0.22
Nodes (13): channel_checks(), _clicks_persist(), delay_points(), ingest(), load_cuts(), main(), naive_floor(), pick_series() (+5 more)

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.13
Nodes (29): Method, day(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores(), _one_cell() (+21 more)

### Community 24 - "test_changes.py"
Cohesion: 0.16
Nodes (22): ingest_seasonal_history(), conversions(), frame(), _ingest(), _log_reach_above_point(), _next_window_forecast_by_campaign(), _season_forecasts(), test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored() (+14 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 46 - "json"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.31
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - "get_source"
Cohesion: 0.17
Nodes (15): get_source(), test_ctr_baseline_on_warehouse(), test_lands_one_file_per_day_after_a_dry_run(), test_long_spans_split_into_runs_of_a_month(), test_refuses_a_query_whose_dry_run_is_over_the_cap(), test_reruns_query_only_days_not_landed_anywhere(), test_validates_dates(), test_meta_token_goes_in_header_not_url() (+7 more)

### Community 54 - "_ingest.py"
Cohesion: 0.17
Nodes (15): _cell_duplicates(), ingest_export(), ingest_rows(), _name_the_split(), UploadBlocked, UploadReport, append_upload(), upload_quality() (+7 more)

### Community 55 - "_ledger.py"
Cohesion: 0.12
Nodes (33): Reconciliation notes, The calibration defect (change-detection next-window ranges), _upload_ids(), ChangeDetection, DelayForecast, _from_row(), _additive_expectation(), _beta_binomial_interval() (+25 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.07
Nodes (27): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+19 more)

### Community 57 - "changes.py"
Cohesion: 0.19
Nodes (10): Reconciliation notes (deviations from engine-core.md and the brief), main(), answers(), call_of(), exports(), judge(), main(), matured_days() (+2 more)

### Community 58 - "synthetic.py"
Cohesion: 0.17
Nodes (13): Campaign, CellScale, _final(), ingest_day(), _seen(), _run(), test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(), test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count() (+5 more)

### Community 59 - "json"
Cohesion: 0.31
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_capability.py"
Cohesion: 0.10
Nodes (19): Analysis, CutProfile, DataProfile, has(), check(), min_events(), check(), min_segments() (+11 more)

### Community 61 - "ChangeDetection"
Cohesion: 0.12
Nodes (24): Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Next implementation step, Second round (12 Nov 2026), Third and fourth rounds (23 to 24 Nov 2026), Limits, profile() (+16 more)

### Community 62 - "test_local_sources.py"
Cohesion: 0.29
Nodes (5): test_ctr_baseline_on_fixture(), test_secret_comes_from_env_first(), test_teads_from_local_file(), test_teads_needs_a_file(), test_zip_members_cannot_escape_the_destination()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "brief_eval.py"
Cohesion: 0.29
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 65 - "_calibration.py"
Cohesion: 0.06
Nodes (44): Long real data and the calibration floor (25 Nov 2026), Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped, 30-day forecast (days with a conversion seen) (+36 more)

### Community 66 - "get_source"
Cohesion: 0.20
Nodes (15): _relations(), render(), run_build(), sql_files(), StepResult, table_exists(), _status(), test_build_skips_everything_on_empty_warehouse() (+7 more)

### Community 67 - "test_rules_src.py"
Cohesion: 0.24
Nodes (7): _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only()

### Community 68 - "load_parquet"
Cohesion: 0.10
Nodes (19): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number (+11 more)

### Community 69 - "test_brief.py"
Cohesion: 0.22
Nodes (8): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(), _with_next_week_forecasts_and_volume()

### Community 70 - "day_exports"
Cohesion: 0.31
Nodes (11): DatedRows, day_exports(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_engine_commands(), test_fetch_and_load_options() (+3 more)

### Community 72 - "_types.py"
Cohesion: 0.12
Nodes (35): Structure (Nov 2026), Synthesis decision, Follow-up, Method, Reconciliation notes, Brief, brief(), brief_lines() (+27 more)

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

### Community 78 - "replay_ga360.py"
Cohesion: 0.13
Nodes (22): Method, Reconciliation notes, add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows() (+14 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "_explain.py"
Cohesion: 0.22
Nodes (11): Decisions for the product owner, horizon_name(), _days(), explain(), fmt(), Explanation, get_estimate(), _money() (+3 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "README.md"
Cohesion: 0.15
Nodes (9): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Attribution, Column notes (+1 more)

### Community 85 - "duckdb"
Cohesion: 0.19
Nodes (13): main(), channels(), con(), countries(), delay(), overview(), rows(), con() (+5 more)

### Community 89 - "pandas"
Cohesion: 0.42
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 90 - "test_rules_scoring.py"
Cohesion: 0.31
Nodes (6): _cost_forecasts(), interval(), test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(), test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(), _upload_conversions_every_other_week(), _week_spend()

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "research.py"
Cohesion: 0.42
Nodes (6): con(), delay(), groups(), quit_curve(), rows(), _spearman()

### Community 93 - "install_fake_sklift"
Cohesion: 0.13
Nodes (12): Download routes, FakeBigQuery, QueryJobConfig, ScalarQueryParameter, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta() (+4 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.15
Nodes (12): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+4 more)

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

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.20
Nodes (9): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Reconciliation notes (deviations from engine-core.md), Results, by maturity (Criteo, day model), What each number is limited by (+1 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.17
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 108 - "http.py"
Cohesion: 0.05
Nodes (18): Settings, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+10 more)

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "Scraping policy"
Cohesion: 0.40
Nodes (4): Excluded sources, Japan, Rules, Scraping policy

### Community 129 - "math"
Cohesion: 0.23
Nodes (20): bh(), boot(), chi2_sf(), creative(), stat(), design(), effect_sd(), load() (+12 more)

### Community 132 - "The ranked brief and following up on decisions (24 Nov 2026)"
Cohesion: 0.20
Nodes (9): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, GA4, days 0 to 77, 38 judged recommendations, Method note (27 Nov 2026), Product decisions left open, Results, The ranked brief and following up on decisions (24 Nov 2026), What it means for the workflows (+1 more)

### Community 133 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 134 - "FakeBigQuery"
Cohesion: 0.17
Nodes (4): bq(), FakeBigQuery, QueryJobConfig, ScalarQueryParameter

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 692 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **52 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SourceError` connect `SourceError` to `test_rules_src.py`, `cli.py`, `ctr_baseline.py`, `get_source`, `test_local_sources.py`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SourceError` be split into smaller, more focused modules?**
  _Cohesion score 0.05195362816659511 - nodes in this community are weakly interconnected._
- **Why does `scores()` connect `ChangeDetection` to `_calibration.py`, `_types.py`, `Campaign totals: lead with the delay-corrected total (23 Nov 2026)`, `_ledger.py`, `_ledger.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1476923076923077 - nodes in this community are weakly interconnected._
- **Why does `Metric` connect `_ledger.py` to `brief_eval.py`, `_calibration.py`, `Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)`, `_changes.py`, `_types.py`, `_ledger.py`, `_explain.py`, `_capability.py`, `ChangeDetection`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._