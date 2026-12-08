from __future__ import annotations

from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adperf import engine
from adperf.contract.types import Code
from adperf.engine import IssueCode
from adperf.errors import Refusal
from adperf.inputs import read_export

HEADER = "date,campaign_id,spend,impressions,clicks\n"
ROW = "2026-09-01,c1,10.5,1000,20\n"
KNOWN = date(2026, 12, 1)
ENDINGS = [b"\n", b"\r\n", b"\r"]


def mutate(data: bytes, ending: bytes, cut: int | None, junk: bytes) -> bytes:
    text = data.replace(b"\n", ending)
    if cut is not None:
        text = text[: cut % (len(text) + 1)]
    return text + junk


def prepare(tmp_path_factory: pytest.TempPathFactory, blob: bytes, platform: str = "auto"):
    path = tmp_path_factory.mktemp("blob") / "export.csv"
    path.write_bytes(blob)
    return engine.prepare_upload(path, platform=platform, known_at=KNOWN, dimensions={})


def read_or_refuse(tmp_path_factory: pytest.TempPathFactory, blob: bytes) -> None:
    try:
        prepared = prepare(tmp_path_factory, blob)
    except Refusal:
        return
    assert isinstance(prepared, engine.PreparedUpload)


@given(st.binary(max_size=2000))
def test_arbitrary_bytes_are_read_or_refused(tmp_path_factory: pytest.TempPathFactory, blob: bytes):
    read_or_refuse(tmp_path_factory, blob)


@given(st.text(max_size=400))
def test_arbitrary_text_is_read_or_refused(tmp_path_factory: pytest.TempPathFactory, text: str):
    read_or_refuse(tmp_path_factory, text.encode("utf-8"))


@given(
    st.sampled_from(ENDINGS),
    st.one_of(st.none(), st.integers(min_value=0, max_value=400)),
    st.binary(max_size=40),
    st.integers(min_value=0, max_value=6),
)
def test_mutated_export_is_read_or_refused(
    tmp_path_factory: pytest.TempPathFactory,
    ending: bytes,
    cut: int | None,
    junk: bytes,
    rows: int,
):
    base = (HEADER + ROW * rows).encode()
    read_or_refuse(tmp_path_factory, mutate(base, ending, cut, junk))


@given(st.sampled_from(["utf-8", "utf-8-sig", "utf-16", "cp932", "cp1252"]), st.binary(max_size=60))
def test_a_valid_export_in_any_encoding_is_read_or_refused(
    tmp_path_factory: pytest.TempPathFactory, encoding: str, junk: bytes
):
    base = (HEADER + ROW * 3).encode(encoding)
    read_or_refuse(tmp_path_factory, base + junk)


@given(
    st.lists(st.sampled_from(["day", "total", "undated", "blank"]), max_size=12),
    st.sampled_from(ENDINGS),
)
def test_every_row_read_is_written_or_counted_as_dropped(
    tmp_path_factory: pytest.TempPathFactory, kinds: list[str], ending: bytes
):
    lines = {
        "day": ROW,
        "total": "Total,,10.5,1000,20\n",
        "undated": "not a day,c1,10.5,1000,20\n",
    }
    body = [lines[k] for k in kinds if k != "blank"]
    data = (HEADER + "".join(body)).encode().replace(b"\n", ending)
    try:
        prepared = prepare(tmp_path_factory, data)
    except Refusal:
        assert not any(k == "day" for k in kinds)
        return
    dropped = sum(
        issue.count for issue in prepared.quality.issues if issue.code is IssueCode.DROPPED_ROWS
    )
    assert len(prepared.rows) + dropped == len(body)


@given(st.integers(min_value=1, max_value=8), st.integers(min_value=0, max_value=3))
def test_the_upload_id_is_the_same_in_every_line_ending(
    tmp_path_factory: pytest.TempPathFactory, rows: int, extra_blank: int
):
    base = (HEADER + ROW * rows + "\n" * extra_blank).encode()
    ids = {prepare(tmp_path_factory, base.replace(b"\n", ending)).upload_id for ending in ENDINGS}
    assert len(ids) == 1


@given(st.sampled_from(ENDINGS), st.integers(min_value=1, max_value=4))
def test_a_quoted_line_break_survives_every_line_ending(ending: bytes, rows: int):
    cell = b'"two\nlines"'
    data = (HEADER.replace("clicks", "note").encode().replace(b"\n", ending)) + (
        f"2026-09-01,c1,10.5,1000,{cell.decode()}\n".encode().replace(b"\n", ending)
    ) * rows
    table = read_export(data, "export.csv")
    assert table.rows[1][4] == "two\nlines"


def test_a_refusal_always_names_its_code_and_a_next_step():
    with pytest.raises(Refusal) as caught:
        read_export(b"", "export.csv")
    refusal = caught.value
    assert refusal.code is Code.empty_file and refusal.next_steps and refusal.field == "upload"


@given(st.lists(st.dates(min_value=date(1, 1, 1), max_value=date(9999, 12, 31)), max_size=6))
def test_rows_dated_in_any_year_are_read_or_refused(
    tmp_path_factory: pytest.TempPathFactory, days: list[date]
):
    body = "".join(f"{day.isoformat()},c1,10.5,1000,20\n" for day in days)
    read_or_refuse(tmp_path_factory, (HEADER + body).encode())
