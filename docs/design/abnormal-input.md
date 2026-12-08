# Abnormal input

Every entry point of adperf must refuse bad input in one way, early, and in words that say what to do. This page designs that boundary and the phases that build it. It is a design. Nothing here is built.

## The rule

No entry point ever returns a 500, a traceback or a silent acceptance on bad input. "Entry point" means a service route, a script command, the terminal interface, the desktop app, the upload reader, a ledger file on disk and the configuration.

Real-data testing broke the rule in six ways.

| Failure | Entry point | Where it comes from in the code |
|---|---|---|
| Crash on CR-only and binary files | Upload reader | `mapping._decode` ends in `raw.decode("latin-1")`, which accepts any bytes, so a binary file is read as text. Nothing sniffs the bytes, normalises line endings or bounds cell size before `_rows`. The exact raise site is for the sweep to report |
| Silent lossy upload with a forced platform (#65) | `ingest upload`, `uploads/preview` | A header the chosen mapping does not know becomes `info unknown_headers`. `Severity.BLOCK` exists but no rule about measure columns uses it |
| Future dates accepted | `as_of`, `known_at` | `Request.day` calls `date.fromisoformat` and checks nothing else. Each distinct `as_of` queues a recompute |
| `since` fails after acceptance (#68 item 1) | `changes` | The `since` against answered-day rule lives in the engine, so the route answers 202 and the job fails later with a text that names `--since` |
| Note limit differs (#68 item 3) | `decision`, `recommend approve` | Rust `Note` refuses over 500 characters and control characters. The route and the script command accept anything |
| `service status --json` prints plain text (#66) | `service status` | The no-service branch calls `typer.echo` before the `--json` flag is read |

Three more divergences came from reading the code, and the sweep should confirm them. Python 3.11 and later accept `20260302` and `2026-W10-1` in `date.fromisoformat`, and the Rust `Day` accepts `2026-02-31`. Neither the route nor the script command bounds `show`, `limit` or `offset`, and `show` is part of the `run` cache key, so every value costs a recompute. Each side validates a different set of rules, so each is wrong somewhere.

## 1. Data shape first

The domain is a small set of parsed values. A raw string or number never travels past the edge. Inside the engine every value is already typed and the engine does not check it again.

### The refusal

One type carries every refusal. It is an exception inside Python and a wire type outside.

```python
class Code(StrEnum):
    bad_day = "bad_day"
    future_day = "future_day"
    since_after_answer = "since_after_answer"
    bad_number = "bad_number"
    out_of_range = "out_of_range"
    bad_id = "bad_id"
    bad_text = "bad_text"
    bad_choice = "bad_choice"
    bad_body = "bad_body"
    unknown_recommendation = "unknown_recommendation"
    unknown_upload = "unknown_upload"
    unreadable_file = "unreadable_file"
    binary_file = "binary_file"
    empty_file = "empty_file"
    file_too_large = "file_too_large"
    upload_blocked = "upload_blocked"
    ledger_missing = "ledger_missing"
    ledger_corrupt = "ledger_corrupt"
    ledger_locked = "ledger_locked"
    ledger_read_only = "ledger_read_only"
    ledger_too_old = "ledger_too_old"
    ledger_too_new = "ledger_too_new"
    ledger_full = "ledger_full"
    config_invalid = "config_invalid"
    service_not_running = "service_not_running"


class Refusal(ValueError):
    code: Code
    field: str
    say: Say
    next_steps: tuple[NextStep, ...]
```

`Refusal` subclasses `ValueError`. The script commands already catch `ValueError` in `_friendly_errors`, so the type can land before every caller moves. The classes `MappingError`, `LedgerInUse`, `LedgerError` and `UploadBlocked`, and `service.routes.Refusal`, are replaced by it in the same wave that migrates their callers, and then deleted.

`Say` is the contract's existing `{code, text}`. The refusal code is `input.<code>` for input and `env.<code>` for ledger and configuration states, so a client can tell "fix your input" from "fix your machine" without a list. The text is written once, in a template per code, and it names the fix. No template names a flag, because the same template serves a route, a script command and a window.

One table owns how each code is shown. A code with no row fails type checking and a test.

```python
class Rule(NamedTuple):
    status: int
    exit: int
    template: str
    step: NextStepKind


RULES: Mapping[Code, Rule]
```

### Wire form

The exception travels as `RefusalPayload`, a new contract type that extends `Say`.

```python
class RefusalPayload(Say):
    kind: Code
    field: str
    next_steps: list[NextStep]
```

The envelope is `Envelope[RefusalPayload]`. A reader built against 1.9 parses it as `Envelope[Say]` with `extra="ignore"`, as the version rule already requires of readers, so the change is minor (1.10.0). The contract needs two additions and no change to existing types.

- The `RefusalPayload` type above. `field` is the input name (`as_of`, `note`, `upload`), or an empty string when no one input is at fault.
- A closed list of codes in the schema, as an enum, so the TS and Rust clients exhaust it instead of matching strings. `Say.code` stays a plain string for engine sentences, so the enum lives on `RefusalPayload` as a second field, `kind`, and `Say.code` carries `input.<kind>`. A client matches on `kind`.

Today's route codes (`service.bad_date`, `service.bad_number`, `bad_body`, `unreadable_upload`, `no_such_file`, `upload_unknown`, `upload_blocked`) are replaced. The TS tests (`Brief.test.tsx`, `Overview.test.tsx`, `UploadSheet.test.tsx`) assert some of those strings in fixtures. Whether any app code branches on them, rather than on the status, was not checked. Phase 3 migrates them with the routes.

### Input types

Each type has one parse function in `adperf.inputs`. The function returns the type or raises `Refusal`. The types are `NewType`s over the plain value, so a function that takes `AsOf` cannot be handed a `KnownAt`.

| Type | Invariants | Refusal codes |
|---|---|---|
| `Day` | `YYYY-MM-DD` only, matched by regex before `date.fromisoformat`, a real calendar day, not before 2000-01-01 | `bad_day` |
| `AsOf`, `KnownAt` | A `Day` not after `today`, where `today` is the injected clock, not `date.today()` in the parse | `future_day` |
| `Window{as_of, since}` | Resolved with `latest`, the latest upload day. `since` is not after `as_of or latest`. Built by one function, `window(as_of, since, today, latest)`, so the rule exists once | `since_after_answer` |
| `Limit`, `Offset`, `Show`, `Cursor` | Whole numbers in a range per use. `Limit` 1 to 1000, `Offset` 0 to 10 000 000, `Show` 0 to 1000, `Cursor` 0 to 2^53. No leading plus, no floats | `bad_number`, `out_of_range` |
| `Seconds` | Finite, 0 or more. Above 30 the long poll still caps at 30, as the service says today, and the cap is part of the type so it is one rule | `bad_number`, `out_of_range` |
| `RouteId` | 1 to 128 characters of `A-Za-z0-9`, `-_.:~`, not only dots. Used for campaign, estimate and job ids | `bad_id` |
| `RecommendationId` | 1 to 64 letters, digits or dashes | `bad_id` |
| `UploadId` | Exactly 16 lowercase hex characters, the length `_normalise` writes | `bad_id` |
| `Note` | At most 500 code points. No control character except line feed. Blank becomes absent | `bad_text` |
| `Verdict` | `approved` or `rejected` | `bad_choice` |
| `PlatformChoice` | `Auto` or `Forced(key)`, with `key` in `platforms.PLATFORMS`. One variant type, so "auto" is not a magic string | `bad_choice` |
| `Currency` | Three capital letters, upper-cased on the way in | `bad_text` |
| `Dimensions` | Name is 1 to 40 characters of `A-Za-z0-9_`, and one of the known dimensions or an `x_` name. Header is 1 to 200 characters with no control character | `bad_text` |
| `ExportBytes` | At most 256 MB. Not empty. Not binary (see section 3) | `file_too_large`, `empty_file`, `binary_file` |
| `ExportName` | A base name, no separator, no NUL, at most 255 characters | `bad_text` |
| `LedgerHandle` | An open, schema-checked ledger, or a refusal (section 4) | `ledger_*` |
| `Settings` | `Settings` itself, parsed once through `load_settings()` | `config_invalid` |

Limits are named constants in `adperf.inputs.limits`. No other module writes a number such as 500.

### How each boundary maps the refusal

| Boundary | What the refusal becomes |
|---|---|
| Service | `Envelope[RefusalPayload]` with the status from `RULES`. 400 for a bad value, 404 for an unknown id, 409 for a state conflict (an upload that is unknown, blocked or retracted), 413 for a body over its limit, 415 for a content type, 503 with `Retry-After` for a ledger that is locked or full. Auth failures keep their empty body |
| Script command | Exit code from `RULES` (2 for input, 1 for the environment, 1 for a blocked upload as today). One line on stderr, `error: <text>`. With `--json`, one `Envelope[RefusalPayload]` on stdout, the same exit code and nothing on stderr |
| Rust client | The same limits, taken from the schema (section 2). A pre-check that fails returns the same `kind` and never sends the request. A refusal from the service is shown as it arrives |
| Terminal interface | A refusal with a `field` is drawn under that input in the open sheet. Other refusals go to the status line. The text is `say.text` unchanged. Each `next_steps` label is an action, never a command line, as `tui.md` already says |
| Desktop app | A refusal with a `field` is drawn inline under that input. Other refusals are a toast with the same text and the step as a button |

A script command parses before it asks the service. The service parses again, because the service is a separate process and a second client can call it. Both calls run the same function, so they cannot disagree.

One 500 stays. A bug the code did not foresee answers `service.internal` with a `Say`, is logged with its traceback in the service log and never shows the traceback to the caller. The sweep treats a 500 on abnormal input as a failure, so that status marks a defect and never a validation gap.

## 2. Two shapes

### Shape A. A parse module with limits exported to the schema

`adperf.inputs` holds the types, limits and parse functions of section 1. A parse function is built on a pydantic `TypeAdapter` over an `Annotated` type, so the constraints that pydantic can state (`max_length`, `pattern`, `ge`, `le`, `Literal`) are written once and appear in the generated schema as `maxLength`, `pattern`, `minimum`, `maximum` and `enum`. Rules that need context (the clock, the latest upload day, the file bytes) are plain functions beside them. The schema generator adds the input types to `docs/contract/v1.schema.json`, so `app/generated/contract.ts` and the Rust types that `gen-contract` writes carry the limits.

### Shape B. Pydantic request models as the one source

Each route has a request model and the schema is generated from the models. The script commands build the same model from their options.

### Comparison

| Test | A | B |
|---|---|---|
| One owner per rule | One module owns every rule. A rule that needs context lives in the same module as the rules that do not | A model owns a rule only for the inputs it names. A rule about `since` and `as_of` together needs a validator with the clock and the ledger passed through `context`. The upload reader, the ledger and the settings have no request body, so their rules still need a second home |
| One way to validate | Route, script command and reader all call `inputs.parse_*`. A lint can test this with one AST rule | The routes use models. The script commands call the models by hand, which is the same as calling parse functions with a worse name. The reader gets a third way |
| Least caller knowledge | A caller names the type it wants. It does not know how the type is checked | A caller must know which model fits which route, and a GET route needs a model built from a query string for a purpose a model does not serve well |
| Limits reach the clients | Through the schema, from the same `Annotated` types | Through the schema, from the models |
| Covers non-JSON inputs | Yes. Days, ids, bytes, handles and settings are all inputs | No. It covers request bodies and little else |

**Pick A.** The failures are spread over seven kinds of entry point and only two of them (the bodies of `decision` and `uploads/*`) are request models. B fixes those and leaves the rest scattered, which is the state today. A keeps what B has right, because the types are pydantic `Annotated` types and the schema comes from them, so a limit is still written once and generated outward. A body model such as `DecisionRequest` stays and is built from the A types, as `DecisionRequest` is now. What A adds is the owner for everything that is not a body.

The choice was made by reading. A prototype would not change it, since both shapes rest on the same pydantic features and the difference is in who calls what.

Two parts of A are not proven. First, `typify` (used by `gen-contract`) may not turn the `pattern` of the note into a checked Rust newtype. If it does not, the fallback is a Rust test that reads the schema and asserts that `NOTE_LIMIT`, `ID_LIMIT` and the segment pattern equal it, which still ends the drift but leaves the check hand-written. Second, the calendar rule (`2026-02-31`) is not expressible in the schema, so the Rust `Day` must parse a real date. That is one rule that cannot be generated.

### Structure that replaces instruction

- `Request` loses `one`, `day`, `number` and `seconds`. A route declares the parameter model it takes, `Route(handler, params=ChangesParams)`, and the dispatcher builds it before the handler runs. A handler cannot see a raw string.
- The `since` against latest-day rule runs before `jobs.submit`, in the dispatcher's read of the latest upload day, so a refused request never queues a job.
- The engine's own `since` check becomes an assert on a `Window`, which is already valid.
- A typer option takes a parser from `inputs` (`parser=inputs.cli.day`). The parsers wrap the same functions and turn a `Refusal` into a typer error with the right exit code.

## 3. Upload safety

### The reader

`inputs.read_export(raw: bytes, name: str) -> Table` is the only way bytes become rows. `mapping._decode` and `_rows` move behind it. The steps run in a fixed order, and each failure is a refusal.

1. Refuse empty bytes (`empty_file`) and bytes over the cap (`file_too_large`).
2. Detect a byte-order mark. UTF-16 with a mark decodes as UTF-16.
3. Sniff for binary before any decode. A NUL byte outside UTF-16, or a high share of C0 control bytes in the first 64 KB, is `binary_file`. This is what stops the latin-1 fallback from reading an image as text.
4. Decode with UTF-8, then cp932. A file that decodes with neither is `unreadable_file`. The latin-1 fallback is removed. If real exports need a Western single-byte encoding, `cp1252` joins the list by name.
5. Normalise line endings. CRLF, CR and LF all become LF before the delimiter is guessed.
6. Set the csv field limit and cap rows, so a one-cell file of 100 MB is a refusal and not a `_csv.Error`.

The reader returns text, delimiter and rows. The platform detection and mapping that follow can only see a `Table`.

### The preview verdict

The preview has one verdict, computed from its issues by one function.

```python
class Verdict(StrEnum):
    ok = "ok"
    warn = "warn"
    block = "block"
```

`verdict(issues)` is the highest severity, and it replaces the `blocked` property as the source. The contract keeps `blocked` for readers built against 1.9 and derives it from the verdict in one place. It is removed at the next major.

Each `Issue` gains `overridable: bool`. A block that is overridable can be written after the person accepts it by code. A hard block cannot.

| Rule | Code | Verdict | Overridable |
|---|---|---|---|
| A measure column that some platform mapping would read from this file's headers is not mapped by the chosen mapping (spend, clicks, conversions, impressions) | `measure_lost` | block | yes |
| A forced platform maps fewer measure columns than auto-detection maps for the same file | `measure_lost` (the detail names the platform that matches, "meta matches 7 of 7") | block | yes |
| A negative spend value | `negative_spend` | block | yes, refunds exist |
| More than one currency in the rows | `mixed_currency` (today a warn) | block | yes |
| Rows dated after `known_at` | `future_rows` | block | no, an export cannot hold days that had not happened |
| Duplicate cells from an unmapped split column | `unmapped_breakdown` (today a block) | block | no |
| This file's days overlap a live upload with the same `known_at` | `overlaps_upload` | warn, with the retract step | not needed |
| An unmatched header that no platform maps to a measure (`Reach`) | `unknown_headers` | info | not needed |

The measure rule is one function. `measure_coverage(headers)` returns the measure targets each platform mapping would read from the headers. `measure_lost` is the targets that another mapping covers and the chosen one does not. A forced platform that matches fewer is a special case of the same set difference, so the rule has no forced branch.

The override is explicit and per code. `UploadCommit` carries `accepted: list[Code]`. A commit with an overridable block whose code is not in `accepted` is refused with `upload_blocked` and names the code. `--yes` never implies acceptance. The script command takes `--accept measure_lost`, repeatable. The terminal interface and the desktop app show the block with its detail and offer a second, separate confirm per code, with focus on Cancel. The accepted codes are written into the upload's stored `quality`, so the ledger records that a person chose to write a lossy file.

The wording on #65 ("Wrote 16 rows" after a degraded read) ends because the written count is only reachable after a verdict that passed or was accepted.

### Undo an upload

The ledger only appends, so an upload is never deleted. An upload is `live` or `retracted`, and the state is the last of its events.

```mermaid
stateDiagram-v2
    [*] --> live: commit
    live --> retracted: retract
    retracted --> live: commit of the same file
    live --> live: retract of retracted, commit of live (no change)
    retracted --> retracted: retract (no change)
```

- New table `engine.upload_events(upload_id, event, at, seq)`, with `event` in `retracted`, `restored`. `engine.uploads` is untouched.
- `engine.observations` excludes the rows of any upload whose last event is `retracted`. The view is the one join point for delivery rows, so no engine code learns about retraction. `delivery_as_of` already keeps the latest `known_at` per cell, so retracting a newer upload exposes the older one again, which is the meaning of "as if it was never uploaded".
- Retraction applies to every `as_of`. A replay of an earlier day must not read a file the person called wrong. Estimates already logged are not changed and keep their `snapshot_id`.
- `UploadRow` gains `state` (`live` or `retracted`). The uploads list shows both.
- The ledger revision (the key of the answer cache) includes the last event `seq`, so a retraction moves every cached question and the next read recomputes.

Idempotence follows from the key. The event is keyed by `(upload_id, state it moves to)`.

- Retract a live upload. One `retracted` event, a `LedgerChanged` with reason `retract`.
- Retract a retracted upload. No row, no event, answer `already_retracted`, and no job result that claims a change. This matches `upload.skipped` for a repeated commit.
- Retract an unknown id. `unknown_upload`, 404.
- Commit a file whose id is retracted. `is_loaded` must answer by state. The commit appends `restored` and writes no rows, so a re-upload of the same bytes brings the file back and no duplicate rows exist.
- Two retracts at once reach the single writer, so the second finds the first's event.

Surfaces. Route `POST uploads/retract {upload_id}` answers 202 and a `Job` of the new kind `retract_upload`. The script command is `adperf ingest retract UPLOAD_ID [--json]`. There is no restore command, since re-uploading restores. The TUI and desktop upload lists get a Retract action with the confirm sheet pattern.

Two things need the capability engine to change with it. The sentence "Every date has been uploaded once" must count live uploads. A recommendation made from a retracted upload stays recorded, and is marked "from a retracted upload" in the brief. The second is a product call (see open questions).

## 4. Ledger and environment

The ledger path goes through one function, `open_ledger(settings, mode) -> Ledger`, which returns a handle or raises a `Refusal`. Nothing else opens the file. Classification looks at the file first and the DuckDB exception second, so the text of a DuckDB message is parsed in one place.

| State | How it is detected | Code | Recovery step the refusal carries |
|---|---|---|---|
| Missing | The file does not exist. For a read it is the existing `Empty` state. For a write, or when `data_dir` itself is missing and cannot be made, it is a refusal | `ledger_missing` | "Upload an export to create the ledger", or "Choose a data folder you can write to" |
| Corrupt | The file is not a DuckDB file or fails to open with an integrity error | `ledger_corrupt` | "Move `ledger.duckdb` aside. Your original exports are in `data/raw/upload_csv`. Upload them again". Nothing is deleted or rebuilt without the person |
| Locked | `LedgerInUse` today. Another process holds the file | `ledger_locked` | "Run `adperf service stop`, or wait for the other process", with the pid when `service.json` names it |
| Read-only | Permission denied, a read-only file system, or a read-only file | `ledger_read_only` | "Make the data folder writable or set `ADPERF_DATA_DIR`". A read command does not fall back to a read-only open, because answers write to `engine.answers` |
| Disk full | `ENOSPC` while writing | `ledger_full` | "Free space and try again". The write is one transaction, so nothing partial remains |
| Old schema | `engine.meta.schema_version` is lower than the code's | `ledger_too_old` only if migration cannot run | Migration is automatic and idempotent. Before it, the file is copied to `ledger.duckdb.pre-v<n>`. The refusal covers a migration that fails, and says the copy is intact |
| New schema | `schema_version` is higher than the code's | `ledger_too_new` | "This ledger was written by a newer adperf. Update adperf". The file is not touched |

The current stamp (`_schema_stamp`, a hash in a table comment) says only "same or different", so it cannot tell old from new. Phase 6 adds `engine.meta(schema_version INTEGER)`, written by the migration step, and keeps the hash as a check inside one version.

**Concurrent writers.** The service is the one writer, and DuckDB's file lock stops a second process. Three places still race and each gets an owner.

- Two in-process commands on one ledger. The second gets `ledger_locked` with a retry step. It never gets a raw DuckDB error.
- The original-file archive in `commit_upload` checks `exists()` and then writes. It writes to a temporary name and renames, so two writers cannot leave a half file.
- A primary-key conflict on `upload_id` from two commits of the same bytes is read as "already loaded". The `rows_written 0` answer already exists for the service path, and the in-process path must give the same one.

**Configuration.** `Settings` is pydantic. A bad `ADPERF_*` value or `.env` today raises a pydantic `ValidationError` at the first `get_settings()`. `load_settings()` catches it and raises `config_invalid`, one line per field ("ADPERF_SERVICE_IDLE_SECONDS must be a whole number of seconds, 1 or more"). Field limits use the same `inputs` types. `data_dir` that is a file, an unwritable `service_dir` and a malformed `service_origins` entry are refusals with the same code and a `field`.

## 5. The invariant, enforced forever

The rule is held by structure first and by tests second.

**Structure.** Handlers cannot see a raw string (section 2). A refusal type with a code table cannot be built without a rule. The ledger opens through one function.

**The sweep in pytest.** `scripts/abnormal_sweep.py` (built on branch `abnormal-sweep`) classifies each entry point's failure. This design uses it as the gate in two forms.

- `pytest -m sweep` runs the harness against a fixture ledger in CI. The test fails when any class count is above `docs/design/abnormal-baseline.json`. The baseline is a ratchet. A phase lowers it in the same PR, and a count can never rise. Phase 0 commits the baseline. The last phase sets every count to zero and deletes the ratchet, so the test becomes "no failures".
- The sweep classes are named here so the roadmap can refer to them. The harness's own names win where they differ, and Phase 0 aligns this page to its report.

| Class | Meaning |
|---|---|
| `crash` | A traceback or an uncaught exception reached the caller |
| `server_error` | A 5xx answered to client input |
| `silent` | Bad input accepted, with a 2xx or exit 0 |
| `late` | Accepted (2xx or 202) and failed afterwards |
| `format` | `--json` printed anything but one envelope, or an error was not a refusal |
| `divergent` | The same input gave a different verdict at two entry points |
| `wording` | The text names a flag or an internal, or gives no next step |

**Property test on the reader.** `tests/test_read_export_property.py` uses Hypothesis (added to the `dev` extras) with three generators. Arbitrary bytes. A valid fixture mutated by line ending, byte-order mark, encoding, truncation, NUL injection, an oversized cell and a doubled header. A valid fixture with a forced platform. It asserts four properties.

1. `prepare_upload` returns a `PreparedUpload` or raises `Refusal`. It never raises anything else.
2. Rows are conserved. Rows read equals rows written plus `dropped_rows`, so nothing disappears unreported.
3. The upload id is the same for a file in CRLF, CR and LF.
4. A forced platform that maps fewer measures than auto-detection has verdict `block`.

**Lint.** `tests/test_boundary.py` parses `routes.py` and `commands.py` with `ast` and fails when a route handler or a script command reads `req.query` or `req.body` directly, when a `typer.Option` of type `str`, `int`, `float` or `datetime` has no `parser=` from `adperf.inputs` (the research commands are listed by name and the list can only shrink), or when any module outside `adperf.inputs` calls `date.fromisoformat` or `int()` on a request value. The error message names `adperf.inputs` and the type to use. A second test checks that every `Code` has a `RULES` row, a template and a step, and that every `RULES` status is not 500.

**Contract tests.** The Rust and TS suites assert that their limits equal the schema's. The Python suite asserts the schema holds the limits `inputs` exports.

## 6. Roadmap

Each phase is one PR. A phase starts only when the previous phase's gate is met. The order is risk first (crashes, then silent loss, then rejected-late and drift), and the structural phases come once the types they enforce exist. The count in each gate is read from the sweep report. `__` marks a number to be filled from it.

| Phase | Scope | Gate | Closes |
|---|---|---|---|
| 0. Baseline | Merge the sweep harness. Add `pytest -m sweep`, the baseline file and the ratchet. Align the class names on this page to the harness | Baseline recorded: `crash` `__`, `server_error` `__`, `silent` `__`, `late` `__`, `format` `__`, `divergent` `__`, `wording` `__`. The ratchet fails a PR that raises any | none |
| 1. Refusal and reader | `adperf.errors.Refusal`, `Code`, `RULES`, and `inputs.read_export` with the property test. The reader is used by `prepare_upload` and the service preview. Contract 1.10.0 adds `RefusalPayload`. `service.routes.Refusal` moves onto the new type and the routes answer with it | `crash` on the upload reader, `ingest upload`, `uploads/preview` (JSON and octet-stream) is `__` to 0. CR-only and binary files each refused with a code. Property test green | none directly. Ends the crash class |
| 2. Upload verdict | `Verdict`, `overridable`, the rules of the table, `accepted` on commit and `--accept`, `overlaps_upload`. Contract 1.11.0. The preview and commit paths in the TUI and desktop show the block and the second confirm | `silent` on the upload entry points is `__` to 0. The meta file with `--platform google_ads` is blocked and names `meta`. A forced and an auto upload of one file give a warn, not an `Every date uploaded once` answer | #65 (silent write and wording). The remove half waits for Phase 5 |
| 3. Inputs and service routes | `inputs` day, window, number, id, note, platform and currency types. `Route.params`. The `since` rule before `jobs.submit`. Limits in the schema. Rust `Note`, `RecommendationId` and `Segment` take their limits from the schema and `Day` parses a real date. The TS and Rust fixtures move to the new codes | On every service route, `late` is `__` to 0, `server_error` is 0, `silent` for a future day, an over-long note and an out-of-range number is 0. `GET /changes?since=2027-01-01` answers 400 with the text of the issue and no job | #68 items 1, 2 and 3 (service half) |
| 4. Script commands | Typer parsers from `inputs`. Exit codes from `RULES`. One `error:` line. `--json` prints `Envelope[RefusalPayload]` on every error path. `service status --json` prints it with `service_not_running`. `recommend approve` with an unknown id uses `unknown_recommendation`. The boundary lint lands, since routes and commands are now both migrated | On every script command, `format` is `__` to 0, `silent` is 0, `divergent` between a command and its route is 0. `test_boundary.py` is green | #66, #68 item 3 (command half), #68 item 4 |
| 5. Retract | `engine.upload_events`, the view change, `retract_upload` job and route, `ingest retract`, `UploadRow.state`, the revision key, the capabilities count. Contract 1.12.0 | A retract run twice and a retract then a re-upload leave one ledger state. Time travel and the answer cache agree after each. `silent` for a duplicate upload is 0 | #65 (remove it) |
| 6. Ledger and configuration | `open_ledger`, the seven ledger codes, `engine.meta.schema_version` and the migration with a backup, the atomic archive write, `load_settings` | For each ledger state in the table and for each bad `ADPERF_*` value, `crash` is `__` to 0 and the refusal carries its step. Two in-process writers give `ledger_locked`, never a DuckDB error | none open. Opens no issue today |
| 7. Clients | The TUI and the desktop draw `field` and `next_steps`. The TS limits file and the Rust newtypes come from the schema. Contract tests in both | Drift test green. `wording` is `__` to 0 across the app fixtures | none |
| 8. Lock | Delete the ratchet, so every class must be 0. Remove `blocked` and the old route codes at the next contract major, if one is due | The sweep test has no baseline and passes | none |

Phases 3 and 4 are the largest. If either does not fit one PR, split it at the dispatcher: routes that read a day first, then the rest.

Phase 1 is the only phase that must precede the others. After it, Phases 2 and 3 are independent and can run in either order. Phase 5 needs Phase 2's `accepted` field only for its "restore on re-upload" case.

### Issues #68 items not covered

Items 5 to 8 of #68 (number formatting, final-number wording, duplicate capability reasons, a flipped decision with no notice) are not input handling and are not in these phases. Item 8 is close to this work, because a decision flipped with no notice is a silent acceptance of a second input. It should get its own issue that decides whether a decision is an event stream like an upload.

## 7. Contract impact

| Version | Change | Kind |
|---|---|---|
| 1.10.0 | `RefusalPayload` (extends `Say` with `field`, `next_steps`, and `kind`), the closed list of refusal kinds, input types and their limits in the schema | Minor. A 1.9 reader parses the body as `Say` |
| 1.11.0 | `UploadPreview.verdict`, `Issue.overridable`, `UploadCommit.accepted`, the new issue codes | Minor. `blocked` stays and is derived |
| 1.12.0 | `JobKind` gains `retract_upload`, `UploadRow.state`, `UploadRetracted` payload | Minor. An old reader meets them only on new routes. `UploadRow.state` is a new field on an existing type, which the version rule allows |

`Issue.code` already travels as a string, so the new issue codes need no enum change. The route-code replacement in Phase 3 changes `Say.code` values in 4xx bodies. That is a string change and the contract does not enumerate them today, so it is minor, but app code that matches the old strings would break. That is why Phase 3 migrates the TS and Rust fixtures in the same PR.

## 8. Not decided

- **Time zone for "future".** `today` is the machine's local day. An account in another time zone can have a day that is already today there. This design allows no tolerance. A one-day allowance is the alternative.
- **Campaign ids with other characters.** `RouteId` copies the Rust `Segment` set. Real platform ids may hold spaces or non-ASCII text. The route would need percent-decoding and the Rust client would need to encode. Real exports decide this, and so far only synthetic and a few real files exist.
- **Whether a blocked write after `--accept` should ask a second time on a tty.** The design says the script command needs the flag and nothing more.
- **Recommendations built on a retracted upload.** Leave them and mark them, or withdraw them. This is a product choice.
- **`typify` and `pattern`.** Unproven that the Rust generator emits a checked newtype. The fallback is in section 2.
- **Cp1252.** Whether any real export is Western single-byte and not cp932.
- **A `ledger rebuild` command** that replays `data/raw/upload_csv/*/originals`. It would make `ledger_corrupt` recoverable in one step. It is not scheduled here.

## Principles applied

Boundary discipline put every parse at the edge and nothing inside. Type-system discipline gave the `NewType`s, one `Platform` variant type and the schema as the source of limits. Model-the-domain gave the `RULES` table, the verdict and the upload state machine in place of branches. Encode-lessons-in-structure gave the dispatcher that hides raw strings, the lint and the ratchet in place of a note to the next author. Sequence-verifiable-units set each phase's gate in sweep counts. Outcome-oriented execution allows the old route codes and `blocked` to break in Phases 3 and 8 and does not keep shims for them.
