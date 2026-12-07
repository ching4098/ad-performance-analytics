# adperf desktop app

Tauri 2 shell (`src-tauri/`), a Rust workspace in this folder (`Cargo.toml`) with the shared `crates/adperf-client` and the generator `crates/gen-contract`, and a React, TypeScript and Vite web view (`src/`). Design: `docs/design/interface.md`, "Desktop app".

## Run

```
cd app
pnpm install
pnpm tauri dev
```

The shell reads `ADPERF_LEDGER_PATH` or `ADPERF_DATA_DIR` (not `.env`) to find the service state directory with the same rule as `src/adperf/service/state.py`. If no service answers, it spawns `ADPERF_SERVE_CMD serve`; the default is the nearest `.venv` above the source tree, then `adperf` on `PATH`.

Upload: the native dialog and a window drop both give Rust the path. `ADPERF_TEST_PICK=<file.csv>` makes `choose_export` skip the dialog in debug builds, for driving the app through the web view debug port.

## Checks

```
pnpm check:contract   # app/generated/contract.ts matches docs/contract/v1.schema.json
pnpm tsc --noEmit
pnpm vitest run
cargo run -q -p gen-contract -- --check && cargo fmt --all --check && cargo clippy --workspace --all-targets -- -D warnings && cargo test --workspace
```

`pnpm gen:contract` rewrites the generated TypeScript types, and `cargo run -p gen-contract` rewrites `crates/adperf-client/src/contract.rs`. `python scripts/service_dir_fixture.py` and `python scripts/app_fixtures.py app/fixtures` rewrite the committed Rust and web fixtures (run with `PYTHONPATH=src:.`).

## Follow-ups

Bundled Python sidecar, Track Record and Data screens, undo for a decision (needs engine work, interface.md gap 3), the events relay, native menus, e2e tests.
