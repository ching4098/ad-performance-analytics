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

graphify hook install

if [ -f .gitattributes ] && grep -q 'graph\.json merge=graphify' .gitattributes; then
  grep -v 'graph\.json merge=graphify' .gitattributes > .gitattributes.tmp || true
  mv .gitattributes.tmp .gitattributes
fi

PYTHONHASHSEED=0 graphify update .
graphify hook status
