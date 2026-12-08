from __future__ import annotations

from datetime import date

import pytest

from adperf import engine
from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.inputs import read_export
from adperf.inputs.limits import CELL_LIMIT, MAX_UPLOAD
from adperf.mapping import map_export
from tests.conftest import FIXTURES

HEADER = "date,campaign_id,spend,impressions,clicks\n"
ROW = "2026-09-01,c1,10.5,1000,20\n"


def refused(raw: bytes) -> Refusal:
    with pytest.raises(Refusal) as caught:
        read_export(raw, "export.csv")
    return caught.value


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (b"", Code.empty_file),
        (b"\n\n  \n\t\n", Code.empty_file),
        (b"\xef\xbb\xbf", Code.empty_file),
        (b"\x00" * 1000, Code.binary_file),
        (bytes(range(256)) * 4, Code.binary_file),
        (b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4, Code.binary_file),
        (b"\xff\xfe\xff\xff\xff", Code.unreadable_file),
        (("x" * (CELL_LIMIT + 1)).join(["a,", "\n"]).encode(), Code.unreadable_file),
    ],
)
def test_a_file_that_is_not_a_table_is_refused_with_its_own_code(raw: bytes, code: Code):
    assert refused(raw).code is code


def test_a_file_over_the_cap_is_refused_before_it_is_decoded():
    assert refused(b"a" * (MAX_UPLOAD + 1)).code is Code.file_too_large


@pytest.mark.parametrize("ending", [b"\n", b"\r\n", b"\r"])
def test_every_line_ending_reads_the_same_rows(ending: bytes):
    raw = (HEADER + ROW * 2).encode().replace(b"\n", ending)
    assert read_export(raw, "e.csv").rows == read_export((HEADER + ROW * 2).encode(), "e.csv").rows


def test_a_quoted_cell_keeps_its_line_break_in_a_cr_file():
    raw = b'a,b\r"x\ry",2\r'
    assert read_export(raw, "e.csv").rows == [["a", "b"], ["x\ny", "2"]]


def test_a_tab_separated_file_is_split_on_tabs():
    assert read_export(b"a\tb\n1\t2\n", "e.tsv").delimiter == "\t"


def test_a_cp1252_export_decodes_through_the_check():
    raw = (FIXTURES / "meta_cp1252_export.csv").read_bytes()
    table = read_export(raw, "meta_cp1252_export.csv")
    assert table.encoding == "cp1252"
    frame = map_export(table, "meta").frame
    assert set(frame["campaign_name"]) == {"Soldes d’été – Café"}


def test_a_file_whose_encoding_the_check_guesses_wrong_is_refused_naming_the_encodings():
    refusal = refused((FIXTURES / "unmapped_ja_export.csv").read_bytes())
    assert refusal.code is Code.unreadable_file
    assert "utf-8, cp932, cp1252" in str(refusal)


@pytest.mark.parametrize(
    ("name", "encoding"),
    [
        ("meta_ja_export.csv", "cp932"),
        ("generic_ja_export.csv", "utf-8"),
        ("google_ads_export.csv", "utf-16"),
    ],
)
def test_the_existing_encodings_are_still_read(name: str, encoding: str):
    assert read_export((FIXTURES / name).read_bytes(), name).encoding == encoding


def test_a_header_only_export_is_refused_by_the_mapping_step(tmp_path):
    path = tmp_path / "header.csv"
    path.write_bytes(HEADER.encode())
    with pytest.raises(Refusal) as caught:
        engine.prepare_upload(path, platform="auto", known_at=date(2026, 12, 1))
    assert caught.value.code is Code.empty_file


def test_an_unreadable_path_is_a_refusal_not_an_os_error(tmp_path):
    with pytest.raises(Refusal) as caught:
        engine.prepare_upload(tmp_path, platform="auto", known_at=date(2026, 12, 1))
    assert caught.value.code is Code.unreadable_file


def test_latin1_bytes_behind_a_utf8_mark_are_read_as_cp1252():
    raw = b"\xef\xbb\xbf" + "date,campaign_id,spend\n2026-09-01,Café,1\n".encode("cp1252")
    table = read_export(raw, "e.csv")
    assert table.encoding == "cp1252" and table.rows[1] == ["2026-09-01", "Café", "1"]


def test_days_in_year_one_are_refused_not_crashed(tmp_path):
    path = tmp_path / "old.csv"
    path.write_bytes((HEADER + "0001-01-01,c1,10.5,1000,20\n").encode())
    with pytest.raises(Refusal) as caught:
        engine.prepare_upload(path, platform="auto", known_at=date(2026, 12, 1))
    assert caught.value.code is Code.unreadable_file


@pytest.mark.parametrize(
    "text",
    [
        "",
        "- a\n- b\n",
        "just a word",
        "\tbad: [",
        "x: !!python/object:os.system {}",
        "platform: x\n",
    ],
)
def test_a_broken_mapping_file_is_a_refusal_naming_the_mapping(tmp_path, text):
    from adperf.mapping import load_mapping

    path = tmp_path / "map.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(Refusal) as caught:
        load_mapping("generic", path)
    assert caught.value.code is Code.unreadable_file and caught.value.field == "mapping"


def test_a_missing_mapping_file_is_a_refusal(tmp_path):
    from adperf.mapping import load_mapping

    with pytest.raises(Refusal) as caught:
        load_mapping("generic", tmp_path / "nope.yaml")
    assert caught.value.field == "mapping"


def test_a_dimension_name_adperf_does_not_know_is_a_refusal(tmp_path):
    path = tmp_path / "d.csv"
    path.write_bytes((HEADER + ROW).encode())
    with pytest.raises(Refusal) as caught:
        engine.prepare_upload(
            path, platform="auto", known_at=date(2026, 12, 1), dimensions={"bogus name!": "X"}
        )
    assert caught.value.code is Code.bad_text and caught.value.field == "dimensions"
