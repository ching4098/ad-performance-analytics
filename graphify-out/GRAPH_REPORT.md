# Graph Report - ad-performance-analytics  (2026-11-11)

## Corpus Check
- 82 files · ~46,446 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 882 nodes · 1810 edges · 63 communities (31 shown, 32 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 146 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d56fd0e9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- pytest
- numpy
- cli.py
- mapping.py
- duckdb
- warehouse.py
- Build on authorized and first-party ad data
- Settings
- columns
- columns
- columns
- columns
- columns
- test_http.py
- Personal ad analytics runs on donated data
- hf_reczoo.py
- http.py
- .__init__
- Phases
- PoliteClient
- SkliftUplift
- adperf
- SourceError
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
- HttpError
- HfHubSource
- Research questions on the public data (10 Nov 2026)
- README.md
- First pass on the public datasets (10 Nov 2026)
- What the numbers say
- UploadCsv
- CachedResponse
- Code knowledge graph (graphify)

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 47 edges
2. `Source` - 37 edges
3. `get_source()` - 30 edges
4. `Capability` - 27 edges
5. `Route` - 26 edges
6. `register()` - 24 edges
7. `PoliteClient` - 21 edges
8. `Settings` - 20 edges
9. `columns` - 18 edges
10. `columns` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Source registry` --references--> `Source`  [INFERRED]
  docs/architecture.md → src/adperf/sources/base.py
- `Configuration` --references--> `Settings`  [INFERRED]
  docs/architecture.md → src/adperf/config.py
- `Layers` --references--> `PoliteClient`  [INFERRED]
  docs/architecture.md → src/adperf/http.py
- `Rules` --references--> `StopCrawling`  [INFERRED]
  docs/scraping-policy.md → src/adperf/http.py
- `Download routes` --references--> `fetch_hillstrom()`  [INFERRED]
  docs/data-sources.md → tests/fakes.py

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

## Communities (63 total, 32 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.17
Nodes (10): all_sources(), Capability, register(), Route, Source, CriteoUplift, KuaiRec, LambdaMemorability (+2 more)

### Community 1 - "pytest"
Cohesion: 0.06
Nodes (52): Download routes, run_build(), get_source(), criteo_tsv(), criteo_tsv_gz(), criteo_zip(), FakeBigQuery, QueryJobConfig (+44 more)

### Community 2 - "numpy"
Cohesion: 0.07
Nodes (31): con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift(), _default_factory() (+23 more)

### Community 3 - "cli.py"
Cohesion: 0.09
Nodes (28): Reference architecture for one developer and a laptop, analyze_ctr(), analyze_uplift(), build(), fetch(), _friendly_errors(), ingest_upload(), init() (+20 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (28): _decode(), HeaderMatch, load_mapping(), map_export(), MappingError, match_header(), normalise_header(), parse_dates() (+20 more)

### Community 5 - "duckdb"
Cohesion: 0.09
Nodes (20): main(), con(), criteo(), kuairec(), lam(), rows(), taobao(), channels() (+12 more)

### Community 6 - "warehouse.py"
Cohesion: 0.09
Nodes (17): _relations(), render(), sql_files(), StepResult, _count(), file_checksum(), init_warehouse(), is_loaded() (+9 more)

### Community 7 - "Build on authorized and first-party ad data"
Cohesion: 0.06
Nodes (31): 1. Delivery and cost metrics, 2. Conversion, affiliate, purchases and attribution, 3. Attention and engagement, 4. Audience segmentation, 5. Rewarded ads and value exchange, 6. Competitive and creative intelligence, Ad platform APIs (customer-authorized), Americas (+23 more)

### Community 8 - "Settings"
Cohesion: 0.10
Nodes (11): Settings, con(), fake_time(), FakeTime, make_client(), factory(), settings(), _run() (+3 more)

### Community 9 - "columns"
Cohesion: 0.10
Nodes (20): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+12 more)

### Community 10 - "columns"
Cohesion: 0.10
Nodes (20): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+12 more)

### Community 11 - "columns"
Cohesion: 0.10
Nodes (20): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+12 more)

### Community 12 - "columns"
Cohesion: 0.10
Nodes (20): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+12 more)

### Community 13 - "columns"
Cohesion: 0.10
Nodes (20): columns, account_id, ad_id, ad_name, campaign_id, campaign_name, clicks, conversion_value (+12 more)

### Community 14 - "test_http.py"
Cohesion: 0.16
Nodes (12): _site(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_retries_5xx_with_exponential_backoff(), handler(), test_robots_enforced_in_scrape_mode() (+4 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (17): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account, Route 2: public datasets (+9 more)

### Community 16 - "hf_reczoo.py"
Cohesion: 0.17
Nodes (5): csv_to_parquet(), extract_members(), gunzip(), _lit(), hf_headers()

### Community 19 - "Phases"
Cohesion: 0.15
Nodes (12): Cost: free by default, Do these now (long lead times), Out of scope, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data, Phase 5: Toy game with rewarded ads (+4 more)

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.17
Nodes (12): adperf, Commands, Data routes, Layout, Licences, Pull the public data, Quickstart, Scraping and ethics (+4 more)

### Community 23 - "SourceError"
Cohesion: 0.13
Nodes (6): SourceError, _credentials(), _days(), Ga4Sample, HfReczoo, MetaAdLibrary

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "Architecture"
Cohesion: 0.33
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 52 - "ctr_baseline.py"
Cohesion: 0.18
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 53 - "TokenBucket"
Cohesion: 0.19
Nodes (4): HostRateLimiter, TokenBucket, test_token_bucket_burst_then_refill(), test_token_bucket_spaces_requests()

### Community 54 - "HttpError"
Cohesion: 0.21
Nodes (3): Rules, HttpError, StopCrawling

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

### Community 62 - "Code knowledge graph (graphify)"
Cohesion: 0.50
Nodes (4): Code knowledge graph (graphify), Keep it current, Set up, Use it

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 404 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Source` connect `base.py` to `pytest`, `cli.py`, `warehouse.py`, `Settings`, `hf_reczoo.py`, `.__init__`, `PoliteClient`, `SourceError`, `SkliftUplift`, `HfHubSource`, `UploadCsv`, `Architecture`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `SourceError` (e.g. with `_friendly_errors()` and `load()`) actually correct?**
  _`SourceError` has 16 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `pytest` be split into smaller, more focused modules?**
  _Cohesion score 0.061668289516390785 - nodes in this community are weakly interconnected._
- **Why does `Architecture` connect `Architecture` to `README.md`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Source` (e.g. with `Source registry` and `_source()`) actually correct?**
  _`Source` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.07033315705975675 - nodes in this community are weakly interconnected._