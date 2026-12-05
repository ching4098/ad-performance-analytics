from __future__ import annotations

import hashlib

import httpx
import pytest

from adperf.build import run_build
from adperf.sources.base import SourceError, get_source

HEADER = (
    ",created_at,updated_at,clickability_test_id,excerpt,headline,lede,slug,eyecatcher_id,"
    "impressions,clicks,significance,first_place,winner,share_text,square,test_week"
)
UNDEPLOYED_HEADER = (
    "_id,created_at,updated_at,clickability_test_id,excerpt,headline,lede,slug,eyecatcher_id,"
    "impressions,clicks,significance,first_place,winner,share_text,square"
)
FOLDER_HREF = "https://api.osf.io/v2/nodes/jd64p/files/osfstorage/fixturefolder/"


def _row(i: int, created: str, test: str, headline: str, image: str, imps: int, clicks: int):
    return (
        f'{i},{created}.000,2016-04-02 16:00:00.000,{test},Fixture excerpt,"{headline}",'
        f"<p>lede</p>,slug-{i},{image},{imps},{clicks},12.5,{i % 2 == 0},False,share,,201326"
    )


EXPLORATORY = "\n".join(
    [
        HEADER,
        _row(0, "2013-06-24 23:59:00", "t_before", "Headline A, with comma", "img1", 1000, 20),
        _row(1, "2013-06-25 00:01:00", "t_before", "Headline B", "img1", 1000, 10),
        _row(2, "2013-06-25 00:00:01", "t_first_day", "Headline A, with comma", "img2", 500, 5),
        _row(3, "2014-01-10 23:59:59", "t_last_day", "Headline C", "img3", 0, 0),
    ]
).encode()
HOLDOUT = "\n".join(
    [HEADER, _row(0, "2014-01-11 00:00:00", "t_after", "Headline D", "img4", 800, 16)]
).encode()
UNDEPLOYED = "\n".join(
    [
        UNDEPLOYED_HEADER,
        "abc123,2015-05-18 18:18:57.908,2016-04-02 16:32:37.13,t_undeployed,,"
        "Headline E,<p>x</p>,slug-e,img5,0,0,56.5,False,False,,",
    ]
).encode()
BODIES = {
    "exploratory": EXPLORATORY,
    "holdout": HOLDOUT,
    "undeployed": UNDEPLOYED,
    "confirmatory": HEADER.encode(),
}


def _handler(bodies: dict[str, bytes], listed_size_offset: int = 0):
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://api.osf.io/v2/nodes/jd64p/files/osfstorage/":
            folder = {
                "attributes": {"name": "upworthy-archive-datasets", "kind": "folder"},
                "relationships": {"files": {"links": {"related": {"href": FOLDER_HREF}}}},
            }
            other = {"attributes": {"name": "google-analytics-data", "kind": "folder"}}
            return httpx.Response(200, json={"data": [other, folder], "links": {"next": None}})
        if url == FOLDER_HREF:
            files = [
                {
                    "attributes": {
                        "name": f"upworthy-archive-{s}-packages-03.12.2020.csv",
                        "kind": "file",
                        "size": len(BODIES[s]) + listed_size_offset,
                        "extra": {
                            "hashes": {
                                "md5": hashlib.md5(BODIES[s], usedforsecurity=False).hexdigest()
                            }
                        },
                    },
                    "links": {"download": f"https://osf.io/download/{s}/"},
                }
                for s in BODIES
            ]
            return httpx.Response(200, json={"data": files, "links": {"next": None}})
        assert request.url.host == "osf.io"
        return httpx.Response(200, content=bodies[request.url.path.strip("/").split("/")[-1]])

    return handler


def test_fixture_fetch_verifies_lands_each_set_and_flags_the_fault_window(
    settings, make_client, warehouse
):
    src = get_source("upworthy", settings=settings, client=make_client(_handler(BODIES)))
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == [
        "upworthy_packages__exploratory.parquet",
        "upworthy_packages__holdout.parquet",
    ]
    src.load(warehouse, files)
    run_build(warehouse)

    rows = warehouse.execute(
        "SELECT dataset, test_id, package_index, headline, image_id, impressions, clicks, ctr, "
        "significance, first_place, winner, test_week, randomization_risk "
        "FROM staging.stg_upworthy_packages ORDER BY dataset, package_index"
    ).fetchall()
    assert rows == [
        (
            "exploratory",
            "t_before",
            0,
            "Headline A, with comma",
            "img1",
            1000,
            20,
            0.02,
            12.5,
            True,
            False,
            201326,
            False,
        ),
        (
            "exploratory",
            "t_before",
            1,
            "Headline B",
            "img1",
            1000,
            10,
            0.01,
            12.5,
            False,
            False,
            201326,
            False,
        ),
        (
            "exploratory",
            "t_first_day",
            2,
            "Headline A, with comma",
            "img2",
            500,
            5,
            0.01,
            12.5,
            True,
            False,
            201326,
            True,
        ),
        (
            "exploratory",
            "t_last_day",
            3,
            "Headline C",
            "img3",
            0,
            0,
            None,
            12.5,
            False,
            False,
            201326,
            True,
        ),
        (
            "holdout",
            "t_after",
            0,
            "Headline D",
            "img4",
            800,
            16,
            0.02,
            12.5,
            True,
            False,
            201326,
            False,
        ),
    ]


def test_fixture_undeployed_header_lands_with_the_same_columns(settings, make_client, warehouse):
    src = get_source(
        "upworthy", sets="undeployed", settings=settings, client=make_client(_handler(BODIES))
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    run_build(warehouse)
    row = warehouse.execute(
        "SELECT dataset, package_id, package_index, test_week, created_at::VARCHAR "
        "FROM staging.stg_upworthy_packages"
    ).fetchone()
    assert row == ("undeployed", "abc123", None, None, "2015-05-18 18:18:57.908")


def test_fixture_fetch_refuses_a_file_whose_size_differs_from_osf(settings, make_client):
    src = get_source(
        "upworthy",
        sets="holdout",
        settings=settings,
        client=make_client(_handler(BODIES, listed_size_offset=1)),
    )
    dest = settings.landing_dir(src.name)
    with pytest.raises(SourceError, match="does not match"):
        src.fetch(dest)
    assert not (dest / "upworthy_holdout.csv").exists()
    assert not list(dest.glob("*.parquet"))


def test_confirmatory_set_needs_its_own_option(settings):
    with pytest.raises(SourceError, match="peer"):
        get_source("upworthy", sets="exploratory,confirmatory", settings=settings)
    src = get_source("upworthy", sets="confirmatory", confirmatory="true", settings=settings)
    assert src.sets == ["confirmatory"]
    with pytest.raises(SourceError, match="unknown Upworthy sets"):
        get_source("upworthy", sets="exploratory,secret", settings=settings)
