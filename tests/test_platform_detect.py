from __future__ import annotations

from datetime import date

import pytest

from adperf import engine
from adperf.mapping import detect_platform
from tests.conftest import FIXTURES

AMAZON = (
    "Date,Campaign Name,Impressions,Clicks,Total Cost,7 Day Total Orders (#),7 Day Total Sales\n"
    "2026-03-01,Prime,1000,50,100,5,500\n"
)
SHARED_ONLY = "Day,Impressions,Clicks,Cost\n2026-03-01,1000,50,100\n"
TIED = "Day,Campaign name,Impressions\n2026-03-01,A,1000\n"
KNOWN = date(2026, 3, 2)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("meta_export.csv", "meta"),
        ("google_ads_export.csv", "google_ads"),
        ("tiktok_export.csv", "tiktok"),
    ],
)
def test_a_real_export_is_recognised_by_its_platform_headers(name, expected):
    assert detect_platform((FIXTURES / name).read_bytes()) == expected


def test_amazon_headers_are_recognised():
    assert detect_platform(AMAZON.encode()) == "amazon"


@pytest.mark.parametrize("text", [SHARED_ONLY, TIED, "a,b\n1,2\n", ""])
def test_shared_headers_a_tie_or_no_match_fall_back_to_generic(text):
    assert detect_platform(text.encode()) == "generic"


def test_auto_reads_a_google_ads_export_with_its_own_mapping_so_quartiles_are_percentages(
    tmp_path,
):
    prepared = engine.prepare_upload(
        FIXTURES / "google_ads_export.csv", platform="auto", known_at=KNOWN
    )
    assert prepared.platform == "google_ads"
    video = prepared.rows[prepared.rows["video_views"] == 8000].iloc[0]
    assert video["video_p25"] == 0.50 * 8000
    assert video["video_p100"] == 2000.0


def test_generic_would_have_read_the_same_quartiles_as_counts():
    prepared = engine.prepare_upload(
        FIXTURES / "google_ads_export.csv", platform="generic", known_at=KNOWN
    )
    assert prepared.platform == "generic"
    video = prepared.rows[prepared.rows["video_views"] == 8000].iloc[0]
    assert video["video_p25"] != 0.50 * 8000
