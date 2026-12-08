#!/usr/bin/env sh
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

command -v git >/dev/null 2>&1 || { echo "setup-dev: git not found on PATH" >&2; exit 2; }
if ! command -v graphify >/dev/null 2>&1; then
  echo "setup-dev: graphify not found on PATH" >&2
  echo "setup-dev: install it with: uv tool install \"graphifyy[sql]\"" >&2
  exit 2
fi

git_dir=$(cd "$(git rev-parse --git-dir)" && pwd)
common_dir=$(cd "$(git rev-parse --git-common-dir)" && pwd)
if [ "$git_dir" != "$common_dir" ]; then
  echo "setup-dev: this is a linked worktree; run scripts/setup-dev.sh in the main checkout" >&2
  exit 2
fi

before=$(mktemp)
had=0
if [ -f .gitattributes ]; then cp .gitattributes "$before"; had=1; fi

graphify hook install

if [ -f .gitattributes ]; then
  grep -v 'graph\.json merge=graphify' .gitattributes > .gitattributes.tmp || true
  mv .gitattributes.tmp .gitattributes
  if [ "$had" = 1 ] && [ "$(tr -d '\r' < "$before")" = "$(tr -d '\r' < .gitattributes)" ]; then
    cp "$before" .gitattributes
  elif [ ! -s .gitattributes ]; then
    rm .gitattributes
  fi
fi
rm -f "$before"
git config --local --remove-section merge.graphify 2>/dev/null || true

PYTHONHASHSEED=0 graphify update .
graphify hook status

if [ -d .venv ] && command -v cargo >/dev/null 2>&1; then
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) scripts_dir=.venv/Scripts; suffix=.exe ;;
    *) scripts_dir=.venv/bin; suffix= ;;
  esac
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python "$scripts_dir/python$suffix" -e . --no-deps --quiet
  else
    "$scripts_dir/python$suffix" -m pip install -e . --no-deps --quiet
  fi
  (cd app && cargo build --release -p adperf-tui --bin adperf)
  built="app/target/release/adperf$suffix"
  target="$scripts_dir/adperf$suffix"
  if cmp -s "$built" "$target"; then
    echo "setup-dev: $target is already the front binary"
  else
    cp "$built" "$target"
    echo "setup-dev: placed the front binary at $target"
  fi
else
  echo "setup-dev: front binary not placed (needs .venv and cargo); see CONTRIBUTING.md" >&2
fi
