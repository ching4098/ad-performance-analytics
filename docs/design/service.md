# The local service

`adperf serve` runs one process that owns the product ledger (`data/ledger.duckdb`) and answers over loopback HTTP. A desktop app gets answers in milliseconds, and exactly one process writes the ledger. The terminal interface and the script commands are clients of it. `adperf/backend.py` picks the service when `service.json` names a process that answers `/hello`, and otherwise runs in process. A 202 is waited on (events cursor, then the job route) and the script command prints the finished job's `result` envelope, the same one an in-process call returns, so a first `run` on a cold ledger prints its real `newly_logged` and a decision named by a prefix prints the full id and the recommendation text; a recompute job that failed makes the script command ask the route again, and the 500 failed prints the failure and exits 1. A product command with no route (`ingest upload --mapping`) runs in process, so while the service holds the ledger it prints one line naming `adperf service stop`.

## Run it

```
adperf serve                 # runs until stopped, Ctrl-C, or 10 minutes with nothing to do
adperf service status        # exit 0 and the version when it answers, 1 otherwise (--json for the envelope)
adperf service stop          # finishes queued writes, closes the ledger, then exits; "no service is running" is also exit 0
```

`serve` opens the ledger, binds `127.0.0.1` on a port the OS picks, starts answering, and writes `service.json` last. Start-up is all or nothing: if anything fails after the ledger opens (an unwritable state directory, an ACL that cannot be restricted, `icacls` missing), the service stops its threads, releases the ledger, prints one `error:` line and exits 1. It never keeps running without a `service.json` that names its token. A second `adperf serve` on the same ledger exits 1 with the pid and port of the first. DuckDB's own file lock is the guard: while the service holds the file no other process can open it, not even read-only. The research commands (`load`, `build`, `query`) use `warehouse.duckdb`, a different file, so they keep working.

Settings (environment `ADPERF_*` or `.env`):

| Setting | Default | Meaning |
|---|---|---|
| `service_idle_seconds` | 600 | Exit after this long with no request and no job. An open `events` poll counts as a request |
| `service_origins` | `[]` | `Origin` values allowed through (for a WebView, for example `tauri://localhost`) |
| `service_dir` | per user, see below | Where `service.json` lives |

`service.json` is in a per-user state directory, never in `data_dir` (which may sit in a repository or a shared folder): `%LOCALAPPDATA%\adperf\<8 hex of sha1(ledger path)>\` on Windows, `~/Library/Application Support/adperf/<same>/` on macOS, `$XDG_STATE_HOME/adperf/<same>/` elsewhere. It holds `{pid, port, token, service_id, engine, contract}`. It is replaced atomically, removed on clean exit only if it still names this service, and left behind by a crash. A stale file is harmless, and `adperf service stop` removes it. A missing file means no service is running. A file that exists but cannot be read, does not parse, or holds a pid or port outside its range is not read as "not running", since that would hide a running service: `read_info` refuses with `env.service_state_corrupt` (exit 1, step "Remove service.json and start the service again"), and `status` and every served command print that one line. `stop` removes a file that was read but does not parse, since no service can be reached through it, and says a service may still be running without it. A file it cannot read is kept, since the error may pass, and `stop` prints the refusal. `write_info` flushes and fsyncs the partial file before it replaces `service.json`, so a power cut cannot leave an empty file in its place. `status` and `stop` call a file stale only when its recorded pid is gone, its port refuses the connection, or something that is not this service answers there (not HTTP, not a `hello`, or a non-200). A service whose pid is alive and whose port does not refuse, but which has not answered a `hello` yet, is reported as silent ("running, but has not answered yet"), and its file is kept. `status` and `stop` wait up to 15 s for it and say so on stderr; a served command only checks that the pid is alive and the port accepts a connection. The verdicts and the 2 s first wait are fixed in `docs/contract/service-probe.json`, and the Python and Rust clients each test their own against it.

`stop` is the last step of a drain, in this order: stop accepting requests, wait for the requests already running, finish the queued and running jobs, close the ledger, remove `service.json`, exit. `service stop` returns when the file is gone, so the ledger is free by then and an immediate `adperf serve` starts.

How the request wait works, and why. A handler reads through a cursor taken from the ledger's one parent connection, and DuckDB refuses to close that connection while another thread is inside a call on it (`ResourceInUseException`, measured: 5 of 12 stops with ten clients polling). So once stop begins:

- A new request, or a read that has not yet taken its cursor, gets `503` with `service.stopping`. Connections already open (keep-alive) can still deliver one, so the refusal is typed, not a dropped socket or a 500.
- A long poll on `events` is released at once.
- Stop waits up to 5 seconds for the requests in flight. A read still running after that has its cursor interrupted and answers 503 `service.stopping`; stop waits 2 more seconds.
- The ledger is then closed under the lock that hands out cursors. If the close still fails, the failure is logged and stop carries on: `service.json` is removed and the process exits, so a failed close never leaves a service that looks alive.

Handler threads stay daemon threads. They are idle in a keep-alive read when stop finishes, and joining them would hold the exit for the 10 second header timeout of every idle client. They hold no cursor by then. They still reference the closed connection at interpreter exit, so a stop under traffic prints DuckDB's `nanobind: leaked ...` lines to stderr (measured on every one of 20 stops with ten clients polling; the exit code is 0). Closing the open sockets to end those threads first was tried and replaced the lines with `BrokenPipeError` tracebacks from handlers cut off mid-reply, so it was not kept.

## Auth model

Every request needs all three of these, checked in this order.

1. `Host` exactly `127.0.0.1:<port>`, else 421. A page on a rebound DNS name sends its own `Host` and fails here.
2. No `Origin` header, or one in `service_origins`, else 403. Browsers send `Origin` on cross-origin requests; the script commands and native clients send none.
3. `Authorization: Bearer <token>`, compared with `hmac.compare_digest`, else 401 with an empty body. The token is `secrets.token_urlsafe(32)`, new on every start. It is never read from the query string (URLs leak into logs and history).

No CORS header is ever sent, and `OPTIONS` answers 405, so a page cannot read a response or pass a preflight. Responses carry `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. `POST` bodies must be `application/json` (an upload may also be `application/octet-stream`), which a plain HTML form cannot send. Body limits: 1 MB, 256 MB for `uploads/preview`. The header read timeout is 10 seconds. A response sent while the request body is unread (a refusal before the body is read) closes the connection, so the unread bytes are never taken for the next request.

`service.json` is user-only. On POSIX the directory is 0700 and the file 0600, verified after creation. On Windows the directory's inherited ACL is removed and only the current user is granted, then verified by reading the ACL back; the service refuses to start if the check fails.

## Concurrency

One writer thread owns a write cursor and a job queue (`commit_upload`, `decide`, `recompute`). Reads use their own DuckDB cursors and never wait on it. A read of a question that has an answer in the cache (`engine.answers`) costs 20 to 60 ms. Reads issue no DDL: `ensure_schema` skips itself when the schema stamp on the ledger matches (two cursors running the DDL at once raised `Catalog write-write conflict`, measured). A job that is queued or running for the same question is reused, not duplicated.

When a read misses the cache it never blocks for the seconds a recompute takes:

| Status | Body (`data.state`) | Meaning |
|---|---|---|
| 200 | the route's payload | Fresh answer for the ledger as it is now |
| 200 | `empty` (`Empty{reason}`) | Nothing has been uploaded yet, so no job is queued. `reason.code` is `no_uploads` and its next step is "Choose an export". Every answer route above answers this way |
| 202 | `stale` (`StaleAnswer{job, answer}`) | The last answer for this question, from an older ledger, and the recompute job that will replace it |
| 202 | `computing` (`Computing{job}`) | No answer exists yet; wait for the job |
| 500 | `failed` (`Failed{job, say}`) | The recompute for this question failed on this ledger. The service remembers the failure per question and ledger revision and returns it on every read instead of queuing the same job again. A write that changes the ledger (an upload, a decision) moves the revision, and the next read tries again |

A finished job keeps its `result` for `RESULT_TTL` (60 s) and then drops it; the record (`id`, `kind`, `state`, `say`) stays under the `KEPT` cap of 200, and `jobs/{id}` then returns a plain `Job` in state `done`, except for a decide job and a commit job: for those the service reads the truth again from the ledger (the recorded decision by its full id, the upload row by its id, with `rows_written` 0 when this commit skipped an already loaded upload) and still returns a `FinishedJob`, so a client reading late prints what the in-process command prints. The result is not dropped when a reader takes it: two clients can wait on one recompute job (the service reuses a job for the same question), and each must read the same `result`, because only the job's result holds the first computation's `newly_logged` (a re-read of the route says 0). A client that finds a done job without a result asks the route again, which is the cached answer. Both 202 bodies name a `Job`; the 500 names the failed one. Watch `events` for its `JobChanged` and read again. `LedgerChanged` says a newer answer exists.

## Routes

Every response is an `Envelope` of the contract (`1.16.0`). A refusal of a value the caller sent, in the query, the path or the body, is `Envelope[RefusalPayload]`: the `Say` plus `kind`, `field` and `next_steps`, with the status from `adperf.errors.RULES` (400 for a bad value, 404 for an unknown recommendation, 409 for an upload that is unknown or blocked). Other errors (an unknown route, a missing campaign, a body over its limit) are `Envelope[Say]` with a code `service.<name>`. Auth failures have no body. Each route declares the parameter model it takes (`Route(handler, params=...)` in `service/routes.py`, built from the types in `adperf.inputs`), the dispatcher builds it before the handler runs, and a handler never sees a raw string.

| Route | Verb | Answer |
|---|---|---|
| `hello` | GET | `HelloPayload{contract, engine, service_id}`; `service_id` changes each start, so a client resets its state when it does |
| `run?as_of=&show=` | GET | `RunPayload` (`engine.answer_run`) |
| `home?as_of=&limit=&offset=` | GET | `HomePayload`: one page (default 50) of campaigns in the run's order, each with its conversions and cost-per-conversion `Figure`s, plus `total`, `waiting` (pending recommendations) and the unavailable groups |
| `campaigns/{id}?as_of=` | GET | `CampaignPayload`: the campaign's totals and, per delay-forecast horizon, one `DayForecast` per delivery day. 404 `no_such_campaign` for an id the ledger never logged or several campaigns share, before any job is queued |
| `segments/{campaign}?as_of=` | GET | `SegmentsPayload`: each cut's ranked claims and a `Lead`: `Clear` carries the run's own `Rec` (its verdict follows decisions at once), `Unclear` says `too_close`, `thin` or `alone` in an engine sentence |
| `readiness?as_of=` | GET | `CapabilitiesPayload` |
| `recommendations?as_of=&limit=` | GET | `BriefPayload`: the pending `items`, the follow-ups, and `decided`, the day's picks that have a verdict, newest decision first |
| `changes?as_of=&since=` | GET | `ChangesPayload` |
| `track-record?as_of=` | GET | `TrackRecordPayload` |
| `uploads?as_of=` | GET | `UploadsPayload{uploads}`: one `UploadRow{upload_id, file, platform, breakdown, known_at, rows}` per upload the ledger holds, oldest `known_at` first. With `as_of`, only uploads known by that day, and the envelope `as_of` is that day. Without it, `as_of` is the latest `known_at`. An empty ledger answers `Empty` like every answer route |
| `why/{estimate_id}` | GET | `ExplainPayload`, with `sources` naming each evidence upload the ledger records (an id with no upload row has none); 404 for no or several matches |
| `decision` | POST `{id, verdict, note?, as_of?}` | `Rec`. `verdict` is `approved`, `rejected` or `pending`; `pending` undoes a decision (the row leaves `engine.decisions`, so the pick is back in the brief's `items`, and an approval's follow-up and note go with it) and is a no-op for one nobody decided. Waits up to 2 seconds for the write; otherwise 202 and a `Job`. Repeating a decision gives the same answer |
| `uploads/preview` | POST | `UploadPreview`, nothing written. Body: JSON `{path, platform?, known_at?, currency?, dimensions?}` (`platform` is a key from `platforms.PLATFORMS` or `auto`, which scores each platform mapping's own headers against the file and falls back to `generic` on a tie or no match) for a local file, or the file's bytes as `application/octet-stream` with `?name=&platform=&known_at=&currency=&dimension=name=Header` |
| `uploads/commit` | POST `{upload_id, accepted?}` | 202 and a `Job`. It writes the object the preview built, kept in memory (the last four). An unknown upload, or one with a block whose code is not overridable or not in `accepted`, is 409 |
| `jobs`, `jobs/{id}` | GET | `JobsPayload`, `Job`; a done job with an envelope is a `FinishedJob` that adds `result` (the decision `Rec`, the `UploadCommitted` built from the commit's report, or the recompute's answer as first computed). Read routes keep returning the cached answer, whose `newly_logged` is 0 |
| `events?after=N&wait=25` | GET | `EventsPayload{cursor, events}`. Holds up to `wait` seconds (a plain number, 0 or more, written like `2.5`, else 400; a larger value is capped at 30) until something newer than `after` exists. A `cursor` lower than the `after` you sent means the service restarted |
| `shutdown` | POST `{}` | 202; the service drains its queue and exits |

`as_of`, `since` and `known_at` are `YYYY-MM-DD` and a real calendar day on or after 2000-01-01. `as_of` and `known_at` are at most the machine's local date plus one day (`future_day`). `since` is not after the day answered, which is `as_of` or the latest upload day (`since_after_answer`), and the check runs before a job is queued. `show` is 0 to 1000, `limit` 1 to 1000, `offset` 0 to 10 000 000 and `after` 0 to 2^53, as plain digits. A route id is 1 to 128 characters of letters, digits and `- _ . : ~`, not only dots. Each distinct `as_of` is its own cached question and costs a recompute the first time.

`replay` from the interface sketch is not served; it stays a research command.

### The three screens are slices of the run, with their own cache keys

A campaign's numbers cannot be recomputed alone: segment ranking pools its priors and dispersion over every campaign, and the totals share a calibration and a correlation fit. So `home`, `campaigns/{id}` and `segments/{campaign}` never run an analysis. Each is its own question in the answer cache (command, id, `limit`, `offset`, keyed by the same revision as `run`). A miss queues a recompute that first takes the `run` answer (cached or computed once), then builds the screen from it (home) or from the estimates that run logged for the one campaign (`engine.campaign_estimates`, a 5 ms read). A hit costs the revision query and a few KB of JSON. Measured in `docs/findings/2026-12-app-routes.md`.

Events are `JobChanged{job}` on each state change (queued, running, done, failed) and `LedgerChanged{revision, reason}` after a write that changed the ledger (`upload`, `decision`, `recompute`). A repeated upload commit finishes with `upload.skipped` and no `LedgerChanged`. Ids rise by one; the ring keeps the last 1000.

## Threat model

Defended:

- A web page in the user's browser, on any origin, including a DNS-rebound name pointing at `127.0.0.1` (Host, Origin and the header-only token).
- Another local user reading the token (the state directory is user-only and verified). Another user can see the port and connect, and gets 401 for every call.
- Cross-site form posts (content types) and token leakage through URLs (header only).
- Two services on one ledger (the DuckDB lock) and a second writer inside the service (one writer thread).

Not defended:

- Malware or another process running as the same user. It can read `service.json` and the ledger file directly.
- A local file path in `uploads/preview` reads any file the user can read. That is deliberate: the caller already has the token and the same account.
- Anyone who can read the process's memory or the allowed `Origin` application. An origin put in `service_origins` is trusted as much as the token holder. The setting only helps a client that sends an `Origin` header without CORS, such as a native shell. A browser or WebView page on another origin cannot use it: it must send the `Authorization` header, which needs a CORS preflight, and `OPTIONS` answers 405.
- A local process that opens many connections. The server runs one thread per connection and does not cap them, and the token check happens after the thread exists. Another local user can exhaust threads or memory without the token.
- Traffic is plain HTTP on loopback. It does not leave the machine, but it is not encrypted.
- macOS and Linux behaviour is specified (0600, 0700, the lock) but was only run on Windows.

## Layout

`src/adperf/service/`: `app.py` (lifecycle, idle exit, readers), `server.py` (the HTTP gate), `routes.py` (the route table), `jobs.py` (the writer thread), `events.py` (the ring and long poll), `state.py` (`service.json`, permissions), `client.py` (`status` and `stop`), `say.py` (sentences for jobs and refusals). The answer plans (`engine.plan_run`, `engine.peek`, `engine.answer`) split the answer cache into a read and a write so the service can serve the first and queue the second.
