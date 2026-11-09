from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from adperf.config import Settings, get_settings
from adperf.http import PoliteClient
from adperf.warehouse import connect

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Settings rooted in a temp dir; also what get_settings() returns during the test."""
    monkeypatch.setenv("ADPERF_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ADPERF_CONTACT", "test@example.com")
    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()


@pytest.fixture
def con(settings: Settings):
    c = connect(settings=settings)
    yield c
    c.close()


class FakeTime:
    """Deterministic clock: sleep() advances now()."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def fake_time() -> FakeTime:
    return FakeTime()


@pytest.fixture
def make_client(settings: Settings, fake_time: FakeTime) -> Callable[..., PoliteClient]:
    def factory(handler: Callable[[httpx.Request], httpx.Response], **kw: object) -> PoliteClient:
        return PoliteClient(
            settings,
            transport=httpx.MockTransport(handler),
            sleep=fake_time.sleep,
            clock=fake_time.clock,
            jitter=lambda: 1.0,
            **kw,  # type: ignore[arg-type]
        )

    return factory
