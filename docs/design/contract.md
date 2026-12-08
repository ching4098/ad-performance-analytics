# The JSON contract

`src/adperf/contract/` holds the one typed JSON contract that other programs use to read adperf's answers. It is described in `docs/design/interface.md` (section "The contract"). This page covers the package, the version rule and how to regenerate the schema.

## Package

- `types.py` holds every wire type as a frozen pydantic model: `Say`, `Range`, the number states `Estimated`, `Settled` and `Unavailable`, the claims, one payload per command, and the `Envelope` that wraps each payload.
- `schema.py` builds the JSON Schema from those types and writes it to `docs/contract/v1.schema.json`.
- The package imports nothing from `adperf.engine`, `adperf.commands` or `adperf.warehouse`. The engine builds contract objects; the contract never reaches back.

## No nulls

No field is optional. Absence is a variant (`Estimated`, `Settled`, `Unavailable`; `ForecastClaim`, `RankedClaim`) or an empty list. Every model forbids extra keys, is strict about types, and rejects NaN and infinity. `tests/test_contract.py` walks the generated schema and fails on any null type, so a future `| None` fails CI.

## Version rule

`CONTRACT_VERSION` is a semver string and appears in every envelope as `contract`.

- Minor: add a field to an existing type, or add a type or a variant. A reader built against an older minor must keep working.
- Major: remove, rename or retype a field, or add a required field or variant that a reader must understand. The new schema is `v2.schema.json`, kept beside `v1`.

Writers are strict and readers are tolerant. The service and the engine build and validate every type with `extra="forbid"`, so a writer that emits a field the contract does not define fails its tests. Anything that reads an envelope off the wire (`backend.Remote`, `service.client.probe`, and any other Python client) parses with `extra="ignore"` on the validate call, which pydantic (2.12 and later) applies to every nested model, list, plain union and the tagged `FinishedJob.result` union. The models themselves stay strict, so a call without it rejects an unknown field, and it keeps strict types and the JSON leniency for dates. The schema's top-level `description` states the same rule for readers in other languages. A new variant that an old reader cannot parse is still a major change. A reader tells a `FinishedJob` from a plain `Job` by the presence of `result`, so a result it cannot parse fails the read instead of passing as a plain `Job`.

## Regenerate the schema

After any change to `types.py`, run this from the repository root and commit the result:

```
python -m adperf.contract.schema
```

`tests/test_contract.py` regenerates the schema in memory and compares it with the committed file, so a type change without a regenerated schema fails the tests.

## One row per analysis, every reason inside

`Unavailable` holds `reasons`, a non-empty list of `Reason{code, say, next_steps}` (the type enforces `min_length=1`). A capability row or a run group with several unmet requirements is still one row or group; its reasons are listed inside. Clients never regroup by analysis. `ChangesPayload.unmet` is a plain `list[Reason]`, since the changes view is one analysis. The script command's text prints the head line once and each reason under it. Next steps carry runnable script command lines, for example `adperf ingest upload FILE --known-at 2026-03-02`.

## Who writes sentences

`engine/_say.py` writes every sentence and its code (`headline.*`, `step.*`, `flag.*`, `unmet.*`, `rec.*`, `brief.*`, `change.*`, `record.*`). `engine/_views.py` turns engine results into payloads. `contract/render.py` draws a payload as text and adds only layout around payload fields: column padding, indentation, the `... N more` markers and the counts line of `run`. A sentence a reader cannot rebuild from payload fields travels as a `Say` (`BriefPayload.notes`, `ChangesPayload.summary`).

## Versions

- 1.10.0 closes the service gaps of issue #42 that the desktop app found. Every change adds a field, so the bump is minor. The gaps share one version because they land together. `UploadRow` gains `breakdown`, the list of dimensions (empty for a totals export, as in `UploadPreview`). The `uploads` route takes `?as_of=` and then lists only uploads known by that day, with the envelope `as_of` set to that day, so time travel sees no later upload. `InRange` gains `lo` and `hi`, the 95% Wilson interval of `corrected` over the row's `n`. The engine computes it once, and the honesty label is judged from that same interval, so a client draws what the label says and keeps no copy of the formula. A row with `n` of 0 has the whole interval, 0 to 1, and is too few to judge.
- 1.9.0 adds the uploads list, so the bump is minor. `UploadsPayload{uploads}` (`command` `uploads`) holds one `UploadRow{upload_id, file, platform, known_at, rows}` per upload the ledger stores, in `known_at` then `upload_id` order. Every field is a column of the ledger's uploads table (`file` is its `source_file`, the name `UploadPreview.file` already gives it). The envelope joins `AnyEnvelope`; an old reader meets it only on the new `uploads` route. An empty ledger answers `Empty`, as on every answer route.
- 1.8.0 adds the first-run state and platform detection, so the bump is minor. `Empty{state: "empty", reason}` is a new read state: every answer route (`run`, `home`, `recommendations`, `changes`, `track-record`, `readiness`, `campaign`, `segments`) answers an empty ledger with status 200 and `Empty`, whose `Reason` has the new code `no_uploads`, the engine's sentence and the step "Choose an export". `UploadPreview` gains `platform_detected` (the service chose a specific platform because the request said `auto`; it is false when detection found nothing specific or when the detected mapping could not read the file and the upload fell back to `generic`) and `platform_choices` (`PlatformChoice{key, name}`, the platforms a client may offer). A reader built against 1.7 ignores both new `UploadPreview` fields. It does not handle `Empty`: `Empty` arrives with status 200 on a route whose 1.7 payload is something else, so a reader that validates every 200 body as that payload fails on an empty ledger. A 1.8 reader checks `data.state == "empty"` before it validates the payload; the served client of `adperf run` then raises the same error as the in-process path and prints the reason's sentence.
- 1.7.0 adds the three app screens, all new types so the bump is minor: `HomePayload` (`home`), `CampaignPayload` (`campaign`) and `SegmentsPayload` (`segments`), with `Figure`, `CampaignRow`, `DayForecast`, `DaysGroup`, `SegmentCut` and the `Lead` variants `Clear{rec}` and `Unclear{why, say}`. No existing type gains a field. The three envelopes join the unions `StaleAnswer.answer`, `FinishedJob.result` and `AnyEnvelope`; an old reader meets them only on a route it did not call before. Every number is an `Estimated` or `RankedClaim` the `run` answer also holds, with the same `estimate_id`. A campaign with no cost claim has one `Figure`, not a null. See `docs/design/service.md`.
- 1.6.0 adds `FinishedJob`, a `Job` that also holds `result`: the contract envelope its work produced (`decision` for a decide job, `upload.commit` for a commit, the answer envelope for a recompute, with `newly_logged` as that first computation counted it). The `jobs/{id}` route returns it once a job is done; an unfinished or failed job is still a plain `Job`, so no field is nullable. Events and the job list carry plain `Job`s. A client that waited on a job prints `result` and never rebuilds an envelope from what the user typed. Nothing old changes, so the bump is minor.
- 1.5.0 adds `Failed{job, say}`, a third non-fresh read state: a recompute for this question failed on this ledger, so the service says so (status 500) and does not queue it again until the ledger changes. Nothing old changes, so the bump is minor.
- 1.4.0 adds the service payloads, all new, so the bump is minor: `HelloPayload` (`hello`), `Job` and `JobsPayload` (`job`, `jobs`), `EventsPayload` with `JobChanged` and `LedgerChanged` (`events`), and the two non-fresh read states `Computing` and `StaleAnswer`. A `Rec` is the `decision` payload and a `Say` is the error and `shutdown` payload. `StaleAnswer.answer` holds the last answer of one of the five answer envelopes. A read that is not fresh is its own typed payload, never a nullable field. See `docs/design/service.md`.
- 1.3.0 adds `UploadPreview` (`command` `upload.preview`) and `UploadCommitted` (`upload.commit`). Nothing old changes, so the bump is minor. The preview is built from `engine.prepare_upload`, which maps and checks an export without a connection or a write. `engine.commit_upload` then writes exactly that object, so the upload id a user saw is the id that is stored. A blocked upload is a preview with `blocked: true` and cannot be committed. `adperf ingest upload` prints the preview, asks once (`--yes` skips the question), and with no tty and no `--yes` exits 2 without writing. With `--json` and no `--yes` it prints the preview only; with `--json --yes` it writes and prints the `UploadCommitted` envelope only.
- 1.2.0 replaces `Unavailable.reason`/`say`/`next_steps` with `reasons: list[Reason]`, makes `UnavailableGroup` carry the same `reasons`, turns `ChangesPayload.unmet` into `list[Reason]`, and adds `Subject.account_key`. By the rule above these are major changes (a retyped field and a new required one). The major stays 1 because no release has emitted 1.1.0: the contract has not left the branch that built it, so no reader exists to break. The first release fixes the shape, and any change after it follows the rule as written.
- 1.1.0 adds the `final` flag, the full set of reason codes, `AvailableGroup.what` (forecasts or answers) and `BriefPayload.notes`.
- 1.0.0 was the first merged shape and was never emitted by the engine.
