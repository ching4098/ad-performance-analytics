# Does a memory_limit cap the service's memory? No (12 Dec 2026, issue #21)

Question: `adperf serve` climbs to about 1.4 GB across cold recomputes (issue #21). The issue left three options open: a `memory_limit` on the service, recompute in a short-lived child process, or narrower history windows. This study settles the first two by measurement and a spike. The third changes analysis output and was not tried.

## Answer

| Option | Verdict |
|---|---|
| `memory_limit` at 768MB, 1GB, 1.5GB | Does not cut the peak. 768MB: -0% peak, +75% time. 1GB: +15% peak, +48% time. 1.5GB: -2% peak, -9% time (noise). Not shipped. |
| Recompute in a child process | Cannot work while the service holds the ledger open. It needs the service to close the ledger for every recompute. Not built. |
| Narrower windows | Not tried. Changes output. |

No code changed. The service keeps DuckDB's default memory setting.

## Method

The issue's own method. In-process `engine.answer(con, plan_run(as_of=d))` on a scratch copy of `data/replay.duckdb` (129 MB, 1,028,506 observations, 31 days), answer cache empty. One fresh process per measurement, 12 cold answers (`as_of` 2026-01-20 to 2026-01-31), peak working set from `GetProcessMemoryInfo`. The limit is set with `SET memory_limit` after `connect_ledger`. Configurations alternate in rounds (base, 768MB, 1GB, 1.5GB), 5 rounds, 20 runs. Windows 11, 16 logical cores, Python 3.12.7, duckdb 2.0.0. Sampled processor load between runs: 8% to 57%.

## Baseline against the issue

| | Issue | Here (5 runs) |
|---|---|---|
| Peak working set | 1,090 MB | 1,064 MB (1,061 to 1,065), 2% under |
| Time for 12 cold answers | 76 s | median 57.0 s (54.1 to 74.5) |

The peak reproduces within 3%. The time does not reproduce at the median: one run in five took 74.5 s, which matches the issue, and four took 54 to 60 s. The spread is 38% of the median and the machine was shared, so the 76 s is the slow end of this machine's range, not a different code path (inferred, not rerun on an idle machine). A single-process sampled run before the batch also gave 56.6 s and 1,063 MB. Comparisons below use the interleaved medians, not the issue's 76 s.

## Measurement

Each cell is the median of 5 runs, range below.

| memory_limit | Peak (MB) | Against base | Time (s) | Against base |
|---|---|---|---|---|
| none (base) | 1,064 (1,061 to 1,065) | | 57.0 (54.1 to 74.5) | |
| 768MB | 1,067 (1,061 to 1,078) | +0% | 99.6 (97.4 to 113.3) | +75% |
| 1GB | 1,221 (1,211 to 1,255) | +15% | 84.5 (81.6 to 86.7) | +48% |
| 1.5GB | 1,046 (1,040 to 1,061) | -2% | 51.9 (50.5 to 59.7) | -9% |

The bar for shipping was a cut of 30% or more in the peak for at most 10% more time. No value comes close. The peak ranges of base, 768MB and 1.5GB overlap. 1GB is worse.

Why the peak does not move. At the end of a 768MB run DuckDB accounts for 50 MB (150 MB in the base), yet the process holds 559 MB. The peak is memory outside DuckDB's buffer manager (result hand-off to pandas and pyarrow, and the native allocator's retained heap, as the issue found). A limit only bites once it is tight enough to force spilling, which is what the issue saw at 512MB (878 MB peak, 135 s). That is the cost, not a cap: 768MB already spills (+75% time) with no peak gain. So the limit is the wrong lever for a heap DuckDB does not own.

What else the numbers could be measuring, and the check:

- Errors or skipped work: every run returned 12 answers. Time rose with a tighter limit, as spilling predicts.
- A setting that did not apply: DuckDB's own accounting at the end of a 768MB or 1GB run is 50 to 54 MB against 152 MB in base, so the limit took effect.
- Noise: peak spread is under 2% inside every configuration except 1GB (3.6%). The time spread is large only in base (one 74.5 s run).

## Answers are identical, but the 12-answer hash is not a usable gate

Hashing the 12 reports of a run gave a different digest on almost every run, in the unmodified base as well (5 runs, 5 digests). Cause found by hashing each answer: a single cold answer is stable (3 of 3 runs equal), and so is a sequence of 5 days (26 to 30 Jan) across base, 768MB, 1GB and 1.5GB (identical digests per day). A sequence of 12 days (19 to 30 Jan) diverges between two base runs from the 9th answer onward, and the 768MB run diverged at the same two positions as the base runs. So the limit does not change answers, and the differences come from the code, not from the memory setting. The sequence-dependent difference is a separate defect that this study did not diagnose. It starts at the 9th answer of a 12-answer sequence (as_of 2026-01-27) and needs its own issue.

## Child process: can it work with the ledger lock?

Spike (scratch copy, DuckDB 2.0.0, Windows). Process A holds the ledger, process B opens the same file:

| A holds | B opens read-write | B opens read-only |
|---|---|---|
| read-write | fails, `IOException: Cannot open file` | fails, same error |
| read-only | fails | opens |
| nothing | opens | opens |

DuckDB allows one read-write process per file, and a read-write holder also locks out readers. The service holds the ledger read-write for its whole life: `Service.__init__` calls `connect_ledger`, the writer thread in `service/jobs.py` and every HTTP reader (`Service.reader`) share it through cursors. A recompute writes (answer cache, estimates, score memo), so a child that writes needs the file.

What the service would have to give up:

1. Close the ledger around each recompute, so the child can open it. Every read route fails or waits for the whole recompute (about 5 s warm, longer cold).
2. Or let the child work on a copy and send results back. The parent would copy 130 MB per recompute, then replay the child's writes, which duplicates the answer-cache, estimate and score-memo logic.
3. Either way the parent still receives the answer and holds it, but the child's heap goes back to the OS when it exits. That part would work.

Cost against value: the first form removes the service's "reads stay up during a recompute" behaviour to win back memory that is only a high-water mark on a laptop. Not built. If the 1.4 GB matters enough later, a cheaper first move to try (a guess, not measured) is restarting the service after N recomputes, which needs no ledger hand-off.

## Reproduce

Harness (outside the repo): `peak2.py` (the issue's `peak.py` plus a report hash), `run1.sh`, `batch.sh`, `seq.py`, `spike.py`, in a scratch folder. Run with `PYTHONPATH` set to the worktree `src` and a scratch copy of `replay.duckdb`.
