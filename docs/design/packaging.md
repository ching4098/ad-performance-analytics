# Packaging the engine without a Python install (8 Dec 2026)

Status: prototyped and measured on Windows. macOS and Linux are reasoned, not run. Nothing here ships yet. Revised 11 Dec 2026 after review: the timings below are in doubt (see [How far to trust these timings](#how-far-to-trust-these-timings)), every figure is a warm-cache figure, and a user's first launch was not measured.

Goal: a user on Windows or macOS installs the desktop app, or the `adperf` command, and never installs Python. Both launch `adperf-engine` today, and `engine_program` finds it beside the front binary or in a checkout `.venv`. See [Entry point and packaging](tui.md#entry-point-and-packaging) and the Bundling line in [interface.md](interface.md).

## Recommendation

For Windows, which is the only platform measured: freeze the engine with PyInstaller 6.22.3 in onedir mode. Ship the folder (`adperf-engine.exe` plus `_internal/`) beside the front binary. The existing lookup order already finds it, so on Windows and Linux (Linux reasoned, not run) the first slice needs no Rust change. On macOS it does: a Tauri bundle puts the folder in `Contents/Resources`, so `find_engine` needs a resource-folder lookup (plan step 3).

Do not use onefile. It starts about 4x slower (2.13 s against 0.49 s to `/hello`, warm) because it unpacks 84 MB on every launch. This holds whatever the doubts about the session below, because the gap shows in every command row of the same run.

macOS is an open decision, not covered by this recommendation. Nothing was built or signed on a Mac. The relocatable-Python option (python-build-standalone, B) is not a fallback for signing trouble: it has the same Mach-O files to sign and more of them. B would be the better macOS choice only if notarization rejects something specific to PyInstaller's output (its bootloader or its archive layout) that a plain interpreter folder avoids. B also costs a Rust change on every platform, because a Python install has no single `adperf-engine` executable to point at.

## What was built

All on one machine: Windows 11, 16 logical cores, Defender real-time protection on, CPython 3.12.12 from python-build-standalone via `uv python install` (uv 0.13.7), the project's dependencies as resolved today (duckdb 2.0.1, numpy 2.5.5, pandas 3.1.2, pyarrow 26.0.1, pydantic 2.14.4, typer 0.29.3, and the rest in the lock-free resolve). Tools fetched with `uv`, into the worktree's ignored `build/` folder only. The project has no lock file, so a rebuild today resolves different wheels; the versions above are what this build got, not something a rerun reproduces (plan step 0).

| Prototype | Tool and version | What it is |
|---|---|---|
| Baseline | none | a venv with the wheel installed, what the app uses now |
| A1 | PyInstaller 6.22.3 (hooks-contrib 2026.11, altgraph 0.17.5, pefile 2024.8.26) | onedir: `adperf-engine.exe` plus `_internal/` |
| A2 | same | onefile: one `adperf-engine.exe` |
| B | python-build-standalone 3.12.12, the project installed into it with `uv pip install` | a trimmed interpreter folder, run as `python.exe -c "from adperf.commands import app; app()"` |
| A1 + front | A1 plus the release `adperf.exe` built from `app/crates/adperf-tui` (cargo 1.100.1) | the proposed install layout |

PyInstaller needs `--collect-submodules adperf --collect-data adperf`. Without them the SQL files under `adperf.sql` and the platform maps under `adperf.mappings` would be missing, and `adperf.sources` is imported by name. With them every command below ran. The entry module is `scripts/packaging/engine_entry.py`. The full PyInstaller command line (other than those two flags, `--onedir` or `--onefile`, and the name `adperf-engine`) was not saved, and no committed script builds the prototypes; plan step 1 adds one.

B was trimmed by deleting `tcl`, `tkinter`, `idlelib`, `test`, `ensurepip`, `pip`, header and import-library folders and the `tests` folders in packages, then compiling `.pyc` files. Untrimmed it is 306 MB. The trim was done by hand; no committed script does it.

## Measurements

Harness: `scripts/packaging/measure.py`. For each prototype it starts `serve` against a fresh copy of `data/replay.duckdb` in a temp folder (the main `data/` is only read), polls for `service.json`, calls `GET /hello` with the bearer token, and records the time from process spawn to a 200. It does that `--runs` times (default 7), stops each service with `service stop`, then runs the commands. Times are wall clock from `time.perf_counter`. It exits 1 if any command or `service stop` returns non-zero, a serve process does not exit after `service stop`, or the `/hello` median is over `--hello-budget`, so it can serve as a gate. It does not compare answer hashes across prototypes; that row was checked by hand from the `answer_sha` fields.

Every figure in this doc is warm-cache. The prototypes had just been built, and the OS file cache is warm after the first run. Not measured: a start after a reboot, the first launch of a freshly installed or freshly copied folder (when Defender scans the new files, see the baseline outlier below), and SmartScreen or Mark-of-the-Web prompts on an unsigned exe downloaded from the internet, which can block a first launch outright. Defender's custom scan over A1 and A2 also ran before some of the timings; the order of build, scan and measurement was not recorded, and the scan may have warmed Defender's cache for those files.

The invocations, in the form the harness takes (`|` splits the program from its leading arguments). The original command lines were not saved, so these are reconstructed from the harness and the layouts above, not copied from the session:

```
python scripts/packaging/measure.py --label baseline --engine "<venv>\Scripts\adperf-engine.exe" --replay data/replay.duckdb --upload tests/fixtures/meta_export.csv --runs 7
python scripts/packaging/measure.py --label A1 --engine "build\dist\adperf-engine\adperf-engine.exe" --replay data/replay.duckdb --upload tests/fixtures/meta_export.csv --runs 7
python scripts/packaging/measure.py --label A2 --engine "build\dist\adperf-engine.exe" --replay data/replay.duckdb --upload tests/fixtures/meta_export.csv --runs 7
python scripts/packaging/measure.py --label B --engine "<B folder>\python.exe|-c|from adperf.commands import app; app()" --replay data/replay.duckdb --upload tests/fixtures/meta_export.csv --runs 7
python scripts/packaging/measure.py --label A1-front --engine "<A1 folder>\adperf.exe" --replay data/replay.duckdb --upload tests/fixtures/meta_export.csv --runs 5
```

Gaps in that record: the `build\dist` paths are PyInstaller's defaults, not confirmed; whether the A1 + front column passed `adperf.exe` as `--engine` (the harness has no separate front-binary mode) was not recorded; how `data/replay.duckdb` was produced, and its row counts, were not recorded for this session. The upload fixture still writes without `--accept` on main (checked 11 Dec 2026: exit 0, 2 rows). At the time of the session `--runs` defaulted to 5 while this doc reported 7 runs for the first four columns, so their run count rests on this doc's report, not on a saved output. The disk sizes, compressed sizes and build times below come from shell commands (`du -sm`, zip, xz, timing by hand) that no committed script reproduces.

| | Venv (baseline) | A1 PyInstaller onedir | A2 PyInstaller onefile | B standalone Python | A1 + front binary |
|---|---|---|---|---|---|
| On disk | 256 MB | 213 MB | 84 MB (one file) | 269 MB | 216 MB |
| Compressed, zip (deflate 6) | n/a | 84.5 MB | n/a | 92.8 MB | n/a |
| Compressed, tar.xz (preset 6) | n/a | 62.1 MB | n/a | 60.8 MB | n/a |
| Spawn to `/hello`, median (min to max), warm | 0.53 s (0.50 to 8.40), 7 runs as reported | 0.49 s (0.49 to 0.54), 7 runs as reported | 2.13 s (2.04 to 3.61), 7 runs as reported | 0.42 s (0.39 to 0.48), 7 runs as reported | 0.51 s, 5 runs |
| First of those runs (`hello_first_seconds`) | not kept | not kept | not kept | not kept | not kept |
| `version --json` | 0.42 s | 0.42 s | 2.58 s | 0.33 s | 0.45 s |
| `run --json`, first on a fresh ledger copy (not reproduced, see below) | 51.4 s | 53.1 s | 56.8 s | 50.7 s | 52.0 s |
| `run --json`, second | 0.49 s | 0.51 s | 3.04 s | 0.40 s | 0.57 s |
| `brief` | 0.62 s | 0.65 s | 2.77 s | 0.55 s | 0.68 s |
| `ingest upload` (meta export fixture, `--yes`, fresh ledger) | 0.93 s | 0.77 s | 2.89 s | 0.74 s | 0.77 s |
| `run --json` through a running service | 0.33 s | 0.39 s | 9.36 s | 0.28 s | 0.39 s |
| `serve`, `service stop`, process exits | pass | pass | pass | pass | pass |
| `run --json` answer identical to baseline (hash, minus `newly_logged`) | yes | yes | yes | yes | yes |
| Build time | 2 s | 35 s | 42 s | 2 s install plus trim and compile | 22 s cargo, release |

How to read the numbers:

- Start-up gap. A1 sits within noise of the baseline (0.49 against 0.53 s, spreads overlap). B is faster by about 0.1 s. That is likely the trimmed folder and compiled `.pyc` files, which was not isolated. All three are under the 0.99 s the cold-run profile reports for the same step on 7 Dec. Why is not known (see the trust section below), so compare rows to each other, not to that finding.
- Onefile cost. The 2 s is unpacking to `%TEMP%` on every launch, and every command pays it. Run through a service it was 9.4 s once in this run, which I did not explain (single sample, `run` was already cached).
- First `run` is 51 to 57 s in every column, including the baseline. A rerun on 8 Dec could not reproduce it (about 8 s on a fresh ledger copy; see [the cold-run profile rerun](../findings/2026-12-cold-run-profile.md#rerun-on-main-8-dec-2026-issue-59-51-to-57-s-reported), issue #59, closed). It does not separate the options, but it says the session was not a clean one.
- Baseline outlier. One baseline start took 8.4 s. The three other options had no start over 3.6 s. Possibly Defender scanning the freshly created venv files, not isolated. A freshly installed onedir folder is in the same state on a user's first launch, so this is the case the warm figures leave out, not noise to set aside.
- First-run values. The harness records `hello_first_seconds`, the first of the runs, but the JSON outputs of this session were not kept, so the table cannot report them. Whether the 8.4 s baseline sample was the first run is not known.
- Disk sizes come from `du -sm`, so MB are 2^20 bytes. Compressed sizes are bytes / 10^6. The real installer will differ: Tauri's NSIS installer uses LZMA, so tar.xz is the better stand-in, 60 to 62 MB per engine.
- One copy of the engine. The app and the `adperf` command can share a folder, so a user who installs both pays about 62 MB compressed once, not twice.

Not measured here: a full `tauri build` installer (it downloads NSIS and WiX itself, outside the allowed package tools), macOS, Linux, a reboot-cold start, a first launch of a fresh copy, SmartScreen and Mark-of-the-Web, the `[models]` and `[mmm]` extras.

### How far to trust these timings

The first `run` took 51 to 57 s in this session and about 8 s in the 8 Dec rerun with the profile's recipe. Machine load alone accounts for at most about 2x on this machine, so the 6 to 7x gap is unexplained. The session did not record the machine load, whether other builds ran at the same time, or where the copied ledger sat on disk. Every other timing in the table comes from the same session, so all of them are in doubt as absolute numbers. What survives is the comparison between columns measured back to back, chiefly onefile's 2 s on every command. Before any of these numbers is used as a budget, rerun the `/hello` and command rows on an idle machine with `--out` kept for each prototype, and record those three facts. This revision adds no new measurements.

A lead for #59: a reviewer saw a 71.4 s first `run --json` on a fresh copy of `data/demo-criteo.duckdb` (one sample, machine load not recorded).

## Findings that apply to every option

- DuckDB's progress bar leaked into stdout. In one first `run --json`, the 23-second query printed `\r 99% ...` bars before the JSON in B's untrimmed run, which breaks `--json` consumers. It is a bug in the base, not in packaging, and it was already fixed before this doc was pushed: d4c1375 sets `enable_progress_bar = false` at connect in `src/adperf/duck.py`.
- The pyarrow wheel is 85 MB on disk, 40% of the engine's Python packages. The code never imports it, but pandas 3 uses it for string columns, so removing it changes behaviour and speed. Trimming its headers and `.lib` files is safe; its other pieces were not tried.
- `engine_program` order is `ADPERF_SERVE_CMD`, then beside the running binary, then a `.venv` in a parent of the crate folder. The A1 layout needs only the second.
- Docker runs Python 3.15 while the frozen build pins 3.12. Pick one Python for releases and run the test suite on it (open decision below).

## The options against the other criteria

| Criterion | A1 PyInstaller onedir | A2 onefile | B standalone Python |
|---|---|---|---|
| Launch contract | `adperf-engine.exe` beside `adperf.exe`. No Rust change on Windows and Linux; macOS needs the resource-folder lookup in the next row. | same | needs `python.exe` plus arguments, or a small Rust launcher named `adperf-engine`. `engine_program` returns one path today, so that is a Rust change in `startup.rs` and the Tauri shell |
| Tauri sidecar | `externalBin` takes one file per target triple. A folder needs `bundle.resources` for `_internal/`, and on macOS resources land in `Contents/Resources` while the sidecar lands in `Contents/MacOS`, so `engine_program` needs a resource-folder lookup there. Windows installs both in one folder | fits `externalBin` as is | resources only, same lookup change |
| Antivirus | Windows Defender (signature 4.18.26100.4) custom scan found no threats in the onefile exe or the onedir folder. One engine, one signature set. The known PyInstaller false positives come from the stock bootloader, which many files share, so the risk is real on other products and was not tested (no VirusTotal upload, which would send the binary out). Mitigate with a code-signing certificate and a bootloader built from source | highest risk: a self-extracting exe that writes executables to `%TEMP%` is the pattern heuristics flag | expected lowest, not measured: the interpreter and its DLLs are the python.org-style build, no self-extracting stub. SmartScreen applies to every option the same way while the exe is unsigned |
| macOS signing and notarization | Every Mach-O in `_internal/` must be signed with the hardened runtime, with the entitlements Python needs for loading libraries. PyInstaller can sign during the build (`--codesign-identity`). Tauri signs `externalBin` itself but I could not confirm it signs files inside resources, so the release script should sign the folder before bundling. Not tested | PyInstaller signs the archive's contents, and Tauri signs the one file. Same hardened-runtime need | the same set of Mach-O files to sign, more of them (the interpreter, its dylibs, every `.so`). Not tested |
| Updates | replace the folder with the app (Tauri updater) or the archive (`adperf` command). Whole engine each time: 62 MB compressed | same, one file | same, folder. A wheel could be swapped into B without a full rebuild, but then the user's engine no longer matches what was tested, so it is not recommended |
| Build and CI | one job per target: `windows-latest`, `macos-latest` (arm64) and an Intel macOS runner, `ubuntu-latest`. PyInstaller does not cross-compile, and `universal2` needs every native dependency in universal2 form, which numpy, pandas and duckdb wheels are not. Ship two macOS builds | same | needs the python-build-standalone archive for each target (`uv python install --install-dir`) then `uv pip install` and a trim script. Also per OS |
| Complexity | a spec of three flags plus a smoke job. Hidden-import mistakes show as a missing module at run time, so the smoke job must run `run`, `brief`, `ingest upload` and `serve` | same | a trim list that must be kept in step with dependencies, and a launcher |

## Candidates not built

- Nuitka. It compiles the Python part, but the cost is DuckDB, numpy, pandas and pyarrow, which are native already, and start-up is imports, not interpretation (cold-run profile: about 0.9 s of the first answer's start is imports). It needs a C compiler. This machine has MSVC absent and MinGW from MSYS2, which Nuitka does not accept for an MSVC-built Python, so it would download its own compiler. Expected gain small, build time large. Not run.
- PyApp or a first-run installer that fetches Python and the wheel. Small installer, but the first launch needs a network and fails offline. Rejected on the goal: install and run without extra steps.
- Making the engine a Rust program. Out of scope for packaging; the cold-run profile already weighed it.

## Follow-up plan

Each step ends in a check a reviewer can run or read.

0. A lock file for the engine's dependencies (for example `uv lock`), committed, with the Python version (3.12.12) and the PyInstaller version pinned beside it. Check: `uv lock --check` passes in CI, and a fresh `uv sync --frozen` installs the same versions on two machines.
1. A script `scripts/packaging/build_engine.py` that builds the onedir from the lock with the flags above and writes `dist/engine/`. Check: two builds from the same commit give the same file list and the same sizes per file (hashes may differ by timestamps; the script should print which).
2. A CI job per target that builds the engine and runs `scripts/packaging/measure.py` on it (commands included, with `--hello-budget` set from the idle-machine rerun asked for in [How far to trust these timings](#how-far-to-trust-these-timings), not from this session's figures), which exits 1 on a failed command, a failed stop or a start over budget. Add a fresh-copy check: copy the engine folder to a new path and time the first `/hello` from it, reported as `hello_first_seconds`. Running the commands through the front binary means passing `adperf.exe` as `--engine`; confirm the front binary forwards every command before relying on that. Check: the job fails when an engine file is deleted from `_internal/`, and when the budget is set below the measured median.
3. Tauri: add `bundle.resources` for the engine folder. Add a resource-folder step to `find_engine` for macOS. Keep the beside-the-binary step for Windows and Linux. Check: an `engine_program` test in `app/crates/adperf-client/src/startup.rs` covers a fake `Contents/MacOS` plus `Contents/Resources` layout and finds the engine in Resources, and the existing `engine_program_is_found_in_a_fixed_order` test still passes.
4. A release archive for the `adperf` command: front binary plus the engine folder, one per target. Check: on a clean VM with no Python on `PATH`, unzip, then `adperf run`, `adperf brief` and `adperf serve` reach an answer and `/hello`.
5. macOS: an Apple developer identity, sign the folder and the app, notarize, staple. Test on a clean Mac before anything else, because this is the least certain step. Check: notarization is accepted, `spctl --assess --type execute` passes on the app and on `adperf-engine`, and a quarantined download (downloaded through a browser, not copied) starts `serve` and reaches `/hello` without a Gatekeeper prompt. Choosing between A1 and B for macOS stays open until this step has run (see Recommendation).
6. Windows: a code-signing certificate before the first public build. The release script signs every exe and DLL in the build, `adperf-engine.exe` and the bootloader as well as the third-party DLLs in `_internal/` (Python, numpy, pandas, duckdb, pyarrow), because `/pa` fails on any unsigned one. Check: `signtool verify /pa` passes on every exe and DLL the build ships, and a signed build downloaded through a browser (so it carries Mark-of-the-Web) starts without a SmartScreen block. "A scanner flags" means Defender, or any engine in a release check the maintainers choose, reports the shipped exe as a detection; then build the PyInstaller bootloader from source and repeat the check.
7. Done before this doc: d4c1375 turned off the DuckDB progress bar at connect. Check: `src/adperf/duck.py` runs `SET enable_progress_bar = false`.
8. Decide whether to drop or trim pyarrow, measured on `run` and `track-record`. Check: the decision is written here with the before and after sizes and the median times of both commands, and the `run --json` answer hash is unchanged.

## Open decisions

- Which Python the releases use: Docker runs 3.15, the frozen build 3.12. The test suite must run on the one chosen (CI runs both today).
- macOS: A1 or B, decided after plan step 5.
- Which signing certificates to buy, and the app name before signing (see the name note in interface.md).
- Whether the Intel Mac build is worth a second macOS runner.
- The installer budget: about 62 MB compressed per engine copy.
- Whether the optional extras (`models`, `mmm`) are in the first bundle. They are not in these numbers.
