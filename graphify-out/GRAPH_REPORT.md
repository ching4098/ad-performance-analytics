# Graph Report - ad-performance-analytics  (2026-11-11)

## Corpus Check
- 94 files · ~65,123 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1247 nodes · 2825 edges · 82 communities (42 shown, 40 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 321 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0a9dcb69`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- duckdb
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
- DataProfile
- SkliftUplift
- adperf
- pandas
- .__init__
- Watch time on real video ads (Teads, 11 Nov 2026)
- staging.stg_uplift_x5
- staging.stg_uplift_criteo
- staging.stg_open_bandit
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
- .__init__
- engine/__init__.py
- _types.py
- Research questions on the public data (10 Nov 2026)
- README.md
- Requirement
- Breakdown
- _ledger.py
- SourceError
- _calibration.py
- test_build.py
- hf_reczoo.py
- hf_hub.py
- .__init__
- PoliteClient
- install_fake_sklift
- FakeBigQuery
- Settings
- pytest
- OpenBandit

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 46 edges
2. `Source` - 36 edges
3. `Shape` - 34 edges
4. `Capability` - 29 edges
5. `get_source()` - 29 edges
6. `Breakdown` - 26 edges
7. `Route` - 26 edges
8. `register()` - 24 edges
9. `_from_row()` - 23 edges
10. `run()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Rules` --references--> `StopCrawling`  [INFERRED]
  docs/scraping-policy.md → src/adperf/http.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Shape` --references--> `calibrate()`  [INFERRED]
  docs/design/engine-core.md → src/adperf/engine/_calibration.py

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

## Communities (82 total, 40 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.18
Nodes (8): MappedExport, Capability, register(), Route, Source, KuaiRec, LambdaMemorability, UploadCsv

### Community 1 - "test_sources.py"
Cohesion: 0.16
Nodes (21): get_source(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_fetch_and_load(), test_criteo_uplift_fetch_and_load(), test_criteo_zip_override() (+13 more)

### Community 2 - "numpy"
Cohesion: 0.07
Nodes (31): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _default_factory() (+23 more)

### Community 3 - "cli.py"
Cohesion: 0.07
Nodes (38): Reference architecture for one developer and a laptop, analyze_ctr(), analyze_uplift(), build(), capabilities_cmd(), _day(), _decide(), explain_cmd() (+30 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (28): _decode(), HeaderMatch, load_mapping(), map_export(), MappingError, match_header(), normalise_header(), normalise_value() (+20 more)

### Community 5 - "duckdb"
Cohesion: 0.06
Nodes (30): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+22 more)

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
Nodes (17): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account, Route 2: public datasets (+9 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Open Bandit: the causal result, Results by dataset, TaobaoAd: display ads, observational (+4 more)

### Community 17 - "http.py"
Cohesion: 0.20
Nodes (3): HttpError, RobotsDisallowed, StopCrawling

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Phases"
Cohesion: 0.14
Nodes (13): Cost: free by default, Do these now (long lead times), Out of scope, Parked product ideas, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data (+5 more)

### Community 20 - "DataProfile"
Cohesion: 0.24
Nodes (4): Capability, DataProfile, detect(), Scope

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.12
Nodes (16): adperf, Code knowledge graph (graphify), Commands, Data routes, Keep it current, Layout, Licences, Pull the public data (+8 more)

### Community 23 - "pandas"
Cohesion: 0.05
Nodes (44): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view), _count(), file_checksum() (+36 more)

### Community 24 - ".__init__"
Cohesion: 0.23
Nodes (3): CachedResponse, ResponseCache, _with_params()

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.11
Nodes (12): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask() (+4 more)

### Community 54 - "engine/__init__.py"
Cohesion: 0.09
Nodes (20): _cell_duplicates(), DatedRows, explain(), Explanation, ingest_export(), ingest_rows(), _name_the_split(), replay() (+12 more)

### Community 55 - "_types.py"
Cohesion: 0.13
Nodes (17): DelayForecast, SegmentRanking, _upload_ids(), _from_row(), Commitment, DimensionKind, Entity, _escape() (+9 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.08
Nodes (23): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Incrementality: the campaigns worked, and a tree model finds who they worked on, Known issues (+15 more)

### Community 57 - "README.md"
Cohesion: 0.12
Nodes (12): Architecture, Build runner, Configuration, Layers, Lineage, Source registry, Attribution, Data sources (+4 more)

### Community 60 - "Requirement"
Cohesion: 0.20
Nodes (11): CutProfile, has(), check(), min_entities(), check(), min_events(), check(), _missing_cut() (+3 more)

### Community 61 - "Breakdown"
Cohesion: 0.13
Nodes (16): Implementation reconciliation, Next implementation step, Synthesis decision, profile(), capabilities(), append_upload(), _cut_cte(), ensure_schema() (+8 more)

### Community 63 - "_ledger.py"
Cohesion: 0.13
Nodes (14): Shape, decide(), _recommend(), _segment_key(), append_estimates(), _count(), current_estimates(), decisions() (+6 more)

### Community 64 - "SourceError"
Cohesion: 0.12
Nodes (6): SourceError, _credentials(), _days(), Ga4Sample, HfReczoo, MetaAdLibrary

### Community 65 - "_calibration.py"
Cohesion: 0.10
Nodes (16): Analysis, calibrate(), Calibration, correct(), _log(), scorecard(), _sides(), _stratum_order() (+8 more)

### Community 66 - "test_build.py"
Cohesion: 0.29
Nodes (11): run_build(), criteo_tsv_gz(), _status(), test_build_skips_everything_on_empty_warehouse(), test_ctr_events_mart(), test_delivery_mart(), test_other_staging_views(), test_reupload_of_overlapping_export_keeps_latest() (+3 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.19
Nodes (4): csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.23
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 69 - ".__init__"
Cohesion: 0.12
Nodes (3): CriteoAttribution, CriteoUplift, TeadsWatchtime

### Community 71 - "install_fake_sklift"
Cohesion: 0.17
Nodes (11): Download routes, criteo_tsv(), criteo_zip(), install_fake_bigquery(), install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_megafon() (+3 more)

### Community 72 - "FakeBigQuery"
Cohesion: 0.22
Nodes (3): FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 75 - "pytest"
Cohesion: 0.13
Nodes (8): TokenBucket, test_ctr_baseline_on_warehouse(), test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests(), test_meta_token_goes_in_header_not_url(), test_secret_comes_from_env_first(), test_teads_from_local_file(), test_teads_needs_a_file()

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 559 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Source` connect `base.py` to `SourceError`, `test_sources.py`, `cli.py`, `hf_hub.py`, `.__init__`, `PoliteClient`, `hf_reczoo.py`, `Settings`, `OpenBandit`, `SkliftUplift`, `pandas`, `README.md`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `SourceError` (e.g. with `CriteoAttribution` and `Ga4Sample`) actually correct?**
  _`SourceError` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.07033315705975675 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `Settings` to `base.py`, `test_sources.py`, `cli.py`, `duckdb`, `PoliteClient`, `.__init__`, `conftest.py`, `http.py`, `.__init__`, `pandas`, `README.md`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Source` (e.g. with `Source registry` and `Settings`) actually correct?**
  _`Source` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06956521739130435 - nodes in this community are weakly interconnected._