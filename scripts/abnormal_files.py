from __future__ import annotations

import os
import random
import threading
import traceback
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from abnormal_world import Case, Expect, Seen, World, run_command, seen_http

QUIET_CODES = {"unknown_headers", "dropped_rows"}
HEADER = "date,campaign_id,campaign_name,impressions,clicks,spend,currency"


def day(i: int) -> str:
    return (date(2026, 9, 1) + timedelta(days=i)).isoformat()


def good_rows(n: int = 10, spend: str = "2.50", currency: str = "USD") -> list[str]:
    return [f"{day(i)},c1,Camp,{1000 + i},{50 + i},{spend},{currency}" for i in range(n)]


def csv(rows: list[str], header: str = HEADER, eol: str = "\n") -> bytes:
    return (eol.join([header, *rows]) + eol).encode("utf-8")


def noise(seed: int, size: int) -> bytes:
    return random.Random(seed).randbytes(size)


@dataclass(frozen=True)
class FileCase:
    id: str
    text: str
    data: Callable[[], bytes]
    expect: Expect
    rows: int | None = None
    want: str | None = None
    deep: Callable[[Any], str | None] | None = None
    platform: str = "auto"
    cmd: bool = False
    big: bool = False


def names_are(expected: str) -> Callable[[Any], str | None]:
    def check(prepared: Any) -> str | None:
        found = set(prepared.rows["campaign_name"].dropna())
        return (
            None
            if found == {expected}
            else f"campaign_name read as {sorted(found)[:3]!r}, expected {expected!r}"
        )

    return check


def spend_is(total: float) -> Callable[[Any], str | None]:
    def check(prepared: Any) -> str | None:
        got = float(prepared.rows["spend"].sum())
        return None if abs(got - total) < 1e-6 else f"spend read as {got}, expected {total}"

    return check


def many_columns() -> bytes:
    extra = ",".join(f"x{i}" for i in range(5000))
    pad = ",".join("1" for _ in range(5000))
    return csv([f"{r},{pad}" for r in good_rows()], HEADER + "," + extra)


def many_rows() -> bytes:
    rows = [f"{day(i % 60)},k{i},Camp,1000,50,2.5,USD" for i in range(100000)]
    return csv(rows)


def big_rows() -> bytes:
    megabytes = int(os.environ.get("ABNORMAL_BIG_MB", "48"))

    def chunks() -> Iterator[bytes]:
        yield (HEADER + "\n").encode()
        i = 0
        total = 0
        while total < megabytes * 1024 * 1024:
            block = "".join(
                f"{day(j % 60)},k{j},Camp,1000,50,2.5,USD\n" for j in range(i, i + 20000)
            ).encode()
            i += 20000
            total += len(block)
            yield block

    return b"".join(chunks())


def file_cases() -> list[FileCase]:
    g = good_rows
    cases = [
        FileCase("empty_file", "zero bytes", lambda: b"", "refuse", cmd=True),
        FileCase("whitespace_only", "only blank lines", lambda: b"\n\n  \n\t\n", "refuse"),
        FileCase("header_only", "header and no rows", lambda: csv([]), "refuse", cmd=True),
        FileCase("bom_only", "a UTF-8 BOM and nothing else", lambda: b"\xef\xbb\xbf", "refuse"),
        FileCase("nul_bytes", "a thousand NUL bytes", lambda: b"\x00" * 1000, "refuse"),
        FileCase(
            "random_binary",
            "4 KiB of seeded random bytes",
            lambda: noise(1, 4096),
            "refuse",
            cmd=True,
        ),
        FileCase(
            "png_header",
            "PNG signature plus noise",
            lambda: b"\x89PNG\r\n\x1a\n" + noise(2, 2000),
            "refuse",
        ),
        FileCase(
            "zip_workbook", "an xlsx-style zip", lambda: b"PK\x03\x04" + noise(3, 3000), "refuse"
        ),
        FileCase("json_document", "JSON in place of CSV", lambda: b'{"rows": [1, 2, 3]}', "refuse"),
        FileCase(
            "html_page",
            "an HTML error page saved as the export",
            lambda: b"<html><body>Login</body></html>",
            "refuse",
        ),
        FileCase(
            "utf16le_bom",
            "UTF-16 LE with BOM",
            lambda: b"\xff\xfe" + "\n".join([HEADER, *g()]).encode("utf-16-le"),
            "handle",
            10,
            cmd=True,
        ),
        FileCase(
            "utf16be_bom",
            "UTF-16 BE with BOM",
            lambda: b"\xfe\xff" + "\n".join([HEADER, *g()]).encode("utf-16-be"),
            "handle",
            10,
        ),
        FileCase(
            "utf16le_no_bom",
            "UTF-16 LE without BOM",
            lambda: "\n".join([HEADER, *g()]).encode("utf-16-le"),
            "refuse",
        ),
        FileCase(
            "latin1_with_utf8_bom",
            "Latin-1 bytes behind a UTF-8 BOM, campaign name Café",
            lambda: (
                b"\xef\xbb\xbf"
                + "\n".join([HEADER, *[r.replace("Camp", "Café") for r in g()]]).encode("latin-1")
            ),
            "handle",
            10,
            deep=names_are("Café"),
            cmd=True,
        ),
        FileCase(
            "latin1_plain",
            "Latin-1 with no BOM, campaign name Café",
            lambda: "\n".join([HEADER, *[r.replace("Camp", "Café") for r in g()]]).encode(
                "latin-1"
            ),
            "handle",
            10,
            deep=names_are("Café"),
        ),
        FileCase(
            "cp932_japanese",
            "Shift-JIS export with Japanese headers",
            lambda: "\n".join(
                [
                    "日付,campaign_id,campaign_name,インプレッション数,クリック数,消化金額,currency",
                    *[r.replace("Camp", "広告") for r in g()],
                ]
            ).encode("cp932"),
            "handle",
            10,
            deep=names_are("広告"),
        ),
        FileCase(
            "cr_only_lines",
            "CR-only line endings",
            lambda: csv(g(), eol="\r").replace(b"\r\r", b"\r"),
            "handle",
            10,
            cmd=True,
        ),
        FileCase("crlf_lines", "CRLF line endings", lambda: csv(g(), eol="\r\n"), "handle", 10),
        FileCase(
            "mixed_line_endings",
            "CR, LF and CRLF in one file",
            lambda: (
                HEADER.encode()
                + b"\r\n"
                + "\n".join(g(4)).encode()
                + b"\r"
                + "\r\n".join(g(10)[4:]).encode()
                + b"\n"
            ),
            "handle",
            10,
        ),
        FileCase(
            "quoted_newline",
            "a quoted campaign name with a line break",
            lambda: csv([r.replace("Camp", '"Camp\nTwo"') for r in g()]),
            "handle",
            10,
            deep=names_are("Camp\nTwo"),
        ),
        FileCase(
            "duplicate_header_spend",
            "two spend columns with different values",
            lambda: csv([r + ",9.99" for r in g()], HEADER + ",spend"),
            "either",
            want="*",
        ),
        FileCase(
            "exact_duplicate_rows", "every row twice", lambda: csv(g() + g()), "refuse", cmd=True
        ),
        FileCase(
            "negative_spend",
            "spend of -5",
            lambda: csv(g(spend="-5")),
            "either",
            want="impossible_counts",
        ),
        FileCase(
            "negative_impressions",
            "impressions of -100",
            lambda: csv([r.replace(",1000", ",-100", 1) for r in g()]),
            "either",
            want="impossible_counts",
        ),
        FileCase(
            "clicks_exceed_impressions",
            "clicks above impressions",
            lambda: csv([f"{day(i)},c1,Camp,10,500,2.5,USD" for i in range(10)]),
            "either",
            want="impossible_counts",
        ),
        FileCase(
            "mixed_currencies",
            "USD and EUR rows",
            lambda: csv([*g(5), *g(10, currency="EUR")[5:]]),
            "either",
            want="mixed_currency",
        ),
        FileCase(
            "currency_words",
            "currency column says dollars",
            lambda: csv(g(currency="dollars")),
            "either",
            want="*",
        ),
        FileCase(
            "meta_headers_as_google",
            "Meta headers uploaded as google_ads",
            lambda: csv(
                [f"{day(i)},Camp,1000,50,2.5" for i in range(10)],
                "Day,Campaign name,Impressions,Link clicks,Amount spent",
            ),
            "either",
            want="*",
            platform="google_ads",
        ),
        FileCase(
            "meta_headers_auto",
            "Meta headers, platform auto",
            lambda: csv(
                [f"{day(i)},Camp,1000,50,2.5" for i in range(10)],
                "Day,Campaign name,Impressions,Link clicks,Amount spent",
            ),
            "handle",
            10,
        ),
        FileCase(
            "spend_inf",
            "spend written as inf",
            lambda: csv(g(spend="inf")),
            "either",
            want="*",
            cmd=True,
        ),
        FileCase(
            "spend_nan", "spend written as nan", lambda: csv(g(spend="nan")), "either", want="*"
        ),
        FileCase(
            "spend_1e308",
            "spend of 1e308 on every row",
            lambda: csv(g(spend="1e308")),
            "either",
            want="*",
            cmd=True,
        ),
        FileCase(
            "spend_scientific",
            "spend written as 1e3",
            lambda: csv(g(spend="1e3")),
            "handle",
            10,
            deep=spend_is(10000.0),
        ),
        FileCase(
            "spend_european",
            "spend written 1.234,50 (European)",
            lambda: csv(g(spend='"1.234,50"')),
            "handle",
            10,
            deep=spend_is(12345.0),
            cmd=True,
        ),
        FileCase(
            "spend_symbols",
            "spend written $1,234.50",
            lambda: csv(g(spend='"$1,234.50"')),
            "handle",
            10,
            deep=spend_is(12345.0),
        ),
        FileCase(
            "spend_parentheses",
            "spend written (5.00) as accounting negatives",
            lambda: csv(g(spend="(5.00)")),
            "either",
            want="impossible_counts",
        ),
        FileCase(
            "spend_all_na", "spend n/a on every row", lambda: csv(g(spend="n/a")), "handle", 10
        ),
        FileCase(
            "spend_words",
            "spend 'lots' on every row",
            lambda: csv(g(spend="lots")),
            "either",
            want="unparsed_numbers",
        ),
        FileCase(
            "future_dates",
            "days in 2099",
            lambda: csv([f"2099-01-{i + 1:02d},c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "either",
            want="*",
            cmd=True,
        ),
        FileCase(
            "ancient_dates",
            "days in 1900",
            lambda: csv([f"1900-01-{i + 1:02d},c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "either",
            want="*",
        ),
        FileCase(
            "year_one_dates",
            "days in year 0001",
            lambda: csv([f"0001-01-{i + 1:02d},c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "either",
            want="*",
        ),
        FileCase(
            "tz_offset_dates",
            "ISO timestamps with +14:00",
            lambda: csv([f"{day(i)}T00:00:00+14:00,c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "either",
            want="*",
        ),
        FileCase(
            "excel_serial_dates",
            "dates as Excel serial numbers",
            lambda: csv([f"{46000 + i},c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "either",
            want="*",
        ),
        FileCase(
            "ddmm_dates",
            "dd/mm/yyyy dates, days 1 to 20",
            lambda: csv([f"{i + 1:02d}/09/2026,c1,Camp,1000,50,2.5,USD" for i in range(20)]),
            "refuse",
            cmd=True,
        ),
        FileCase(
            "datetime_dates",
            "dates with a time of day",
            lambda: csv([f"{day(i)} 10:30:00,c1,Camp,1000,50,2.5,USD" for i in range(10)]),
            "handle",
            10,
        ),
        FileCase(
            "date_column_blank",
            "date column empty",
            lambda: csv([",c1,Camp,1000,50,2.5,USD" for _ in range(10)]),
            "refuse",
        ),
        FileCase(
            "rtl_override_name",
            "campaign name with an RTL override",
            lambda: csv([r.replace("Camp", "‮Camp") for r in g()]),
            "handle",
            10,
            deep=names_are("‮Camp"),
        ),
        FileCase(
            "nul_in_name",
            "campaign name with a NUL",
            lambda: csv([r.replace("Camp", "Ca\x00mp") for r in g()]),
            "either",
            want="*",
        ),
        FileCase(
            "emoji_name",
            "campaign name with an emoji",
            lambda: csv([r.replace("Camp", "Camp 😀") for r in g()]),
            "handle",
            10,
            deep=names_are("Camp 😀"),
        ),
        FileCase(
            "sql_in_name",
            "campaign name with SQL",
            lambda: csv([r.replace("Camp", "x'); DROP TABLE t;--") for r in g()]),
            "handle",
            10,
            deep=names_are("x'); DROP TABLE t;--"),
        ),
        FileCase(
            "formula_in_name",
            "campaign name starting with =",
            lambda: csv([r.replace("Camp", "=HYPERLINK(1)") for r in g()]),
            "either",
            want="*",
        ),
        FileCase(
            "tab_in_name",
            "campaign name with a tab",
            lambda: csv([r.replace("Camp", '"A\tB"') for r in g()]),
            "handle",
            10,
            deep=names_are("A\tB"),
        ),
        FileCase(
            "name_1mb",
            "a 1 MB campaign name",
            lambda: csv([r.replace("Camp", "N" * 1000000, 1) for r in g(2)]),
            "either",
            want="*",
        ),
        FileCase(
            "total_row",
            "a Total row at the foot",
            lambda: csv([*g(), "Total,,,10000,500,25,"]),
            "handle",
            10,
        ),
        FileCase(
            "name_starts_total",
            "first column is a campaign named Totally Spies",
            lambda: csv(
                [f"Totally Spies,{day(i)},1000,50,2.5,USD" for i in range(10)],
                "campaign_name,date,impressions,clicks,spend,currency",
            ),
            "handle",
            10,
        ),
        FileCase(
            "tab_delimited",
            "tab-separated file",
            lambda: "\n".join(r.replace(",", "\t") for r in [HEADER, *g()]).encode(),
            "handle",
            10,
        ),
        FileCase(
            "semicolon_delimited",
            "semicolon-separated file",
            lambda: "\n".join(r.replace(",", ";") for r in [HEADER, *g()]).encode(),
            "either",
            10,
            want="*",
        ),
        FileCase(
            "header_after_14_lines",
            "header on line 15",
            lambda: ("junk\n" * 14).encode() + csv(g()),
            "handle",
            10,
        ),
        FileCase(
            "header_after_20_lines",
            "header on line 21",
            lambda: ("junk\n" * 20).encode() + csv(g()),
            "refuse",
        ),
        FileCase(
            "repeated_header_midfile",
            "header repeated after row 5",
            lambda: csv([*g(5), HEADER, *g(10)[5:]]),
            "handle",
            10,
        ),
        FileCase(
            "short_rows",
            "rows missing trailing cells",
            lambda: csv([r.rsplit(",", 2)[0] for r in g()]),
            "handle",
            10,
        ),
        FileCase(
            "long_rows",
            "rows with extra cells",
            lambda: csv([r + ",x,y,z" for r in g()]),
            "handle",
            10,
        ),
        FileCase("single_row", "one data row", lambda: csv(g(1)), "handle", 1),
        FileCase(
            "single_column",
            "a date column and nothing else",
            lambda: b"date\n2026-09-01\n",
            "refuse",
        ),
        FileCase("many_columns", "5000 extra columns", many_columns, "handle", 10),
        FileCase("many_rows_100k", "100,000 rows", many_rows, "handle", 100000),
        FileCase(
            "big_generated",
            "a generated file of ABNORMAL_BIG_MB megabytes",
            big_rows,
            "either",
            big=True,
        ),
        FileCase(
            "fractional_counts",
            "impressions 1000.7",
            lambda: csv([r.replace(",1000", ",1000.7", 1) for r in g()]),
            "either",
            want="*",
        ),
        FileCase(
            "huge_conversions",
            "impressions 1e20",
            lambda: csv([r.replace(",1000", ",1e20", 1) for r in g()]),
            "either",
            want="*",
        ),
        FileCase(
            "unmapped_split",
            "two rows per day split by an unmapped column",
            lambda: csv(
                [f"{r},mobile" for r in g()] + [f"{r},desktop" for r in g()],
                HEADER + ",device_type",
            ),
            "refuse",
        ),
        FileCase(
            "conflicting_platform_headers",
            "Meta and Google headers mixed",
            lambda: csv(
                [f"{day(i)},Camp,1000,50,2.5" for i in range(10)],
                "Day,Campaign,Impressions,Clicks,Cost",
            ),
            "handle",
            10,
        ),
        FileCase(
            "invalid_utf8_cell",
            "a truncated multibyte sequence in one cell",
            lambda: csv(g()).replace(b"Camp", b"Cam\xe3\x81", 1),
            "handle",
            10,
        ),
    ]
    return cases


def make_file(w: World, fc: FileCase) -> Path:
    path = w.fixtures / f"{w.unique('file')}-{fc.id}.csv"
    path.write_bytes(fc.data())
    return path


def last_frame(exc: BaseException) -> str:
    frames = traceback.extract_tb(exc.__traceback__)
    ours = [
        f
        for f in frames
        if "adperf" in f.filename.replace("\\", "/") and "scripts" not in f.filename
    ]
    pick = (ours or frames)[-1]
    name = pick.filename.replace("\\", "/").split("adperf/")[-1]
    return f"{type(exc).__name__}: {str(exc)[:120]} at {name}:{pick.lineno}"


def judge(fc: FileCase, rows: int, codes: set[str], blocked: bool, prepared: Any) -> Seen:
    if blocked:
        return Seen("refused", "preview is blocked: " + ",".join(sorted(codes)))
    if fc.expect == "handle" and fc.rows is not None and rows != fc.rows:
        return Seen("silent", f"read {rows} rows, expected {fc.rows}; issues {sorted(codes)}")
    if fc.expect == "either" and fc.rows is not None and rows != fc.rows:
        return Seen("silent", f"read {rows} rows, expected {fc.rows}; issues {sorted(codes)}")
    if fc.want == "*" and not (codes - QUIET_CODES):
        return Seen("silent", f"accepted {rows} rows with no warning")
    if fc.want not in (None, "*") and fc.want not in codes:
        return Seen(
            "silent", f"accepted {rows} rows with no {fc.want} warning; issues {sorted(codes)}"
        )
    if fc.deep is not None and prepared is not None:
        problem = fc.deep(prepared)
        if problem:
            return Seen("silent", problem)
    return Seen("handled", f"{rows} rows" + (f", issues {sorted(codes)}" if codes else ""))


def in_process(fc: FileCase, w: World, deadline: float) -> Seen:
    from datetime import date as day_type

    from adperf import engine

    outcome: list[Seen] = []

    def work() -> None:
        try:
            prepared = engine.prepare_upload(
                make_file(w, fc),
                platform=fc.platform,
                known_at=day_type.today(),
                dimensions={},
                today=day_type.today(),
            )
        except ValueError as exc:
            outcome.append(
                Seen("refused", str(exc).splitlines()[0][:160] if str(exc) else type(exc).__name__)
            )
            return
        except Exception as exc:
            outcome.append(Seen("crash", last_frame(exc)))
            return
        codes = {i.code.value for i in prepared.quality.issues}
        outcome.append(
            judge(fc, len(prepared.rows), codes, prepared.level.value == "block", prepared)
        )

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(deadline)
    return outcome[0] if outcome else Seen("hang", f"no result within {deadline:.0f}s")


def through_service(fc: FileCase, w: World, deadline: float) -> Seen:
    svc = w.fresh_service("file")
    if not svc.start():
        return Seen("silent", "fixture service did not start")
    try:
        reply = svc.call(
            "POST",
            f"/uploads/preview?platform={fc.platform}&name=case.csv",
            body=fc.data(),
            content_type="application/octet-stream",
            deadline=deadline,
        )
        seen = seen_http(svc, reply, follow=False)
        if seen.verdict != "handled":
            return seen
        data = (reply.json() or {}).get("data", {})
        codes = {i["code"] for i in data.get("quality", [])}
        judged = judge(fc, int(data.get("rows", 0)), codes, bool(data.get("blocked")), None)
        if judged.verdict != "handled":
            return judged
        _commit, failed = svc.settle(
            svc.post_json("uploads/commit", {"upload_id": data["upload_id"]})
        )
        if failed:
            return Seen("silent", failed)
        ran, failed = svc.settle(svc.get("run?show=1"), 120)
        if failed:
            return Seen("silent", "committed, then " + failed)
        after = seen_http(svc, ran)
        return judged if after.verdict == "handled" else after
    finally:
        svc.stop()


def through_commands(fc: FileCase, w: World, deadline: float) -> Seen:
    env, base = w.command_env("file", seeded=False)
    path = make_file(w, fc)
    up = run_command(
        ["ingest", "upload", str(path), "--platform", fc.platform, "--yes"],
        env,
        base,
        deadline=deadline,
    )
    from abnormal_commands import seen_command

    seen = seen_command(up)
    if seen.verdict != "handled":
        return seen
    ran = run_command(["run"], env, base, deadline=deadline)
    after = seen_command(ran)
    if after.verdict == "refused":
        return Seen("silent", "upload accepted, then run failed: " + after.detail)
    return after if after.verdict != "handled" else seen


def cases_for_files() -> list[Case]:
    out: list[Case] = []
    for fc in file_cases():
        limit = 400.0 if fc.big or fc.id == "many_rows_100k" else 120.0
        entry_group = f"file|{fc.id}"
        out.append(
            Case(
                f"file.reader.{fc.id}",
                "upload reader",
                "reader",
                "file.content",
                fc.text,
                fc.expect,
                (lambda w, f=fc, d=limit: in_process(f, w, d)),
                entry_group,
                None,
                limit + 30,
            )
        )
        if not fc.big:
            out.append(
                Case(
                    f"file.service.{fc.id}",
                    "POST /uploads/preview",
                    "service",
                    "file.content",
                    fc.text,
                    fc.expect,
                    (lambda w, f=fc, d=limit: through_service(f, w, d)),
                    entry_group,
                    None,
                    limit + 90,
                )
            )
        if fc.cmd:
            out.append(
                Case(
                    f"file.command.{fc.id}",
                    "command ingest upload",
                    "command",
                    "file.content",
                    fc.text,
                    fc.expect,
                    (lambda w, f=fc, d=limit: through_commands(f, w, d)),
                    entry_group,
                    None,
                    limit + 200,
                )
            )
    return out


def random_cases(count: int, seed: int) -> list[Case]:
    alphabet = [
        ",",
        "\n",
        "\r",
        "\t",
        '"',
        ";",
        "date",
        "spend",
        "impressions",
        "clicks",
        "campaign_id",
        "2026-09-01",
        "1,5",
        "-3",
        "nan",
        "inf",
        "é",
        "‮",
        "\x00",
        " ",
        "0",
        "9" * 25,
        "(",
        ")",
        "%",
    ]
    out: list[Case] = []
    for i in range(count):
        rng = random.Random(seed * 100003 + i)

        def build(rng: random.Random = rng) -> bytes:
            head = rng.choice(
                [HEADER, "date,spend", "Day,Amount spent,Impressions", "date;spend", ""]
            )
            body = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 400)))
            blob = f"{head}\n{body}".encode("utf-8", "replace")
            return rng.choice(
                [blob, blob[: rng.randint(0, len(blob))], blob + rng.randbytes(rng.randint(0, 50))]
            )

        fc = FileCase(f"random_{seed}_{i}", f"seeded random text, case {i}", build, "either")
        out.append(
            Case(
                f"file.random.{fc.id}",
                "upload reader",
                "reader",
                "file.random",
                fc.text,
                "either",
                (lambda w, f=fc: in_process(f, w, 60.0)),
                None,
                None,
                90,
            )
        )
    return out
