# Packaging the engine without a Python install (8 Dec 2026)

Status: prototyped and measured on Windows. macOS and Linux are reasoned, not run. Nothing here ships yet.

Goal: a user on Windows or macOS installs the desktop app, or the `adperf` command, and never installs Python. Both launch `adperf-engine` today, and `engine_program` finds it beside the front binary or in a checkout `.venv`. See [Entry point and packaging](tui.md#entry-point-and-packaging) and the Bundling line in [interface.md](interface.md).

## Recommendation

Freeze the engine with PyInstaller 6.22.3 in onedir mode, one build per target OS and architecture. Ship the folder (`adperf-engine.exe` plus `_internal/`) beside the front binary. The existing lookup order already finds it, so the first slice needs no Rust change.

Do not use onefile. It starts 4x slower (2.13 s against 0.49 s to `/hello`) because it unpacks 84 MB on every launch.

The relocatable-Python option (python-build-standalone) is as fast and as small, and it is the fallback if signing the PyInstaller output on macOS proves hard. It costs a Rust change, because a Python install has no single `adperf-engine` executable to point at.

## What was built

All on one machine: Windows 11, 16 logical cores, Defender real-time protection on, CPython 3.12.12 from python-build-standalone via `uv python install` (uv 0.13.7), the project's dependencies as resolved today (duckdb 2.0.1, numpy 2.5.5, pandas 3.1.2, pyarrow 26.0.1, pydantic 2.14.4, typer 0.29.3, and the rest in the lock-free resolve). Tools fetched with `uv`, into the worktree's ignored `build/` folder only.

| Prototype | Tool and version | What it is |
|---|---|---|
| Baseline | none | a venv with the wheel installed, what the app uses now |
| A1 | PyInstaller 6.22.3 (hooks-contrib 2026.11, altgraph 0.17.5, pefile 2024.8.26) | onedir: `adperf-engine.exe` plus `_internal/` |
| A2 | same | onefile: one `adperf-engine.exe` |
| B | python-build-standalone 3.12.12, the project installed into it with `uv pip install` | a trimmed interpreter folder, run as `python.exe -c "from adperf.commands import app; app()"` |
| A1 + front | A1 plus the release `adperf.exe` built from `app/crates/adperf-tui` (cargo 1.100.1) | the proposed install layout |

PyInstaller needs `--collect-submodules adperf --collect-data adperf`. Without them the SQL files under `adperf.sql` and the platform maps under `adperf.mappings` would be missing, and `adperf.sources` is imported by name. With them every command below ran. The entry module is `scripts/packaging/engine_entry.py`.

B was trimmed by deleting `tcl`, `tkinter`, `idlelib`, `test`, `ensurepip`, `pip`, header and import-library folders and the `tests` folders in packages, then compiling `.pyc` files. Untrimmed it is 306 MB.

## Measurements

Harness: `scripts/packaging/measure.py`. For each prototype it starts `serve` against a fresh copy of `data/replay.duckdb` in a temp folder (the main `data/` is only read), polls for `service.json`, calls `GET /hello` with the bearer token, and records the time from process spawn to a 200. It does that 7 times, stops each service with `service stop`, then runs the commands. Times are wall clock from `time.perf_counter`. The OS file cache is warm after the first run, so these are warm starts. A first launch after a reboot was not measured.

| | Venv (baseline) | A1 PyInstaller onedir | A2 PyInstaller onefile | B standalone Python | A1 + front binary |
|---|---|---|---|---|---|
| On disk | 256 MB | 213 MB | 84 MB (one file) | 269 MB | 216 MB |
| Compressed, zip (deflate 6) | n/a | 84.5 MB | n/a | 92.8 MB | n/a |
| Compressed, tar.xz (preset 6) | n/a | 62.1 MB | n/a | 60.8 MB | n/a |
| Spawn to `/hello`, median of 7 (min to max) | 0.53 s (0.50 to 8.40) | 0.49 s (0.49 to 0.54) | 2.13 s (2.04 to 3.61) | 0.42 s (0.39 to 0.48) | 0.51 s (5 runs) |
| `version --json` | 0.42 s | 0.42 s | 2.58 s | 0.33 s | 0.45 s |
| `run --json`, first on a fresh ledger copy | 51.4 s | 53.1 s | 56.8 s | 50.7 s | 52.0 s |
| `run --json`, second | 0.49 s | 0.51 s | 3.04 s | 0.40 s | 0.57 s |
| `brief` | 0.62 s | 0.65 s | 2.77 s | 0.55 s | 0.68 s |
| `ingest upload` (meta export fixture, `--yes`, fresh ledger) | 0.93 s | 0.77 s | 2.89 s | 0.74 s | 0.77 s |
| `run --json` through a running service | 0.33 s | 0.39 s | 9.36 s | 0.28 s | 0.39 s |
| `serve`, `service stop`, process exits | pass | pass | pass | pass | pass |
| `run --json` answer identical to baseline (hash, minus `newly_logged`) | yes | yes | yes | yes | yes |
| Build time | 2 s | 35 s | 42 s | 2 s install plus trim and compile | 22 s cargo, release |

How to read the numbers:

- Start-up gap. A1 sits within noise of the baseline (0.49 against 0.53 s, spreads overlap). B is faster by about 0.1 s. That is likely the trimmed folder and compiled `.pyc` files, which was not isolated. All three are under the 0.99 s the cold-run profile reports for the same step on 7 Dec, so the baseline here is a faster, quieter run. Compare rows to each other, not to that finding.
- Onefile cost. The 2 s is unpacking to `%TEMP%` on every launch, and every command pays it. Run through a service it was 9.4 s once in this run, which I did not explain (single sample, `run` was already cached).
- First `run` is 51 to 57 s in every column, including the baseline. It is compute, not packaging. The cold profile measured 5.4 s for the same answer, so something on this machine or ledger copy differs. Not investigated, and it does not separate the options.
- Baseline outlier. One baseline start took 8.4 s. The three other options had no start over 3.6 s. Likely Defender scanning the freshly created venv files, not isolated.
- Disk sizes come from `du -sm`, so MB are 2^20 bytes. Compressed sizes are bytes / 10^6. The real installer will differ: Tauri's NSIS installer uses LZMA, so tar.xz is the better stand-in, 60 to 62 MB per engine.
- One copy of the engine. The app and the `adperf` command can share a folder, so a user who installs both pays about 62 MB compressed once, not twice.

Not measured here: a full `tauri build` installer (it downloads NSIS and WiX itself, outside the allowed package tools), macOS, Linux, a reboot-cold start, the `[models]` and `[mmm]` extras.

## Findings that apply to every option

- DuckDB's progress bar leaked into stdout. In one first `run --json`, the 23-second query printed `\r 99% ...` bars before the JSON in B's untrimmed run, which breaks `--json` consumers. It did not appear in the other runs, so it is timing dependent. This is a bug in the base, not in packaging. Turn the progress bar off at connect.
- The pyarrow wheel is 85 MB on disk, 40% of the engine's Python packages. The code never imports it, but pandas 3 uses it for string columns, so removing it changes behaviour and speed. Trimming its headers and `.lib` files is safe; its other pieces were not tried.
- `engine_program` order is `ADPERF_SERVE_CMD`, then beside the running binary, then a `.venv` in a parent of the crate folder. The A1 layout needs only the second.
- Docker runs Python 3.15 while the frozen build pins 3.12. Pick one Python for releases and run the test suite on it.

## The options against the other criteria

| Criterion | A1 PyInstaller onedir | A2 onefile | B standalone Python |
|---|---|---|---|
| Launch contract | `adperf-engine.exe` beside `adperf.exe`. No Rust change. | same | needs `python.exe` plus arguments, or a small Rust launcher named `adperf-engine`. `engine_program` returns one path today, so that is a Rust change in `startup.rs` and the Tauri shell |
| Tauri sidecar | `externalBin` takes one file per target triple. A folder needs `bundle.resources` for `_internal/`, and on macOS resources land in `Contents/Resources` while the sidecar lands in `Contents/MacOS`, so `engine_program` needs a resource-folder lookup there. Windows installs both in one folder | fits `externalBin` as is | resources only, same lookup change |
| Antivirus | Windows Defender (signature 4.18.26100.4) custom scan found no threats in the onefile exe or the onedir folder. One engine, one signature set. The known PyInstaller false positives come from the stock bootloader, which many files share, so the risk is real on other products and was not tested (no VirusTotal upload, which would send the binary out). Mitigate with a code-signing certificate and a bootloader built from source | highest risk: a self-extracting exe that writes executables to `%TEMP%` is the pattern heuristics flag | lowest: the interpreter and its DLLs are the python.org-style build, no self-extracting stub |
| macOS signing and notarization | Every Mach-O in `_internal/` must be signed with the hardened runtime, with the entitlements Python needs for loading libraries. PyInstaller can sign during the build (`--codesign-identity`). Tauri signs `externalBin` itself but I could not confirm it signs files inside resources, so the release script should sign the folder before bundling. Not tested | PyInstaller signs the archive's contents, and Tauri signs the one file. Same hardened-runtime need | the same set of Mach-O files to sign, more of them (the interpreter, its dylibs, every `.so`). Not tested |
| Updates | replace the folder with the app (Tauri updater) or the archive (`adperf` command). Whole engine each time: 62 MB compressed | same, one file | same, folder. A wheel could be swapped into B without a full rebuild, but then the user's engine no longer matches what was tested, so it is not recommended |
| Build and CI | one job per target: `windows-latest`, `macos-latest` (arm64) and an Intel macOS runner, `ubuntu-latest`. PyInstaller does not cross-compile, and `universal2` needs every native dependency in universal2 form, which numpy, pandas and duckdb wheels are not. Ship two macOS builds | same | needs the python-build-standalone archive for each target (`uv python install --install-dir`) then `uv pip install` and a trim script. Also per OS |
| Complexity | a spec of three flags plus a smoke job. Hidden-import mistakes show as a missing module at run time, so the smoke job must run `run`, `brief`, `ingest upload` and `serve` | same | a trim list that must be kept in step with dependencies, and a launcher |

## Candidates not built

- Nuitka. It compiles the Python part, but the cost is DuckDB, numpy, pandas and pyarrow, which are native already, and start-up is imports, not interpretation (cold-run profile: about 0.9 s of the first answer's start is imports). It needs a C compiler. This machine has MSVC absent and MinGW from MSYS2, which Nuitka does not accept for an MSVC-built Python, so it would download its own compiler. Expected gain small, build time large. Not run.
- PyApp or a first-run installer that fetches Python and the wheel. Small installer, but the first launch needs a network and fails offline. Rejected on the goal: install and run without extra steps.
- Making the engine a Rust program. Out of scope for packaging; the cold-run profile already weighed it.

## Follow-up plan

1. A script `scripts/packaging/build_engine.py` that builds the onedir with the flags above and a locked Python (3.12.12) and PyInstaller version, and writes `dist/engine/`. Fix the dependency versions with a lock file first, or the bundle changes on every build.
2. A CI job per target that builds the engine and runs `scripts/packaging/measure.py --skip-commands` for the `/hello` check, plus `run`, `brief`, `ingest upload` through the front binary. Fail on a start over a budget (propose 1.5 s warm).
3. Tauri: add `bundle.resources` for the engine folder. Add a resource-folder step to `find_engine` for macOS. Keep the beside-the-binary step for Windows and Linux.
4. A release archive for the `adperf` command: front binary plus the engine folder, one per target. Unzip and run, no Python.
5. macOS: an Apple developer identity, sign the folder and the app, notarize, staple. Test on a clean Mac before anything else, because this is the least certain step. If PyInstaller output cannot be signed cleanly, switch to B.
6. Windows: a code-signing certificate before the first public build. Build the PyInstaller bootloader from source if a scanner flags the prebuilt one.
7. Turn off the DuckDB progress bar for `--json` output.
8. Decide whether to drop or trim pyarrow, measured on `run` and `track-record`.

## Open decisions

- Which signing certificates to buy, and the app name before signing (see the name note in interface.md).
- Whether the Intel Mac build is worth a second macOS runner.
- The installer budget: about 62 MB compressed per engine copy.
- Whether the optional extras (`models`, `mmm`) are in the first bundle. They are not in these numbers.
