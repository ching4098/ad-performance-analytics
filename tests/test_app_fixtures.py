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
