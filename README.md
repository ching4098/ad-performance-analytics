# adperf

adperf is a local-first tool for people who run paid ads and want answers they can check. You upload the CSV exports from Google Ads, Meta, TikTok or Amazon Ads. adperf forecasts where each campaign's conversions will land once late ones arrive, compares segments inside a campaign, flags what changed, and writes a short brief of recommendations. It logs every answer and scores it later against what happened. Your data stays in one DuckDB file on your machine.

## Three ways to use it

All three read the same data and the same engine. Pick the one that fits the moment.

### Desktop app

![The adperf desktop app showing campaign forecasts](docs/media/desktop.gif)

Use the desktop app (Tauri, Windows and macOS) to look through your campaigns, read the brief, and drop in an export. It has one screen per question and shows plain-language reasons for each number.

### Terminal UI

![The adperf terminal interface](docs/media/tui.gif)

Run `adperf` with no arguments to open the terminal interface. Use it when you want the same screens as the app without leaving the terminal. It works with the keyboard or the mouse, and `?` lists the keys.

### Script commands

![Script commands printing a forecast and a brief](docs/media/script-commands.gif)

Run `adperf <command>` for a one-off answer in a shell or a script. The front binary passes the arguments to the Python engine, `adperf-engine`. Add `--json` for the versioned machine-readable answer.

Demo data: Anderson, Anthony (2024). Multi-Region Marketing Mix Modelling (MMM) Dataset for Several eCommerce Brands. figshare. CC BY 4.0. https://doi.org/10.6084/m9.figshare.25314841.v3

## Quickstart

You need Python 3.12 or later, git, graphify (`uv tool install "graphifyy[sql]"`) and a Rust toolchain with `cargo`. There is no packaged release yet, so you build from a checkout.

1. Clone the repository and create a virtual environment in it.

   ```sh
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
   pip install -e ".[dev]"
   ```

2. Run the setup script from the main checkout, not from a worktree.

   ```sh
   sh scripts/setup-dev.sh          # Windows: scripts\setup-dev.ps1
   ```

   `pip install -e .` puts `adperf-engine` in `.venv`. The script builds the front binary and copies it into `.venv` as `adperf`. See [CONTRIBUTING.md](CONTRIBUTING.md) to do that step by hand.

3. Upload an export. `--known-at` is the day you took the export.

   ```sh
   adperf ingest upload ~/Downloads/meta_report.csv --platform meta --known-at 2026-11-20
   ```

   adperf shows how it reads the file, asks once, then appends it to `data/ledger.duckdb`. Platforms are `google_ads`, `meta`, `tiktok`, `amazon` and `generic`.

4. See a forecast.

   ```sh
   adperf capabilities     # what your data supports, and what to upload for more
   adperf run              # forecasts, segment answers and recommendations
   adperf brief            # the day's top recommendations
   adperf changes          # what moved against the period before
   ```

   Run `adperf` alone to see the same answers in the terminal interface. Until setup-dev has placed the front binary, call `adperf-engine` for any command above.

To run the desktop app from source, install Node 22 and pnpm, then run `pnpm install` and `pnpm tauri dev` in `app/`. The app finds `adperf-engine` in the nearest `.venv`. See [app/README.md](app/README.md).

### More script commands

| Command | What it does |
|---|---|
| `adperf explain <estimate_id>` | Explains one logged answer in plain language |
| `adperf track-record` | Scores earlier forecasts against what happened |
| `adperf recommend approve <id>`, `adperf recommend reject <id>` | Records a decision on a recommendation |
| `adperf version` | Prints the engine and contract versions |
| `adperf service status`, `adperf service stop` | Checks or stops the local service |

`--as-of DAY` answers as the engine would have on that day. `adperf-engine --help` lists every command and option. The research commands are in the [warehouse section](#the-research-warehouse).

## How it works

One local engine service owns the data. The desktop app, the terminal interface and the script commands are clients of it. A Rust front binary owns the name `adperf`: with no arguments it opens the terminal interface, and with arguments it hands them to `adperf-engine`.

- The engine forecasts conversions by day 7 and by day 30, with an 80% range, so a recent day is not undercounted. It compares segments only inside one campaign.
- Only the service writes to the ledger, through one queue. Reads never wait. A second `adperf-engine serve` exits.
- Every client speaks one versioned JSON contract, [docs/contract/v1.schema.json](docs/contract/v1.schema.json). The engine writes the sentences, so no client can overstate a result.
- Every answer and every decision goes into the ledger. `adperf track-record` scores them later.

Read the [system diagram](docs/design/architecture.html) (open it in a browser) or the [published copy](https://claude.ai/artifact/Q3DpDMiHbxNW4AiUr5H9Md). Design notes: [interface](docs/design/interface.md), [terminal interface](docs/design/tui.md), [service](docs/design/service.md), [engine](docs/design/engine-core.md) and [layers](docs/architecture.md). The tests replayed each engine claim on public data, and [docs/findings/](docs/findings/) holds the numbers.

## The research warehouse

A second file, `data/warehouse.duckdb`, holds public ad datasets. They are the test bed: the engine's claims were replayed on them before they shipped. Product commands open only the ledger, and research commands open only the warehouse, so neither blocks the other.

The repo holds no data. Each collaborator downloads from the original hosts:

```sh
cp .env.example .env                # set ADPERF_CONTACT to your email
adperf init
adperf fetch criteo_attribution
adperf load criteo_attribution
adperf build                        # staging views and marts
adperf query "SELECT count(*) FROM raw.criteo_attribution"
```

| Command | What it does |
|---|---|
| `adperf sources list` | Lists every source with route, licence and capabilities |
| `adperf fetch <source> [-o key=value]` | Lands files in `data/raw/<source>/<YYYY-MM-DD>/` |
| `adperf load <source>...` | Appends the landed Parquet to `raw.*` tables |
| `adperf build` | Creates `staging.*` views and `marts.*` tables from what is loaded |
| `adperf query "<sql>"` | Runs your SQL as written and prints the result. The warehouse opens read-only, but the SQL can still read and write local files (`read_csv`, `COPY ... TO`) |
| `adperf analyze ctr`, `adperf analyze uplift` | Click-rate and uplift baselines (uplift needs `pip install -e ".[models]"`) |
| `adperf secret set <name>` | Stores an API token in the OS credential store |

[docs/data-sources.md](docs/data-sources.md) lists each source, its size, its licence and its options. The first full download needs about 20 GB of disk. Scripts in `scripts/` replay the engine on these datasets. Each file in `docs/findings/` names the script that reproduces it, and [docs/findings/2026-11-first-pass.md](docs/findings/2026-11-first-pass.md) has the full download sequence. Three kinds of source need something only you can supply: a Teads file, a Google Cloud project for the GA4 and GA360 samples, and a Meta Ad Library token. Scraping follows [docs/scraping-policy.md](docs/scraping-policy.md).

## Licences

Code is MIT (see [LICENSE](LICENSE)). Data keeps its own licence and is never committed. `data/` is in `.gitignore`. This is a personal, non-commercial project. If anything built on it turns commercial, the non-commercial datasets must come out first.

- Criteo Attribution and Criteo Uplift: CC BY-NC-SA 4.0. Non-commercial, share-alike, attribution required.
- KuaiRec: CC BY-SA 4.0.
- LAMBDA: CC BY-NC 4.0, non-commercial.
- Conjura MMM (the demo data): CC BY 4.0. Anderson (2024), https://doi.org/10.6084/m9.figshare.25314841.v3.
- Open Bandit: CC BY 4.0.
- Upworthy Research Archive (Cornell): CC BY 4.0. Cite Matias, Munger, Le Quere and Ebersole (2021), Scientific Data, https://doi.org/10.1038/s41597-021-00934-7. `adperf fetch upworthy` leaves out the confirmatory set unless you pass `-o sets=confirmatory -o confirmatory=true`.
- Avazu and Taobao Ad (via reczoo), Lenta and X5 RetailHero: research releases. Check each licence before you publish anything derived from them.
- GA4 and GA360 samples: Google's obfuscated BigQuery public datasets. Queries bill to your own Google Cloud project.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). It covers setup, starting work in a worktree, the checks, the secret scan and how to record the GIFs above.
