from __future__ import annotations

import datetime as dt
import math

import pytest

from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.inputs import read_export
from adperf.mapping import (
    UNIFIED_COLUMNS,
    load_mapping,
    map_export,
    normalise_header,
    parse_number,
)
from tests.conftest import FIXTURES


def _map(name: str, platform: str, **kw):
    return map_export(read_export((FIXTURES / name).read_bytes(), name), platform, **kw)


def test_normalise_header_extracts_currency():
    assert normalise_header("Amount spent (JPY)") == ("amount spent", "JPY")
    assert normalise_header(" 消化金額（JPY） ") == ("消化金額", "JPY")
    assert normalise_header("7 Day Total Orders (#)") == ("7 day total orders (#)", None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12,345", 12345.0),
        ("¥3,500", 3500.0),
        ("１２,３４５", 12345.0),
        (" --", None),
        ("50.00%", 50.0),
        ("(1,000)", -1000.0),
        ("", None),
        ("abc", None),
    ],
)
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


def test_meta_export():
    result = _map("meta_export.csv", "meta")
    df = result.frame
    assert list(df.columns) == list(UNIFIED_COLUMNS)
    assert df["date"].tolist() == [dt.date(2024, 1, 15), dt.date(2024, 1, 16)], (
        'the date comes from "Day", not "Reporting starts"'
    )
    first = df.iloc[0]
    assert first["spend"] == 45678.0 and first["currency"] == "JPY"
    assert first["impressions"] == 12345.0
    assert first["clicks"] == 321.0, '"Link clicks" beats "Clicks (all)"'
    assert first["video_p100"] == 1000.0
    assert first["campaign_id"] == "120200000001"
    assert result.matched["spend"] == "Amount spent (JPY)"


def test_google_ads_utf16_with_titles_totals_and_percentages():
    result = _map("google_ads_export.csv", "google_ads")
    df = result.frame
    assert len(df) == 2 and result.dropped_rows == 2, 'the two "Total:" rows are dropped'
    assert set(df["currency"]) == {"USD"}
    search, video = df.iloc[0], df.iloc[1]
    assert search["spend"] == 310.5 and search["conversion_value"] == 1200.0
    assert math.isnan(search["video_views"]), '" --" parses as NaN'
    assert video["impressions"] == 20000.0
    assert video["video_p25"] == 0.50 * 8000, "a percentage is applied to the views"
    assert video["video_p100"] == 2000.0


def test_tiktok_export():
    row = _map("tiktok_export.csv", "tiktok").frame.iloc[0]
    assert (row["impressions"], row["clicks"], row["spend"]) == (30000.0, 450.0, 12000.0)
    assert row["currency"] == "JPY" and row["video_p75"] == 2500.0


def test_japanese_meta_cp932_with_total_row():
    result = _map("meta_ja_export.csv", "meta")
    assert len(result.frame) == 1 and result.dropped_rows == 1
    row = result.frame.iloc[0]
    assert row["campaign_name"] == "冬セール"
    assert row["impressions"] == 12345.0, "full-width digits parse"
    assert row["spend"] == 45678.0 and row["currency"] == "JPY"


def test_generic_japanese_headers_and_given_currency():
    df = _map("generic_ja_export.csv", "generic", currency="jpy").frame
    assert df["date"].tolist() == [dt.date(2024, 1, 15), dt.date(2024, 1, 16)]
    assert df["spend"].tolist() == [3500.0, 4000.0]
    assert df["clicks"].tolist() == [40.0, 55.0]
    assert set(df["currency"]) == {"JPY"}


def test_header_currency_beats_given_currency():
    df = _map("meta_export.csv", "meta", currency="USD").frame
    assert set(df["currency"]) == {"JPY"}


def test_generic_merges_platform_aliases():
    generic = load_mapping("generic")
    assert "Impr." in generic.columns["impressions"]
    assert "Amount spent" in generic.columns["spend"]


def test_custom_mapping_file(tmp_path):
    custom = tmp_path / "line.yaml"
    custom.write_text(
        "platform: line\ndefault_currency: JPY\n"
        "columns:\n  date: [日付]\n  impressions: [imp]\n  spend: [費用]\n",
        encoding="utf-8",
    )
    export = '日付,imp,費用\n2024-02-01,"1,000",500\n'.encode()
    mapping = load_mapping("generic", custom)
    df = map_export(read_export(export, "line.csv", mapping), "generic", mapping=mapping).frame
    assert df.iloc[0]["platform"] == "line" and df.iloc[0]["currency"] == "JPY"
    assert df.iloc[0]["impressions"] == 1000.0


def test_missing_date_column_is_an_error():
    with pytest.raises(Refusal, match="date") as caught:
        map_export(read_export(b"Campaign,Impr.,Clicks\nA,1,1\n", "x.csv"), "google_ads")
    assert caught.value.code is Code.unreadable_file


def test_unknown_platform():
    with pytest.raises(Refusal) as caught:
        load_mapping("myspace")
    assert caught.value.code is Code.bad_choice and caught.value.field == "platform"


def test_an_export_with_bare_carriage_returns_reads_like_one_with_newlines():
    lf = (FIXTURES / "meta_export.csv").read_bytes().replace(b"\r\n", b"\n")
    cr = lf.replace(b"\n", b"\r")
    from_cr = map_export(read_export(cr, "m.csv"), "meta")
    from_lf = map_export(read_export(lf, "m.csv"), "meta")
    assert from_cr.frame.equals(from_lf.frame)


def test_binary_junk_is_refused_as_binary():
    with pytest.raises(Refusal) as caught:
        read_export(bytes(range(256)) * 3, "junk.csv")
    assert caught.value.code is Code.binary_file


def test_an_unreadable_file_says_what_was_looked_for_and_how_to_go_on():
    with pytest.raises(Refusal, match=r"first 15 rows.*mapping file"):
        map_export(read_export(b"a,b\n1,2\n", "x.csv"), "generic")


def test_an_export_with_only_a_total_row_maps_to_an_empty_frame_without_pandas_warnings():
    import warnings

    raw = b"Day,Amount spent (JPY),Impressions,Link clicks\nTotal,100,10,1\n"
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        mapped = map_export(read_export(raw, "t.csv"), "meta")
    assert mapped.frame.empty
    assert mapped.unparsed == {}
