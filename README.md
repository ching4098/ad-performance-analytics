# adperf

A local-first warehouse and toolkit for ad performance research. It pulls public ad
datasets, your own ad platform exports, and (later) scraped or self-generated data into one
DuckDB file, then builds tables you can query and model: delivery and cost, conversion and
attribution, attention and skip behaviour, audience segments, rewarded ads in games, and
competitive and creative intelligence.

This is a personal, non-commercial project. Several of the datasets it downloads are
licensed for non-commercial use only (see [Licences](#licences)).

## Why

Most ad analytics lives inside each platform's own dashboard, with its own metric
definitions and its own attribution window. Comparing a Meta campaign with a Google Ads one,
or checking a model against a public benchmark, means exporting CSVs and reconciling them by
hand. adperf keeps every input as an immutable dated file, loads it once, and maps it onto
one schema so the comparison is a SQL query.

## Quickstart

Requires Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # add [models], [hf], [gcp] as needed
cp .env.example .env               # set ADPERF_CONTACT to your email
adperf init

# Your own data
adperf ingest upload ~/Downloads/meta_report.csv --platform meta
adperf ingest upload ~/Downloads/google_ads.csv --platform google_ads

# A public dataset
adperf fetch hf_reczoo -o datasets=avazu_x1
adperf load hf_reczoo

adperf build
adperf query "SELECT platform, sum(spend), sum(clicks) / sum(impressions) AS ctr
              FROM marts.fct_ad_delivery_daily GROUP BY 1"
adperf analyze ctr --dataset avazu_x1
```

Run the tests with `pytest`. They are offline: network calls go through mocked transports
and the fixtures in `tests/fixtures/`.

## Commands

| Command | What it does |
|---|---|
| `adperf init` | Creates `data/raw`, `data/cache` and `data/warehouse.duckdb` |
| `adperf sources list` | Every registered source with route, licence and capabilities |
| `adperf fetch <source> [-o key=value]` | Lands files in `data/raw/<source>/<YYYY-MM-DD>/` |
| `adperf load <source>` | Appends landed Parquet to `raw.*`; files already loaded are skipped by checksum |
| `adperf ingest upload <file> --platform …` | Maps an export to the unified schema, then lands and loads it |
| `adperf build` | Creates `staging.*` views and `marts.*` tables from whatever is loaded |
| `adperf query "<sql>"` | Runs SQL and prints the result |
| `adperf analyze ctr` / `analyze uplift` | Starter baselines: hashed logistic CTR, two-model/S-learner uplift with Qini |

Source options (`-o`): `hf_reczoo datasets=avazu_x1,taobaoad_x1`;
`sklift_uplift datasets=hillstrom,lenta,x5,megafon x5_purchases=false`;
`kuairec|lambda_memorability route=parquet|tree configs=…`;
`criteo_attribution url=…`; `ga4_sample start=2021-01-01 end=2021-01-07 project=…`;
`upload_csv file=… platform=… currency=… mapping=…`.

## Data routes

1. **Public datasets**: CTR logs, uplift experiments, watch-time logs, ad memorability
   studies, an attribution log and the GA4 e-commerce sample. Catalogue in
   [docs/data-sources.md](docs/data-sources.md).
2. **Public APIs**: ad libraries and transparency reports (Phase 2).
3. **Polite scraping**: public pages only, under the rules in
   [docs/scraping-policy.md](docs/scraping-policy.md).
4. **Uploads**: CSV exports from Google Ads, Meta, TikTok and Amazon Ads, in English or
   Japanese. Column mappings live in `src/adperf/mappings/*.yaml`; pass `--mapping my.yaml`
   for anything else.
5. **Self-generated**: your own experiments and simulations (later phases).

## Uploads

`adperf ingest upload` reads UTF-8, UTF-16 (Google Ads "Excel CSV") and Shift-JIS/CP932
files, comma or tab separated. It finds the header row even below report titles, drops
"Total"/"合計" rows, strips thousands separators and currency symbols, and treats `--` as
empty. A currency code in a header such as `Amount spent (JPY)` becomes the row currency;
otherwise it uses a currency column, then `--currency`. Google Ads reports video quartiles
as percentages, so they are converted to counts using video views.

If you upload an export that overlaps an earlier one, the most recently loaded rows win for
each date, platform, account, campaign and ad.

## Scraping and ethics

Short version of [docs/scraping-policy.md](docs/scraping-policy.md): prefer official APIs
and downloads; obey robots.txt; identify the client with a contact address; at most one
request per second per host by default; back off on server errors; stop on 403 or 429; cache
responses; never log in, pass a paywall, solve a CAPTCHA or work around bot protection.
LinkedIn's ad library terms forbid scraping, so it is excluded.

## Licences

Code is MIT (see [LICENSE](LICENSE)). Data keeps its own licence and is never committed;
`data/` is in `.gitignore`.

- Criteo Attribution: CC BY-NC-SA 4.0. Non-commercial, share-alike, attribution required.
- KuaiRec: CC BY-SA 4.0.
- LAMBDA: MIT.
- Avazu and Taobao Ad (via reczoo), Lenta, X5 RetailHero and MegaFon: competition or
  research releases whose terms restrict use to research. Check each before publishing
  anything derived from them.
- GA4 sample: Google's obfuscated BigQuery public dataset; querying it is billed to your
  own GCP project (one day is far below the free tier).

If anything built on this repo ever turns commercial, the NC datasets have to come out
first.

## Layout

```
src/adperf/          config, http client, warehouse, CLI, build runner
src/adperf/sources/  one module per source; all register themselves
src/adperf/mappings/ export column mappings per platform (YAML)
src/adperf/sql/      staging views and mart tables
src/adperf/analysis/ CTR and uplift starters
docs/                architecture, data sources, scraping policy, research, roadmap
tests/               offline tests and fixtures
```

See [docs/architecture.md](docs/architecture.md) for how the layers fit together.
