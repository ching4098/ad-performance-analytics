# Architecture

adperf is a single-machine pipeline. Data moves through five layers, and each layer only
reads from the one before it.

```
ingest ──> raw files ──> raw.* tables ──> staging.* views ──> marts.* tables ──> analysis / serving
(fetch)    data/raw/      (load)          (build)              (build)            (analyze, query)
```

## Layers

**Ingest.** A source's `fetch(dest_dir)` downloads or produces files into
`data/raw/<source>/<YYYY-MM-DD>/`. Every network call goes through `adperf.http.PoliteClient`
(rate limit, backoff, robots.txt in scrape mode, cache). Archives are unpacked and CSV/TSV is
converted to Parquet with DuckDB; the original archive stays next to the Parquet.

**Raw files.** Immutable once written. A new fetch on another day writes a new dated
folder; nothing is edited in place. Landed Parquet is named `<table>[__<part>].parquet`,
for example `reczoo_avazu_x1__train.parquet` or `ga4_events__20210131.parquet`.

**Raw tables** (`raw.*`). `load` appends each file to `raw.<table>` with three metadata
columns: `_part` (the part after `__`), `_source_file` and `_loaded_at`. Raw tables keep the
source's own column names and types. If a later dump adds a column, the table gains it;
earlier rows get NULL.

**Staging** (`staging.stg_*`). One SQL file per dataset in `src/adperf/sql/staging/`:
renames, casts, label/treatment coding and dedup. Staging objects are views, so they cost
nothing to rebuild.

**Marts** (`marts.fct_*`). Cross-source tables in `src/adperf/sql/marts/`:

| Mart | Grain | Built from |
|---|---|---|
| `fct_ad_delivery_daily` | date × platform × account × campaign × ad × currency | uploads |
| `fct_ctr_events` (view) | one ad impression: dataset, split, label, features map. A view, not a table: Avazu_x1 alone is about 40M rows and the staging views are cheap scans | Avazu_x1, TaobaoAd_x1 |
| `fct_uplift` | unit × outcome: treatment arm, treatment flag, outcome value | Hillstrom, Lenta, X5, Criteo Uplift |

**Analysis and serving.** `src/adperf/analysis/` reads marts and staging views. Notebooks
should import from there instead of carrying their own logic.

## Build runner

`adperf build` runs every staging file, then every mart file, in alphabetical order. A file
can declare what it needs in its first lines:

```sql
-- requires: raw.reczoo_avazu_x1
-- requires_any: staging.stg_ctr_avazu_x1, staging.stg_ctr_taobaoad_x1
```

A file whose `requires` are missing is skipped. With `requires_any`, the placeholder
`{{ union_all }}` becomes `SELECT * FROM a UNION ALL BY NAME SELECT * FROM b` over the
relations that exist, so a mart works with whichever datasets you have loaded. A failing
file is reported and the rest still run; the command exits non-zero.

## Source registry

Each source is a class in `src/adperf/sources/` that subclasses `Source` and is decorated
with `@register`. It declares:

- `name`: CLI identifier and landing folder name;
- `licence`: shown by `adperf sources list`;
- `capabilities`: a subset of delivery_cost, conversion_attribution, attention_skip,
  audience_segmentation, rewarded_games, competitive_creative;
- `route`: public_dataset, public_api, scrape, upload or self_generated;
- `fetch(dest_dir) -> list[Path]` and, if the default is not enough,
  `load(con, files)`.

Options from `-o key=value` are passed to the constructor as keyword arguments. Adding a
source means one module, one import line in `sources/__init__.py`, and its staging SQL.

## Lineage

`main._load_log` has one row per loaded file: source, table, file path, row count, SHA-256
checksum and load time, with `(table_name, checksum)` as primary key. A load and its log
row commit in one transaction, and a file whose checksum is already logged for that table
is skipped, so `adperf load` can be re-run safely. Each raw row also carries
`_source_file` and `_loaded_at`, so any mart row can be traced back to a landed file and,
through the dated folder, to the fetch that produced it.

## Configuration

`adperf.config.Settings` reads `ADPERF_*` variables and `.env`: data directory, warehouse
path, contact address and user agent, rate limit, retries and backoff, cache TTL,
Hugging Face token and GCP project. See `.env.example`.
