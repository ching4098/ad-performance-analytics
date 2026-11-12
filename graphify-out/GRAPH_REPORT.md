# Graph Report - ad-performance-analytics  (2026-11-12)

## Corpus Check
- 103 files · ~87,002 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .csv 6, (none) 2, .example 1)

## Summary
- 1421 nodes · 3224 edges · 104 communities (58 shown, 46 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 356 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9fcd4240`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- test_sources.py
- numpy
- cli.py
- mapping.py
- config.py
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
- replay_ga4.py
- json
- Requirement
- Breakdown
- hte.py
- _ledger.py
- SourceError
- _calibration.py
- get_source
- hf_reczoo.py
- hf_hub.py
- .__init__
- PoliteClient
- install_fake_sklift
- FakeBigQuery
- numpy
- Settings
- test_teads_from_local_file
- Judging ads on cost: does the winner change, and is it stable?
- Delay forecast: zero-so-far days and the horizon (12 Nov 2026)
- pandas
- OpenBandit
- fakes.py
- teads.py
- .run
- Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)
- Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)
- _recommend
- First pass on the public datasets (10 Nov 2026)
- What the numbers say
- Architecture
- Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)
- CachedResponse
- Code knowledge graph (graphify)
- test_meta_token_goes_in_header_not_url

## God Nodes (most connected - your core abstractions)
1. `SourceError` - 45 edges
2. `Source` - 36 edges
3. `Shape` - 34 edges
4. `get_source()` - 29 edges
5. `Capability` - 28 edges
6. `Breakdown` - 26 edges
7. `SegmentRanking` - 25 edges
8. `DelayForecast` - 25 edges
9. `Route` - 25 edges
10. `register()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `Method` --references--> `track_record()`  [INFERRED]
  docs/findings/2026-11-ga4-replay.md → src/adperf/engine/__init__.py
- `Built version, replayed` --references--> `SegmentRanking`  [INFERRED]
  docs/findings/2026-11-thin-segments.md → src/adperf/engine/_analyses.py
- `Method choice` --references--> `DelayForecast`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_analyses.py
- `Method` --references--> `Commitment`  [INFERRED]
  docs/findings/2026-11-thin-segments.md → src/adperf/engine/_types.py
- `Reconciliation notes` --references--> `ScorecardRow`  [INFERRED]
  docs/findings/2026-11-delay-horizons.md → src/adperf/engine/_types.py

## Import Cycles
- 2-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/teads_watchtime.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/open_bandit.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/sklift_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/upload_csv.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/ga4_sample.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_attribution.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/meta_ad_library.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/criteo_uplift.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 3-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/lambda_memorability.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/hf_reczoo.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`
- 4-file cycle: `src/adperf/sources/__init__.py -> src/adperf/sources/kuairec.py -> src/adperf/sources/hf_hub.py -> src/adperf/sources/base.py -> src/adperf/sources/__init__.py`

## Communities (104 total, 46 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.18
Nodes (9): Capability, register(), Route, Source, CriteoUplift, KuaiRec, LambdaMemorability, MetaAdLibrary (+1 more)

### Community 1 - "test_sources.py"
Cohesion: 0.15
Nodes (17): install_fake_bigquery(), kuairec_matrix(), parquet_bytes(), _hf_parquet_handler(), handler(), test_criteo_uplift_fetch_and_load(), test_ga4_exports_one_file_per_day(), test_ga4_validates_dates_and_project() (+9 more)

### Community 2 - "numpy"
Cohesion: 0.09
Nodes (23): _default_factory(), design_matrix(), evaluate_uplift(), _is_binary(), Model, NumpyLogit, NumpyRidge, perfect_score() (+15 more)

### Community 3 - "cli.py"
Cohesion: 0.06
Nodes (39): load_uplift_frame(), analyze_ctr(), analyze_uplift(), build(), capabilities_cmd(), _day(), _decide(), explain_cmd() (+31 more)

### Community 4 - "mapping.py"
Cohesion: 0.07
Nodes (29): _decode(), HeaderMatch, load_mapping(), map_export(), MappedExport, match_header(), normalise_header(), normalise_value() (+21 more)

### Community 5 - "config.py"
Cohesion: 0.13
Nodes (12): con(), criteo(), kuairec(), lam(), rows(), taobao(), channels(), con() (+4 more)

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
Cohesion: 0.11
Nodes (21): _site(), test_cache_serves_repeat_gets(), test_crawl_delay_slows_host(), test_download_streams_to_file_and_skips_existing(), test_gives_up_after_max_retries(), test_missing_robots_allows_all(), test_other_4xx_raise_immediately(), test_rate_limit_is_per_host() (+13 more)

### Community 15 - "Personal ad analytics runs on donated data"
Cohesion: 0.11
Nodes (18): Conclusion, Data source catalogue with access steps, Feasibility matrix: capability by route, Out of reach, and why, Personal ad analytics runs on donated data, Reference architecture for one developer and a laptop, Regional coverage: global libraries everywhere, local ad data nowhere, Route 1: public APIs that need no advertiser account (+10 more)

### Community 16 - "Which ads are better for whom, when and where (11 Nov 2026)"
Cohesion: 0.15
Nodes (12): Answer, Criteo Attribution: display ads, observational, KuaiRec: short videos, no exposure bias, Limits, Method, Open Bandit: the causal result, Results by dataset, TaobaoAd: display ads, observational (+4 more)

### Community 17 - "http.py"
Cohesion: 0.16
Nodes (4): Rules, HttpError, RobotsDisallowed, StopCrawling

### Community 18 - "Google Merchandise Store, GA4 sample (11 Nov 2026)"
Cohesion: 0.22
Nodes (8): Channels, Devices and countries, Google Merchandise Store, GA4 sample (11 Nov 2026), How long it takes to buy, Limits, Read this first, The funnel, What this means for the project

### Community 19 - "Phases"
Cohesion: 0.14
Nodes (13): Cost: free by default, Do these now (long lead times), Out of scope, Parked product ideas, Phase 1: Data foundation (in progress), Phase 2: Public APIs and the creative library, Phase 3: Connected accounts and uploads, Phase 4: Self-generated attention data (+5 more)

### Community 20 - "cost.py"
Cohesion: 0.12
Nodes (21): campaign_eff(), campaign_spread(), cells(), criteria(), eligible(), halves(), load(), main() (+13 more)

### Community 21 - "SkliftUplift"
Cohesion: 0.38
Nodes (3): _sklift_datasets(), SkliftUplift, _write()

### Community 22 - "adperf"
Cohesion: 0.17
Nodes (12): adperf, Commands, Data routes, Layout, Licences, Pull the public data, Quickstart, Scraping and ethics (+4 more)

### Community 23 - "pandas"
Cohesion: 0.10
Nodes (30): day(), day_exports(), _final(), ingest_day(), _seen(), _run(), test_analyze_uplift_cli(), test_end_to_end_upload_build_query() (+22 more)

### Community 25 - "Watch time on real video ads (Teads, 11 Nov 2026)"
Cohesion: 0.20
Nodes (9): How long people watch, Japan, Limits, Predicting watch time for a new ad, Source and licence, Summary, Watch time on real video ads (Teads, 11 Nov 2026), What explains watch time (+1 more)

### Community 29 - "warehouse.py"
Cohesion: 0.10
Nodes (19): adperf engine core: candidate 2, the two-ledger engine, Alternatives considered, Open questions and risks, Problem, Tradeoffs accepted, Usage (caller's view), _count(), file_checksum() (+11 more)

### Community 52 - "ctr_baseline.py"
Cohesion: 0.23
Nodes (8): CtrBaselineResult, fit_evaluate(), frame_tokens(), map_tokens(), run_on_frame(), run_on_warehouse(), _sklearn(), _test_mask()

### Community 54 - "engine/__init__.py"
Cohesion: 0.08
Nodes (27): What the engine could not do with this data, Capability, detect(), capabilities(), _cell_duplicates(), DatedRows, decide(), explain() (+19 more)

### Community 55 - "_types.py"
Cohesion: 0.07
Nodes (27): Second round (12 Nov 2026), Reconciliation notes, segment_ranking(), _additive_expectation(), _beta_binomial_interval(), DataProfile, DelayForecast, _pooled_share_by_age() (+19 more)

### Community 56 - "Research questions on the public data (10 Nov 2026)"
Cohesion: 0.18
Nodes (11): 1. Judging a campaign early (Criteo), 2. When people quit (KuaiRec), 3. Uplift targeting against likely-buyer targeting, 4. Do groups differ in what they click? (TaobaoAd), 5. A per-campaign delay model (Criteo), 6. Clicks on a Japanese fashion store (Open Bandit, ZOZOTOWN), Data we could not get, Limits (+3 more)

### Community 57 - "README.md"
Cohesion: 0.22
Nodes (5): Attribution, Data sources, Excluded sources, Japan, Scraping policy

### Community 58 - "replay_ga4.py"
Cohesion: 0.12
Nodes (7): daily_exports(), main(), daily_exports(), diagnostics(), load_events(), main(), zero_so_far()

### Community 59 - "json"
Cohesion: 0.17
Nodes (9): estimates(), evaluate(), main(), _mid_pit(), outcomes(), picks(), recommendation_hits(), thin_by_window() (+1 more)

### Community 60 - "Requirement"
Cohesion: 0.22
Nodes (11): CutProfile, has(), check(), min_entities(), check(), min_events(), check(), _missing_cut() (+3 more)

### Community 61 - "Breakdown"
Cohesion: 0.16
Nodes (12): Implementation reconciliation, Next implementation step, profile(), append_upload(), _cut_cte(), _entity_col(), _name_col(), Snapshot (+4 more)

### Community 62 - "hte.py"
Cohesion: 0.22
Nodes (9): Axis, choose_tau2(), evaluate(), fit_additive(), load_cells(), main(), _predict(), Spec (+1 more)

### Community 63 - "_ledger.py"
Cohesion: 0.13
Nodes (13): Shape, Run time and storage, append_estimates(), _count(), current_estimates(), decisions(), get_estimate(), record_decision() (+5 more)

### Community 64 - "SourceError"
Cohesion: 0.15
Nodes (5): SourceError, _credentials(), _days(), Ga4Sample, HfReczoo

### Community 65 - "_calibration.py"
Cohesion: 0.13
Nodes (14): Analysis, calibrate(), Calibration, correct(), _log(), scorecard(), _sides(), _stratum_order() (+6 more)

### Community 66 - "get_source"
Cohesion: 0.16
Nodes (15): _relations(), render(), run_build(), sql_files(), StepResult, get_source(), test_ctr_baseline_on_warehouse(), _status() (+7 more)

### Community 67 - "hf_reczoo.py"
Cohesion: 0.19
Nodes (4): csv_to_parquet(), extract_members(), gunzip(), _lit()

### Community 68 - "hf_hub.py"
Cohesion: 0.15
Nodes (3): safe_part(), hf_headers(), HfHubSource

### Community 71 - "install_fake_sklift"
Cohesion: 0.31
Nodes (7): Download routes, install_fake_sklift(), fetch_hillstrom(), fetch_lenta(), fetch_megafon(), fetch_x5(), test_sklift_fetch_and_load()

### Community 72 - "FakeBigQuery"
Cohesion: 0.22
Nodes (3): FakeBigQuery, QueryJobConfig, ScalarQueryParameter

### Community 73 - "numpy"
Cohesion: 0.22
Nodes (8): main(), con(), delay(), groups(), quit_curve(), rows(), _spearman(), uplift()

### Community 76 - "Judging ads on cost: does the winner change, and is it stable?"
Cohesion: 0.17
Nodes (11): A cost ranking is as stable as a rate ranking, and shrinkage adds little (Q3), Answer, Cost varies by campaign, by context, and by campaign x context (Q1), Judging ads on cost: does the winner change, and is it stable?, Limits, Method, Not done, Results (+3 more)

### Community 77 - "Delay forecast: zero-so-far days and the horizon (12 Nov 2026)"
Cohesion: 0.17
Nodes (11): Answer, Days with at least one conversion seen, Days with nothing seen yet ("seen so far" = 0), Delay forecast: zero-so-far days and the horizon (12 Nov 2026), Explaining the numbers, Limits, Method, Method choice (+3 more)

### Community 78 - "pandas"
Cohesion: 0.36
Nodes (7): band(), capture(), errors(), load(), main(), pct(), table()

### Community 80 - "fakes.py"
Cohesion: 0.25
Nodes (7): criteo_tsv(), criteo_tsv_gz(), criteo_zip(), test_criteo_fetch_and_load(), handler(), test_criteo_zip_override(), handler()

### Community 81 - "teads.py"
Cohesion: 0.38
Nodes (6): con(), curve(), drivers(), model(), overview(), rows()

### Community 82 - ".run"
Cohesion: 0.39
Nodes (4): _delay_history(), _delay_point(), _delay_share(), _DelayHistory

### Community 83 - "Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Does the engine hold up on a second dataset? GA4 replay (12 Nov 2026), Method, Other limits on this comparison, Scorecard beside Criteo, What the numbers are, and what limits them, What this means for the product

### Community 84 - "Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026)"
Cohesion: 0.25
Nodes (7): Answer, Built version, replayed, Limits, Method, Results, Thin segments: can pooling or coarser ranking make more answers usable, honestly? (12 Nov 2026), What it means for the product

### Community 85 - "_recommend"
Cohesion: 0.38
Nodes (4): Synthesis decision, _recommend(), _segment_key(), Verdict

### Community 86 - "First pass on the public datasets (10 Nov 2026)"
Cohesion: 0.29
Nodes (5): Do we need more ML?, First pass on the public datasets (10 Nov 2026), Gaps, in order, Known issues, What we have

### Community 87 - "What the numbers say"
Cohesion: 0.29
Nodes (7): Attention: people give a short video about 7.5 seconds, whatever its length, Audience groups: differences are real but small, Click prediction baselines, Incrementality: the campaigns worked, and a tree model finds who they worked on, Memorability: pace and format matter, length does not, Purchases: half of conversions land within a day, a quarter take over a week, What the numbers say

### Community 89 - "Architecture"
Cohesion: 0.33
Nodes (6): Architecture, Build runner, Configuration, Layers, Lineage, Source registry

### Community 91 - "Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026)"
Cohesion: 0.33
Nodes (5): Answer, Engine replay: can it answer from export-shaped data and correct itself? (11 Nov 2026), Scorecard, What limits these numbers, What this means for the roadmap

### Community 93 - "Code knowledge graph (graphify)"
Cohesion: 0.50
Nodes (4): Code knowledge graph (graphify), Keep it current, Set up, Use it

## Knowledge Gaps
- **1 isolated node(s):** `adperf`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 640 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Architecture` connect `Architecture` to `README.md`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `SourceError` (e.g. with `CriteoAttribution` and `Ga4Sample`) actually correct?**
  _`SourceError` has 13 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adperf` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.08502415458937199 - nodes in this community are weakly interconnected._
- **Why does `get_settings()` connect `cli.py` to `base.py`, `config.py`, `.__init__`, `conftest.py`, `numpy`, `Settings`, `teads.py`, `http.py`, `cost.py`, `engine/__init__.py`, `.__init__`, `replay_ga4.py`, `warehouse.py`, `hte.py`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Source` (e.g. with `Source registry` and `Settings`) actually correct?**
  _`Source` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06479081821547575 - nodes in this community are weakly interconnected._