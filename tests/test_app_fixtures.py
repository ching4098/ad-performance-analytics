from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from adperf.config import Settings
from adperf.service import state

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "app" / "src-tauri" / "tests" / "fixtures" / "service_dir.json"
HOST = "windows" if sys.platform == "win32" else "posix"
CASES = [
    c for c in json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"] if c["platform"] == HOST
]


def test_the_fixture_has_cases_for_this_platform():
    assert CASES


@pytest.mark.parametrize("case", CASES, ids=[c["input"] for c in CASES])
def test_python_still_agrees_with_the_fixture_the_rust_shell_checks(case):
    settings = Settings(ledger_path=Path(case["input"]), service_dir=None)
    assert str(settings.ledger.resolve()) == case["resolved"]
    assert state.state_dir(settings).name == case["digest"]


APP_FIXTURES = ROOT / "app" / "fixtures"


@pytest.fixture(scope="module")
def built() -> dict[str, dict]:
    from scripts import app_fixtures

    return {name: app_fixtures.build(name) for name in app_fixtures.CASES}


def committed(name: str) -> dict:
    return json.loads((APP_FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def test_the_committed_web_fixtures_are_what_the_real_service_serves_now(built):
    assert built.keys() >= {
        "home_ready",
        "brief_ready",
        "brief_empty",
        "brief_followups",
        "changes_shift",
        "changes_too_early",
    }
    for name, payload in built.items():
        assert committed(name) == payload, name


def test_the_brief_fixtures_cover_items_follow_ups_and_an_empty_day(built):
    ready, empty, follow = (
        built[n]["data"] for n in ("brief_ready", "brief_empty", "brief_followups")
    )
    assert ready["items"] and ready["held_back"] > 0 and ready["notes"]
    assert empty["items"] == [] and empty["follow_ups"] == []
    assert follow["follow_ups"] and all(i["verdict"] == "pending" for i in follow["items"])


def test_the_changes_fixtures_cover_a_real_shift_and_all_too_early(built):
    calls = {c["call"] for c in built["changes_shift"]["data"]["campaigns"]}
    assert calls == {"shift", "steady"}
    early = built["changes_too_early"]["data"]["campaigns"]
    assert early and {c["call"] for c in early} == {"too_early"}
    assert all(c["check_on"] for c in early)
