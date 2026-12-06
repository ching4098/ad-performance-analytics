# Graph Report - brief-tiebreak  (2026-12-07)

## Corpus Check
- 205 files · ~219,990 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .csv 6, (none) 3, .example 1)

## Summary
- 2835 nodes · 8574 edges · 152 communities (118 shown, 34 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1215 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `50a91e65`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pathlib
- test_sources.py
- uplift_qini.py
- datetime
- mapping.py
- test_cli_client.py
- engine/__init__.py
- Build on authorized and first-party ad data
- numpy
- columns
- columns
- columns
- columns
- columns
- _run.py
- Personal ad analytics runs on donated data
- Which ads are better for whom, when and where (11 Nov 2026)
- SourceError
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- test_segment_ranking.py
- cost.py
- Jobs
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
- test_screens.py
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
- _say.py
- commit
- segment_defaults.py
- _changes.py
- hte.py
- changes.py
- Client
- json
- _segments.py
- load_parquet
- test_upload_preview.py
- check
- Done
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- _views.py
- Settings
- Five years of real brand data: the Conjura replay (25 Nov 2026)
- test_brief.py
- synthetic.py
- raw.conjura_mmm
- render.py
- adperf app prototype
- install_fake_sklift
- staging.stg_ga360_sessions
- The GA360 year, rerun on the current engine (6 Dec 2026)
- updates
- adperf/__init__.py
- _prepared
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Calibration by metric type and cell size (24 Nov 2026)
- pytest
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- get_source
- Metric
- Handler
- Snapshot
- ctr_baseline.py
- _files.py
- brief_eval.py
- Roadmap
- duckdb
- test_contract.py
- How people use adperf: jobs, rituals and the research they still need
- Research questions on the public data (10 Nov 2026)
- _brief.py
- Estimate
- test_service.py
- adperf interface: CLI and desktop app
- run_build
- Public data to fill adperf's gaps (2026-11-24)
- Results
- Judging ads on cost: does the winner change, and is it stable?
- Change detection for the weekly review
- state.py
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- connect_ledger
- _ledger.py
- .run
- ranking_holdout.py
- ga360_sample.py
- PoliteClient
- cli.py
- Holiday weeks in the next-window forecast (5 Dec 2026)
- app.py
- routes.py
- Does the window's ranking interval carry the noise factor? (6 Dec 2026)
- staging.stg_upworthy_packages
- .__init__
- Final numbers: say so, and answer (6 Dec 2026)
- test_calibration.py
- test_rules_src.py
- test_ledger_split.py
- SkliftUplift
- Service
- Calibration after the whole-number snap (6 Dec 2026)
- Results beside the earlier replays
- OpenBandit
- math
- The JSON contract
- App screen routes: home, campaign, segments
- _result_command
- README.md
- FakeBigQuery
- test_unmet.py
- conftest.py
- Envelope
- test_rules_engine_core.py
- secrets.py
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- HfHubSource
- schema.py
- adperf engine core: candidate 2, the two-ledger engine
- research.py
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- pandas
- engine_ledger
- Pick
- ranges.py
- Calibration's floor on later windows (25 Nov 2026)
- _utf8_output

## God Nodes (most connected - your core abstractions)
1. `day()` - 95 edges
2. `Envelope` - 88 edges
3. `Wire` - 71 edges
4. `SourceError` - 69 edges
5. `Service` - 58 edges
6. `Estimate` - 54 edges
7. `ingest_day()` - 51 edges
8. `connect_ledger()` - 50 edges
9. `Say` - 48 edges
10. `Metric` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `fit_additive()`  [INFERRED]
  docs/findings/2026-11-cost.md → scripts/hte.py
- `Pass rule, fixed before the runs` --references--> `segment_ranking()`  [INFERRED]
  docs/findings/2026-11-ranges.md → scripts/replay_common.py
- `What it means for the workflows` --references--> `scorecard_by_size()`  [INFERRED]
  docs/findings/2026-11-calibration.md → scripts/replay_common.py
- `Who writes sentences` --references--> `Say`  [INFERRED]
  docs/design/contract.md → src/adperf/contract/types.py
- `Synthesis decision` --references--> `Settled`  [INFERRED]
  docs/design/interface.md → src/adperf/contract/types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 2-file cycle: `src/adperf/engine/__init__.py -> src/adperf/engine/_answers.py -> src/adperf/engine/__init__.py`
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

## Communities (152 total, 34 thin omitted)

### Community 0 - "pathlib"
Cohesion: 0.27
Nodes (14): all_sources(), Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, Ga4Sample (+6 more)

### Community 1 - "test_sources.py"
Cohesion: 0.16
Nodes (18): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load() (+10 more)

### Community 2 - "uplift_qini.py"
Cohesion: 0.11
Nodes (26): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), _l2_penalty_sparing_intercept(), load_uplift_frame(), Model, NumpyLogit (+18 more)

### Community 3 - "datetime"
Cohesion: 0.17
Nodes (10): choose(), brief_cmd(), capabilities_cmd(), changes_cmd(), _day(), _emit(), explain_cmd(), run_cmd() (+2 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (37): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+29 more)

### Community 5 - "test_cli_client.py"
Cohesion: 0.17
Nodes (29): _cli(), _fresh_ledger(), _grown(), history(), hold_ledger(), held(), later_minor(), request() (+21 more)

### Community 6 - "engine/__init__.py"
Cohesion: 0.12
Nodes (44): The answer cache (6 Dec 2026), Layout, Reconciliation notes (deviations from engine-core.md), Answer, _analyses(), _analysis_names(), answer(), answer_brief() (+36 more)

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

### Community 14 - "_run.py"
Cohesion: 0.13
Nodes (26): Final numbers (6 Dec 2026), Holiday weeks in the next-window forecast (5 Dec 2026), Honest ranges (24 Nov 2026), Implementation reconciliation, Long real data and the calibration floor (25 Nov 2026), Shape, Structure (Nov 2026), Analysis (+18 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Method note (27 Nov 2026), Open Bandit: the causal result, Results by dataset (+5 more)

### Community 17 - "SourceError"
Cohesion: 0.16
Nodes (5): SourceError, ConjuraMmm, packages_to_parquet(), _truthy(), Upworthy

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "test_segment_ranking.py"
Cohesion: 0.21
Nodes (17): Cell, _ctr_forecasts(), _exact_click_rate_upload(), _ranked(), test_a_click_rate_forecast_is_scored_once_its_week_is_over(), test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(), test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(), test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions() (+9 more)

### Community 20 - "cost.py"
Cohesion: 0.17
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "Jobs"
Cohesion: 0.12
Nodes (4): JobRecord, Jobs, failed(), job_say()

### Community 22 - "adperf"
Cohesion: 0.11
Nodes (19): adperf, Code knowledge graph (graphify), Commands, Data routes, Development, How the engine answers, Keep it current, Layout (+11 more)

### Community 23 - "test_engine.py"
Cohesion: 0.12
Nodes (28): Method, RunReport, explain_data(), _answers(), _by_horizon(), _c1_rows_as_campaign_solo(), _cell(), _forget_remembered_scores() (+20 more)

### Community 24 - "test_changes.py"
Cohesion: 0.12
Nodes (31): explain_text(), CellScale, ingest_seasonal_history(), conversions(), frame(), _by_campaign(), _ingest(), _log_reach_above_point() (+23 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Honest ranges for segment click rate and change detection (24 Nov 2026)"
Cohesion: 0.14
Nodes (13): Answer, Change detection (Criteo, 7,308 scored forecasts), Error, Fixes compared, GA4, Honest ranges for segment click rate and change detection (24 Nov 2026), Limits, Method (+5 more)

### Community 38 - "test_screens.py"
Cohesion: 0.19
Nodes (21): Campaign, read(), run_of(), start(), test_a_cached_screen_does_not_wait_on_a_running_write(), test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(), test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(), test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing() (+13 more)

### Community 46 - "day"
Cohesion: 0.11
Nodes (34): day(), ingest_day(), computes(), filled(), _fresh_run(), _repeat(), test_a_decision_changes_the_brief(), test_a_decision_shows_in_the_next_answer_without_recomputing_the_run() (+26 more)

### Community 52 - "_say.py"
Cohesion: 0.12
Nodes (37): Calibration, Honesty, MatchedField, NextStep, NoRecord, Say, _again(), brief_notes() (+29 more)

### Community 53 - "commit"
Cohesion: 0.40
Nodes (4): commit(), work(), _committed(), work()

### Community 54 - "segment_defaults.py"
Cohesion: 0.17
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 55 - "_changes.py"
Cohesion: 0.13
Nodes (27): Reconciliation notes, The calibration defect (change-detection next-window ranges), DataProfile, Scope, _upload_ids(), _call(), ChangeDetection, LastYear (+19 more)

### Community 56 - "hte.py"
Cohesion: 0.26
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 57 - "changes.py"
Cohesion: 0.14
Nodes (13): Reconciliation notes (deviations from engine-core.md and the brief), main(), answers(), call_of(), exports(), judge(), main(), matured_days() (+5 more)

### Community 58 - "Client"
Cohesion: 0.14
Nodes (29): Client, _finish_one_recompute(), served(), test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(), test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(), test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(), test_a_finished_commit_carries_the_envelope_built_from_the_real_report(), test_a_finished_decision_carries_the_recommendation_as_recorded() (+21 more)

### Community 59 - "json"
Cohesion: 0.31
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "_segments.py"
Cohesion: 0.13
Nodes (31): Ranking noise (6 Dec 2026), CutProfile, has(), check(), min_events(), check(), min_segments(), check() (+23 more)

### Community 61 - "load_parquet"
Cohesion: 0.17
Nodes (12): _count(), file_checksum(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified(), table_exists() (+4 more)

### Community 62 - "test_upload_preview.py"
Cohesion: 0.20
Nodes (8): _snapshot(), test_a_terminal_user_is_asked_once(), test_blocked_exits_1_under_either_flag(), test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(), test_json_preview_validates_writes_nothing_and_yes_commits(), test_preview_writes_nothing(), test_yes_commits_and_a_repeat_is_skipped(), _upload_rows()

### Community 63 - "check"
Cohesion: 0.07
Nodes (27): name, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress, group (+19 more)

### Community 64 - "Done"
Cohesion: 0.16
Nodes (16): Done, _Older, drop(), log_older(), test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(), hold(), write(), test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping() (+8 more)

### Community 65 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 66 - "_views.py"
Cohesion: 0.09
Nodes (71): No nulls, Package, Versions, The contract, AnalysisRef, CampaignPayload, CampaignRow, CapabilityRow (+63 more)

### Community 67 - "Settings"
Cohesion: 0.13
Nodes (11): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Two DuckDB files, The ledger is its own file (6 Dec 2026) (+3 more)

### Community 68 - "Five years of real brand data: the Conjura replay (25 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Change detection, Five years of real brand data: the Conjura replay (25 Nov 2026), Forecasts and calibration (20-series replay), Method, Results beside the earlier replays, What it means for the product, What limits each number

### Community 69 - "test_brief.py"
Cohesion: 0.25
Nodes (9): _campaign(), _ingest(), test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(), test_brief_cli_golden(), test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(), test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(), test_rejected_advice_is_not_shown_again(), test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest() (+1 more)

### Community 70 - "synthetic.py"
Cohesion: 0.25
Nodes (13): DatedRows, day_exports(), _final(), _seen(), slow_campaign_export(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+5 more)

### Community 72 - "render.py"
Cohesion: 0.17
Nodes (20): _analysis(), _brief(), _capabilities(), _changes(), _explain(), _headline_line(), _job(), _run() (+12 more)

### Community 73 - "adperf app prototype"
Cohesion: 0.50
Nodes (3): adperf app prototype, What it predates, What to try

### Community 74 - "install_fake_sklift"
Cohesion: 0.13
Nodes (12): Download routes, FakeBigQuery, QueryJobConfig, ScalarQueryParameter, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta() (+4 more)

### Community 76 - "The GA360 year, rerun on the current engine (6 Dec 2026)"
Cohesion: 0.12
Nodes (16): 30-day, by age band, 7-day, by age, Answer, By month (delay forecasts, corrected coverage), Campaign totals, Change detection, Days with nothing seen, Delay forecasts, old and new (+8 more)

### Community 77 - "updates"
Cohesion: 0.15
Nodes (12): patterns, actions, python-minor-and-patch, update-types, interval, updates, directory, groups (+4 more)

### Community 78 - "adperf/__init__.py"
Cohesion: 0.13
Nodes (29): add_ranking_and_totals(), day_totals(), fresh_warehouse(), replay_days(), scorecard_by_size(), scorecard_rows(), segment_ranking(), write_result() (+21 more)

### Community 79 - "_prepared"
Cohesion: 0.17
Nodes (6): _refuse_stopping(), Body, CommitRequest, DecisionRequest, _prepared(), PreviewRequest

### Community 80 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 81 - "Calibration by metric type and cell size (24 Nov 2026)"
Cohesion: 0.12
Nodes (15): Answer, Calibration by metric type and cell size (24 Nov 2026), Count of failed checks, all designs, Criteo, campaign totals (6,741 conversions, 6,482 cost per conversion judged), Criteo, delay day forecasts (74,654 judged), Criteo, segment click-rate forecasts (11,949 judged), Criteria, fixed before the runs, Decisions for the product owner (+7 more)

### Community 82 - "pytest"
Cohesion: 0.11
Nodes (22): TokenBucket, test_a_writer_still_rejects_a_field_the_contract_does_not_define(), _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all() (+14 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "get_source"
Cohesion: 0.12
Nodes (23): get_source(), test_ctr_baseline_on_warehouse(), test_uplift_mart(), _handler(), test_fetch_refuses_a_file_that_does_not_match_figshare(), test_fetch_verifies_lands_parquet_and_stages(), test_version_must_be_a_number(), test_lands_one_file_per_day_after_a_dry_run() (+15 more)

### Community 85 - "Metric"
Cohesion: 0.09
Nodes (30): Count ranges read as whole counts (6 Dec 2026), Second round (12 Nov 2026), The three engine fixes together (6 Dec 2026), Reconciliation notes, Reconciliation notes, Answer, Change detection under whole numbers (6 Dec 2026, engine-fixes head), Count ranges read as whole counts (6 Dec 2026) (+22 more)

### Community 86 - "Handler"
Cohesion: 0.15
Nodes (6): exists(), resolve(), Route, split(), refusal(), Handler

### Community 87 - "Snapshot"
Cohesion: 0.12
Nodes (22): Next implementation step, Synthesis decision, Reconciliation notes, profile(), _by_day(), _chi2_median(), _date(), _day_dispersion() (+14 more)

### Community 88 - "ctr_baseline.py"
Cohesion: 0.29
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 89 - "_files.py"
Cohesion: 0.23
Nodes (8): safe_part(), csv_to_parquet(), extract_members(), gunzip(), _lit(), md5_of(), hf_headers(), HfReczoo

### Community 90 - "brief_eval.py"
Cohesion: 0.32
Nodes (12): cap_curve(), collect(), confidence_calibration(), evaluate(), follow_up(), main(), order(), _rate() (+4 more)

### Community 91 - "Roadmap"
Cohesion: 0.22
Nodes (8): Done, Dropped, Next, Out of scope, Parked product ideas, Roadmap, The research rule, What the project is now

### Community 92 - "duckdb"
Cohesion: 0.13
Nodes (20): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+12 more)

### Community 93 - "test_contract.py"
Cohesion: 0.27
Nodes (8): Range, _envelope(), _estimated(), _null_paths(), test_a_missing_or_stray_key_is_rejected(), test_a_nan_range_is_rejected(), test_an_envelope_survives_a_round_trip_through_json(), test_schema_has_no_null_anywhere()

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 95 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.07
Nodes (27): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and targeting adds little on real data (+19 more)

### Community 96 - "_brief.py"
Cohesion: 0.13
Nodes (23): Answer, Criteo, days 0 to 23, 4,719 judged recommendations, Follow-up, GA4, days 0 to 77, 38 judged recommendations, Limits, Method, Method note (27 Nov 2026), Product decisions left open (+15 more)

### Community 97 - "Estimate"
Cohesion: 0.15
Nodes (17): Clear, FollowUp, SegmentsPayload, Unclear, _to_row(), entity_key(), lead_of(), recommend() (+9 more)

### Community 98 - "test_service.py"
Cohesion: 0.14
Nodes (23): _adperf(), cli_state(), _dead_pid(), foreign_port(), _icacls_names(), _record(), _serve(), _service_env() (+15 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.15
Nodes (13): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+5 more)

### Community 100 - "run_build"
Cohesion: 0.23
Nodes (12): _relations(), render(), run_build(), sql_files(), StepResult, _status(), test_build_skips_everything_on_empty_warehouse(), test_ctr_events_mart() (+4 more)

### Community 101 - "Public data to fill adperf's gaps (2026-11-24)"
Cohesion: 0.29
Nodes (6): Assessment for the engine (orchestrator, 24 Nov 2026), Could not verify, Gap 1: a real, messy ad-platform export, Gap 2: longer real ad or marketing data, Gap 3: ad creative data while Meta access is pending, Public data to fill adperf's gaps (2026-11-24)

### Community 102 - "Results"
Cohesion: 0.50
Nodes (4): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results

### Community 103 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 104 - "Change detection for the weekly review"
Cohesion: 0.22
Nodes (8): Answer, Change detection for the weekly review, Decisions for the product owner, Method, Pass rule, as fixed before the first run (commit 865d35b), Results, by maturity (Criteo, day model), What each number is limited by, What it means for the workflows

### Community 105 - "state.py"
Cohesion: 0.17
Nodes (17): service_stop(), HelloPayload, Probe, probe(), stop(), info_path(), only_the_user(), only_the_user_on_windows() (+9 more)

### Community 106 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 107 - "connect_ledger"
Cohesion: 0.12
Nodes (26): Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026), Design, Do it less (measured before and after), Numbers, What is not claimed, What limits the number, connect_ledger(), _copy_rows() (+18 more)

### Community 108 - "_ledger.py"
Cohesion: 0.14
Nodes (28): Run time and storage, Versions and tests, finish(), append_estimates(), campaign_accounts(), _count(), current_estimates(), decisions() (+20 more)

### Community 109 - ".run"
Cohesion: 0.12
Nodes (19): Third and fourth rounds (23 to 24 Nov 2026), Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Reconciliation notes, Run time (+11 more)

### Community 110 - "ranking_holdout.py"
Cohesion: 0.40
Nodes (10): ga4_next_week(), hold(), leader_pairs(), main(), next_week(), on_weekly(), outcomes(), scored_pairs() (+2 more)

### Community 111 - "ga360_sample.py"
Cohesion: 0.22
Nodes (6): _days(), Ga360Sample, _landed(), _runs(), _target(), _credentials()

### Community 112 - "PoliteClient"
Cohesion: 0.09
Nodes (9): Rules, CachedResponse, HostRateLimiter, HttpError, PoliteClient, ResponseCache, RobotsDisallowed, StopCrawling (+1 more)

### Community 113 - "cli.py"
Cohesion: 0.09
Nodes (28): analyze_ctr(), analyze_uplift(), build(), _confirmed(), _decide(), fetch(), _friendly_errors(), ingest_upload() (+20 more)

### Community 114 - "Holiday weeks in the next-window forecast (5 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Diagnosis, Holiday weeks in the next-window forecast (5 Dec 2026), Limits, Method, Results

### Community 115 - "app.py"
Cohesion: 0.16
Nodes (7): Concurrency, The three screens are slices of the run, with their own cache keys, EventsPayload, JobChanged, LedgerChanged, EventLog, Stopping

### Community 116 - "routes.py"
Cohesion: 0.17
Nodes (26): Failed, _answer(), campaign(), changes(), decision(), _dimensions(), events(), hello() (+18 more)

### Community 117 - "Does the window's ranking interval carry the noise factor? (6 Dec 2026)"
Cohesion: 0.29
Nodes (6): Answer, Does the window's ranking interval carry the noise factor? (6 Dec 2026), Limits of the number, Method, Reconciliation notes, Results (Criteo)

### Community 120 - "Final numbers: say so, and answer (6 Dec 2026)"
Cohesion: 0.40
Nodes (4): Answer, Final numbers: say so, and answer (6 Dec 2026), How the engine can know, Limits

### Community 121 - "test_calibration.py"
Cohesion: 0.15
Nodes (20): Why the bias is the total ratio, _calibrated_predictions(), _few_campaigns_convert_export(), _is_whole(), _many_small_campaigns_export(), _run(), _skewed_small_campaigns_export(), test_a_bias_in_small_counts_is_fitted_not_forgiven_by_the_whole_number_cell() (+12 more)

### Community 122 - "test_rules_src.py"
Cohesion: 0.24
Nodes (6): test_ctr_baseline_on_fixture(), test_secret_comes_from_env_first(), test_teads_from_local_file(), test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(), test_ctr_sample_is_drawn_from_the_chosen_dataset_only(), test_zip_members_cannot_escape_the_destination()

### Community 123 - "test_ledger_split.py"
Cohesion: 0.23
Nodes (10): _counts(), held_open(), installed(), legacy(), _ok(), test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(), test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(), test_an_existing_install_moves_into_the_ledger_once() (+2 more)

### Community 124 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 125 - "Service"
Cohesion: 0.16
Nodes (4): Service, ServiceHTTPServer, start(), start()

### Community 126 - "Calibration after the whole-number snap (6 Dec 2026)"
Cohesion: 0.14
Nodes (13): Answer, Calibration after the whole-number snap (6 Dec 2026), Change detection on GA360, Criteo before and after, GA360 before and after, Real numbers against the offline ones, Reproduce, The rule (+5 more)

### Community 127 - "Results beside the earlier replays"
Cohesion: 0.14
Nodes (13): 30-day forecast (days with a conversion seen), 7-day forecast (days with a conversion seen), A year of real data: the GA360 replay (25 Nov 2026), Answer, Calibration, Change detection beside Criteo and GA4 (day model, shipped), Change-detection next-window ranges, Coverage and error by month (corrected) (+5 more)

### Community 129 - "math"
Cohesion: 0.07
Nodes (46): Answer, Calibration bias on all-zero strata (6 Dec 2026), Choosing the pseudo-count, Real replays, Reproduce, The defect, The pseudo-count is not scale-free for cost per conversion, What is not claimed (+38 more)

### Community 130 - "The JSON contract"
Cohesion: 0.40
Nodes (4): One row per analysis, every reason inside, Regenerate the schema, The JSON contract, Who writes sentences

### Community 131 - "App screen routes: home, campaign, segments"
Cohesion: 0.29
Nodes (6): App screen routes: home, campaign, segments, Cross-check, Left out, Setup, Timings and sizes, Which shape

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
Cohesion: 0.11
Nodes (24): Version rule, Routes, Backend, _has_result(), Local, LocalUpload, _refusal_text(), Remote (+16 more)

### Community 139 - "secrets.py"
Cohesion: 0.47
Nodes (9): _check(), delete_secret(), describe(), _env_var(), get_secret(), _keyring(), require_secret(), SecretError (+1 more)

### Community 140 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 143 - "schema.py"
Cohesion: 0.60
Nodes (3): generate(), main(), render()

### Community 144 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.20
Nodes (9): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Calibration after the snap (6 Dec 2026), Calibration bias on all-zero strata (6 Dec 2026), Moved from code (27 Nov 2026), Open questions and risks, Problem, Tradeoffs accepted (+1 more)

### Community 145 - "research.py"
Cohesion: 0.33
Nodes (7): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift()

### Community 146 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.18
Nodes (10): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Results: run time, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026) (+2 more)

### Community 148 - "pandas"
Cohesion: 0.14
Nodes (13): Method, Reconciliation notes, band(), capture(), errors(), load(), main(), pct() (+5 more)

### Community 149 - "engine_ledger"
Cohesion: 0.18
Nodes (6): make(), engine_ledger(), test_a_read_that_outlasts_the_drain_is_interrupted_and_the_ledger_still_closes(), test_stopping_under_traffic_always_releases_the_ledger_and_removes_the_file(), test_the_answers_match_the_engine(), Traffic

### Community 153 - "ranges.py"
Cohesion: 0.42
Nodes (5): family(), judge(), main(), scored(), summary()

### Community 155 - "Calibration's floor on later windows (25 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Calibration's floor on later windows (25 Nov 2026), The cause, The fix, What is left, Why the whole-number rounding was not shipped

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 787 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Envelope` connect `Envelope` to `Estimate`, `_views.py`, `engine/__init__.py`, `state.py`, `_ledger.py`, `app.py`, `_say.py`, `Jobs`, `routes.py`, `commit`, `Handler`, `test_contract.py`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Are the 55 inferred relationships involving `Envelope` (e.g. with `Package` and `Routes`) actually correct?**
  _`Envelope` has 55 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `uplift_qini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._
- **Why does `SourceError` connect `SourceError` to `pathlib`, `OpenBandit`, `install_fake_sklift`, `HfHubSource`, `ga360_sample.py`, `cli.py`, `pytest`, `get_source`, `.__init__`, `ctr_baseline.py`, `_files.py`, `SkliftUplift`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `mapping.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0655367231638418 - nodes in this community are weakly interconnected._
- **Why does `DelayForecast` connect `_changes.py` to `engine/__init__.py`, `Delay forecast: zero-so-far days and the horizon (12 Nov 2026)`, `.run`, `_run.py`, `Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)`, `Metric`, `Snapshot`, `test_engine.py`, `_segments.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._