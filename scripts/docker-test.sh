#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
docker compose build
docker compose run --rm test
docker compose run --rm serve-smoke
