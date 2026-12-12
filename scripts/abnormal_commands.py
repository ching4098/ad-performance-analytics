from __future__ import annotations

import json
import os
import re
import socket
import stat
import subprocess
import threading
import uuid
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path

from abnormal_http import (
    AS_OF,
    LIMIT_RANGE,
    NUMBERS,
    client_count,
    client_id,
    client_note,
    resolved,
)
from abnormal_world import (
    PYTHON,
    Case,
    CommandRun,
    Expect,
    Seen,
    World,
    preview_text,
    run_command,
    seen_http,
)

FRAME = re.compile(r"([\w:\\/. -]*adperf[\\/][\w\\/]+\.py)[:\", ]+\s*(?:line )?(\d+)")
ERROR_LINE = re.compile(r"^\W*([A-Za-z_.]*(?:Error|Exception|Exit|Interrupt))\b.*$")
STARTUP_FAILURE = re.compile(
    r"ModuleNotFoundError: No module named|No module named '?adperf|can't open file|Fatal Python error"
)
CLEAN = re.compile(r"[│┌└┐┘─╭╮╰╯]")


def first_message(text: str) -> str:
    for line in text.splitlines():
        cleaned = CLEAN.sub("", line).strip()
        if (
            cleaned
            and cleaned not in ("Error", "Usage")
            and not cleaned.startswith(("Usage:", "Try "))
            and any(c.isalpha() for c in cleaned)
        ):
            return cleaned[:160]
    return ""


def crash_detail(text: str) -> str:
    frames = FRAME.findall(text)
    where = ""
    if frames:
        file, line = frames[-1]
        where = " at " + file.replace("\\", "/").split("adperf/")[-1] + ":" + line
    errors = [m.group(0).strip() for m in map(ERROR_LINE.match, text.splitlines()) if m]
    return (errors[-1] if errors else "traceback")[:140] + where


def seen_command(run: CommandRun) -> Seen:
    if run.code is None:
        return Seen("hang", f"no exit within {run.elapsed:.0f}s")
    text = run.err + "\n" + run.out
    if STARTUP_FAILURE.search(text):
        return Seen("refused", "fixture: command did not start: " + first_message(text))
    if "Traceback (most recent call last)" in text:
        return Seen("crash", crash_detail(text), str(run.code))
    if run.code == 0:
        return Seen("handled", first_message(run.out)[:120], "0")
    message = first_message(run.err) or first_message(run.out)
    if not message:
        return Seen("silent", f"exit {run.code} with no message", str(run.code))
    return Seen("refused", message, str(run.code))


Prep = Callable[[World, dict[str, str], Path], Callable[[], None] | None]


def cmd(
    id: str,
    entry: str,
    family: str,
    input: str,
    expect: Expect,
    args: Callable[..., list[str]] | list[str],
    *,
    group: str | None = None,
    client: Expect | None = None,
    stdin: bytes = b"",
    env: dict[str, str] | None = None,
    seeded: bool = True,
    prep: Prep | None = None,
    deadline: float = 150.0,
) -> Case:
    def run(w: World) -> Seen:
        environment, base = w.command_env("cmd", seeded)
        environment.update(env or {})
        cleanup = prep(w, environment, base) if prep else None
        try:
            argv = args(w) if callable(args) else args
            return seen_command(run_command(argv, environment, base, stdin, deadline))
        finally:
            if cleanup:
                cleanup()

    return Case(id, entry, "command", family, input, expect, run, group, client, deadline + 30)


def custom(
    id: str,
    entry: str,
    family: str,
    input: str,
    expect: Expect,
    run: Callable[[World], Seen],
    group: str | None = None,
    deadline: float = 300.0,
) -> Case:
    return Case(id, entry, "command", family, input, expect, run, group, None, deadline)


COMMAND_DATES = [
    "empty",
    "text",
    "feb30",
    "month13",
    "zero",
    "year_one",
    "before_data",
    "future",
    "tz_offset",
    "compact",
    "unpadded",
    "fullwidth",
    "padded",
    "recent",
]
COMMAND_NUMBERS = [n for n in NUMBERS if n[1] != "\x00"]


def option_cases() -> Iterator[Case]:
    dated = [
        ("run", "run", "run", "--as-of"),
        ("capabilities", "capabilities", "capabilities", "--as-of"),
        ("track-record", "track-record", "track-record", "--as-of"),
        ("brief", "brief", "brief", "--as-of"),
        ("changes", "changes", "changes", "--as-of"),
    ]
    for sub, entry, op, flag in dated:
        for name, value, expect in AS_OF:
            if name not in COMMAND_DATES:
                continue
            yield cmd(
                f"cmd.{sub}.as_of.{name}",
                f"command {entry}",
                "option.as_of",
                f"{flag}={value[:40]!r}",
                expect,
                lambda w, s=sub, v=value, f=flag: [s, f"{f}={resolved(v, w)}"],
                group=f"{op}|as_of={name}",
            )
    for name, value, expect in AS_OF:
        if name in COMMAND_DATES:
            yield cmd(
                f"cmd.changes.since.{name}",
                "command changes",
                "option.since",
                f"--since={value[:40]!r}",
                expect,
                lambda w, v=value: ["changes", f"--since={resolved(v, w)}"],
                group=f"changes|since={name}",
            )
    yield cmd(
        "cmd.changes.since_after_as_of",
        "command changes",
        "option.since",
        "since later than as_of",
        "refuse",
        ["changes", "--since=2098-06-01"],
        group="changes|since_after_as_of",
    )
    for name, value, expect in COMMAND_NUMBERS:
        yield cmd(
            f"cmd.run.show.{name}",
            "command run",
            "option.show",
            f"--show={value!r}",
            expect,
            ["run", f"--show={value}"],
            group=f"run|show={name}",
        )
        yield cmd(
            f"cmd.brief.limit.{name}",
            "command brief",
            "option.limit",
            f"--limit={value!r}",
            expect,
            ["brief", f"--limit={value}"],
            group=f"brief|limit={name}",
            client=client_count(value, LIMIT_RANGE),
        )
    for sub in ("run", "brief", "capabilities", "track-record", "changes"):
        yield cmd(
            f"cmd.{sub}.valid_json",
            f"command {sub}",
            "option.json",
            "--json on a seeded ledger",
            "handle",
            [sub, "--json"],
        )
    yield cmd("cmd.no_arguments", "command (root)", "usage", "no arguments", "either", [])
    yield cmd(
        "cmd.unknown_command",
        "command (root)",
        "usage",
        "an unknown command",
        "refuse",
        ["frobnicate"],
    )
    yield cmd(
        "cmd.unknown_option",
        "command run",
        "usage",
        "an unknown option",
        "refuse",
        ["run", "--nope"],
    )
    yield cmd(
        "cmd.run.extra_argument",
        "command run",
        "usage",
        "an extra positional",
        "refuse",
        ["run", "extra"],
    )
    yield cmd(
        "cmd.run.as_of_twice",
        "command run",
        "option.as_of",
        "--as-of twice, second bad",
        "refuse",
        ["run", "--as-of=2026-01-01", "--as-of=nope"],
    )


def explain_cases() -> Iterator[Case]:
    values = [
        ("empty", ""),
        ("unknown", "nope"),
        ("traversal", "../../etc/passwd"),
        ("long_8000", "a" * 8000),
        ("rtl", "‮abc"),
        ("emoji", "😀"),
        ("sql", "x' OR '1'='1"),
        ("space", "a b"),
        ("dash_leading", "--help"),
    ]
    for name, value in values:
        yield cmd(
            f"cmd.explain.id.{name}",
            "command explain",
            "arg.id",
            f"id={value[:40]!r}",
            "refuse",
            ["explain", "--", value],
            group=f"why|id={name}",
        )
    yield cmd(
        "cmd.explain.valid",
        "command explain",
        "arg.id",
        "a real estimate id",
        "handle",
        lambda w: ["explain", w.ests[0]],
    )


def decision_cases() -> Iterator[Case]:
    ids = [
        ("id_empty", ""),
        ("id_unknown", "r-0000000000"),
        ("id_traversal", "../../etc/passwd"),
        ("id_underscore", "r_1"),
        ("id_65_chars", "a" * 65),
        ("id_8000_chars", "a" * 8000),
        ("id_rtl", "‮r-1"),
        ("id_emoji", "r-😀"),
        ("id_sql", "x' OR '1'='1"),
    ]
    for name, value in ids:
        yield cmd(
            f"cmd.approve.{name}",
            "command recommend approve",
            "arg.id",
            f"id={value[:30]!r}",
            "refuse",
            ["recommend", "approve", "--", value],
            group=f"decision|{name}",
            client=client_id(value),
        )
    notes: list[tuple[str, str, Expect]] = [
        ("note_empty", "", "handle"),
        ("note_500", "n" * 500, "handle"),
        ("note_501", "n" * 501, "refuse"),
        ("note_8000", "n" * 8000, "refuse"),
        ("note_tab", "a\tb", "refuse"),
        ("note_newline", "later\nplease", "handle"),
        ("note_bel", "a\u0007b", "refuse"),
        ("note_emoji", "ok 😀", "handle"),
        ("note_rtl", "‮evil", "either"),
    ]
    for name, value, expect in notes:
        yield cmd(
            f"cmd.approve.{name}",
            "command recommend approve",
            "option.note",
            f"note={value[:30]!r}",
            expect,
            lambda w, v=value: ["recommend", "approve", w.recs[0], f"--note={v}"],
            group=f"decision|{name}",
            client=client_note(value),
        )
    yield cmd(
        "cmd.reject.valid",
        "command recommend reject",
        "arg.id",
        "a real recommendation",
        "handle",
        lambda w: ["recommend", "reject", w.recs[1]],
    )
    for name, value in ids:
        yield cmd(
            f"cmd.undo.{name}",
            "command recommend undo",
            "arg.id",
            f"id={value[:30]!r}",
            "refuse",
            ["recommend", "undo", "--", value],
        )
    yield cmd(
        "cmd.undo.pending",
        "command recommend undo",
        "arg.id",
        "a recommendation with no decision",
        "either",
        lambda w: ["recommend", "undo", w.recs[0]],
    )
    yield cmd(
        "cmd.undo.json_unknown",
        "command recommend undo",
        "option.json",
        "unknown id with --json",
        "refuse",
        ["recommend", "undo", "--json", "r-0000000000"],
    )
    yield cmd(
        "cmd.approve.then_reject",
        "command recommend approve",
        "arg.id",
        "approve then reject",
        "either",
        lambda w: ["recommend", "reject", w.recs[0]],
    )


def upload_cases() -> Iterator[Case]:
    def fixture(w: World, name: str, blob: bytes) -> str:
        stem, dot, suffix = name.rpartition(".")
        target = w.fixtures / f"{stem}-{uuid.uuid4().hex[:12]}{dot}{suffix}"
        target.write_bytes(blob)
        return str(target)

    def good(w: World) -> str:
        return fixture(w, "preview.csv", preview_text().encode())

    def nocur(w: World) -> str:
        return fixture(w, "preview-nocur.csv", preview_text(False).encode())

    def up(w: World, *more: str, file: Callable[[World], str] = good) -> list[str]:
        return ["ingest", "upload", file(w), *more, "--yes"]

    for name, value, expect in [
        ("auto", "auto", "handle"),
        ("empty", "", "either"),
        ("generic", "generic", "handle"),
        ("bogus", "bogus", "refuse"),
        ("wrong_case", "META", "refuse"),
        ("traversal", "../../x", "refuse"),
        ("long", "p" * 5000, "refuse"),
        ("rtl", "‮meta", "refuse"),
    ]:
        yield cmd(
            f"cmd.upload.platform.{name}",
            "command ingest upload",
            "option.platform",
            f"--platform={value[:30]!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: up(w, f"--platform={v}"),
            seeded=False,
            group=f"upload|platform={name}",
        )
    for name, value, expect in AS_OF:
        if name not in COMMAND_DATES:
            continue
        yield cmd(
            f"cmd.upload.known_at.{name}",
            "command ingest upload",
            "option.known_at",
            f"--known-at={value[:40]!r}",
            "refuse" if name in ("future", "before_data", "year_one") else expect,
            lambda w, v=value: up(w, f"--known-at={resolved(v, w)}"),
            seeded=False,
            group=f"upload|known_at={name}",
        )
    for name, value, expect in [
        ("usd", "USD", "handle"),
        ("lower", "usd", "handle"),
        ("empty", "", "either"),
        ("unknown_code", "ZZZ", "either"),
        ("words", "US DOLLAR", "refuse"),
        ("symbol", "€", "refuse"),
        ("digits", "123", "refuse"),
        ("long", "U" * 10000, "refuse"),
        ("rtl", "‮USD", "refuse"),
        ("sql", "USD'; DROP TABLE x;--", "refuse"),
    ]:
        yield cmd(
            f"cmd.upload.currency.{name}",
            "command ingest upload",
            "option.currency",
            f"--currency={value[:30]!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: up(w, f"--currency={v}", "--platform=generic", file=nocur),
            seeded=False,
            group=f"upload|currency={name}",
        )
    for name, value, expect in [
        ("no_equals", "bad", "refuse"),
        ("empty_name", "=x", "refuse"),
        ("empty_header", "device=", "refuse"),
        ("unknown_name", "unknown=device", "refuse"),
        ("missing_header", "age=Age", "refuse"),
        ("typo_header", "device=devise", "refuse"),
        ("upper_name", "DEVICE=device", "either"),
        ("custom_name", "x_foo=device", "either"),
        ("equals_in_header", "device=a=b", "refuse"),
    ]:
        yield cmd(
            f"cmd.upload.dimension.{name}",
            "command ingest upload",
            "option.dimension",
            f"--dimension={value!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: up(w, f"--dimension={v}", "--platform=generic"),
            seeded=False,
            group=f"upload|dimension={name}",
        )
    yield cmd(
        "cmd.upload.file_missing",
        "command ingest upload",
        "arg.file",
        "a file that is not there",
        "refuse",
        ["ingest", "upload", "no-such-file.csv", "--yes"],
        seeded=False,
    )
    yield cmd(
        "cmd.upload.file_directory",
        "command ingest upload",
        "arg.file",
        "a directory",
        "refuse",
        lambda w: ["ingest", "upload", str(w.fixtures), "--yes"],
        seeded=False,
    )
    yield cmd(
        "cmd.upload.no_yes",
        "command ingest upload",
        "option.yes",
        "no --yes and no terminal",
        "refuse",
        lambda w: ["ingest", "upload", good(w)],
        seeded=False,
    )
    yield cmd(
        "cmd.upload.json_no_yes",
        "command ingest upload",
        "option.json",
        "--json without --yes",
        "handle",
        lambda w: ["ingest", "upload", good(w), "--json"],
        seeded=False,
    )
    yield cmd(
        "cmd.upload.valid",
        "command ingest upload",
        "arg.file",
        "a clean file",
        "handle",
        lambda w: up(w),
        seeded=False,
    )

    mappings: list[tuple[str, bytes | None, Expect]] = [
        ("missing", None, "refuse"),
        ("empty_yaml", b"", "refuse"),
        ("yaml_list", b"- a\n- b\n", "refuse"),
        ("yaml_scalar", b"just text\n", "refuse"),
        ("binary", os.urandom(0) + bytes(range(256)), "refuse"),
        ("tabs_in_yaml", b"platform:\tx\n", "refuse"),
        ("no_columns", b"platform: x\n", "refuse"),
        ("columns_not_dict", b"platform: x\ncolumns: [a]\n", "refuse"),
        ("unknown_target", b"platform: x\ncolumns:\n  bogus: [a]\n", "refuse"),
        ("alias_in_list", b"platform: x\ncolumns:\n  date: [1, 2]\n", "refuse"),
        (
            "python_object_tag",
            b"platform: !!python/object/apply:os.getcwd []\ncolumns: {}\n",
            "refuse",
        ),
        (
            "anchor_bomb",
            b"a: &a [x, x, x, x, x, x, x, x, x]\nb: &b [*a, *a, *a, *a, *a, *a, *a, *a, *a]\nc: &c [*b, *b, *b, *b, *b, *b, *b, *b, *b]\nplatform: x\ncolumns: {date: *c}\n",
            "refuse",
        ),
        (
            "valid",
            b"platform: custom\ncolumns:\n  date: [date]\n  campaign_id: [campaign_id]\n  campaign_name: [campaign_name]\n  impressions: [impressions]\n  clicks: [clicks]\n  spend: [spend]\n  currency: [currency]\ndimensions:\n  device: [device]\n",
            "handle",
        ),
        ("utf16_yaml", "platform: x\n".encode("utf-16"), "refuse"),
    ]
    for name, blob, expect in mappings:

        def mapping_args(w: World, n: str = name, b: bytes | None = blob) -> list[str]:
            path = str(w.fixtures / "absent.yaml") if b is None else fixture(w, f"{n}.yaml", b)
            return up(w, f"--mapping={path}")

        yield cmd(
            f"cmd.upload.mapping.{name}",
            "command ingest upload",
            "option.mapping",
            f"mapping file: {name.replace('_', ' ')}",
            expect,
            mapping_args,
            seeded=False,
        )


def other_cases() -> Iterator[Case]:
    yield cmd(
        "cmd.sources_list",
        "command sources list",
        "usage",
        "no arguments",
        "handle",
        ["sources", "list"],
    )
    yield cmd(
        "cmd.version.json", "command version", "usage", "--json", "handle", ["version", "--json"]
    )
    source = "{source}"
    other: list[tuple[str, list[str], Expect]] = [
        ("fetch_unknown", ["fetch", "no-such-source"], "refuse"),
        ("fetch_empty_name", ["fetch", ""], "refuse"),
        ("fetch_traversal", ["fetch", "../../x"], "refuse"),
        ("fetch_bad_option", ["fetch", source, "-o", "novalue"], "refuse"),
        ("fetch_empty_key", ["fetch", source, "-o", "=x"], "refuse"),
        ("fetch_unknown_option", ["fetch", source, "-o", "zzz=1"], "refuse"),
        ("load_unknown", ["load", "no-such-source"], "refuse"),
        ("load_nothing_landed", ["load", source], "refuse"),
        ("load_no_args", ["load"], "refuse"),
        ("build_empty", ["build"], "either"),
        ("query_empty", ["query", ""], "either"),
        ("query_syntax", ["query", "SELEC nothing"], "refuse"),
        ("query_divide_zero", ["query", "SELECT 1/0"], "either"),
        ("query_multi", ["query", "SELECT 1; SELECT 2"], "either"),
        ("query_max_rows_negative", ["query", "SELECT 1", "--max-rows=-5"], "refuse"),
        ("query_max_rows_huge", ["query", "SELECT 1", "--max-rows=99999999999999999999"], "refuse"),
        ("query_unknown_table", ["query", "SELECT * FROM nope"], "refuse"),
        ("query_long", ["query", "SELECT " + "1+" * 3000 + "1"], "either"),
        ("analyze_ctr_unknown_dataset", ["analyze", "ctr", "--dataset=../x"], "refuse"),
        ("analyze_ctr_negative_limit", ["analyze", "ctr", "--limit=-1"], "refuse"),
        ("analyze_ctr_zero_limit", ["analyze", "ctr", "--limit=0"], "refuse"),
        ("analyze_uplift_bad_method", ["analyze", "uplift", "--method=bogus"], "refuse"),
        (
            "analyze_uplift_sql_outcome",
            ["analyze", "uplift", "--outcome=visit; DROP TABLE x"],
            "refuse",
        ),
        ("analyze_uplift_sql_dataset", ["analyze", "uplift", "--dataset=x' OR '1'='1"], "refuse"),
        ("analyze_uplift_negative_limit", ["analyze", "uplift", "--limit=-5"], "refuse"),
        ("secret_set_unknown", ["secret", "set", "no-such-secret"], "refuse"),
        ("secret_set_empty_name", ["secret", "set", ""], "refuse"),
        ("secret_delete_unknown", ["secret", "delete", "no-such-secret"], "refuse"),
        ("secret_delete_traversal", ["secret", "delete", "../x"], "refuse"),
        ("secret_status", ["secret", "status"], "handle"),
        ("service_status_none", ["service", "status"], "refuse"),
        ("service_stop_none", ["service", "stop"], "handle"),
        ("service_unknown_subcommand", ["service", "bogus"], "refuse"),
    ]
    for name, args, expect in other:

        def resolve_args(w: World, a: list[str] = args) -> list[str]:
            from adperf.sources.base import all_sources

            name_ = all_sources()[0].name
            return [name_ if x == source else x for x in a]

        yield cmd(
            f"cmd.other.{name}",
            "command "
            + " ".join(args[:2] if args[0] in ("service", "secret", "analyze") else args[:1]),
            "usage",
            " ".join(args)[:60],
            expect,
            resolve_args,
            seeded=False,
        )
    for name, blob in [
        ("ascii", b"x"),
        ("empty", b""),
        ("huge", b"a" * 5_000_000),
        ("nul", b"a\x00b"),
        ("binary", bytes(range(256))),
    ]:
        yield cmd(
            f"cmd.secret_set.stdin_{name}",
            "command secret set",
            "stdin",
            f"stdin: {name}",
            "refuse",
            ["secret", "set", "no-such-secret"],
            stdin=blob,
            seeded=False,
        )


def hold_ledger(path: Path) -> subprocess.Popen[bytes]:
    proc = subprocess.Popen(
        [
            PYTHON,
            "-c",
            "import duckdb,sys,time\nc=duckdb.connect(sys.argv[1])\nprint('held',flush=True)\ntime.sleep(300)",
            str(path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )
    assert proc.stdout is not None
    proc.stdout.readline()
    return proc


def seed_ledger(w: World) -> bytes:
    return (w.root / "cmdseed" / "data" / "ledger.duckdb").read_bytes()


def put(data: Path, blob: bytes, name: str = "ledger.duckdb") -> Path:
    data.mkdir(parents=True, exist_ok=True)
    target = data / name
    target.write_bytes(blob)
    return target


def old_schema(data: Path) -> None:
    import duckdb

    data.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(data / "ledger.duckdb"))
    con.execute("CREATE SCHEMA engine")
    con.execute("CREATE TABLE engine.uploads (upload_id VARCHAR)")
    con.execute("CREATE TABLE engine.estimates (estimate_id VARCHAR, value DOUBLE)")
    con.execute("CREATE TABLE engine.decisions (id VARCHAR)")
    con.close()


def other_database(data: Path) -> None:
    import duckdb

    data.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(data / "ledger.duckdb"))
    con.execute("CREATE TABLE unrelated (a INTEGER)")
    con.close()


def drop_column(data: Path, blob: bytes) -> None:
    import duckdb

    target = put(data, blob)
    con = duckdb.connect(str(target))
    con.execute("ALTER TABLE engine.decisions RENAME COLUMN verdict TO verdict_old")
    con.close()


LedgerPrep = Callable[[World, Path], Callable[[], None] | None]


def ledger_preps() -> list[tuple[str, str, Expect, LedgerPrep]]:
    def plain(f: Callable[[World, Path], object]) -> LedgerPrep:
        def run(w: World, data: Path) -> None:
            f(w, data)

        return run

    def readonly(w: World, data: Path) -> Callable[[], None]:
        target = put(data, seed_ledger(w))
        os.chmod(target, stat.S_IREAD)
        return lambda: os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)

    def locked(w: World, data: Path) -> Callable[[], None]:
        target = put(data, seed_ledger(w))
        proc = hold_ledger(target)
        return lambda: stop(proc)

    def stop(proc: subprocess.Popen[bytes]) -> None:
        proc.kill()
        proc.wait()

    def directory(w: World, data: Path) -> None:
        (data / "ledger.duckdb").mkdir(parents=True)

    def wal(w: World, data: Path) -> None:
        put(data, seed_ledger(w))
        put(data, os.urandom(0) + bytes(range(256)) * 40, "ledger.duckdb.wal")

    return [
        (
            "seeded_copy",
            "an intact ledger (control)",
            "handle",
            plain(lambda w, d: put(d, seed_ledger(w))),
        ),
        (
            "missing",
            "no ledger file",
            "either",
            plain(lambda w, d: d.mkdir(parents=True, exist_ok=True)),
        ),
        ("zero_bytes", "a zero-byte ledger", "refuse", plain(lambda w, d: put(d, b""))),
        (
            "random_bytes",
            "8 KiB of noise",
            "refuse",
            plain(lambda w, d: put(d, bytes(range(256)) * 32)),
        ),
        (
            "truncated_half",
            "the ledger cut in half",
            "refuse",
            plain(lambda w, d: put(d, seed_ledger(w)[: len(seed_ledger(w)) // 2])),
        ),
        (
            "truncated_to_header",
            "the ledger cut to 4096 bytes",
            "refuse",
            plain(lambda w, d: put(d, seed_ledger(w)[:4096])),
        ),
        (
            "sqlite_file",
            "a SQLite file",
            "refuse",
            plain(lambda w, d: put(d, b"SQLite format 3\x00" + bytes(100))),
        ),
        ("wal_garbage", "a valid ledger with a garbage write-ahead log", "refuse", wal),
        ("directory_at_path", "a directory where the ledger should be", "refuse", directory),
        ("read_only", "a read-only ledger file", "refuse", readonly),
        ("locked_by_other_process", "another process holds the ledger", "refuse", locked),
        ("old_schema", "tables from an older schema", "refuse", plain(lambda w, d: old_schema(d))),
        (
            "renamed_column",
            "a ledger whose decisions table lost a column",
            "refuse",
            plain(lambda w, d: drop_column(d, seed_ledger(w))),
        ),
        (
            "other_database",
            "a DuckDB file with unrelated tables",
            "refuse",
            plain(lambda w, d: other_database(d)),
        ),
    ]


def ledger_cases() -> Iterator[Case]:
    for name, text, expect, prep in ledger_preps():

        def via_command(w: World, p: LedgerPrep = prep) -> Seen:
            env, base = w.command_env("led", seeded=False)
            cleanup = p(w, base / "data")
            try:
                return seen_command(run_command(["brief", "--json"], env, base, deadline=150))
            finally:
                if cleanup:
                    cleanup()

        def via_serve(w: World, p: LedgerPrep = prep) -> Seen:
            svc = w.fresh_service("led")
            cleanup = p(w, svc.data)
            try:
                if not svc.start(deadline=60):
                    if svc.proc is not None and svc.proc.poll() is None:
                        return Seen("hang", "serve neither started nor exited in 60s")
                    return seen_command(svc.collect_exit())
                first = seen_http(svc, svc.get("readiness"))
                if first.verdict != "handled":
                    return first
                return seen_http(svc, svc.get("home"))
            finally:
                svc.stop()
                if cleanup:
                    cleanup()

        yield Case(
            f"ledger.command.{name}",
            "ledger file",
            "command",
            "ledger.file",
            text,
            expect,
            via_command,
            None if name in ("missing", "other_database") else f"ledger|{name}",
            None,
            200,
        )
        yield Case(
            f"ledger.serve.{name}",
            "ledger file",
            "service",
            "ledger.file",
            text,
            expect,
            via_serve,
            None if name in ("missing", "other_database") else f"ledger|{name}",
            None,
            200,
        )


def config_cases() -> Iterator[Case]:
    values: list[tuple[str, dict[str, str], Expect]] = [
        ("rate_limit_zero", {"ADPERF_RATE_LIMIT_PER_SEC": "0"}, "refuse"),
        ("rate_limit_negative", {"ADPERF_RATE_LIMIT_PER_SEC": "-1"}, "refuse"),
        ("rate_limit_word", {"ADPERF_RATE_LIMIT_PER_SEC": "fast"}, "refuse"),
        ("rate_burst_zero", {"ADPERF_RATE_LIMIT_BURST": "0"}, "refuse"),
        ("idle_negative", {"ADPERF_SERVICE_IDLE_SECONDS": "-5"}, "refuse"),
        ("idle_nan", {"ADPERF_SERVICE_IDLE_SECONDS": "nan"}, "refuse"),
        ("idle_inf", {"ADPERF_SERVICE_IDLE_SECONDS": "inf"}, "either"),
        ("idle_word", {"ADPERF_SERVICE_IDLE_SECONDS": "soon"}, "refuse"),
        ("retries_negative", {"ADPERF_MAX_RETRIES": "-1"}, "refuse"),
        ("retries_word", {"ADPERF_MAX_RETRIES": "many"}, "refuse"),
        ("retries_huge", {"ADPERF_MAX_RETRIES": "99999999999999999999"}, "either"),
        ("http_timeout_negative", {"ADPERF_HTTP_TIMEOUT": "-1"}, "refuse"),
        ("http_timeout_nan", {"ADPERF_HTTP_TIMEOUT": "nan"}, "refuse"),
        ("backoff_negative", {"ADPERF_BACKOFF_BASE": "-1"}, "refuse"),
        (
            "backoff_max_below_base",
            {"ADPERF_BACKOFF_BASE": "100", "ADPERF_BACKOFF_MAX": "1"},
            "refuse",
        ),
        ("cache_ttl_negative", {"ADPERF_CACHE_TTL_HOURS": "-1"}, "refuse"),
        ("origins_not_json", {"ADPERF_SERVICE_ORIGINS": "http://a.example"}, "refuse"),
        ("origins_wildcard", {"ADPERF_SERVICE_ORIGINS": '["*"]'}, "refuse"),
        ("origins_numbers", {"ADPERF_SERVICE_ORIGINS": "[1, 2]"}, "refuse"),
        ("origins_empty_string", {"ADPERF_SERVICE_ORIGINS": ""}, "either"),
        ("origins_valid", {"ADPERF_SERVICE_ORIGINS": '["http://localhost:1420"]'}, "handle"),
        ("data_dir_empty", {"ADPERF_DATA_DIR": ""}, "either"),
        ("data_dir_space", {"ADPERF_DATA_DIR": " "}, "either"),
        ("data_dir_is_file", {"ADPERF_DATA_DIR": "{file}"}, "refuse"),
        ("data_dir_invalid_chars", {"ADPERF_DATA_DIR": "a<b>c|d"}, "refuse"),
        ("data_dir_unicode", {"ADPERF_DATA_DIR": "{base}/データ/دیتا"}, "handle"),
        ("data_dir_long_path", {"ADPERF_DATA_DIR": "{base}/" + "/".join(["d" * 50] * 8)}, "either"),
        ("data_dir_traversal", {"ADPERF_DATA_DIR": "{base}/../outside-sweep"}, "either"),
        ("ledger_path_is_dir", {"ADPERF_LEDGER_PATH": "{base}"}, "refuse"),
        ("ledger_under_file", {"ADPERF_LEDGER_PATH": "{file}/ledger.duckdb"}, "refuse"),
        ("warehouse_path_is_dir", {"ADPERF_WAREHOUSE_PATH": "{base}"}, "refuse"),
        ("service_dir_is_file", {"ADPERF_SERVICE_DIR": "{file}"}, "refuse"),
        ("contact_crlf", {"ADPERF_CONTACT": "a@b\r\nX-Evil: 1"}, "refuse"),
        ("user_agent_crlf", {"ADPERF_USER_AGENT": "agent\r\nX-Evil: 1"}, "refuse"),
        ("unknown_variable", {"ADPERF_NOT_A_SETTING": "1"}, "handle"),
        ("gcp_project_empty", {"ADPERF_GCP_PROJECT": ""}, "handle"),
    ]
    for name, env, expect in values:

        def prep(
            w: World, environment: dict[str, str], base: Path, e: dict[str, str] = env
        ) -> None:
            plain_file = w.fixtures / "plain.txt"
            plain_file.write_text("x", encoding="utf-8")
            for key, value in e.items():
                environment[key] = value.replace("{file}", str(plain_file)).replace(
                    "{base}", str(base)
                )

        yield cmd(
            f"config.init.{name}",
            "env ADPERF_*",
            "config.env",
            ", ".join(f"{k}={v[:30]!r}" for k, v in env.items()),
            expect,
            ["init"],
            seeded=False,
            prep=prep,
        )

    def reserved(w: World, environment: dict[str, str], base: Path) -> None:
        environment["ADPERF_DATA_DIR"] = "CON"

    yield replace(
        cmd(
            "config.init.data_dir_reserved_name",
            "env ADPERF_*",
            "config.env",
            "ADPERF_DATA_DIR='CON'",
            "either",
            ["init"],
            seeded=False,
            prep=reserved,
        ),
        platforms=("nt",),
    )
    for name, blob in [
        ("invalid_utf8", b"ADPERF_DATA_DIR=\xff\xfe\n"),
        ("binary", bytes(range(256))),
        ("bad_line", b"NOT A KEY VALUE LINE\n"),
        ("override_dir", b"ADPERF_DATA_DIR=C:/sweep-should-not-exist\n"),
        ("bom", b"\xef\xbb\xbfADPERF_CONTACT=x@y\n"),
    ]:

        def env_file(w: World, environment: dict[str, str], base: Path, b: bytes = blob) -> None:
            base.mkdir(parents=True, exist_ok=True)
            (base / ".env").write_bytes(b)

        yield cmd(
            f"config.dotenv.{name}",
            "env ADPERF_*",
            "config.dotenv",
            f".env file: {name.replace('_', ' ')}",
            "either" if name in ("bom", "override_dir", "bad_line") else "refuse",
            ["version"] if False else ["init"],
            seeded=False,
            prep=env_file,
        )


class Dummy:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.port = self.sock.getsockname()[1]
        self.open: list[socket.socket] = []
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self) -> None:
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            self.open.append(conn)
            if self.mode == "garbage":
                conn.sendall(b"\x00\x01not http at all\r\n\r\n")
            elif self.mode == "junk200":
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello")
            elif self.mode == "json200":
                body = json.dumps({"contract": "9.9.9", "data": {}}).encode()
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(body) + body)

    def close(self) -> None:
        self.sock.close()
        for c in self.open:
            c.close()


def closed_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def state_cases() -> Iterator[Case]:
    def info(**over: object) -> bytes:
        base: dict[str, object] = {
            "pid": os.getpid(),
            "port": closed_port(),
            "token": "t",
            "service_id": "s",
            "engine": "0",
            "contract": "1.9.0",
        }
        base.update(over)
        return json.dumps(base).encode()

    entries: list[tuple[str, str, Callable[[], bytes] | str, str | None]] = [
        ("empty", "zero-byte state file", lambda: b"", None),
        ("garbage", "random bytes", lambda: bytes(range(256)), None),
        ("invalid_utf8", "invalid UTF-8 inside JSON", lambda: b'{"pid": "\xff"}', None),
        ("truncated", "truncated JSON", lambda: info()[:30], None),
        ("json_array", "a JSON array", lambda: b"[1,2,3]", None),
        ("wrong_types", "pid is a string", lambda: info(pid="abc"), None),
        ("missing_fields", "only a pid", lambda: b'{"pid": 1}', None),
        ("extra_field", "an unknown extra field", lambda: info(extra=1), None),
        ("bom", "UTF-8 BOM before the JSON", lambda: b"\xef\xbb\xbf" + info(), None),
        ("pid_negative", "pid -1", lambda: info(pid=-1), None),
        ("pid_zero", "pid 0", lambda: info(pid=0), None),
        ("pid_huge", "pid 2**40", lambda: info(pid=2**40), None),
        ("pid_beyond_int64", "pid 2**70", lambda: info(pid=2**70), None),
        ("pid_dead", "a pid that is not running", lambda: info(pid=999999), None),
        ("port_zero", "port 0", lambda: info(port=0), None),
        ("port_one", "port 1", lambda: info(port=1), None),
        ("port_too_big", "port 70000", lambda: info(port=70000), None),
        ("port_negative", "port -5", lambda: info(port=-5), None),
        ("token_empty", "empty token", lambda: info(token=""), None),
        (
            "token_unicode",
            "non-ASCII token",
            lambda: info(token="é€😀").decode("utf-8").encode("utf-8"),
            None,
        ),
        ("token_crlf", "token with CR LF", lambda: info(token="a\r\nX: b"), None),
        ("listener_silent", "pid alive, port accepts and never answers", lambda: b"", "silent"),
        ("listener_garbage", "pid alive, port answers non-HTTP bytes", lambda: b"", "garbage"),
        (
            "listener_junk200",
            "pid alive, port answers 200 with a non-JSON body",
            lambda: b"",
            "junk200",
        ),
        (
            "listener_wrong_contract",
            "pid alive, port answers JSON of another contract",
            lambda: b"",
            "json200",
        ),
        ("closed_port", "pid alive, nothing listening", lambda: info(), None),
        ("size_5mb", "a 5 MB state file", lambda: b" " * 5_000_000 + info(), None),
    ]
    for name, text, blob, mode in entries:
        for sub, args, expect in (
            ("status", ["service", "status"], "refuse"),
            ("stop", ["service", "stop"], "either"),
            ("brief", ["brief"], "either"),
        ):

            def prep(
                w: World,
                environment: dict[str, str],
                base: Path,
                b: Callable[[], bytes] | str = blob,
                m: str | None = mode,
            ) -> Callable[[], None]:
                dummy = Dummy(m) if m else None
                state_dir = base / "state"
                state_dir.mkdir(parents=True, exist_ok=True)
                payload = b() if callable(b) else b""
                if dummy is not None:
                    payload = info(port=dummy.port)
                (state_dir / "service.json").write_bytes(payload)
                return lambda: dummy.close() if dummy else None

            yield cmd(
                f"state.{sub}.{name}",
                f"service state file ({sub})",
                "state.file",
                text,
                expect,  # type: ignore[arg-type]
                args,
                prep=prep,
                group=f"state|{sub}|{name}",
                deadline=120,
            )

    def directory_prep(w: World, environment: dict[str, str], base: Path) -> None:
        (base / "state" / "service.json").mkdir(parents=True, exist_ok=True)

    for sub, args in (
        ("status", ["service", "status"]),
        ("stop", ["service", "stop"]),
        ("brief", ["brief"]),
    ):
        yield cmd(
            f"state.{sub}.directory",
            f"service state file ({sub})",
            "state.file",
            "a directory named service.json",
            "either",
            args,
            prep=directory_prep,
        )


def concurrency_cases() -> Iterator[Case]:
    def two_uploads(w: World) -> Seen:
        env, base = w.command_env("race", seeded=False)
        files = []
        for i in range(2):
            target = w.fixtures / f"race{i}-{w.unique('r')}.csv"
            target.write_text(preview_text().replace("c1", f"k{i}"), encoding="utf-8")
            files.append(target)
        results: list[CommandRun | None] = [None, None]

        def go(i: int) -> None:
            results[i] = run_command(
                ["ingest", "upload", str(files[i]), "--yes"], env, base, deadline=150
            )

        threads = [threading.Thread(target=go, args=(i,)) for i in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        seen = [seen_command(r) for r in results if r is not None]
        bad = [s for s in seen if s.verdict in ("crash", "hang", "silent")]
        if bad:
            return bad[0]
        after = seen_command(run_command(["brief", "--json"], env, base))
        if after.verdict in ("crash", "hang"):
            return Seen(after.verdict, "ledger unreadable after the race: " + after.detail)
        wins = sum(1 for s in seen if s.verdict == "handled")
        stored = run_command(["capabilities", "--json"], env, base)
        if stored.code not in (0, 1):
            return Seen("silent", "ledger damaged after two simultaneous writers")
        return Seen("handled", f"{wins} of 2 writers succeeded, the other refused cleanly")

    yield custom(
        "cmd.concurrent.two_uploads_same_ledger",
        "command ingest upload",
        "concurrency",
        "two writers on one ledger at once",
        "handle",
        two_uploads,
    )

    def upload_beside_service(w: World) -> Seen:
        svc = w.fresh_service("beside")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        try:
            target = w.fixtures / f"beside-{w.unique('b')}.csv"
            target.write_text(preview_text(), encoding="utf-8")
            mapping = w.fixtures / "beside.yaml"
            mapping.write_text(
                "platform: custom\ncolumns:\n  date: [date]\n  campaign_id: [campaign_id]\n  campaign_name: [campaign_name]\n  impressions: [impressions]\n  clicks: [clicks]\n  spend: [spend]\n  currency: [currency]\ndimensions:\n  device: [device]\n",
                encoding="utf-8",
            )
            env = dict(svc.env)
            run = run_command(
                ["ingest", "upload", str(target), f"--mapping={mapping}", "--yes"],
                env,
                svc.root,
                deadline=150,
            )
            return seen_command(run)
        finally:
            svc.stop()

    yield custom(
        "cmd.concurrent.local_write_while_service_runs",
        "command ingest upload",
        "concurrency",
        "a mapped upload (local path) while the service owns the ledger",
        "refuse",
        upload_beside_service,
    )

    def serve_twice(w: World) -> Seen:
        svc = w.fresh_service("twice")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        try:
            run = run_command(["serve"], dict(svc.env), svc.root, deadline=60)
            return seen_command(run)
        finally:
            svc.stop()

    yield custom(
        "cmd.concurrent.second_serve",
        "command serve",
        "concurrency",
        "a second serve on a ledger a service already owns",
        "refuse",
        serve_twice,
    )

    def served_commands(w: World) -> Seen:
        svc = w.fresh_service("served")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        try:
            from abnormal_world import seed_service

            recs, _ests, problem = seed_service(svc)
            if problem:
                return Seen("silent", problem)
            run = run_command(
                ["recommend", "approve", recs[0], "--note=" + "n" * 501],
                dict(svc.env),
                svc.root,
                deadline=150,
            )
            return seen_command(run)
        finally:
            svc.stop()

    yield custom(
        "cmd.served.note_501_through_service",
        "command recommend approve",
        "option.note",
        "a 501-character note, command talking to a running service",
        "refuse",
        served_commands,
        group="decision|served_note_501",
    )


def all_cases() -> list[Case]:
    groups = (
        option_cases,
        explain_cases,
        decision_cases,
        upload_cases,
        other_cases,
        ledger_cases,
        config_cases,
        state_cases,
        concurrency_cases,
    )
    return [c for g in groups for c in g()]
