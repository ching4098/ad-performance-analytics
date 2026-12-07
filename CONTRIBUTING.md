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
