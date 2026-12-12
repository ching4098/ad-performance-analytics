from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.contract.render import text_of
from adperf.ledger import Mode, open_ledger
from adperf.warehouse import connect
from tests.conftest import FIXTURES
from tests.synthetic import day_exports

runner = CliRunner()
META = str(FIXTURES / "meta_export.csv")
TIKTOK = str(FIXTURES / "tiktok_export.csv")

HOLD = (
    "import sys, duckdb\n"
    "con = duckdb.connect(sys.argv[1])\n"
    "print('held', flush=True)\n"
    "sys.stdin.readline()\n"
)


@contextmanager
def held_open(path: Path) -> Iterator[None]:
    proc = subprocess.Popen(
        [sys.executable, "-c", HOLD, str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdout is not None and proc.stdout.readline().strip() == "held"
        yield
    finally:
        assert proc.stdin is not None
        proc.stdin.write("\n")
        proc.stdin.flush()
        proc.wait(timeout=30)


def _ok(*args: str) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, f"{args}: {result.output}"
    return result.output


@pytest.fixture
def installed(settings):
    _ok("init")
    con = open_ledger(settings, Mode.read).con
    for d in range(12):
        for s in day_exports(d):
            engine.ingest_rows(
                con,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
    con.close()
    _ok("run")
    return settings


def test_product_commands_work_while_the_warehouse_is_held_open(installed):
    with held_open(installed.warehouse):
        for command in (["run"], ["brief"], ["changes"], ["track-record"], ["capabilities"]):
            _ok(*command)
        _ok("ingest", "upload", META, "--platform", "meta", "--yes")
        result = runner.invoke(app, ["explain", "nope"])
        assert result.exit_code == 1 and "no estimate matches" in result.output


def test_research_commands_work_while_the_ledger_is_held_open(installed):
    ledger = installed.data_dir / "ledger.duckdb"
    assert ledger.exists()
    with held_open(ledger):
        _ok("fetch", "upload_csv", "-o", f"file={TIKTOK}", "-o", "platform=tiktok")
        assert "1 rows" in _ok("load", "upload_csv")
        _ok("build")
        assert "1" in _ok("query", "SELECT count(*) AS n FROM marts.fct_ad_delivery_daily")


TABLES = (
    "raw.upload_delivery",
    "engine.uploads",
    "engine.estimates",
    "engine.score_memo",
    "engine.decisions",
)


def _counts(con) -> list[int]:
    return [con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES]


@pytest.fixture
def legacy(settings):
    con = connect(settings=settings)
    engine.ensure_schema(con)
    for d in range(12):
        for s in day_exports(d):
            engine.ingest_rows(
                con,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
    engine.run(con)
    rec = engine.run(con).recommendations[0]
    engine.decide(con, rec.recommendation_id, "approved", note="kept")
    expected = text_of(engine.brief_view(engine.brief(con)))
    counts = _counts(con)
    con.close()
    assert counts[0] > 0 and counts[2] > 0 and counts[4] == 1
    return settings, counts, expected


def test_an_existing_install_moves_into_the_ledger_once(legacy):
    settings, counts, expected = legacy
    assert not settings.ledger.exists()
    first = runner.invoke(app, ["brief"])
    assert first.exit_code == 0, first.output
    assert f"ledger: moved your uploads and answers to {settings.ledger.resolve()}" in first.output
    assert (
        first.output.replace(
            f"ledger: moved your uploads and answers to {settings.ledger.resolve()}\n", ""
        ).strip()
        == expected.strip()
    )
    con = open_ledger(settings, Mode.read).con
    assert _counts(con) == counts
    con.close()
    wh = connect(settings=settings)
    assert _counts(wh) == counts
    wh.close()

    again = runner.invoke(app, ["brief"])
    assert "moved" not in again.output and again.output.strip() == expected.strip()
    con = open_ledger(settings, Mode.read).con
    assert _counts(con) == counts
    con.close()


def test_a_retraction_in_an_existing_install_moves_into_the_ledger(settings):
    con = connect(settings=settings)
    engine.ensure_schema(con)
    for d in range(2):
        for s in day_exports(d):
            engine.ingest_rows(
                con,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
    upload = engine.uploads_view(con).data.uploads[0].upload_id
    engine.retract_upload(con, upload, today=day_exports(1)[0].known_at)
    events = con.execute("SELECT * FROM engine.upload_events").fetchall()
    con.close()

    ledger = open_ledger(settings, Mode.read).con
    try:
        assert ledger.execute("SELECT * FROM engine.upload_events").fetchall() == events
        assert engine.upload_state(ledger, upload) == "retracted"
    finally:
        ledger.close()


def test_a_copy_cut_short_leaves_no_ledger_and_the_next_run_finishes_it(legacy, monkeypatch):
    settings, counts, _ = legacy
    stale = settings.ledger.with_name(settings.ledger.name + ".partial")
    stale.write_bytes(b"half a file")

    def cut_short(*_args):
        raise OSError("power cut")

    monkeypatch.setattr("adperf.ledger.os.replace", cut_short)
    result = runner.invoke(app, ["brief"])
    assert result.exit_code != 0 and not settings.ledger.exists()
    monkeypatch.undo()

    done = runner.invoke(app, ["brief"])
    assert done.exit_code == 0, done.output
    con = open_ledger(settings, Mode.read).con
    assert _counts(con) == counts
    con.close()
    assert not stale.exists()


def test_a_busy_warehouse_stops_the_move_and_creates_no_ledger(legacy):
    settings, _, _ = legacy
    with held_open(settings.warehouse):
        result = runner.invoke(app, ["brief"])
    assert result.exit_code == 1 and "open in another process" in result.output
    assert not settings.ledger.exists()
