# Contributing

This guide covers one-time setup, starting a unit of work, the graphify hooks, and the local secret scan.

## Set up once

Run the setup script from the main checkout, not from a worktree.

```powershell
scripts\setup-dev.ps1
```

```sh
sh scripts/setup-dev.sh
```

You need git and graphify. Install graphify with `uv tool install "graphifyy[sql]"`.

The script installs the graphify git hooks, builds the graph once, and prints the hook status. You can run it again at any time. It changes nothing the second time, and it refuses to run inside a linked worktree.

## Get `adperf` in a checkout

The name `adperf` belongs to the Rust front binary. With no arguments it opens the terminal interface, and every other argument list goes unchanged to the Python engine, whose console script is `adperf-engine`.

`pip install -e .` installs `adperf-engine` into `.venv`. `setup-dev` then builds the front binary in release mode and copies it to `.venv/Scripts/adperf.exe` (`.venv/bin/adperf` off Windows), over any stale `adperf` an older install left there. It needs `.venv` and `cargo`, and it skips the copy when the file is already identical. To do it by hand:

```sh
cd app && cargo build --release -p adperf-tui --bin adperf
```

Then copy `app/target/release/adperf` (`adperf.exe` on Windows) into `.venv/Scripts` or `.venv/bin`. The front binary finds `adperf-engine` beside itself first, so the two belong in one folder. Reinstall the engine with `pip install -e .` after pulling a change to `pyproject.toml`.

## Words

Do not write the old three-letter name for a command-line program. A command a program runs is a "script command". The full-screen program is the "terminal interface". `tests/test_no_cli_word.py` fails on the word and holds the allowlist of third-party names.

## Start work

Start every unit of work with one command. Replace `<name>` with the branch name.

```powershell
scripts\start-work.ps1 <name>
```

```sh
sh scripts/start-work.sh <name>
```

The script fetches, creates the worktree `.claude/worktrees/<name>` on a new branch `<name>` from `origin/main`, and builds the graph there. It stops if the branch or the path already exists. It never reuses either.

## The graph is a build artifact

`graphify-out/` is git-ignored. The graph records the commit it was built from, so a committed copy is always one commit behind and adds a large diff to every pull request. Each checkout builds its own.

If `graphify-out/graph.json` is missing, run `graphify update .`.

## What the hooks run

`graphify hook install` adds four hooks in the main checkout: post-commit, post-checkout, post-merge and post-rewrite. Each rebuilds the graph with `PYTHONHASHSEED=0`, so two builds of the same tree match byte for byte.

The hooks exit early inside a linked worktree. That is why `start-work` builds the graph itself. After a code change in a worktree, run `graphify update .` yourself.

To skip the hooks for one command, set `GRAPHIFY_SKIP_HOOK=1`:

```sh
GRAPHIFY_SKIP_HOOK=1 git commit -m "message"
```

`scripts/check.ps1` and `scripts/check.sh` print a warning, and still pass, when the hooks are not installed.

## Run the secret scan locally

CI scans the full git history with gitleaks 8.30.1 (`.github/workflows/security.yml`). To run the same scan, install gitleaks 8.30.1 from the [releases page](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1), then run this from the repository root:

```sh
gitleaks git . --redact --config .gitleaks.toml
```

The scan exits non-zero when it finds a secret. `.gitleaks.toml` extends the default rules and allows only two test placeholders in `tests/test_local_sources.py`. Do not add a real credential to a test, even a revoked one.

## Run the checks

```powershell
scripts\check.ps1
```

```sh
sh scripts/check.sh
```

Pass `-Full` (PowerShell) or `--full` (shell) to run the full test suite. Code under `scripts/`, `src/` and `tests/` carries no comments. `tests/test_no_comments.py` enforces it.

## Record the README GIFs

The GIFs in `docs/media/` come from `scripts/demo/`. They show real data: the Conjura multi-region marketing dataset (Anderson 2024, CC BY 4.0, https://doi.org/10.6084/m9.figshare.25314841.v3), uploaded one day at a time through the real ingest path (`scripts/replay_conjura.py`'s `uploads` and `ingest`). Each Conjura series is a brand, shown as a campaign. Its display name is shortened from "All Territories / brand <brand id>" to "Brand <first 8 characters of the brand id>"; the ids and every number are the dataset's own. Show this line next to the GIFs: "Demo data: Anderson, Anthony (2024). Multi-Region Marketing Mix Modelling (MMM) Dataset for Several eCommerce Brands. figshare. CC BY 4.0."

Windows only. The recorders never take focus or move the mouse. The terminal recordings run in their own console window placed off screen, driven with `WriteConsoleInputW` and captured with `PrintWindow`. The desktop recording starts the app without activating it and drives it over the Chrome DevTools Protocol.

You need `.venv` with Pillow, Node 22, `pnpm install --frozen-lockfile` in `app/`, and both binaries built from this checkout. Build one at a time, since each is heavy:

```powershell
cd app
cargo build -p adperf-tui --bin adperf
pnpm tauri build --debug --no-bundle
```

Then record one GIF per command, from the repository root:

```powershell
.venv\Scripts\python.exe scripts\demo\record_tui.py
.venv\Scripts\python.exe scripts\demo\record_commands.py
.venv\Scripts\python.exe scripts\demo\record_desktop.py
```

Each command builds the demo ledger first when it is missing, then records, then writes `docs/media/tui.gif`, `docs/media/script-commands.gif` or `docs/media/desktop.gif`. The work folder is `%TEMP%\adperf-demo` (`--work` changes it). It holds the downloaded dataset, the warehouse, the ledger and the frames, and the main checkout's `data/` is never touched. `scripts/demo/build_ledger.py --rebuild` redoes the ledger alone. `scripts/demo/make_gif.py <frames> <out>` rebuilds a GIF from saved frames.
