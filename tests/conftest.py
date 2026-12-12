from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from hypothesis import settings

import adperf
from adperf import engine
from adperf.config import Settings, get_settings
from adperf.contract.render import text_of
from adperf.http import PoliteClient
from adperf.ledger import Mode, open_ledger
from adperf.warehouse import connect

FIXTURES = Path(__file__).parent / "fixtures"

settings.register_profile("adperf", derandomize=True, deadline=None, max_examples=100)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "adperf"))


def pytest_configure(config: pytest.Config) -> None:
    root = Path(config.rootpath).resolve()
    imported = Path(adperf.__file__).resolve().parent
    if imported != root / "src" / "adperf":
        raise pytest.UsageError(
            f"tests imported adperf from {imported}, not from this checkout ({root}); "
            "run pytest from the checkout under test"
        )
    inherited = os.environ.get("PYTHONPATH")
    paths = [str(root / "src"), str(root), *([inherited] if inherited else [])]
    os.environ["PYTHONPATH"] = os.pathsep.join(paths)


def explain_data(con, estimate_id: str):
    return engine.explain_view(con, estimate_id).data


def explain_text(con, estimate_id: str) -> str:
    return text_of(engine.explain_view(con, estimate_id))


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("ADPERF_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ADPERF_CONTACT", "test@example.com")
    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()


@pytest.fixture
def warehouse(settings: Settings):
    c = connect(settings=settings)
    yield c
    c.close()


@pytest.fixture
def ledger(settings: Settings):
    c = open_ledger(settings, Mode.read).con
    yield c
    c.close()


class FakeTime:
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
