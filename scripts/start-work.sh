#!/usr/bin/env sh
set -eu

if [ "$#" -ne 1 ]; then echo "usage: scripts/start-work.sh <name>" >&2; exit 2; fi
name=$1
case "$name" in
  ""|-*|*[!A-Za-z0-9._-]*) echo "start-work: name must use letters, digits, dot, dash or underscore, and not start with a dash" >&2; exit 2 ;;
esac

command -v git >/dev/null 2>&1 || { echo "start-work: git not found on PATH" >&2; exit 2; }
git check-ref-format --branch "$name" >/dev/null 2>&1 || { echo "start-work: $name is not a valid branch name" >&2; exit 2; }
if ! command -v graphify >/dev/null 2>&1; then
  echo "start-work: graphify not found on PATH" >&2
  echo "start-work: install it with: uv tool install \"graphifyy[sql]\"" >&2
  exit 2
fi

common_dir=$(cd "$(git rev-parse --git-common-dir)" && pwd)
main=$(dirname "$common_dir")
path="$main/.claude/worktrees/$name"

if [ -e "$path" ]; then echo "start-work: $path already exists" >&2; exit 1; fi
if git -C "$main" show-ref --verify --quiet "refs/heads/$name"; then
  echo "start-work: branch $name already exists" >&2; exit 1
fi

git -C "$main" fetch origin
if git -C "$main" show-ref --verify --quiet "refs/remotes/origin/$name"; then
  echo "start-work: branch origin/$name already exists" >&2; exit 1
fi

git -C "$main" worktree add "$path" -b "$name" origin/main
cd "$path"
PYTHONHASHSEED=0 graphify update .
test -f graphify-out/graph.json || { echo "start-work: graph.json was not built" >&2; exit 1; }
echo "start-work: ready at $path"
