#!/usr/bin/env sh
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

full=0
python_only=0
for arg in "$@"; do
  case "$arg" in
    --full) full=1 ;;
    --python-only) python_only=1 ;;
    *) echo "usage: scripts/check.sh [--full] [--python-only]" >&2; exit 2 ;;
  esac
done

hooks_dir=$(git rev-parse --git-path hooks 2>/dev/null || true)
if [ -n "$hooks_dir" ] && ! grep -qs graphify "$hooks_dir/post-commit"; then
  echo "check: WARNING graphify git hooks are not installed; run scripts/setup-dev.sh in the main checkout" >&2
fi

if [ -d "$HOME/.cargo/bin" ]; then PATH="$HOME/.cargo/bin:$PATH"; fi

if [ -x "$root/.venv/bin/python" ]; then py="$root/.venv/bin/python"
elif [ -x "$root/.venv/Scripts/python.exe" ]; then py="$root/.venv/Scripts/python.exe"
else
  py=
  for candidate in python3 python; do
    if "$candidate" -c "" >/dev/null 2>&1; then py=$candidate; break; fi
  done
  if [ -z "$py" ]; then echo "check: no python found in .venv or on PATH" >&2; exit 2; fi
fi

passed=0
skipped=0

run() {
  name=$1
  dir=$2
  shift 2
  echo "check: step $((passed + skipped + 1)): $name"
  if ! (cd "$dir" && "$@"); then
    echo "check: FAILED at step $((passed + skipped + 1)): $name" >&2
    exit 1
  fi
  passed=$((passed + 1))
}

skip() {
  echo "check: SKIPPED $1: $2"
  skipped=$((skipped + 1))
}

run "ruff check" . "$py" -m ruff check .
run "ruff format --check" . "$py" -m ruff format --check .
if [ "$full" = 1 ]; then
  run "pytest (full suite, includes mypy)" . "$py" -m pytest -p no:warnings
else
  run "mypy" . "$py" -m mypy
  run "pytest (fast set)" . "$py" -m pytest -p no:warnings \
    tests/test_no_comments.py tests/test_app_fixtures.py tests/test_contract.py \
    tests/test_startup_imports.py
fi

if [ "$python_only" = 1 ]; then
  echo "check: app steps not requested (--python-only)"
else
  if command -v pnpm >/dev/null 2>&1; then
    run "pnpm check:contract" app pnpm check:contract
    run "pnpm tsc --noEmit" app pnpm tsc --noEmit
    run "pnpm vitest run" app pnpm vitest run
  else
    skip "pnpm check:contract, pnpm tsc --noEmit, pnpm vitest run" "pnpm not found on PATH"
  fi
  if command -v cargo >/dev/null 2>&1; then
    run "cargo run -p gen-contract -- --check" app cargo run -q -p gen-contract -- --check
    run "cargo fmt --check" app cargo fmt --all --check
    run "cargo clippy" app cargo clippy --workspace --all-targets -- -D warnings
    if [ "$full" = 1 ]; then run "cargo test" app cargo test --workspace; fi
  else
    skip "cargo fmt --check, cargo clippy, cargo test" "cargo not found on PATH"
  fi
fi

if [ "$skipped" -gt 0 ]; then
  echo "check: $passed steps passed, $skipped step groups SKIPPED"
else
  echo "check: $passed steps passed"
fi
