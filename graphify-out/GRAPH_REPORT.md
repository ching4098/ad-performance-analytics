# Graph Report - ad-performance-analytics  (2026-11-24)

## Corpus Check
- 135 files · ~135,656 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1950 nodes · 4643 edges · 129 communities (75 shown, 54 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 508 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `92cfa878`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- duckdb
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
- TokenBucket
- engine/__init__.py
- _ledger.py
- Research questions on the public data (10 Nov 2026)
- argparse
- warehouse.py
- json
- _changes.py
- ChangeDetection
- pytest
- check
- brief_eval.py
- _calibration.py
- get_source
- hf_reczoo.py
- hf_hub.py
- ._send
- secrets.py
- _brief.py
- day_exports
- Settings
- SourceError
- Judging ads on cost: does the winner change, and is it stable?
- updates
- _explain.py
- test_changes.py
- .__init__
- Calibration by metric type and cell size (24 Nov 2026)
- _pooled_share_by_age
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- README.md
- first_pass.py
- test_brief.py
- ga4.py
- _types.py
- numpy
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- test_calibration.py
- FakeBigQuery
- How people use adperf: jobs, rituals and the research they still need
- adperf engine core: candidate 2, the two-ledger engine
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Public data to fill adperf's gaps (2026-11-24)
- _cell
- OpenBandit
- Change detection for the weekly review
- test_segment_ranking.py
- _decide
- build
- query
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)

## God Nodes (most connected - your core abstractions)
1. `Metric` - 42 edges
2. `SourceError` - 39 edges
3. `day()` - 37 edges
4. `Finding` - 36 edges
5. `Source` - 36 edges
6. `ChangeDetection` - 34 edges
7. `DelayForecast` - 33 edges
8. `Snapshot` - 33 edges
9. `Shape` - 32 edges
10. `Breakdown` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Decisions for the product owner` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Reconciliation notes (deviations from engine-core.md)` --references--> `ChangeDetection`  [INFERRED]
  docs/findings/2026-11-change-detection.md → src/adperf/engine/_changes.py
- `Next` --references--> `_pooled_share_by_age()`  [INFERRED]
  docs/roadmap.md → src/adperf/engine/_delay.py
- `What the record does not answer` --references--> `decisions()`  [INFERRED]
  docs/design/workflows.md → src/adperf/engine/_ledger.py
- `Follow-up` --references--> `scores()`  [INFERRED]
  docs/findings/2026-11-brief-and-follow-up.md → src/adperf/engine/_ledger.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_brief.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_change_report.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_explain.py -> src/adperf/engine/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_ingest.py -> src/adperf/engine/__init__.py`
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

## Communities (129 total, 54 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.17
Nodes (11): Capability, register(), Route, Source, CriteoUplift, HfReczoo, KuaiRec, LambdaMemorability (+3 more)

### Community 1 - "test_sources.py"
Cohesion: 0.10
Nodes (26): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler() (+18 more)

### Community 2 - "numpy"
Cohesion: 0.10
Nodes (18): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), load_uplift_frame(), Model, NumpyLogit, NumpyRidge (+10 more)

### Community 3 - "cli.py"
Cohesion: 0.12
Nodes (20): analyze_ctr(), analyze_uplift(), brief_cmd(), capabilities_cmd(), changes_cmd(), _day(), explain_cmd(), fetch() (+12 more)

### Community 4 - "mapping.py"
Cohesion: 0.09
Nodes (26): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+18 more)

### Community 5 - "duckdb"
Cohesion: 0.15
Nodes (7): main(), con(), curve(), drivers(), model(), overview(), rows()

### Community 6 - "Finding"
Cohesion: 0.11
Nodes (14): Analysis, call_of(), Change, change_pct(), ChangeReport, changes(), headline(), moved() (+6 more)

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
Cohesion: 0.14
Nodes (15): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+7 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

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
Cohesion: 0.07
Nodes (38): Method, campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load() (+30 more)

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (18): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+10 more)

### Community 23 - "test_engine.py"
Cohesion: 0.19
Nodes (22): Method, day(), _answers(), _by_horizon(), _forget_remembered_scores(), _run_days(), _segment_answers(), test_a_backdated_upload_does_not_rewrite_the_answer_that_stood() (+14 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 46 - "json"
Cohesion: 0.11
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.20
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - "TokenBucket"
Cohesion: 0.19
Nodes (4): HostRateLimiter, TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 54 - "engine/__init__.py"
Cohesion: 0.08
Nodes (32): Implementation reconciliation, Structure (Nov 2026), Reconciliation notes, Capability, detect(), _cell_duplicates(), ingest_export(), ingest_rows() (+24 more)

### Community 55 - "_ledger.py"
Cohesion: 0.08
Nodes (23): Shape, _upload_ids(), _call(), _z(), append_estimates(), _count(), current_estimates(), decisions() (+15 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.07
Nodes (25): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+17 more)

### Community 57 - "argparse"
Cohesion: 0.05
Nodes (24): main(), answers(), call_of(), exports(), judge(), main(), matured_days(), _script() (+16 more)

### Community 58 - "warehouse.py"
Cohesion: 0.17
Nodes (15): init(), get_settings(), connect(), _count(), file_checksum(), init_warehouse(), is_loaded(), _literal() (+7 more)

### Community 59 - "json"
Cohesion: 0.17
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_changes.py"
Cohesion: 0.09
Nodes (24): DataProfile, has(), check(), min_events(), check(), min_segments(), check(), _missing_cut() (+16 more)

### Community 61 - "ChangeDetection"
Cohesion: 0.11
Nodes (15): Next implementation step, Synthesis decision, CutProfile, profile(), _by_day(), ChangeDetection, append_upload(), _cut_cte() (+7 more)

### Community 62 - "pytest"
Cohesion: 0.11
Nodes (14): _rows(), avazu_zip(), uplift_csv(), test_ctr_baseline_on_fixture(), test_ctr_baseline_on_warehouse(), test_numpy_logit_recovers_coefficients(), test_qini_coefficient_hand_computed(), test_qini_curve_hand_computed() (+6 more)

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "brief_eval.py"
Cohesion: 0.14
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 65 - "_calibration.py"
Cohesion: 0.05
Nodes (35): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+27 more)

### Community 66 - "get_source"
Cohesion: 0.18
Nodes (14): _relations(), render(), run_build(), sql_files(), StepResult, get_source(), _status(), test_build_skips_everything_on_empty_warehouse() (+6 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.17
Nodes (5): CriteoAttribution, csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.19
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 70 - "._send"
Cohesion: 0.11
Nodes (8): Excluded sources, Japan, Rules, Scraping policy, HttpError, PoliteClient, RobotsDisallowed, StopCrawling

### Community 71 - "secrets.py"
Cohesion: 0.24
Nodes (11): secret_set(), secret_status(), _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring() (+3 more)

### Community 72 - "_brief.py"
Cohesion: 0.06
Nodes (30): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Product decisions left open, Reconciliation notes (+22 more)

### Community 73 - "day_exports"
Cohesion: 0.16
Nodes (12): day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_engine_commands() (+4 more)

### Community 74 - "Settings"
Cohesion: 0.15
Nodes (7): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Settings

### Community 75 - "SourceError"
Cohesion: 0.17
Nodes (4): SourceError, _credentials(), _days(), Ga4Sample

### Community 76 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.18
Nodes (10): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Not done, Results, The market already prices segments in, partly (Q4) (+2 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "_explain.py"
Cohesion: 0.20
Nodes (5): Decisions for the product owner, horizon_name(), _days(), explain(), Explanation

### Community 79 - "test_changes.py"
Cohesion: 0.18
Nodes (9): _by_campaign(), _ingest(), test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(), test_a_shift_is_called_real_and_traced_to_its_segment_and_steady_ones_are_not(), test_a_young_week_is_read_once_late_conversions_arrive_not_as_a_drop(), test_changes_cli_golden(), test_without_a_learned_delay_a_young_window_is_too_early(), test_nothing_outside_the_engine_imports_its_private_modules() (+1 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.13
Nodes (14): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+6 more)

### Community 82 - "_pooled_share_by_age"
Cohesion: 0.08
Nodes (13): Second round (12 Nov 2026), Third and fourth rounds (23 to 24 Nov 2026), _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _matured(), _pooled_share() (+5 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "README.md"
Cohesion: 0.14
Nodes (9): Attribution, Data sources, Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026) (+1 more)

### Community 85 - "first_pass.py"
Cohesion: 0.40
Nodes (6): con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 86 - "test_brief.py"
Cohesion: 0.22
Nodes (8): _campaign(), _ingest(), _reshaped(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest()

### Community 87 - "ga4.py"
Cohesion: 0.40
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 89 - "_types.py"
Cohesion: 0.29
Nodes (4): dimension(), Dimension, DimensionKind, _escape()

### Community 90 - "numpy"
Cohesion: 0.11
Nodes (15): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _chi2_median() (+7 more)

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "test_calibration.py"
Cohesion: 0.26
Nodes (6): ingest_day(), _run(), test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(), test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(), test_totals_made_on_a_short_history_are_calibrated_apart(), _tiny_export()

### Community 93 - "FakeBigQuery"
Cohesion: 0.13
Nodes (9): Download routes, FakeBigQuery, QueryJobConfig, ScalarQueryParameter, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5() (+1 more)

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 98 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.29
Nodes (6): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (12): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+4 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.14
Nodes (12): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Reconciliation notes (+4 more)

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
Cohesion: 0.50
Nodes (7): _ranked(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions(), test_cost_ranking_compares_segments_within_one_campaign(), test_explain_text_of_a_default_ranking_answer(), test_without_impressions_segments_are_ranked_by_conversion_rate(), _upload()

### Community 106 - "_decide"
Cohesion: 0.40
Nodes (3): _decide(), recommend_approve(), recommend_reject()

### Community 109 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Explaining the numbers, Full replays with the analysis in the engine, Limits, Method, Product decisions left open, Re-aggregated per-forecast rows (offline) (+3 more)

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 878 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `describe()` connect `secrets.py` to `Personal ad analytics runs on donated data`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `Metric` (e.g. with `Second round (12 Nov 2026)` and `Shape`) actually correct?**
  _`Metric` has 23 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10121457489878542 - nodes in this community are weakly interconnected._
- **Why does `Reference architecture for one developer and a laptop` connect `Personal ad analytics runs on donated data` to `secrets.py`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.09615384615384616 - nodes in this community are weakly interconnected._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12311265969802555 - nodes in this community are weakly interconnected._