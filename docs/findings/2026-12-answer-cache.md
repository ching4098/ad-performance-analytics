# Answer cache: the same question, asked again, costs milliseconds (6 Dec 2026)

Before this change every `run`, `track-record`, `capabilities`, `brief` and `changes` recomputed from the ledger, even when nothing had changed. A repeat `run` took about 6 s. The service in `docs/design/interface.md` would have paid that on every home view. This is engine work item 4.

## Answer

The engine now stores each answer's contract payload in the ledger, under a key built from what the answer reads. An unchanged ledger answers the second time from that row. A change to any input makes the old row unreachable, so there is no invalidation step to forget.

Public calls: `engine.answer_run`, `answer_track_record`, `answer_capabilities`, `answer_brief`, `answer_changes`. The CLI uses them. The `*_view` builders and `engine.run` are unchanged and still compute.

## Numbers

Real data: a copy of `data/replay.duckdb` (1,028,506 upload rows, 62 uploads, 228,528 estimates once logged), as an old-style warehouse that `connect_ledger` migrates. Windows 11, 16 cores, Python 3.12, DuckDB 2.0, warm OS cache. Each cell is the median of 5 calls, with the range under it. The ledger is opened with `connect_ledger` on every call, as the CLI does. Before is main at `edc7cfa`, measured again beside the after run (load average 1% to 2%). An earlier before run at 76% processor load matched within 2%.

| Command | Before, in process | After, hit, in process | Before, CLI process | After, hit, CLI process |
|---|---|---|---|---|
| run | 6,332 ms (5,849 to 6,624) | 59 ms (52 to 78) | 5,959 ms (5,914 to 6,044) | 906 ms (895 to 934) |
| track-record | 2,392 ms (2,348 to 2,550) | 42 ms (41 to 50) | 3,001 ms (2,983 to 3,020) | 887 ms (878 to 896) |
| capabilities | 894 ms (869 to 1,041) | 46 ms (43 to 46) | 1,378 ms (1,371 to 1,402) | 881 ms (877 to 887) |
| brief | 1,426 ms (1,420 to 1,493) | 42 ms (40 to 44) | 2,334 ms (2,328 to 2,342) | 877 ms (871 to 881) |
| changes | 8,625 ms (8,348 to 8,689) | 52 ms (49 to 61) | 7,937 ms (7,877 to 8,073) | 880 ms (874 to 895) |

On a connection that is already open, a hit costs 22 ms for `run` (839 KB payload), 10 ms for `track-record` and 10 ms for `capabilities`. The first call after a change is a miss and costs what it did before, minus the saving under "Do it less": `run` 5,127 ms, `track-record` 2,267 ms, `capabilities` 698 ms, `brief` 1,484 ms, `changes` 6,987 ms (one call each).

After a decision, `run` answers in 23 ms with the new verdict. `brief` recomputes once (2.5 s), then answers in 11 ms.

Text and `--json` output of all five commands are byte-identical to main on the same ledger, on the first call and on the cached call (`cmp`, 20 files). The JSON validates against the contract (`AnyEnvelope`).

## What limits the number

- **In process, a hit.** About 7 ms for the connection and DDL in `connect_ledger`, 7 ms for the second `ensure_schema` in the answer call, 3 ms for the revision query, 2 ms to read the row and 8 ms for pydantic to parse the 839 KB `run` payload. Text rendering is 0.6 ms. Nothing is near the 100 ms target.
- **CLI process.** About 0.88 s, of which 0.7 to 0.8 s is importing `adperf.engine` and the CLI (the service design worker measured 669 to 916 ms). The cache cannot lower that. A resident service can.
- **A miss.** No single hot spot. cProfile of a repeat `run`: delay forecasts 2.0 s, campaign totals 1.7 s, segments 1.2 s, restatements 1.2 s (four calls), scores 1.0 s, appending estimates 0.85 s (14,755 rows built, none new). `changes` adds 3.0 s of daily series and 5.5 s of per-campaign findings.

## Design

- **Revision.** Derived from rows, nothing to bump: the row count of `raw.upload_delivery`, the (id, rows) list of `engine.uploads`, a count of logged estimates, and the decisions' (id, verdict, time). A counter column was rejected because a writer has to remember to bump it, and a new writer will not.
- **Estimates are scoped to what the answer reads.** `run` counts estimates of its own analyses at or before its `as_of`. `changes` counts `change` estimates. `capabilities` counts none. `track-record` and `brief` count all. So running `changes` does not make the next `run` recompute, and running a later day does not disturb an earlier one. Running an earlier day for the first time does change a later day's calibration, and the later answer recomputes.
- **Key.** Command, `as_of` as asked, parameters (`show`, `limit`, `since`), the analysis keys with their versions, the engine version, the contract version, a hash of the engine and contract source files, the revision, and the decisions for the commands that use them. A bump of any of these is a miss. The source hash covers a change to wording that no version number marks.
- **Where.** `engine.answers` in the ledger (`cache_key`, `command`, `identity`, `code`, `payload`). The payload is the contract envelope as JSON. A miss replaces the older row for the same question and drops rows from other engine code.
- **`run` writes.** It logs estimates, so the answer is stored under the revision read after the compute. The stored copy says `newly_logged: 0`, which is what a repeat reports. The caller of the miss sees the real count.
- **A decision does not recompute `run`.** `run` is keyed without decisions. Verdicts are read from `engine.decisions` and set on the recommendations every time, hit or miss.
- **Safe without a lock.** DuckDB lets one process hold the file, so no other writer can change the ledger between the lookup and the store.

## Do it less (measured before and after)

Four calls to `Snapshot.restatements` in one `run` ask for only two distinct histories (60 days for the capability profile and the 30-day forecast, 14 days for the 7-day forecast and the totals). The snapshot now keeps each history it has read for the rest of that run. Five runs on the replay copy, alternating: `run` 5,745 ms before, 5,255 ms after (median); `changes` 8,192 ms before, 7,699 ms after. That is 0.5 s, about 9%, on a miss.

Skipping estimates that are already logged was not done. The engine has to build them to know their keys, and the cache already removes the repeat.

## What is not claimed

- A row edited in place in `raw.upload_delivery` or `engine.estimates` (same row count) is not noticed. The ledger is append-only through the engine, and a replaced upload keeps its id and row count.
- The first call after an upload still takes the full 6 s for `run` and 7 s for `changes`. The service should run it as a job and keep the last answer on screen. A cheaper miss is the next piece of work, and the profile above says where it is (no one function above 2 s).
- `track-record` and `brief` count all estimates, so the first `changes` at a new `as_of` makes each recompute once (2.4 s and 1.4 s).
- A cached read is a write when it misses. Read views must not run on a read-only connection.
- `engine.answers` holds one stale payload per question until that question is asked again. The `run` payload is 839 KB.
- Measured on one machine, one ledger, one process at a time.
