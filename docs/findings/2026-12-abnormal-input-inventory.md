# Abnormal input inventory

Generated 2026-12-08 by `scripts/abnormal_sweep.py` in 150 s. Re-run it to refresh this file; nothing here is hand-edited.

Command: `.venv\Scripts\python.exe scripts/abnormal_sweep.py --workers 10`

## Method

Every case runs against real code paths: a real `adperf-engine serve` on a temporary `ADPERF_DATA_DIR` for routes, `python -m adperf.commands` for commands, and `engine.prepare_upload` in process for the upload reader. Ledgers are seeded with synthetic adversarial data and discarded afterwards. The main checkout's `data/` is never opened.

| Class | Meaning |
|---|---|
| OK_REFUSED | typed 4xx, or non-zero exit with a one-line message, or a ValueError from the reader |
| OK_HANDLED | accepted and the answer is correct |
| CRASH | 500, dropped connection, traceback, or an exception that is not a refusal |
| SILENT | accepted but wrong or lossy, or a job that failed after a 202, or a valid input refused |
| INCONSISTENT | service, commands and the Rust client (`route.rs`) disagree on the same input |
| HANG | no answer within the case deadline |

Rust client limits are mirrored in `abnormal_http.py` (`client_day`, `client_segment`, `client_id`, `client_note`, `client_u32`) from `app/crates/adperf-client/src/route.rs`; the client is not executed.
Hypothesis is not installed in the venv, so upload-reader fuzzing uses seeded random generation (200 cases, seed 7).
A real 1 GB body is simulated: the declared-length cases send only headers, and the large valid-row cases stream a generated body (service: 40 MB; reader: 48 MB, in memory only).

## Counts per class

| Class | Cases |
|---|---|
| OK_REFUSED | 558 |
| OK_HANDLED | 309 |
| CRASH | 236 |
| SILENT | 105 |
| INCONSISTENT | 177 |
| HANG | 0 |
| total | 1385 |

## Counts per entry point

| Entry point | OK_REFUSED | OK_HANDLED | CRASH | SILENT | INCONSISTENT | HANG | total |
|---|---|---|---|---|---|---|---|
| GET /campaigns/{id} | 21 | 1 | 0 | 2 | 20 | 0 | 44 |
| GET /changes | 23 | 6 | 0 | 5 | 7 | 0 | 41 |
| GET /events | 13 | 10 | 0 | 4 | 0 | 0 | 27 |
| GET /hello | 0 | 2 | 0 | 0 | 0 | 0 | 2 |
| GET /home | 29 | 10 | 0 | 0 | 17 | 0 | 56 |
| GET /jobs | 0 | 2 | 0 | 0 | 0 | 0 | 2 |
| GET /jobs/{id} | 3 | 0 | 0 | 0 | 17 | 0 | 20 |
| GET /readiness | 12 | 5 | 0 | 1 | 2 | 0 | 20 |
| GET /recommendations | 19 | 7 | 0 | 2 | 10 | 0 | 38 |
| GET /run | 20 | 12 | 0 | 5 | 3 | 0 | 40 |
| GET /segments/{id} | 18 | 1 | 0 | 2 | 20 | 0 | 41 |
| GET /track-record | 12 | 5 | 0 | 1 | 2 | 0 | 20 |
| GET /uploads | 0 | 2 | 0 | 0 | 0 | 0 | 2 |
| GET /why/{id} | 3 | 1 | 0 | 0 | 17 | 0 | 21 |
| POST /decision | 42 | 14 | 0 | 0 | 17 | 0 | 73 |
| POST /shutdown | 2 | 1 | 0 | 0 | 0 | 0 | 3 |
| POST /uploads/commit | 8 | 2 | 0 | 0 | 0 | 0 | 10 |
| POST /uploads/preview | 72 | 57 | 9 | 30 | 3 | 0 | 171 |
| command (root) | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| command analyze ctr | 0 | 0 | 3 | 0 | 0 | 0 | 3 |
| command analyze uplift | 2 | 0 | 2 | 0 | 0 | 0 | 4 |
| command brief | 14 | 7 | 1 | 0 | 10 | 0 | 32 |
| command build | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| command capabilities | 8 | 5 | 0 | 0 | 2 | 0 | 15 |
| command changes | 15 | 6 | 2 | 0 | 6 | 0 | 29 |
| command explain | 5 | 1 | 0 | 0 | 4 | 0 | 10 |
| command fetch | 6 | 0 | 0 | 0 | 0 | 0 | 6 |
| command ingest upload | 29 | 18 | 9 | 14 | 3 | 0 | 73 |
| command load | 3 | 0 | 0 | 0 | 0 | 0 | 3 |
| command query | 5 | 3 | 0 | 0 | 0 | 0 | 8 |
| command recommend approve | 1 | 6 | 0 | 1 | 12 | 0 | 20 |
| command recommend reject | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| command run | 17 | 11 | 0 | 4 | 3 | 0 | 35 |
| command secret delete | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| command secret set | 7 | 0 | 0 | 0 | 0 | 0 | 7 |
| command secret status | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| command serve | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| command service bogus | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| command service status | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| command service stop | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| command sources list | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| command track-record | 8 | 5 | 0 | 0 | 2 | 0 | 15 |
| command version | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| env ADPERF_* | 0 | 12 | 19 | 11 | 0 | 0 | 42 |
| ledger file | 10 | 3 | 10 | 5 | 0 | 0 | 28 |
| service state file (brief) | 2 | 26 | 0 | 0 | 0 | 0 | 28 |
| service state file (status) | 26 | 0 | 2 | 0 | 0 | 0 | 28 |
| service state file (stop) | 2 | 24 | 2 | 0 | 0 | 0 | 28 |
| transport | 48 | 5 | 0 | 2 | 0 | 0 | 55 |
| upload reader | 46 | 33 | 177 | 16 | 0 | 0 | 272 |

## Counts per surface

| Surface | OK_REFUSED | OK_HANDLED | CRASH | SILENT | INCONSISTENT | HANG | total |
|---|---|---|---|---|---|---|---|
| command | 160 | 131 | 49 | 31 | 42 | 0 | 413 |
| reader | 46 | 33 | 177 | 16 | 0 | 0 | 272 |
| service | 352 | 145 | 10 | 58 | 135 | 0 | 700 |

## Coverage derived from the code

Routes come from `ROUTES` in `routes.py`; commands come from the typer app. A zero means no case reaches it.

| Entry point | Cases |
|---|---|
| `GET /campaigns/{id}` | 44 |
| `GET /changes` | 41 |
| `GET /events` | 27 |
| `GET /hello` | 2 |
| `GET /home` | 56 |
| `GET /jobs` | 2 |
| `GET /jobs/{id}` | 20 |
| `GET /readiness` | 20 |
| `GET /recommendations` | 38 |
| `GET /run` | 40 |
| `GET /segments/{id}` | 41 |
| `GET /track-record` | 20 |
| `GET /uploads` | 2 |
| `GET /why/{id}` | 21 |
| `POST /decision` | 73 |
| `POST /shutdown` | 3 |
| `POST /uploads/commit` | 10 |
| `POST /uploads/preview` | 171 |
| `analyze ctr` | 6 |
| `analyze uplift` | 8 |
| `brief` | 144 |
| `build` | 2 |
| `capabilities` | 15 |
| `changes` | 29 |
| `explain` | 10 |
| `fetch` | 12 |
| `ingest upload` | 73 |
| `init` | 42 |
| `load` | 6 |
| `query` | 16 |
| `recommend approve` | 20 |
| `recommend reject` | 1 |
| `run` | 35 |
| `secret delete` | 4 |
| `secret set` | 9 |
| `secret status` | 2 |
| `serve` | 29 |
| `service status` | 86 |
| `service stop` | 86 |
| `sources list` | 1 |
| `track-record` | 15 |
| `version` | 1 |

Uncovered: none.

## Problem cases (518)

Where the input should have been refused, and whether one shared validator covers it.

| Case | Outcome | What happened | Refuse at | Shared validator |
|---|---|---|---|---|
| `http.preview.path.ledger_file` | CRASH | service.error: The service could not answer that. | src/adperf/service/routes.py:398 | No. The route reads any path the caller names; it needs a path policy of its own. |
| `http.size.streamed_40mb_valid_rows` | CRASH | connection dropped without any reply | src/adperf/service/server.py:149 | No. A transport-level limit in the HTTP handler. |
| `config.dotenv.binary` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.dotenv.invalid_utf8` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 16: | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.data_dir_invalid_chars` | CRASH | OSError: [WinError 123] The filename, directory name, or volume label syntax is | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.data_dir_is_file` | CRASH | FileExistsError: [WinError 183] Cannot create a file when that file already | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.data_dir_reserved_name` | CRASH | NotADirectoryError: [WinError 267] The directory name is invalid: 'CON' | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.data_dir_space` | CRASH | FileNotFoundError: [WinError 3] The system cannot find the path specified: ' ' | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.idle_nan` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.idle_negative` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.idle_word` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:71 | Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message. |
| `config.init.origins_empty_string` | CRASH | SettingsError: error parsing value for field "service_origins" from source | src/adperf/config.py:23 | Yes. An Origin type on Settings; the env source also needs error mapping. |
| `config.init.origins_not_json` | CRASH | SettingsError: error parsing value for field "service_origins" from source | src/adperf/config.py:23 | Yes. An Origin type on Settings; the env source also needs error mapping. |
| `config.init.origins_numbers` | CRASH | ValidationError: 2 validation errors for Settings | src/adperf/config.py:23 | Yes. An Origin type on Settings; the env source also needs error mapping. |
| `config.init.rate_burst_zero` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.rate_limit_negative` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.rate_limit_word` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.rate_limit_zero` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.retries_negative` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.retries_word` | CRASH | ValidationError: 1 validation error for Settings | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.warehouse_path_is_dir` | CRASH | IOException: IO Error: Cannot open file | src/adperf/config.py:20 | Yes. A writable-path check when Settings is derived. |
| `file.command.cr_only_lines` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.command.header_only` | CRASH | KeyError: 'date' | src/adperf/mapping.py:286 | Yes. One MappingError boundary in map_export. |
| `file.command.random_binary` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.cr_only_lines` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.header_only` | CRASH | KeyError: 'date' at mapping.py:286 | src/adperf/mapping.py:286 | Yes. One MappingError boundary in map_export. |
| `file.reader.mixed_line_endings` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.name_1mb` | CRASH | Error: field larger than field limit (131072) at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.png_header` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.random_binary` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.reader.zip_workbook` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.cr_only_lines` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.header_only` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:286 | Yes. One MappingError boundary in map_export. |
| `file.service.mixed_line_endings` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.name_1mb` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.png_header` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.random_binary` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.service.zip_workbook` | CRASH | service.error: The service could not answer that. | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_0` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_1` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_10` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_100` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_101` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_102` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_103` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_104` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_105` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_106` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_107` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_108` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_109` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_11` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_111` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_112` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_113` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_114` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_115` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_116` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_117` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_119` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_12` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_120` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_121` | CRASH | KeyError: 'date' at mapping.py:286 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_122` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_123` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_124` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_127` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_128` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_129` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_13` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_130` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_131` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_132` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_134` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_135` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_136` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_137` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_138` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_139` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_14` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_140` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_141` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_142` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_143` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_144` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_145` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_146` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_147` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_148` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_149` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_150` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_152` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_153` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_154` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_155` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_156` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_157` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_158` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_16` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_160` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_161` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_162` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_164` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_165` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_167` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_168` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_169` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_17` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_170` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_172` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_173` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_174` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_175` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_176` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_177` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_178` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_179` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_18` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_180` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_181` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_182` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_183` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_184` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_185` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_186` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_187` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_19` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_190` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_191` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_192` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_193` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_194` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_195` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_196` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_197` | CRASH | KeyError: 'date' at mapping.py:286 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_198` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_199` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_20` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_21` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_22` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_23` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_24` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_25` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_26` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_27` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_28` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_29` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_3` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_30` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_31` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_32` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_33` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_34` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_35` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_36` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_37` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_38` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_39` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_4` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_40` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_41` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_43` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_45` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_47` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_49` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_5` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_50` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_51` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_52` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_53` | CRASH | KeyError: 'date' at mapping.py:286 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_54` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_55` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_56` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_57` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_58` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_59` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_6` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_60` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_61` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_62` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_63` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_64` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_66` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_68` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_69` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_7` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_70` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_71` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_73` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_74` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_75` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_76` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_77` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_79` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_8` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_81` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_83` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_85` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_86` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_87` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_88` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_9` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_90` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_91` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_92` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_93` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_94` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `file.random.random_7_97` | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 | src/adperf/mapping.py:158 | Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there. |
| `ledger.command.directory_at_path` | CRASH | IOException: IO Error: Cannot open file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.old_schema` | CRASH | BinderException: Binder Error: Referenced column "rows" not found in FROM | src/adperf/engine/_ledger.py:204 | Yes. A schema version check in ensure_schema, used by every opener. |
| `ledger.command.random_bytes` | CRASH | IOException: IO Error: The file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.read_only` | CRASH | IOException: IO Error: Cannot open file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.renamed_column` | CRASH | BinderException: Binder Error: Referenced column "verdict" not found in FROM | src/adperf/engine/_ledger.py:204 | Yes. A schema version check in ensure_schema, used by every opener. |
| `ledger.command.sqlite_file` | CRASH | Error: Failed to prepare query "SELECT name FROM sqlite_master WHERE | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.truncated_half` | CRASH | IOException: IO Error: Could not read file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.truncated_to_header` | CRASH | IOException: IO Error: Could not read file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.command.zero_bytes` | CRASH | IOException: IO Error: The file | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.serve.renamed_column` | CRASH | service.error: The service could not answer that. | src/adperf/engine/_ledger.py:204 | Yes. A schema version check in ensure_schema, used by every opener. |
| `cmd.brief.as_of.year_one` | CRASH | OverflowError: date value out of range | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.as_of.year_one` | CRASH | OverflowError: date value out of range | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.upload.mapping.empty_yaml` | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.upload.mapping.missing` | CRASH | FileNotFoundError: [Errno 2] No such file or directory: | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.upload.mapping.python_object_tag` | CRASH | ConstructorError: could not determine a constructor for the tag | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.upload.mapping.tabs_in_yaml` | CRASH | ScannerError: while scanning for the next token | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.upload.mapping.yaml_list` | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.upload.mapping.yaml_scalar` | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a | src/adperf/mapping.py:107 | Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there. |
| `cmd.changes.since.year_one` | CRASH | OverflowError: date value out of range | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `state.status.garbage` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: | src/adperf/service/state.py:136 | Yes. read_info is the one reader; catch ValueError and bound pid and port in ServiceInfo. |
| `state.status.invalid_utf8` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 9: invalid | src/adperf/service/state.py:136 | Yes. read_info is the one reader; catch ValueError and bound pid and port in ServiceInfo. |
| `state.stop.garbage` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: | src/adperf/service/state.py:136 | Yes. read_info is the one reader; catch ValueError and bound pid and port in ServiceInfo. |
| `state.stop.invalid_utf8` | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 9: invalid | src/adperf/service/state.py:136 | Yes. read_info is the one reader; catch ValueError and bound pid and port in ServiceInfo. |
| `cmd.other.analyze_ctr_negative_limit` | CRASH | ParserException: Parser Error: syntax error at or near "-" | src/adperf/commands.py:465 | Yes. Typed options plus a warehouse-error boundary in _friendly_errors. |
| `cmd.other.analyze_ctr_unknown_dataset` | CRASH | CatalogException: Catalog Error: Table with name fct_ctr_events does not exist! | src/adperf/commands.py:465 | Yes. Typed options plus a warehouse-error boundary in _friendly_errors. |
| `cmd.other.analyze_ctr_zero_limit` | CRASH | CatalogException: Catalog Error: Table with name fct_ctr_events does not exist! | src/adperf/commands.py:465 | Yes. Typed options plus a warehouse-error boundary in _friendly_errors. |
| `cmd.other.analyze_uplift_negative_limit` | CRASH | CatalogException: Catalog Error: Table with name fct_uplift does not exist! | src/adperf/commands.py:488 | Yes. Typed options plus a warehouse-error boundary in _friendly_errors. |
| `cmd.other.analyze_uplift_sql_outcome` | CRASH | CatalogException: Catalog Error: Table with name fct_uplift does not exist! | src/adperf/commands.py:488 | Yes. Typed options plus a warehouse-error boundary in _friendly_errors. |
| `http.preview.json.known_at_future` | SILENT | accepted, should have been refused: upload.preview: 120 rows from 2026-11-18 to 2026-12-07 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `config.init.backoff_max_below_base` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd405\data | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.backoff_negative` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd404\data | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.cache_ttl_negative` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd406\data | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.contact_crlf` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd424\data | src/adperf/config.py:24 | Yes. A header-safe string type on Settings. |
| `config.init.http_timeout_nan` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd403\data | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.http_timeout_negative` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd402\data | src/adperf/config.py:28 | Yes. Field constraints (finite, ge/gt) on Settings. |
| `config.init.ledger_path_is_dir` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd420\data | src/adperf/config.py:20 | Yes. A writable-path check when Settings is derived. |
| `config.init.ledger_under_file` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd421\data | src/adperf/config.py:20 | Yes. A writable-path check when Settings is derived. |
| `config.init.origins_wildcard` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd408\data | src/adperf/config.py:23 | Yes. An Origin type on Settings; the env source also needs error mapping. |
| `config.init.service_dir_is_file` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd423\data | src/adperf/config.py:20 | Yes. A writable-path check when Settings is derived. |
| `config.init.user_agent_crlf` | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd425\data | src/adperf/config.py:24 | Yes. A header-safe string type on Settings. |
| `file.command.ddmm_dates` | SILENT | accepted, should have been refused: upload e9e5a7cb  known 2026-12-08  breakdown: total | src/adperf/mapping.py:52 | Yes. An ambiguity issue in parse_dates when day-first and month-first both parse. |
| `file.command.latin1_with_utf8_bom` | SILENT | valid input refused: error: export has no recognisable date column; export with a daily breakdown | src/adperf/mapping.py:147 | Yes. _decode is the single decoder. |
| `file.reader.ancient_dates` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:197 | Yes. A day-window issue raised in _normalise. |
| `file.reader.cp932_japanese` | SILENT | campaign_name read as [], expected '広告' | src/adperf/mapping.py:138 | Yes. Detection and column mapping share the mapping tables. |
| `file.reader.currency_words` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:228 | Yes. The same ISO 4217 check as the currency option. |
| `file.reader.ddmm_dates` | SILENT | accepted, should have been refused: 12 rows, issues ['dropped_rows'] | src/adperf/mapping.py:52 | Yes. An ambiguity issue in parse_dates when day-first and month-first both parse. |
| `file.reader.duplicate_header_spend` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:176 | Yes. A duplicate-header issue in match_header. |
| `file.reader.formula_in_name` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:290 | Yes. Text-cell cleaning in map_export. |
| `file.reader.fractional_counts` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:217 | Yes. A count-shape issue in _normalise. |
| `file.reader.future_dates` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:197 | Yes. A day-window issue raised in _normalise. |
| `file.reader.huge_conversions` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `file.reader.latin1_with_utf8_bom` | SILENT | valid input refused: export has no recognisable date column; export with a daily breakdown | src/adperf/mapping.py:147 | Yes. _decode is the single decoder. |
| `file.reader.meta_headers_as_google` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:192 | Yes. Require a minimum number of matched columns for an explicit platform. |
| `file.reader.name_starts_total` | SILENT | valid input refused: file490-name_starts_total.csv: no dated rows after mapping | src/adperf/mapping.py:280 | Yes. Restrict total-row detection to the date column or to rows without a date. |
| `file.reader.nul_in_name` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:290 | Yes. Text-cell cleaning in map_export. |
| `file.reader.spend_1e308` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `file.reader.spend_european` | SILENT | spend read as 12.345, expected 12345.0 | src/adperf/mapping.py:212 | Yes. Decimal-comma detection in parse_number. |
| `file.reader.spend_inf` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `file.service.ancient_dates` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:197 | Yes. A day-window issue raised in _normalise. |
| `file.service.currency_words` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:228 | Yes. The same ISO 4217 check as the currency option. |
| `file.service.ddmm_dates` | SILENT | accepted, should have been refused: 12 rows, issues ['dropped_rows'] | src/adperf/mapping.py:52 | Yes. An ambiguity issue in parse_dates when day-first and month-first both parse. |
| `file.service.duplicate_header_spend` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:176 | Yes. A duplicate-header issue in match_header. |
| `file.service.formula_in_name` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:290 | Yes. Text-cell cleaning in map_export. |
| `file.service.fractional_counts` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:217 | Yes. A count-shape issue in _normalise. |
| `file.service.future_dates` | SILENT | accepted 10 rows with no warning | src/adperf/engine/_ingest.py:197 | Yes. A day-window issue raised in _normalise. |
| `file.service.huge_conversions` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `file.service.latin1_with_utf8_bom` | SILENT | valid input refused: service.unreadable_upload: export has no recognisable date column; export with a daily breakdown | src/adperf/mapping.py:147 | Yes. _decode is the single decoder. |
| `file.service.meta_headers_as_google` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:192 | Yes. Require a minimum number of matched columns for an explicit platform. |
| `file.service.name_starts_total` | SILENT | valid input refused: service.unreadable_upload: case.csv: no dated rows after mapping | src/adperf/mapping.py:280 | Yes. Restrict total-row detection to the date column or to rows without a date. |
| `file.service.nul_in_name` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:290 | Yes. Text-cell cleaning in map_export. |
| `file.service.spend_1e308` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `file.service.spend_inf` | SILENT | accepted 10 rows with no warning | src/adperf/mapping.py:216 | Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound. |
| `ledger.command.wal_garbage` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab22d0490e","verdict | src/adperf/ledger.py:49 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.serve.old_schema` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"code":"no_uploads","say":{" | src/adperf/engine/_ledger.py:204 | Yes. A schema version check in ensure_schema, used by every opener. |
| `ledger.serve.other_database` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"code":"no_uploads","say":{" | src/adperf/engine/_ledger.py:204 | Yes. A schema version check in ensure_schema, used by every opener. |
| `ledger.serve.truncated_half` | SILENT | job j1 failed after 202: IO Error: Could not read all bytes from file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led114\data\ledger.duckdb": want… | src/adperf/service/app.py:43 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `ledger.serve.wal_garbage` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/app.py:43 | Yes. connect_ledger is the one opener; map duckdb.Error to LedgerError there. |
| `cmd.upload.currency.digits` | SILENT | accepted, should have been refused: upload 64cb8b6a  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.currency.long` | SILENT | accepted, should have been refused: upload 397c0b03  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.currency.rtl` | SILENT | accepted, should have been refused: upload 329a22cc  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.currency.sql` | SILENT | accepted, should have been refused: upload 45892106  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.currency.symbol` | SILENT | accepted, should have been refused: upload 71e1e074  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.currency.words` | SILENT | accepted, should have been refused: upload 4cde6558  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.dimension.empty_header` | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.dimension.equals_in_header` | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.dimension.missing_header` | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `cmd.upload.known_at.before_data` | SILENT | accepted, should have been refused: upload 831c43d0  known 1900-01-01  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `cmd.upload.known_at.future` | SILENT | accepted, should have been refused: upload 7e13a416  known 2099-01-01  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `cmd.upload.known_at.year_one` | SILENT | accepted, should have been refused: upload bce560ac  known 0001-01-01  breakdown: device | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `cmd.served.note_501_through_service` | SILENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.run.show.leading_space` | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged | src/adperf/commands.py:266 | Yes. Same WholeNumber parser as the service. |
| `cmd.run.show.negative` | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged | src/adperf/commands.py:266 | Yes. Same WholeNumber parser as the service. |
| `cmd.run.show.plus_sign` | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged | src/adperf/commands.py:266 | Yes. Same WholeNumber parser as the service. |
| `cmd.run.show.underscore` | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged | src/adperf/commands.py:266 | Yes. Same WholeNumber parser as the service. |
| `http.events.after.arabic_digit` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"ledger_changed","id" | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.events.after.leading_space` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"job_changed","id":6, | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.events.after.plus_sign` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"job_changed","id":6, | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.events.after.underscore` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"job_changed","id":51 | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.as_of.iso_week` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.brief.as_of.year_one` | SILENT | job j39 failed after 202: date value out of range | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.campaign.as_of.far_future` | SILENT | job j61 failed after 202: no campaign 'c1' as of 9999-12-31 | src/adperf/service/routes.py:187 | Partly. A Day validator cannot know the data window; the existence check must run before the job is submitted in _answe… |
| `http.campaign.as_of.future` | SILENT | job j60 failed after 202: no campaign 'c1' as of 2099-01-01 | src/adperf/service/routes.py:187 | Partly. A Day validator cannot know the data window; the existence check must run before the job is submitted in _answe… |
| `http.capabilities.as_of.iso_week` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.as_of.iso_week` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.as_of.year_one` | SILENT | job j46 failed after 202: date value out of range | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.run.as_of.iso_week` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.segments.as_of.far_future` | SILENT | job j63 failed after 202: no campaign 'c1' as of 9999-12-31 | src/adperf/service/routes.py:187 | Partly. A Day validator cannot know the data window; the existence check must run before the job is submitted in _answe… |
| `http.segments.as_of.future` | SILENT | job j62 failed after 202: no campaign 'c1' as of 2099-01-01 | src/adperf/service/routes.py:187 | Partly. A Day validator cannot know the data window; the existence check must run before the job is submitted in _answe… |
| `http.track-record.as_of.iso_week` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.preview.currency.digits` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.long` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.nul` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.rtl` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.sql` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.symbol` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.currency.words` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.dimension.empty_header` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.dimension.equals_in_header` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.dimension.missing_header` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check th… |
| `http.preview.known_at.before_data` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.preview.known_at.far_future` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.preview.known_at.future` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.preview.known_at.iso_week` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.preview.known_at.year_one` | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.run.show.leading_space` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.run.show.negative` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.run.show.plus_sign` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.run.show.underscore` | SILENT | accepted, should have been refused: 202 then job done | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.changes.since.far_future` | SILENT | job j67 failed after 202: --since 9999-12-31 is after the day answered, 2026-12-08 | src/adperf/service/routes.py:251 | No. The rule relates since to as_of; it needs a check in the handler or in plan_changes. |
| `http.changes.since.year_one` | SILENT | job j64 failed after 202: date value out of range | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.since_after_as_of` | SILENT | job j66 failed after 202: --since 2099-01-01 is after the day answered, 2026-12-08 | src/adperf/service/routes.py:251 | No. The rule relates since to as_of; it needs a check in the handler or in plan_changes. |
| `http.transport.malformed.header_with_nul` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 | src/adperf/service/server.py:32 | No. The standard-library parser accepts these headers; a stricter parser or a front check is needed. |
| `http.transport.malformed.header_without_colon` | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 | src/adperf/service/server.py:32 | No. The standard-library parser accepts these headers; a stricter parser or a front check is needed. |
| `cmd.approve.id_65_chars` | INCONSISTENT | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-08 [same input, different answers (command:ac… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_8000_chars` | INCONSISTENT | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_emoji` | INCONSISTENT | error: no single recommendation 'r-😀' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_empty` | INCONSISTENT | error: no single recommendation '' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_rtl` | INCONSISTENT | error: no single recommendation '\u202er-1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_sql` | INCONSISTENT | error: no single recommendation "x' OR '1'='1" as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_traversal` | INCONSISTENT | error: no single recommendation '../../etc/passwd' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.id_underscore` | INCONSISTENT | error: no single recommendation 'r_1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.explain.id.emoji` | INCONSISTENT | error: no estimate matches '😀' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:276 | Yes. The same Segment validator as the route and route.rs. |
| `cmd.explain.id.rtl` | INCONSISTENT | error: no estimate matches '\u202eabc' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:276 | Yes. The same Segment validator as the route and route.rs. |
| `cmd.explain.id.space` | INCONSISTENT | error: no estimate matches 'a b' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:276 | Yes. The same Segment validator as the route and route.rs. |
| `cmd.explain.id.traversal` | INCONSISTENT | error: no estimate matches '../../etc/passwd' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:276 | Yes. The same Segment validator as the route and route.rs. |
| `http.decision.field.id_100000_chars` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_65_chars` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-08 [same input, diff… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_emoji` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r-😀' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:r… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_empty` | INCONSISTENT | service.no_such_recommendation: no single recommendation '' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refu… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_inner_space` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r 1' as of 2026-12-08 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_nul` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r-1\x00' as of 2026-12-08 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_rtl` | INCONSISTENT | service.no_such_recommendation: no single recommendation '\u202er-1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust cl… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_space` | INCONSISTENT | service.no_such_recommendation: no single recommendation ' ' as of 2026-12-08 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_sql` | INCONSISTENT | service.no_such_recommendation: no single recommendation "x' OR '1'='1" as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_traversal` | INCONSISTENT | service.no_such_recommendation: no single recommendation '../../etc/passwd' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, … | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.id_underscore` | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r_1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:r… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_400000` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_501` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_bel` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_cr` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_nul` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `http.decision.field.note_tab` | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). [same input, different ans… | src/adperf/service/routes.py:324 | Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits… |
| `cmd.brief.as_of.compact` | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.brief.as_of.unpadded` | INCONSISTENT | accepted, should have been refused: Brief for 2026-09-05 [same input, different answers (command:accepts, service:refuses)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.capabilities.as_of.compact` | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.capabilities.as_of.unpadded` | INCONSISTENT | accepted, should have been refused: no   Which segment is best in each campaign, by click rate      by total (campaigns) [same input, different answers (comman… | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.as_of.compact` | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.as_of.unpadded` | INCONSISTENT | accepted, should have been refused: no change to report [same input, different answers (command:accepts, service:refuses)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.run.as_of.compact` | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.run.as_of.unpadded` | INCONSISTENT | accepted, should have been refused: as of 2026-09-05   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged [same input, different answers (comm… | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.track-record.as_of.compact` | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.track-record.as_of.unpadded` | INCONSISTENT | accepted, should have been refused: no forecast has been scored yet [same input, different answers (command:accepts, service:refuses)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.upload.known_at.compact` | INCONSISTENT | Invalid value for '--known-at': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts)] | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `cmd.upload.known_at.unpadded` | INCONSISTENT | accepted, should have been refused: upload ccd33e62  known 2026-09-05  breakdown: device [same input, different answers (command:accepts, service:refuses)] | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `cmd.brief.limit.arabic_digit` | INCONSISTENT | Invalid value for '--limit': Input should be a valid integer, unable to [same input, different answers (command:refuses, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.huge` | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.leading_space` | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.negative` | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.negative_zero` | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.plus_sign` | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.u32_over` | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.brief.limit.underscore` | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/commands.py:294 | Yes. Same WholeNumber parser as the service. |
| `cmd.approve.note_501` | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] [same input,… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.note_8000` | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] [same input,… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.note_bel` | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] [same input,… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.approve.note_tab` | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] [same input,… | src/adperf/commands.py:334 | Yes. The same Note and RecommendationId types. |
| `cmd.upload.platform.empty` | INCONSISTENT | error: unknown platform ''; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:403 | Yes. One platform parser (empty means auto) shared by the route and the typer option. |
| `cmd.run.show.arabic_digit` | INCONSISTENT | Invalid value for '--show': Input should be a valid integer, unable to [same input, different answers (command:refuses, service:accepts)] | src/adperf/commands.py:266 | Yes. Same WholeNumber parser as the service. |
| `cmd.changes.since.compact` | INCONSISTENT | Invalid value for '--since': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:accepts, Rust client:refuses)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.since.feb30` | INCONSISTENT | Invalid value for '--since': Value error, '2026-02-30' does not match the [same input, different answers (command:refuses, service:refuses, Rust client:accepts… | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.since.future` | INCONSISTENT | error: --since 2099-01-01 is after the day answered, 2026-12-08 [same input, different answers (command:refuses, service:accepts, Rust client:accepts)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `cmd.changes.since.unpadded` | INCONSISTENT | accepted, should have been refused: no change to report [same input, different answers (command:accepts, service:refuses, Rust client:refuses)] | src/adperf/commands.py:240 | Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it. |
| `http.brief.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.brief.as_of.unpadded` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.campaign.as_of.compact` | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-15 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.campaign.as_of.feb30` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.campaign.as_of.iso_week` | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-07 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.capabilities.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.capabilities.as_of.unpadded` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.as_of.unpadded` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.home.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.home.as_of.feb30` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.home.as_of.iso_week` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.run.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.run.as_of.unpadded` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.segments.as_of.compact` | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-15 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.segments.as_of.feb30` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.segments.as_of.iso_week` | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-07 [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.track-record.as_of.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.track-record.as_of.unpadded` | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.preview.known_at.compact` | INCONSISTENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. [same input, different answers (command:refuses, se… | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.preview.known_at.unpadded` | INCONSISTENT | service.bad_date: known_at must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] | src/adperf/engine/_ingest.py:77 | Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the comm… |
| `http.brief.limit.arabic_digit` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.huge` | INCONSISTENT | 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.leading_space` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.negative` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.negative_zero` | INCONSISTENT | {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[],"held_back":2,"notes":[{"code":"brief.idle [same input, different answers (comman… | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.plus_sign` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.u32_over` | INCONSISTENT | 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.brief.limit.underscore` | INCONSISTENT | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab22d0490e","verdict [s… | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.arabic_digit` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.huge` | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.leading_space` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.plus_sign` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.u32_over` | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.underscore` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.limit.zero` | INCONSISTENT | service.bad_number: limit must be 1 or more and offset 0 or more [same input, different answers (service:refuses, Rust client:accepts)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.arabic_digit` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.huge` | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.leading_space` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.negative_zero` | INCONSISTENT | {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"campaigns":[],"total":0,"waiting":2,"unavailable":[{" [same input, different answers (servic… | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.plus_sign` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.u32_over` | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.home.offset.underscore` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.preview.platform.empty` | INCONSISTENT | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. [same input, different answers (command:refuses, service:accepts)] | src/adperf/service/routes.py:403 | Yes. One platform parser (empty means auto) shared by the route and the typer option. |
| `http.run.show.arabic_digit` | INCONSISTENT | accepted, should have been refused: {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"groups":[{"kind":"available", [s… | src/adperf/service/routes.py:83 | Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32. |
| `http.changes.since.compact` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.since.feb30` | INCONSISTENT | service.bad_date: since must be a day like 2026-03-02 [same input, different answers (command:refuses, service:refuses, Rust client:accepts)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.since.future` | INCONSISTENT | job j66 failed after 202: --since 2099-01-01 is after the day answered, 2026-12-08 [same input, different answers (command:refuses, service:accepts, Rust clien… | src/adperf/service/routes.py:251 | No. The rule relates since to as_of; it needs a check in the handler or in plan_changes. |
| `http.changes.since.iso_week` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.changes.since.unpadded` | INCONSISTENT | service.bad_date: since must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses, Rust client:refuses)] | src/adperf/service/routes.py:76 | Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day. |
| `http.campaigns.id.backslash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%5Cx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.dot` | INCONSISTENT | service.no_such_campaign: no campaign '.' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.dotdot` | INCONSISTENT | service.no_such_campaign: no campaign '..' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.double_slash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1//x' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.emoji` | INCONSISTENT | service.no_such_campaign: no campaign '%F0%9F%98%80' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.encoded_slash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%2Fx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.hash_char` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%23x' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.length_70000` | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>     </head>     <body>         <… | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.lone_percent` | INCONSISTENT | service.no_such_campaign: no campaign '%' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.newline` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%0A' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.nul` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%00' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.query_char` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%3Fx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.rtl` | INCONSISTENT | service.no_such_campaign: no campaign '%E2%80%AEc1' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.space` | INCONSISTENT | service.no_such_campaign: no campaign 'c%201' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.tab` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%09' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.trailing_slash` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.campaigns.id.traversal` | INCONSISTENT | service.no_such_campaign: no campaign '..%2F..%2Fhello' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.backslash` | INCONSISTENT | service.no_such_job: no job 'c1%5Cx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.dot` | INCONSISTENT | service.no_such_job: no job '.' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.dotdot` | INCONSISTENT | service.no_such_job: no job '..' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.double_slash` | INCONSISTENT | service.no_such_job: no job 'c1//x' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.emoji` | INCONSISTENT | service.no_such_job: no job '%F0%9F%98%80' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.encoded_slash` | INCONSISTENT | service.no_such_job: no job 'c1%2Fx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.hash_char` | INCONSISTENT | service.no_such_job: no job 'c1%23x' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.length_70000` | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>     </head>     <body>         <… | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.lone_percent` | INCONSISTENT | service.no_such_job: no job '%' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.newline` | INCONSISTENT | service.no_such_job: no job 'c1%0A' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.nul` | INCONSISTENT | service.no_such_job: no job 'c1%00' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.query_char` | INCONSISTENT | service.no_such_job: no job 'c1%3Fx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.rtl` | INCONSISTENT | service.no_such_job: no job '%E2%80%AEc1' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.space` | INCONSISTENT | service.no_such_job: no job 'c%201' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.tab` | INCONSISTENT | service.no_such_job: no job 'c1%09' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.trailing_slash` | INCONSISTENT | service.no_such_job: no job 'c1' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.jobs.id.traversal` | INCONSISTENT | service.no_such_job: no job '..%2F..%2Fhello' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.backslash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%5Cx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.dot` | INCONSISTENT | service.no_such_campaign: no campaign '.' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.dotdot` | INCONSISTENT | service.no_such_campaign: no campaign '..' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.double_slash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1//x' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.emoji` | INCONSISTENT | service.no_such_campaign: no campaign '%F0%9F%98%80' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.encoded_slash` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%2Fx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.hash_char` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%23x' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.length_70000` | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>     </head>     <body>         <… | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.lone_percent` | INCONSISTENT | service.no_such_campaign: no campaign '%' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.newline` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%0A' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.nul` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%00' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.query_char` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%3Fx' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.rtl` | INCONSISTENT | service.no_such_campaign: no campaign '%E2%80%AEc1' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.space` | INCONSISTENT | service.no_such_campaign: no campaign 'c%201' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.tab` | INCONSISTENT | service.no_such_campaign: no campaign 'c1%09' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.trailing_slash` | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.segments.id.traversal` | INCONSISTENT | service.no_such_campaign: no campaign '..%2F..%2Fhello' has been logged [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.backslash` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%5Cx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.dot` | INCONSISTENT | service.no_such_estimate: no estimate matches '.' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.dotdot` | INCONSISTENT | service.no_such_estimate: no estimate matches '..' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.double_slash` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1//x' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.emoji` | INCONSISTENT | service.no_such_estimate: no estimate matches '%F0%9F%98%80' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.encoded_slash` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%2Fx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.hash_char` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%23x' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.length_70000` | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>     </head>     <body>         <… | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.lone_percent` | INCONSISTENT | service.no_such_estimate: no estimate matches '%' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.newline` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%0A' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.nul` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%00' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.query_char` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%3Fx' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.rtl` | INCONSISTENT | service.no_such_estimate: no estimate matches '%E2%80%AEc1' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.space` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c%201' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.tab` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%09' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.trailing_slash` | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1' [same input, different answers (service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |
| `http.why.id.traversal` | INCONSISTENT | service.no_such_estimate: no estimate matches '..%2F..%2Fhello' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] | src/adperf/service/routes.py:488 | Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup. |

## Problem groups (172)

Cases that fail the same way at the same entry, folded together.

| Outcome | Cases | Family | Example case | What happened |
|---|---|---|---|---|
| CRASH | 167 | file.random | `file.random.random_7_0` | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| CRASH | 9 | config.env | `config.init.idle_nan` | ValidationError: 1 validation error for Settings |
| CRASH | 7 | file.content | `file.command.cr_only_lines` | Error: new-line character seen in unquoted field - do you need to open the file |
| CRASH | 7 | file.content | `file.service.cr_only_lines` | service.error: The service could not answer that. |
| CRASH | 3 | option.mapping | `cmd.upload.mapping.empty_yaml` | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a |
| CRASH | 3 | file.random | `file.random.random_7_121` | KeyError: 'date' at mapping.py:286 |
| CRASH | 2 | option.as_of | `cmd.brief.as_of.year_one` | OverflowError: date value out of range |
| CRASH | 2 | usage | `cmd.other.analyze_ctr_unknown_dataset` | CatalogException: Catalog Error: Table with name fct_ctr_events does not exist! |
| CRASH | 2 | usage | `cmd.other.analyze_uplift_negative_limit` | CatalogException: Catalog Error: Table with name fct_uplift does not exist! |
| CRASH | 2 | config.env | `config.init.origins_empty_string` | SettingsError: error parsing value for field "service_origins" from source |
| CRASH | 2 | ledger.file | `ledger.command.directory_at_path` | IOException: IO Error: Cannot open file |
| CRASH | 2 | ledger.file | `ledger.command.random_bytes` | IOException: IO Error: The file |
| CRASH | 2 | ledger.file | `ledger.command.truncated_half` | IOException: IO Error: Could not read file |
| CRASH | 2 | state.file | `state.status.garbage` | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: |
| CRASH | 2 | state.file | `state.status.invalid_utf8` | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 9: invalid |
| CRASH | 1 | option.since | `cmd.changes.since.year_one` | OverflowError: date value out of range |
| CRASH | 1 | usage | `cmd.other.analyze_ctr_negative_limit` | ParserException: Parser Error: syntax error at or near "-" |
| CRASH | 1 | option.mapping | `cmd.upload.mapping.missing` | FileNotFoundError: [Errno 2] No such file or directory: |
| CRASH | 1 | option.mapping | `cmd.upload.mapping.python_object_tag` | ConstructorError: could not determine a constructor for the tag |
| CRASH | 1 | option.mapping | `cmd.upload.mapping.tabs_in_yaml` | ScannerError: while scanning for the next token |
| CRASH | 1 | config.dotenv | `config.dotenv.binary` | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: |
| CRASH | 1 | config.dotenv | `config.dotenv.invalid_utf8` | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 16: |
| CRASH | 1 | config.env | `config.init.data_dir_invalid_chars` | OSError: [WinError 123] The filename, directory name, or volume label syntax is |
| CRASH | 1 | config.env | `config.init.data_dir_is_file` | FileExistsError: [WinError 183] Cannot create a file when that file already |
| CRASH | 1 | config.env | `config.init.data_dir_reserved_name` | NotADirectoryError: [WinError 267] The directory name is invalid: 'CON' |
| CRASH | 1 | config.env | `config.init.data_dir_space` | FileNotFoundError: [WinError 3] The system cannot find the path specified: ' ' |
| CRASH | 1 | config.env | `config.init.origins_numbers` | ValidationError: 2 validation errors for Settings |
| CRASH | 1 | config.env | `config.init.warehouse_path_is_dir` | IOException: IO Error: Cannot open file |
| CRASH | 1 | file.content | `file.command.header_only` | KeyError: 'date' |
| CRASH | 1 | file.content | `file.reader.header_only` | KeyError: 'date' at mapping.py:286 |
| CRASH | 1 | file.content | `file.reader.name_1mb` | Error: field larger than field limit (131072) at mapping.py:161 |
| CRASH | 1 | body.path | `http.preview.path.ledger_file` | service.error: The service could not answer that. |
| CRASH | 1 | body.size | `http.size.streamed_40mb_valid_rows` | connection dropped without any reply |
| CRASH | 1 | ledger.file | `ledger.command.old_schema` | BinderException: Binder Error: Referenced column "rows" not found in FROM |
| CRASH | 1 | ledger.file | `ledger.command.renamed_column` | BinderException: Binder Error: Referenced column "verdict" not found in FROM |
| CRASH | 1 | ledger.file | `ledger.command.sqlite_file` | Error: Failed to prepare query "SELECT name FROM sqlite_master WHERE |
| CRASH | 1 | ledger.file | `ledger.serve.renamed_column` | service.error: The service could not answer that. |
| SILENT | 22 | file.content | `file.reader.ancient_dates` | accepted 10 rows with no warning |
| SILENT | 11 | config.env | `config.init.backoff_max_below_base` | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd405\data |
| SILENT | 7 | param.currency | `http.preview.currency.digits` | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| SILENT | 6 | option.currency | `cmd.upload.currency.digits` | accepted, should have been refused: upload 64cb8b6a  known 2026-12-08  breakdown: device |
| SILENT | 5 | param.as_of | `http.brief.as_of.iso_week` | accepted, should have been refused: 202 then job done |
| SILENT | 5 | param.known_at | `http.preview.known_at.before_data` | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| SILENT | 4 | option.show | `cmd.run.show.leading_space` | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| SILENT | 4 | param.as_of | `http.campaign.as_of.far_future` | job j61 failed after 202: no campaign 'c1' as of 9999-12-31 |
| SILENT | 4 | param.after | `http.events.after.arabic_digit` | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"led… |
| SILENT | 4 | param.show | `http.run.show.leading_space` | accepted, should have been refused: 202 then job done |
| SILENT | 3 | option.dimension | `cmd.upload.dimension.empty_header` | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device |
| SILENT | 3 | option.known_at | `cmd.upload.known_at.before_data` | accepted, should have been refused: upload 831c43d0  known 1900-01-01  breakdown: device |
| SILENT | 3 | param.dimension | `http.preview.dimension.empty_header` | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| SILENT | 2 | file.content | `file.reader.ddmm_dates` | accepted, should have been refused: 12 rows, issues ['dropped_rows'] |
| SILENT | 2 | param.as_of | `http.brief.as_of.year_one` | job j39 failed after 202: date value out of range |
| SILENT | 2 | param.since | `http.changes.since.far_future` | job j67 failed after 202: --since 9999-12-31 is after the day answered, 2026-12-08 |
| SILENT | 2 | transport.malformed | `http.transport.malformed.header_with_nul` | accepted, should have been refused: {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0",… |
| SILENT | 2 | ledger.file | `ledger.serve.old_schema` | accepted, should have been refused: {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"code":"no_… |
| SILENT | 1 | option.note | `cmd.served.note_501_through_service` | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [ap… |
| SILENT | 1 | file.content | `file.command.ddmm_dates` | accepted, should have been refused: upload e9e5a7cb  known 2026-12-08  breakdown: total |
| SILENT | 1 | file.content | `file.command.latin1_with_utf8_bom` | valid input refused: error: export has no recognisable date column; export with a daily breakdown |
| SILENT | 1 | file.content | `file.reader.cp932_japanese` | campaign_name read as [], expected '広告' |
| SILENT | 1 | file.content | `file.reader.latin1_with_utf8_bom` | valid input refused: export has no recognisable date column; export with a daily breakdown |
| SILENT | 1 | file.content | `file.reader.name_starts_total` | valid input refused: file490-name_starts_total.csv: no dated rows after mapping |
| SILENT | 1 | file.content | `file.reader.spend_european` | spend read as 12.345, expected 12345.0 |
| SILENT | 1 | file.content | `file.service.latin1_with_utf8_bom` | valid input refused: service.unreadable_upload: export has no recognisable date column; export with a daily breakdown |
| SILENT | 1 | file.content | `file.service.name_starts_total` | valid input refused: service.unreadable_upload: case.csv: no dated rows after mapping |
| SILENT | 1 | param.since | `http.changes.since.year_one` | job j64 failed after 202: date value out of range |
| SILENT | 1 | body.json_shape | `http.preview.json.known_at_future` | accepted, should have been refused: upload.preview: 120 rows from 2026-11-18 to 2026-12-07 would be written. |
| SILENT | 1 | ledger.file | `ledger.command.wal_garbage` | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab2… |
| SILENT | 1 | ledger.file | `ledger.serve.truncated_half` | job j1 failed after 202: IO Error: Could not read all bytes from file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led114\data\… |
| SILENT | 1 | ledger.file | `ledger.serve.wal_garbage` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 8 | param.as_of | `http.brief.as_of.unpadded` | service.bad_date: as_of must be a day like 2026-03-02 |
| INCONSISTENT | 8 | param.limit | `http.brief.limit.arabic_digit` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 7 | param.as_of | `http.brief.as_of.compact` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 6 | body.note | `http.decision.field.note_400000` | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| INCONSISTENT | 5 | option.as_of | `cmd.brief.as_of.compact` | Invalid value for '--as-of': Value error, '20260915' does not match the |
| INCONSISTENT | 4 | option.note | `cmd.approve.note_501` | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [ap… |
| INCONSISTENT | 4 | option.limit | `cmd.brief.limit.leading_space` | accepted, should have been refused: Brief for 2026-12-08 |
| INCONSISTENT | 4 | param.limit | `http.brief.limit.huge` | 202 then job done |
| INCONSISTENT | 4 | param.as_of | `http.campaign.as_of.compact` | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-15 |
| INCONSISTENT | 4 | path.id | `http.campaigns.id.encoded_slash` | service.no_such_campaign: no campaign 'c1%2Fx' has been logged |
| INCONSISTENT | 4 | path.id | `http.campaigns.id.length_70000` | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>     </head> … |
| INCONSISTENT | 4 | path.id | `http.campaigns.id.nul` | service.no_such_campaign: no campaign 'c1%00' has been logged |
| INCONSISTENT | 4 | param.offset | `http.home.offset.arabic_digit` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 3 | option.limit | `cmd.brief.limit.huge` | Brief for 2026-12-08 |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.backslash` | service.no_such_campaign: no campaign 'c1%5Cx' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.dot` | service.no_such_campaign: no campaign '.' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.dotdot` | service.no_such_campaign: no campaign '..' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.double_slash` | service.no_such_campaign: no campaign 'c1//x' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.emoji` | service.no_such_campaign: no campaign '%F0%9F%98%80' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.hash_char` | service.no_such_campaign: no campaign 'c1%23x' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.lone_percent` | service.no_such_campaign: no campaign '%' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.newline` | service.no_such_campaign: no campaign 'c1%0A' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.rtl` | service.no_such_campaign: no campaign '%E2%80%AEc1' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.space` | service.no_such_campaign: no campaign 'c%201' has been logged |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.trailing_slash` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 2 | path.id | `http.campaigns.id.traversal` | service.no_such_campaign: no campaign '..%2F..%2Fhello' has been logged |
| INCONSISTENT | 2 | param.since | `http.changes.since.compact` | accepted, should have been refused: 202 then job done |
| INCONSISTENT | 2 | param.since | `http.changes.since.feb30` | service.bad_date: since must be a day like 2026-03-02 |
| INCONSISTENT | 2 | param.offset | `http.home.offset.huge` | 202 then job done |
| INCONSISTENT | 2 | path.id | `http.jobs.id.encoded_slash` | service.no_such_job: no job 'c1%2Fx' |
| INCONSISTENT | 2 | path.id | `http.jobs.id.nul` | service.no_such_job: no job 'c1%00' |
| INCONSISTENT | 2 | path.id | `http.why.id.encoded_slash` | service.no_such_estimate: no estimate matches 'c1%2Fx' |
| INCONSISTENT | 2 | path.id | `http.why.id.nul` | service.no_such_estimate: no estimate matches 'c1%00' |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_65_chars` | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_8000_chars` | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_emoji` | error: no single recommendation 'r-😀' as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_empty` | error: no single recommendation '' as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_rtl` | error: no single recommendation '\u202er-1' as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_sql` | error: no single recommendation "x' OR '1'='1" as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_traversal` | error: no single recommendation '../../etc/passwd' as of 2026-12-08 |
| INCONSISTENT | 1 | arg.id | `cmd.approve.id_underscore` | error: no single recommendation 'r_1' as of 2026-12-08 |
| INCONSISTENT | 1 | option.as_of | `cmd.brief.as_of.unpadded` | accepted, should have been refused: Brief for 2026-09-05 |
| INCONSISTENT | 1 | option.limit | `cmd.brief.limit.arabic_digit` | Invalid value for '--limit': Input should be a valid integer, unable to |
| INCONSISTENT | 1 | option.as_of | `cmd.capabilities.as_of.unpadded` | accepted, should have been refused: no   Which segment is best in each campaign, by click rate      by total (campaigns) |
| INCONSISTENT | 1 | option.as_of | `cmd.changes.as_of.unpadded` | accepted, should have been refused: no change to report |
| INCONSISTENT | 1 | option.since | `cmd.changes.since.compact` | Invalid value for '--since': Value error, '20260915' does not match the |
| INCONSISTENT | 1 | option.since | `cmd.changes.since.feb30` | Invalid value for '--since': Value error, '2026-02-30' does not match the |
| INCONSISTENT | 1 | option.since | `cmd.changes.since.future` | error: --since 2099-01-01 is after the day answered, 2026-12-08 |
| INCONSISTENT | 1 | option.since | `cmd.changes.since.unpadded` | accepted, should have been refused: no change to report |
| INCONSISTENT | 1 | arg.id | `cmd.explain.id.emoji` | error: no estimate matches '😀' |
| INCONSISTENT | 1 | arg.id | `cmd.explain.id.rtl` | error: no estimate matches '\u202eabc' |
| INCONSISTENT | 1 | arg.id | `cmd.explain.id.space` | error: no estimate matches 'a b' |
| INCONSISTENT | 1 | arg.id | `cmd.explain.id.traversal` | error: no estimate matches '../../etc/passwd' |
| INCONSISTENT | 1 | option.as_of | `cmd.run.as_of.unpadded` | accepted, should have been refused: as of 2026-09-05   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged |
| INCONSISTENT | 1 | option.show | `cmd.run.show.arabic_digit` | Invalid value for '--show': Input should be a valid integer, unable to |
| INCONSISTENT | 1 | option.as_of | `cmd.track-record.as_of.unpadded` | accepted, should have been refused: no forecast has been scored yet |
| INCONSISTENT | 1 | option.known_at | `cmd.upload.known_at.compact` | Invalid value for '--known-at': Value error, '20260915' does not match the |
| INCONSISTENT | 1 | option.known_at | `cmd.upload.known_at.unpadded` | accepted, should have been refused: upload ccd33e62  known 2026-09-05  breakdown: device |
| INCONSISTENT | 1 | option.platform | `cmd.upload.platform.empty` | error: unknown platform ''; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| INCONSISTENT | 1 | param.limit | `http.brief.limit.negative_zero` | {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[],"held_back":2,"notes":[{"code":"brief.idle |
| INCONSISTENT | 1 | param.limit | `http.brief.limit.underscore` | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab2… |
| INCONSISTENT | 1 | param.since | `http.changes.since.future` | job j66 failed after 202: --since 2099-01-01 is after the day answered, 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_100000_chars` | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_65_chars` | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-… |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_emoji` | service.no_such_recommendation: no single recommendation 'r-😀' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_empty` | service.no_such_recommendation: no single recommendation '' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_inner_space` | service.no_such_recommendation: no single recommendation 'r 1' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_nul` | service.no_such_recommendation: no single recommendation 'r-1\x00' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_rtl` | service.no_such_recommendation: no single recommendation '\u202er-1' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_space` | service.no_such_recommendation: no single recommendation ' ' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_sql` | service.no_such_recommendation: no single recommendation "x' OR '1'='1" as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_traversal` | service.no_such_recommendation: no single recommendation '../../etc/passwd' as of 2026-12-08 |
| INCONSISTENT | 1 | body.id | `http.decision.field.id_underscore` | service.no_such_recommendation: no single recommendation 'r_1' as of 2026-12-08 |
| INCONSISTENT | 1 | param.limit | `http.home.limit.zero` | service.bad_number: limit must be 1 or more and offset 0 or more |
| INCONSISTENT | 1 | param.offset | `http.home.offset.negative_zero` | {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"campaigns":[],"total":0,"waiting":2,"unavailable":[{" |
| INCONSISTENT | 1 | path.id | `http.jobs.id.backslash` | service.no_such_job: no job 'c1%5Cx' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.dot` | service.no_such_job: no job '.' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.dotdot` | service.no_such_job: no job '..' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.double_slash` | service.no_such_job: no job 'c1//x' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.emoji` | service.no_such_job: no job '%F0%9F%98%80' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.hash_char` | service.no_such_job: no job 'c1%23x' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.lone_percent` | service.no_such_job: no job '%' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.newline` | service.no_such_job: no job 'c1%0A' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.rtl` | service.no_such_job: no job '%E2%80%AEc1' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.space` | service.no_such_job: no job 'c%201' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.trailing_slash` | service.no_such_job: no job 'c1' |
| INCONSISTENT | 1 | path.id | `http.jobs.id.traversal` | service.no_such_job: no job '..%2F..%2Fhello' |
| INCONSISTENT | 1 | param.known_at | `http.preview.known_at.compact` | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| INCONSISTENT | 1 | param.known_at | `http.preview.known_at.unpadded` | service.bad_date: known_at must be a day like 2026-03-02 |
| INCONSISTENT | 1 | param.platform | `http.preview.platform.empty` | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| INCONSISTENT | 1 | param.show | `http.run.show.arabic_digit` | accepted, should have been refused: {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"groups":[{"k… |
| INCONSISTENT | 1 | path.id | `http.why.id.backslash` | service.no_such_estimate: no estimate matches 'c1%5Cx' |
| INCONSISTENT | 1 | path.id | `http.why.id.dot` | service.no_such_estimate: no estimate matches '.' |
| INCONSISTENT | 1 | path.id | `http.why.id.dotdot` | service.no_such_estimate: no estimate matches '..' |
| INCONSISTENT | 1 | path.id | `http.why.id.double_slash` | service.no_such_estimate: no estimate matches 'c1//x' |
| INCONSISTENT | 1 | path.id | `http.why.id.emoji` | service.no_such_estimate: no estimate matches '%F0%9F%98%80' |
| INCONSISTENT | 1 | path.id | `http.why.id.hash_char` | service.no_such_estimate: no estimate matches 'c1%23x' |
| INCONSISTENT | 1 | path.id | `http.why.id.lone_percent` | service.no_such_estimate: no estimate matches '%' |
| INCONSISTENT | 1 | path.id | `http.why.id.newline` | service.no_such_estimate: no estimate matches 'c1%0A' |
| INCONSISTENT | 1 | path.id | `http.why.id.rtl` | service.no_such_estimate: no estimate matches '%E2%80%AEc1' |
| INCONSISTENT | 1 | path.id | `http.why.id.space` | service.no_such_estimate: no estimate matches 'c%201' |
| INCONSISTENT | 1 | path.id | `http.why.id.trailing_slash` | service.no_such_estimate: no estimate matches 'c1' |
| INCONSISTENT | 1 | path.id | `http.why.id.traversal` | service.no_such_estimate: no estimate matches '..%2F..%2Fhello' |

## Service log tracebacks

| Count | Bottom frame |
|---|---|
| 5 | mapping.py:161 in _rows: _csv.Error: new-line character seen in unquoted field - do you need to open the file with newline=''? |
| 2 | engine/_answers.py:274 in campaign_estimates: ValueError: no campaign 'c1' as of 2099-01-01 |
| 2 | engine/_answers.py:274 in campaign_estimates: ValueError: no campaign 'c1' as of 9999-12-31 |
| 1 | engine/_ingest.py:88 in prepare_upload: PermissionError: [Errno 13] Permission denied: 'C:\\Users\\ching\\AppData\\Local\\Temp\\adperf-sweep-x9w6fogd\\main\\dat |
| 1 | engine/_brief.py:149 in brief: OverflowError: date value out of range |
| 1 | engine/_change_report.py:93 in changes: OverflowError: date value out of range |
| 1 | engine/_change_report.py:97 in changes: OverflowError: date value out of range |
| 1 | engine/_change_report.py:79 in changes: ValueError: --since 2099-01-01 is after the day answered, 2026-12-08 |
| 1 | engine/_change_report.py:79 in changes: ValueError: --since 9999-12-31 is after the day answered, 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation '' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation ' ' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-0000000000' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation '../../etc/passwd' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r_1' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r 1' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation '\u202er-1' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-😀' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-0 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-1\x00' as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation "x' OR '1'='1" as of 2026-12-08 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-ab22d0490e' as of 2099-01-01 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-ab22d0490e' as of 1900-01-01 |
| 1 | engine/_run.py:215 in decide: ValueError: no single recommendation 'r-ab22d0490e' as of 2026-09-15 |
| 1 | mapping.py:286 in map_export: KeyError: 'date' |
| 1 | mapping.py:161 in _rows: _csv.Error: field larger than field limit (131072) |
| 1 | engine/_ledger.py:533 in snapshot: _duckdb.IOException: IO Error: Could not read all bytes from file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fo |
| 1 | engine/_answers.py:62 in revision: _duckdb.BinderException: Binder Error: Referenced column "verdict" not found in FROM clause! |
| 1 | engine/_brief.py:140 in brief: ValueError: nothing has been run yet; run `adperf run` first |

## Every case

| Case | Entry point | Input | Outcome | Detail |
|---|---|---|---|---|
| `cmd.approve.id_65_chars` | command recommend approve | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as of 2026-12-08 [same input,… |
| `cmd.approve.id_8000_chars` | command recommend approve | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | error: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `cmd.approve.id_emoji` | command recommend approve | id='r-😀' | INCONSISTENT | error: no single recommendation 'r-😀' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust cli… |
| `cmd.approve.id_empty` | command recommend approve | id='' | INCONSISTENT | error: no single recommendation '' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client… |
| `cmd.approve.id_rtl` | command recommend approve | id='\u202er-1' | INCONSISTENT | error: no single recommendation '\u202er-1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Ru… |
| `cmd.approve.id_sql` | command recommend approve | id="x' OR '1'='1" | INCONSISTENT | error: no single recommendation "x' OR '1'='1" as of 2026-12-08 [same input, different answers (command:accepts, service:accepts,… |
| `cmd.approve.id_traversal` | command recommend approve | id='../../etc/passwd' | INCONSISTENT | error: no single recommendation '../../etc/passwd' as of 2026-12-08 [same input, different answers (command:accepts, service:acce… |
| `cmd.approve.id_underscore` | command recommend approve | id='r_1' | INCONSISTENT | error: no single recommendation 'r_1' as of 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust cli… |
| `cmd.approve.id_unknown` | command recommend approve | id='r-0000000000' | OK_REFUSED | error: no single recommendation 'r-0000000000' as of 2026-12-08 |
| `cmd.approve.note_500` | command recommend approve | note='nnnnnnnnnnnnnnnnnnnnnnnnnnnnnn' | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] |
| `cmd.approve.note_501` | command recommend approve | note='nnnnnnnnnnnnnnnnnnnnnnnnnnnnnn' | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.… |
| `cmd.approve.note_8000` | command recommend approve | note='nnnnnnnnnnnnnnnnnnnnnnnnnnnnnn' | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.… |
| `cmd.approve.note_bel` | command recommend approve | note='a\x07b' | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.… |
| `cmd.approve.note_emoji` | command recommend approve | note='ok 😀' | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] |
| `cmd.approve.note_empty` | command recommend approve | note='' | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] |
| `cmd.approve.note_newline` | command recommend approve | note='later\nplease' | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] |
| `cmd.approve.note_rtl` | command recommend approve | note='\u202eevil' | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [approved] |
| `cmd.approve.note_tab` | command recommend approve | note='a\tb' | INCONSISTENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.… |
| `cmd.approve.then_reject` | command recommend approve | approve then reject | OK_HANDLED | r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [rejected] |
| `cmd.brief.as_of.before_data` | command brief | --as-of='1900-01-01' | OK_HANDLED | Brief for 1900-01-01 |
| `cmd.brief.as_of.compact` | command brief | --as-of='20260915' | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.brief.as_of.empty` | command brief | --as-of='' | OK_REFUSED | Invalid value for '--as-of': Value error, '' does not match the formats |
| `cmd.brief.as_of.feb30` | command brief | --as-of='2026-02-30' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-02-30' does not match the |
| `cmd.brief.as_of.fullwidth` | command brief | --as-of='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--as-of': Value error, '２０２６-０９-１５' does not |
| `cmd.brief.as_of.future` | command brief | --as-of='2099-01-01' | OK_HANDLED | Brief for 2099-01-01 |
| `cmd.brief.as_of.month13` | command brief | --as-of='2026-13-01' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-13-01' does not match the |
| `cmd.brief.as_of.padded` | command brief | --as-of=' 2026-09-15' | OK_REFUSED | Invalid value for '--as-of': Value error, ' 2026-09-15' does not match the |
| `cmd.brief.as_of.recent` | command brief | --as-of='{recent}' | OK_HANDLED | Brief for 2026-12-07 |
| `cmd.brief.as_of.text` | command brief | --as-of='not-a-date' | OK_REFUSED | Invalid value for '--as-of': Value error, 'not-a-date' does not match the |
| `cmd.brief.as_of.tz_offset` | command brief | --as-of='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.brief.as_of.unpadded` | command brief | --as-of='2026-9-5' | INCONSISTENT | accepted, should have been refused: Brief for 2026-09-05 [same input, different answers (command:accepts, service:refuses)] |
| `cmd.brief.as_of.year_one` | command brief | --as-of='0001-01-01' | CRASH | OverflowError: date value out of range |
| `cmd.brief.as_of.zero` | command brief | --as-of='0000-00-00' | OK_REFUSED | Invalid value for '--as-of': Value error, '0000-00-00' does not match the |
| `cmd.brief.limit.arabic_digit` | command brief | --limit='٣' | INCONSISTENT | Invalid value for '--limit': Input should be a valid integer, unable to [same input, different answers (command:refuses, service:… |
| `cmd.brief.limit.empty` | command brief | --limit='' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.exponent` | command brief | --limit='1e3' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.float` | command brief | --limit='1.5' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.hex` | command brief | --limit='0x10' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.huge` | command brief | --limit='99999999999999999999' | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.brief.limit.int32_over` | command brief | --limit='2147483648' | OK_HANDLED | Brief for 2026-12-08 |
| `cmd.brief.limit.leading_space` | command brief | --limit=' 5' | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust c… |
| `cmd.brief.limit.nan` | command brief | --limit='NaN' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.negative` | command brief | --limit='-1' | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust c… |
| `cmd.brief.limit.negative_zero` | command brief | --limit='-0' | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.brief.limit.one` | command brief | --limit='1' | OK_HANDLED | Brief for 2026-12-08 |
| `cmd.brief.limit.plus_sign` | command brief | --limit='+5' | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust c… |
| `cmd.brief.limit.u32_over` | command brief | --limit='4294967296' | INCONSISTENT | Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.brief.limit.underscore` | command brief | --limit='5_0' | INCONSISTENT | accepted, should have been refused: Brief for 2026-12-08 [same input, different answers (command:accepts, service:accepts, Rust c… |
| `cmd.brief.limit.word` | command brief | --limit='abc' | OK_REFUSED | Invalid value for '--limit': Input should be a valid integer, unable to |
| `cmd.brief.limit.zero` | command brief | --limit='0' | OK_HANDLED | Brief for 2026-12-08 |
| `cmd.brief.valid_json` | command brief | --json on a seeded ledger | OK_HANDLED | {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab22d0490e","verdict |
| `cmd.capabilities.as_of.before_data` | command capabilities | --as-of='1900-01-01' | OK_HANDLED | no   Which segment is best in each campaign, by click rate      by total (campaigns) |
| `cmd.capabilities.as_of.compact` | command capabilities | --as-of='20260915' | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.capabilities.as_of.empty` | command capabilities | --as-of='' | OK_REFUSED | Invalid value for '--as-of': Value error, '' does not match the formats |
| `cmd.capabilities.as_of.feb30` | command capabilities | --as-of='2026-02-30' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-02-30' does not match the |
| `cmd.capabilities.as_of.fullwidth` | command capabilities | --as-of='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--as-of': Value error, '２０２６-０９-１５' does not |
| `cmd.capabilities.as_of.future` | command capabilities | --as-of='2099-01-01' | OK_HANDLED | yes  Which segment is best in each campaign, by click rate      by device (campaigns) |
| `cmd.capabilities.as_of.month13` | command capabilities | --as-of='2026-13-01' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-13-01' does not match the |
| `cmd.capabilities.as_of.padded` | command capabilities | --as-of=' 2026-09-15' | OK_REFUSED | Invalid value for '--as-of': Value error, ' 2026-09-15' does not match the |
| `cmd.capabilities.as_of.recent` | command capabilities | --as-of='{recent}' | OK_HANDLED | no   Which segment is best in each campaign, by click rate      by total (campaigns) |
| `cmd.capabilities.as_of.text` | command capabilities | --as-of='not-a-date' | OK_REFUSED | Invalid value for '--as-of': Value error, 'not-a-date' does not match the |
| `cmd.capabilities.as_of.tz_offset` | command capabilities | --as-of='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.capabilities.as_of.unpadded` | command capabilities | --as-of='2026-9-5' | INCONSISTENT | accepted, should have been refused: no   Which segment is best in each campaign, by click rate      by total (campaigns) [same in… |
| `cmd.capabilities.as_of.year_one` | command capabilities | --as-of='0001-01-01' | OK_HANDLED | no   Which segment is best in each campaign, by click rate      by total (campaigns) |
| `cmd.capabilities.as_of.zero` | command capabilities | --as-of='0000-00-00' | OK_REFUSED | Invalid value for '--as-of': Value error, '0000-00-00' does not match the |
| `cmd.capabilities.valid_json` | command capabilities | --json on a seeded ledger | OK_HANDLED | {"contract":"1.9.0","command":"capabilities","as_of":"2026-12-08","data":{"capabilities":[{"analysis":{"name":"segment_r |
| `cmd.changes.as_of.before_data` | command changes | --as-of='1900-01-01' | OK_HANDLED | no change to report |
| `cmd.changes.as_of.compact` | command changes | --as-of='20260915' | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.changes.as_of.empty` | command changes | --as-of='' | OK_REFUSED | Invalid value for '--as-of': Value error, '' does not match the formats |
| `cmd.changes.as_of.feb30` | command changes | --as-of='2026-02-30' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-02-30' does not match the |
| `cmd.changes.as_of.fullwidth` | command changes | --as-of='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--as-of': Value error, '２０２６-０９-１５' does not |
| `cmd.changes.as_of.future` | command changes | --as-of='2099-01-01' | OK_HANDLED | no change to report |
| `cmd.changes.as_of.month13` | command changes | --as-of='2026-13-01' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-13-01' does not match the |
| `cmd.changes.as_of.padded` | command changes | --as-of=' 2026-09-15' | OK_REFUSED | Invalid value for '--as-of': Value error, ' 2026-09-15' does not match the |
| `cmd.changes.as_of.recent` | command changes | --as-of='{recent}' | OK_HANDLED | no change to report |
| `cmd.changes.as_of.text` | command changes | --as-of='not-a-date' | OK_REFUSED | Invalid value for '--as-of': Value error, 'not-a-date' does not match the |
| `cmd.changes.as_of.tz_offset` | command changes | --as-of='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.changes.as_of.unpadded` | command changes | --as-of='2026-9-5' | INCONSISTENT | accepted, should have been refused: no change to report [same input, different answers (command:accepts, service:refuses)] |
| `cmd.changes.as_of.year_one` | command changes | --as-of='0001-01-01' | CRASH | OverflowError: date value out of range |
| `cmd.changes.as_of.zero` | command changes | --as-of='0000-00-00' | OK_REFUSED | Invalid value for '--as-of': Value error, '0000-00-00' does not match the |
| `cmd.changes.since.before_data` | command changes | --since='1900-01-01' | OK_HANDLED | no change to report |
| `cmd.changes.since.compact` | command changes | --since='20260915' | INCONSISTENT | Invalid value for '--since': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.changes.since.empty` | command changes | --since='' | OK_REFUSED | Invalid value for '--since': Value error, '' does not match the formats |
| `cmd.changes.since.feb30` | command changes | --since='2026-02-30' | INCONSISTENT | Invalid value for '--since': Value error, '2026-02-30' does not match the [same input, different answers (command:refuses, servic… |
| `cmd.changes.since.fullwidth` | command changes | --since='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--since': Value error, '２０２６-０９-１５' does not |
| `cmd.changes.since.future` | command changes | --since='2099-01-01' | INCONSISTENT | error: --since 2099-01-01 is after the day answered, 2026-12-08 [same input, different answers (command:refuses, service:accepts,… |
| `cmd.changes.since.month13` | command changes | --since='2026-13-01' | OK_REFUSED | Invalid value for '--since': Value error, '2026-13-01' does not match the |
| `cmd.changes.since.padded` | command changes | --since=' 2026-09-15' | OK_REFUSED | Invalid value for '--since': Value error, ' 2026-09-15' does not match the |
| `cmd.changes.since.recent` | command changes | --since='{recent}' | OK_HANDLED | no change to report |
| `cmd.changes.since.text` | command changes | --since='not-a-date' | OK_REFUSED | Invalid value for '--since': Value error, 'not-a-date' does not match the |
| `cmd.changes.since.tz_offset` | command changes | --since='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--since': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.changes.since.unpadded` | command changes | --since='2026-9-5' | INCONSISTENT | accepted, should have been refused: no change to report [same input, different answers (command:accepts, service:refuses, Rust cl… |
| `cmd.changes.since.year_one` | command changes | --since='0001-01-01' | CRASH | OverflowError: date value out of range |
| `cmd.changes.since.zero` | command changes | --since='0000-00-00' | OK_REFUSED | Invalid value for '--since': Value error, '0000-00-00' does not match the |
| `cmd.changes.valid_json` | command changes | --json on a seeded ledger | OK_HANDLED | {"contract":"1.9.0","command":"changes","as_of":"2026-12-08","data":{"window":{"start":"2026-12-02","end":"2026-12-08"}, |
| `cmd.concurrent.local_write_while_service_runs` | command ingest upload | a mapped upload (local path) while the service owns the ledger | OK_REFUSED | error: the ledger is in use by the adperf service or another process; run `adperf service stop` and try again |
| `cmd.concurrent.second_serve` | command serve | a second serve on a ledger a service already owns | OK_REFUSED | error: the ledger C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\twice32\data\ledger.duckdb is in use by service pid 397… |
| `cmd.concurrent.two_uploads_same_ledger` | command ingest upload | two writers on one ledger at once | OK_HANDLED | 1 of 2 writers succeeded, the other refused cleanly |
| `cmd.explain.id.dash_leading` | command explain | id='--help' | OK_REFUSED | error: no estimate matches '--help' |
| `cmd.explain.id.emoji` | command explain | id='😀' | INCONSISTENT | error: no estimate matches '😀' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.explain.id.empty` | command explain | id='' | OK_REFUSED | error: more than one estimate matches '' |
| `cmd.explain.id.long_8000` | command explain | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | OK_REFUSED | error: no estimate matches 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `cmd.explain.id.rtl` | command explain | id='\u202eabc' | INCONSISTENT | error: no estimate matches '\u202eabc' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.explain.id.space` | command explain | id='a b' | INCONSISTENT | error: no estimate matches 'a b' [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `cmd.explain.id.sql` | command explain | id="x' OR '1'='1" | OK_REFUSED | error: no estimate matches "x' OR '1'='1" |
| `cmd.explain.id.traversal` | command explain | id='../../etc/passwd' | INCONSISTENT | error: no estimate matches '../../etc/passwd' [same input, different answers (command:accepts, service:accepts, Rust client:refus… |
| `cmd.explain.id.unknown` | command explain | id='nope' | OK_REFUSED | error: no estimate matches 'nope' |
| `cmd.explain.valid` | command explain | a real estimate id | OK_HANDLED | For Camp c2, device desktop: click rate from 09 Dec to 15 Dec about 2.25% (80% range 2.20% to 2.30%). 2.25% so far. |
| `cmd.no_arguments` | command (root) | no arguments | OK_REFUSED | Local-first ad performance analytics. |
| `cmd.other.analyze_ctr_negative_limit` | command analyze ctr | analyze ctr --limit=-1 | CRASH | ParserException: Parser Error: syntax error at or near "-" |
| `cmd.other.analyze_ctr_unknown_dataset` | command analyze ctr | analyze ctr --dataset=../x | CRASH | CatalogException: Catalog Error: Table with name fct_ctr_events does not exist! |
| `cmd.other.analyze_ctr_zero_limit` | command analyze ctr | analyze ctr --limit=0 | CRASH | CatalogException: Catalog Error: Table with name fct_ctr_events does not exist! |
| `cmd.other.analyze_uplift_bad_method` | command analyze uplift | analyze uplift --method=bogus | OK_REFUSED | Invalid value: method must be two_model or s_learner |
| `cmd.other.analyze_uplift_negative_limit` | command analyze uplift | analyze uplift --limit=-5 | CRASH | CatalogException: Catalog Error: Table with name fct_uplift does not exist! |
| `cmd.other.analyze_uplift_sql_dataset` | command analyze uplift | analyze uplift --dataset=x' OR '1'='1 | OK_REFUSED | error: bad dataset name "x' OR '1'='1" |
| `cmd.other.analyze_uplift_sql_outcome` | command analyze uplift | analyze uplift --outcome=visit; DROP TABLE x | CRASH | CatalogException: Catalog Error: Table with name fct_uplift does not exist! |
| `cmd.other.build_empty` | command build | build | OK_HANDLED | skipped  staging/stg_conjura_mmm_channel.sql  (missing raw.conjura_mmm) |
| `cmd.other.fetch_bad_option` | command fetch | fetch {source} -o novalue | OK_REFUSED | Invalid value: expected key=value, got 'novalue' |
| `cmd.other.fetch_empty_key` | command fetch | fetch {source} -o =x | OK_REFUSED | Invalid value: expected key=value, got '=x' |
| `cmd.other.fetch_empty_name` | command fetch | fetch  | OK_REFUSED | error: unknown source ''; known: conjura_mmm, criteo_attribution, criteo_uplift, ga360_sample, ga4_sample, hf_reczoo, kuairec, la… |
| `cmd.other.fetch_traversal` | command fetch | fetch ../../x | OK_REFUSED | error: unknown source '../../x'; known: conjura_mmm, criteo_attribution, criteo_uplift, ga360_sample, ga4_sample, hf_reczoo, kuai… |
| `cmd.other.fetch_unknown` | command fetch | fetch no-such-source | OK_REFUSED | error: unknown source 'no-such-source'; known: conjura_mmm, criteo_attribution, criteo_uplift, ga360_sample, ga4_sample, hf_reczo… |
| `cmd.other.fetch_unknown_option` | command fetch | fetch {source} -o zzz=1 | OK_REFUSED | error: bad options for conjura_mmm: Source.__init__() got an unexpected keyword argument 'zzz' |
| `cmd.other.load_no_args` | command load | load | OK_REFUSED | Missing argument 'names'. |
| `cmd.other.load_nothing_landed` | command load | load {source} | OK_REFUSED | error: nothing landed for conjura_mmm; run `adperf fetch conjura_mmm` first |
| `cmd.other.load_unknown` | command load | load no-such-source | OK_REFUSED | error: unknown source 'no-such-source'; known: conjura_mmm, criteo_attribution, criteo_uplift, ga360_sample, ga4_sample, hf_reczo… |
| `cmd.other.query_divide_zero` | command query | query SELECT 1/0 | OK_HANDLED | double |
| `cmd.other.query_empty` | command query | query  | OK_HANDLED | ok |
| `cmd.other.query_long` | command query | query SELECT 1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1+1 | OK_REFUSED | error: Parser Error: Max expression depth limit of 1000 exceeded. Use "SET max_expression_depth TO x" to increase the maximum exp… |
| `cmd.other.query_max_rows_huge` | command query | query SELECT 1 --max-rows=99999999999999999999 | OK_REFUSED | error: to_box(): incompatible function arguments. The following argument types are supported: |
| `cmd.other.query_max_rows_negative` | command query | query SELECT 1 --max-rows=-5 | OK_REFUSED | error: to_box(): incompatible function arguments. The following argument types are supported: |
| `cmd.other.query_multi` | command query | query SELECT 1; SELECT 2 | OK_HANDLED | int32 |
| `cmd.other.query_syntax` | command query | query SELEC nothing | OK_REFUSED | error: Parser Error: syntax error at or near "SELEC" |
| `cmd.other.query_unknown_table` | command query | query SELECT * FROM nope | OK_REFUSED | error: Catalog Error: Table with name nope does not exist! |
| `cmd.other.secret_delete_traversal` | command secret delete | secret delete ../x | OK_REFUSED | error: unknown secret '../x'; known: ['meta-token'] |
| `cmd.other.secret_delete_unknown` | command secret delete | secret delete no-such-secret | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.other.secret_set_empty_name` | command secret set | secret set  | OK_REFUSED | error: unknown secret ''; known: ['meta-token'] |
| `cmd.other.secret_set_unknown` | command secret set | secret set no-such-secret | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.other.secret_status` | command secret status | secret status | OK_HANDLED | meta-token   set in the OS credential store (ends …ZDZD)  (Meta Graph API access token for the Ad Library (ads_archive). |
| `cmd.other.service_status_none` | command service status | service status | OK_REFUSED | no service is running |
| `cmd.other.service_stop_none` | command service stop | service stop | OK_HANDLED | no service is running |
| `cmd.other.service_unknown_subcommand` | command service bogus | service bogus | OK_REFUSED | No such command 'bogus'. |
| `cmd.reject.valid` | command recommend reject | a real recommendation | OK_HANDLED | r-4c4fe8fb2f  For "Camp c3", favour device desktop over device mobile (click rate 2.25% vs 1.41%).  [rejected] |
| `cmd.run.as_of.before_data` | command run | --as-of='1900-01-01' | OK_HANDLED | as of 1900-01-01   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged |
| `cmd.run.as_of.compact` | command run | --as-of='20260915' | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.run.as_of.empty` | command run | --as-of='' | OK_REFUSED | Invalid value for '--as-of': Value error, '' does not match the formats |
| `cmd.run.as_of.feb30` | command run | --as-of='2026-02-30' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-02-30' does not match the |
| `cmd.run.as_of.fullwidth` | command run | --as-of='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--as-of': Value error, '２０２６-０９-１５' does not |
| `cmd.run.as_of.future` | command run | --as-of='2099-01-01' | OK_HANDLED | as of 2099-01-01   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged |
| `cmd.run.as_of.month13` | command run | --as-of='2026-13-01' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-13-01' does not match the |
| `cmd.run.as_of.padded` | command run | --as-of=' 2026-09-15' | OK_REFUSED | Invalid value for '--as-of': Value error, ' 2026-09-15' does not match the |
| `cmd.run.as_of.recent` | command run | --as-of='{recent}' | OK_HANDLED | as of 2026-12-07   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged |
| `cmd.run.as_of.text` | command run | --as-of='not-a-date' | OK_REFUSED | Invalid value for '--as-of': Value error, 'not-a-date' does not match the |
| `cmd.run.as_of.tz_offset` | command run | --as-of='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.run.as_of.unpadded` | command run | --as-of='2026-9-5' | INCONSISTENT | accepted, should have been refused: as of 2026-09-05   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged [same … |
| `cmd.run.as_of.year_one` | command run | --as-of='0001-01-01' | OK_HANDLED | as of 0001-01-01   0 forecasts, 0 segment answers, 0 recommendation(s); 0 newly logged |
| `cmd.run.as_of.zero` | command run | --as-of='0000-00-00' | OK_REFUSED | Invalid value for '--as-of': Value error, '0000-00-00' does not match the |
| `cmd.run.as_of_twice` | command run | --as-of twice, second bad | OK_REFUSED | Invalid value for '--as-of': Value error, 'nope' does not match the formats |
| `cmd.run.extra_argument` | command run | an extra positional | OK_REFUSED | Got unexpected extra argument(s) (extra) |
| `cmd.run.show.arabic_digit` | command run | --show='٣' | INCONSISTENT | Invalid value for '--show': Input should be a valid integer, unable to [same input, different answers (command:refuses, service:a… |
| `cmd.run.show.empty` | command run | --show='' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.exponent` | command run | --show='1e3' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.float` | command run | --show='1.5' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.hex` | command run | --show='0x10' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.huge` | command run | --show='99999999999999999999' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.int32_over` | command run | --show='2147483648' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.leading_space` | command run | --show=' 5' | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.nan` | command run | --show='NaN' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.negative` | command run | --show='-1' | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.negative_zero` | command run | --show='-0' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.one` | command run | --show='1' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.plus_sign` | command run | --show='+5' | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.u32_over` | command run | --show='4294967296' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.underscore` | command run | --show='5_0' | SILENT | accepted, should have been refused: as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.show.word` | command run | --show='abc' | OK_REFUSED | Invalid value for '--show': Input should be a valid integer, unable to |
| `cmd.run.show.zero` | command run | --show='0' | OK_HANDLED | as of 2026-12-08   6 forecasts, 6 segment answers, 3 recommendation(s); 0 newly logged |
| `cmd.run.valid_json` | command run | --json on a seeded ledger | OK_HANDLED | {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"groups":[{"kind":"available", |
| `cmd.secret_set.stdin_ascii` | command secret set | stdin: ascii | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.secret_set.stdin_binary` | command secret set | stdin: binary | OK_REFUSED | error: 'utf-8' codec can't decode byte 0x80 in position 128: invalid start byte |
| `cmd.secret_set.stdin_empty` | command secret set | stdin: empty | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.secret_set.stdin_huge` | command secret set | stdin: huge | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.secret_set.stdin_nul` | command secret set | stdin: nul | OK_REFUSED | error: unknown secret 'no-such-secret'; known: ['meta-token'] |
| `cmd.served.note_501_through_service` | command recommend approve | a 501-character note, command talking to a running service | SILENT | accepted, should have been refused: r-ab22d0490e  For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.… |
| `cmd.sources_list` | command sources list | no arguments | OK_HANDLED | conjura_mmm            public_api      delivery_cost |
| `cmd.track-record.as_of.before_data` | command track-record | --as-of='1900-01-01' | OK_HANDLED | no forecast has been scored yet |
| `cmd.track-record.as_of.compact` | command track-record | --as-of='20260915' | INCONSISTENT | Invalid value for '--as-of': Value error, '20260915' does not match the [same input, different answers (command:refuses, service:… |
| `cmd.track-record.as_of.empty` | command track-record | --as-of='' | OK_REFUSED | Invalid value for '--as-of': Value error, '' does not match the formats |
| `cmd.track-record.as_of.feb30` | command track-record | --as-of='2026-02-30' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-02-30' does not match the |
| `cmd.track-record.as_of.fullwidth` | command track-record | --as-of='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--as-of': Value error, '２０２６-０９-１５' does not |
| `cmd.track-record.as_of.future` | command track-record | --as-of='2099-01-01' | OK_HANDLED | no forecast has been scored yet |
| `cmd.track-record.as_of.month13` | command track-record | --as-of='2026-13-01' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-13-01' does not match the |
| `cmd.track-record.as_of.padded` | command track-record | --as-of=' 2026-09-15' | OK_REFUSED | Invalid value for '--as-of': Value error, ' 2026-09-15' does not match the |
| `cmd.track-record.as_of.recent` | command track-record | --as-of='{recent}' | OK_HANDLED | no forecast has been scored yet |
| `cmd.track-record.as_of.text` | command track-record | --as-of='not-a-date' | OK_REFUSED | Invalid value for '--as-of': Value error, 'not-a-date' does not match the |
| `cmd.track-record.as_of.tz_offset` | command track-record | --as-of='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--as-of': Value error, '2026-09-15T00:00:00+14:00' does |
| `cmd.track-record.as_of.unpadded` | command track-record | --as-of='2026-9-5' | INCONSISTENT | accepted, should have been refused: no forecast has been scored yet [same input, different answers (command:accepts, service:refu… |
| `cmd.track-record.as_of.year_one` | command track-record | --as-of='0001-01-01' | OK_HANDLED | no forecast has been scored yet |
| `cmd.track-record.as_of.zero` | command track-record | --as-of='0000-00-00' | OK_REFUSED | Invalid value for '--as-of': Value error, '0000-00-00' does not match the |
| `cmd.track-record.valid_json` | command track-record | --json on a seeded ledger | OK_HANDLED | {"contract":"1.9.0","command":"track-record","as_of":"2026-12-08","data":{"by_made_at":{"kind":"nothing_scored","say":{" |
| `cmd.unknown_command` | command (root) | an unknown command | OK_REFUSED | No such command 'frobnicate'. |
| `cmd.unknown_option` | command run | an unknown option | OK_REFUSED | No such option: --nope |
| `cmd.upload.currency.digits` | command ingest upload | --currency='123' | SILENT | accepted, should have been refused: upload 64cb8b6a  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.empty` | command ingest upload | --currency='' | OK_HANDLED | upload 81ac8f9b  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.long` | command ingest upload | --currency='UUUUUUUUUUUUUUUUUUUUUUUUUUUUUU' | SILENT | accepted, should have been refused: upload 397c0b03  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.lower` | command ingest upload | --currency='usd' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.rtl` | command ingest upload | --currency='\u202eUSD' | SILENT | accepted, should have been refused: upload 329a22cc  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.sql` | command ingest upload | --currency="USD'; DROP TABLE x;--" | SILENT | accepted, should have been refused: upload 45892106  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.symbol` | command ingest upload | --currency='€' | SILENT | accepted, should have been refused: upload 71e1e074  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.unknown_code` | command ingest upload | --currency='ZZZ' | OK_HANDLED | upload b9ff2c22  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.usd` | command ingest upload | --currency='USD' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.currency.words` | command ingest upload | --currency='US DOLLAR' | SILENT | accepted, should have been refused: upload 4cde6558  known 2026-12-08  breakdown: device |
| `cmd.upload.dimension.custom_name` | command ingest upload | --dimension='x_foo=device' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.dimension.empty_header` | command ingest upload | --dimension='device=' | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.dimension.empty_name` | command ingest upload | --dimension='=x' | OK_REFUSED | Invalid value: expected key=value, got '=x' |
| `cmd.upload.dimension.equals_in_header` | command ingest upload | --dimension='device=a=b' | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.dimension.missing_header` | command ingest upload | --dimension='age=Age' | SILENT | accepted, should have been refused: upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.dimension.no_equals` | command ingest upload | --dimension='bad' | OK_REFUSED | Invalid value: expected key=value, got 'bad' |
| `cmd.upload.dimension.unknown_name` | command ingest upload | --dimension='unknown=device' | OK_REFUSED | error: 1 validation error for PlatformMapping |
| `cmd.upload.dimension.upper_name` | command ingest upload | --dimension='DEVICE=device' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.file_directory` | command ingest upload | a directory | OK_REFUSED | Invalid value for 'file': file |
| `cmd.upload.file_missing` | command ingest upload | a file that is not there | OK_REFUSED | Invalid value for 'file': file 'no-such-file.csv' does not exist. |
| `cmd.upload.json_no_yes` | command ingest upload | --json without --yes | OK_HANDLED | {"contract":"1.9.0","command":"upload.preview","as_of":"2026-12-08","data":{"upload_id":"02ee21d893883254","file":"previ |
| `cmd.upload.known_at.before_data` | command ingest upload | --known-at='1900-01-01' | SILENT | accepted, should have been refused: upload 831c43d0  known 1900-01-01  breakdown: device |
| `cmd.upload.known_at.compact` | command ingest upload | --known-at='20260915' | INCONSISTENT | Invalid value for '--known-at': Value error, '20260915' does not match the [same input, different answers (command:refuses, servi… |
| `cmd.upload.known_at.empty` | command ingest upload | --known-at='' | OK_REFUSED | Invalid value for '--known-at': Value error, '' does not match the formats |
| `cmd.upload.known_at.feb30` | command ingest upload | --known-at='2026-02-30' | OK_REFUSED | Invalid value for '--known-at': Value error, '2026-02-30' does not match |
| `cmd.upload.known_at.fullwidth` | command ingest upload | --known-at='２０２６-０９-１５' | OK_REFUSED | Invalid value for '--known-at': Value error, '２０２６-０９-１５' does not |
| `cmd.upload.known_at.future` | command ingest upload | --known-at='2099-01-01' | SILENT | accepted, should have been refused: upload 7e13a416  known 2099-01-01  breakdown: device |
| `cmd.upload.known_at.month13` | command ingest upload | --known-at='2026-13-01' | OK_REFUSED | Invalid value for '--known-at': Value error, '2026-13-01' does not match |
| `cmd.upload.known_at.padded` | command ingest upload | --known-at=' 2026-09-15' | OK_REFUSED | Invalid value for '--known-at': Value error, ' 2026-09-15' does not match |
| `cmd.upload.known_at.recent` | command ingest upload | --known-at='{recent}' | OK_HANDLED | upload 2e7d84e8  known 2026-12-07  breakdown: device |
| `cmd.upload.known_at.text` | command ingest upload | --known-at='not-a-date' | OK_REFUSED | Invalid value for '--known-at': Value error, 'not-a-date' does not match |
| `cmd.upload.known_at.tz_offset` | command ingest upload | --known-at='2026-09-15T00:00:00+14:00' | OK_REFUSED | Invalid value for '--known-at': Value error, '2026-09-15T00:00:00+14:00' |
| `cmd.upload.known_at.unpadded` | command ingest upload | --known-at='2026-9-5' | INCONSISTENT | accepted, should have been refused: upload ccd33e62  known 2026-09-05  breakdown: device [same input, different answers (command:… |
| `cmd.upload.known_at.year_one` | command ingest upload | --known-at='0001-01-01' | SILENT | accepted, should have been refused: upload bce560ac  known 0001-01-01  breakdown: device |
| `cmd.upload.known_at.zero` | command ingest upload | --known-at='0000-00-00' | OK_REFUSED | Invalid value for '--known-at': Value error, '0000-00-00' does not match |
| `cmd.upload.mapping.alias_in_list` | command ingest upload | mapping file: alias in list | OK_REFUSED | error: 2 validation errors for PlatformMapping |
| `cmd.upload.mapping.anchor_bomb` | command ingest upload | mapping file: anchor bomb | OK_REFUSED | error: 9 validation errors for PlatformMapping |
| `cmd.upload.mapping.binary` | command ingest upload | mapping file: binary | OK_REFUSED | error: 'utf-8' codec can't decode byte 0x80 in position 128: invalid start byte |
| `cmd.upload.mapping.columns_not_dict` | command ingest upload | mapping file: columns not dict | OK_REFUSED | error: 1 validation error for PlatformMapping |
| `cmd.upload.mapping.empty_yaml` | command ingest upload | mapping file: empty yaml | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a |
| `cmd.upload.mapping.missing` | command ingest upload | mapping file: missing | CRASH | FileNotFoundError: [Errno 2] No such file or directory: |
| `cmd.upload.mapping.no_columns` | command ingest upload | mapping file: no columns | OK_REFUSED | error: 1 validation error for PlatformMapping |
| `cmd.upload.mapping.python_object_tag` | command ingest upload | mapping file: python object tag | CRASH | ConstructorError: could not determine a constructor for the tag |
| `cmd.upload.mapping.tabs_in_yaml` | command ingest upload | mapping file: tabs in yaml | CRASH | ScannerError: while scanning for the next token |
| `cmd.upload.mapping.unknown_target` | command ingest upload | mapping file: unknown target | OK_REFUSED | error: 1 validation error for PlatformMapping |
| `cmd.upload.mapping.utf16_yaml` | command ingest upload | mapping file: utf16 yaml | OK_REFUSED | error: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte |
| `cmd.upload.mapping.valid` | command ingest upload | mapping file: valid | OK_HANDLED | upload 4510fa40  known 2026-12-08  breakdown: device |
| `cmd.upload.mapping.yaml_list` | command ingest upload | mapping file: yaml list | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a |
| `cmd.upload.mapping.yaml_scalar` | command ingest upload | mapping file: yaml scalar | CRASH | TypeError: adperf.mapping.PlatformMapping() argument after ** must be a |
| `cmd.upload.no_yes` | command ingest upload | no --yes and no terminal | OK_REFUSED | not written: add --yes to write |
| `cmd.upload.platform.auto` | command ingest upload | --platform='auto' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.platform.bogus` | command ingest upload | --platform='bogus' | OK_REFUSED | error: unknown platform 'bogus'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `cmd.upload.platform.empty` | command ingest upload | --platform='' | INCONSISTENT | error: unknown platform ''; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') [same input, different answers (com… |
| `cmd.upload.platform.generic` | command ingest upload | --platform='generic' | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.upload.platform.long` | command ingest upload | --platform='pppppppppppppppppppppppppppppp' | OK_REFUSED | error: unknown platform 'pppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppp… |
| `cmd.upload.platform.rtl` | command ingest upload | --platform='\u202emeta' | OK_REFUSED | error: unknown platform '\u202emeta'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `cmd.upload.platform.traversal` | command ingest upload | --platform='../../x' | OK_REFUSED | error: unknown platform '../../x'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `cmd.upload.platform.wrong_case` | command ingest upload | --platform='META' | OK_REFUSED | error: unknown platform 'META'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `cmd.upload.valid` | command ingest upload | a clean file | OK_HANDLED | upload 02ee21d8  known 2026-12-08  breakdown: device |
| `cmd.version.json` | command version | --json | OK_HANDLED | {"contract":"1.9.0","command":"version","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","analyses":[{"n |
| `config.dotenv.bad_line` | env ADPERF_* | .env file: bad line | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd430\data |
| `config.dotenv.binary` | env ADPERF_* | .env file: binary | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: |
| `config.dotenv.bom` | env ADPERF_* | .env file: bom | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd432\data |
| `config.dotenv.invalid_utf8` | env ADPERF_* | .env file: invalid utf8 | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 16: |
| `config.dotenv.override_dir` | env ADPERF_* | .env file: override dir | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd431\data |
| `config.init.backoff_max_below_base` | env ADPERF_* | ADPERF_BACKOFF_BASE='100', ADPERF_BACKOFF_MAX='1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd405\data |
| `config.init.backoff_negative` | env ADPERF_* | ADPERF_BACKOFF_BASE='-1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd404\data |
| `config.init.cache_ttl_negative` | env ADPERF_* | ADPERF_CACHE_TTL_HOURS='-1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd406\data |
| `config.init.contact_crlf` | env ADPERF_* | ADPERF_CONTACT='a@b\r\nX-Evil: 1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd424\data |
| `config.init.data_dir_empty` | env ADPERF_* | ADPERF_DATA_DIR='' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd412 |
| `config.init.data_dir_invalid_chars` | env ADPERF_* | ADPERF_DATA_DIR='a<b>c\|d' | CRASH | OSError: [WinError 123] The filename, directory name, or volume label syntax is |
| `config.init.data_dir_is_file` | env ADPERF_* | ADPERF_DATA_DIR='{file}' | CRASH | FileExistsError: [WinError 183] Cannot create a file when that file already |
| `config.init.data_dir_long_path` | env ADPERF_* | ADPERF_DATA_DIR='{base}/ddddddddddddddddddddddd' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd418\dddddddddddddddddddddddddddddddddddddddddddddd |
| `config.init.data_dir_reserved_name` | env ADPERF_* | ADPERF_DATA_DIR='CON' | CRASH | NotADirectoryError: [WinError 267] The directory name is invalid: 'CON' |
| `config.init.data_dir_space` | env ADPERF_* | ADPERF_DATA_DIR=' ' | CRASH | FileNotFoundError: [WinError 3] The system cannot find the path specified: ' ' |
| `config.init.data_dir_traversal` | env ADPERF_* | ADPERF_DATA_DIR='{base}/../../../outside-sweep' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\outside-sweep |
| `config.init.data_dir_unicode` | env ADPERF_* | ADPERF_DATA_DIR='{base}/データ/دیتا' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd417\データ\دیتا |
| `config.init.gcp_project_empty` | env ADPERF_* | ADPERF_GCP_PROJECT='' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd427\data |
| `config.init.http_timeout_nan` | env ADPERF_* | ADPERF_HTTP_TIMEOUT='nan' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd403\data |
| `config.init.http_timeout_negative` | env ADPERF_* | ADPERF_HTTP_TIMEOUT='-1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd402\data |
| `config.init.idle_inf` | env ADPERF_* | ADPERF_SERVICE_IDLE_SECONDS='inf' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd397\data |
| `config.init.idle_nan` | env ADPERF_* | ADPERF_SERVICE_IDLE_SECONDS='nan' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.idle_negative` | env ADPERF_* | ADPERF_SERVICE_IDLE_SECONDS='-5' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.idle_word` | env ADPERF_* | ADPERF_SERVICE_IDLE_SECONDS='soon' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.ledger_path_is_dir` | env ADPERF_* | ADPERF_LEDGER_PATH='{base}' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd420\data |
| `config.init.ledger_under_file` | env ADPERF_* | ADPERF_LEDGER_PATH='{file}/ledger.duckdb' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd421\data |
| `config.init.origins_empty_string` | env ADPERF_* | ADPERF_SERVICE_ORIGINS='' | CRASH | SettingsError: error parsing value for field "service_origins" from source |
| `config.init.origins_not_json` | env ADPERF_* | ADPERF_SERVICE_ORIGINS='http://a.example' | CRASH | SettingsError: error parsing value for field "service_origins" from source |
| `config.init.origins_numbers` | env ADPERF_* | ADPERF_SERVICE_ORIGINS='[1, 2]' | CRASH | ValidationError: 2 validation errors for Settings |
| `config.init.origins_valid` | env ADPERF_* | ADPERF_SERVICE_ORIGINS='["http://localhost:1420"]' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd411\data |
| `config.init.origins_wildcard` | env ADPERF_* | ADPERF_SERVICE_ORIGINS='["*"]' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd408\data |
| `config.init.rate_burst_zero` | env ADPERF_* | ADPERF_RATE_LIMIT_BURST='0' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.rate_limit_negative` | env ADPERF_* | ADPERF_RATE_LIMIT_PER_SEC='-1' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.rate_limit_word` | env ADPERF_* | ADPERF_RATE_LIMIT_PER_SEC='fast' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.rate_limit_zero` | env ADPERF_* | ADPERF_RATE_LIMIT_PER_SEC='0' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.retries_huge` | env ADPERF_* | ADPERF_MAX_RETRIES='99999999999999999999' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd401\data |
| `config.init.retries_negative` | env ADPERF_* | ADPERF_MAX_RETRIES='-1' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.retries_word` | env ADPERF_* | ADPERF_MAX_RETRIES='many' | CRASH | ValidationError: 1 validation error for Settings |
| `config.init.service_dir_is_file` | env ADPERF_* | ADPERF_SERVICE_DIR='{file}' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd423\data |
| `config.init.unknown_variable` | env ADPERF_* | ADPERF_NOT_A_SETTING='1' | OK_HANDLED | data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd426\data |
| `config.init.user_agent_crlf` | env ADPERF_* | ADPERF_USER_AGENT='agent\r\nX-Evil: 1' | SILENT | accepted, should have been refused: data dir:  C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\cmd425\data |
| `config.init.warehouse_path_is_dir` | env ADPERF_* | ADPERF_WAREHOUSE_PATH='{base}' | CRASH | IOException: IO Error: Cannot open file |
| `file.command.cr_only_lines` | command ingest upload | CR-only line endings | CRASH | Error: new-line character seen in unquoted field - do you need to open the file |
| `file.command.ddmm_dates` | command ingest upload | dd/mm/yyyy dates, days 1 to 20 | SILENT | accepted, should have been refused: upload e9e5a7cb  known 2026-12-08  breakdown: total |
| `file.command.empty_file` | command ingest upload | zero bytes | OK_REFUSED | error: no header row matched the generic mapping |
| `file.command.exact_duplicate_rows` | command ingest upload | every row twice | OK_REFUSED | upload 663bd3b1  known 2026-12-08  breakdown: total |
| `file.command.future_dates` | command ingest upload | days in 2099 | OK_HANDLED | upload 34e1a75f  known 2026-12-08  breakdown: total |
| `file.command.header_only` | command ingest upload | header and no rows | CRASH | KeyError: 'date' |
| `file.command.latin1_with_utf8_bom` | command ingest upload | Latin-1 bytes behind a UTF-8 BOM, campaign name Café | SILENT | valid input refused: error: export has no recognisable date column; export with a daily breakdown |
| `file.command.random_binary` | command ingest upload | 4 KiB of seeded random bytes | CRASH | Error: new-line character seen in unquoted field - do you need to open the file |
| `file.command.spend_1e308` | command ingest upload | spend of 1e308 on every row | OK_HANDLED | upload 33317c81  known 2026-12-08  breakdown: total |
| `file.command.spend_european` | command ingest upload | spend written 1.234,50 (European) | OK_HANDLED | upload 8a53516c  known 2026-12-08  breakdown: total |
| `file.command.spend_inf` | command ingest upload | spend written as inf | OK_HANDLED | upload 51312664  known 2026-12-08  breakdown: total |
| `file.command.utf16le_bom` | command ingest upload | UTF-16 LE with BOM | OK_HANDLED | upload c2653c7b  known 2026-12-08  breakdown: total |
| `file.random.random_7_0` | upload reader | seeded random text, case 0 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_1` | upload reader | seeded random text, case 1 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_10` | upload reader | seeded random text, case 10 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_100` | upload reader | seeded random text, case 100 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_101` | upload reader | seeded random text, case 101 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_102` | upload reader | seeded random text, case 102 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_103` | upload reader | seeded random text, case 103 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_104` | upload reader | seeded random text, case 104 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_105` | upload reader | seeded random text, case 105 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_106` | upload reader | seeded random text, case 106 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_107` | upload reader | seeded random text, case 107 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_108` | upload reader | seeded random text, case 108 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_109` | upload reader | seeded random text, case 109 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_11` | upload reader | seeded random text, case 11 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_110` | upload reader | seeded random text, case 110 | OK_REFUSED | file702-random_7_110.csv: no dated rows after mapping |
| `file.random.random_7_111` | upload reader | seeded random text, case 111 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_112` | upload reader | seeded random text, case 112 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_113` | upload reader | seeded random text, case 113 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_114` | upload reader | seeded random text, case 114 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_115` | upload reader | seeded random text, case 115 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_116` | upload reader | seeded random text, case 116 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_117` | upload reader | seeded random text, case 117 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_118` | upload reader | seeded random text, case 118 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_119` | upload reader | seeded random text, case 119 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_12` | upload reader | seeded random text, case 12 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_120` | upload reader | seeded random text, case 120 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_121` | upload reader | seeded random text, case 121 | CRASH | KeyError: 'date' at mapping.py:286 |
| `file.random.random_7_122` | upload reader | seeded random text, case 122 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_123` | upload reader | seeded random text, case 123 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_124` | upload reader | seeded random text, case 124 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_125` | upload reader | seeded random text, case 125 | OK_REFUSED | file718-random_7_125.csv: no dated rows after mapping |
| `file.random.random_7_126` | upload reader | seeded random text, case 126 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_127` | upload reader | seeded random text, case 127 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_128` | upload reader | seeded random text, case 128 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_129` | upload reader | seeded random text, case 129 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_13` | upload reader | seeded random text, case 13 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_130` | upload reader | seeded random text, case 130 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_131` | upload reader | seeded random text, case 131 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_132` | upload reader | seeded random text, case 132 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_133` | upload reader | seeded random text, case 133 | OK_REFUSED | file726-random_7_133.csv: no dated rows after mapping |
| `file.random.random_7_134` | upload reader | seeded random text, case 134 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_135` | upload reader | seeded random text, case 135 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_136` | upload reader | seeded random text, case 136 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_137` | upload reader | seeded random text, case 137 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_138` | upload reader | seeded random text, case 138 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_139` | upload reader | seeded random text, case 139 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_14` | upload reader | seeded random text, case 14 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_140` | upload reader | seeded random text, case 140 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_141` | upload reader | seeded random text, case 141 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_142` | upload reader | seeded random text, case 142 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_143` | upload reader | seeded random text, case 143 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_144` | upload reader | seeded random text, case 144 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_145` | upload reader | seeded random text, case 145 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_146` | upload reader | seeded random text, case 146 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_147` | upload reader | seeded random text, case 147 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_148` | upload reader | seeded random text, case 148 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_149` | upload reader | seeded random text, case 149 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_15` | upload reader | seeded random text, case 15 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_150` | upload reader | seeded random text, case 150 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_151` | upload reader | seeded random text, case 151 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_152` | upload reader | seeded random text, case 152 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_153` | upload reader | seeded random text, case 153 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_154` | upload reader | seeded random text, case 154 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_155` | upload reader | seeded random text, case 155 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_156` | upload reader | seeded random text, case 156 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_157` | upload reader | seeded random text, case 157 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_158` | upload reader | seeded random text, case 158 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_159` | upload reader | seeded random text, case 159 | OK_REFUSED | file752-random_7_159.csv: no dated rows after mapping |
| `file.random.random_7_16` | upload reader | seeded random text, case 16 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_160` | upload reader | seeded random text, case 160 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_161` | upload reader | seeded random text, case 161 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_162` | upload reader | seeded random text, case 162 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_163` | upload reader | seeded random text, case 163 | OK_REFUSED | file756-random_7_163.csv: no dated rows after mapping |
| `file.random.random_7_164` | upload reader | seeded random text, case 164 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_165` | upload reader | seeded random text, case 165 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_166` | upload reader | seeded random text, case 166 | OK_REFUSED | file759-random_7_166.csv: no dated rows after mapping |
| `file.random.random_7_167` | upload reader | seeded random text, case 167 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_168` | upload reader | seeded random text, case 168 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_169` | upload reader | seeded random text, case 169 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_17` | upload reader | seeded random text, case 17 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_170` | upload reader | seeded random text, case 170 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_171` | upload reader | seeded random text, case 171 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_172` | upload reader | seeded random text, case 172 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_173` | upload reader | seeded random text, case 173 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_174` | upload reader | seeded random text, case 174 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_175` | upload reader | seeded random text, case 175 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_176` | upload reader | seeded random text, case 176 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_177` | upload reader | seeded random text, case 177 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_178` | upload reader | seeded random text, case 178 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_179` | upload reader | seeded random text, case 179 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_18` | upload reader | seeded random text, case 18 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_180` | upload reader | seeded random text, case 180 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_181` | upload reader | seeded random text, case 181 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_182` | upload reader | seeded random text, case 182 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_183` | upload reader | seeded random text, case 183 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_184` | upload reader | seeded random text, case 184 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_185` | upload reader | seeded random text, case 185 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_186` | upload reader | seeded random text, case 186 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_187` | upload reader | seeded random text, case 187 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_188` | upload reader | seeded random text, case 188 | OK_REFUSED | file781-random_7_188.csv: no dated rows after mapping |
| `file.random.random_7_189` | upload reader | seeded random text, case 189 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_19` | upload reader | seeded random text, case 19 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_190` | upload reader | seeded random text, case 190 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_191` | upload reader | seeded random text, case 191 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_192` | upload reader | seeded random text, case 192 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_193` | upload reader | seeded random text, case 193 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_194` | upload reader | seeded random text, case 194 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_195` | upload reader | seeded random text, case 195 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_196` | upload reader | seeded random text, case 196 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_197` | upload reader | seeded random text, case 197 | CRASH | KeyError: 'date' at mapping.py:286 |
| `file.random.random_7_198` | upload reader | seeded random text, case 198 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_199` | upload reader | seeded random text, case 199 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_2` | upload reader | seeded random text, case 2 | OK_REFUSED | file595-random_7_2.csv: no dated rows after mapping |
| `file.random.random_7_20` | upload reader | seeded random text, case 20 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_21` | upload reader | seeded random text, case 21 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_22` | upload reader | seeded random text, case 22 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_23` | upload reader | seeded random text, case 23 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_24` | upload reader | seeded random text, case 24 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_25` | upload reader | seeded random text, case 25 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_26` | upload reader | seeded random text, case 26 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_27` | upload reader | seeded random text, case 27 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_28` | upload reader | seeded random text, case 28 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_29` | upload reader | seeded random text, case 29 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_3` | upload reader | seeded random text, case 3 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_30` | upload reader | seeded random text, case 30 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_31` | upload reader | seeded random text, case 31 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_32` | upload reader | seeded random text, case 32 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_33` | upload reader | seeded random text, case 33 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_34` | upload reader | seeded random text, case 34 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_35` | upload reader | seeded random text, case 35 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_36` | upload reader | seeded random text, case 36 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_37` | upload reader | seeded random text, case 37 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_38` | upload reader | seeded random text, case 38 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_39` | upload reader | seeded random text, case 39 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_4` | upload reader | seeded random text, case 4 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_40` | upload reader | seeded random text, case 40 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_41` | upload reader | seeded random text, case 41 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_42` | upload reader | seeded random text, case 42 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_43` | upload reader | seeded random text, case 43 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_44` | upload reader | seeded random text, case 44 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_45` | upload reader | seeded random text, case 45 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_46` | upload reader | seeded random text, case 46 | OK_REFUSED | file639-random_7_46.csv: no dated rows after mapping |
| `file.random.random_7_47` | upload reader | seeded random text, case 47 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_48` | upload reader | seeded random text, case 48 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_49` | upload reader | seeded random text, case 49 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_5` | upload reader | seeded random text, case 5 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_50` | upload reader | seeded random text, case 50 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_51` | upload reader | seeded random text, case 51 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_52` | upload reader | seeded random text, case 52 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_53` | upload reader | seeded random text, case 53 | CRASH | KeyError: 'date' at mapping.py:286 |
| `file.random.random_7_54` | upload reader | seeded random text, case 54 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_55` | upload reader | seeded random text, case 55 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_56` | upload reader | seeded random text, case 56 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_57` | upload reader | seeded random text, case 57 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_58` | upload reader | seeded random text, case 58 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_59` | upload reader | seeded random text, case 59 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_6` | upload reader | seeded random text, case 6 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_60` | upload reader | seeded random text, case 60 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_61` | upload reader | seeded random text, case 61 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_62` | upload reader | seeded random text, case 62 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_63` | upload reader | seeded random text, case 63 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_64` | upload reader | seeded random text, case 64 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_65` | upload reader | seeded random text, case 65 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_66` | upload reader | seeded random text, case 66 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_67` | upload reader | seeded random text, case 67 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_68` | upload reader | seeded random text, case 68 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_69` | upload reader | seeded random text, case 69 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_7` | upload reader | seeded random text, case 7 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_70` | upload reader | seeded random text, case 70 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_71` | upload reader | seeded random text, case 71 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_72` | upload reader | seeded random text, case 72 | OK_REFUSED | file665-random_7_72.csv: no dated rows after mapping |
| `file.random.random_7_73` | upload reader | seeded random text, case 73 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_74` | upload reader | seeded random text, case 74 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_75` | upload reader | seeded random text, case 75 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_76` | upload reader | seeded random text, case 76 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_77` | upload reader | seeded random text, case 77 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_78` | upload reader | seeded random text, case 78 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_79` | upload reader | seeded random text, case 79 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_8` | upload reader | seeded random text, case 8 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_80` | upload reader | seeded random text, case 80 | OK_REFUSED | file673-random_7_80.csv: no dated rows after mapping |
| `file.random.random_7_81` | upload reader | seeded random text, case 81 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_82` | upload reader | seeded random text, case 82 | OK_REFUSED | file675-random_7_82.csv: no dated rows after mapping |
| `file.random.random_7_83` | upload reader | seeded random text, case 83 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_84` | upload reader | seeded random text, case 84 | OK_REFUSED | file677-random_7_84.csv: no dated rows after mapping |
| `file.random.random_7_85` | upload reader | seeded random text, case 85 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_86` | upload reader | seeded random text, case 86 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_87` | upload reader | seeded random text, case 87 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_88` | upload reader | seeded random text, case 88 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_89` | upload reader | seeded random text, case 89 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_9` | upload reader | seeded random text, case 9 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_90` | upload reader | seeded random text, case 90 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_91` | upload reader | seeded random text, case 91 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_92` | upload reader | seeded random text, case 92 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_93` | upload reader | seeded random text, case 93 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_94` | upload reader | seeded random text, case 94 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_95` | upload reader | seeded random text, case 95 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_96` | upload reader | seeded random text, case 96 | OK_REFUSED | file689-random_7_96.csv: no dated rows after mapping |
| `file.random.random_7_97` | upload reader | seeded random text, case 97 | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.random.random_7_98` | upload reader | seeded random text, case 98 | OK_REFUSED | no header row matched the generic mapping |
| `file.random.random_7_99` | upload reader | seeded random text, case 99 | OK_REFUSED | file692-random_7_99.csv: no dated rows after mapping |
| `file.reader.ancient_dates` | upload reader | days in 1900 | SILENT | accepted 10 rows with no warning |
| `file.reader.big_generated` | upload reader | a generated file of ABNORMAL_BIG_MB megabytes | OK_HANDLED | 1260000 rows |
| `file.reader.bom_only` | upload reader | a UTF-8 BOM and nothing else | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.clicks_exceed_impressions` | upload reader | clicks above impressions | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.reader.conflicting_platform_headers` | upload reader | Meta and Google headers mixed | OK_HANDLED | 10 rows |
| `file.reader.cp932_japanese` | upload reader | Shift-JIS export with Japanese headers | SILENT | campaign_name read as [], expected '広告' |
| `file.reader.cr_only_lines` | upload reader | CR-only line endings | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.reader.crlf_lines` | upload reader | CRLF line endings | OK_HANDLED | 10 rows |
| `file.reader.currency_words` | upload reader | currency column says dollars | SILENT | accepted 10 rows with no warning |
| `file.reader.date_column_blank` | upload reader | date column empty | OK_REFUSED | file481-date_column_blank.csv: no dated rows after mapping |
| `file.reader.datetime_dates` | upload reader | dates with a time of day | OK_HANDLED | 10 rows |
| `file.reader.ddmm_dates` | upload reader | dd/mm/yyyy dates, days 1 to 20 | SILENT | accepted, should have been refused: 12 rows, issues ['dropped_rows'] |
| `file.reader.duplicate_header_spend` | upload reader | two spend columns with different values | SILENT | accepted 10 rows with no warning |
| `file.reader.emoji_name` | upload reader | campaign name with an emoji | OK_HANDLED | 10 rows |
| `file.reader.empty_file` | upload reader | zero bytes | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.exact_duplicate_rows` | upload reader | every row twice | OK_REFUSED | preview is blocked: unmapped_breakdown |
| `file.reader.excel_serial_dates` | upload reader | dates as Excel serial numbers | OK_REFUSED | file478-excel_serial_dates.csv: no dated rows after mapping |
| `file.reader.formula_in_name` | upload reader | campaign name starting with = | SILENT | accepted 10 rows with no warning |
| `file.reader.fractional_counts` | upload reader | impressions 1000.7 | SILENT | accepted 10 rows with no warning |
| `file.reader.future_dates` | upload reader | days in 2099 | SILENT | accepted 10 rows with no warning |
| `file.reader.header_after_14_lines` | upload reader | header on line 15 | OK_HANDLED | 10 rows |
| `file.reader.header_after_20_lines` | upload reader | header on line 21 | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.header_only` | upload reader | header and no rows | CRASH | KeyError: 'date' at mapping.py:286 |
| `file.reader.html_page` | upload reader | an HTML error page saved as the export | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.huge_conversions` | upload reader | impressions 1e20 | SILENT | accepted 10 rows with no warning |
| `file.reader.invalid_utf8_cell` | upload reader | a truncated multibyte sequence in one cell | OK_HANDLED | 10 rows |
| `file.reader.json_document` | upload reader | JSON in place of CSV | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.latin1_plain` | upload reader | Latin-1 with no BOM, campaign name Café | OK_HANDLED | 10 rows |
| `file.reader.latin1_with_utf8_bom` | upload reader | Latin-1 bytes behind a UTF-8 BOM, campaign name Café | SILENT | valid input refused: export has no recognisable date column; export with a daily breakdown |
| `file.reader.long_rows` | upload reader | rows with extra cells | OK_HANDLED | 10 rows |
| `file.reader.many_columns` | upload reader | 5000 extra columns | OK_HANDLED | 10 rows, issues ['unknown_headers'] |
| `file.reader.many_rows_100k` | upload reader | 100,000 rows | OK_HANDLED | 100000 rows |
| `file.reader.meta_headers_as_google` | upload reader | Meta headers uploaded as google_ads | SILENT | accepted 10 rows with no warning |
| `file.reader.meta_headers_auto` | upload reader | Meta headers, platform auto | OK_HANDLED | 10 rows |
| `file.reader.mixed_currencies` | upload reader | USD and EUR rows | OK_HANDLED | 10 rows, issues ['mixed_currency'] |
| `file.reader.mixed_line_endings` | upload reader | CR, LF and CRLF in one file | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.reader.name_1mb` | upload reader | a 1 MB campaign name | CRASH | Error: field larger than field limit (131072) at mapping.py:161 |
| `file.reader.name_starts_total` | upload reader | first column is a campaign named Totally Spies | SILENT | valid input refused: file490-name_starts_total.csv: no dated rows after mapping |
| `file.reader.negative_impressions` | upload reader | impressions of -100 | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.reader.negative_spend` | upload reader | spend of -5 | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.reader.nul_bytes` | upload reader | a thousand NUL bytes | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.nul_in_name` | upload reader | campaign name with a NUL | SILENT | accepted 10 rows with no warning |
| `file.reader.png_header` | upload reader | PNG signature plus noise | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.reader.quoted_newline` | upload reader | a quoted campaign name with a line break | OK_HANDLED | 10 rows |
| `file.reader.random_binary` | upload reader | 4 KiB of seeded random bytes | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.reader.repeated_header_midfile` | upload reader | header repeated after row 5 | OK_HANDLED | 10 rows, issues ['dropped_rows', 'unparsed_numbers'] |
| `file.reader.rtl_override_name` | upload reader | campaign name with an RTL override | OK_HANDLED | 10 rows |
| `file.reader.semicolon_delimited` | upload reader | semicolon-separated file | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.short_rows` | upload reader | rows missing trailing cells | OK_HANDLED | 10 rows |
| `file.reader.single_column` | upload reader | a date column and nothing else | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.single_row` | upload reader | one data row | OK_HANDLED | 1 rows |
| `file.reader.spend_1e308` | upload reader | spend of 1e308 on every row | SILENT | accepted 10 rows with no warning |
| `file.reader.spend_all_na` | upload reader | spend n/a on every row | OK_HANDLED | 10 rows |
| `file.reader.spend_european` | upload reader | spend written 1.234,50 (European) | SILENT | spend read as 12.345, expected 12345.0 |
| `file.reader.spend_inf` | upload reader | spend written as inf | SILENT | accepted 10 rows with no warning |
| `file.reader.spend_nan` | upload reader | spend written as nan | OK_HANDLED | 10 rows, issues ['unparsed_numbers'] |
| `file.reader.spend_parentheses` | upload reader | spend written (5.00) as accounting negatives | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.reader.spend_scientific` | upload reader | spend written as 1e3 | OK_HANDLED | 10 rows |
| `file.reader.spend_symbols` | upload reader | spend written $1,234.50 | OK_HANDLED | 10 rows |
| `file.reader.spend_words` | upload reader | spend 'lots' on every row | OK_HANDLED | 10 rows, issues ['unparsed_numbers'] |
| `file.reader.sql_in_name` | upload reader | campaign name with SQL | OK_HANDLED | 10 rows |
| `file.reader.tab_delimited` | upload reader | tab-separated file | OK_HANDLED | 10 rows |
| `file.reader.tab_in_name` | upload reader | campaign name with a tab | OK_HANDLED | 10 rows |
| `file.reader.total_row` | upload reader | a Total row at the foot | OK_HANDLED | 10 rows, issues ['dropped_rows'] |
| `file.reader.tz_offset_dates` | upload reader | ISO timestamps with +14:00 | OK_REFUSED | file477-tz_offset_dates.csv: no dated rows after mapping |
| `file.reader.unmapped_split` | upload reader | two rows per day split by an unmapped column | OK_REFUSED | preview is blocked: unknown_headers,unmapped_breakdown |
| `file.reader.utf16be_bom` | upload reader | UTF-16 BE with BOM | OK_HANDLED | 10 rows |
| `file.reader.utf16le_bom` | upload reader | UTF-16 LE with BOM | OK_HANDLED | 10 rows |
| `file.reader.utf16le_no_bom` | upload reader | UTF-16 LE without BOM | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.whitespace_only` | upload reader | only blank lines | OK_REFUSED | no header row matched the generic mapping |
| `file.reader.year_one_dates` | upload reader | days in year 0001 | OK_REFUSED | Out of bounds nanosecond timestamp: 1-01-01 00:00:00 |
| `file.reader.zip_workbook` | upload reader | an xlsx-style zip | CRASH | Error: new-line character seen in unquoted field - do you need to open the file with newline=''? at mapping.py:161 |
| `file.service.ancient_dates` | POST /uploads/preview | days in 1900 | SILENT | accepted 10 rows with no warning |
| `file.service.bom_only` | POST /uploads/preview | a UTF-8 BOM and nothing else | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.clicks_exceed_impressions` | POST /uploads/preview | clicks above impressions | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.service.conflicting_platform_headers` | POST /uploads/preview | Meta and Google headers mixed | OK_HANDLED | 10 rows |
| `file.service.cp932_japanese` | POST /uploads/preview | Shift-JIS export with Japanese headers | OK_HANDLED | 10 rows, issues ['unknown_headers'] |
| `file.service.cr_only_lines` | POST /uploads/preview | CR-only line endings | CRASH | service.error: The service could not answer that. |
| `file.service.crlf_lines` | POST /uploads/preview | CRLF line endings | OK_HANDLED | 10 rows |
| `file.service.currency_words` | POST /uploads/preview | currency column says dollars | SILENT | accepted 10 rows with no warning |
| `file.service.date_column_blank` | POST /uploads/preview | date column empty | OK_REFUSED | service.unreadable_upload: case.csv: no dated rows after mapping |
| `file.service.datetime_dates` | POST /uploads/preview | dates with a time of day | OK_HANDLED | 10 rows |
| `file.service.ddmm_dates` | POST /uploads/preview | dd/mm/yyyy dates, days 1 to 20 | SILENT | accepted, should have been refused: 12 rows, issues ['dropped_rows'] |
| `file.service.duplicate_header_spend` | POST /uploads/preview | two spend columns with different values | SILENT | accepted 10 rows with no warning |
| `file.service.emoji_name` | POST /uploads/preview | campaign name with an emoji | OK_HANDLED | 10 rows |
| `file.service.empty_file` | POST /uploads/preview | zero bytes | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.exact_duplicate_rows` | POST /uploads/preview | every row twice | OK_REFUSED | preview is blocked: unmapped_breakdown |
| `file.service.excel_serial_dates` | POST /uploads/preview | dates as Excel serial numbers | OK_REFUSED | service.unreadable_upload: case.csv: no dated rows after mapping |
| `file.service.formula_in_name` | POST /uploads/preview | campaign name starting with = | SILENT | accepted 10 rows with no warning |
| `file.service.fractional_counts` | POST /uploads/preview | impressions 1000.7 | SILENT | accepted 10 rows with no warning |
| `file.service.future_dates` | POST /uploads/preview | days in 2099 | SILENT | accepted 10 rows with no warning |
| `file.service.header_after_14_lines` | POST /uploads/preview | header on line 15 | OK_HANDLED | 10 rows |
| `file.service.header_after_20_lines` | POST /uploads/preview | header on line 21 | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.header_only` | POST /uploads/preview | header and no rows | CRASH | service.error: The service could not answer that. |
| `file.service.html_page` | POST /uploads/preview | an HTML error page saved as the export | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.huge_conversions` | POST /uploads/preview | impressions 1e20 | SILENT | accepted 10 rows with no warning |
| `file.service.invalid_utf8_cell` | POST /uploads/preview | a truncated multibyte sequence in one cell | OK_HANDLED | 10 rows |
| `file.service.json_document` | POST /uploads/preview | JSON in place of CSV | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.latin1_plain` | POST /uploads/preview | Latin-1 with no BOM, campaign name Café | OK_HANDLED | 10 rows |
| `file.service.latin1_with_utf8_bom` | POST /uploads/preview | Latin-1 bytes behind a UTF-8 BOM, campaign name Café | SILENT | valid input refused: service.unreadable_upload: export has no recognisable date column; export with a daily breakdown |
| `file.service.long_rows` | POST /uploads/preview | rows with extra cells | OK_HANDLED | 10 rows |
| `file.service.many_columns` | POST /uploads/preview | 5000 extra columns | OK_HANDLED | 10 rows, issues ['unknown_headers'] |
| `file.service.many_rows_100k` | POST /uploads/preview | 100,000 rows | OK_HANDLED | 100000 rows |
| `file.service.meta_headers_as_google` | POST /uploads/preview | Meta headers uploaded as google_ads | SILENT | accepted 10 rows with no warning |
| `file.service.meta_headers_auto` | POST /uploads/preview | Meta headers, platform auto | OK_HANDLED | 10 rows |
| `file.service.mixed_currencies` | POST /uploads/preview | USD and EUR rows | OK_HANDLED | 10 rows, issues ['mixed_currency'] |
| `file.service.mixed_line_endings` | POST /uploads/preview | CR, LF and CRLF in one file | CRASH | service.error: The service could not answer that. |
| `file.service.name_1mb` | POST /uploads/preview | a 1 MB campaign name | CRASH | service.error: The service could not answer that. |
| `file.service.name_starts_total` | POST /uploads/preview | first column is a campaign named Totally Spies | SILENT | valid input refused: service.unreadable_upload: case.csv: no dated rows after mapping |
| `file.service.negative_impressions` | POST /uploads/preview | impressions of -100 | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.service.negative_spend` | POST /uploads/preview | spend of -5 | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.service.nul_bytes` | POST /uploads/preview | a thousand NUL bytes | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.nul_in_name` | POST /uploads/preview | campaign name with a NUL | SILENT | accepted 10 rows with no warning |
| `file.service.png_header` | POST /uploads/preview | PNG signature plus noise | CRASH | service.error: The service could not answer that. |
| `file.service.quoted_newline` | POST /uploads/preview | a quoted campaign name with a line break | OK_HANDLED | 10 rows |
| `file.service.random_binary` | POST /uploads/preview | 4 KiB of seeded random bytes | CRASH | service.error: The service could not answer that. |
| `file.service.repeated_header_midfile` | POST /uploads/preview | header repeated after row 5 | OK_HANDLED | 10 rows, issues ['dropped_rows', 'unparsed_numbers'] |
| `file.service.rtl_override_name` | POST /uploads/preview | campaign name with an RTL override | OK_HANDLED | 10 rows |
| `file.service.semicolon_delimited` | POST /uploads/preview | semicolon-separated file | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.short_rows` | POST /uploads/preview | rows missing trailing cells | OK_HANDLED | 10 rows |
| `file.service.single_column` | POST /uploads/preview | a date column and nothing else | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.single_row` | POST /uploads/preview | one data row | OK_HANDLED | 1 rows |
| `file.service.spend_1e308` | POST /uploads/preview | spend of 1e308 on every row | SILENT | accepted 10 rows with no warning |
| `file.service.spend_all_na` | POST /uploads/preview | spend n/a on every row | OK_HANDLED | 10 rows |
| `file.service.spend_european` | POST /uploads/preview | spend written 1.234,50 (European) | OK_HANDLED | 10 rows |
| `file.service.spend_inf` | POST /uploads/preview | spend written as inf | SILENT | accepted 10 rows with no warning |
| `file.service.spend_nan` | POST /uploads/preview | spend written as nan | OK_HANDLED | 10 rows, issues ['unparsed_numbers'] |
| `file.service.spend_parentheses` | POST /uploads/preview | spend written (5.00) as accounting negatives | OK_HANDLED | 10 rows, issues ['impossible_counts'] |
| `file.service.spend_scientific` | POST /uploads/preview | spend written as 1e3 | OK_HANDLED | 10 rows |
| `file.service.spend_symbols` | POST /uploads/preview | spend written $1,234.50 | OK_HANDLED | 10 rows |
| `file.service.spend_words` | POST /uploads/preview | spend 'lots' on every row | OK_HANDLED | 10 rows, issues ['unparsed_numbers'] |
| `file.service.sql_in_name` | POST /uploads/preview | campaign name with SQL | OK_HANDLED | 10 rows |
| `file.service.tab_delimited` | POST /uploads/preview | tab-separated file | OK_HANDLED | 10 rows |
| `file.service.tab_in_name` | POST /uploads/preview | campaign name with a tab | OK_HANDLED | 10 rows |
| `file.service.total_row` | POST /uploads/preview | a Total row at the foot | OK_HANDLED | 10 rows, issues ['dropped_rows'] |
| `file.service.tz_offset_dates` | POST /uploads/preview | ISO timestamps with +14:00 | OK_REFUSED | service.unreadable_upload: case.csv: no dated rows after mapping |
| `file.service.unmapped_split` | POST /uploads/preview | two rows per day split by an unmapped column | OK_REFUSED | preview is blocked: unknown_headers,unmapped_breakdown |
| `file.service.utf16be_bom` | POST /uploads/preview | UTF-16 BE with BOM | OK_HANDLED | 10 rows |
| `file.service.utf16le_bom` | POST /uploads/preview | UTF-16 LE with BOM | OK_HANDLED | 10 rows |
| `file.service.utf16le_no_bom` | POST /uploads/preview | UTF-16 LE without BOM | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.whitespace_only` | POST /uploads/preview | only blank lines | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `file.service.year_one_dates` | POST /uploads/preview | days in year 0001 | OK_REFUSED | service.unreadable_upload: Out of bounds nanosecond timestamp: 1-01-01 00:00:00 |
| `file.service.zip_workbook` | POST /uploads/preview | an xlsx-style zip | CRASH | service.error: The service could not answer that. |
| `http.brief.as_of.before_data` | GET /recommendations | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.brief.as_of.compact` | GET /recommendations | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] |
| `http.brief.as_of.empty` | GET /recommendations | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.far_future` | GET /recommendations | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.brief.as_of.feb30` | GET /recommendations | as_of='2026-02-30' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.fullwidth` | GET /recommendations | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.future` | GET /recommendations | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.brief.as_of.huge` | GET /recommendations | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.iso_week` | GET /recommendations | as_of='2026-W37-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.brief.as_of.month13` | GET /recommendations | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.nul` | GET /recommendations | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.padded` | GET /recommendations | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.recent` | GET /recommendations | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.brief.as_of.rtl_mark` | GET /recommendations | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.sql` | GET /recommendations | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.text` | GET /recommendations | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.tz_offset` | GET /recommendations | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.as_of.unpadded` | GET /recommendations | as_of='2026-9-5' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.brief.as_of.year_one` | GET /recommendations | as_of='0001-01-01' | SILENT | job j39 failed after 202: date value out of range |
| `http.brief.as_of.zero` | GET /recommendations | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.brief.limit.arabic_digit` | GET /recommendations | limit='٣' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts, Rust clie… |
| `http.brief.limit.empty` | GET /recommendations | limit='' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.exponent` | GET /recommendations | limit='1e3' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.float` | GET /recommendations | limit='1.5' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.hex` | GET /recommendations | limit='0x10' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.huge` | GET /recommendations | limit='99999999999999999999' | INCONSISTENT | 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `http.brief.limit.int32_over` | GET /recommendations | limit='2147483648' | OK_HANDLED | 202 then job done |
| `http.brief.limit.leading_space` | GET /recommendations | limit=' 5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust clie… |
| `http.brief.limit.nan` | GET /recommendations | limit='NaN' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.negative` | GET /recommendations | limit='-1' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust clie… |
| `http.brief.limit.negative_zero` | GET /recommendations | limit='-0' | INCONSISTENT | {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[],"held_back":2,"notes":[{"code":"brief.idle [same in… |
| `http.brief.limit.nul` | GET /recommendations | limit='\x00' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.one` | GET /recommendations | limit='1' | OK_HANDLED | 202 then job done |
| `http.brief.limit.plus_sign` | GET /recommendations | limit='+5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:accepts, service:accepts, Rust clie… |
| `http.brief.limit.u32_over` | GET /recommendations | limit='4294967296' | INCONSISTENT | 202 then job done [same input, different answers (command:accepts, service:accepts, Rust client:refuses)] |
| `http.brief.limit.underscore` | GET /recommendations | limit='5_0' | INCONSISTENT | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_… |
| `http.brief.limit.word` | GET /recommendations | limit='abc' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.brief.limit.zero` | GET /recommendations | limit='0' | OK_HANDLED | 202 then job done |
| `http.campaign.as_of.before_data` | GET /campaigns/{id} | as_of='1900-01-01' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 1900-01-01 |
| `http.campaign.as_of.compact` | GET /campaigns/{id} | as_of='20260915' | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-15 [same input, different answers (service:accepts, Rust client… |
| `http.campaign.as_of.empty` | GET /campaigns/{id} | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.far_future` | GET /campaigns/{id} | as_of='9999-12-31' | SILENT | job j61 failed after 202: no campaign 'c1' as of 9999-12-31 |
| `http.campaign.as_of.feb30` | GET /campaigns/{id} | as_of='2026-02-30' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] |
| `http.campaign.as_of.fullwidth` | GET /campaigns/{id} | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.future` | GET /campaigns/{id} | as_of='2099-01-01' | SILENT | job j60 failed after 202: no campaign 'c1' as of 2099-01-01 |
| `http.campaign.as_of.huge` | GET /campaigns/{id} | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.iso_week` | GET /campaigns/{id} | as_of='2026-W37-1' | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-07 [same input, different answers (service:accepts, Rust client… |
| `http.campaign.as_of.month13` | GET /campaigns/{id} | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.nul` | GET /campaigns/{id} | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.padded` | GET /campaigns/{id} | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.recent` | GET /campaigns/{id} | as_of='yesterday' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 2026-12-07 |
| `http.campaign.as_of.rtl_mark` | GET /campaigns/{id} | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.sql` | GET /campaigns/{id} | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.text` | GET /campaigns/{id} | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.tz_offset` | GET /campaigns/{id} | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.unpadded` | GET /campaigns/{id} | as_of='2026-9-5' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaign.as_of.year_one` | GET /campaigns/{id} | as_of='0001-01-01' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 0001-01-01 |
| `http.campaign.as_of.zero` | GET /campaigns/{id} | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.campaigns.future_as_of_known_id` | GET /campaigns/{id} | known campaign, as_of before its first day | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 2000-01-01 |
| `http.campaigns.id.backslash` | GET /campaigns/{id} | id='c1%5Cx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%5Cx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.campaigns.id.dot` | GET /campaigns/{id} | id='.' | INCONSISTENT | service.no_such_campaign: no campaign '.' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.campaigns.id.dotdot` | GET /campaigns/{id} | id='..' | INCONSISTENT | service.no_such_campaign: no campaign '..' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.campaigns.id.double_slash` | GET /campaigns/{id} | id='c1//x' | INCONSISTENT | service.no_such_campaign: no campaign 'c1//x' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.campaigns.id.emoji` | GET /campaigns/{id} | id='%F0%9F%98%80' | INCONSISTENT | service.no_such_campaign: no campaign '%F0%9F%98%80' has been logged [same input, different answers (service:accepts, Rust client… |
| `http.campaigns.id.empty` | GET /campaigns/{id} | campaigns/ with no id | OK_REFUSED | service.no_route: no route 'campaigns' |
| `http.campaigns.id.encoded_slash` | GET /campaigns/{id} | id='c1%2Fx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%2Fx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.campaigns.id.hash_char` | GET /campaigns/{id} | id='c1%23x' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%23x' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.campaigns.id.length_3000` | GET /campaigns/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | OK_REFUSED | service.no_such_campaign: no campaign 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `http.campaigns.id.length_70000` | GET /campaigns/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.campaigns.id.lone_percent` | GET /campaigns/{id} | id='%' | INCONSISTENT | service.no_such_campaign: no campaign '%' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.campaigns.id.newline` | GET /campaigns/{id} | id='c1%0A' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%0A' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.campaigns.id.nul` | GET /campaigns/{id} | id='c1%00' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%00' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.campaigns.id.query_char` | GET /campaigns/{id} | id='c1%3Fx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%3Fx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.campaigns.id.rtl` | GET /campaigns/{id} | id='%E2%80%AEc1' | INCONSISTENT | service.no_such_campaign: no campaign '%E2%80%AEc1' has been logged [same input, different answers (service:accepts, Rust client:… |
| `http.campaigns.id.shared_by_two_accounts` | GET /campaigns/{id} | one campaign id under two accounts | OK_REFUSED | service.no_such_campaign: no campaign 'dup' has been logged |
| `http.campaigns.id.space` | GET /campaigns/{id} | id='c%201' | INCONSISTENT | service.no_such_campaign: no campaign 'c%201' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.campaigns.id.tab` | GET /campaigns/{id} | id='c1%09' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%09' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.campaigns.id.trailing_slash` | GET /campaigns/{id} | id='c1/' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.campaigns.id.traversal` | GET /campaigns/{id} | id='..%2F..%2Fhello' | INCONSISTENT | service.no_such_campaign: no campaign '..%2F..%2Fhello' has been logged [same input, different answers (service:accepts, Rust cli… |
| `http.campaigns.id.unknown` | GET /campaigns/{id} | id='nope' | OK_REFUSED | service.no_such_campaign: no campaign 'nope' has been logged |
| `http.campaigns.id.valid` | GET /campaigns/{id} | id='c1' | OK_HANDLED | {"contract":"1.9.0","command":"campaign","as_of":"2026-12-08","data":{"subject":{"platform":"generic","account_key":""," |
| `http.campaigns.id.wrong_case` | GET /campaigns/{id} | id='C1' | OK_REFUSED | service.no_such_campaign: no campaign 'C1' has been logged |
| `http.capabilities.as_of.before_data` | GET /readiness | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.capabilities.as_of.compact` | GET /readiness | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] |
| `http.capabilities.as_of.empty` | GET /readiness | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.far_future` | GET /readiness | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.capabilities.as_of.feb30` | GET /readiness | as_of='2026-02-30' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.fullwidth` | GET /readiness | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.future` | GET /readiness | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.capabilities.as_of.huge` | GET /readiness | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.iso_week` | GET /readiness | as_of='2026-W37-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.capabilities.as_of.month13` | GET /readiness | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.nul` | GET /readiness | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.padded` | GET /readiness | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.recent` | GET /readiness | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.capabilities.as_of.rtl_mark` | GET /readiness | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.sql` | GET /readiness | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.text` | GET /readiness | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.tz_offset` | GET /readiness | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.capabilities.as_of.unpadded` | GET /readiness | as_of='2026-9-5' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.capabilities.as_of.year_one` | GET /readiness | as_of='0001-01-01' | OK_HANDLED | 202 then job done |
| `http.capabilities.as_of.zero` | GET /readiness | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.before_data` | GET /changes | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.changes.as_of.compact` | GET /changes | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] |
| `http.changes.as_of.empty` | GET /changes | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.far_future` | GET /changes | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.changes.as_of.feb30` | GET /changes | as_of='2026-02-30' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.fullwidth` | GET /changes | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.future` | GET /changes | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.changes.as_of.huge` | GET /changes | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.iso_week` | GET /changes | as_of='2026-W37-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.changes.as_of.month13` | GET /changes | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.nul` | GET /changes | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.padded` | GET /changes | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.recent` | GET /changes | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.changes.as_of.rtl_mark` | GET /changes | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.sql` | GET /changes | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.text` | GET /changes | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.tz_offset` | GET /changes | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.as_of.unpadded` | GET /changes | as_of='2026-9-5' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.changes.as_of.year_one` | GET /changes | as_of='0001-01-01' | SILENT | job j46 failed after 202: date value out of range |
| `http.changes.as_of.zero` | GET /changes | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.changes.since.before_data` | GET /changes | since='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.changes.since.compact` | GET /changes | since='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts, Rust clie… |
| `http.changes.since.empty` | GET /changes | since='' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.far_future` | GET /changes | since='9999-12-31' | SILENT | job j67 failed after 202: --since 9999-12-31 is after the day answered, 2026-12-08 |
| `http.changes.since.feb30` | GET /changes | since='2026-02-30' | INCONSISTENT | service.bad_date: since must be a day like 2026-03-02 [same input, different answers (command:refuses, service:refuses, Rust clie… |
| `http.changes.since.fullwidth` | GET /changes | since='２０２６-０９-１５' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.future` | GET /changes | since='2099-01-01' | INCONSISTENT | job j66 failed after 202: --since 2099-01-01 is after the day answered, 2026-12-08 [same input, different answers (command:refuse… |
| `http.changes.since.huge` | GET /changes | since='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.iso_week` | GET /changes | since='2026-W37-1' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.changes.since.month13` | GET /changes | since='2026-13-01' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.nul` | GET /changes | since='2026-09-15\x00' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.padded` | GET /changes | since=' 2026-09-15' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.recent` | GET /changes | since='yesterday' | OK_HANDLED | 202 then job done |
| `http.changes.since.rtl_mark` | GET /changes | since='\u202e2026-09-15' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.sql` | GET /changes | since="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.text` | GET /changes | since='not-a-date' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.tz_offset` | GET /changes | since='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since.unpadded` | GET /changes | since='2026-9-5' | INCONSISTENT | service.bad_date: since must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses, Rust clie… |
| `http.changes.since.year_one` | GET /changes | since='0001-01-01' | SILENT | job j64 failed after 202: date value out of range |
| `http.changes.since.zero` | GET /changes | since='0000-00-00' | OK_REFUSED | service.bad_date: since must be a day like 2026-03-02 |
| `http.changes.since_after_as_of` | GET /changes | since later than as_of | SILENT | job j66 failed after 202: --since 2099-01-01 is after the day answered, 2026-12-08 |
| `http.commit.empty_body` | POST /uploads/commit | empty body | OK_REFUSED | service.bad_body: : Invalid JSON: EOF while parsing a value at line 1 column 0 |
| `http.commit.extra` | POST /uploads/commit | extra | OK_REFUSED | service.bad_body: force: Extra inputs are not permitted |
| `http.commit.id_empty` | POST /uploads/commit | id empty | OK_REFUSED | service.upload_unknown: Preview this upload again before writing it. |
| `http.commit.id_int` | POST /uploads/commit | id int | OK_REFUSED | service.bad_body: upload_id: Input should be a valid string |
| `http.commit.id_long` | POST /uploads/commit | id long | OK_REFUSED | service.upload_unknown: Preview this upload again before writing it. |
| `http.commit.id_nul` | POST /uploads/commit | id nul | OK_REFUSED | service.upload_unknown: Preview this upload again before writing it. |
| `http.commit.id_null` | POST /uploads/commit | id null | OK_REFUSED | service.bad_body: upload_id: Input should be a valid string |
| `http.commit.unknown_id` | POST /uploads/commit | unknown id | OK_REFUSED | service.upload_unknown: Preview this upload again before writing it. |
| `http.concurrent.commit_different_uploads` | POST /uploads/commit | 8 parallel preview and commit pairs | OK_HANDLED | 4 of 8 parallel pairs stored, 4 refused with 409 (the service keeps 4 previews) |
| `http.concurrent.commit_same_upload` | POST /uploads/commit | 12 simultaneous commits of one upload | OK_HANDLED | 12 racing commits stored the rows once |
| `http.concurrent.decisions_same_rec` | POST /decision | 12 simultaneous approve/reject on one recommendation | OK_HANDLED | 12 racing decisions all answered; final read ok: False |
| `http.concurrent.run_reads` | GET /run | 12 simultaneous run reads | OK_HANDLED | 12 parallel run reads answered |
| `http.decision.body.body_1000000_brackets` | POST /decision | body 1000000 brackets | OK_REFUSED | service.bad_body: : Invalid JSON: recursion limit exceeded at line 1 column 202 |
| `http.decision.body.deep_nesting` | POST /decision | deep nesting | OK_REFUSED | service.bad_body: : Invalid JSON: recursion limit exceeded at line 1 column 207 |
| `http.decision.body.duplicate_keys` | POST /decision | id given twice | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.body.empty_body` | POST /decision | empty body | OK_REFUSED | service.bad_body: : Invalid JSON: EOF while parsing a value at line 1 column 0 |
| `http.decision.body.empty_object` | POST /decision | empty object | OK_REFUSED | service.bad_body: id: Field required; verdict: Field required |
| `http.decision.body.invalid_utf8` | POST /decision | invalid utf8 | OK_REFUSED | service.bad_body: : Invalid JSON: invalid unicode code point at line 1 column 9 |
| `http.decision.body.json_array` | POST /decision | json array | OK_REFUSED | service.bad_body: : Input should be an object |
| `http.decision.body.json_null` | POST /decision | json null | OK_REFUSED | service.bad_body: : Input should be an object |
| `http.decision.body.json_string` | POST /decision | json string | OK_REFUSED | service.bad_body: : Input should be an object |
| `http.decision.body.nan_literal` | POST /decision | nan literal | OK_REFUSED | service.bad_body: note: Input should be a valid string |
| `http.decision.body.truncated` | POST /decision | truncated | OK_REFUSED | service.bad_body: : Invalid JSON: EOF while parsing a string at line 1 column 19 |
| `http.decision.body.utf8_bom` | POST /decision | utf8 bom | OK_REFUSED | service.bad_body: : Invalid JSON: expected value at line 1 column 1 |
| `http.decision.content_type.charset` | POST /decision | Content-Type 'application/json; charset=utf-8' | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.content_type.charset_latin1` | POST /decision | Content-Type 'application/json; charset=latin-1' | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.content_type.form` | POST /decision | Content-Type 'application/x-www-form-urlencoded' | OK_REFUSED | service.content_type: send application/json |
| `http.decision.content_type.json_variant` | POST /decision | Content-Type 'application/vnd.api+json' | OK_REFUSED | service.content_type: send application/json |
| `http.decision.content_type.multipart` | POST /decision | Content-Type 'multipart/form-data; boundary=x' | OK_REFUSED | service.content_type: send application/json |
| `http.decision.content_type.none` | POST /decision | Content-Type None | OK_REFUSED | service.content_type: send application/json |
| `http.decision.content_type.text_plain` | POST /decision | Content-Type 'text/plain' | OK_REFUSED | service.content_type: send application/json |
| `http.decision.content_type.upper_case` | POST /decision | Content-Type 'APPLICATION/JSON' | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.as_of_before_data` | POST /decision | as of before data | OK_REFUSED | service.no_such_recommendation: no single recommendation 'r-ab22d0490e' as of 1900-01-01 |
| `http.decision.field.as_of_future` | POST /decision | as of future | OK_REFUSED | service.no_such_recommendation: no single recommendation 'r-ab22d0490e' as of 2099-01-01 |
| `http.decision.field.as_of_int` | POST /decision | as of int | OK_REFUSED | service.bad_body: as_of: Datetimes provided to dates should have zero time - e.g. be exact dates |
| `http.decision.field.as_of_text` | POST /decision | as of text | OK_REFUSED | service.bad_body: as_of: Input should be a valid date or datetime, input is too short |
| `http.decision.field.as_of_tz` | POST /decision | as of tz | OK_REFUSED | service.no_such_recommendation: no single recommendation 'r-ab22d0490e' as of 2026-09-15 |
| `http.decision.field.extra_nested` | POST /decision | extra nested | OK_REFUSED | service.bad_body: x: Extra inputs are not permitted |
| `http.decision.field.extra_path` | POST /decision | extra path | OK_REFUSED | service.bad_body: path: Extra inputs are not permitted |
| `http.decision.field.id_100000_chars` | POST /decision | id 100000 chars | INCONSISTENT | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `http.decision.field.id_65_chars` | POST /decision | id 65 chars | INCONSISTENT | service.no_such_recommendation: no single recommendation 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' as o… |
| `http.decision.field.id_emoji` | POST /decision | id emoji | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r-😀' as of 2026-12-08 [same input, different answers (command:accepts, … |
| `http.decision.field.id_empty` | POST /decision | id empty | INCONSISTENT | service.no_such_recommendation: no single recommendation '' as of 2026-12-08 [same input, different answers (command:accepts, ser… |
| `http.decision.field.id_inner_space` | POST /decision | id inner space | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r 1' as of 2026-12-08 [same input, different answers (service:accepts, … |
| `http.decision.field.id_int` | POST /decision | id int | OK_REFUSED | service.bad_body: id: Input should be a valid string |
| `http.decision.field.id_list` | POST /decision | id list | OK_REFUSED | service.bad_body: id: Input should be a valid string |
| `http.decision.field.id_nul` | POST /decision | id nul | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r-1\x00' as of 2026-12-08 [same input, different answers (service:accep… |
| `http.decision.field.id_null` | POST /decision | id null | OK_REFUSED | service.bad_body: id: Input should be a valid string |
| `http.decision.field.id_rtl` | POST /decision | id rtl | INCONSISTENT | service.no_such_recommendation: no single recommendation '\u202er-1' as of 2026-12-08 [same input, different answers (command:acc… |
| `http.decision.field.id_space` | POST /decision | id space | INCONSISTENT | service.no_such_recommendation: no single recommendation ' ' as of 2026-12-08 [same input, different answers (service:accepts, Ru… |
| `http.decision.field.id_sql` | POST /decision | id sql | INCONSISTENT | service.no_such_recommendation: no single recommendation "x' OR '1'='1" as of 2026-12-08 [same input, different answers (command:… |
| `http.decision.field.id_traversal` | POST /decision | id traversal | INCONSISTENT | service.no_such_recommendation: no single recommendation '../../etc/passwd' as of 2026-12-08 [same input, different answers (comm… |
| `http.decision.field.id_underscore` | POST /decision | id underscore | INCONSISTENT | service.no_such_recommendation: no single recommendation 'r_1' as of 2026-12-08 [same input, different answers (command:accepts, … |
| `http.decision.field.id_unknown` | POST /decision | id unknown | OK_REFUSED | service.no_such_recommendation: no single recommendation 'r-0000000000' as of 2026-12-08 |
| `http.decision.field.note_400000` | POST /decision | note 400000 | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.note_500` | POST /decision | note 500 | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_501` | POST /decision | note 501 | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.note_bel` | POST /decision | note bel | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.note_cr` | POST /decision | note cr | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.note_emoji` | POST /decision | note emoji | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_empty` | POST /decision | note empty | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_int` | POST /decision | note int | OK_REFUSED | service.bad_body: note: Input should be a valid string |
| `http.decision.field.note_lone_surrogate` | POST /decision | note lone surrogate | OK_REFUSED | service.bad_body: : Invalid JSON: unexpected end of hex escape at line 1 column 63 |
| `http.decision.field.note_newline` | POST /decision | note newline | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_nul` | POST /decision | note nul | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.note_null` | POST /decision | note null | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_rtl` | POST /decision | note rtl | OK_HANDLED | rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.field.note_tab` | POST /decision | note tab | INCONSISTENT | accepted, should have been refused: rec.favour: For "Camp c2", favour device desktop over device mobile (click rate 2.25% vs 1.41… |
| `http.decision.field.verdict_case` | POST /decision | verdict case | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.field.verdict_empty` | POST /decision | verdict empty | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.field.verdict_int` | POST /decision | verdict int | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.field.verdict_null` | POST /decision | verdict null | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.field.verdict_pending` | POST /decision | verdict pending | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.field.verdict_unknown` | POST /decision | verdict unknown | OK_REFUSED | service.bad_body: verdict: Input should be 'approved' or 'rejected' |
| `http.decision.flip` | POST /decision | approve, then reject | OK_HANDLED | rec.favour: For "Camp c3", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.framing.chunked` | POST /decision | Transfer-Encoding chunked | OK_REFUSED | service.length: send a Content-Length |
| `http.decision.framing.huge_length` | POST /decision | huge length | OK_REFUSED | service.too_large: the body may be 1,048,576 bytes |
| `http.decision.framing.negative_length` | POST /decision | negative length | OK_REFUSED | service.too_large: the body may be 1,048,576 bytes |
| `http.decision.framing.no_length` | POST /decision | no length | OK_REFUSED | service.bad_body: : Invalid JSON: EOF while parsing a value at line 1 column 0 |
| `http.decision.framing.over_cap_length` | POST /decision | over cap length | OK_REFUSED | service.too_large: the body may be 1,048,576 bytes |
| `http.decision.framing.short_body` | POST /decision | short body | OK_REFUSED | connection closed without a reply |
| `http.decision.framing.word_length` | POST /decision | word length | OK_REFUSED | service.length: send a Content-Length |
| `http.decision.repeat_same` | POST /decision | the same decision twice | OK_HANDLED | rec.favour: For "Camp c3", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.decision.valid` | POST /decision | a real recommendation, approved | OK_HANDLED | rec.favour: For "Camp c3", favour device desktop over device mobile (click rate 2.25% vs 1.41%). |
| `http.events.after.arabic_digit` | GET /events | after='٣' | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"… |
| `http.events.after.empty` | GET /events | after='' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.exponent` | GET /events | after='1e3' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.float` | GET /events | after='1.5' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.hex` | GET /events | after='0x10' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.huge` | GET /events | after='99999999999999999999' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[]}} |
| `http.events.after.int32_over` | GET /events | after='2147483648' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[]}} |
| `http.events.after.leading_space` | GET /events | after=' 5' | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"… |
| `http.events.after.nan` | GET /events | after='NaN' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.negative` | GET /events | after='-1' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":385,"events":[{"kind":"job_changed","id":1, |
| `http.events.after.negative_zero` | GET /events | after='-0' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"kind":"job_changed","id":1, |
| `http.events.after.nul` | GET /events | after='\x00' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.one` | GET /events | after='1' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":385,"events":[{"kind":"job_changed","id":2, |
| `http.events.after.plus_sign` | GET /events | after='+5' | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"… |
| `http.events.after.u32_over` | GET /events | after='4294967296' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[]}} |
| `http.events.after.underscore` | GET /events | after='5_0' | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":387,"events":[{"… |
| `http.events.after.word` | GET /events | after='abc' | OK_REFUSED | service.bad_number: after must be a whole number |
| `http.events.after.zero` | GET /events | after='0' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":385,"events":[{"kind":"job_changed","id":1, |
| `http.events.wait.empty` | GET /events | wait='' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.inf` | GET /events | wait='inf' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.nan` | GET /events | wait='nan' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.negative` | GET /events | wait='-1' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.one_billion` | GET /events | wait='1000000000' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":516,"events":[]}} |
| `http.events.wait.overflow` | GET /events | wait='1e999' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.short` | GET /events | wait='0.2' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":78,"events":[]}} |
| `http.events.wait.word` | GET /events | wait='abc' | OK_REFUSED | service.bad_number: wait must be a number of seconds, 0 or more |
| `http.events.wait.zero` | GET /events | wait='0' | OK_HANDLED | {"contract":"1.9.0","command":"events","as_of":"2026-12-08","data":{"cursor":68,"events":[]}} |
| `http.hello.long_query` | GET /hello | hello with long query | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.hello.query_noise` | GET /hello | hello with query noise | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.home.as_of.before_data` | GET /home | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.home.as_of.compact` | GET /home | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.as_of.empty` | GET /home | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.far_future` | GET /home | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.home.as_of.feb30` | GET /home | as_of='2026-02-30' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] |
| `http.home.as_of.fullwidth` | GET /home | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.future` | GET /home | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.home.as_of.huge` | GET /home | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.iso_week` | GET /home | as_of='2026-W37-1' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.as_of.month13` | GET /home | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.nul` | GET /home | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.padded` | GET /home | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.recent` | GET /home | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.home.as_of.rtl_mark` | GET /home | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.sql` | GET /home | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.text` | GET /home | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.tz_offset` | GET /home | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.unpadded` | GET /home | as_of='2026-9-5' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.as_of.year_one` | GET /home | as_of='0001-01-01' | OK_HANDLED | 202 then job done |
| `http.home.as_of.zero` | GET /home | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.home.limit.arabic_digit` | GET /home | limit='٣' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.empty` | GET /home | limit='' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.exponent` | GET /home | limit='1e3' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.float` | GET /home | limit='1.5' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.hex` | GET /home | limit='0x10' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.huge` | GET /home | limit='99999999999999999999' | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.int32_over` | GET /home | limit='2147483648' | OK_HANDLED | 202 then job done |
| `http.home.limit.leading_space` | GET /home | limit=' 5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.nan` | GET /home | limit='NaN' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.negative` | GET /home | limit='-1' | OK_REFUSED | service.bad_number: limit must be 1 or more and offset 0 or more |
| `http.home.limit.negative_zero` | GET /home | limit='-0' | OK_REFUSED | service.bad_number: limit must be 1 or more and offset 0 or more |
| `http.home.limit.nul` | GET /home | limit='\x00' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.one` | GET /home | limit='1' | OK_HANDLED | 202 then job done |
| `http.home.limit.plus_sign` | GET /home | limit='+5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.u32_over` | GET /home | limit='4294967296' | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.underscore` | GET /home | limit='5_0' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.limit.word` | GET /home | limit='abc' | OK_REFUSED | service.bad_number: limit must be a whole number |
| `http.home.limit.zero` | GET /home | limit='0' | INCONSISTENT | service.bad_number: limit must be 1 or more and offset 0 or more [same input, different answers (service:refuses, Rust client:acc… |
| `http.home.offset.arabic_digit` | GET /home | offset='٣' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.empty` | GET /home | offset='' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.exponent` | GET /home | offset='1e3' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.float` | GET /home | offset='1.5' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.hex` | GET /home | offset='0x10' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.huge` | GET /home | offset='99999999999999999999' | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.int32_over` | GET /home | offset='2147483648' | OK_HANDLED | 202 then job done |
| `http.home.offset.leading_space` | GET /home | offset=' 5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.nan` | GET /home | offset='NaN' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.negative` | GET /home | offset='-1' | OK_REFUSED | service.bad_number: limit must be 1 or more and offset 0 or more |
| `http.home.offset.negative_zero` | GET /home | offset='-0' | INCONSISTENT | {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"campaigns":[],"total":0,"waiting":2,"unavailable":[{" [same in… |
| `http.home.offset.nul` | GET /home | offset='\x00' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.one` | GET /home | offset='1' | OK_HANDLED | 202 then job done |
| `http.home.offset.plus_sign` | GET /home | offset='+5' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.u32_over` | GET /home | offset='4294967296' | INCONSISTENT | 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.underscore` | GET /home | offset='5_0' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.home.offset.word` | GET /home | offset='abc' | OK_REFUSED | service.bad_number: offset must be a whole number |
| `http.home.offset.zero` | GET /home | offset='0' | OK_HANDLED | {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"campaigns":[],"total":0,"waiting":2,"unavailable":[{" |
| `http.jobs.id.backslash` | GET /jobs/{id} | id='c1%5Cx' | INCONSISTENT | service.no_such_job: no job 'c1%5Cx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.dot` | GET /jobs/{id} | id='.' | INCONSISTENT | service.no_such_job: no job '.' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.dotdot` | GET /jobs/{id} | id='..' | INCONSISTENT | service.no_such_job: no job '..' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.double_slash` | GET /jobs/{id} | id='c1//x' | INCONSISTENT | service.no_such_job: no job 'c1//x' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.emoji` | GET /jobs/{id} | id='%F0%9F%98%80' | INCONSISTENT | service.no_such_job: no job '%F0%9F%98%80' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.encoded_slash` | GET /jobs/{id} | id='c1%2Fx' | INCONSISTENT | service.no_such_job: no job 'c1%2Fx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.hash_char` | GET /jobs/{id} | id='c1%23x' | INCONSISTENT | service.no_such_job: no job 'c1%23x' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.length_3000` | GET /jobs/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | OK_REFUSED | service.no_such_job: no job 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `http.jobs.id.length_70000` | GET /jobs/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.jobs.id.lone_percent` | GET /jobs/{id} | id='%' | INCONSISTENT | service.no_such_job: no job '%' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.newline` | GET /jobs/{id} | id='c1%0A' | INCONSISTENT | service.no_such_job: no job 'c1%0A' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.nul` | GET /jobs/{id} | id='c1%00' | INCONSISTENT | service.no_such_job: no job 'c1%00' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.query_char` | GET /jobs/{id} | id='c1%3Fx' | INCONSISTENT | service.no_such_job: no job 'c1%3Fx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.rtl` | GET /jobs/{id} | id='%E2%80%AEc1' | INCONSISTENT | service.no_such_job: no job '%E2%80%AEc1' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.space` | GET /jobs/{id} | id='c%201' | INCONSISTENT | service.no_such_job: no job 'c%201' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.tab` | GET /jobs/{id} | id='c1%09' | INCONSISTENT | service.no_such_job: no job 'c1%09' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.trailing_slash` | GET /jobs/{id} | id='c1/' | INCONSISTENT | service.no_such_job: no job 'c1' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.traversal` | GET /jobs/{id} | id='..%2F..%2Fhello' | INCONSISTENT | service.no_such_job: no job '..%2F..%2Fhello' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.jobs.id.unknown` | GET /jobs/{id} | id='nope' | OK_REFUSED | service.no_such_job: no job 'nope' |
| `http.jobs.id.wrong_case` | GET /jobs/{id} | id='C1' | OK_REFUSED | service.no_such_job: no job 'C1' |
| `http.jobs.long_query` | GET /jobs | jobs with long query | OK_HANDLED | {"contract":"1.9.0","command":"jobs","as_of":"2026-12-08","data":{"jobs":[{"id":"j1","kind":"commit_upload","state":"don |
| `http.jobs.query_noise` | GET /jobs | jobs with query noise | OK_HANDLED | {"contract":"1.9.0","command":"jobs","as_of":"2026-12-08","data":{"jobs":[{"id":"j1","kind":"commit_upload","state":"don |
| `http.liveness.after_sweep` | transport | hello after all abuse | OK_HANDLED | service still answers hello |
| `http.preview.content_type.csv` | POST /uploads/preview | Content-Type 'text/csv' | OK_REFUSED | service.content_type: send application/json or application/octet-stream |
| `http.preview.content_type.json_with_csv_body` | POST /uploads/preview | Content-Type 'application/json' | OK_REFUSED | service.bad_body: : Invalid JSON: expected value at line 1 column 1 |
| `http.preview.content_type.multipart` | POST /uploads/preview | Content-Type 'multipart/form-data; boundary=x' | OK_REFUSED | service.content_type: send application/json or application/octet-stream |
| `http.preview.content_type.none` | POST /uploads/preview | Content-Type '' | OK_REFUSED | service.content_type: send application/json or application/octet-stream |
| `http.preview.currency.digits` | POST /uploads/preview | currency='123' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.empty` | POST /uploads/preview | currency='' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.long` | POST /uploads/preview | currency='UUUUUUUUUUUUUUUUUUUUUUUUUUUUUU' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.lower` | POST /uploads/preview | currency='usd' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.nul` | POST /uploads/preview | currency='\x00' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.rtl` | POST /uploads/preview | currency='\u202eUSD' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.sql` | POST /uploads/preview | currency="USD'; DROP TABLE x;--" | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.symbol` | POST /uploads/preview | currency='€' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.unknown_code` | POST /uploads/preview | currency='ZZZ' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.usd` | POST /uploads/preview | currency='USD' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.currency.words` | POST /uploads/preview | currency='US DOLLAR' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.custom_name` | POST /uploads/preview | custom name | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.empty_header` | POST /uploads/preview | empty header | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.empty_name` | POST /uploads/preview | empty name | OK_REFUSED | service.bad_dimension: dimension must be name=Header, got '=x' |
| `http.preview.dimension.equals_in_header` | POST /uploads/preview | equals in header | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.many` | POST /uploads/preview | many | OK_REFUSED | service.unreadable_upload: 1 validation error for PlatformMapping   Value error, generic: unknown dimension 'd0'; use one of age,… |
| `http.preview.dimension.missing_header` | POST /uploads/preview | missing header | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.no_equals` | POST /uploads/preview | no equals | OK_REFUSED | service.bad_dimension: dimension must be name=Header, got 'bad' |
| `http.preview.dimension.repeated_same` | POST /uploads/preview | repeated same | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.dimension.unknown_name` | POST /uploads/preview | unknown name | OK_REFUSED | service.unreadable_upload: 1 validation error for PlatformMapping   Value error, generic: unknown dimension 'unknown'; use one of… |
| `http.preview.dimension.upper_name` | POST /uploads/preview | upper name | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.json.array_body` | POST /uploads/preview | array body | OK_REFUSED | service.bad_body: : Input should be an object |
| `http.preview.json.dimensions_int_value` | POST /uploads/preview | dimensions int value | OK_REFUSED | service.bad_body: dimensions.a: Input should be a valid string |
| `http.preview.json.dimensions_list` | POST /uploads/preview | dimensions list | OK_REFUSED | service.bad_body: dimensions: Input should be an object |
| `http.preview.json.extra_field` | POST /uploads/preview | extra field | OK_REFUSED | service.bad_body: mapping: Extra inputs are not permitted |
| `http.preview.json.known_at_future` | POST /uploads/preview | known at future | SILENT | accepted, should have been refused: upload.preview: 120 rows from 2026-11-18 to 2026-12-07 would be written. |
| `http.preview.json.known_at_int` | POST /uploads/preview | known at int | OK_REFUSED | service.bad_body: known_at: Datetimes provided to dates should have zero time - e.g. be exact dates |
| `http.preview.json.path_int` | POST /uploads/preview | path int | OK_REFUSED | service.bad_body: path: Input should be a valid string |
| `http.preview.json.path_missing` | POST /uploads/preview | path missing | OK_REFUSED | service.bad_body: path: Field required |
| `http.preview.json.path_null` | POST /uploads/preview | path null | OK_REFUSED | service.bad_body: path: Input should be a valid string |
| `http.preview.json.platform_int` | POST /uploads/preview | platform int | OK_REFUSED | service.bad_body: platform: Input should be a valid string |
| `http.preview.known_at.before_data` | POST /uploads/preview | known_at='1900-01-01' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.compact` | POST /uploads/preview | known_at='20260915' | INCONSISTENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. [same input, differen… |
| `http.preview.known_at.empty` | POST /uploads/preview | known_at='' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.far_future` | POST /uploads/preview | known_at='9999-12-31' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.feb30` | POST /uploads/preview | known_at='2026-02-30' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.fullwidth` | POST /uploads/preview | known_at='２０２６-０９-１５' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.future` | POST /uploads/preview | known_at='2099-01-01' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.huge` | POST /uploads/preview | known_at='9999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.iso_week` | POST /uploads/preview | known_at='2026-W37-1' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.month13` | POST /uploads/preview | known_at='2026-13-01' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.nul` | POST /uploads/preview | known_at='2026-09-15\x00' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.padded` | POST /uploads/preview | known_at=' 2026-09-15' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.recent` | POST /uploads/preview | known_at='{recent}' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.rtl_mark` | POST /uploads/preview | known_at='\u202e2026-09-15' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.sql` | POST /uploads/preview | known_at="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.text` | POST /uploads/preview | known_at='not-a-date' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.tz_offset` | POST /uploads/preview | known_at='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.known_at.unpadded` | POST /uploads/preview | known_at='2026-9-5' | INCONSISTENT | service.bad_date: known_at must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.preview.known_at.year_one` | POST /uploads/preview | known_at='0001-01-01' | SILENT | accepted, should have been refused: upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.known_at.zero` | POST /uploads/preview | known_at='0000-00-00' | OK_REFUSED | service.bad_date: known_at must be a day like 2026-03-02 |
| `http.preview.name.absolute` | POST /uploads/preview | name='C:\\Windows\\x.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.dotdot` | POST /uploads/preview | name='..' | OK_REFUSED | service.bad_name: '..' is not a file name this system accepts |
| `http.preview.name.empty` | POST /uploads/preview | name='' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.long_300` | POST /uploads/preview | name='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' | OK_REFUSED | service.bad_name: 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx… |
| `http.preview.name.nul_byte` | POST /uploads/preview | name='\x00x.csv' | OK_REFUSED | service.bad_name: '\x00x.csv' is not a file name this system accepts |
| `http.preview.name.reserved_con` | POST /uploads/preview | name='con' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.reserved_nul` | POST /uploads/preview | name='nul.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.rtl` | POST /uploads/preview | name='\u202evsc.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.stream` | POST /uploads/preview | name='a:b.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.trailing_dot` | POST /uploads/preview | name='x.csv.' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.trailing_space` | POST /uploads/preview | name='x.csv ' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.traversal` | POST /uploads/preview | name='../../x.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.unicode` | POST /uploads/preview | name='広告データ.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.name.windows_traversal` | POST /uploads/preview | name='..\\..\\x.csv' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.path.device_nul` | POST /uploads/preview | path = device nul | OK_REFUSED | service.no_such_file: NUL is not a file |
| `http.preview.path.directory` | POST /uploads/preview | path = directory | OK_REFUSED | service.no_such_file: C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\fixtures is not a file |
| `http.preview.path.empty_file` | POST /uploads/preview | path = empty file | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `http.preview.path.empty_string` | POST /uploads/preview | path = empty string | OK_REFUSED | service.no_such_file:  is not a file |
| `http.preview.path.ledger_file` | POST /uploads/preview | path = ledger file | CRASH | service.error: The service could not answer that. |
| `http.preview.path.long_path` | POST /uploads/preview | path = long path | OK_REFUSED | service.no_such_file: C:\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\a\… |
| `http.preview.path.missing_file` | POST /uploads/preview | path = missing file | OK_REFUSED | service.no_such_file: C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\fixtures\absent.csv is not a file |
| `http.preview.path.nul_in_path` | POST /uploads/preview | path = nul in path | OK_REFUSED | service.no_such_file: C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\fixtures\x\x00.csv is not a file |
| `http.preview.path.relative` | POST /uploads/preview | path = relative | OK_REFUSED | service.no_such_file: seed.csv is not a file |
| `http.preview.path.service_state_file` | POST /uploads/preview | path = service state file | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `http.preview.path.traversal` | POST /uploads/preview | path = traversal | OK_REFUSED | service.no_such_file: C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\fixtures\..\..\..\..\Windows\win.ini is not a file |
| `http.preview.path.unc_dead_host` | POST /uploads/preview | path = unc dead host | OK_REFUSED | service.no_such_file: \\10.255.255.1\share\x.csv is not a file |
| `http.preview.path.valid_file` | POST /uploads/preview | path = valid file | OK_HANDLED | upload.preview: 120 rows from 2026-11-18 to 2026-12-07 would be written. |
| `http.preview.path.windows_ini` | POST /uploads/preview | path = windows ini | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `http.preview.platform.auto` | POST /uploads/preview | platform='auto' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.platform.bogus` | POST /uploads/preview | platform='bogus' | OK_REFUSED | service.unreadable_upload: unknown platform 'bogus'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `http.preview.platform.empty` | POST /uploads/preview | platform='' | INCONSISTENT | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. [same input, different answers (command:refuses, service:… |
| `http.preview.platform.generic` | POST /uploads/preview | platform='generic' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.platform.google_on_generic_file` | POST /uploads/preview | platform='google_ads' | OK_HANDLED | upload.preview: 20 rows from 2026-09-01 to 2026-09-10 would be written. |
| `http.preview.platform.long` | POST /uploads/preview | platform='pppppppppppppppppppppppppppppp' | OK_REFUSED | service.unreadable_upload: unknown platform 'pppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppppp… |
| `http.preview.platform.nul` | POST /uploads/preview | platform='\x00' | OK_REFUSED | service.unreadable_upload: unknown platform '\x00'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `http.preview.platform.rtl` | POST /uploads/preview | platform='\u202emeta' | OK_REFUSED | service.unreadable_upload: unknown platform '\u202emeta'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `http.preview.platform.traversal` | POST /uploads/preview | platform='../../x' | OK_REFUSED | service.unreadable_upload: unknown platform '../../x'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `http.preview.platform.wrong_case` | POST /uploads/preview | platform='META' | OK_REFUSED | service.unreadable_upload: unknown platform 'META'; choose from ('google_ads', 'meta', 'tiktok', 'amazon', 'generic') |
| `http.preview.size.declared_1_exabyte` | POST /uploads/preview | Content-Length 1152921504606846976 | OK_REFUSED | service.too_large: the body may be 268,435,456 bytes |
| `http.preview.size.declared_1gb` | POST /uploads/preview | Content-Length 1073741824 | OK_REFUSED | service.too_large: the body may be 268,435,456 bytes |
| `http.preview.size.declared_negative` | POST /uploads/preview | Content-Length -5 | OK_REFUSED | service.too_large: the body may be 268,435,456 bytes |
| `http.preview.size.declared_over_cap` | POST /uploads/preview | Content-Length 268435457 | OK_REFUSED | service.too_large: the body may be 268,435,456 bytes |
| `http.preview.size.declared_word` | POST /uploads/preview | Content-Length lots | OK_REFUSED | service.length: send a Content-Length |
| `http.preview.size.empty_body` | POST /uploads/preview | zero-length body | OK_REFUSED | service.unreadable_upload: no header row matched the generic mapping |
| `http.run.as_of.before_data` | GET /run | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.run.as_of.compact` | GET /run | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] |
| `http.run.as_of.empty` | GET /run | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.far_future` | GET /run | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.run.as_of.feb30` | GET /run | as_of='2026-02-30' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.fullwidth` | GET /run | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.future` | GET /run | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.run.as_of.huge` | GET /run | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.iso_week` | GET /run | as_of='2026-W37-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.run.as_of.month13` | GET /run | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.nul` | GET /run | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.padded` | GET /run | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.recent` | GET /run | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.run.as_of.repeated` | GET /run | as_of given twice, second one bad | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.rtl_mark` | GET /run | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.sql` | GET /run | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.text` | GET /run | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.tz_offset` | GET /run | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.as_of.unpadded` | GET /run | as_of='2026-9-5' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.run.as_of.year_one` | GET /run | as_of='0001-01-01' | OK_HANDLED | 202 then job done |
| `http.run.as_of.zero` | GET /run | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.run.show.arabic_digit` | GET /run | show='٣' | INCONSISTENT | accepted, should have been refused: {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"gr… |
| `http.run.show.empty` | GET /run | show='' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.exponent` | GET /run | show='1e3' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.float` | GET /run | show='1.5' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.hex` | GET /run | show='0x10' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.huge` | GET /run | show='99999999999999999999' | OK_HANDLED | 202 then job done |
| `http.run.show.int32_over` | GET /run | show='2147483648' | OK_HANDLED | 202 then job done |
| `http.run.show.leading_space` | GET /run | show=' 5' | SILENT | accepted, should have been refused: 202 then job done |
| `http.run.show.nan` | GET /run | show='NaN' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.negative` | GET /run | show='-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.run.show.negative_zero` | GET /run | show='-0' | OK_HANDLED | {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"groups":[{"kind":"available", |
| `http.run.show.nul` | GET /run | show='\x00' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.one` | GET /run | show='1' | OK_HANDLED | {"contract":"1.9.0","command":"run","as_of":"2026-12-08","data":{"quality":[],"totals":[],"groups":[{"kind":"available", |
| `http.run.show.plus_sign` | GET /run | show='+5' | SILENT | accepted, should have been refused: 202 then job done |
| `http.run.show.u32_over` | GET /run | show='4294967296' | OK_HANDLED | 202 then job done |
| `http.run.show.underscore` | GET /run | show='5_0' | SILENT | accepted, should have been refused: 202 then job done |
| `http.run.show.word` | GET /run | show='abc' | OK_REFUSED | service.bad_number: show must be a whole number |
| `http.run.show.zero` | GET /run | show='0' | OK_HANDLED | 202 then job done |
| `http.segments.as_of.before_data` | GET /segments/{id} | as_of='1900-01-01' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 1900-01-01 |
| `http.segments.as_of.compact` | GET /segments/{id} | as_of='20260915' | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-15 [same input, different answers (service:accepts, Rust client… |
| `http.segments.as_of.empty` | GET /segments/{id} | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.far_future` | GET /segments/{id} | as_of='9999-12-31' | SILENT | job j63 failed after 202: no campaign 'c1' as of 9999-12-31 |
| `http.segments.as_of.feb30` | GET /segments/{id} | as_of='2026-02-30' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (service:refuses, Rust client:accepts)] |
| `http.segments.as_of.fullwidth` | GET /segments/{id} | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.future` | GET /segments/{id} | as_of='2099-01-01' | SILENT | job j62 failed after 202: no campaign 'c1' as of 2099-01-01 |
| `http.segments.as_of.huge` | GET /segments/{id} | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.iso_week` | GET /segments/{id} | as_of='2026-W37-1' | INCONSISTENT | service.no_such_campaign: no campaign 'c1' has data as of 2026-09-07 [same input, different answers (service:accepts, Rust client… |
| `http.segments.as_of.month13` | GET /segments/{id} | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.nul` | GET /segments/{id} | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.padded` | GET /segments/{id} | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.recent` | GET /segments/{id} | as_of='yesterday' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 2026-12-07 |
| `http.segments.as_of.rtl_mark` | GET /segments/{id} | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.sql` | GET /segments/{id} | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.text` | GET /segments/{id} | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.tz_offset` | GET /segments/{id} | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.unpadded` | GET /segments/{id} | as_of='2026-9-5' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.as_of.year_one` | GET /segments/{id} | as_of='0001-01-01' | OK_REFUSED | service.no_such_campaign: no campaign 'c1' has data as of 0001-01-01 |
| `http.segments.as_of.zero` | GET /segments/{id} | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.segments.id.backslash` | GET /segments/{id} | id='c1%5Cx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%5Cx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.segments.id.dot` | GET /segments/{id} | id='.' | INCONSISTENT | service.no_such_campaign: no campaign '.' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.segments.id.dotdot` | GET /segments/{id} | id='..' | INCONSISTENT | service.no_such_campaign: no campaign '..' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.segments.id.double_slash` | GET /segments/{id} | id='c1//x' | INCONSISTENT | service.no_such_campaign: no campaign 'c1//x' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.segments.id.emoji` | GET /segments/{id} | id='%F0%9F%98%80' | INCONSISTENT | service.no_such_campaign: no campaign '%F0%9F%98%80' has been logged [same input, different answers (service:accepts, Rust client… |
| `http.segments.id.encoded_slash` | GET /segments/{id} | id='c1%2Fx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%2Fx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.segments.id.hash_char` | GET /segments/{id} | id='c1%23x' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%23x' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.segments.id.length_3000` | GET /segments/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | OK_REFUSED | service.no_such_campaign: no campaign 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `http.segments.id.length_70000` | GET /segments/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.segments.id.lone_percent` | GET /segments/{id} | id='%' | INCONSISTENT | service.no_such_campaign: no campaign '%' has been logged [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.segments.id.newline` | GET /segments/{id} | id='c1%0A' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%0A' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.segments.id.nul` | GET /segments/{id} | id='c1%00' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%00' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.segments.id.query_char` | GET /segments/{id} | id='c1%3Fx' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%3Fx' has been logged [same input, different answers (service:accepts, Rust client:refus… |
| `http.segments.id.rtl` | GET /segments/{id} | id='%E2%80%AEc1' | INCONSISTENT | service.no_such_campaign: no campaign '%E2%80%AEc1' has been logged [same input, different answers (service:accepts, Rust client:… |
| `http.segments.id.space` | GET /segments/{id} | id='c%201' | INCONSISTENT | service.no_such_campaign: no campaign 'c%201' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.segments.id.tab` | GET /segments/{id} | id='c1%09' | INCONSISTENT | service.no_such_campaign: no campaign 'c1%09' has been logged [same input, different answers (service:accepts, Rust client:refuse… |
| `http.segments.id.trailing_slash` | GET /segments/{id} | id='c1/' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.segments.id.traversal` | GET /segments/{id} | id='..%2F..%2Fhello' | INCONSISTENT | service.no_such_campaign: no campaign '..%2F..%2Fhello' has been logged [same input, different answers (service:accepts, Rust cli… |
| `http.segments.id.unknown` | GET /segments/{id} | id='nope' | OK_REFUSED | service.no_such_campaign: no campaign 'nope' has been logged |
| `http.segments.id.valid` | GET /segments/{id} | id='c1' | OK_HANDLED | {"contract":"1.9.0","command":"segments","as_of":"2026-12-08","data":{"subject":{"platform":"generic","account_key":""," |
| `http.segments.id.wrong_case` | GET /segments/{id} | id='C1' | OK_REFUSED | service.no_such_campaign: no campaign 'C1' has been logged |
| `http.shutdown.junk_body` | POST /shutdown | junk body | OK_HANDLED | service.stopping: The service is stopping. |
| `http.shutdown.no_auth` | POST /shutdown | no auth | OK_REFUSED | untyped body:  |
| `http.shutdown.wrong_type` | POST /shutdown | wrong type | OK_REFUSED | service.content_type: send application/json |
| `http.size.streamed_40mb_valid_rows` | POST /uploads/preview | 40 MB of valid rows, one repeated day (generated, never on disk) | CRASH | connection dropped without any reply |
| `http.track-record.as_of.before_data` | GET /track-record | as_of='1900-01-01' | OK_HANDLED | 202 then job done |
| `http.track-record.as_of.compact` | GET /track-record | as_of='20260915' | INCONSISTENT | accepted, should have been refused: 202 then job done [same input, different answers (command:refuses, service:accepts)] |
| `http.track-record.as_of.empty` | GET /track-record | as_of='' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.far_future` | GET /track-record | as_of='9999-12-31' | OK_HANDLED | 202 then job done |
| `http.track-record.as_of.feb30` | GET /track-record | as_of='2026-02-30' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.fullwidth` | GET /track-record | as_of='２０２６-０９-１５' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.future` | GET /track-record | as_of='2099-01-01' | OK_HANDLED | 202 then job done |
| `http.track-record.as_of.huge` | GET /track-record | as_of='999999999999999999999999999999999999999999999999999999999999' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.iso_week` | GET /track-record | as_of='2026-W37-1' | SILENT | accepted, should have been refused: 202 then job done |
| `http.track-record.as_of.month13` | GET /track-record | as_of='2026-13-01' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.nul` | GET /track-record | as_of='2026-09-15\x00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.padded` | GET /track-record | as_of=' 2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.recent` | GET /track-record | as_of='yesterday' | OK_HANDLED | 202 then job done |
| `http.track-record.as_of.rtl_mark` | GET /track-record | as_of='\u202e2026-09-15' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.sql` | GET /track-record | as_of="2026-09-15' OR 1=1--" | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.text` | GET /track-record | as_of='not-a-date' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.tz_offset` | GET /track-record | as_of='2026-09-15T00:00:00+14:00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.track-record.as_of.unpadded` | GET /track-record | as_of='2026-9-5' | INCONSISTENT | service.bad_date: as_of must be a day like 2026-03-02 [same input, different answers (command:accepts, service:refuses)] |
| `http.track-record.as_of.year_one` | GET /track-record | as_of='0001-01-01' | OK_HANDLED | 202 then job done |
| `http.track-record.as_of.zero` | GET /track-record | as_of='0000-00-00' | OK_REFUSED | service.bad_date: as_of must be a day like 2026-03-02 |
| `http.transport.gate.basic_scheme` | transport | basic scheme | OK_REFUSED | untyped body:  |
| `http.transport.gate.empty_host` | transport | empty host | OK_REFUSED | untyped body:  |
| `http.transport.gate.foreign_origin` | transport | foreign origin | OK_REFUSED | untyped body:  |
| `http.transport.gate.huge_header` | transport | huge header | OK_REFUSED | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.transport.gate.localhost_host` | transport | localhost host | OK_REFUSED | untyped body:  |
| `http.transport.gate.lowercase_scheme` | transport | lowercase scheme | OK_REFUSED | untyped body:  |
| `http.transport.gate.missing` | transport | missing | OK_REFUSED | untyped body:  |
| `http.transport.gate.null_origin` | transport | null origin | OK_REFUSED | untyped body:  |
| `http.transport.gate.scheme_only` | transport | scheme only | OK_REFUSED | untyped body:  |
| `http.transport.gate.unicode_token` | transport | unicode token | OK_REFUSED | untyped body:  |
| `http.transport.gate.wrong_host` | transport | wrong host | OK_REFUSED | untyped body:  |
| `http.transport.gate.wrong_token` | transport | wrong token | OK_REFUSED | untyped body:  |
| `http.transport.malformed.bare_method` | transport | bare method | OK_REFUSED | connection closed without a reply |
| `http.transport.malformed.duplicate_authorization` | transport | duplicate authorization | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.transport.malformed.duplicate_content_length` | transport | duplicate content length | OK_REFUSED | service.bad_body: id: Field required; verdict: Field required |
| `http.transport.malformed.garbage` | transport | garbage | OK_REFUSED | connection closed without a reply |
| `http.transport.malformed.header_with_nul` | transport | header with nul | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine… |
| `http.transport.malformed.header_without_colon` | transport | header without colon | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine… |
| `http.transport.malformed.http10` | transport | http10 | OK_REFUSED | untyped body:  |
| `http.transport.malformed.http2_preface` | transport | http2 preface | OK_REFUSED | connection closed without a reply |
| `http.transport.malformed.lf_only` | transport | lf only | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.transport.malformed.many_headers` | transport | many headers | OK_REFUSED | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.transport.method.brew_hello` | transport | BREW /hello | OK_REFUSED | untyped 501: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">       |
| `http.transport.method.connect_hello` | transport | CONNECT /hello | OK_REFUSED | untyped 501: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">       |
| `http.transport.method.delete_jobs_j1` | transport | DELETE /jobs/j1 | OK_REFUSED | service.method: DELETE is not allowed here |
| `http.transport.method.get_decision` | transport | GET /decision | OK_REFUSED | service.method: GET is not allowed here |
| `http.transport.method.get_shutdown` | transport | GET /shutdown | OK_REFUSED | service.method: GET is not allowed here |
| `http.transport.method.get_uploads_commit` | transport | GET /uploads/commit | OK_REFUSED | service.method: GET is not allowed here |
| `http.transport.method.get_uploads_preview` | transport | GET /uploads/preview | OK_REFUSED | service.method: GET is not allowed here |
| `http.transport.method.head_hello` | transport | HEAD /hello | OK_REFUSED | untyped body:  |
| `http.transport.method.options_hello` | transport | OPTIONS /hello | OK_REFUSED | service.method: OPTIONS is not allowed here |
| `http.transport.method.patch_hello` | transport | PATCH /hello | OK_REFUSED | service.method: PATCH is not allowed here |
| `http.transport.method.post_hello` | transport | POST /hello | OK_REFUSED | service.method: POST is not allowed here |
| `http.transport.method.post_home` | transport | POST /home | OK_REFUSED | service.method: POST is not allowed here |
| `http.transport.method.post_jobs` | transport | POST /jobs | OK_REFUSED | service.method: POST is not allowed here |
| `http.transport.method.post_run` | transport | POST /run | OK_REFUSED | service.method: POST is not allowed here |
| `http.transport.method.put_decision` | transport | PUT /decision | OK_REFUSED | service.method: PUT is not allowed here |
| `http.transport.method.trace_hello` | transport | TRACE /hello | OK_REFUSED | untyped 501: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">       |
| `http.transport.path.absolute_uri` | transport | GET http://127.0.0.1/hello | OK_REFUSED | service.no_route: no route 'http://127.0.0.1/hello' |
| `http.transport.path.asterisk` | transport | GET * | OK_REFUSED | service.no_route: no route '*' |
| `http.transport.path.dotdot` | transport | GET /../hello | OK_REFUSED | service.no_route: no route '../hello' |
| `http.transport.path.double_slash` | transport | GET //hello | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.transport.path.encoded_dotdot` | transport | GET /%2e%2e/hello | OK_REFUSED | service.no_route: no route '%2e%2e/hello' |
| `http.transport.path.encoded_nul` | transport | GET /hello%00 | OK_REFUSED | service.no_route: no route 'hello%00' |
| `http.transport.path.encoded_slash` | transport | GET /campaigns%2Fc1 | OK_REFUSED | service.no_route: no route 'campaigns%2Fc1' |
| `http.transport.path.extra_segment` | transport | GET /hello/extra | OK_REFUSED | service.no_route: no route 'hello/extra' |
| `http.transport.path.fragment` | transport | GET /hello#x | OK_REFUSED | service.no_route: no route 'hello#x' |
| `http.transport.path.length_70000` | transport | request line over 64 KiB | OK_REFUSED | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.transport.path.raw_high_bytes` | transport | request path with raw 0xff bytes | OK_REFUSED | service.no_route: no route 'ÿþ' |
| `http.transport.path.root` | transport | GET / | OK_REFUSED | service.no_route: no route '' |
| `http.transport.path.trailing_slash` | transport | GET /hello/ | OK_HANDLED | {"contract":"1.9.0","command":"hello","as_of":"2026-12-08","data":{"contract":"1.9.0","engine":"0.1.0","service_id":"d13 |
| `http.transport.path.unknown` | transport | GET /nope | OK_REFUSED | service.no_route: no route 'nope' |
| `http.transport.path.upper` | transport | GET /HELLO | OK_REFUSED | service.no_route: no route 'HELLO' |
| `http.transport.query.length_70000` | transport | query string over 64 KiB | OK_REFUSED | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.uploads.long_query` | GET /uploads | uploads with long query | OK_HANDLED | {"contract":"1.9.0","command":"uploads","as_of":"2026-12-08","data":{"uploads":[{"upload_id":"2ad8324c106e643c","file":" |
| `http.uploads.query_noise` | GET /uploads | uploads with query noise | OK_HANDLED | {"contract":"1.9.0","command":"uploads","as_of":"2026-12-08","data":{"uploads":[{"upload_id":"2ad8324c106e643c","file":" |
| `http.why.id.backslash` | GET /why/{id} | id='c1%5Cx' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%5Cx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.dot` | GET /why/{id} | id='.' | INCONSISTENT | service.no_such_estimate: no estimate matches '.' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.dotdot` | GET /why/{id} | id='..' | INCONSISTENT | service.no_such_estimate: no estimate matches '..' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.double_slash` | GET /why/{id} | id='c1//x' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1//x' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.emoji` | GET /why/{id} | id='%F0%9F%98%80' | INCONSISTENT | service.no_such_estimate: no estimate matches '%F0%9F%98%80' [same input, different answers (command:accepts, service:accepts, Ru… |
| `http.why.id.encoded_slash` | GET /why/{id} | id='c1%2Fx' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%2Fx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.hash_char` | GET /why/{id} | id='c1%23x' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%23x' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.length_3000` | GET /why/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | OK_REFUSED | service.no_such_estimate: no estimate matches 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… |
| `http.why.id.length_70000` | GET /why/{id} | id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' | INCONSISTENT | untyped body: <!DOCTYPE HTML> <html lang="en">     <head>         <meta charset="utf-8">         <title>Error response</title>   … |
| `http.why.id.lone_percent` | GET /why/{id} | id='%' | INCONSISTENT | service.no_such_estimate: no estimate matches '%' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.newline` | GET /why/{id} | id='c1%0A' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%0A' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.nul` | GET /why/{id} | id='c1%00' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%00' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.query_char` | GET /why/{id} | id='c1%3Fx' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%3Fx' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.rtl` | GET /why/{id} | id='%E2%80%AEc1' | INCONSISTENT | service.no_such_estimate: no estimate matches '%E2%80%AEc1' [same input, different answers (command:accepts, service:accepts, Rus… |
| `http.why.id.space` | GET /why/{id} | id='c%201' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c%201' [same input, different answers (command:accepts, service:accepts, Rust clie… |
| `http.why.id.tab` | GET /why/{id} | id='c1%09' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1%09' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.trailing_slash` | GET /why/{id} | id='c1/' | INCONSISTENT | service.no_such_estimate: no estimate matches 'c1' [same input, different answers (service:accepts, Rust client:refuses)] |
| `http.why.id.traversal` | GET /why/{id} | id='..%2F..%2Fhello' | INCONSISTENT | service.no_such_estimate: no estimate matches '..%2F..%2Fhello' [same input, different answers (command:accepts, service:accepts,… |
| `http.why.id.unknown` | GET /why/{id} | id='nope' | OK_REFUSED | service.no_such_estimate: no estimate matches 'nope' |
| `http.why.id.valid` | GET /why/{id} | a real estimate id | OK_HANDLED | {"contract":"1.9.0","command":"explain","as_of":"2026-12-08","data":{"estimate_id":"a70e8b1d4fe90db5","headline":{"code" |
| `http.why.id.wrong_case` | GET /why/{id} | id='C1' | OK_REFUSED | service.no_such_estimate: no estimate matches 'C1' |
| `ledger.command.directory_at_path` | ledger file | a directory where the ledger should be | CRASH | IOException: IO Error: Cannot open file |
| `ledger.command.locked_by_other_process` | ledger file | another process holds the ledger | OK_REFUSED | error: the ledger is in use by the adperf service or another process; run `adperf service stop` and try again |
| `ledger.command.missing` | ledger file | no ledger file | OK_REFUSED | error: Nothing has been uploaded yet. Upload an export to begin. |
| `ledger.command.old_schema` | ledger file | tables from an older schema | CRASH | BinderException: Binder Error: Referenced column "rows" not found in FROM |
| `ledger.command.other_database` | ledger file | a DuckDB file with unrelated tables | OK_REFUSED | error: Nothing has been uploaded yet. Upload an export to begin. |
| `ledger.command.random_bytes` | ledger file | 8 KiB of noise | CRASH | IOException: IO Error: The file |
| `ledger.command.read_only` | ledger file | a read-only ledger file | CRASH | IOException: IO Error: Cannot open file |
| `ledger.command.renamed_column` | ledger file | a ledger whose decisions table lost a column | CRASH | BinderException: Binder Error: Referenced column "verdict" not found in FROM |
| `ledger.command.seeded_copy` | ledger file | an intact ledger (control) | OK_HANDLED | {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_id":"r-ab22d0490e","verdict |
| `ledger.command.sqlite_file` | ledger file | a SQLite file | CRASH | Error: Failed to prepare query "SELECT name FROM sqlite_master WHERE |
| `ledger.command.truncated_half` | ledger file | the ledger cut in half | CRASH | IOException: IO Error: Could not read file |
| `ledger.command.truncated_to_header` | ledger file | the ledger cut to 4096 bytes | CRASH | IOException: IO Error: Could not read file |
| `ledger.command.wal_garbage` | ledger file | a valid ledger with a garbage write-ahead log | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"brief","as_of":"2026-12-08","data":{"items":[{"recommendation_… |
| `ledger.command.zero_bytes` | ledger file | a zero-byte ledger | CRASH | IOException: IO Error: The file |
| `ledger.serve.directory_at_path` | ledger file | a directory where the ledger should be | OK_REFUSED | error: IO Error: Cannot open file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led122\data\ledger.duckdb": Access is … |
| `ledger.serve.locked_by_other_process` | ledger file | another process holds the ledger | OK_REFUSED | error: the ledger C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led126\data\ledger.duckdb is in use by another process |
| `ledger.serve.missing` | ledger file | no ledger file | OK_HANDLED | {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"code":"no_uploads","say":{" |
| `ledger.serve.old_schema` | ledger file | tables from an older schema | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"… |
| `ledger.serve.other_database` | ledger file | a DuckDB file with unrelated tables | SILENT | accepted, should have been refused: {"contract":"1.9.0","command":"home","as_of":"2026-12-08","data":{"state":"empty","reason":{"… |
| `ledger.serve.random_bytes` | ledger file | 8 KiB of noise | OK_REFUSED | error: IO Error: The file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led112\data\ledger.duckdb" exists, but it is n… |
| `ledger.serve.read_only` | ledger file | a read-only ledger file | OK_REFUSED | error: IO Error: Cannot open file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led124\data\ledger.duckdb": Access is … |
| `ledger.serve.renamed_column` | ledger file | a ledger whose decisions table lost a column | CRASH | service.error: The service could not answer that. |
| `ledger.serve.seeded_copy` | ledger file | an intact ledger (control) | OK_HANDLED | 202 then job done |
| `ledger.serve.sqlite_file` | ledger file | a SQLite file | OK_REFUSED | error: Failed to prepare query "SELECT name FROM sqlite_master WHERE length(sql) > 0 AND type='table'": file is not a database |
| `ledger.serve.truncated_half` | ledger file | the ledger cut in half | SILENT | job j1 failed after 202: IO Error: Could not read all bytes from file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\le… |
| `ledger.serve.truncated_to_header` | ledger file | the ledger cut to 4096 bytes | OK_REFUSED | error: IO Error: Could not read file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led116\data\ledger.duckdb" (error i… |
| `ledger.serve.wal_garbage` | ledger file | a valid ledger with a garbage write-ahead log | SILENT | accepted, should have been refused: 202 then job done |
| `ledger.serve.zero_bytes` | ledger file | a zero-byte ledger | OK_REFUSED | error: IO Error: The file "C:\Users\ching\AppData\Local\Temp\adperf-sweep-x9w6fogd\led110\data\ledger.duckdb" exists, but it is n… |
| `state.brief.bom` | service state file (brief) | UTF-8 BOM before the JSON | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.closed_port` | service state file (brief) | pid alive, nothing listening | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.directory` | service state file (brief) | a directory named service.json | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.empty` | service state file (brief) | zero-byte state file | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.extra_field` | service state file (brief) | an unknown extra field | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.garbage` | service state file (brief) | random bytes | OK_REFUSED | error: 'utf-8' codec can't decode byte 0x80 in position 128: invalid start byte |
| `state.brief.invalid_utf8` | service state file (brief) | invalid UTF-8 inside JSON | OK_REFUSED | error: 'utf-8' codec can't decode byte 0xff in position 9: invalid start byte |
| `state.brief.json_array` | service state file (brief) | a JSON array | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.listener_garbage` | service state file (brief) | pid alive, port answers non-HTTP bytes | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.listener_junk200` | service state file (brief) | pid alive, port answers 200 with a non-JSON body | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.listener_silent` | service state file (brief) | pid alive, port accepts and never answers | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.listener_wrong_contract` | service state file (brief) | pid alive, port answers JSON of another contract | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.missing_fields` | service state file (brief) | only a pid | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.pid_beyond_int64` | service state file (brief) | pid 2**70 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.pid_dead` | service state file (brief) | a pid that is not running | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.pid_huge` | service state file (brief) | pid 2**40 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.pid_negative` | service state file (brief) | pid -1 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.pid_zero` | service state file (brief) | pid 0 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.port_negative` | service state file (brief) | port -5 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.port_one` | service state file (brief) | port 1 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.port_too_big` | service state file (brief) | port 70000 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.port_zero` | service state file (brief) | port 0 | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.size_5mb` | service state file (brief) | a 5 MB state file | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.token_crlf` | service state file (brief) | token with CR LF | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.token_empty` | service state file (brief) | empty token | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.token_unicode` | service state file (brief) | non-ASCII token | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.truncated` | service state file (brief) | truncated JSON | OK_HANDLED | Brief for 2026-12-08 |
| `state.brief.wrong_types` | service state file (brief) | pid is a string | OK_HANDLED | Brief for 2026-12-08 |
| `state.status.bom` | service state file (status) | UTF-8 BOM before the JSON | OK_REFUSED | no service is running |
| `state.status.closed_port` | service state file (status) | pid alive, nothing listening | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.directory` | service state file (status) | a directory named service.json | OK_REFUSED | no service is running |
| `state.status.empty` | service state file (status) | zero-byte state file | OK_REFUSED | no service is running |
| `state.status.extra_field` | service state file (status) | an unknown extra field | OK_REFUSED | no service is running |
| `state.status.garbage` | service state file (status) | random bytes | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: |
| `state.status.invalid_utf8` | service state file (status) | invalid UTF-8 inside JSON | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 9: invalid |
| `state.status.json_array` | service state file (status) | a JSON array | OK_REFUSED | no service is running |
| `state.status.listener_garbage` | service state file (status) | pid alive, port answers non-HTTP bytes | OK_REFUSED | service file found but port 64838 is answered by something else; it is stale |
| `state.status.listener_junk200` | service state file (status) | pid alive, port answers 200 with a non-JSON body | OK_REFUSED | service file found but port 64879 is answered by something else; it is stale |
| `state.status.listener_silent` | service state file (status) | pid alive, port accepts and never answers | OK_REFUSED | service pid 52156 is running but did not answer in time; it is busy |
| `state.status.listener_wrong_contract` | service state file (status) | pid alive, port answers JSON of another contract | OK_REFUSED | service file found but port 64887 is answered by something else; it is stale |
| `state.status.missing_fields` | service state file (status) | only a pid | OK_REFUSED | no service is running |
| `state.status.pid_beyond_int64` | service state file (status) | pid 2**70 | OK_REFUSED | service file found but pid 1180591620717411303424 is not answering; it is stale |
| `state.status.pid_dead` | service state file (status) | a pid that is not running | OK_REFUSED | service file found but pid 999999 is not answering; it is stale |
| `state.status.pid_huge` | service state file (status) | pid 2**40 | OK_REFUSED | service file found but pid 1099511627776 is not answering; it is stale |
| `state.status.pid_negative` | service state file (status) | pid -1 | OK_REFUSED | service file found but pid -1 is not answering; it is stale |
| `state.status.pid_zero` | service state file (status) | pid 0 | OK_REFUSED | service file found but pid 0 is not answering; it is stale |
| `state.status.port_negative` | service state file (status) | port -5 | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.port_one` | service state file (status) | port 1 | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.port_too_big` | service state file (status) | port 70000 | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.port_zero` | service state file (status) | port 0 | OK_REFUSED | service pid 52156 is running but did not answer in time; it is busy |
| `state.status.size_5mb` | service state file (status) | a 5 MB state file | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.token_crlf` | service state file (status) | token with CR LF | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.token_empty` | service state file (status) | empty token | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.token_unicode` | service state file (status) | non-ASCII token | OK_REFUSED | service file found but pid 52156 is not answering; it is stale |
| `state.status.truncated` | service state file (status) | truncated JSON | OK_REFUSED | no service is running |
| `state.status.wrong_types` | service state file (status) | pid is a string | OK_REFUSED | no service is running |
| `state.stop.bom` | service state file (stop) | UTF-8 BOM before the JSON | OK_HANDLED | no service is running |
| `state.stop.closed_port` | service state file (stop) | pid alive, nothing listening | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.directory` | service state file (stop) | a directory named service.json | OK_HANDLED | no service is running |
| `state.stop.empty` | service state file (stop) | zero-byte state file | OK_HANDLED | no service is running |
| `state.stop.extra_field` | service state file (stop) | an unknown extra field | OK_HANDLED | no service is running |
| `state.stop.garbage` | service state file (stop) | random bytes | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 128: |
| `state.stop.invalid_utf8` | service state file (stop) | invalid UTF-8 inside JSON | CRASH | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 9: invalid |
| `state.stop.json_array` | service state file (stop) | a JSON array | OK_HANDLED | no service is running |
| `state.stop.listener_garbage` | service state file (stop) | pid alive, port answers non-HTTP bytes | OK_HANDLED | removed a stale service file; port 64840 is answered by something else |
| `state.stop.listener_junk200` | service state file (stop) | pid alive, port answers 200 with a non-JSON body | OK_HANDLED | removed a stale service file; port 64881 is answered by something else |
| `state.stop.listener_silent` | service state file (stop) | pid alive, port accepts and never answers | OK_REFUSED | error: the service did not stop in time |
| `state.stop.listener_wrong_contract` | service state file (stop) | pid alive, port answers JSON of another contract | OK_HANDLED | removed a stale service file; port 64896 is answered by something else |
| `state.stop.missing_fields` | service state file (stop) | only a pid | OK_HANDLED | no service is running |
| `state.stop.pid_beyond_int64` | service state file (stop) | pid 2**70 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.pid_dead` | service state file (stop) | a pid that is not running | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.pid_huge` | service state file (stop) | pid 2**40 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.pid_negative` | service state file (stop) | pid -1 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.pid_zero` | service state file (stop) | pid 0 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.port_negative` | service state file (stop) | port -5 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.port_one` | service state file (stop) | port 1 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.port_too_big` | service state file (stop) | port 70000 | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.port_zero` | service state file (stop) | port 0 | OK_REFUSED | error: the service did not stop in time |
| `state.stop.size_5mb` | service state file (stop) | a 5 MB state file | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.token_crlf` | service state file (stop) | token with CR LF | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.token_empty` | service state file (stop) | empty token | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.token_unicode` | service state file (stop) | non-ASCII token | OK_HANDLED | removed a stale service file; no service was running |
| `state.stop.truncated` | service state file (stop) | truncated JSON | OK_HANDLED | no service is running |
| `state.stop.wrong_types` | service state file (stop) | pid is a string | OK_HANDLED | no service is running |
