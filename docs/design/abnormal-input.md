# Abnormal input

Every entry point of adperf must refuse bad input in one way, early, and in words that say what to do. This page designs that boundary and the phases that build it. It is a design. Nothing here is built.

## The rule

No entry point ever returns a 500, a traceback or a silent acceptance on bad input. "Entry point" means a service route, a script command, the terminal interface, the desktop app, the upload reader, a ledger file on disk and the configuration.

One term appears before section 3 defines it. A retracted upload is an upload you mark as a mistake. adperf stops using it from that day on, but keeps it on record, so earlier answers and scores stay exactly as they were.

Real-data testing broke the rule in six ways.

| Failure | Entry point | Where it comes from in the code |
|---|---|---|
| Crash on CR-only and binary files | Upload reader | `mapping._decode` ends in `raw.decode("latin-1")`, which accepts any bytes, so a binary file is read as text. Nothing sniffs the bytes, normalises line endings or bounds cell size before `_rows`. The exact raise site is for the sweep to report |
| Silent lossy upload with a forced platform (#65) | `ingest upload`, `uploads/preview` | A header the chosen mapping does not know becomes `info unknown_headers`. `Severity.BLOCK` exists but no rule about measure columns uses it |
| Future dates accepted (#68 item 2) | `as_of`, `known_at` | `Request.day` calls `date.fromisoformat` and checks nothing else. Each distinct `as_of` queues a recompute |
| `since` fails after acceptance (#68 item 1) | `changes` | The `since` against answered-day rule lives in the engine, so the route answers 202 and the job fails later with a text that names `--since` |
| Note limit differs (#68 item 3) | `decision`, `recommend approve` | Rust `Note` refuses over 500 characters and control characters. The route and the script command accept anything |
| `service status --json` prints plain text (#66) | `service status` | The no-service branch calls `typer.echo` before the `--json` flag is read |

Three more divergences came from reading the code, and the sweep should confirm them. Python 3.11 and later accept `20260302` and `2026-W10-1` in `date.fromisoformat`, and the Rust `Day` accepts `2026-02-31`. Neither the route nor the script command bounds `show`, `limit` or `offset`, and `show` is part of the `run` cache key, so every value costs a recompute. Each side validates a different set of rules, so each is wrong somewhere.

## 1. Data shape first

The domain is a small set of parsed values. A raw string or number never travels past the edge. Inside the engine every value is already typed and the engine does not check it again.

### Who checks what

Each rule has one owner, and the kind of rule decides who.

- **Schema limits** are length, pattern, range and enum. They are generated from the `inputs` types into the schema. A client (the Rust client, the terminal interface, the desktop app) may pre-check them with the generated limits, and a pre-check that fails returns the same `kind` without sending the request.
- **Context rules** need the clock or the ledger. They are `future_day`, `since_after_answer`, calendar validity, and every file and ledger code. Only the code that holds the clock and the ledger checks them. A client forwards the refusal it receives and never repeats the check.

The service parses every request again, because it is a separate process and a second client can call it. A script command that runs in the same process as the ledger (the `Local` backend) runs the same parse functions, so the two paths cannot disagree.

**The future-date rule.** `today` is the machine's local calendar date, from the injected clock. A day up to `today + 1` is accepted, and a later day is refused with `future_day`. A row or an `as_of` dated tomorrow in local time passes. The one day of slack covers an account whose time zone is ahead of the machine. The rule applies to `as_of`, `known_at` and the rows of an export.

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
    already_decided = "already_decided"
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
    service_state_corrupt = "service_state_corrupt"


class Refusal(ValueError):
    code: Code
    field: str
    say: Say
    next_steps: tuple[NextStep, ...]
```

`Refusal` subclasses `ValueError`. The script commands already catch `ValueError` in `_friendly_errors`, so the type can land before every caller moves. The classes `MappingError`, `LedgerInUse`, `LedgerError` and `UploadBlocked`, and `service.routes.Refusal`, are replaced by it in the same wave that migrates their callers, and then deleted.

The `Backend` protocol (`backend.py:74`) takes the input types in its signatures: `AsOf | None`, `Window`, `RecommendationId`, `Note`, `LocalFile` and the rest. Both implementations accept only parsed values. They are `Local` (`backend.py:117`, `changes` at `:143`) and `Remote` (`backend.py:226`, `changes` at `:322`). The in-process path therefore cannot skip the parse, because a caller that holds a `str` or a raw `date` fails type checking.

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

The envelope is `Envelope[RefusalPayload]`. A reader built against 1.9 parses it as `Envelope[Say]` with `extra="ignore"`, as the version rule already requires of readers, so the change is minor, the next minor after #49 (see section 7). The contract needs two additions and no change to existing types.

- The `RefusalPayload` type above. `field` is the input name (`as_of`, `note`, `upload`), or an empty string when no one input is at fault.
- A closed list of codes in the schema, as an enum, so the TS and Rust clients exhaust it instead of matching strings. `Say.code` stays a plain string for engine sentences, so the enum lives on `RefusalPayload` as a second field, `kind`, and `Say.code` carries `input.<kind>`. A client matches on `kind`.

Today's route codes (`service.bad_date`, `service.bad_number`, `bad_body`, `unreadable_upload`, `no_such_file`, `upload_unknown`, `upload_blocked`) are replaced. Phase 3a replaced the Python side of `bad_date`, `bad_number`, `bad_body`, `no_such_recommendation`, `bad_dimension` and `bad_name`. The TS tests (`Brief.test.tsx`, `Overview.test.tsx`, `UploadSheet.test.tsx`) assert some of those strings in fixtures. Whether any app code branches on them, rather than on the status, was not checked. Phase 3a migrates the Python side with the routes, and Phase 3b migrates the Rust and TS fixtures.

### Input types

Each type has one parse function in `adperf.inputs`. The function returns the type or raises `Refusal`. The types are `NewType`s over the plain value, so a function that takes `AsOf` cannot be handed a `KnownAt`.

| Type | Invariants | Refusal codes |
|---|---|---|
| `Day` | `YYYY-MM-DD` only, matched by regex before `date.fromisoformat`, a real calendar day, not before 2000-01-01 | `bad_day` |
| `AsOf`, `KnownAt` | A `Day` not after `today + 1`, where `today` is the local date from the injected clock, not `date.today()` in the parse (see "The future-date rule") | `future_day` |
| `Window{as_of, since}` | Resolved with `latest`, the latest upload day. `since` is not after `as_of or latest`. Built by one function, `window(as_of, since, today, latest)`, so the rule exists once | `since_after_answer` |
| `Limit`, `Offset`, `Show`, `Cursor` | Whole numbers in a range per use. `Limit` 1 to 1000, `Offset` 0 to 10 000 000, `Show` 0 to 1000, `Cursor` 0 to 2^53. No leading plus, no floats | `bad_number`, `out_of_range` |
| `Seconds` | Finite, 0 or more. Above 30 the long poll still caps at 30, as the service says today, and the cap is part of the type so it is one rule | `bad_number`, `out_of_range` |
| `RouteId` | 1 to 128 characters of `A-Za-z0-9`, `-_.:~`, not only dots. Used for campaign, estimate and job ids | `bad_id` |
| `RecommendationId` | 1 to 64 letters, digits or dashes | `bad_id` |
| `UploadId` | Exactly 16 lowercase hex characters, the length `_normalise` writes | `bad_id` |
| `Note` | At most 500 code points. No control character except line feed. Blank becomes absent | `bad_text` |
| `Verdict` | `approved`, `rejected` or `pending` (the undo that PR #49 adds). The rule for a second verdict is in section 3 | `bad_choice`, `already_decided` |
| `PlatformChoice` | `Auto` or `Forced(key)`, with `key` in `platforms.PLATFORMS`. One variant type, so "auto" is not a magic string | `bad_choice` |
| `Currency` | Three capital letters, upper-cased on the way in | `bad_text` |
| `Dimensions` | Name is 1 to 40 characters of `A-Za-z0-9_`, and one of the known dimensions or an `x_` name. Header is 1 to 200 characters with no control character | `bad_text` |
| `ExportBytes` | At most 256 MB. Not empty. Not binary (see section 3) | `file_too_large`, `empty_file`, `binary_file` |
| `ExportName` | A base name, no separator, no NUL, at most 255 characters | `bad_text` |
| `LocalFile` | A path on the client's own machine. It exists, is a regular file, is not a symlink, has no `..` segment, ends in `.csv`, is readable and is at most 256 MB. Client-only, because the service receives bytes and never a path. The detail says which check failed | `unreadable_file`, `file_too_large` |
| `LedgerHandle` | An open, schema-checked ledger, or a refusal (section 4) | `ledger_*` |
| `Settings` | `Settings` itself, parsed once through `load_settings()` | `config_invalid` |

Limits are named constants in `adperf.inputs.limits`. No other module writes a number such as 500. The body limit `MAX_BODY` (1 MB) and the upload limit `MAX_UPLOAD` (256 MB) at `service/routes.py:41` and `:42` move there too, and `Route.max_body` reads them from it.

Two entry points are out of scope on purpose.

- The `query` command (`commands.py:435`) runs raw SQL against the research warehouse. The caller is a developer and the SQL is the input, so no type applies.
- The research commands and their `dataset` and `limit` options (`commands.py:455` and later) keep their own checks. Their names sit in a fixed exemption list in the lint, and the list cannot grow.

### How each boundary maps the refusal

| Boundary | What the refusal becomes |
|---|---|
| Service | `Envelope[RefusalPayload]` with the status from `RULES`. 400 for a bad value, 404 for an unknown id, 409 for a state conflict (an upload that is unknown, blocked or retracted), 413 for a body over its limit, 415 for a content type, 503 with `Retry-After` for a ledger that is locked or full. Auth failures keep their empty body |
| Script command | Exit code from `RULES` (2 for input, 1 for the environment, 1 for a blocked upload as today; the upload reader's refusals exit 2 from Phase 1, which pulled that part of Phase 4 forward). One line on stderr, `error: <text>`. With `--json`, one `Envelope[RefusalPayload]` on stdout, the same exit code and nothing on stderr |
| Rust client | Pre-checks schema limits only, taken from the schema (section 2), and returns the same `kind` when one fails. It never checks a context rule. A refusal from the service is shown as it arrives. Its file checks are described under "Client-only checks" |
| Terminal interface | A refusal with a `field` is drawn under that input in the open sheet. Other refusals go to the status line. The text is `say.text` unchanged. Each `next_steps` label is an action, never a command line, as `tui.md` already says |
| Desktop app | A refusal with a `field` is drawn inline under that input. Other refusals are a toast with the same text and the step as a button |

A script command parses before it asks the service, with the same functions the service runs. When the service holds the clock and the ledger, the command forwards the service's refusal and does not decide a context rule itself.

### Client-only checks

Three clients check files on their own machine before any request. They stay client-only, and each failure becomes a `Refusal` of the same shape.

- The Rust client function `validate` in `app/crates/adperf-client/src/upload.rs` returns a `Rejection` for a missing file, a non-file, a symlink, a `..` segment, a wrong extension, a file over `SIZE_LIMIT` (256 MB) and an unreadable file. The same file checks a breakdown name against `NAME_LIMIT` (40) and an upload handle as 16 hexadecimal characters. These become `LocalFile`, `Dimensions` and `UploadId`, and the constants come from the schema.
- The terminal interface path input (`Stage::Path` in `app/crates/adperf-tui/src/upload.rs`) calls that `validate` through `app/crates/adperf-tui/src/edge.rs`. It inherits the same checks and draws the refusal under the input.
- The desktop app reads a dropped file through the same Rust client. `app/src/upload.ts` only turns the rejection reason into text (`rejectionText`). `app/src/UploadSheet.tsx` derives a custom breakdown name from a header (`customName`), and after Phase 3b it reads the limit from the schema.

**The service state file.** `read_info` (`service/state.py:133`) returns `None` for a corrupt `service.json`, so a damaged file reads as "not running" and a running service goes unseen. An absent file stays "not running". A file that exists and does not parse is a refusal, `service_state_corrupt`, in the environment family, with the step "Remove `service.json` and start the service again".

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

**Pick A for everything that is not a route, and B for routes.** The rule is "A = B (`Route.params` models) for routes, plus a parse module for everything else". The failures are spread over seven kinds of entry point, and only the routes have a request shape. Each route declares its parameter model (see below), and each model is built from the A types, so a limit is written once and generated outward. A body model such as `DecisionRequest` stays and is built from the A types, as it is now. What A adds is the owner for everything that is not a route.

Two parts of this are not proven, and Phase 3a settles them before Phase 3b depends on them. Phase 3a prototypes `ChangesParams` end to end: the `Annotated` types, the generated schema, the Rust type from `gen-contract`, and the check that `typify` (used by `gen-contract`) turns the `pattern` of the note into a checked Rust newtype. If it does not, the fallback is a Rust test that reads the schema and asserts that `NOTE_LIMIT`, `ID_LIMIT` and the segment pattern equal it, which ends the drift but leaves the check hand-written. The second gap is the calendar rule (`2026-02-31`). The schema cannot express it, so the Rust `Day` must parse a real date. That is one rule that cannot be generated.

### Phase 3a result: what the prototype showed

`ChangesParams` and `DecisionRequest` are generated into `docs/contract/v1.schema.json` (contract 1.13.0) from the `Annotated` types in `adperf.inputs`, and `gen-contract` turns them into Rust.

- **`typify` does turn the note's `pattern` into a checked Rust newtype.** The schema holds `maxLength: 500` and the pattern `^[^ -	--]*$` on the `note` property. `typify` 0.10 writes `DecisionRequestNote(String)` with a `TryFrom<&str>` that checks the length with `chars().count()` and the pattern with `regress`, and a `Deserialize` that goes through it. The recommendation id gets the same treatment (`DecisionRequestId`, length 1 to 64 and its pattern). A note of 501 characters, a tab, a NUL, a DEL and a C1 control are refused when the JSON is read, and a line feed and 500 accented characters are accepted (`app/crates/adperf-client/tests/contract_inputs.rs`). The one cost is a `regress` dependency in `adperf-client`. The fallback of a hand-written Rust test that reads the schema is not needed, so Phase 3b replaces the hand-written `Note`, `RecommendationId` and `Segment` with the generated types.
- **The type needs the property to be a plain string with no null.** A nullable field is `anyOf` with `null`, which `typify` turns into a different shape, and the contract allows no null anywhere. The schema for the input models is therefore generated with a generator (`AbsentNotNull` in `adperf.contract.schema`) that writes an optional field as a property that is not required. The Rust field is `Option<...>` with `skip_serializing_if`, so it is omitted and never null.
- **A date loses its pattern in Rust.** A property with `format: date` becomes `chrono::NaiveDate`, and `typify` ignores the `pattern` beside it. The calendar rule is therefore checked by `chrono` (it refuses `2026-02-31`), and the `YYYY-MM-DD` shape and the 2000-01-01 floor are not in the Rust type. Phase 3b keeps the hand-written `Day` for those two rules or adds a `Day` newtype in the schema.
- **The TypeScript generator emits nothing for these models.** `json-schema-to-typescript` writes only the types reachable from the root, and the input models are not. Phase 3b reads the limits from the schema file directly, as the design already says for the limits file.
- **Only the routes' models are in the schema so far.** The other parameter models (`RunParams`, `HomeParams`, `EventsParams` and the rest) are built from the same types and checked by the Python tests. They join the schema in Phase 3b, when a client reads their limits.

### Phase 3b result: limits in the schema and the clients

Contract 1.14.0 writes one named schema per input type a client checks into `$defs` (`Day`, `Limit`, `Offset`, `RouteId`, `RecommendationId`, `UploadId`, `Note`, `Currency`, `DimensionName`, `DimensionHeader`, `LocalFile`), generated from the `Annotated` types in `adperf.inputs`. The Day floor travels as `formatMinimum` and the export size as `maxBytes`. `gen-contract` writes every limit of those types as a constant in `contract::limits`, and `pnpm gen:contract` writes the same constants to `app/generated/limits.ts`.

- **The hand-written Rust types stay and take their numbers from `contract::limits`.** The plan was to replace `Note`, `RecommendationId` and `Segment` with the `typify` newtypes. Since #90 those three and `Day` carry Kani proofs over their byte checks, and a `regress` pattern cannot be model-checked, so the types keep their byte checks and read their limits (`NOTE_MAX_LENGTH`, `RECOMMENDATION_ID_MAX_LENGTH`, `ROUTE_ID_MAX_LENGTH`, `DAY_FORMAT_MINIMUM`, `LIMIT_*`, `OFFSET_*`, `LOCAL_FILE_MAX_BYTES`, `DIMENSION_*_MAX_LENGTH`) from the generated module. `app/crates/adperf-client/tests/contract_inputs.rs` is the drift test: it compares each constant with the committed schema and runs a corpus of texts through both the hand-written type and the schema pattern, length and floor, and they must agree on every one.
- **`Day` parses a real date and refuses a day before 2000-01-01**, as the service does. `Segment` refuses more than 128 characters. `Route::Home` and `Route::Recommendations` take `Limit` (1 to 1000) and `Offset` (0 to 10 000 000) instead of any `u32`. A count is a whole number written as an integer, as the type table above says (no floats): the service reads a query value with `-?[0-9]+`, and the Rust client takes a JSON number only when it was written as an integer, so `-0` is 0 for both and `1e3`, `5e1`, `0.0` and `1.5` are refused by both, though each is a whole value JSON Schema's `integer` would accept. The client sends the number as plain digits (`?limit=1000`). One gap is left: `serde_json` keeps `-0` as the float `-0.0` and keeps no text, so the client also takes `-0.0` and `-0e0` as 0; the service refuses them. `contract_inputs.rs` (`a_limit_and_an_offset_take_the_integers_the_service_reads_from_a_query`) checks the client against that grammar.
- **What the Kani proofs cover.** The day proofs cover the 2000-01-01 floor for every 10-byte input. The segment proof takes any bytes but only up to 16 of them, so it never reaches the 128 limit, and no Kani proof covers the length cap. A proof over a symbolic length up to 129 took 146 s even over fixed bytes (260 s with one symbolic byte), which put the Kani job at 11 to 13 minutes against its 15-minute timeout, so it was dropped. The cap is covered by the `route.rs` unit test (128 and 129) and by the drift corpus, which runs lengths 127, 128 and 129 in ASCII and in `é` against the schema.
- **The terminal interface** parses `--as-of` as a `Day` both for `tui` and for `--plain`, and `--screen campaign:ID` as a `Segment`, so it holds the same limits (`front.rs` tests). Before this change `--plain --as-of` passed the text to the engine unchecked.
- **The desktop app** caps the custom breakdown name the upload sheet derives from a header (`customName`) at `DIMENSION_NAME_MAX_LENGTH` and drops the underscore a cut can leave at its end; `app/src/limits.test.ts` is the TS drift test.
- **The service checks breakdown names and headers exactly as the schema states them**: a name of 1 to 40 letters, digits or underscores, and a header of 1 to 200 characters with no control character that is not all blank. The header pattern now states the "not all blank" rule (the blank characters are the Unicode `White_Space` ones that are not control characters), which the service and the Rust client already applied, so the three agree on a blank header. A JSON body's names and headers are checked as sent, with no `strip()`: Python's `strip()` also removes U+001C to U+001F and U+0085, which let a header such as `Device\x1f` through as `Device`. The written form `name=Header` (the query string) trims only spaces and tabs around the `=`. `tests/fixtures/text_corpus.json` is one corpus for the Rust drift test and the Python one (`test_a_preview_takes_the_breakdown_names_and_headers_the_committed_schema_takes`), which runs it through `PreviewRequest` and through the committed schema.
- **`uploads/preview` refuses `null`** for `known_at` and `currency`, and `Remote.upload` leaves them out when they are not given.
- **`service_state_corrupt`.** `read_info` returns `None` only for a missing file. A file that cannot be read, does not parse, or holds a pid or port out of range is `env.service_state_corrupt`, and `service status` and every served command print that one line and exit 1. `service stop` removes a file that was read but does not parse, and says that a service may still be running without it and how to find it, so a damaged file is never a dead end. A file it cannot read (a read error, which on Windows can be a passing lock, or a directory named `service.json`) is kept, and `stop` prints the refusal. `write_info` flushes and fsyncs the partial file before it replaces `service.json`, so a power cut leaves the old file or the new one, not an empty one. `client.stop` reads the file while it waits for the service to go, and a refusal there is one `error:` line, not a traceback. This removes the `state.{status,stop}.{garbage,invalid_utf8}` crashes, and on POSIX the `state.*.pid_{huge,beyond_int64}` crashes.
- **A trailing slash is part of the id.** The router no longer strips it, so `campaigns/c1/` is refused with `bad_id` where it was served as `campaigns/c1`, which is what the Rust client already did. The router also no longer collapses a leading `//`: `//campaigns/c1` is a 404 where it was served before. No client in the repo sends one.
- **The sweep's model of the Rust client** (`client_day`, `client_segment`, `client_count` in `scripts/abnormal_http.py`) reads the limits from `adperf.inputs.limits`, the service's own constants, so the sweep cannot see a client and a service that disagree on a limit. The guard for that is the test chain: `test_committed_schema_matches_the_types` pins the committed schema to the service, and `gen-contract --check`, `contract_inputs.rs` and `limits.test.ts` pin the clients to that file. A future day is a context rule, which a client never checks (section 1): the client forwards it and returns the service's refusal unchanged, so the model gives the client no vote on it rather than crediting it with a refusal. The model has no client vote at all for `run`, `brief`, `capabilities`, `changes` `as_of` and `track-record`, where the Rust client is not modelled. For a count, the model reads a probe value two ways: the service gets it as query text, and the client is given the same characters as a JSON number. `client_count` accepts exactly what both accept, an integer written `-?[0-9]+` in range, so `-0` is 0 and `1e3` is refused, as both refuse it; the `exponent` probes agree on all three surfaces. The probes' `expect` values are unchanged.

Gate, read from `abnormal-baseline.json`. `INCONSISTENT` on `http.*` is 98 to 63 (132 at Phase 0), so the gate as first written (132 to 0) is not met, and the phase table now states the measured result. 41 ids leave the baseline (241 to 200), plus 6 from `abnormal-baseline.posix.json` (8 to 2). No id was added or relabelled. Of the 41, 27 leave by a change to the product and 14 by a correction to the sweep's model of the Rust client, with no client code change:

- 9 are future days: `http.{campaign,home,segments}.as_of.{future,far_future}`, `http.changes.since.{future,far_future}` and `cmd.changes.since.future`. The old model said the client accepts them; it forwards them, and the service refuses them by its clock.
- 5 are 30 February: `http.{campaign,home,segments}.as_of.feb30`, `http.changes.since.feb30` and `cmd.changes.since.feb30`. `route.rs` refused `2026-02-30` before this phase, and the old model said it accepted it.

Two of the 14 (`http.home.as_of.{future,far_future}`) are among the 52 ids of the one-time allowance. Of the 52, 14 are deleted. The other 38 are 19 `cmd.*` ids and their 19 `http.*` twins: `{run,brief,capabilities,changes,track-record}` with an `as_of` before the data, in year one or in the future (not every command has every one), `changes.since.before_data`, `brief.limit.{zero,int32_over}` and `run.show.{huge,int32_over,u32_over}`. In each the route refuses and the script command accepts.

Each of the 63 `http.*` ids left shares a sweep group with a `cmd.*` twin in the baseline, and the twin disagrees with the route. `mark_inconsistent` marks every member of a disagreeing group, so the route id cannot leave until the command agrees, and that is Phase 4's work. In 62 of them the route refuses and the command accepts. `http.preview.platform.empty` is the reverse: the service accepts an empty platform (it means `auto`) and `cmd.upload.platform.empty` refuses it. Moving the 63 to Phase 4 follows from the owner's 2026-12-11 decision that Phases 3b and 4 together clear the allowance.

### Phase 4 result: script commands on typed inputs

Every script command that has a route twin now parses its options with the route's own model from `adperf.inputs`, so a command refuses what its route refuses, with the same `kind`, `code`, `field` and text. `run` uses `RunParams`, `brief` `RecommendationsParams`, `capabilities` and `track-record` `AsOfParams`, `changes` `ChangesCommandParams` (`ChangesParams` plus a `ShowIn` for the campaigns it prints), `explain` `RouteIdParams`, `recommend approve`, `reject` and `undo` `DecisionRequest`, and `ingest upload` `PreviewQuery`, the model of the streamed preview route, unchanged from Phase 3a. The day is the machine's local date, as the service's injected clock is.

- **The models moved to `adperf.inputs.models`.** `adperf.inputs.params` imports `IssueCode` from the engine for `CommitRequest`, and the engine loads numpy and duckdb, so a command that imported it broke the rule that the served path never loads the engine (`test_the_served_path_never_imports_the_engine`). The models without an engine type live in `models.py`. `params.py` keeps `CommitRequest` and the schema lists and re-exports the rest, so the routes import the same classes. The field order of every model is the one Phase 3a shipped.
- **The parse runs in the command body, not in a typer `parser=`.** A typer parser that fails is a click usage error: a box on stderr, and no way to print the `--json` envelope, because click converts an option before it knows whether `--json` was given. The options are plain text (`metavar` keeps `YYYY-MM-DD` and `INTEGER` in `--help`), and each command calls `_parsed(Model, ...)` inside `_friendly_errors`. A refusal is one `error:` line on stderr with the exit code from `RULES` (2 for every input code), or with `--json` one envelope on stdout and nothing on stderr, whose `command` is the command's own answer name and whose `as_of` is today.
- **`--json` on the other error paths** prints what the route answers in the same situation. An unknown estimate id in `explain` is the route's `Envelope[Say]` with `service.no_such_estimate`, exit 1. An empty ledger in `run`, `brief`, `capabilities`, `track-record` and `changes` is the route's `Envelope[Empty]`, exit 1. A ledger held by another process is `env.ledger_locked`, exit 1. A file `ingest upload` cannot read is the reader's `unreadable_file`, exit 2 (typer no longer checks that the file exists). `service status --json` prints `env.service_not_running` (exit 1) when no service file exists; without `--json` it still prints `no service is running`. A service that stops answering mid-request is `env.service_not_running` too, exit 1, and the plain line is unchanged (`the adperf service did not answer: ...`). A job that failed after a 202 already carries a `Say`, so `--json` prints that `Envelope[Say]`, exit 1.
- **`since` after the answered day** is refused with `since_after_answer` (exit 2) on both paths: `Local.changes` runs the route's `check_window`, and the engine raises the same refusal where it raised a `ValueError`.
- **A second verdict** follows section 3 in the engine's `decide`, so the route, the served command and the in-process command share it. The same verdict again is a no-op and writes nothing. A different verdict on a decided recommendation is refused with `already_decided` (409, exit 2, `field` `verdict`), and the step is the undo. An undo (`pending`) still deletes the row as #49 shipped it, and a verdict on a pending recommendation is recorded. The decision route forwards the refusal instead of turning it into `unknown_recommendation`.
- **A breakdown header the file does not have** is refused in `engine.prepare_upload` with `bad_text`, `field` `dimensions` (the field the engine's other breakdown refusal uses), so the command and the preview route refuse it alike. The check compares the header the mapping matched with the one named, so a misspelt header (`--dimension device=devise`) is refused even when the platform's own alias would have found the column; before, the alias read it without a word. One difference stays: a malformed `--dimension` or `?dimension=` is refused while the query is parsed, and that refusal names the input the request sent, `dimension` (section 2: `field` is the input name; `test_inputs.py` and `test_service.py` pin it). The JSON body's input and the engine's breakdown refusals are `dimensions`. Renaming either would change an answer clients already get, so both stay.
- **`analyze ctr` without a CTR mart** says `run adperf build first`, the error it already gave for an empty one, where it raised a DuckDB catalog error.
- **`Backend` takes parsed values.** `run(AsOf | None, Show)`, `brief(AsOf | None, Limit)`, `changes(AsOf | None, Day | None)`, `track_record` and `capabilities(AsOf | None)`, `explain(RouteId)`, `decide(RecommendationId, Verdict, Note | None)` and `upload(Path, PreviewQuery, Path | None)`. A caller holding a `str` or a raw `date` fails `mypy`.
- **`tests/test_boundary.py`** is the lint. For every script command that reaches the `backend` module, by any name, it follows each option that is not a `bool` or a `Path` through the command and the helpers it is passed to, and fails unless the option reaches `_parsed` (or `_accepted_codes` for `--accept`). It fails on any call of an `adperf.inputs` `NewType` in `commands.py`, on an `int`, `float`, `date` or `datetime` option that typer would convert, on a research command (`fetch`, `load`, `query`, `analyze ctr`, `analyze uplift`) that reaches the backend, on a `Backend` parameter whose type is not from `adperf.inputs` (other than `Path` and `Verdict`), and on `fromisoformat` or `strptime` in `commands.py`, `backend.py` or `service/routes.py`, or `int()` or `float()` in `commands.py` or `routes.py`. The backend counts as reached through `backend`, a module-level name bound to it (`_pick = backend.choose`, an `import ... as`), or an import of `adperf.backend` inside the function. Tests of the lint feed it small bad commands: the backend reached through an alias in the function and at module level, the backend imported inside a command, an unrelated parse with the raw value wrapped in `RouteId`, an `int` option, an option a helper skips, and a real command moved onto the research list.
- **`tests/test_command_inputs.py`** asks a live in-process service each refused input first and compares the command's plain line and `--json` envelope with the route's answer. The `changes --show` cases are compared with the `/run` route's `show`, because the `changes` route takes no `show`. Each `since` guard (the backend's `check_window` and the engine's refusal) has its own test, as do `ledger_locked`, a service that stops answering, a failed job's `Say` and `analyze ctr` without a mart.

What a script sees change on the command line: `--as-of`, `--since` and `--known-at` refuse a day before 2000-01-01, an unpadded day such as `2026-9-5` and (except `--since`) a day after tomorrow, where they took them before. `--since` after the answered day exits 2 with `since_after_answer` where it exited 1. `--show` and `--limit` refuse a sign, a space, an underscore, a negative number and a value above 1000 (`--limit` also 0), where typer's `int` took them. `explain`, `recommend approve`, `reject` and `undo` refuse an id their route refuses (a space, `_`, an emoji, more than 64 or 128 characters) with `bad_id`, where they answered "no such" before. `--note` refuses more than 500 characters or a control character other than a line feed. `recommend reject` after `approve` (or the reverse) is refused until the decision is undone. `ingest upload` takes an empty `--platform` as `auto`, upper-cases `--currency`, and refuses a currency that is not three letters, a breakdown header that is empty, holds `=` or is not in the file (a misspelt header included), and a breakdown named twice; a missing file is one `error:` line from the reader, still exit 2. With `--json`, every error above is an envelope on stdout.

Gate, read from `abnormal-baseline.json`. The owner's 2026-12-12 decision on #105 moved the 63 `http.*` `INCONSISTENT` ids left by Phase 3b, and with them the 38 ids of the one-time allowance, into this phase's target. It covers nothing else here. The criteria in the phase table are unchanged; the result against each:

- `INCONSISTENT` on `cmd.*` is 65 to 0, and the 63 `http.*` twins go to 0. Met.
- `CRASH` on `cmd.*` is 8 at Phase 0, 4 before this phase and 0 after. Met. The `config.init.*` `CRASH` and `SILENT` ids in `abnormal-baseline.nt.json` and `.posix.json` go through `adperf init` with a bad `ADPERF_*` value; they belong to Phase 6a (`load_settings`, `config_invalid`) and stay.
- `SILENT` on `cmd.*` is 5 at Phase 0, 1 before this phase and 0 after. Met, and the route twin `http.preview.dimension.missing_header` leaves with it.
- `test_boundary.py` is green. Met.
- `recommend reject` after `approve` is refused. Met.

The baseline is 200 to 66. 134 ids leave: the 128 `INCONSISTENT` ids, the 4 `cmd.*` `CRASH` ids (`cmd.{brief,changes}.as_of.year_one`, `cmd.changes.since.year_one` and `cmd.other.analyze_ctr_unknown_dataset`) and the 2 `SILENT` ids `cmd.upload.dimension.missing_header` and `http.preview.dimension.missing_header`. No id was added or relabelled, and `abnormal-baseline.nt.json` and `.posix.json` are unchanged. A new probe, `cmd.changes.since_after_as_of`, is the command twin of `http.changes.since_after_as_of` and passes, and so do the new pair `cmd.upload.dimension.typo_header` and `http.preview.dimension.typo_header`. The `http.campaigns.id.shared_by_two_accounts` probe now seeds a file with the `device` column its seed maps, and checks that its upload was logged; when it was not, the sweep reports a harness error, so a failed seed can no longer read as `SILENT`. The 38 command-side ids of the one-time allowance are among the 134, so the 52-id allowance is cleared.

Deferred from the scope column: `--json` cannot cover a click usage error (an unknown option, a missing argument), which click prints before the command runs; that needs a design choice. It is the only deferral. A decision whose job outlives the route's wait and is then refused with `already_decided` reaches the served command as a failed job, so it prints the job's `Envelope[Say]` and exits 1, not 2. `fetch` and `load` have no `--json` option. The same-verdict repeat of section 3 is met (#109): `engine.decide` answers `Decision(recommendation, "already_recorded")` and writes nothing, whatever the note, so the first note and `decided_at` stay as they were. The decision answer carries it as `outcome` (contract 1.15.0).

### Structure that replaces instruction

- `Request` (`service/routes.py:61`) loses `one`, `day`, `number` and `seconds`. A route declares the parameter model it takes, `Route(handler, params=ChangesParams)`, and the dispatcher builds it before the handler runs. A handler cannot see a raw string.
- The `since` against latest-day rule runs before `jobs.submit`, in the dispatcher's read of the latest upload day, so a refused request never queues a job.
- The engine's own `since` check becomes an assert on a `Window`, which is already valid.
- A typer option takes a parser from `inputs` (`parser=inputs.cli.day`), and every command passes parsed values to `Backend`. The parsers wrap the same functions and turn a `Refusal` into a typer error with the right exit code.

## 3. Upload safety

### The reader

`inputs.read_export(raw: bytes, name: str) -> Table` is the only way bytes become rows. `mapping._decode` and `_rows` move behind it. The steps run in a fixed order, and each failure is a refusal.

1. Refuse empty bytes (`empty_file`) and bytes over the cap (`file_too_large`).
2. Detect a byte-order mark. UTF-16 with a mark decodes as UTF-16.
3. Sniff for binary before any decode. A NUL byte outside UTF-16, or a high share of C0 control bytes in the first 64 KB, is `binary_file`. This is what stops the latin-1 fallback from reading an image as text.
4. Decode in this order: `utf-8-sig`, UTF-16 with a byte-order mark, then cp932. cp932 accepts many byte strings that are not Japanese, so a check follows the decode. If the text holds CJK characters and its headers match no platform mapping, decode the same bytes as cp1252 and keep that result when its headers match. If no decode gives matching headers, refuse with `unreadable_file` and name the encodings tried in the detail. The latin-1 fallback at the end of `mapping._decode` (`mapping.py:155`) is removed.
5. Normalise line endings. CRLF, CR and LF all become LF before the delimiter is guessed. `csv.reader` takes `newline=""`, so a quoted cell that holds a line break survives.
6. Set the csv field limit and cap rows at `MAX_UPLOAD // 32` (a row of a day and one measure takes at least 32 bytes in a real export, so the byte cap is the one knob), so a one-cell file of 100 MB is a refusal and not a `_csv.Error`.

The cp1252 decision is settled before Phase 1 starts, because step 4 depends on it. Two fixtures pin it. A cp1252 export decodes through the check. A file whose encoding the check guesses wrong is refused with `unreadable_file` and the list of encodings tried.

The reader returns text, delimiter and rows. The platform detection and mapping that follow can only see a `Table`.

### The preview level

The preview has one level, computed from its issues by one function. It is named `PreviewLevel`, so it does not clash with the decision `Verdict`.

```python
class PreviewLevel(StrEnum):
    ok = "ok"
    warn = "warn"
    block = "block"
```

`level(issues)` is the highest severity, and it replaces the `blocked` property as the source. The contract keeps `blocked` for readers built against 1.9 and derives it from the level in one place. It is removed at the next major.

Each `Issue` gains `overridable: bool`. A block that is overridable can be written after the person accepts it by code. A hard block cannot.

| Rule | Code | Level | Overridable |
|---|---|---|---|
| A measure column that some platform mapping would read from this file's headers is not mapped by the chosen mapping (spend, clicks, conversions, impressions) | `measure_lost` | block | yes |
| A forced platform maps fewer measure columns than auto-detection maps for the same file | `measure_lost` (the detail names the platform that matches, "meta matches 7 of 7") | block | yes |
| A negative spend value | `negative_spend` | block | yes, refunds exist |
| More than one currency in the rows | `mixed_currency` (today a warn) | block | yes |
| Rows dated after `today + 1` (see "The future-date rule") | `future_rows` | block | no, an export cannot hold days that had not happened |
| Duplicate cells from an unmapped split column | `unmapped_breakdown` (today a block) | block | no |
| This file's days overlap a live upload with the same `known_at` | `overlaps_upload` | warn, with the retract step | not needed |
| An unmatched header that no platform maps to a measure (`Reach`) | `unknown_headers` | info | not needed |

The measure rule is one function. `measure_coverage(headers)` returns the measure targets each platform mapping would read from the headers. `measure_lost` is the targets that another mapping covers and the chosen one does not. A forced platform that matches fewer is a special case of the same set difference, so the rule has no forced branch.

The override is explicit and per code. `UploadCommit` carries `accepted: list[Code]`. A commit with an overridable block whose code is not in `accepted` is refused with `upload_blocked` and names the code. `--yes` never implies acceptance. The script command takes `--accept measure_lost`, repeatable. The terminal interface and the desktop app show the block with its detail and offer a second, separate confirm per code, with focus on Cancel. The accepted codes are written into the upload's stored `quality`, so the ledger records that a person chose to write a lossy file.

The wording on #65 ("Wrote 16 rows" after a degraded read) ends because the written count is only reachable after a level that passed or was accepted.

### One undo model

PR #49 adds an undo for a decision, the verdict `pending`, and its undo deletes the decision row. The ledger otherwise only appends, and a retract needs an exact history. This design uses one undo model, the dated event, for both. A decision would then append one event per verdict, and an undo would append `pending` instead of deleting. That is an open item for #49 (section 8). The rule for a second verdict below holds under either storage.

**A second verdict.** One rule covers it, and it matches the undo.

- The same verdict as the current one is a no-op. The answer says `already_recorded`, and nothing is written.
- A different verdict on a recommendation that has one is refused with `already_decided`, 409. The text names the current verdict and the step "Undo it first".
- A verdict on a recommendation that is pending (never decided, or undone) is recorded.

So `recommend reject` after `recommend approve` no longer flips the decision with no notice (#71). The only way from approved to rejected goes through the undo that the terminal interface confirm dialog already offers.

### Undo an upload

A retracted upload is an upload you mark as a mistake. adperf stops using it from that day on, but keeps it on record, so earlier answers and scores stay exactly as they were. An upload is `live` or `retracted`, and its state on a given day is its last event dated on or before that day.

```mermaid
stateDiagram-v2
    [*] --> live: commit
    live --> retracted: retract
    retracted --> live: commit of the same file
    live --> live: retract of retracted, commit of live (no change)
    retracted --> retracted: retract (no change)
```

- New table `engine.upload_events(upload_id, event, at, seq)`, with `event` in `retracted`, `restored`. `at` is the local day of the event, from the injected clock. `seq` orders events. `engine.uploads` is untouched.
- `engine.observations` takes the question's `as_of` and excludes the rows of an upload whose last event on or before that day is `retracted`. A question with an `as_of` before the retract day still sees the file, so time travel and logged scores stay exact. A question on or after the retract day, and any later scoring, no longer sees it. The view is the one join point for delivery rows, so no engine code learns about retraction. `delivery_as_of` already keeps the latest `known_at` per cell, so retracting a newer upload exposes the older one again, which is the meaning of "as if it was never uploaded".
- Estimates already logged are not changed and keep their `snapshot_id`.
- `UploadRow` gains `state` (`live` or `retracted`, as of today). The uploads list shows both.
- The ledger revision (the key of the answer cache) includes the `seq` of the last event dated on or before the question's `as_of`. A retraction moves only the questions it changes, and an answer for an earlier day keeps its cache entry.

**The test that pins the choice.** Log estimates, score them, retract the data that scored them, and check the track record for every day before the retract day. It must equal the record from before the retract, row for row.

Idempotence follows from the key. The event is keyed by `(upload_id, state it moves to)`, and the writer reads the state before it writes, inside one transaction.

- Retract a live upload. One `retracted` event, a `LedgerChanged` with reason `retract`.
- Retract a retracted upload, on the same day or a later one. No row, no event, answer `already_retracted`, and no job result that claims a change. This matches `upload.skipped` for a repeated commit.
- Retract an unknown id. `unknown_upload`, 404.
- Commit a file whose id is retracted. `is_loaded` must answer by state. The commit appends `restored` and writes no rows, so a re-upload of the same bytes brings the file back and no duplicate rows exist. Questions dated between the retract and the restore stay without the file.
- Two retracts at once reach the single writer, so the second finds the first's event.
- A crash leaves nothing half-done, because the event and the revision change in one transaction.

Interfaces. Route `POST uploads/retract {upload_id}` answers 202 and a `Job` of the new kind `retract_upload`. The script command is `adperf ingest retract UPLOAD_ID [--json]`. There is no restore command, since re-uploading restores. The terminal interface and desktop upload lists get a Retract action with the confirm sheet pattern.

Two things need the capability engine to change with it. The sentence "Every date has been uploaded once" must count live uploads. A recommendation made from a retracted upload stays recorded, and is marked "from a retracted upload" in the brief. The second is a product call (see section 8).

### Phase 5a result: the retract engine

- **`engine.upload_events(seq, upload_id, event, "at")`**, with `event` in `retracted` and `restored`. The column keeps the name `at`, quoted in SQL, because DuckDB 2.0 reserves `AT` for time travel. `seq` is the primary key and orders the events of the whole ledger. A new event is never dated before the latest event, so `seq` order and day order agree, and a commit whose clock is behind the last retract restores on that retract's day, not before it. A retract and a restore of one upload on the same day are both dated that day; the later one in `seq` order is the state on that day and after, so the day's answers see the upload as the second event left it (`test_a_retract_and_a_restore_on_the_same_day_leave_the_later_one_in_force`, and `test_an_event_dated_before_the_last_one_takes_the_last_ones_day` for the clamp). `seq` is `max(seq) + 1` read inside the writer's transaction, so two connections that retract at once could both read the same maximum; the service has one writer, and a second writer process is refused by the ledger lock, but the retract route and job of Phase 5b must still run every move on that one writer. `engine.uploads` and `raw.upload_delivery` are untouched. `engine.upload_events` is in `MOVED_TABLES`, so an install whose warehouse holds events moves them into the ledger with the uploads.
- **The dated view.** `engine.observations` is now the table macro `engine.observations(d)`: the delivery rows known by `d`, less the rows of every upload whose last event dated on or before `d` is `retracted` (`engine.retracted_on(d)`). The undated view is dropped. The normalised rows are the view `engine.delivery_rows`, which only the macro reads, and the default day when the ledger has no event, the one case where the undated rows are the dated ones; `test_engine_queries_read_delivery_rows_only_through_the_dated_view` pins both. Reading the rows straight when there is no event keeps the service's empty-ledger check on the columns it read before, so a half-truncated ledger (`ledger.serve.truncated_half`) still answers 202 and fails in the job, as on main, where the anti-join made it a 500. `delivery_as_of(d)` reads the macro, and so does every query that read the view with `known_at <= d`: the cut, the entity names, the restated history, the snapshot id, the score inputs digest and the score memo. The research scripts that read the view pass `DATE 'infinity'`, the ledger as it stands now.
- **The default day.** While no upload is retracted, a question with no `as_of` is asked as of the newest upload's `known_at`, as before 5a, whatever events the ledger holds. While an upload is retracted, it is asked as of the newest live upload's `known_at` or the day of the last event, whichever is later. Without the second term a retract dated after the newest upload would never reach a question that names no day, since that day stays before the retract. The cost is that such a retract moves the window of every default question to the retract day, so a headline over the last seven days covers fewer days with data until the next upload; `test_a_retract_moves_the_default_day_and_a_restore_gives_back_the_answers_from_before` compares those answers with a fresh compute on that day. A retract then a restore leaves no upload retracted, so the default day, and with it every default answer, is again the one from before the retract. The brief and `decide` default to the newest day with logged estimates, not to the default day; once the ledger holds an event, that day is capped at the default day (`latest_estimates_day`), so estimates logged while the upload was retracted, on a later day, are not the default after the restore. A ledger with no event keeps the uncapped newest day, as before 5a. The same test compares the `run`, `home`, brief and `decide` answers from before the retract and after the restore. The review of PR #110 preferred keeping the window on the newest live upload and reading the upload states as of the last event. That needs a second day beside `as_of` in every dated query, and the estimates log, the score memo and the track record are keyed by `as_of` alone, so a default answer and an answer asked for that same day would log two different sets of estimates under one key. It waits for a phase that keys those tables by both days.
- **The revision key** adds the `seq` of the last event dated on or before the question's `as_of`, or of the last event for a question with no `as_of`. A retract moves the key of every question on or after its day and of the default question, and leaves the entries of earlier days in place. The run's one-state check compares the last `seq` beside the row count, so a retract between the two `begin`s of a run is seen.
- **Idempotence.** The writer reads the state and appends the event in one transaction, and appends nothing when the upload is already in the state the event moves to. `engine.retract_upload(con, upload_id, today=...)` answers `retracted` or `already_retracted`, and an id that `engine.uploads` does not hold is refused with `unknown_upload`. Section 3 keys the event by `(upload_id, state it moves to)`; the table has no unique constraint on that pair, because a retract, a restore and a second retract of one upload are three valid events, so the read inside the transaction is the key. 5a adds no route, job or command (Phase 5b).
- **Restore.** `is_loaded` answers by state, so the preview of a retracted file says it is not loaded. `commit_upload` of a retracted id checks the accepted codes as for any commit, then appends `restored`, dated by the commit's clock (`commit_upload(..., today=)`, the service clock on the service), not the preview's, writes no row and reports `restored`. `UploadCommitted.restored` is true and `already_loaded` false for a restore, with the sentence `upload.restored`. The service counts a restore as a ledger change. The overlap check of a preview counts live uploads only, so a corrected file previewed after the old one was retracted does not warn `overlaps_upload`.
- **`UploadRow.state`** is the state as of the list's `as_of` in the uploads list, so `uploads?as_of=` an earlier day shows the state on that day, and the state now in the sources of an explanation, which tell whether the evidence was retracted since (contract 1.16.0). When every upload is retracted, the uploads list still lists them, with `as_of` the day of the last event, and the answer routes answer `Empty` with the reason `all_retracted`; an answer as of a day before that event is computed as usual. **The capabilities count** follows the dated view with no code of its own: the restated history is read from `observations(as_of)`, so `single_upload` ("Every date has been uploaded once") counts live uploads.

Gate. The criteria in the phase table are unchanged; the result against each, with the test that measures it (`tests/test_retract.py`):

- A retract run twice leaves one ledger state. The second retract, on the same day and on a later one, answers `already_retracted`, and the delivery rows, the uploads, the events and the dated view on three days are equal to the state after the first (`test_a_retract_run_twice_leaves_one_ledger_state_and_says_already_retracted`). Met.
- A retract then a re-upload leave one ledger state. The re-upload writes no row, the delivery rows and the uploads are unchanged, the view after the restore equals the view before the retract, and a third commit changes nothing (`test_a_reupload_of_a_retracted_file_restores_it_on_the_commit_day_without_writing_a_row`). Met.
- Time travel and the answer cache agree after each. After the retract, its repeat and the re-upload, the answer for a day before the retract equals the answer from before and is not recomputed, the answer for a later day equals a fresh compute with the cache emptied, a repeated retract recomputes nothing, and a day between the retract and the restore stays without the file (`test_time_travel_and_the_answer_cache_agree_after_a_retract_its_repeat_and_a_reupload`). Met.
- The track record for days before the retract day is unchanged. Twenty-six days are logged and scored and the day-10 uploads are retracted on day 26. The track record as of each of days 0 to 25 equals the record from before the retract, row for row; the record as of day 26 differs, and equals a recompute with the score memo emptied (`test_the_track_record_for_every_day_before_the_retract_day_is_unchanged`). Met.

### Phase 6a result: ledger states and settings

`open_ledger(settings, mode) -> Ledger` in `adperf/ledger.py` is the one place a ledger opens. `Ledger` is a frozen `(con, path, mode)` with `close()`. `Mode.write` is claimed in a process-wide set, so a second writer on the same file in one process is refused before DuckDB sees it (DuckDB itself would share the instance and let both through). `Mode.read` is never refused by that set. `connect_ledger`, `LedgerError` and `LedgerInUse` are deleted, and every caller, test and script moved in the same change. `adperf/ledger_faults.py` holds the one classifier, `refusal_for(exc, path)`. It is the only module that reads DuckDB message text, and `test_duckdb_message_text_is_read_in_one_module_only` fails if another module carries one of its markers.

The file is classified before DuckDB is asked, and the DuckDB exception second.

| State | Detected by | Code | Step |
|---|---|---|---|
| Data folder that cannot be made (under a file, no right to create it) | `mkdir` of the folder | `ledger_missing`, or `ledger_read_only` / `ledger_full` for those errnos | `make_writable` |
| Folder where the file belongs, zero bytes, not a DuckDB header, tables adperf did not write, a table missing a column adperf writes | The file and its header, then one catalog query | `ledger_corrupt`, with the path of `data/raw/upload_csv` in the text | `move_ledger_aside` |
| Held by another process | DuckDB exception text, in the classifier | `ledger_locked`, with the pid when `service.json` names it | `stop_service` |
| Held by another writer in this process | The writer set | `ledger_locked` | `stop_service` |
| Read-only file or folder | DuckDB exception text, or `EACCES`, `EPERM`, `EROFS` | `ledger_read_only` | `make_writable` |
| Disk full | DuckDB exception text, or `ENOSPC`, `EDQUOT`, Windows 112 | `ledger_full` | `free_space` |
| Any other `IOException` during a read | Its type | `ledger_corrupt` | `move_ledger_aside` |

Nothing is deleted or rebuilt. A refused open leaves the file byte for byte as it was (`test_a_damaged_ledger_file_is_ledger_corrupt_and_is_left_exactly_as_it_was`). A file that cannot be read for its header (a lock on Windows blocks even a read) is passed to DuckDB, whose message decides between locked and denied. `os.access` is not used for the same reason.

The ledger written by an older adperf and a ledger written by another program fail the column check and are `ledger_corrupt` for now, because the versioned `ledger_too_old` and `ledger_too_new` belong to Phase 6b. Phase 6b replaces that case with a migration.

The service, the in-process commands and the jobs all classify the same way. `Local.ledger()` and `Service.reader()` turn a DuckDB or OS error into the refusal inside the session, and a failed job stores the refusal, so a full disk during a commit is `ledger_full` in the job and not a bare DuckDB sentence.

**Archive and the same bytes twice.** `commit_upload` writes the original to `<name>.<uuid>.part` and renames it with `os.replace`, and removes the part file on any failure, so two writers never leave a half file (`test_the_archive_is_written_under_a_temporary_name_and_renamed`, `test_a_failed_archive_write_leaves_neither_a_partial_nor_a_ledger_row`). A `ConstraintException` from the append is read as "already loaded" when the upload is live, and the report says `rows 0`, the answer the service gives (`test_a_primary_key_conflict_from_a_second_commit_of_the_same_bytes_is_already_loaded`). A constraint error on an upload that is not loaded is raised unchanged.

**Settings.** `load_settings()` builds `Settings` and raises `config_invalid`, one line per bad variable, with `field` set to the first bad field. `get_settings()` caches it, so a failed load is not cached. The limits are types on the fields (`Positive`, `NotNegative`, `Origin`, `OneLine`), a backoff ceiling below its base is refused, and the four path settings are checked without creating anything: a folder setting that is a file, a file setting that is a folder, a path under a file and, on Windows, the characters, reserved names and trailing space or dot it refuses. A path that is the derived default is not checked twice. A `.env` that is not text is the same refusal. The commands entry (`Entry`, a `typer.Typer` subclass) turns any `Refusal` that escapes a command into `error: <text>` and the exit code from `RULES`, or the `Envelope[RefusalPayload]` when `--json` is on the command line, so a bad setting is refused by every command and not only the ones that wrap their body.

**Contract.** None. The five ledger codes and `config_invalid` were in the schema from Phase 1, and `RULES` and the steps are Python. The schema, the TS and Rust contract files and the fixtures are unchanged, so there is no version bump, and 6b takes the next minor.

Gate. `CRASH` on the ledger and configuration probes is 0. The roadmap counted 33 on 2026-12-08, and the same probe families count 29 on today's Windows run, including the 3 Windows-only ids. The baseline files lose 40 ids from `abnormal-baseline.json` and all 3 from `abnormal-baseline.nt.json`.

| Probes (`ledger.*`, `config.*`, Windows) | Before | After |
|---|---|---|
| `CRASH` | 29 | 0 |
| `SILENT` | 16 | 2 |

- A bad ledger state ends in a typed refusal with its step. Measured by `tests/test_ledger_states.py` for each state, and by the sweep for the probes (`ledger.command.*` and `ledger.serve.*`).
- Each bad `ADPERF_*` value is `config_invalid` with its variable named. Measured by `tests/test_config_load.py` (19 values, the backoff pair, two at once, the path cases, `.env` that is not text) and by the three subprocess tests that run `python -m adperf.commands`.
- Two in-process writers give `ledger_locked`, the next one succeeds (`test_two_writers_in_one_process_give_ledger_locked_and_the_next_one_succeeds`), and a writer that fails to open does not keep its claim.
- The archive write is atomic and the same bytes twice read as already loaded (the three tests above).
- A ledger cut inside its data pages opens in DuckDB and fails on the first read. `open_ledger` reads one row of every table it owns before it hands the ledger out, so the command and the service both refuse it at the start as `ledger_corrupt`. A size-against-header check was tried and removed, because it refused healthy ledgers.
- Two ids stay, both `SILENT`: `ledger.command.wal_garbage` and `ledger.serve.wal_garbage`. DuckDB drops an unreadable tail of the write-ahead log by design, since that is what a crash mid-write leaves, and the ledger answers from its last checkpoint. adperf cannot tell a crash tail from damage, so the probe's expectation of a refusal cannot be met without losing the recovery DuckDB does. One POSIX-only id, `config.init.data_dir_invalid_chars`, stays in `abnormal-baseline.posix.json`, because `a<b>c|d` is a legal folder name there. The 6b ids (`ledger.*.old_schema`, `renamed_column`, `other_database`) left the baseline as refusals, not as migrations.

## 4. Ledger and environment

The ledger path goes through one function, `open_ledger(settings, mode) -> Ledger`, which returns a handle or raises a `Refusal`. Nothing else opens the file. Classification looks at the file first and the DuckDB exception second, so the text of a DuckDB message is parsed in one place.

| State | How it is detected | Code | Recovery step the refusal carries |
|---|---|---|---|
| Missing | The file does not exist. For a read it is the existing `Empty` state. For a write, or when `data_dir` itself is missing and cannot be made, it is a refusal | `ledger_missing` | "Upload an export to create the ledger", or "Choose a data folder you can write to" |
| Corrupt | The file is not a DuckDB file or fails to open with an integrity error | `ledger_corrupt` | "Move `ledger.duckdb` aside. Your original exports are in `data/raw/upload_csv`. Upload them again". Nothing is deleted or rebuilt without the person |
| Locked | `LedgerInUse` today. Another process holds the file | `ledger_locked` | "Run `adperf service stop`, or wait for the other process", with the pid when `service.json` names it |
| Read-only | Permission denied, a read-only file system, or a read-only file | `ledger_read_only` | "Make the data folder writable or set `ADPERF_DATA_DIR`". A read command does not fall back to a read-only open, because answers write to `engine.answers` |
| Disk full | `ENOSPC` while writing | `ledger_full` | "Free space and try again". The write is one transaction, so nothing partial remains |
| Old schema | `engine.meta.schema_version` is lower than the code's | `ledger_too_old` only if migration cannot run | Migration is automatic and idempotent. Before it, the file is copied to a temporary name and renamed to `ledger.duckdb.pre-v<n>`, so a crash never leaves a half copy that looks complete. A rerun finds the finished copy and reuses it. The refusal covers a migration that fails, and says the copy is intact |
| New schema | `schema_version` is higher than the code's | `ledger_too_new` | "This ledger was written by a newer adperf. Update adperf". The file is not touched |

The current stamp (`_schema_stamp` at `engine/_ledger.py:190`, a hash in a table comment) says only "same or different", so it cannot tell old from new. The two version codes therefore wait for Phase 6b, which adds `engine.meta(schema_version INTEGER)`, written by the migration step, and keeps the hash as a check inside one version. Phase 6b ships alone, because a migration is the one step in this design that rewrites the ledger.

**Concurrent writers.** The service is the one writer, and DuckDB's file lock stops a second process. Three places still race and each gets an owner.

- Two in-process commands on one ledger. The second gets `ledger_locked` with a retry step. It never gets a raw DuckDB error.
- The original-file archive in `commit_upload` checks `exists()` and then writes. It writes to a temporary name and renames, so two writers cannot leave a half file.
- A primary-key conflict on `upload_id` from two commits of the same bytes is read as "already loaded". The `rows_written 0` answer already exists for the service path, and the in-process path must give the same one.

**Configuration.** `Settings` is pydantic. A bad `ADPERF_*` value or `.env` today raises a pydantic `ValidationError` at the first `get_settings()`. `load_settings()` catches it and raises `config_invalid`, one line per field ("ADPERF_SERVICE_IDLE_SECONDS must be a whole number of seconds, 1 or more"). Field limits use the same `inputs` types. `data_dir` that is a file, an unwritable `service_dir` and a malformed `service_origins` entry are refusals with the same code and a `field`.

## 5. The invariant, enforced forever

The rule is held by structure first and by tests second.

**Structure.** Handlers cannot see a raw string (section 2). `Backend` takes parsed types (section 1). A refusal type with a code table cannot be built without a rule. The ledger opens through one function.

**The sweep in pytest.** `scripts/abnormal_sweep.py` classifies each entry point's failure. It is built on branch `abnormal-sweep` and is not merged, so Phase 0 commits it. This design uses it as the gate in two forms.

- `pytest -m sweep` runs the sweep against a fixture ledger in CI and compares the result with `docs/design/abnormal-baseline.json`. The baseline is a JSON map from case id to class, such as `"http.changes.since_after_as_of": "SILENT"`. It holds no counts. `abnormal-baseline.json` lists the ids that fail on every OS, and `abnormal-baseline.nt.json` and `abnormal-baseline.posix.json` list the ids that fail only there or in another class. A probe tied to one OS carries `platforms` and exists only on that OS. CI uploads each OS's ids, report and baseline as the `sweep-<OS>` artifact. The test fails on a failing case id that is not in the baseline, and on a baseline id that no longer fails or no longer exists. A phase deletes the ids it fixes in the same PR, so the file only shrinks. The last phase empties it and deletes it, and the test becomes "no failures". Counts in the phase table are read from the list.
- Coverage is derived from the code. The test enumerates every key of `ROUTES` in `service/routes.py` and every registered typer command, and fails when one has no probe. A new route or command cannot ship without a probe, and the research and `query` commands are the fixed exemption list from section 1.
- One recorded exception, approved by the owner on 2026-12-11: Phase 3a (#93) adds 52 `INCONSISTENT` ids to the baseline. They pass on main (44 handled, 8 refused) and become `INCONSISTENT` with this phase; the PR #93 body lists them. This is a one-time allowance, not a precedent. Phases 3b and 4 must delete all 52 ids, and no later PR may grow the baseline. Phase 3b deleted 14 of them. The 38 left (19 `cmd.*` ids and their 19 `http.*` twins, listed in the Phase 3b result) are command-side, and Phase 4 deleted them, so the allowance is cleared. This follows from the same 2026-12-11 decision that Phases 3b and 4 clear the allowance.
- `.github/CODEOWNERS` gets a line for the baseline file and the sweep, so a PR that grows the baseline needs an owner's review.
- The sweep classes are named here so the roadmap can refer to them. The sweep's own names win where they differ, and Phase 0 aligns this page to its report.

| Class | Meaning |
|---|---|
| `OK_REFUSED` | A typed 4xx, or a non-zero exit with a one-line message, or a `ValueError` from the reader |
| `OK_HANDLED` | Accepted and the answer is correct |
| `CRASH` | A 500, a dropped connection, a traceback, or an exception that is not a refusal |
| `SILENT` | Accepted but wrong or lossy, a job that failed after a 202, or a valid input refused |
| `INCONSISTENT` | The service, the commands and the Rust client disagree on the same input |
| `HANG` | No answer within the case deadline |

The sweep records four failing classes, and the roadmap gates use them. The finer split below is a reading note, not a second set of class names. The sweep does not separate these, and a gate that needs one counts the cases by the detail text in the inventory.

- `server_error` and `crash` are both `CRASH`. A 5xx is `CRASH`, so is a traceback.
- `late` is a `SILENT` whose detail says the job failed after a 202.
- `format` and `wording` fall under `INCONSISTENT` (the entry points disagree) or `SILENT` (the text is wrong), and the sweep does not count them on their own.
- `divergent` is `INCONSISTENT`.

**Property test on the reader.** `tests/test_read_export_property.py` uses Hypothesis, added to the `dev` extras. A settings profile sets `derandomize=True`, and CI caps `max_examples`, so a run is the same on every machine. It has three generators. Arbitrary bytes. A valid fixture mutated by line ending, byte-order mark, encoding, truncation, NUL injection, an oversized cell and a doubled header. A valid fixture with a forced platform. It asserts four properties.

1. `prepare_upload` returns a `PreparedUpload` or raises `Refusal`. It never raises anything else.
2. Rows are conserved. Rows read equals rows written plus `dropped_rows`, so nothing disappears unreported.
3. The upload id is the same for a file in CRLF, CR and LF.
4. A forced platform that maps fewer measures than auto-detection has level `block`.

**Lint.** `tests/test_boundary.py` parses `routes.py`, `commands.py` and `backend.py` with `ast`. It fails when a route handler or a script command reads `req.query` or `req.body` directly, when a `typer.Option` of type `str`, `int`, `float` or `datetime` has no `parser=` from `adperf.inputs`, or when those three modules call `date.fromisoformat` or `int()` on a request value. The scope is request values only. The engine reads text that the ledger wrote with `date.fromisoformat` (`engine/_changes.py:204`, `engine/_ledger.py:848`, `engine/_views.py:432`), and those calls stay. The error message names `adperf.inputs` and the type to use. A second test checks that every `Code` has a `RULES` row, a template and a step, and that no `RULES` status is 500.

**Contract tests.** The Rust and TS suites assert that their limits equal the schema's. The Python suite asserts the schema holds the limits `inputs` exports.

## 6. Roadmap

Each phase is one PR, and each ends in a state a reviewer can check. A phase starts only when the previous phase's gate is met. The order is risk first (crashes, then silent loss, then rejected-late and drift), and the structural phases come once the types they enforce exist. Counts in a gate are read from the sweep's baseline list. The counts are from the sweep run of 2026-12-08 (1,396 cases, 339 in the baseline).

PR #49 lands first, as contract 1.10.0. No phase below names a version. Each phase that changes the contract takes the next minor after the one before it. Phase 1 starts only after #49 merges. If Phase 2 and Phase 5a ship close together, they share one minor.

| Phase | Scope | Gate | Closes |
|---|---|---|---|
| 0. Baseline | Commit the sweep (`scripts/abnormal_sweep.py`, from `abnormal-sweep`). Add `pytest -m sweep`, the baseline list of case ids, the route and command coverage check and the CODEOWNERS line. Fill in the counts on this page. Align the class names | Baseline recorded: `CRASH` 57, `SILENT` 105, `INCONSISTENT` 177, `HANG` 0. The test fails on a new failing case id and on a stale baseline id | none |
| 1. Refusal and reader | `adperf.errors.Refusal`, `Code`, `RULES`, and `inputs.read_export` with the encoding order, the cp1252 check and fixtures, and the property test. The reader is used by `prepare_upload` and the service preview. Contract: next minor adds `RefusalPayload`. `service.routes.Refusal` moves onto the new type and the routes answer with it | `CRASH` on the upload reader, `ingest upload`, `uploads/preview` (JSON and octet-stream) is 16 to 0. CR-only, binary, cp1252 and wrong-guess files each give the right outcome. Property test green | none directly. Ends the crash class |
| 2. Upload level | `PreviewLevel`, `overridable`, the rules of the table, `accepted` on commit and `--accept`, `overlaps_upload`. Contract: next minor. The preview and commit paths in the terminal interface and the desktop app show the block and the second confirm | `SILENT` on the upload entry points is 60 to 0. The meta file with `--platform google_ads` is blocked and names `meta`. A forced and an auto upload of one file give a warn, not an `Every date uploaded once` answer | #65 (silent write and wording). The remove half waits for Phase 5b |
| 3a. Inputs and Python routes | The `inputs` types, `Route.params`, the dispatcher, the `since` rule before `jobs.submit`, the future-date rule, `MAX_BODY` and `MAX_UPLOAD` in `limits`, and the `ChangesParams` prototype through `gen-contract`. The `Backend` signatures moved to Phase 4, with the script commands that call them | On every service route, `SILENT` is 22 to 0 (9 of them a job that failed after a 202), `CRASH` stays 0, and a future day, an over-long note and an out-of-range number are refused. `GET /changes?since=2027-01-01` answers 400 with the text of the issue and no job. The prototype's typify check has an answer, recorded on this page | #68 items 1, 2 and 3 (service half) |
| 3b. Schema limits and clients | Limits written into the schema. Rust `Note`, `RecommendationId`, `Segment`, `LocalFile` and `Day` take their limits from it, and `Day` parses a real date. The TS limits file, the upload sheet and the terminal interface read the same limits. The Rust and TS fixtures move to the new codes. `service_state_corrupt`. `PreviewRequest` still accepts `null` for `known_at` and `currency`, and the Python `Remote.upload` sends `null` for both when they are not given; 3b makes `Remote.upload` omit them and then refuses `null` there, as `DecisionRequest` already does | The Rust and TS drift tests are green. `INCONSISTENT` on the service routes is 98 to 63 (132 at Phase 0). Each of the 63 shares a sweep group with a `cmd.*` twin that disagrees with the route, so it moves to Phase 4, following the owner's 2026-12-11 decision that Phases 3b and 4 clear the allowance | none new. Ends the limit drift |
| 4. Script commands | Each command parses its options with its route's model from `inputs` (in the command body, not a typer `parser=`; see the Phase 4 result), and the `Backend` signatures that take their parsed values (moved here from 3a). Exit codes from `RULES`. Input refusals exit 2 where they exit 1 today, a change that scripts see and that Phase 1 already ships for the refusals it raises (the upload reader and the mapping file); this phase moves the rest. One `error:` line. `--json` prints `Envelope[RefusalPayload]` on every error path. `service status --json` prints it with `service_not_running`. `recommend approve` with an unknown id uses `unknown_recommendation`. One rule for a second verdict, `already_decided`, consistent with #49's undo. The boundary lint lands, since routes and commands are now both migrated | On every script command, `CRASH` is 8 to 0, `SILENT` is 5 to 0, and `INCONSISTENT` is 65 to 0 on the `cmd.*` ids, and with them the 63 `http.*` twins left by Phase 3b go to 0, so a command and its route agree. `test_boundary.py` is green. `recommend reject` after `approve` is refused. Measured: `CRASH` 4 to 0 and `SILENT` 1 to 0 on `cmd.*`, `INCONSISTENT` 65 to 0 on `cmd.*` and 63 to 0 on `http.*`, the baseline 200 to 66, `test_boundary.py` green and a second different verdict refused (see the Phase 4 result) | #66, #68 item 3 (command half), #68 item 4, #71 |
| 5a. Retract engine | `engine.upload_events`, the dated view, the revision key, `UploadRow.state`, the capabilities count, and the track-record test that pins the dated rule. Contract: next minor, shared with Phase 2 if they ship close together | A retract run twice, and a retract then a re-upload, leave one ledger state. Time travel and the answer cache agree after each. The track record for days before the retract day is unchanged. Measured: each criterion met by a test in `tests/test_retract.py` (see the Phase 5a result) | none yet |
| 5b. Retract interfaces | The `retract_upload` job and route, `ingest retract`, the terminal interface and desktop Retract action, and the brief mark "from a retracted upload". Contract: same minor as 5a | Route, command and both clients retract and report `already_retracted` on a repeat. `silent` for a duplicate upload is 0 | #65 (remove it) |
| 6a. Ledger states | `open_ledger` and the five ledger codes that need no version number (`ledger_missing`, `ledger_corrupt`, `ledger_locked`, `ledger_read_only`, `ledger_full`), the atomic archive write, `load_settings`, `config_invalid` | For each ledger state in the table and for each bad `ADPERF_*` value, `CRASH` is 33 to 0 and the refusal carries its step. Two in-process writers give `ledger_locked`, never a DuckDB error | none open. Opens no issue today. Measured: `CRASH` 29 to 0 and `SILENT` 16 to 2 on the `ledger.*` and `config.*` probes, each state and each bad value refused with its step, two in-process writers `ledger_locked` (see the Phase 6a result) |
| 6b. Schema migration | `engine.meta.schema_version`, the migration with a backup, `ledger_too_old` and `ledger_too_new`, the two codes that need a version number. It ships alone | A ledger at each older version migrates once. A crash at every step leaves a ledger that the next run finishes. The backup is intact | none |
| 7. Clients | The terminal interface and the desktop app draw `field` and `next_steps` for every code. Contract tests in both | `wording` on the app fixtures has no sweep count, so the contract tests in both clients are the gate | none |
| 8. Lock | Delete the baseline list, so every class must be 0. Remove `blocked` and the old route codes at the next contract major, if one is due | The sweep test has no baseline and passes | none |

Phase 3b takes "client limits from the schema" from the old Phase 7, so the limits move with the types that carry them.

Phase 1 is the only phase that must precede the others. After it, Phases 2 and 3a are independent. Phase 3b needs 3a. Phase 5a needs Phase 2's `accepted` field only for its "restore on re-upload" case, and 5b needs 5a. Phase 6b needs 6a.

### Issue #68 items not covered

Items 5 to 8 of #68 (number formatting, final-number wording, duplicate capability reasons, a flipped decision with no notice) are not input handling and are not in these phases. Item 8 is the same defect as #71, and Phase 4 closes #71.

## 7. Contract impact

Versions are relative to PR #49, which ships 1.10.0.

| Release | Change | Kind |
|---|---|---|
| Next minor after #49 (Phase 1) | `RefusalPayload` (extends `Say` with `field`, `next_steps`, and `kind`), the closed list of refusal kinds, input types and their limits in the schema | Minor. A 1.9 reader parses the body as `Say` |
| Next minor (Phase 2) | `UploadPreview.level`, `Issue.overridable`, `UploadCommit.accepted`, the new issue codes | Minor. `blocked` stays and is derived |
| Next minor (Phases 5a and 5b, merged with Phase 2's if close) | `JobKind` gains `retract_upload`, `UploadRow.state`, `UploadRetracted` payload | Minor. An old reader meets them only on new routes. `UploadRow.state` is a new field on an existing type, which the version rule allows |

`Issue.code` already travels as a string, so the new issue codes need no enum change. The route-code replacement in Phases 3a and 3b changes `Say.code` values in 4xx bodies. That is a string change and the contract does not enumerate them today, so it is minor, but app code that matches the old strings would break. That is why Phase 3b migrates the TS and Rust fixtures in the same PR.

## 8. Not decided

- **Campaign ids with other characters.** `RouteId` copies the Rust `Segment` set. Real platform ids may hold spaces or non-ASCII text. The route would need percent-decoding and the Rust client would need to encode. Real exports decide this, and so far only synthetic and a few real files exist.
- **Whether a blocked write after `--accept` should ask a second time on a tty.** The design says the script command needs the flag and nothing more.
- **Recommendations built on a retracted upload.** Leave them and mark them, or withdraw them. This is a product choice.
- **One undo model for #49.** The design asks #49 to append a `pending` event for an undo instead of deleting the decision row. If #49 ships with the delete, the ledger has two undo models until a follow-up converts it. Settle this on #49 before Phase 4.
- **`typify` and `pattern`.** Settled in Phase 3a: `typify` emits a checked newtype (see "Phase 3a result" in section 2), so the fallback is not needed.
- **A `ledger rebuild` command** that replays `data/raw/upload_csv/*/originals`. It would make `ledger_corrupt` recoverable in one step. It is not scheduled here.

Decided, and no longer open: the future-date rule is the local date plus one day. A retraction is a dated event that applies from its day. cp1252 is a fallback after the decode check, settled before Phase 1.

## Principles applied

Boundary discipline put every parse at the edge, gave each rule one owner (schema limits generated, context rules checked where the clock and ledger live), and made the `Backend` protocol take parsed types. Type-system discipline gave the `NewType`s, one `Platform` variant type and the schema as the source of limits. Model-the-domain gave the `RULES` table, the `PreviewLevel`, the dated upload state machine and the one rule for a second verdict in place of branches. Make-operations-idempotent keyed the retract event by `(upload_id, state)` and made the migration backup and the archive write safe to repeat after a crash. Encode-lessons-in-structure gave the dispatcher that hides raw strings, the lint and the baseline list in place of a note to the next author. Sequence-verifiable-units split the three phases that were too large (3, 5 and 6) so each ends in a check, and set each gate in baseline case ids. Outcome-oriented execution allows the old route codes and `blocked` to break in Phases 3 and 8 and does not keep shims for them.
