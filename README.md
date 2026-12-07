# adperf

A local-first tool that answers questions about your ad performance and checks its own
answers. You upload ad platform exports. adperf forecasts where each campaign will land
once late conversions arrive, compares segments inside a campaign, flags what changed, and
writes a short brief of recommendations. Every answer is logged, and each is scored later
against what happened. Your uploads and everything the engine logs live in one DuckDB file on
your machine, `data/ledger.duckdb`.

A second file, `data/warehouse.duckdb`, holds public ad datasets. Product commands (`ingest
upload`, `run`, `brief`, `changes`, `explain`, `track-record`, `capabilities`, `recommend`)
open only the ledger. Research commands (`fetch`, `load`, `build`, `query`, `analyze`) open
only the warehouse. Neither file blocks the other.

The warehouse They are the test bed: the engine's
claims were replayed on them before they shipped (see
[How the engine answers](#how-the-engine-answers)).

This is a personal, non-commercial project. Several of the datasets it downloads are
licensed for non-commercial use only (see [Licences](#licences)).

## Why

Most ad analytics lives inside each platform's own dashboard, with its own metric
definitions and its own attribution window. Comparing a Meta campaign with a Google Ads one,
or checking a model against a public benchmark, means exporting CSVs and reconciling them by
hand. adperf keeps every input as an immutable dated file, loads it once, and maps it onto
one schema so the comparison is a SQL query. On top of that schema, the engine answers
the questions a dashboard leaves to you and logs each answer so it can be scored.

## Quickstart

Requires Python 3.12+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # add [models], [hf], [gcp] as needed
cp .env.example .env               # set ADPERF_CONTACT to your email
adperf init

# Your own data. --known-at is the day the export was taken.
adperf ingest upload ~/Downloads/meta_report.csv --platform meta --known-at 2026-11-20
adperf ingest upload ~/Downloads/google_ads.csv --platform google_ads

adperf capabilities                # what the data supports, and what to upload for more
adperf run                         # answer, log, and list recommendations
adperf brief                       # the day's top recommendations
adperf changes                     # what moved against the period before

# A public dataset and the SQL layer
adperf fetch hf_reczoo -o datasets=avazu_x1
adperf load hf_reczoo
adperf build
adperf query "SELECT platform, sum(spend), sum(clicks) / sum(impressions) AS ctr
              FROM marts.fct_ad_delivery_daily GROUP BY 1"
adperf analyze ctr --dataset avazu_x1
```

`adperf` with no arguments opens the terminal interface. Every command above is a script command: `adperf` hands the arguments to the Python engine, whose own program is `adperf-engine`, and prints what it prints. `pip install -e .` installs `adperf-engine`. The front binary that owns the name `adperf` is built from `app/`; `scripts/setup-dev` places it, and [CONTRIBUTING.md](CONTRIBUTING.md) says how. Until it is placed, call `adperf-engine` for the same commands.

Run the tests with `pytest`. They are offline: network calls go through mocked transports
and the fixtures in `tests/fixtures/`.

## Pull the public data

The repo holds no data. It is too big for GitHub and several datasets forbid
redistribution, so every collaborator downloads their own copy from the original hosts.
This is the exact sequence used for the first pass in
[docs/findings/2026-11-first-pass.md](docs/findings/2026-11-first-pass.md).

You need about 20 GB of free disk (8 GB of downloads, 11 GB for the warehouse), 8 GB of RAM,
and Python 3.12+. Downloads take a few minutes each on a fast connection. Set
`ADPERF_CONTACT` in `.env` first, because it goes into the User-Agent header.

```bash
pip install -e ".[models]"          # scikit-uplift is needed for the uplift datasets
adperf init

# 1. Fetch. These can run at the same time.
adperf fetch criteo_attribution     # 650 MB, CC BY-NC-SA 4.0
adperf fetch hf_reczoo              # Avazu + TaobaoAd, 6 GB after unzipping
adperf fetch kuairec                # 620 MB
adperf fetch lambda_memorability    # 2.5 MB
adperf fetch criteo_uplift          # 300 MB, CC BY-NC-SA 4.0
adperf fetch open_bandit            # 1.2 GB download, 12 MB kept, CC BY 4.0
adperf fetch upworthy               # 28 MB, exploratory + holdout headline tests, CC BY 4.0

# 2. Uplift datasets. Run this one alone and skip X5, which needs more than 8 GB of RAM.
adperf fetch sklift_uplift -o datasets=hillstrom,lenta

# 3. Load into DuckDB. Sources load sequentially: DuckDB allows a single writer.
adperf load sklift_uplift lambda_memorability criteo_attribution criteo_uplift open_bandit \
            kuairec hf_reczoo upworthy

# 4. Build staging views and marts
adperf build

# 5. Check
adperf query "SELECT dataset, split, count(*) FROM marts.fct_ctr_events GROUP BY 1, 2"
```

After this, `adperf build` skips three things because their inputs are not loaded:
`stg_ga4_events` (needs a GCP project, see `ga4_sample`), `stg_uplift_x5`, and
`stg_upload_delivery` plus `fct_ad_delivery_daily` (these need one of your own ad platform
exports via `adperf ingest upload`). That is expected.

Row counts you should see: Criteo 16,468,027; Avazu 40,428,967; TaobaoAd 25,029,426;
KuaiRec interactions 17,207,376 (staging); Hillstrom 64,000; Lenta 687,029;
LAMBDA 2,183; Criteo Uplift 13,979,592; Open Bandit 2,691,861; Upworthy packages 45,266
(22,666 exploratory, 22,600 holdout).

Then reproduce the findings:

```bash
python scripts/first_pass.py criteo     # also: kuairec, taobao, lambda
python scripts/research.py delay        # also: quit, uplift, groups
python scripts/upworthy_creative.py     # creative spread and winners in the Upworthy tests
python scripts/delay_model.py
adperf analyze uplift --dataset hillstrom --outcome visit
adperf analyze ctr --dataset avazu_x1
```

### Sources that need you first

These three need a file, a login or a token that only you can provide.

**Teads watch time** (3M video-ad impressions with seconds played). Teads gives the file
out through a form, so download it yourself: Teads' `dataset.csv.gz`, or the Kaggle copy
[Video Ads Engagement Dataset](https://www.kaggle.com/datasets/karnikakapoor/video-ads-engagement-dataset/data)
(`archive.zip`, needs a free Kaggle account). Keep it out of the repo, then:

```bash
adperf fetch teads_watchtime -o file=path/to/archive.zip
adperf load teads_watchtime && adperf build
python scripts/teads.py overview        # also: curve, drivers, model
```

You should see 3,000,000 rows.

**GA4 sample** (Google's demo store, BigQuery). Needs a Google Cloud project. A sandbox
project with no billing account is enough: three months scan about 3.3 GB against a free
1 TiB a month. Install the Google Cloud CLI, run `gcloud auth login`, then:

```bash
pip install -e ".[gcp]"
adperf fetch ga4_sample -o start=2020-11-01 -o end=2021-01-31 -o project=<your-project-id>
adperf load ga4_sample && adperf build
```

If you have no application-default credentials, the source borrows a one-hour token from
your `gcloud` login. The full range takes about 40 minutes; rerun the same command to
resume, since days already landed are skipped.

**Meta Ad Library.** Needs a Meta account that has finished the Ad Library setup at
facebook.com/ads/library/api, including identity confirmation. Coverage is ads of any kind
shown in the EU or UK, and political or issue ads anywhere. Ordinary ads shown only in
Japan are not in it. Store the token (see below), then:

```bash
adperf fetch meta_ad_library -o countries=DE,FR -o terms=sale -o pages=5
adperf load meta_ad_library
```

### Tokens

Tokens never go in `.env`, the repo or a URL. `adperf secret` keeps them in the OS
credential store (Windows Credential Manager, macOS Keychain or the Linux Secret
Service):

```bash
pip install -e ".[secrets]"
adperf secret set meta-token     # paste at the prompt, or pipe it on stdin
adperf secret status             # shows whether it is set, never the value
adperf secret delete meta-token
```

Run `set` again to replace an expired token. An environment variable
(`ADPERF_META_TOKEN`) overrides the stored one for a single shell.

Things that go wrong:

- **Killed or out of memory.** The X5 fetch and `adperf analyze ctr --dataset taobaoad_x1`
  with a large `--limit` both exceeded 7 GB. Keep `--limit` at or below 100000 on a small
  machine.
- **"Could not set lock on file".** Another `adperf` process has the file open. Product
  commands use `data/ledger.duckdb` and research commands use `data/warehouse.duckdb`, so
  only two commands on the same side can collide. Wait for it to finish, or open the file
  read-only from Python with `duckdb.connect(path, read_only=True)` when nothing holds it
  read-write.
- **"open in another process; close it once so the ledger can be moved".** You upgraded
  from a version that kept your uploads in `warehouse.duckdb` and something holds that
  file. Close it, then run any product command once. The move happens on that first run.
- **A source 404s.** Hosts move files. The Criteo download once did. Override with
  `-o url=...` and open an issue with the new address.
- **Saving disk.** Once a source is loaded, `data/raw/<source>/` can be deleted. A reload
  would need the fetch again.

## Commands

Answers from your own exports:

| Command | What it does |
|---|---|
| `adperf ingest upload <file> [--platform …] [--currency …] [--mapping my.yaml] [--known-at YYYY-MM-DD] [--dimension name=Header] [--yes] [--json]` | Shows how the export is read (column mapping, breakdown, quality issues), asks once, then appends it to the ledger. `--yes` skips the question; with no terminal and no `--yes` it only previews and exits 2. `--json` without `--yes` prints the preview only. `--platform` is `google_ads`, `meta`, `tiktok`, `amazon` or `generic`. `--known-at` is the day the export was taken, default today. `--dimension` names a segment column, for example `age="Age"`, and can repeat |
| `adperf capabilities [--as-of DAY] [--json]` | What the uploaded data supports, and what to upload for the rest |
| `adperf run [--as-of DAY] [--show N] [--json]` | Answers everything the data supports, logs each answer, and lists recommendations |
| `adperf explain <estimate_id> [--json]` | Explains one logged answer in plain language |
| `adperf brief [--as-of DAY] [--limit N] [--json]` | The day's recommendations, best first, and how approved ones turned out. `--limit` defaults to 5, and the rest are counted |
| `adperf recommend approve <id> [--note …]`, `adperf recommend reject <id> [--note …]` | Records a decision on a recommendation from the latest run |
| `adperf changes [--since DAY] [--as-of DAY] [--show N] [--json]` | What changed against the period before, whether it is real, and where it came from. Default period: the last 7 days |
| `adperf track-record [--as-of DAY] [--json]` | How earlier forecasts did once their outcome was known, with a label for whether the ranges hold their promise |
| `adperf version [--json]` | The engine version, the contract version and the analyses the engine runs |
| `adperf serve` | Runs the local service: one process owns the ledger and answers over `127.0.0.1` with a bearer token ([docs/design/service.md](docs/design/service.md)). A second `serve` refuses. It exits after 10 idle minutes (`ADPERF_SERVICE_IDLE_SECONDS`) |
| `adperf service status [--json]`, `adperf service stop` | Says whether the service answers and which version; stops it after its queued writes |

`--as-of DAY` answers as the engine would have on that day, using only uploads known by then.

`--json` prints the versioned contract instead of text: one envelope `{contract, command, as_of, data}`
with no nulls, checked against [docs/contract/v1.schema.json](docs/contract/v1.schema.json). The text
output is drawn from the same payload, so the two never disagree. `run --json` carries every campaign
total and the first `--show` claims of each group; the group `count` is the full size. See
[docs/design/contract.md](docs/design/contract.md).

Warehouse and public data:

| Command | What it does |
|---|---|
| `adperf init` | Creates `data/raw`, `data/cache` and `data/warehouse.duckdb`. The ledger, `data/ledger.duckdb`, is created by the first product command |
| `adperf sources list` | Every registered source with route, licence and capabilities |
| `adperf fetch <source> [-o key=value]` | Lands files in `data/raw/<source>/<YYYY-MM-DD>/` |
| `adperf load <source>...` | Appends landed Parquet to `raw.*` for one or more sources, loaded sequentially; files already loaded are skipped by checksum |
| `adperf build` | Creates `staging.*` views and `marts.*` tables from whatever is loaded |
| `adperf query "<sql>" [--max-rows N]` | Runs SQL and prints the result. Default 50 rows |
| `adperf analyze ctr` / `analyze uplift` | Starter baselines: hashed logistic CTR, two-model/S-learner uplift with Qini |
| `adperf secret set <name>`, `secret status`, `secret delete <name>` | API tokens in the OS credential store (see [Tokens](#tokens)) |

Research scripts replay the engine on the public datasets. They are not script commands. Run
them as `python scripts/<name>.py`. Each findings file in `docs/findings/` names the script
that reproduces it. The scripts are `first_pass`, `research`, `delay_model`,
`delay_horizons`, `replay_criteo`, `replay_ga4`, `calibration_bakeoff`, `segment_defaults`,
`thin_segments`, `cost`, `changes`, `brief_eval`, `brief_simulate`, `hte`, `teads` and `ga4`.

Source options (`-o`): `hf_reczoo datasets=avazu_x1,taobaoad_x1`;
`sklift_uplift datasets=hillstrom,lenta,x5 x5_purchases=false`;
`kuairec|lambda_memorability route=parquet|tree configs=…`;
`criteo_attribution url=…`; `ga4_sample start=2021-01-01 end=2021-01-07 project=…`;
`upload_csv file=… platform=… currency=… mapping=…`.

## How the engine answers

The engine is built to say less rather than say something wrong. Each part below was
tested on replays of public data before it shipped, and each findings file holds the
numbers.

1. **Delay-corrected totals first.** Conversions arrive days after the click, so "seen so
   far" undercounts recent days. `adperf run` prints each campaign's expected total, with
   an 80% range, ahead of everything else. The total's volume-weighted error is 6.0%
   against 18.6% for "seen so far" on Criteo, and 7.7% against 13.7% on GA4. See
   [campaign totals](docs/findings/2026-11-campaign-totals.md).
2. **Two horizons.** The engine forecasts conversions by day 7 (the early forecast) and by
   day 30. They have separate track records. The 30-day forecast needs the same dates
   uploaded again at least 30 days after delivery, and it was weak on GA4. See
   [two horizons](docs/findings/2026-11-two-horizons.md) and
   [delay horizons](docs/findings/2026-11-delay-horizons.md).
3. **Segment answers stay inside one campaign.** The engine compares segments within a
   campaign, never campaigns against each other. It ranks on click rate when the export has
   impressions, and shows cost per conversion only from 40 conversions in a cell. Most
   answers are too thin to act on, and the engine says so. See
   [segment defaults](docs/findings/2026-11-segment-defaults.md),
   [thin segments](docs/findings/2026-11-thin-segments.md) and
   [cost](docs/findings/2026-11-cost.md).
4. **The brief.** `adperf brief` shows at most five recommendations, ordered by the low end
   of their expected gain, and counts the rest. On Criteo the favoured segment did better
   the next week for 96.7% of the top five, against 85.5% for the full list. See
   [brief and follow-up](docs/findings/2026-11-brief-and-follow-up.md).
5. **Change detection.** `adperf changes` calls a campaign's move a real shift, within
   normal variation, or too early, using delay-corrected totals. Two halves of the same
   fortnight are flagged as different 7.5% of the time on Criteo and 6.6% on GA4. Real
   shifts are found about half the time on Criteo. See
   [change detection](docs/findings/2026-11-change-detection.md).
6. **The track record.** `adperf track-record` scores earlier forecasts against what
   happened, and calibration uses those scores to widen or narrow later ranges. Where
   coverage still misses 75% to 85%, the findings name the failed checks. See
   [calibration](docs/findings/2026-11-calibration.md) and
   [engine replay](docs/findings/2026-11-engine-replay.md).

The engine design is in [docs/design/engine-core.md](docs/design/engine-core.md). How a
person is meant to use it is in [docs/design/workflows.md](docs/design/workflows.md) and
[docs/design/interface.md](docs/design/interface.md). The interface contract (a local
service) is designed but not built; `--json` output is built.

## Data routes

Four routes feed the warehouse.

1. **Public datasets**: CTR logs, uplift experiments, watch-time logs, ad memorability
   studies, an attribution log and the GA4 e-commerce sample. Catalogue in
   [docs/data-sources.md](docs/data-sources.md).
2. **Public APIs**: ad libraries and transparency reports (the `meta_ad_library` source).
3. **Polite scraping**: public pages only, under the rules in
   [docs/scraping-policy.md](docs/scraping-policy.md).
4. **Uploads**: CSV exports from Google Ads, Meta, TikTok and Amazon Ads, in English or
   Japanese. Column mappings live in `src/adperf/mappings/*.yaml`; pass `--mapping my.yaml`
   for anything else.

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
- Upworthy Research Archive (Cornell): CC BY 4.0. Cite Matias, Munger, Le Quere and
  Ebersole (2021), Scientific Data, https://doi.org/10.1038/s41597-021-00934-7. The confirmatory set is
  meant for researchers whose analysis plans were peer reviewed; `adperf fetch upworthy`
  leaves it out unless you pass `-o sets=confirmatory -o confirmatory=true`.
- LAMBDA: CC BY-NC 4.0 (non-commercial).
- Avazu and Taobao Ad (via reczoo), Lenta and X5 RetailHero: competition or
  research releases whose terms restrict use to research. Check each before publishing
  anything derived from them.
- GA4 sample: Google's obfuscated BigQuery public dataset; querying it is billed to your
  own GCP project (one day is far below the free tier).

If anything built on this repo ever turns commercial, the NC datasets have to come out
first.

## Layout

```
src/adperf/          config, http client, warehouse, ledger, script commands, build runner
src/adperf/engine/   forecasts, calibration, brief, change detection, ledger
src/adperf/service/  the local service: loopback HTTP, job queue, events
src/adperf/sources/  one module per source; all register themselves
src/adperf/mappings/ export column mappings per platform (YAML)
src/adperf/sql/      staging views and mart tables
src/adperf/analysis/ CTR and uplift starters
scripts/             research replays that produce the findings
docs/                architecture, design, findings, data sources, scraping policy, roadmap
tests/               offline tests and fixtures
```

See [docs/architecture.md](docs/architecture.md) for how the layers fit together.

## Development

Run `scripts/check.ps1` (Windows) or `scripts/check.sh` before every commit. It runs every quick check in order and stops at the first failure; add `-Full` / `--full` for the whole pytest suite and `cargo test`. CI's Python job runs the same script with `--python-only --full`.

The Python gates it runs are:

```bash
ruff check .
ruff format --check .
mypy
pytest
```

The tests are offline. `tests/test_types.py` also runs mypy over `adperf.engine` with
every test run.

### No comments in code

Code under `src/`, `tests/` and `scripts/` carries no comments and no docstrings;
`tests/test_no_comments.py` fails on any. The only exceptions are bare tool directives
(`# type: ignore[code]`, `# noqa: CODE`), the docstrings of script commands (they are the
`--help` text) and the `-- requires:` header lines the SQL build reads.

Comments go stale, nobody enforces them, and they give the next agent somewhere to justify a
quick fix instead of making it. So put each kind of note in the place that does hold:

- A rule the code must keep: a name, a type, an assert or a test.
- What a command does: its `--help` text.
- Why something was chosen, and what the data showed: `docs/` (findings, design, data
  sources), which is free text and is meant to track the research.

### Run the tests in Docker

The engine and `adperf-engine serve` run in a container built from
`docker/engine.Dockerfile` (Python 3.12 slim, installed with uv, non-root user, no secrets).
Nothing is mounted from the host, so `data/` is never touched; the ledger the smoke test
builds lives in a tmpfs that disappears with the container.

```bash
docker compose run --rm test
docker compose run --rm serve-smoke
```

`test` runs `ruff check`, `ruff format --check`, `mypy src` and the full `pytest`, and exits
non-zero on any failure. `serve-smoke` builds a ledger from the synthetic test fixtures, starts
`adperf-engine serve`, reads `service.json`, calls `hello`, `home`, `readiness`, `track-record` and
`jobs` with the token, checks each answer is a valid contract envelope, and stops the service
through `adperf-engine service stop`. `scripts/docker-test.sh` builds and runs both. After a source
change, run `docker compose build` first so the image carries it.

GitHub Actions (`.github/workflows/ci.yml`) runs the same four steps on every pull request
and on pushes to `main`, on Python 3.12 and 3.15, plus a `docker engine` job that runs the two compose
services. Dependabot (`.github/dependabot.yml`) opens weekly updates for pip dependencies and for the actions the workflow uses.

## Code knowledge graph (graphify)

To contribute, read [CONTRIBUTING.md](CONTRIBUTING.md) first. It covers one-time setup,
starting work and the secret scan.

`graphify-out/graph.json` is a map of the code: every module, class, function and SQL
model, and how they call and depend on each other. Use it to find your way around before
reading files, and keep it current when you change code. `graphify-out/GRAPH_REPORT.md`
summarises it: the most connected parts and the clusters they form.

### Set up

```bash
uv tool install "graphifyy[sql]"     # the [sql] extra is needed for the staging and mart SQL
graphify update .                    # builds graph.json, GRAPH_REPORT.md and graph.html
```

Open `graphify-out/graph.html` in a browser to explore the graph visually. It is rebuilt
locally and not committed.

### Use it

```bash
graphify query "how does a source get loaded into the warehouse"
graphify explain "PoliteClient"         # a node and its neighbours
graphify path "get_source()" "load_parquet()"   # how two things connect
graphify affected "Settings"            # what a change to Settings could break
graphify god-nodes                      # the most connected parts
```

Names shared by several files (every source has a `fetch`) give exit code 3 and a list of
matches. Repeat the command with the node ID it prints, or a more specific name.

If you work with Claude Code, `CLAUDE.md` and `.claude/settings.json` already tell it to
query the graph before searching files, and to rebuild it after code changes.

### Keep it current

- **After changing code** (Python, SQL, config), run `graphify update .`. It reads code
  structure only, needs no API key and takes a few seconds. The graph is not committed:
  `scripts/setup-dev` installs git hooks that rebuild it, and `scripts/start-work` builds it
  in each new worktree. See [CONTRIBUTING.md](CONTRIBUTING.md).
- **After adding knowledge** (a findings file in `docs/findings/`, a research note, a new
  data source's documentation), the code-only update does not read Markdown. Run
  `/graphify --update` in Claude Code, or `graphify extract .` with an LLM key set, to add
  the documents to the graph. This calls an LLM and costs tokens.
- Local build state (`graphify-out/cache`, `manifest.json`, `.graphify_*`) holds
  machine-specific timestamps and stays out of git.
