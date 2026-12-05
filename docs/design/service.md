# The local service

`adperf serve` runs one process that owns the product ledger (`data/ledger.duckdb`) and answers over loopback HTTP. A desktop app gets answers in milliseconds, and exactly one process writes the ledger. The CLI is not a client of it yet; that is the next step.

## Run it

```
adperf serve                 # runs until stopped, Ctrl-C, or 10 minutes with nothing to do
adperf service status        # exit 0 and the version when it answers, 1 otherwise (--json for the envelope)
adperf service stop          # finishes queued writes, then exits; "no service is running" is also exit 0
```

`serve` opens the ledger, binds `127.0.0.1` on a port the OS picks, starts answering, and writes `service.json` last. A second `adperf serve` on the same ledger exits 1 with the pid and port of the first. DuckDB's own file lock is the guard: while the service holds the file no other process can open it, not even read-only. The research commands (`load`, `build`, `query`) use `warehouse.duckdb`, a different file, so they keep working.

Settings (environment `ADPERF_*` or `.env`):

| Setting | Default | Meaning |
|---|---|---|
| `service_idle_seconds` | 600 | Exit after this long with no request and no job. An open `events` poll counts as a request |
| `service_origins` | `[]` | `Origin` values allowed through (for a WebView, for example `tauri://localhost`) |
| `service_dir` | per user, see below | Where `service.json` lives |

`service.json` is in a per-user state directory, never in `data_dir` (which may sit in a repository or a shared folder): `%LOCALAPPDATA%\adperf\<8 hex of sha1(ledger path)>\` on Windows, `~/Library/Application Support/adperf/<same>/` on macOS, `$XDG_STATE_HOME/adperf/<same>/` elsewhere. It holds `{pid, port, token, service_id, engine, contract}`. It is replaced atomically, removed on clean exit only if it still names this service, and left behind by a crash. A stale file is harmless: its port refuses connections or answers 401 to a token that is no longer valid, and `adperf service stop` removes it.

## Auth model

Every request needs all three of these, checked in this order.

1. `Host` exactly `127.0.0.1:<port>`, else 421. A page on a rebound DNS name sends its own `Host` and fails here.
2. No `Origin` header, or one in `service_origins`, else 403. Browsers send `Origin` on cross-origin requests; the CLI and native clients send none.
3. `Authorization: Bearer <token>`, compared with `hmac.compare_digest`, else 401 with an empty body. The token is `secrets.token_urlsafe(32)`, new on every start. It is never read from the query string (URLs leak into logs and history).

No CORS header is ever sent, and `OPTIONS` answers 405, so a page cannot read a response or pass a preflight. Responses carry `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. `POST` bodies must be `application/json` (an upload may also be `application/octet-stream`), which a plain HTML form cannot send. Body limits: 1 MB, 256 MB for `uploads/preview`. The header read timeout is 10 seconds.

`service.json` is user-only. On POSIX the directory is 0700 and the file 0600, verified after creation. On Windows the directory's inherited ACL is removed and only the current user is granted, then verified by reading the ACL back; the service refuses to start if the check fails.

## Concurrency

One writer thread owns a write cursor and a job queue (`commit_upload`, `decide`, `recompute`). Reads use their own DuckDB cursors and never wait on it. A read of a question that has an answer in the cache (`engine.answers`) costs 20 to 60 ms. Reads issue no DDL: `ensure_schema` skips itself when the schema stamp on the ledger matches (two cursors running the DDL at once raised `Catalog write-write conflict`, measured). A job that is queued or running for the same question is reused, not duplicated.

When a read misses the cache it never blocks for the seconds a recompute takes:

| Status | Body (`data.state`) | Meaning |
|---|---|---|
| 200 | the route's payload | Fresh answer for the ledger as it is now |
| 202 | `stale` (`StaleAnswer{job, answer}`) | The last answer for this question, from an older ledger, and the recompute job that will replace it |
| 202 | `computing` (`Computing{job}`) | No answer exists yet; wait for the job |

Both 202 bodies name a `Job`. Watch `events` for its `JobChanged` and read again. `LedgerChanged` says a newer answer exists.

## Routes

Every response is an `Envelope` of the contract (`1.4.0`). Errors are `Envelope[Say]` with a code `service.<name>`, except auth failures, which have no body.

| Route | Verb | Answer |
|---|---|---|
| `hello` | GET | `HelloPayload{contract, engine, service_id}`; `service_id` changes each start, so a client resets its state when it does |
| `run?as_of=&show=` | GET | `RunPayload` (`engine.answer_run`) |
| `readiness?as_of=` | GET | `CapabilitiesPayload` |
| `recommendations?as_of=&limit=` | GET | `BriefPayload` |
| `changes?as_of=&since=` | GET | `ChangesPayload` |
| `track-record?as_of=` | GET | `TrackRecordPayload` |
| `why/{estimate_id}` | GET | `ExplainPayload`; 404 for no or several matches |
| `decision` | POST `{id, verdict, note?, as_of?}` | `Rec`. Waits up to 2 seconds for the write; otherwise 202 and a `Job`. Repeating a decision gives the same answer |
| `uploads/preview` | POST | `UploadPreview`, nothing written. Body: JSON `{path, platform?, known_at?, currency?, dimensions?}` for a local file, or the file's bytes as `application/octet-stream` with `?name=&platform=&known_at=&currency=&dimension=name=Header` |
| `uploads/commit` | POST `{upload_id}` | 202 and a `Job`. It writes the object the preview built, kept in memory (the last four). An unknown or blocked upload is 409 |
| `jobs`, `jobs/{id}` | GET | `JobsPayload`, `Job` |
| `events?after=N&wait=25` | GET | `EventsPayload{cursor, events}`. Holds up to `wait` seconds (cap 30) until something newer than `after` exists. A `cursor` lower than the `after` you sent means the service restarted |
| `shutdown` | POST `{}` | 202; the service drains its queue and exits |

`as_of` is `YYYY-MM-DD`. Each distinct `as_of` is its own cached question and costs a recompute the first time.

`home`, `campaigns/{id}`, `segments/{campaign}`, `uploads` (the list) and `replay` from the interface sketch are not served yet. The first four need new payloads and a per-campaign query; `replay` stays a research command.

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
- Anyone who can read the process's memory or the allowed `Origin` application. An origin put in `service_origins` is trusted as much as the token holder.
- Traffic is plain HTTP on loopback. It does not leave the machine, but it is not encrypted.
- macOS and Linux behaviour is specified (0600, 0700, the lock) but was only run on Windows.

## Layout

`src/adperf/service/`: `app.py` (lifecycle, idle exit, readers), `server.py` (the HTTP gate), `routes.py` (the route table), `jobs.py` (the writer thread), `events.py` (the ring and long poll), `state.py` (`service.json`, permissions), `client.py` (`status` and `stop`), `say.py` (sentences for jobs and refusals). The answer plans (`engine.plan_run`, `engine.peek`, `engine.answer`) split the answer cache into a read and a write so the service can serve the first and queue the second.
