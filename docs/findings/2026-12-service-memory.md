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

Labels: **measured** means observed in these runs. **Inferred** means reasoned from measurements and not tested. **Guess** means neither.

## Baseline against the issue

| | Issue | Here (5 runs) |
|---|---|---|
| Peak working set | 1,090 MB | 1,064 MB (1,061 to 1,065), 2% under |
| Time for 12 cold answers | 76 s | median 57.0 s (54.1 to 74.5) |

The peak reproduces within 3% (measured). The time does not reproduce at the median: one run in five took 74.5 s, which matches the issue, and four took 54 to 60 s (measured). The spread is 36% of the median and the machine was shared, so the 76 s is the slow end of this machine's range, not a different code path (inferred, not rerun on an idle machine). A single-process sampled run before the batch also gave 56.6 s and 1,063 MB (measured). Comparisons below use the interleaved medians, not the issue's 76 s.

## Measurement

Each cell is the median of 5 runs, range below.

| memory_limit | Peak (MB) | Against base | Time (s) | Against base |
|---|---|---|---|---|
| none (base) | 1,064 (1,061 to 1,065) | | 57.0 (54.1 to 74.5) | |
| 768MB | 1,067 (1,061 to 1,078) | +0% | 99.6 (97.4 to 113.3) | +75% |
| 1GB | 1,221 (1,211 to 1,255) | +15% | 84.5 (81.6 to 86.7) | +48% |
| 1.5GB | 1,046 (1,040 to 1,061) | -2% | 51.9 (50.5 to 59.7) | -9% |

The bar for shipping was a cut of 30% or more in the peak for at most 10% more time. No value comes close (measured). The peak ranges of base, 768MB and 1.5GB overlap. 1GB is worse.

Why the peak does not move. At the end of a 768MB run DuckDB accounts for 50 MB (152 MB in the base), yet the process working set is 403 to 565 MB, median 405 (measured, 5 runs). The gap suggests the peak is memory outside DuckDB's buffer manager: result hand-off to pandas and pyarrow, and the native allocator's retained heap, as the issue found (inferred, not isolated by a run). A limit only bites once it is tight enough to force spilling, which is what the issue saw at 512MB (878 MB peak, 135 s, the issue's figures). The extra time at 768MB (+75%) is consistent with spilling (inferred: spill was not measured) and comes with no peak gain (measured). So the limit looks like the wrong lever for a heap DuckDB does not own (inferred).

What else the numbers could be measuring, and the check:

- Errors or skipped work: every run returned 12 answers (measured). Time rose with a tighter limit, as spilling predicts (inferred).
- A setting that did not apply: DuckDB's own accounting at the end of a 768MB or 1GB run is 50 to 54 MB against 152 MB in base, so the limit took effect (measured).
- Noise (measured): peak spread, as a share of the median, is 0.4% in base, 1.6% at 768MB, 3.6% at 1GB and 2.0% at 1.5GB. Time spread is 36% in base (one 74.5 s run), 16% at 768MB, 6% at 1GB and 18% at 1.5GB. The 768MB and 1GB time increases (+75%, +48%) exceed these spreads, since their ranges do not overlap base's 54.1 to 74.5 s. The 1.5GB time change (-9%) is inside its own spread, so it is not a result.

## Answers match across limits, but the 12-answer hash is not a usable gate

Hashing the 12 reports of a run gave a different digest on almost every run, in the unmodified base as well (5 runs, 5 digests; measured). Per-answer hashing during the study found (not saved) that a single cold answer is stable (3 of 3 runs equal) and that a sequence of 5 days (26 to 30 Jan) gives identical digests across base, 768MB, 1GB and 1.5GB. A sequence of 12 days (`as_of` 20 to 31 Jan) diverged between two base runs from the 9th answer onward (`as_of` 2026-01-28), and the 768MB run diverged at the same two positions as the base runs.

That sequence divergence was observed during the study but the per-answer output was not saved, so it is unconfirmed here. If it holds, the memory setting does not change answers and the differences come from the code. A separate bug fix is investigating it. What is saved: the 12-answer digest of each of the 20 runs, in `results.jsonl` (measured).

## Child process: can it work with the ledger lock?

Spike (`spike.py`, a fresh scratch copy of `data/replay.duckdb`, DuckDB 2.0.0, Windows, repo venv). Process A holds the file with `duckdb.connect`, process B opens it with `duckdb.connect`, with and without `read_only=True`. The spike does not go through `connect_ledger`. Output is saved as `spike-output.txt` next to `results.jsonl` (measured):

| A holds | B opens read-write | B opens read-only |
|---|---|---|
| read-write | fails, `IOException: Cannot open file` | fails, same error |
| read-only | fails, `IOException: Cannot open file` | opens |
| nothing | opens | opens |

On this DuckDB and OS, a read-write holder locks out a second process, reader or writer (measured). The service holds the ledger read-write for its whole life: `Service.__init__` calls `connect_ledger`, the writer thread in `service/jobs.py` and every HTTP reader (`Service.reader`) share it through cursors (read from the code, not run in this study). A recompute writes (answer cache, estimates, score memo), so a child that writes needs the file.

What the service would have to give up:

1. Close the ledger around each recompute, so the child can open it. Every read route fails or waits for the whole recompute (about 5.4 s for `run` on a warm-memo ledger, measured in `2026-12-cold-run-profile.md`; longer cold).
2. Or let the child work on a copy and send results back. The parent would copy 129 MB per recompute (copy cost not timed), then replay the child's writes, which duplicates the answer-cache, estimate and score-memo logic.
3. Either way the parent still receives the answer and holds it, but the child's heap goes back to the OS when it exits (inferred from how processes work, not tried).

Cost against value: the first form removes the service's "reads stay up during a recompute" behaviour to win back memory that is only a high-water mark on a laptop (inferred). Not built. If the 1.4 GB matters enough later, a cheaper first move to try (guess, not measured) is restarting the service after N recomputes, which needs no ledger hand-off.

## Reproduce

Harness (outside the repo): `peak2.py` (the issue's `peak.py` plus a report hash), `run1.sh`, `batch.sh`, `seq.py`, `spike.py`, in a scratch folder. Raw output: `results.jsonl`, `loads.txt`, `smoke.jsonl`, `spike-output.txt`. Run with `PYTHONPATH` set to the worktree `src` and a scratch copy of `replay.duckdb`.
