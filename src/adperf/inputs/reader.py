from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from adperf.contract.types import Code
from adperf.errors import NextStepKind, Refusal

from .limits import (
    BINARY_CONTROL_SHARE,
    CELL_LIMIT,
    DELIMITER_SAMPLE_LINES,
    MAX_ROWS,
    MAX_UPLOAD,
    SNIFF_BYTES,
)

if TYPE_CHECKING:
    from adperf.mapping import PlatformMapping

csv.field_size_limit(CELL_LIMIT)

UTF16_MARKS = (b"\xff\xfe", b"\xfe\xff")
UTF8_MARK = b"\xef\xbb\xbf"
CONTROL_BYTES = frozenset(range(32)) - {9, 10, 13}
CJK = re.compile(r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef\ue000-\uf8ff]")
Rows = list[list[str]]


@dataclass(frozen=True)
class Table:
    encoding: str
    delimiter: str
    rows: Rows


def _binary(raw: bytes) -> bool:
    sample = raw[:SNIFF_BYTES]
    if b"\x00" in sample:
        return True
    controls = sum(1 for byte in sample if byte in CONTROL_BYTES)
    return controls > len(sample) * BINARY_CONTROL_SHARE


def _split(text: str) -> tuple[str, Rows]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    sample = "\n".join(text.split("\n", DELIMITER_SAMPLE_LINES)[:DELIMITER_SAMPLE_LINES])
    delimiter = "\t" if sample.count("\t") > sample.count(",") else ","
    rows: Rows = []
    try:
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
            if len(rows) >= MAX_ROWS:
                raise Refusal(
                    Code.file_too_large,
                    f"The file has more than {MAX_ROWS:,} rows.",
                    field="upload",
                )
            rows.append(row)
    except csv.Error as exc:
        raise Refusal(
            Code.unreadable_file,
            f"A cell is longer than {CELL_LIMIT:,} characters or the file is not a table ({exc}).",
            field="upload",
        ) from None
    return delimiter, rows


def _recognised(rows: Rows, mapping: PlatformMapping | None) -> bool:
    from adperf.mapping import has_known_headers

    return has_known_headers(rows, mapping)


def _decode_single_byte(
    raw: bytes, name: str, mapping: PlatformMapping | None
) -> tuple[str, str, Rows]:
    tried = ["utf-8"]
    decoded: list[str] = []
    for encoding in ("cp932", "cp1252"):
        tried.append(encoding)
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        decoded.append(encoding)
        delimiter, rows = _split(text)
        if encoding == "cp932" and not CJK.search(text):
            return encoding, delimiter, rows
        if _recognised(rows, mapping):
            return encoding, delimiter, rows
    if decoded:
        raise Refusal(
            Code.unreadable_file,
            text=(
                f"{name} decoded as {' and '.join(decoded)}, but no known headers were found. "
                "Map its headers with a mapping file."
            ),
            field="upload",
            step=NextStepKind.map_headers,
        )
    raise Refusal(
        Code.unreadable_file,
        f"{name} did not read as any of these encodings: {', '.join(tried)}.",
        field="upload",
    )


def read_export(raw: bytes, name: str, mapping: PlatformMapping | None = None) -> Table:
    if not raw:
        raise Refusal(Code.empty_file, f"{name} has no content.", field="upload")
    if len(raw) > MAX_UPLOAD:
        raise Refusal(
            Code.file_too_large,
            f"{name} is larger than {MAX_UPLOAD // (1024 * 1024)} MB.",
            field="upload",
        )
    if raw.startswith(UTF16_MARKS):
        try:
            text = raw.decode("utf-16")
        except UnicodeDecodeError:
            raise Refusal(
                Code.unreadable_file,
                f"{name} starts like a UTF-16 file but is not valid UTF-16.",
                field="upload",
            ) from None
        delimiter, rows = _split(text)
        return _checked(Table("utf-16", delimiter, rows), name)
    if _binary(raw):
        raise Refusal(
            Code.binary_file, f"{name} is a binary file, not a text export.", field="upload"
        )
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        encoding, delimiter, rows = _decode_single_byte(raw.removeprefix(UTF8_MARK), name, mapping)
        return _checked(Table(encoding, delimiter, rows), name)
    delimiter, rows = _split(text)
    return _checked(Table("utf-8", delimiter, rows), name)


def _checked(table: Table, name: str) -> Table:
    if not any(any(cell.strip() for cell in row) for row in table.rows):
        raise Refusal(Code.empty_file, f"{name} has no content.", field="upload")
    return table
