"""conjura_mmm: Figshare API fetch, MD5 check, and the staging views.

The CSV here is a small synthetic frame with the real file's header. No analytical number
anywhere in the project comes from it.
"""

from __future__ import annotations

import hashlib

import httpx
import pytest

from adperf.build import run_build
from adperf.sources.base import SourceError, get_source

CHANNELS = [
    "GOOGLE_PAID_SEARCH",
    "GOOGLE_SHOPPING",
    "GOOGLE_PMAX",
    "GOOGLE_DISPLAY",
    "GOOGLE_VIDEO",
    "META_FACEBOOK",
    "META_INSTAGRAM",
    "META_OTHER",
    "TIKTOK",
]
HEADER = [
    "MMM_TIMESERIES_ID",
    "ORGANISATION_ID",
    "ORGANISATION_VERTICAL",
    "ORGANISATION_SUBVERTICAL",
    "ORGANISATION_MARKETING_SOURCES",
    "ORGANISATION_PRIMARY_TERRITORY_NAME",
    "TERRITORY_NAME",
    "DATE_DAY",
    "CURRENCY_CODE",
    *(
        f"{p}{m}"
        for p in ("FIRST_PURCHASES", "ALL_PURCHASES")
        for m in ("", "_UNITS", "_ORIGINAL_PRICE", "_GROSS_DISCOUNT")
    ),
    *(f"{c}_{m}" for m in ("SPEND", "CLICKS", "IMPRESSIONS") for c in CHANNELS),
    "DIRECT_CLICKS",
    "BRANDED_SEARCH_CLICKS",
    "ORGANIC_SEARCH_CLICKS",
    "EMAIL_CLICKS",
    "REFERRAL_CLICKS",
    "ALL_OTHER_CLICKS",
]


def _row(series: str, territory: str, day: str, purchases: int, search: tuple | None) -> str:
    values = {h: "" for h in HEADER}
    values.update(
        MMM_TIMESERIES_ID=series,
        ORGANISATION_ID="org1",
        ORGANISATION_VERTICAL="Apparel",
        ORGANISATION_SUBVERTICAL="Shoes",
        ORGANISATION_MARKETING_SOURCES='"Google, Meta"',
        ORGANISATION_PRIMARY_TERRITORY_NAME="UK",
        TERRITORY_NAME=territory,
        DATE_DAY=day,
        CURRENCY_CODE="GBP",
        FIRST_PURCHASES=str(purchases // 2),
        ALL_PURCHASES=str(purchases),
        ALL_PURCHASES_ORIGINAL_PRICE="100.0",
        ALL_PURCHASES_GROSS_DISCOUNT="10.0",
        META_FACEBOOK_SPEND="5.0",
        META_FACEBOOK_CLICKS="7",
        META_FACEBOOK_IMPRESSIONS="700",
    )
    if search:
        spend, clicks, imps = search
        values.update(
            GOOGLE_PAID_SEARCH_SPEND=str(spend),
            GOOGLE_PAID_SEARCH_CLICKS=str(clicks),
            GOOGLE_PAID_SEARCH_IMPRESSIONS=str(imps),
        )
    return ",".join(values[h] for h in HEADER)


CSV = "\n".join(
    [
        ",".join(HEADER),
        _row("s1", "All Territories", "2023-01-01", 4, (2.0, 3, 30)),
        _row("s1", "All Territories", "2023-01-02", 6, (0.0, 0, 0)),
        _row("s2", "UK", "2023-01-01", 3, None),
    ]
).encode()
DICTIONARY = b"PK\x03\x04 not really a workbook"


def _handler(csv: bytes, md5: str | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.figshare.com":
            assert request.url.path == "/v2/articles/25314841/versions/3"
            files = [
                ("conjura_mmm_data_dictionary.xlsx", 1, DICTIONARY),
                ("conjura_mmm_data.csv", 2, csv),
            ]
            return httpx.Response(
                200,
                json={
                    "files": [
                        {
                            "name": name,
                            "size": len(CSV if name.endswith(".csv") else body),
                            "computed_md5": md5
                            or hashlib.md5(
                                CSV if name.endswith(".csv") else body, usedforsecurity=False
                            ).hexdigest(),
                            "download_url": f"https://ndownloader.figshare.com/files/{fid}",
                        }
                        for name, fid, body in files
                    ]
                },
            )
        assert request.url.host == "ndownloader.figshare.com"
        return httpx.Response(200, content=csv if request.url.path.endswith("/2") else DICTIONARY)

    return handler


def test_fetch_verifies_lands_parquet_and_stages(settings, make_client, con):
    src = get_source("conjura_mmm", settings=settings, client=make_client(_handler(CSV)))
    dest = settings.landing_dir(src.name)
    files = src.fetch(dest)
    assert [f.name for f in files] == ["conjura_mmm.parquet"]
    assert (dest / "conjura_mmm_data_dictionary.xlsx").read_bytes() == DICTIONARY
    src.load(con, files)
    run_build(con)

    daily = con.execute(
        "SELECT series_id, territory, all_purchases, net_value "
        "FROM staging.stg_conjura_mmm_daily ORDER BY series_id, date"
    ).fetchall()
    assert daily == [
        ("s1", "All Territories", 4.0, 90.0),
        ("s1", "All Territories", 6.0, 90.0),
        ("s2", "UK", 3.0, 90.0),
    ]
    channel = con.execute(
        "SELECT series_id, date::VARCHAR, channel, spend, clicks, impressions "
        "FROM staging.stg_conjura_mmm_channel ORDER BY series_id, date, channel"
    ).fetchall()
    # A zero stays a row; a channel the series left empty has none.
    assert channel == [
        ("s1", "2023-01-01", "google_paid_search", 2.0, 3.0, 30.0),
        ("s1", "2023-01-01", "meta_facebook", 5.0, 7.0, 700.0),
        ("s1", "2023-01-02", "google_paid_search", 0.0, 0.0, 0.0),
        ("s1", "2023-01-02", "meta_facebook", 5.0, 7.0, 700.0),
        ("s2", "2023-01-01", "meta_facebook", 5.0, 7.0, 700.0),
    ]


def test_fetch_refuses_a_file_that_does_not_match_figshare(settings, make_client):
    tampered = CSV.replace(b"2023-01-02", b"2023-01-03")
    src = get_source("conjura_mmm", settings=settings, client=make_client(_handler(tampered)))
    dest = settings.landing_dir(src.name)
    with pytest.raises(SourceError, match="does not match"):
        src.fetch(dest)
    assert not (dest / "conjura_mmm_data.csv").exists()
    assert not list(dest.glob("*.parquet"))


def test_version_must_be_a_number(settings):
    with pytest.raises(SourceError, match="version"):
        get_source("conjura_mmm", version="latest", settings=settings)
