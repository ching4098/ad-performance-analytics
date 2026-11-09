"""Polite HTTP client: per-host rate limiting, backoff, robots.txt, on-disk cache.

Rules (see docs/scraping-policy.md):
- every request goes through a per-host token bucket (default 1 req/s);
- 5xx and transport errors are retried with exponential backoff and jitter;
- 403 and 429 raise `StopCrawling` straight away, with no retry;
- in "scrape" mode, robots.txt is fetched once per host and enforced (RFC 9309).
"""

from __future__ import annotations

import hashlib
import json
import random
import threading
import time
import urllib.robotparser
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlencode, urlsplit

import httpx

from adperf.config import Settings, get_settings

Mode = Literal["api", "scrape"]


class HttpError(RuntimeError):
    def __init__(self, message: str, url: str, status: int | None = None) -> None:
        super().__init__(message)
        self.url = url
        self.status = status


class StopCrawling(HttpError):
    """The server refused (403) or asked us to slow down (429). Do not retry."""


class RobotsDisallowed(HttpError):
    """robots.txt disallows this URL for our user agent."""


class TokenBucket:
    """Token bucket: `rate` tokens per second, up to `burst` stored."""

    def __init__(
        self,
        rate: float,
        burst: int = 1,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if rate <= 0:
            raise ValueError("rate must be positive")
        self.rate = rate
        self.burst = burst
        self._clock = clock
        self._sleep = sleep
        self._tokens = float(burst)
        self._last = clock()
        self._lock = threading.Lock()

    def acquire(self) -> float:
        """Take one token, sleeping if needed. Returns seconds waited."""
        with self._lock:
            now = self._clock()
            self._tokens = min(self.burst, self._tokens + (now - self._last) * self.rate)
            self._last = now
            wait = 0.0
            if self._tokens < 1:
                wait = (1 - self._tokens) / self.rate
                self._sleep(wait)
                self._last = self._clock()
                self._tokens = 1.0
            self._tokens -= 1
            return wait


class HostRateLimiter:
    """One token bucket per host. A robots.txt Crawl-delay can lower a host's rate."""

    def __init__(
        self,
        rate: float,
        burst: int = 1,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.rate, self.burst, self._clock, self._sleep = rate, burst, clock, sleep
        self._buckets: dict[str, TokenBucket] = {}
        self._lock = threading.Lock()

    def set_min_interval(self, host: str, seconds: float) -> None:
        rate = min(self.rate, 1.0 / seconds) if seconds > 0 else self.rate
        with self._lock:
            self._buckets[host] = TokenBucket(rate, 1, self._clock, self._sleep)

    def acquire(self, host: str) -> float:
        with self._lock:
            bucket = self._buckets.get(host)
            if bucket is None:
                bucket = TokenBucket(self.rate, self.burst, self._clock, self._sleep)
                self._buckets[host] = bucket
        return bucket.acquire()


@dataclass
class CachedResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    content: bytes
    from_cache: bool = False
    fetched_at: float = field(default_factory=time.time)

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.content)


class ResponseCache:
    """Stores successful GET responses on disk, keyed by URL, with a TTL."""

    def __init__(self, directory: Path, ttl_seconds: float) -> None:
        self.dir = directory
        self.ttl = ttl_seconds

    def _paths(self, url: str) -> tuple[Path, Path]:
        key = hashlib.sha256(url.encode()).hexdigest()
        return self.dir / f"{key}.json", self.dir / f"{key}.body"

    def get(self, url: str) -> CachedResponse | None:
        meta_p, body_p = self._paths(url)
        if not (meta_p.exists() and body_p.exists()):
            return None
        meta = json.loads(meta_p.read_text())
        if time.time() - meta["fetched_at"] > self.ttl:
            return None
        return CachedResponse(
            url=meta["url"],
            status_code=meta["status_code"],
            headers=meta["headers"],
            content=body_p.read_bytes(),
            from_cache=True,
            fetched_at=meta["fetched_at"],
        )

    def put(self, resp: CachedResponse) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        meta_p, body_p = self._paths(resp.url)
        body_p.write_bytes(resp.content)
        meta = {
            "url": resp.url,
            "status_code": resp.status_code,
            "headers": resp.headers,
            "fetched_at": resp.fetched_at,
        }
        meta_p.write_text(json.dumps(meta))


def _with_params(url: str, params: dict[str, Any] | None) -> str:
    if not params:
        return url
    return f"{url}{'&' if '?' in url else '?'}{urlencode(params)}"


class PoliteClient:
    """httpx wrapper that every source uses for network access."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        mode: Mode = "api",
        transport: httpx.BaseTransport | None = None,
        use_cache: bool = True,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        jitter: Callable[[], float] = random.random,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.mode = mode
        self.user_agent = self.settings.user_agent or "adperf"
        self._sleep = sleep
        self._jitter = jitter
        self.limiter = HostRateLimiter(
            self.settings.rate_limit_per_sec, self.settings.rate_limit_burst, clock, sleep
        )
        self.cache = (
            ResponseCache(self.settings.cache_dir / "http", self.settings.cache_ttl_hours * 3600)
            if use_cache
            else None
        )
        headers = {"User-Agent": self.user_agent, **(extra_headers or {})}
        self._client = httpx.Client(
            headers=headers,
            timeout=self.settings.http_timeout,
            follow_redirects=True,
            transport=transport,
        )
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}

    def __enter__(self) -> PoliteClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    # robots.txt -----------------------------------------------------------

    def _robots_for(self, url: str) -> urllib.robotparser.RobotFileParser:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        parser = self._robots.get(origin)
        if parser is not None:
            return parser
        parser = urllib.robotparser.RobotFileParser(f"{origin}/robots.txt")
        self.limiter.acquire(parts.netloc)
        try:
            resp = self._client.get(f"{origin}/robots.txt")
            status = resp.status_code
        except httpx.TransportError:
            status = 599
        if status == 200:
            parser.parse(resp.text.splitlines())
        elif 400 <= status < 500 and status != 429:
            parser.parse([])  # RFC 9309: robots.txt "unavailable" means no restrictions
        else:
            parser.parse(["User-agent: *", "Disallow: /"])  # unreachable: assume full disallow
        delay = parser.crawl_delay(self.user_agent)
        if delay:
            self.limiter.set_min_interval(parts.netloc, float(delay))
        self._robots[origin] = parser
        return parser

    def allowed(self, url: str) -> bool:
        return self._robots_for(url).can_fetch(self.user_agent, url)

    def _check_robots(self, url: str) -> None:
        if self.mode == "scrape" and not self.allowed(url):
            raise RobotsDisallowed(f"robots.txt disallows {url}", url)

    # requests -------------------------------------------------------------

    def _backoff(self, attempt: int, retry_after: str | None) -> float:
        delay = min(self.settings.backoff_max, self.settings.backoff_base * (2**attempt))
        delay *= 0.5 + self._jitter() / 2
        if retry_after and retry_after.isdigit():
            delay = max(delay, min(float(retry_after), self.settings.backoff_max))
        return delay

    def _send(self, url: str, *, stream: bool = False, **kwargs: Any) -> httpx.Response:
        """GET with rate limiting and retries. Caller must close streamed responses."""
        self._check_robots(url)
        host = urlsplit(url).netloc
        last_error = ""
        for attempt in range(self.settings.max_retries + 1):
            self.limiter.acquire(host)
            try:
                request = self._client.build_request("GET", url, **kwargs)
                resp = self._client.send(request, stream=stream)
            except httpx.TransportError as exc:
                last_error = f"transport error: {exc}"
                self._sleep(self._backoff(attempt, None))
                continue
            if resp.status_code in (403, 429):
                resp.close()
                raise StopCrawling(
                    f"HTTP {resp.status_code} from {host}; stopping (no retry)",
                    url,
                    resp.status_code,
                )
            if resp.status_code >= 500:
                last_error = f"HTTP {resp.status_code}"
                retry_after = resp.headers.get("Retry-After")
                resp.close()
                self._sleep(self._backoff(attempt, retry_after))
                continue
            if resp.status_code >= 400:
                resp.close()
                raise HttpError(f"HTTP {resp.status_code} for {url}", url, resp.status_code)
            return resp
        raise HttpError(f"giving up on {url} after retries ({last_error})", url)

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        use_cache: bool = True,
    ) -> CachedResponse:
        full = _with_params(url, params)
        if use_cache and self.cache is not None:
            hit = self.cache.get(full)
            if hit is not None:
                return hit
        resp = self._send(full, headers=headers)
        out = CachedResponse(
            url=full,
            status_code=resp.status_code,
            headers=dict(resp.headers),
            content=resp.content,
        )
        if use_cache and self.cache is not None:
            self.cache.put(out)
        return out

    def download(
        self,
        url: str,
        dest: Path,
        *,
        headers: dict[str, str] | None = None,
        overwrite: bool = False,
    ) -> Path:
        """Stream `url` to `dest` (via a .part file). Skips if `dest` already exists."""
        if dest.exists() and not overwrite:
            return dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        for attempt in range(self.settings.max_retries + 1):
            resp = self._send(url, stream=True, headers=headers)
            try:
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=1 << 20):
                        fh.write(chunk)
                break
            except httpx.TransportError as exc:
                if attempt == self.settings.max_retries:
                    raise HttpError(f"download of {url} kept failing: {exc}", url) from exc
                self._sleep(self._backoff(attempt, None))
            finally:
                resp.close()
        tmp.replace(dest)
        return dest
