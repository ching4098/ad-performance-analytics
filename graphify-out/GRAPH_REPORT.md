# Graph Report - ad-performance-analytics  (2026-11-11)

## Corpus Check
- 93 files · ~63,196 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1222 nodes · 2726 edges · 91 communities (49 shown, 42 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 313 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `154a3bec`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- duckdb
- warehouse.py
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
- PoliteClient
- SkliftUplift
- adperf
- pandas
- .__init__
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
- Architecture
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
- stg_uplift_megafon.sql
- fct_ad_delivery_daily.sql
- fct_uplift.sql
- stg_ctr_avazu_x1.sql
- stg_ctr_taobaoad_x1.sql
- ctr_baseline.py
- TokenBucket
- engine/__init__.py
- _types.py
- Research questions on the public data (10 Nov 2026)
- README.md
- First pass on the public datasets (10 Nov 2026)
- What the numbers say
- _analyses.py
- Breakdown
- Code knowledge graph (graphify)
- _ledger.py
- SourceError
- _calibration.py
- test_build.py
- hf_reczoo.py
- hf_hub.py
- .__init__
- Source
- install_fake_sklift
- FakeBigQuery
- fakes.py
- Settings
- adperf engine core: candidate 2, the two-ledger engine
- _recommend
- test_cli.py
- CachedResponse
- OpenBandit
- PlatformMapping
- CriteoUplift

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 47 edges
2. `Source` - 37 edges
3. `Shape` - 34 edges
4. `get_source()` - 30 edges
5. `Capability` - 28 edges
6. `Breakdown` - 26 edges
7. `Route` - 26 edges
8. `register()` - 24 edges
9. `ingest_rows()` - 23 edges
10. `_from_row()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `Problem` --references--> `load_parquet()`  [INFERRED]
  docs/design/engine-core.md → src/adperf/warehouse.py
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Shape` --references--> `ingest_export()`  [INFERRED]
  docs/design/engine-core.md → src/adperf/engine/__init__.py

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

## Communities (91 total, 42 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.19
Nodes (5): Capability, register(), Route, KuaiRec, LambdaMemorability

### Community 1 - "test_sources.py"
Cohesion: 0.14
Nodes (19): get_source(), kuairec_matrix(), parquet_bytes(), test_ctr_baseline_on_warehouse(), test_meta_token_goes_in_header_not_url(), test_teads_from_local_file(), _hf_parquet_handler(), handler() (+11 more)

### Community 2 - "numpy"
Cohesion: 0.06
Nodes (35): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _default_factory() (+27 more)

### Community 3 - "cli.py"
Cohesion: 0.09
Nodes (28): Reference architecture for one developer and a laptop, analyze_ctr(), analyze_uplift(), build(), fetch(), _friendly_errors(), ingest_upload(), init() (+20 more)

### Community 4 - "mapping.py"
Cohesion: 0.10
Nodes (25): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, MappingError, match_header(), normalise_header() (+17 more)

### Community 5 - "duckdb"
Cohesion: 0.09
Nodes (19): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+11 more)

### Community 6 - "warehouse.py"
Cohesion: 0.29
Nodes (8): _count(), file_checksum(), init_warehouse(), is_loaded(), _literal(), load_parquet(), qualified(), table_exists()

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
Cohesion: 0.13
Nodes (17): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+9 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (17): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account, Route 2: public datasets (+9 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Open Bandit: the causal result, Results by dataset, TaobaoAd: display ads, observational (+4 more)

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Phases"
Cohesion: 0.14
Nodes (13): Cost: free by default, Do these now (long lead times), Out of scope, Parked product ideas, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data (+5 more)

### Community 20 - "PoliteClient"
Cohesion: 0.15
Nodes (4): Rules, HttpError, PoliteClient, StopCrawling

### Community 22 - "adperf"
Cohesion: 0.17
Nodes (12): adperf, Commands, Data routes, Layout, Licences, Pull the public data, Quickstart, Scraping and ethics (+4 more)

### Community 23 - "pandas"
Cohesion: 0.07
Nodes (33): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+25 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Architecture"
Cohesion: 0.33
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 52 - "ctr_baseline.py"
Cohesion: 0.22
Nodes (7): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _test_mask()

### Community 53 - "TokenBucket"
Cohesion: 0.19
Nodes (4): HostRateLimiter, TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 54 - "engine/__init__.py"
Cohesion: 0.09
Nodes (24): Capability, detect(), scorecard(), _stratum_order(), capabilities(), _cell_duplicates(), DatedRows, ingest_export() (+16 more)

### Community 55 - "_types.py"
Cohesion: 0.11
Nodes (17): DelayForecast, SegmentRanking, _from_row(), AnalysisKey, Commitment, DimensionKind, Entity, _escape() (+9 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.18
Nodes (11): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Data we could not get, Limits (+3 more)

### Community 57 - "README.md"
Cohesion: 0.22
Nodes (5): Attribution, Data sources, Excluded sources, Japan, Scraping policy

### Community 58 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.29
Nodes (5): Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Known issues, What we have

### Community 59 - "What the numbers say"
Cohesion: 0.29
Nodes (7): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Incrementality: the campaigns worked, and a tree model finds who they worked on, Memorability: pace and format matter, length does not, Purchases: half of conversions land within a day, a quarter take over a week, What the numbers say

### Community 60 - "_analyses.py"
Cohesion: 0.12
Nodes (15): Analysis, CutProfile, DataProfile, has(), check(), min_entities(), check(), min_events() (+7 more)

### Community 61 - "Breakdown"
Cohesion: 0.15
Nodes (12): Next implementation step, profile(), append_upload(), _cut_cte(), _entity_col(), _name_col(), scores(), Snapshot (+4 more)

### Community 62 - "Code knowledge graph (graphify)"
Cohesion: 0.50
Nodes (4): Code knowledge graph (graphify), Keep it current, Set up, Use it

### Community 63 - "_ledger.py"
Cohesion: 0.13
Nodes (15): Shape, decide(), explain(), Explanation, append_estimates(), _count(), current_estimates(), decisions() (+7 more)

### Community 64 - "SourceError"
Cohesion: 0.12
Nodes (8): _sklearn(), SourceError, _credentials(), _days(), Ga4Sample, HfReczoo, MetaAdLibrary, _sklift_datasets()

### Community 65 - "_calibration.py"
Cohesion: 0.14
Nodes (9): calibrate(), Calibration, correct(), _log(), _sides(), _z(), _finalise(), CalibrationUsed (+1 more)

### Community 66 - "test_build.py"
Cohesion: 0.16
Nodes (13): _relations(), render(), run_build(), sql_files(), StepResult, _status(), test_build_skips_everything_on_empty_warehouse(), test_ctr_events_mart() (+5 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.19
Nodes (4): csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.23
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 69 - ".__init__"
Cohesion: 0.13
Nodes (3): CriteoAttribution, TeadsWatchtime, UploadCsv

### Community 70 - "Source"
Cohesion: 0.27
Nodes (4): all_sources(), Source, LoadResult, test_registry_lists_all_sources()

### Community 71 - "install_fake_sklift"
Cohesion: 0.24
Nodes (9): Download routes, install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_megafon(), fetch_x5(), test_ga4_validates_dates_and_project() (+1 more)

### Community 72 - "FakeBigQuery"
Cohesion: 0.20
Nodes (4): FakeBigQuery, QueryJobConfig, ScalarQueryParameter, test_ga4_exports_one_file_per_day()

### Community 73 - "fakes.py"
Cohesion: 0.29
Nodes (7): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), test_criteo_fetch_and_load(), handler(), test_criteo_zip_override(), handler()

### Community 75 - "adperf engine core: candidate 2, the two-ledger engine"
Cohesion: 0.25
Nodes (7): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Implementation reconciliation, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view)

### Community 76 - "_recommend"
Cohesion: 0.38
Nodes (4): Synthesis decision, _recommend(), _segment_key(), Verdict

### Community 77 - "test_cli.py"
Cohesion: 0.43
Nodes (4): _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query(), test_fetch_and_load_options()

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 551 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **42 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Architecture` connect `Architecture` to `README.md`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 16 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_sources.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13793103448275862 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `Settings` to `base.py`, `test_sources.py`, `cli.py`, `duckdb`, `Source`, `.__init__`, `warehouse.py`, `conftest.py`, `http.py`, `PoliteClient`, `.__init__`, `Architecture`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Source` (e.g. with `Source registry` and `_source()`) actually correct?**
  _`Source` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.05898021308980213 - nodes in this community are weakly interconnected._