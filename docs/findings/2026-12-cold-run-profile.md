# Where a cold answer spends its time, and what a Rust port would buy (7 Dec 2026)

Question: should the adperf backend be rewritten in Rust for speed? A port only pays where Python-side time dominates, so this study measures the split. It profiles cold `run` (latest and mid day), `track-record` and `brief` in-process on the real Criteo replay ledger, then measures `adperf serve` start to first `hello`. Nothing was optimised.

Every number comes from a real run on `data/replay.duckdb` (1,028,506 observation rows, 212,427 logged estimates, 31 days of Jan 2026). No data was generated or altered. The harness lives outside the repo (scratch folder `cold-profile/tools`: `prof.py`, `matrix.sh`, `cprof.sh`, `spy.sh`, `hello.py`, `agg.py`, `spyagg3.py`, `table.py`).

## Answer

| Question | Answer |
|---|---|
| Is a cold answer mostly DuckDB? | No. DuckDB (query plus handing rows to Python) is 35% to 46% of a cold `run` or `track-record` answer. Python is 54% to 72%. `brief` is 86% to 90% Python. |
| Is serialization a cost? | No. Dumping the 839 KB `run` envelope to JSON takes 4.5 ms and validating it back 8 ms (median of 3, best of 3 repeats in-process). The pydantic view build for `run` (`run_view`) is 0.25 s, 4.6% of the answer. |
| Does the Python time sit in a few functions? | `run`, no (the top 10 hold 40% of Python self time). `track-record`, yes (94% sits in `scores`, `scorecard` and the per-score helpers). `brief`, mostly (72% in row rebuilding and hashing). |
| What does a Rust port buy? | At most 2.2x to 2.9x on a cache-miss `run` or `track-record` answer, and that assumes the Python share costs nothing. A believable 10x on the Python share gives 2.0x to 2.4x (guess, not measured). A cache hit is already 3 to 15 ms. |
| What is better? | Cut the Python object churn in three places (below). They are the same Python time a port would remove, reached by deleting work instead of rewriting it. |

## What was measured

Ledger copy per process: a fresh copy of `replay.duckdb`, answer cache empty, so every answer is computed (`engine.answer(con, plan)`, the peak.py approach of the earlier memory study). OS file cache warm. Estimates already logged for the day by the replay stay logged. Two ledger states:

- **cold memo**: `engine.score_memo` empty, so `scores()` fills it. This is the first answer on a new or upgraded ledger.
- **warm memo**: the ledger after one `run` for the day, answer cache cleared. This is the answer after new data on a ledger that has been used.

Environment: Windows 11, 16 logical cores, Python 3.12.7 (anaconda base under the repo venv), duckdb 2.0.0, pandas 3.1.1, numpy 2.5.4, pydantic 2.14.3, py-spy 0.4.4.

Method, per answer kind, 3 repeats each, one fresh process per repeat, medians reported:

1. **Timers** (`prof.py ... time`). The harness wraps the connection in a proxy, not `src`. `execute` is timed as SQL; `fetchall`, `fetchone` and `df` are timed as DuckDB-to-Python hand-off. Total `engine.answer` wall minus those two minus the JSON dump is the Python share. JSON dump and validate are timed on the returned envelope, best of 3 in-process. This is the primary split because it adds almost no overhead (30 proxied calls for `run`).

   The split between the SQL and hand-off columns is not exact. DuckDB's `execute` returns at once for a streaming query and does the work inside `fetchall`, so time can move between those two columns (review probe: a hashing query took 0.005 s to execute and 0.30 s to fetch). Their sum, the DuckDB share, is reliable. Counting all fetch time as unremovable also makes the Rust upper bound lean against the port.

2. **cProfile** (`prof.py ... cprofile`, sort by self time). Used for ranking functions only. It inflates wall time by 1.28x (`run` latest, 6.92 s against 5.40 s), 1.37x (`track-record`) and 1.5x (`brief`). The pybind11 `execute` and fetch calls do not show as C functions, so the harness wrappers hold the DuckDB native self time. I report them as DuckDB and exclude them from the Python rankings.
3. **py-spy** `record --native -r 50` on the real interpreter (the venv `python.exe` is a launcher, so py-spy needs the base interpreter; the run used `PYTHONPATH` to the venv site-packages). At 50 Hz it slowed `run` by 1.24x. At 250 Hz it slowed it 3x and imports 80x, so that run was discarded. Samples are classified by the native modules in the stack, restricted to samples inside `engine.answer`. This is an independent, coarse cross-check (about 5 points of error at 400 to 900 samples). Python-object construction inside `fetchall` lands in `python312.dll`, so py-spy counts it as interpreter time. Timers count it as hand-off.

## Time split per answer kind

Cold memo, in-process, seconds, median of 3 (spread in the last column).

| Answer | Total | SQL execute | DuckDB hand-off to Python | JSON dump | Python engine | Spread of total |
|---|---|---|---|---|---|---|
| `run`, 2026-01-31 | 5.40 | 1.99 (37%) | 0.46 (9%) | 0.004 | 2.95 (55%) | 5.38 to 5.54 |
| `run`, 2026-01-15 | 3.54 | 1.12 (32%) | 0.20 (6%) | 0.005 | 2.21 (63%) | 3.51 to 3.54 |
| `track-record`, 2026-01-31 | 2.74 | 0.56 (21%) | 0.38 (14%) | 0.000 | 1.80 (66%) | 2.64 to 2.76 |
| `brief`, 2026-01-31, stock ledger | 0.46 | 0.03 (7%) | 0.03 (7%) | 0.000 | 0.39 (86%) | 0.43 to 0.47 |

Warm memo, same method.

| Answer | Total | SQL execute | Hand-off | Python engine |
|---|---|---|---|---|
| `run`, 2026-01-31 | 4.78 | 1.25 (26%) | 0.46 (10%) | 3.07 (64%) |
| `track-record`, 2026-01-31 | 2.20 | 0.26 (12%) | 0.36 (16%) | 1.58 (72%) |
| `brief`, 2026-01-31 | 1.48 | 0.04 (3%) | 0.11 (7%) | 1.34 (90%) |

Notes on the split.

- Deleting that day's logged estimates first ("fresh day", the closest stand-in for the first answer after new data) changes nothing: `run` 5.58 s against 5.40 s, mid day 3.59 s against 3.54 s.
- The `brief` on the stock replay ledger returns a 175-byte envelope because the stored estimates come from an older engine. After one `run` for the day the same `brief` reads 22,409 estimate rows, returns 4,536 bytes and takes 1.48 s. The warm row is the realistic one.
- Inside `run` the named stages (wall, includes their own SQL): DelayForecast 1.21 s, `ledger.scores` 1.15 s, CampaignTotal 0.80 s, DefaultSegmentRanking 0.79 s, `append_estimates` 0.67 s, `run_view` 0.25 s, `calibrate` 0.11 s. The one heaviest query is the `score_memo` fill at 0.38 s.
- py-spy, inside `engine.answer` (3 runs pooled): `run` latest 931 samples, interpreter 47%, DuckDB native 30%, numpy/pandas native 17%, pyarrow 5%, pydantic-core 0.4%. `run` mid day 556 samples, 50 / 23 / 21 / 5 / 1%. `track-record` 412 samples, interpreter 74%, DuckDB 24%, numpy/pandas 2%. `brief` stock 83 samples, interpreter 90%, DuckDB 10%. DuckDB plus hand-off is 46% by timers, 35% by py-spy and 37% by cProfile for `run` latest. I trust the 35% to 46% range, not one point in it.
- 17% to 21% of `run` is already native numpy and pandas code. A Rust port gains nothing on that part unless it also replaces pandas.

## Startup and imports

| Item | Measured (3 runs) |
|---|---|
| Bare `python -c pass` | 0.057, 0.046, 0.053 s |
| `import duckdb` | 0.09 s |
| `import adperf.engine`, config, ledger (pandas, numpy, pydantic, pydantic-settings) | 0.58, 0.61, 0.61 s |
| `connect_ledger` (open, schema check) | 0.05 s |
| Process before the first answer, summed | about 0.8 s |
| `adperf serve`, process start to first `hello` 200 | 1.069, 0.993, 0.993 s |
| Same `serve`, a second `hello` on the open connection | 0.2 to 0.3 ms |
| `import adperf.cli` alone | 0.37 to 0.39 s |
| `import adperf.cli` plus service app and server | 0.88 to 0.96 s |

The module `adperf.cli` named in this table is now `adperf.commands`.

By `python -X importtime` (cumulative, overlapping, 3 runs), pandas is 333 ms, pydantic_settings 77, numpy 72, typer 66, duckdb 36. About 0.9 s of the 0.99 s to first `hello` is imports (inferred by subtraction: the import-only process takes 0.88 to 0.96 s). The ledger open, `icacls` call (18 ms alone) and server bind make up the rest. No heavy import happens late: no new top-level package loads during `engine.answer`.

The first answer after an upload commit was not driven end to end. The nearest proxy is the "fresh day" row above, which runs the same `engine.answer` compute. I did not read the commit route.

## Top 10 Python functions by self time

cProfile self time per run, mean of 3, DuckDB wrappers excluded. Multiply by about 0.78 to get real seconds for `run` latest (profiler overhead 1.28x). Cold memo unless stated.

`run`, 2026-01-31. Python-function self time totals 3.45 s, C builtins 0.60 s, DuckDB 2.38 s. The profile is flat. The top 10 below hold 1.37 s, 40% of Python self time.

| # | Function | Self s | Calls |
|---|---|---|---|
| 1 | `engine/_ledger.py:515 scores` | 0.388 | 1 |
| 2 | `json/encoder.py iterencode` (from `_digest`) | 0.269 | 84,183 |
| 3 | `engine/_segments.py:126 _beta_binomial_interval` | 0.114 | 4,352 |
| 4 | `engine/_delay.py:245 _finding` | 0.104 | 9,256 |
| 5 | `engine/_ledger.py:622 _to_row` | 0.092 | 14,755 |
| 6 | `pandas MultiIndex.get_loc` | 0.091 | 19,629 |
| 7 | `pandas arrow array factorize` | 0.088 | 201 |
| 8 | `engine/_segments.py:202 run` | 0.085 | 1 |
| 9 | `pandas string_arrow _from_sequence` | 0.079 | 225 |
| 10 | `engine/_capability.py:202 _upload_ids` | 0.062 | 4,464 |

`track-record`, 2026-01-31. Python-function self time 1.91 s. The top 10 hold 1.80 s, 94%.

| # | Function | Self s | Calls |
|---|---|---|---|
| 1 | `engine/_ledger.py:515 scores` | 0.737 | 2 |
| 2 | `engine/_calibration.py:164 scorecard` | 0.185 | 2 |
| 3 | `engine/_types.py:344 Score.forecast` | 0.177 | 1,661,568 |
| 4 | `engine/_types.py:351 Score.ape` | 0.166 | 553,856 |
| 5 | `engine/_calibration.py:174 <genexpr>` | 0.119 | 138,472 |
| 6 | `engine/_calibration.py:189 <genexpr>` | 0.116 | 553,888 |
| 7 | `engine/_types.py:246 AnalysisKey.parse` | 0.103 | 138,464 |
| 8 | `engine/_run.py:186 track_record` | 0.090 | 2 |
| 9 | `engine/_calibration.py:195 <genexpr>` | 0.073 | 553,888 |
| 10 | `engine/_calibration.py:190 <genexpr>` | 0.036 | 553,888 |

`brief`, 2026-01-31, warm memo. Python-function self time 1.37 s. The top 10 hold 0.99 s, 72%.

| # | Function | Self s | Calls |
|---|---|---|---|
| 1 | `json/encoder.py iterencode` (from `_digest`) | 0.240 | 91,555 |
| 2 | `engine/_ledger.py:681 _from_row` | 0.201 | 22,409 |
| 3 | `json/decoder.py raw_decode` | 0.151 | 22,409 |
| 4 | `json/__init__.py dumps` | 0.076 | 91,555 |
| 5 | `engine/_types.py:275 _digest` | 0.074 | 91,539 |
| 6 | `engine/_types.py:289 Estimate.estimate_key` | 0.070 | 45,904 |
| 7 | `json/encoder.py encode` | 0.059 | 91,555 |
| 8 | `engine/_brief.py:133 brief` | 0.052 | 1 |
| 9 | `engine/_ledger.py:736 <genexpr>` | 0.037 | 110,265 |
| 10 | `engine/_types.py:306 Estimate.estimate_id` | 0.034 | 45,366 |

py-spy agrees on the leaders: in `track-record` the `scores` loop lines (604 to 613) hold 28% of samples inside the answer; in `run` the JSON encoder is the top single line at 6.1% and `scores` is next at 4.7% plus 2.1%.

## Verdict on a Rust port

Upper bound = the answer if the Python share took zero time and SQL plus hand-off stayed. This is the most a port could give, so it overstates the gain. Cold memo, answer only.

| Answer | Now | Floor (SQL plus hand-off) | Max speedup | Absolute saving at most |
|---|---|---|---|---|
| `run` latest | 5.40 s | 2.45 s | 2.2x | 2.95 s |
| `run` mid day | 3.54 s | 1.32 s | 2.7x | 2.21 s |
| `track-record` | 2.74 s | 0.94 s | 2.9x | 1.80 s |
| `brief` (warm) | 1.48 s | 0.15 s | 10x | 1.34 s |

- **Answer compute.** A port cannot beat 2.2x to 2.9x on `run` and `track-record`, because 35% to 46% (`run`) and 35% (`track-record`) of the time is DuckDB, which is already native and already uses all cores. If Rust ran the Python share 10x faster (guess, not measured), `run` latest would take 2.75 s (2.0x) and `track-record` 1.12 s (2.4x). Part of the Python share is numpy and pandas native code (17% to 21% of `run`), so the real ceiling is lower still.
- **Where it pays most.** `brief` is 86% to 90% Python, so the ratio is large, but the absolute gain is 0.4 s to 1.3 s and it is the same hashing and row rebuild described below.
- **Cache hits.** The cached `run` envelope returns in 15 ms and the others in 3 ms (measured, in-process, second call). A port has nothing to win there. The answer cache means a cold compute happens only after the data or the engine code changes.
- **Startup.** 0.99 s to first `hello`, of which about 0.9 s is Python imports (pandas 0.33 s). A Rust binary would remove most of that, once per `adperf serve` start, or per command for a non-served CLI call (about 0.8 s each). This is the one place the port wins by a large ratio, and it is a fixed 1 s.
- **Serialization.** Pydantic JSON is 12 ms for the biggest envelope. Not a reason.

My read: the port is not justified by speed. The best case is about a 2x faster cold compute plus 1 s off startup, for a full rewrite of 5,898 engine lines plus every analysis. The Python time is also not a single kernel a port could replace: it is spread over object building, hashing and pandas lookups.

## What to do instead

Each item is measured as a cost. The saving is a ceiling taken from the Python time above, not a measured result. Nothing here was prototyped.

1. **`track-record`: replace the Score object loop with SQL.** `scores()` builds 138,472 `Score` dataclasses from `fetchall`, then `scorecard` walks them with generators that call `forecast` 1.66 million times and `ape` 554,000 times. The inputs already live in `engine.score_memo` joined to `engine.estimates`. An aggregate query for interval coverage and error per analysis and stratum would replace about 1.3 s of the 2.74 s (1.80 s of cProfile self time, scaled by the 1.37x profiler overhead). Ceiling: `track-record` falls to roughly the 0.94 s of SQL and hand-off.
2. **Stop recomputing estimate hashes.** `estimate_key` is a property that runs `json.dumps` plus sha256 on every access, and `estimate_id` calls it again. `run` makes 42,218 `estimate_key` calls for 14,755 estimates (2.9 each) and 84,183 `dumps` calls; `brief` makes 91,555 `dumps` calls to rebuild keys the ledger already stores in `estimate_id` and `estimate_key` columns. Computing each once per estimate, or reading the stored columns in `_from_row`, removes that JSON work. cProfile puts it at 0.49 s cumulative in `run` (7% of the profiled wall) and 0.82 s cumulative in `brief` (estimate_id alone), about a third of the profiled `brief`.

   `_from_row` (`_ledger.py`) rebuilds each `Estimate` and raises if it does not hash to its stored id. A fix must keep that check, for example by computing the key once per instance, not by trusting the stored columns.

3. **`brief`: rebuild fewer objects.** `current_estimates` turns 22,409 rows into full `Estimate` trees (JSON-decoding the evidence blob of each) and `brief` then keeps 5 picks. Filtering to the recommendable estimates in SQL before building objects would cut most of the 1.34 s. Ceiling: about 0.15 s.
4. **Lazy imports.** pandas is 0.33 s of the 0.99 s to `hello`. Importing it only on the paths that need it would shorten `serve` start and every short CLI call. Measure before doing it: `append_estimates` and the analyses use it on any `run`.

If a faster cold `run` still matters after these, the next step is pushing more of `_segments.py` and `_delay.py` (4,352 interval calls, 9,256 findings, per-row pandas `get_loc`) into vectorised or SQL form, not a language change.

## Checks on the numbers

- **Repeatability.** Three fresh processes per row. Total-answer spread is 3% or less (`run` latest 5.38 to 5.54 s). Payload hashes match across repeats, so each repeat did the same work (`run` latest 839,207 bytes every time).
- **Overhead.** Timer mode proxies 30 calls for `run`. cProfile and py-spy inflate wall time (1.28x to 1.5x and 1.24x) and are used for ranking and as cross-checks, not for the split.
- **Limiter.** The Python share is single-threaded. DuckDB runs on up to 16 threads, so a lower core count would raise the SQL share and shrink a port's bound further.
- **State.** Page cache is warm in every run. The score memo is empty in the cold rows and full in the warm rows; the warm rows are the lower SQL share, which makes a port look better, and the verdict holds on them (`run` bound 2.8x, `track-record` 3.6x).
- **Not measured.** The first answer after an upload commit through the service, the cost under concurrent requests, other ledgers (Conjura, GA4), and Linux or macOS, where import time and DuckDB threading differ.

## Result of the fixes (7 Dec 2026)

Three of the four fixes were made in Python, with every answer byte-identical. One was dropped. Method: fresh copy of the ledger per process (`replay.base.duckdb`, or `warmmemo.base.duckdb` for the warm `brief`), one process per answer, baseline and fixed code interleaved A then B for 5 pairs, median with min to max. "Total" is import plus ledger open plus answer, inside the process, so a lazy import is not hidden. Payload hashes (sha256 of the envelope JSON, first 16 hex) were equal for base and fixed in all 5 pairs: `run` 2026-01-31 `c2194a3a51f462eb` (839,207 B), `run` 2026-01-15 `086b59edd626dcf0` (835,157 B), `track-record` `34b869fbf7caf2f7` (4,735 B), warm `brief` `9a2ba5d7f687dc34` (4,536 B), `capabilities` `edb87ef5de6447e4` (1,811 B). The `track-record` for 2026-01-15 (`1afac6f619cf7193`) and the stock-ledger `brief` (`b62a2420427ce61c`) also match.

| Answer | Before, total s | After, total s | Change |
|---|---|---|---|
| `track-record` 2026-01-31, cold memo | 3.46 (3.35 to 3.47) | 1.32 (1.27 to 1.33) | 2.6x faster |
| `brief` 2026-01-31, warm memo | 2.37 (2.35 to 2.75) | 0.65 (0.65 to 0.66) | 3.6x faster |
| `run` 2026-01-31 | 6.56 (6.40 to 9.69) | 6.61 (6.37 to 6.84) | none |
| `run` 2026-01-15 | 4.41 (4.36 to 4.44) | 4.28 (4.27 to 4.40) | 3%, inside noise |
| `capabilities` 2026-01-31 | 1.32 (1.29 to 1.33) | 1.33 (1.31 to 1.34) | none |
| `adperf serve`, process start to first `hello` | 0.947 (0.940 to 1.004) | 0.627 (0.615 to 0.636) | 34% less |
| `import adperf.service.app` | 0.894 | 0.531 | 41% less |

n is 5 for every row. The `answer_s` column alone is misleading for `track-record` and `capabilities`: pandas now loads on first use inside the answer (about 0.3 s), so the answer alone reads slower while the process total does not.

What was done.

1. `track-record`: the scored forecasts are fetched as numpy columns (`score_table`) and grouped with numpy (`scorecard_table`). This replaces 138k `Score` objects and the generators. It is a column fetch, not a SQL aggregate, so `np.median`, `size_band`, the baseline-name intersection and the Python-order sums are the original ones, only fed arrays. A masked-array bug in the first draft (baselines missing on some forecasts came back as 0.0) shows only on a ledger where some estimates lack a baseline. The warm-memo `track-record` payload caught it, and a test now covers it. Gain at that commit alone: `track-record` 3.41 s to 1.29 s.
2. Cached `estimate_key` and `estimate_id`: dropped. Measured on its own commit, `run` 2026-01-31 6.45 to 6.78 s (noise), `run` 2026-01-15 4.44 to 4.25 s (4%), warm `brief` 2.39 to 2.19 s (8%, and it falls inside the next fix). That is under the 5% bar for `run`, and the profile's 7% of cProfile wall did not survive as a real saving. The `_from_row` integrity check is untouched.
3. `brief`: `current_estimates(..., ranked_only=True)` loads only the rank 1 and 2 estimates and the forecasts that share their analysis, subject and metric. That is 2,702 of 22,409 rows. `picks` and `recommend` read nothing else, and row order is kept, so the result is the same. The answer drops from 1.60 s to 0.22 s. A row outside that set is no longer integrity-checked by `brief`.
4. Lazy pandas: the engine modules and `mapping` import pandas inside the functions that use it. A test fails if the CLI, the ledger, or the service imports pandas. The first answer that needs pandas pays about 0.3 s, once per process.

Not measured: Linux or macOS, the first answer after an upload commit, concurrent requests, other ledgers.

## Rerun on main, 8 Dec 2026 (issue #59: 51 to 57 s reported)

Issue #59 reported 51 to 57 s for the first `run` on a copy of `data/replay.duckdb`. The 5.4 s above and that figure do not time the same thing, and the figure was not reproduced.

What each number times.

| Number | Times | Not included |
|---|---|---|
| 5.40 s (table above) | `engine.answer` in one process, ledger already open | Python imports (about 0.35 s now), ledger open (0.05 s), the JSON write |
| 6.56 to 6.61 s (fix results) | import plus ledger open plus answer, in process | Interpreter start, the front binary, printing |
| 51 to 57 s (issue) | first `run` in the packaging comparison of PR #58 | Setup and machine state were not recorded |

Rerun, same ledger (1,028,506 observation rows, 212,427 estimates, no `engine.score_memo`, so a cold memo), same as-of (2026-01-31, which is also the latest day, so omitting `--as-of` gives the same work), fresh copy of the ledger per run in `%TEMP%`, 16 logical cores, Windows 11, venv Python 3.12.7, duckdb 2.0.0.

| Measurement | Result |
|---|---|
| `adperf-engine run --as-of 2026-01-31`, wall, as a separate process, commit 5294cf3 (the profile's commit), 5 runs | median 8.71 s (8.33 to 10.61) |
| Same, main at 9a243dc, 5 runs, interleaved with the line above | median 8.71 s (7.93 to 10.52) |
| `adperf run` (front binary) and `adperf-engine run`, 2 runs each, no `--as-of` | 8.12 to 9.06 s |
| In process on main, 5 runs: import, ledger open, answer | 0.35 s, 0.05 s, 7.35 to 7.64 s (median 7.52) |
| In process on main with 16 busy processes competing for the cores, 2 runs | answer 15.1 and 15.4 s |

The envelope is 839,207 bytes in every in-process run, the same size as in the table above, so each run did the same work.

Reading.

- There is no code regression between the profile's commit and main: the two medians are equal, and every difference is inside the run spread. Every timed run here was a first run on a fresh ledger copy, so these numbers do not compare a first run with later ones; a review rerun gave 8.46, 8.25 and 7.95 s on three fresh copies.
- The answer is 7.5 s here against 5.4 s in the profile, 1.4x. The machine had background load (Windows reported 46% CPU use with nothing of mine running), and the same answer takes 2x longer with the cores contended. So a 1.4x gap is within what load explains (inferred, not rerun on an idle machine). The Python profile is still flat and led by `scores`, `_read_restatements` and the JSON key hashing, with 14.3 s of process CPU in 8.1 s of wall time, so the run uses about 1.8 cores.
- Fully contended cores cost 2x here, not 10x. Load alone does not account for 51 to 57 s.

What stays unexplained: the 51 to 57 s. It was not reproduced with the profile's recipe, on the profile's commit or on main. The packaging runs did not record the machine load, whether other builds ran at the same time, or the file location of the copied ledger. A slow first `run` that recurs should be reported with those three facts and `python -X importtime` output; with the recipe above it takes about 8 s on this loaded machine and 6.6 s as measured on 7 Dec.

## Cold `run` and `changes` made faster, answers unchanged (8 Dec 2026, #67)

Goal: make cold `run` faster without changing any answer, then do the same for `changes` (issue #67, 10.1 s). Method: in-process `engine.answer_run(con, as_of=2026-01-31, show=10)` and `engine.answer_changes(con, as_of=2026-01-31)` in a fresh process per run, on a fresh copy of the Criteo replay ledger (1,028,506 observation rows, 212,427 logged estimates, empty answer cache and score memo), 16 logical cores, Windows 11, Python 3.12.7, duckdb 2.0.0. Sides alternate A, B, A, B. Answer identity is the sha256 of the envelope's JSON (`model_dump_json`) plus its byte length.

### Baseline

| Answer | Runs | Median (min to max) | Bytes | sha256, first 16 hex |
|---|---|---|---|---|
| `run` 2026-01-31 | 6 | 6.9 s (6.57 to 7.62), CPU 13.5 to 14.8 s, about 2 cores | 839,207 | `3a682a447ec937a5` |
| `changes` 2026-01-31 | 5 | 7.8 s (7.49 to 8.17) | 551,734 | `892a5039de6cb225` |

No field of either envelope varies between runs: the hash was equal in every run of every candidate, so no field needed excluding. (The cached `run` answer zeroes `newly_logged`; the cold answer used here does not.) `changes` on 2026-01-12, 21 and 27 also matched the old code byte for byte (`42d08746...`, `9dd22aab...`, `09aff16a...`), which exercises the day, segment and shift branches (267 day steps, 535 segment steps, 78 shifts in the 31 January answer).

cProfile of the baseline `run` (8.7 s profiled): `scores` 0.67 s self and 1.37 s cumulative, building 69,232 `Score` objects only to feed `calibrate`; `_read_restatements` 0.54 s self for two reads; `_digest` 69,412 calls and 0.53 s cumulative; `CampaignTotal` re-running the whole 7-day `DelayForecast` (4,628 findings, 0.68 s). The machine was shared with other work: single runs reached 10 to 63 s while other jobs ran, so every comparison below is a pair measured back to back and the quiet-machine cluster is quoted.

### Attempts

All times are `engine.answer` seconds. "Pairs" is the number of interleaved A, B pairs.

| # | Hypothesis (mantra) | Change | A to B | Verdict |
|---|---|---|---|---|
| 1 | Do less: `calibrate` needs six columns, not 69k dataclasses | `calibrate` reads `score_table` columns and groups them with numpy | 7.23 to 6.17 median, 6 pairs, 5 of 6 faster | kept; `Calibration` repr identical on 4 as_of and strictness combinations |
| 2 | Don't do it again: `CampaignTotal` recomputes the delay forecast | `Snapshot.findings` keeps each (analysis, scope) | 6.37 to 5.67, 7 pairs | kept |
| 3 | Do it concurrently: calibration does not read analysis output | fit calibration on its own cursor in one worker while analyses run | 5.53 to 5.20 (7 pairs); quiet cluster 5.15 to 5.35 to 4.77 to 4.93 (10 pairs, 8 of 10 faster) | kept |
| 4 | Don't do it again: the 14-day restatement read is the 60-day read filtered | cut the shorter history from a longer one already read | first try 6 of 10 faster, median 0.16 s, not beyond spread; retried on the new head: quiet cluster 4.55 to 4.91 to 4.23 to 4.56, 9 of 12 faster | reverted once, then kept on the retry (see below) |
| 5 | Do it once: `estimate_key` and `estimate_id` rehash on every access | `cached_property`; hashed text unchanged | 20 pairs, 14 faster, median 0.2 s (4%) | kept; call count 69k to 30k explains the size |
| 6 | Do it less: `changes` slices and groups pandas frames 673 times | one groupby per sum for all campaigns, numpy slices per campaign | `changes` 7.34 (7.05 to 7.59) to 3.28 (2.95 to 3.34), 5 quiet pairs | kept |
| 7 | Shared encoder instance in `_digest` | not built | microbenchmark of 70k digests: 0.32 s to 0.27 s | dropped, below noise |

Attempt 4 is the one weak call. The first 10 pairs were inside the spread (median 0.16 s), so the change was reverted. The retry on the new head was run because the call count is exact (one 0.27 s query fewer) and 5 of 12 pairs fell in 40 to 60 s outliers from other jobs; the 4 quiet pairs and the quiet cluster agree with the predicted 0.28 s. It stays, with this caveat.

### Result, `run`

Final head against the starting code, 10 interleaved pairs, quiet machine:

| | Median | Min to max | Envelope |
|---|---|---|---|
| Before | 6.93 s | 5.83 to 7.30 | 839,207 B, `3a682a447ec937a5` |
| After | 4.33 s | 3.95 to 4.42 | 839,207 B, `3a682a447ec937a5` |

37% less wall time, 10 of 10 pairs faster, no overlap of the ranges. Process CPU fell from about 13.5 s to about 10.8 s, so the cores were not just kept busier. After: 2.4 cores in use, and the answer still spends most of it in DuckDB (`cut_stats`, `cells`, `totals`, the restatement read) and in building 14,755 estimate rows (`_to_row`, 0.75 s profiled).

### Result, `changes`

Eight pairs; the first three overlapped with other jobs (old 48 to 56 s, new 30 to 38 s) and are not usable. The five quiet pairs: 7.34 s (7.05 to 7.59) before, 3.28 s (2.95 to 3.34) after, same envelope. The limit was per-campaign pandas overhead: 22,848 frame getitems and 2,019 groupby sums in the `_findings` loop. `groupby().sum()` uses compensated summation, so the new code keeps pandas for every sum that adds several rows and only moves them out of the loop; the same rows are added in the same order. The remaining 3 s are `DelayForecast` (1.1 s), `cut_stats` called twice, `totals`, and the restatement read.

### Cache keys and ids

No logged id or cache-key input changed. The hashed text of `estimate_key` and `estimate_id` is the same (the envelopes, which carry the estimate ids, are byte-identical). The answer cache key includes a hash of the engine sources (`docs/design/engine-core.md`, "The answer cache"), so these commits miss the cache once on first use after upgrade; no version bump is needed because no analysis output changed.

### Guards

Counting tests, no clock: `tests/test_run_cost.py` fails on the previous code for each of: delay forecasts recomputed for one scope in a run, `Score` objects built by a run, more than two digests per estimate, and a shorter restatement read issuing its own query. `tests/test_changes_cost.py` fails on the previous code when a `changes` run groups frames in proportion to the number of campaigns (46 groupby calls with four campaigns against 40 with two; 40 and 40 after).

Not done: sharing one `delivery_as_of` scan between `cut_stats`, `cells` and `totals` (a temporary table needs a lifetime the frozen `Snapshot` does not have), running analyses concurrently with each other, caching `profile(snap)` (called twice in `changes`).
