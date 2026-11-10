"""Sources that read a local file or a stored token: Teads watch time, Meta Ad Library."""

from __future__ import annotations

import json
import zipfile
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from adperf import secrets
from adperf.sources import get_source
from adperf.sources.base import SourceError

TEADS_CSV = (
    "auction_id,timestamp,creative_duration,creative_id,campaign_id,advertiser_id,"
    "placement_id,placement_language,website_id,referer_deep_three,ua_country,ua_os,"
    "ua_browser,ua_browser_version,ua_device,user_average_seconds_played,seconds_played\n"
    "a1,1517334694,25,198280,210671,7109.0,47216,fr,31838,de/golf/publish,ch,Windows,"
    "Edge,16.0,PersonalComputer,,9\n"
    "a2,1517270483,15,195285,210074,2270.0,77249,fr,46416,com/x/y,jp,iOS,Safari,,Phone,4.5,15\n"
)


@pytest.mark.parametrize("packed", ["zip", "csv"])
def test_teads_from_local_file(settings, con, tmp_path, packed):
    if packed == "zip":
        src_file = tmp_path / "archive.zip"
        with zipfile.ZipFile(src_file, "w") as zf:
            zf.writestr("ad_df.csv", TEADS_CSV)
    else:
        src_file = tmp_path / "ad_df.csv"
        src_file.write_text(TEADS_CSV)
    src = get_source("teads_watchtime", file=str(src_file), settings=settings)
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == ["teads_watchtime.parquet"]
    get_source("teads_watchtime", settings=settings).load(con, files)
    assert con.execute(
        "SELECT count(*), sum(seconds_played) FROM raw.teads_watchtime"
    ).fetchone() == (2, 24)


def test_teads_needs_a_file(settings):
    with pytest.raises(SourceError, match="file="):
        get_source("teads_watchtime", settings=settings).fetch(settings.landing_dir("t"))


def test_secret_comes_from_env_first(monkeypatch):
    monkeypatch.setenv("ADPERF_META_TOKEN", "from-env-1234")
    assert secrets.get_secret("meta-token") == "from-env-1234"
    assert secrets.describe("meta-token") == "set via ADPERF_META_TOKEN"
    with pytest.raises(secrets.SecretError, match="unknown secret"):
        secrets.get_secret("nope")


def test_meta_token_goes_in_header_not_url(settings, make_client, con, monkeypatch):
    monkeypatch.setenv("ADPERF_META_TOKEN", "tok-SECRET")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        q = parse_qs(urlsplit(str(request.url)).query)
        if len(seen) == 1:
            assert q["ad_reached_countries"] == ['["DE"]']
            body = {
                "data": [{"id": "1", "page_name": "Shop", "eu_total_reach": 500}],
                "paging": {"next": "https://graph.facebook.com/v21.0/ads_archive?after=x"},
            }
        else:
            assert q["after"] == ["x"]
            body = {"data": [{"id": "2", "page_name": "Shop"}]}
        return httpx.Response(200, json=body)

    src = get_source(
        "meta_ad_library", countries="de", settings=settings, client=make_client(handler)
    )
    files = src.fetch(settings.landing_dir(src.name))
    assert len(seen) == 2
    for req in seen:
        assert "tok-SECRET" not in str(req.url)
        assert req.headers["Authorization"] == "Bearer tok-SECRET"
    src.load(con, files)
    rows = con.execute(
        "SELECT ad_id, eu_total_reach, ad_json FROM raw.meta_ads ORDER BY 1"
    ).fetchall()
    assert [(r[0], r[1]) for r in rows] == [("1", 500), ("2", None)]
    assert json.loads(rows[0][2])["page_name"] == "Shop"
