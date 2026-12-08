from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from adperf.commands import app
from tests.conftest import FIXTURES

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "adperf"
META = str(FIXTURES / "meta_export.csv")

BAR_ON_DRIVER = """
import os, sys, duckdb
real = duckdb.connect
class Slow:
    def __init__(self, con):
        self.con = con
        self.armed = False
        self.disabled = False
    def arm(self):
        self.armed = True
        saved = os.dup(1)
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        try:
            self.con.execute("SET progress_bar_time = 0")
            if self.disabled:
                self.con.execute("SET enable_progress_bar = false")
        finally:
            os.dup2(saved, 1)
    def execute(self, sql, *a, **k):
        if sql.lstrip().upper().startswith("SET ENABLE_PROGRESS_BAR"):
            self.disabled = sql.upper().rstrip().endswith("FALSE")
        elif not self.armed:
            self.arm()
        return self.con.execute(sql, *a, **k)
    def __getattr__(self, name):
        return getattr(self.con, name)
duckdb.connect = lambda *a, **k: Slow(real(*a, **k))
from adperf.commands import app
app(sys.argv[1:])
"""

DIRECT_CONNECT = re.compile(r"\bduckdb\.connect\(")


def _adperf(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", BAR_ON_DRIVER, *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
    )


@pytest.mark.parametrize("command", [["run", "--json"], ["capabilities", "--json"]])
def test_json_stdout_is_only_the_envelope(settings, command: list[str]) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["init"]).exit_code == 0
    assert (
        runner.invoke(app, ["ingest", "upload", META, "--platform", "meta", "--yes"]).exit_code == 0
    )
    result = _adperf(*command)
    assert result.returncode == 0, result.stderr
    json.loads(result.stdout)
    assert result.stdout.strip().startswith("{") and result.stdout.strip().endswith("}")


def test_every_connection_goes_through_open_duckdb() -> None:
    offenders = [
        f"{path.relative_to(ROOT).as_posix()}:{n}"
        for path in SRC.rglob("*.py")
        if path.name != "duck.py"
        for n, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        if DIRECT_CONNECT.search(line)
    ]
    assert not offenders, f"use adperf.duck.open_duckdb, not duckdb.connect: {offenders}"
