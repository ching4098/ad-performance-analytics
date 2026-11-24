# Graph Report - ad-performance-analytics  (2026-11-24)

## Corpus Check
- 137 files · ~141,150 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 2007 nodes · 4732 edges · 143 communities (82 shown, 61 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 465 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `657ef4a2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- teads.py
- Finding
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
- Roadmap
- cost.py
- SkliftUplift
- adperf
- test_engine.py
- .__init__
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- _week_drift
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
- TokenBucket
- engine/__init__.py
- _ledger.py
- Research questions on the public data (10 Nov 2026)
- changes.py
- replay_criteo.py
- json
- _capability.py
- ChangeDetection
- test_meta_token_goes_in_header_not_url
- check
- brief_eval.py
- _calibration.py
- get_source
- hf_reczoo.py
- hf_hub.py
- .__init__
- ._send
- FollowUp
- _brief.py
- day_exports
- Settings
- SourceError
- Judging ads on cost: does the winner change, and is it stable?
- updates
- replay_ga4.py
- test_changes.py
- .__init__
- Calibration by metric type and cell size (24 Nov 2026)
- _window_correlation
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- README.md
- first_pass.py
- test_brief.py
- ga4.py
- hte.py
- numpy
- README.md
- test_calibration.py
- FakeBigQuery
- How people use adperf: jobs, rituals and the research they still need
- Shape
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- _cell
- OpenBandit
- Change detection for the weekly review
- test_segment_ranking.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- First pass on the public datasets (10 Nov 2026)
- http.py
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- _paired
- pandas
- argparse
- The ranked brief and following up on decisions (24 Nov 2026)
- ranges.py
- fakes.py
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- Architecture
- add_ranking_and_totals
- duckdb

## God Nodes (most connected - your core abstractions)
1. `day()` - 39 edges
2. `Metric` - 39 edges
3. `SourceError` - 39 edges
4. `Source` - 36 edges
5. `Finding` - 34 edges
6. `Shape` - 32 edges
7. `DelayForecast` - 32 edges
8. `Snapshot` - 31 edges
9. `Breakdown` - 30 edges
10. `CampaignTotal` - 29 edges

## Surprising Connections (you probably didn't know these)
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Reconciliation notes (deviations from engine-core.md)` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Problem` --references--> `load_parquet()`  [INFERRED]
  docs/design/engine-core.md → src/adperf/warehouse.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Reconciliation notes` --references--> `ScorecardRow`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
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
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/_run.py -> src/adperf/engine/__init__.py`
- 3-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_explain.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (143 total, 61 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.17
Nodes (10): Capability, register(), Route, Source, CriteoUplift, HfReczoo, KuaiRec, LambdaMemorability (+2 more)

### Community 1 - "test_sources.py"
Cohesion: 0.11
Nodes (19): FakeBigQuery, ScalarQueryParameter, install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_uplift_fetch_and_load() (+11 more)

### Community 2 - "numpy"
Cohesion: 0.09
Nodes (22): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), load_uplift_frame(), Model, NumpyLogit, NumpyRidge (+14 more)

### Community 3 - "cli.py"
Cohesion: 0.05
Nodes (43): analyze_ctr(), analyze_uplift(), brief_cmd(), build(), capabilities_cmd(), changes_cmd(), _day(), _decide() (+35 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (30): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+22 more)

### Community 5 - "teads.py"
Cohesion: 0.38
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 6 - "Finding"
Cohesion: 0.13
Nodes (10): call_of(), Change, change_pct(), ChangeReport, changes(), headline(), moved(), path() (+2 more)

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
Cohesion: 0.10
Nodes (22): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+14 more)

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

### Community 19 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 20 - "cost.py"
Cohesion: 0.12
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (18): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+10 more)

### Community 23 - "test_engine.py"
Cohesion: 0.17
Nodes (23): Method, RunReport, day(), _answers(), _by_horizon(), _forget_remembered_scores(), _run_days(), _segment_answers() (+15 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "_week_drift"
Cohesion: 0.09
Nodes (19): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+11 more)

### Community 46 - "json"
Cohesion: 0.11
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.22
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 54 - "engine/__init__.py"
Cohesion: 0.09
Nodes (24): Capability, detect(), _cell_duplicates(), ingest_export(), ingest_rows(), _name_the_split(), UploadBlocked, UploadReport (+16 more)

### Community 55 - "_ledger.py"
Cohesion: 0.09
Nodes (26): DataProfile, Scope, _upload_ids(), summarise(), _call(), _shrunk(), _z(), DelayForecast (+18 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.14
Nodes (12): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+4 more)

### Community 57 - "changes.py"
Cohesion: 0.16
Nodes (8): answers(), call_of(), exports(), judge(), main(), matured_days(), _script(), z_of()

### Community 58 - "replay_criteo.py"
Cohesion: 0.16
Nodes (7): day_totals(), fresh_warehouse(), scorecard_by_size(), scorecard_rows(), write_result(), daily_exports(), main()

### Community 59 - "json"
Cohesion: 0.17
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_capability.py"
Cohesion: 0.09
Nodes (17): CutProfile, has(), check(), min_events(), check(), min_segments(), check(), _missing_cut() (+9 more)

### Community 61 - "ChangeDetection"
Cohesion: 0.10
Nodes (17): Honest ranges (24 Nov 2026), Implementation reconciliation, Next implementation step, Third and fourth rounds (23 to 24 Nov 2026), profile(), _by_day(), _known_by_day(), _pooled_share_by_age() (+9 more)

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "brief_eval.py"
Cohesion: 0.14
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 65 - "_calibration.py"
Cohesion: 0.07
Nodes (21): Second round (12 Nov 2026), Reconciliation notes, Reconciliation notes, calibrate(), Calibration, correct(), _h(), _inv() (+13 more)

### Community 66 - "get_source"
Cohesion: 0.17
Nodes (15): _relations(), render(), run_build(), sql_files(), StepResult, get_source(), test_ctr_baseline_on_warehouse(), _status() (+7 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.19
Nodes (5): csv_to_parquet(), extract_members(), gunzip(), _lit(), TeadsWatchtime

### Community 68 - "hf_hub.py"
Cohesion: 0.19
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 71 - "FollowUp"
Cohesion: 0.13
Nodes (3): FollowUp, _rate(), _sd()

### Community 72 - "_brief.py"
Cohesion: 0.09
Nodes (23): Structure (Nov 2026), Method, Decisions for the product owner, Brief, brief(), brief_lines(), _decided_picks(), _effect_words() (+15 more)

### Community 73 - "day_exports"
Cohesion: 0.15
Nodes (13): DatedRows, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 75 - "SourceError"
Cohesion: 0.15
Nodes (4): SourceError, _credentials(), _days(), Ga4Sample

### Community 76 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "replay_ga4.py"
Cohesion: 0.18
Nodes (5): daily_exports(), diagnostics(), load_events(), main(), zero_so_far()

### Community 79 - "test_changes.py"
Cohesion: 0.15
Nodes (13): _by_campaign(), _ingest(), _next_windows(), _reach(), test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(), test_a_large_steady_campaign_is_not_given_small_campaigns_swings(), test_a_move_before_two_matured_windows_widens_next_window_ranges(), test_a_one_day_spike_in_one_campaign_does_not_widen_every_range() (+5 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.13
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "_window_correlation"
Cohesion: 0.19
Nodes (7): _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _matured(), _pooled_share(), _window_correlation()

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "README.md"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 85 - "first_pass.py"
Cohesion: 0.47
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 86 - "test_brief.py"
Cohesion: 0.20
Nodes (8): _campaign(), _ingest(), _reshaped(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest()

### Community 87 - "ga4.py"
Cohesion: 0.40
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 89 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 90 - "numpy"
Cohesion: 0.22
Nodes (9): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _synthetic_uplift() (+1 more)

### Community 91 - "README.md"
Cohesion: 0.13
Nodes (10): Attribution, Data sources, Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap, Excluded sources (+2 more)

### Community 92 - "test_calibration.py"
Cohesion: 0.21
Nodes (8): ingest_day(), _run(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(), test_totals_made_on_a_short_history_are_calibrated_apart(), _tiny_export(), test_a_day_with_nothing_seen_yet_is_forecast_from_its_clicks(), test_cost_per_conversion_needs_spend_and_a_conversion_seen()

### Community 93 - "FakeBigQuery"
Cohesion: 0.18
Nodes (7): Download routes, QueryJobConfig, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_sklift_fetch_and_load()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 98 - "Shape"
Cohesion: 0.08
Nodes (21): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Shape, Synthesis decision, Tradeoffs accepted, Usage (caller's view) (+13 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (12): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+4 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "_cell"
Cohesion: 0.20
Nodes (7): _cell(), _one_cell(), _solo(), test_a_cell_uploaded_three_times_reads_back_as_it_was_on_each_date(), test_a_device_file_and_a_total_file_are_never_summed(), test_rows_colliding_on_a_cell_are_refused_with_the_fix(), test_same_upload_twice_writes_once()

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.20
Nodes (9): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Reconciliation notes (deviations from engine-core.md), Results, by maturity (Criteo, day model), What each number is limited by (+1 more)

### Community 105 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (12): _ctr_forecasts(), _ranked(), _rate_upload(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions(), test_cost_ranking_compares_segments_within_one_campaign() (+4 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.15
Nodes (13): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+5 more)

### Community 108 - "http.py"
Cohesion: 0.18
Nodes (4): Rules, HttpError, RobotsDisallowed, StopCrawling

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

### Community 129 - "_paired"
Cohesion: 0.19
Nodes (5): _additive_expectation(), _dispersion(), _paired(), _prior_strength(), _relative_drift()

### Community 130 - "pandas"
Cohesion: 0.36
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 132 - "The ranked brief and following up on decisions (24 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Product decisions left open, Results, The ranked brief and following up on decisions (24 Nov 2026) (+2 more)

### Community 133 - "ranges.py"
Cohesion: 0.31
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 134 - "fakes.py"
Cohesion: 0.25
Nodes (7): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), test_criteo_fetch_and_load(), handler(), test_criteo_zip_override(), handler()

### Community 135 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.20
Nodes (9): Answer, Criteo, GA4, Limits, Product decisions left open, Reconciliation notes, Results: forecasts per horizon, Results: run time (+1 more)

### Community 136 - "Architecture"
Cohesion: 0.29
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 137 - "add_ranking_and_totals"
Cohesion: 0.33
Nodes (3): Pass rule, fixed before the runs, add_ranking_and_totals(), segment_ranking()

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 907 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **61 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `scores()` connect `ChangeDetection` to `_calibration.py`, `Shape`, `The ranked brief and following up on decisions (24 Nov 2026)`, `Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)`, `_brief.py`, `Delay forecast: zero-so-far days and the horizon (12 Nov 2026)`, `Campaign totals: lead with the delay-corrected total (23 Nov 2026)`, `engine/__init__.py`, `_ledger.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10887096774193548 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `base.py`, `get_source`, `hf_reczoo.py`, `cli.py`, `.__init__`, `hf_hub.py`, `OpenBandit`, `test_http.py`, `ctr_baseline.py`, `SkliftUplift`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.08888888888888889 - nodes in this community are weakly interconnected._
- **Why does `Source` connect `base.py` to `get_source`, `cli.py`, `hf_hub.py`, `.__init__`, `._send`, `hf_reczoo.py`, `Architecture`, `OpenBandit`, `Settings`, `SourceError`, `SkliftUplift`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05025712949976625 - nodes in this community are weakly interconnected._