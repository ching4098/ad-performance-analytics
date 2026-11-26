from __future__ import annotations

import httpx
import pytest

from adperf.http import HttpError, RobotsDisallowed, StopCrawling, TokenBucket


def test_token_bucket_spaces_requests(fake_time):
    bucket = TokenBucket(rate=2.0, burst=1, clock=fake_time.clock, sleep=fake_time.sleep)
    waits = [bucket.acquire() for _ in range(4)]
    assert waits[0] == 0
    assert waits[1:] == pytest.approx([0.5, 0.5, 0.5])
    assert fake_time.now == pytest.approx(1.5)


def test_token_bucket_burst_then_refill(fake_time):
    bucket = TokenBucket(rate=1.0, burst=3, clock=fake_time.clock, sleep=fake_time.sleep)
    assert [bucket.acquire() for _ in range(3)] == [0, 0, 0]
    assert bucket.acquire() == pytest.approx(1.0)
    long_idle = 10
    fake_time.now += long_idle
    assert [bucket.acquire() for _ in range(3)] == [0, 0, 0]
    assert bucket.acquire() == pytest.approx(1.0), "a long idle refills only up to burst"


def test_rate_limit_is_per_host(make_client, fake_time):
    client = make_client(lambda r: httpx.Response(200, text="ok"), use_cache=False)
    client.get("https://a.example/1")
    client.get("https://b.example/1")
    assert fake_time.sleeps == [], "different hosts do not wait for each other"
    client.get("https://a.example/2")
    assert fake_time.sleeps == [pytest.approx(1.0)]


def test_retries_5xx_with_exponential_backoff(make_client, fake_time):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(503 if len(calls) < 3 else 200, text="ok")

    client = make_client(handler, use_cache=False)
    assert client.get("https://api.example/x").text == "ok"
    assert len(calls) == 3
    backoff_base = 1.0
    assert fake_time.sleeps == [pytest.approx(backoff_base), pytest.approx(2 * backoff_base)], (
        "backoff doubles with jitter at its max, and covers the 1 req/s rate limit"
    )


def test_gives_up_after_max_retries(make_client):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(500)

    client = make_client(handler, use_cache=False)
    with pytest.raises(HttpError, match="giving up"):
        client.get("https://api.example/x")
    assert len(calls) == client.settings.max_retries + 1


@pytest.mark.parametrize("status", [429, 403])
def test_stops_on_429_and_403_without_retry(make_client, status):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers={"Retry-After": "1"})

    client = make_client(handler, use_cache=False)
    with pytest.raises(StopCrawling) as info:
        client.get("https://api.example/x")
    assert info.value.status == status
    assert len(calls) == 1


def test_other_4xx_raise_immediately(make_client):
    calls = []
    client = make_client(lambda r: calls.append(r) or httpx.Response(404), use_cache=False)
    with pytest.raises(HttpError) as info:
        client.get("https://api.example/missing")
    assert info.value.status == 404 and len(calls) == 1


def test_sends_identifying_user_agent(make_client):
    seen = {}

    def handler(request):
        seen["ua"] = request.headers["User-Agent"]
        return httpx.Response(200)

    make_client(handler, use_cache=False).get("https://api.example/x")
    assert seen["ua"].startswith("adperf/") and "test@example.com" in seen["ua"]


ROBOTS = "User-agent: *\nDisallow: /private/\n\nUser-agent: adperf\nDisallow: /no-adperf/\n"


def _site(robots_status=200, robots_body=ROBOTS):
    hits = []

    def handler(request):
        hits.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(robots_status, text=robots_body)
        return httpx.Response(200, text="page")

    return handler, hits


def test_robots_enforced_in_scrape_mode(make_client):
    handler, hits = _site()
    client = make_client(handler, mode="scrape", use_cache=False)
    assert client.get("https://site.example/public/a").text == "page"
    with pytest.raises(RobotsDisallowed):
        client.get("https://site.example/no-adperf/a")
    assert hits.count("/robots.txt") == 1, "robots.txt is parsed once per origin"
    assert "/no-adperf/a" not in hits


def test_robots_ignored_in_api_mode(make_client):
    handler, hits = _site()
    client = make_client(handler, mode="api", use_cache=False)
    client.get("https://site.example/no-adperf/a")
    assert "/robots.txt" not in hits


def test_missing_robots_allows_all(make_client):
    handler, _ = _site(robots_status=404)
    client = make_client(handler, mode="scrape", use_cache=False)
    assert client.allowed("https://site.example/anything")


def test_unreachable_robots_disallows_all(make_client):
    handler, _ = _site(robots_status=503)
    client = make_client(handler, mode="scrape", use_cache=False)
    assert not client.allowed("https://site.example/anything")


def test_crawl_delay_slows_host(make_client, fake_time):
    handler, _ = _site(robots_body="User-agent: *\nCrawl-delay: 5\n")
    client = make_client(handler, mode="scrape", use_cache=False)
    client.get("https://slow.example/a")
    client.get("https://slow.example/b")
    assert max(fake_time.sleeps) == pytest.approx(5.0)


def test_cache_serves_repeat_gets(make_client):
    calls = []
    client = make_client(lambda r: calls.append(r) or httpx.Response(200, json={"n": 1}))
    first = client.get("https://api.example/data", params={"q": "x"})
    second = client.get("https://api.example/data", params={"q": "x"})
    assert len(calls) == 1
    assert not first.from_cache and second.from_cache
    assert second.json() == {"n": 1}


def test_download_streams_to_file_and_skips_existing(make_client, tmp_path):
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(502)
        return httpx.Response(200, content=b"x" * 5000)

    client = make_client(handler)
    dest = tmp_path / "out" / "file.bin"
    assert client.download("https://files.example/f", dest).read_bytes() == b"x" * 5000
    assert not dest.with_name("file.bin.part").exists()
    client.download("https://files.example/f", dest)
    assert len(calls) == 2, "one 502 retry, then cached on disk"
