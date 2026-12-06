# App screen routes: home, campaign, segments

Question: can the desktop app draw its first three screens from `adperf serve` in milliseconds, without pulling the 0.8 MB `run` answer and filtering it?

## Setup

A scratch copy of `data/replay.duckdb` (Criteo replay, 669 campaigns, as of 2026-01-31, 62 uploads, 212,427 logged estimates). The service ran in process, answers fetched over loopback HTTP, run by `scripts/check_screens.py <ledger copy> <scratch dir>`. Times are wall clock, median of 5 for warm reads, one pass over all 669 campaigns for cold ones. The machine was otherwise idle for the timed run.

## Which shape

Three shapes were weighed before code.

| Shape | Per request | Verdict |
|---|---|---|
| Slice the cached `run` answer | `run` with every claim kept is 8.15 MB and 152 to 236 ms to read | Not milliseconds |
| Recompute one campaign with the analyses | Cannot beat the snapshot load, most of the 5.3 s cold run, and gives other numbers: segment ranking pools its prior and dispersion across all campaigns, the totals share a calibration and a correlation fit | Wrong numbers, rejected |
| Own cache key per screen, filled from the run's logged estimates | A hit is the revision query (2.6 ms) plus a few KB; a miss reads one campaign's 34 to 37 logged estimates (5 ms) | Chosen |

`RunPayload.totals` is complete (1,311 claims); only `groups` is cut by `show`. So home slices the cached `run` answer, and campaign and segments read the estimates `run` already logged, through `engine.campaign_estimates`. No analysis runs for a screen. A screen's question carries the run's analyses and estimate names, so its key moves with the run's revision.

## Cross-check

`scripts/check_screens.py` compares every screen with `run?show=1000000` (every claim kept) and exits with the mismatch count. Result on the replay ledger, 0 mismatches:

| Compared | Count |
|---|---|
| Home rows and figures, in the run's order, equal to the run's total claims | 669 rows, 1,311 figures |
| Home `waiting` and unavailable groups equal to the run's | all |
| Campaign figures equal to the run's totals for that campaign | 669 |
| Day forecasts equal to the run's delay-forecast claims, by `estimate_id` and full number | 4,628 |
| Ranked claims equal to the run's, by campaign and cut | 4,464 (all of them) |
| Clear leads whose `Rec` equals the run's recommendation | 269 of 269 |
| Cuts with no clear lead, said as too close, thin or alone | 406 |
| Campaigns with segments and no totals (not on home), served by `segments/{id}` with an empty campaign page | 6 |

## Timings and sizes

| Request | Cold | Warm (median of 5) | Bytes |
|---|---|---|---|
| `home?limit=25`, nothing cached before (runs `run` first) | 5.95 s | 5.2 ms | 25,351 |
| `home?limit=25`, `run` cached | 81 ms | | |
| `home?limit=1000` (all 669 campaigns) | | 14.7 ms | 628,563 |
| `campaigns/{id}`, `run` cached (median, p95, max over 669) | 66.5, 90.6, 261 ms | 5.4 ms | 4,369 (largest 4,488) |
| `segments/{id}`, `run` cached (median, p95, max over 669) | 71.2, 86.7, 256 ms | 5.5 ms | 3,964 (largest 4,500) |
| `run` default (what the app pulled before) | 5.3 s | 24 ms | 839,203 |
| `run?show=1000000` | 13.4 s | 236 ms | 8,151,989 |

Cold here means the screen had no cached answer: the request returns 202, the writer thread builds it, the client polls the job every 10 ms and reads again, so the figure includes up to one poll interval and two HTTP round trips. What limits a warm read is the revision query plus one round trip; the payload parse is small. Home is 33 times smaller than `run` for a page of 25 and a campaign or segments screen is about 200 times smaller. Measured once, on one machine.

## Left out

- The 30-day (final) horizon: this ledger has too little restated history, so the run reports it unavailable and the campaign screen lists that group under `unavailable`.
- `adperf campaign` and `adperf segments` commands.
- Segments `metric` filter: every cut carries its metric and the client filters.
- A campaign id that two platforms or accounts share is refused with 404 `no_such_campaign`.
