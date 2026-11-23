# Graph Report - ad-performance-analytics  (2026-11-24)

## Corpus Check
- 109 files · ~106,793 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1583 nodes · 3588 edges · 119 communities (74 shown, 45 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 428 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5d570e90`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- ga4.py
- Score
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
- http.py
- Google Merchandise Store, GA4 sample (11 Nov 2026)
- Phases
- cost.py
- SkliftUplift
- adperf
- pandas
- .__init__
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- warehouse.py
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
- README.md
- replay_ga4.py
- json
- Requirement
- Snapshot
- hte.py
- Implementation reconciliation
- SourceError
- _calibration.py
- get_source
- hf_reczoo.py
- hf_hub.py
- .__init__
- ._send
- install_fake_sklift
- Shape
- duckdb
- Settings
- pytest
- Judging ads on cost: does the winner change, and is it stable?
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- pandas
- OpenBandit
- fakes.py
- teads.py
- _analyses.py
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- _recommend
- First pass on the public datasets (10 Nov 2026)
- What the numbers say
- Architecture
- AnalysisKey
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- Breakdown
- Code knowledge graph (graphify)
- How people use adperf: jobs, rituals and the research they still need
- engine/__init__.py
- adperf interface: CLI and desktop app
- Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)
- Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)
- Estimate
- Metric
- replay_criteo.py
- Campaign totals: lead with the delay-corrected total (23 Nov 2026)
- PoliteClient
- PlatformMapping
- Results
- Scraping policy

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 40 edges
2. `Source` - 36 edges
3. `Shape` - 34 edges
4. `SegmentRanking` - 31 edges
5. `DelayForecast` - 29 edges
6. `get_source()` - 29 edges
7. `Breakdown` - 26 edges
8. `Capability` - 26 edges
9. `Snapshot` - 25 edges
10. `CampaignTotal` - 24 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `track_record()`  [INFERRED]
  docs/findings/2026-11-ga4-replay.md → src/adperf/engine/__init__.py
- `Limits` --references--> `track_record()`  [INFERRED]
  docs/findings/2026-11-two-horizons.md → src/adperf/engine/__init__.py
- `Built version, replayed` --references--> `SegmentRanking`  [INFERRED]
  docs/findings/2026-11-thin-segments.md → src/adperf/engine/_analyses.py
- `Answer` --references--> `ranking_metric()`  [INFERRED]
  docs/findings/2026-11-segment-defaults.md → src/adperf/engine/_analyses.py
- `Limits` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-campaign-totals.md → src/adperf/engine/_analyses.py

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

## Communities (119 total, 45 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.17
Nodes (13): MappedExport, Capability, register(), Route, Source, CriteoAttribution, CriteoUplift, HfReczoo (+5 more)

### Community 1 - "test_sources.py"
Cohesion: 0.14
Nodes (22): get_source(), kuairec_matrix(), parquet_bytes(), test_meta_token_goes_in_header_not_url(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load(), test_criteo_uplift_fetch_and_load() (+14 more)

### Community 2 - "numpy"
Cohesion: 0.10
Nodes (18): uplift(), _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), load_uplift_frame(), Model, NumpyLogit (+10 more)

### Community 3 - "cli.py"
Cohesion: 0.06
Nodes (43): con(), delay(), groups(), quit_curve(), rows(), _spearman(), analyze_ctr(), analyze_uplift() (+35 more)

### Community 4 - "mapping.py"
Cohesion: 0.09
Nodes (26): _decode(), HeaderMatch, load_mapping(), map_export(), MappingError, match_header(), normalise_header(), normalise_value() (+18 more)

### Community 5 - "ga4.py"
Cohesion: 0.40
Nodes (6): channels(), con(), countries(), delay(), overview(), rows()

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "conftest.py"
Cohesion: 0.19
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

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Phases"
Cohesion: 0.14
Nodes (13): Cost: free by default, Do these now (long lead times), Out of scope, Parked product ideas, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data (+5 more)

### Community 20 - "cost.py"
Cohesion: 0.13
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.17
Nodes (12): adperf, Commands, Data routes, Layout, Licences, Pull the public data, Quickstart, Scraping and ethics (+4 more)

### Community 23 - "pandas"
Cohesion: 0.06
Nodes (50): Method, day(), day_exports(), _final(), ingest_day(), _seen(), slow_campaign_export(), _run() (+42 more)

### Community 24 - ".__init__"
Cohesion: 0.23
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "warehouse.py"
Cohesion: 0.14
Nodes (13): _count(), file_checksum(), init_warehouse(), is_loaded(), _literal(), load_parquet(), LoadResult, qualified() (+5 more)

### Community 46 - "json"
Cohesion: 0.11
Nodes (12): cpa_spread(), criteo_cells(), evaluate(), floor(), floor_from(), ledger(), main(), outcomes() (+4 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.23
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - ".__init__"
Cohesion: 0.19
Nodes (4): HostRateLimiter, TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 54 - "ingest_export"
Cohesion: 0.13
Nodes (12): _cell_duplicates(), ingest_export(), ingest_rows(), _name_the_split(), UploadBlocked, UploadReport, append_upload(), upload_quality() (+4 more)

### Community 55 - "_ledger.py"
Cohesion: 0.13
Nodes (16): CampaignTotal, DelayForecast, SegmentRanking, _from_row(), Commitment, DimensionKind, Entity, _escape() (+8 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.17
Nodes (12): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Correction (24 Nov 2026), Data we could not get (+4 more)

### Community 58 - "replay_ga4.py"
Cohesion: 0.15
Nodes (6): daily_exports(), diagnostics(), load_events(), main(), segment_ranking(), zero_so_far()

### Community 59 - "json"
Cohesion: 0.17
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "Requirement"
Cohesion: 0.13
Nodes (14): DefaultSegmentRanking, has(), check(), min_events(), check(), min_segments(), check(), _missing_cut() (+6 more)

### Community 61 - "Snapshot"
Cohesion: 0.19
Nodes (9): Next implementation step, Second round (12 Nov 2026), _pooled_share_by_age(), _cut_cte(), _entity_col(), _inputs_by_day(), _name_col(), Snapshot (+1 more)

### Community 62 - "hte.py"
Cohesion: 0.22
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 63 - "Implementation reconciliation"
Cohesion: 0.20
Nodes (8): Implementation reconciliation, decide(), append_estimates(), _count(), current_estimates(), ensure_schema(), get_estimate(), record_decision()

### Community 64 - "SourceError"
Cohesion: 0.23
Nodes (3): _credentials(), _days(), Ga4Sample

### Community 65 - "_calibration.py"
Cohesion: 0.13
Nodes (13): Reconciliation notes, _beta_binomial_interval(), _gamma_poisson_interval(), _log_interval(), calibrate(), Calibration, correct(), _log() (+5 more)

### Community 66 - "get_source"
Cohesion: 0.12
Nodes (15): _relations(), render(), run_build(), sql_files(), StepResult, FakeBigQuery, ScalarQueryParameter, _status() (+7 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.17
Nodes (4): csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.18
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 70 - "._send"
Cohesion: 0.21
Nodes (3): Rules, HttpError, StopCrawling

### Community 71 - "install_fake_sklift"
Cohesion: 0.16
Nodes (8): Download routes, QueryJobConfig, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_x5(), test_ga4_validates_dates_and_project()

### Community 72 - "Shape"
Cohesion: 0.20
Nodes (12): Shape, Capability, detect(), scorecard(), capabilities(), replay(), run(), track_record() (+4 more)

### Community 73 - "duckdb"
Cohesion: 0.29
Nodes (7): main(), con(), criteo(), kuairec(), lam(), rows(), taobao()

### Community 75 - "pytest"
Cohesion: 0.13
Nodes (13): avazu_zip(), _synthetic_uplift(), test_ctr_baseline_on_fixture(), test_ctr_baseline_on_warehouse(), test_evaluate_uplift_on_fixture(), test_learners_rank_responsive_units_first(), test_numpy_logit_recovers_coefficients(), test_qini_coefficient_hand_computed() (+5 more)

### Community 76 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 77 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+4 more)

### Community 78 - "pandas"
Cohesion: 0.36
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 80 - "fakes.py"
Cohesion: 0.32
Nodes (5): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), handler(), handler()

### Community 81 - "teads.py"
Cohesion: 0.38
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 82 - "_analyses.py"
Cohesion: 0.12
Nodes (10): _additive_expectation(), _delay_history(), _delay_point(), _delay_share(), _DelayHistory, _prior_strength(), _relative_drift(), _upload_ids() (+2 more)

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.22
Nodes (8): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the engine could not do with this data, What the numbers are, and what limits them, What this means for the product

### Community 84 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 85 - "_recommend"
Cohesion: 0.13
Nodes (12): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Synthesis decision, Tradeoffs accepted, Usage (caller's view), The contract (+4 more)

### Community 86 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.33
Nodes (6): Correction (24 Nov 2026), Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Known issues, What we have

### Community 87 - "What the numbers say"
Cohesion: 0.29
Nodes (7): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Incrementality: the campaigns worked, and targeting adds little on real data, Memorability: pace and format matter, length does not, Purchases: half of conversions land within a day, a quarter take over a week, What the numbers say

### Community 89 - "Architecture"
Cohesion: 0.33
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 90 - "AnalysisKey"
Cohesion: 0.15
Nodes (5): Reconciliation notes, Reconciliation notes, Analysis, scores(), AnalysisKey

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 92 - "Breakdown"
Cohesion: 0.22
Nodes (7): CutProfile, DataProfile, profile(), Scope, Breakdown, dimension(), Dimension

### Community 93 - "Code knowledge graph (graphify)"
Cohesion: 0.50
Nodes (4): Code knowledge graph (graphify), Keep it current, Set up, Use it

### Community 94 - "How people use adperf: jobs, rituals and the research they still need"
Cohesion: 0.14
Nodes (13): Decisions for the product owner, How people use adperf: jobs, rituals and the research they still need, Part 1: what the record says, Part 2: how people use it, The next work, in order, The rituals, The rule the project kept, Two shapes (+5 more)

### Community 98 - "engine/__init__.py"
Cohesion: 0.21
Nodes (9): DatedRows, _days(), explain(), fmt(), Explanation, _money(), _n(), _pct() (+1 more)

### Community 99 - "adperf interface: CLI and desktop app"
Cohesion: 0.17
Nodes (11): adperf interface: CLI and desktop app, Architecture, CLI, Decisions for the product owner, Desktop app, Engine work this needs, Flows, One question per screen (+3 more)

### Community 100 - "Segment ranking defaults: which metric, and how many conversions before a cost per conversion (23 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Built version, replayed, Criteo, 31 days, 675 campaigns x 7 context values, GA4, 92 days, 6 channels x 3 devices (conversion rate only), Limits, Method, Product decisions left open, Results (+3 more)

### Community 101 - "Two delay horizons by default, and scores that are not recomputed (24 Nov 2026)"
Cohesion: 0.18
Nodes (9): Answer, Criteo, GA4, Limits, Product decisions left open, Results: forecasts per horizon, Results: run time, Two delay horizons by default, and scores that are not recomputed (24 Nov 2026) (+1 more)

### Community 102 - "Estimate"
Cohesion: 0.31
Nodes (4): RunReport, _to_row(), _digest(), Estimate

### Community 103 - "Metric"
Cohesion: 0.33
Nodes (3): Reconciliation notes, _counted(), Metric

### Community 104 - "replay_criteo.py"
Cohesion: 0.32
Nodes (3): daily_exports(), main(), segment_ranking()

### Community 105 - "Campaign totals: lead with the delay-corrected total (23 Nov 2026)"
Cohesion: 0.29
Nodes (6): Answer, Campaign totals: lead with the delay-corrected total (23 Nov 2026), Limits, Method, Product decisions left open, Run time

### Community 109 - "Results"
Cohesion: 0.50
Nodes (4): Explaining the numbers, Full replays with the analysis in the engine, Re-aggregated per-forecast rows (offline), Results

### Community 110 - "Scraping policy"
Cohesion: 0.50
Nodes (3): Excluded sources, Japan, Scraping policy

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 708 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **45 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Architecture` connect `Architecture` to `README.md`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `SourceError` (e.g. with `CriteoAttribution` and `Ga4Sample`) actually correct?**
  _`SourceError` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `Settings` to `base.py`, `test_sources.py`, `cli.py`, `.__init__`, `conftest.py`, `config.py`, `PoliteClient`, `http.py`, `Architecture`, `warehouse.py`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.09871794871794871 - nodes in this community are weakly interconnected._
- **Why does `Source` connect `base.py` to `SourceError`, `test_sources.py`, `cli.py`, `hf_hub.py`, `.__init__`, `hf_reczoo.py`, `Settings`, `PoliteClient`, `OpenBandit`, `SkliftUplift`, `Architecture`, `warehouse.py`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._