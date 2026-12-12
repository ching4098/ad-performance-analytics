from __future__ import annotations

from datetime import date

import pytest
from pydantic import TypeAdapter
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.contract.types import AnyEnvelope
from adperf.ledger import Mode, open_ledger
from tests.conftest import FIXTURES

runner = CliRunner()
META = str(FIXTURES / "meta_export.csv")
KNOWN = date(2026, 3, 2)

SPLIT = (
    "Day,Campaign name,Audience,Impressions,Link clicks,Amount spent,Purchases\n"
    "2026-03-01,Spring,lookalike,1000,50,100,5\n"
    "2026-03-01,Spring,retarget,800,60,90,9\n"
)


def _snapshot(settings):
    raw = sorted(p.name for p in settings.raw_dir.rglob("*") if p.is_file())
    return (settings.warehouse.exists(), raw)


def _upload_rows(ledger):
    return ledger.execute(
        "SELECT date, campaign_id, spend, conversions, upload_id FROM raw.upload_delivery "
        "ORDER BY date, campaign_id"
    ).fetchall()


def test_preview_writes_nothing(settings):
    runner.invoke(app, ["init"])
    before = _snapshot(settings)
    result = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"])
    assert result.exit_code == 2
    assert "matched columns:" in result.output and "2 rows" in result.output
    assert _snapshot(settings) == before
    ledger = open_ledger(settings, Mode.read).con
    try:
        assert ledger.execute("SELECT count(*) FROM engine.uploads").fetchone()[0] == 0
    finally:
        ledger.close()


def test_preview_on_a_fresh_data_dir_creates_nothing(settings):
    result = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"])
    assert result.exit_code == 2
    assert not settings.warehouse.exists()
    assert not settings.raw_dir.exists()


def test_commit_stores_exactly_the_previewed_rows_even_if_the_file_changes(ledger, tmp_path):
    export = tmp_path / "e.csv"
    export.write_bytes((FIXTURES / "meta_export.csv").read_bytes())
    prepared = engine.prepare_upload(
        export, platform="meta", known_at=KNOWN, today=date(2026, 12, 9)
    )
    previewed = engine.upload_preview_view(prepared, already_loaded=False).data
    export.write_text("Day,Impressions\n2026-01-01,1\n", encoding="utf-8")
    report = engine.commit_upload(ledger, prepared, today=prepared.known_at)
    assert report.upload_id == previewed.upload_id and report.rows == previewed.rows
    stored = _upload_rows(ledger)
    assert len(stored) == previewed.rows
    assert {r[4] for r in stored} == {previewed.upload_id}
    assert engine.is_loaded(ledger, previewed.upload_id)
    assert engine.upload_preview_view(prepared, already_loaded=True).data.already_loaded


def test_a_blocked_upload_shows_the_hint_and_cannot_be_committed(settings, ledger, tmp_path):
    export = tmp_path / "split.csv"
    export.write_text(SPLIT, encoding="utf-8")
    result = runner.invoke(app, ["ingest", "upload", str(export), "--platform", "meta", "--yes"])
    assert result.exit_code == 1
    assert '--dimension x_audience="Audience"' in result.output
    assert ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone()[0] == 0


def test_no_tty_without_yes_exits_2_and_writes_nothing(settings, ledger):
    before = ledger.execute("SELECT count(*) FROM engine.uploads").fetchone()[0]
    result = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"])
    assert result.exit_code == 2
    assert ledger.execute("SELECT count(*) FROM engine.uploads").fetchone()[0] == before == 0
    assert not list(settings.raw_dir.rglob("*.csv"))


def test_yes_commits_and_a_repeat_is_skipped(settings, ledger):
    args = ["ingest", "upload", META, "--platform", "meta", "--yes"]
    first = runner.invoke(app, args)
    assert first.exit_code == 0 and "Wrote 2 rows." in first.output
    assert len(_upload_rows(ledger)) == 2
    assert len(list(settings.raw_dir.rglob("*meta_export.csv"))) == 1
    again = runner.invoke(app, args)
    assert again.exit_code == 0 and "skipped (already loaded)" in again.output
    assert len(_upload_rows(ledger)) == 2


def test_a_terminal_user_is_asked_once(settings, ledger, monkeypatch):
    monkeypatch.setattr("adperf.commands._interactive", lambda: True)
    declined = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"], input="n\n")
    assert declined.exit_code == 2 and not _upload_rows(ledger)
    no_answer = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"], input="")
    assert no_answer.exit_code == 2 and not _upload_rows(ledger)
    accepted = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta"], input="y\n")
    assert accepted.exit_code == 0 and accepted.output.count("Write them?") == 1
    assert len(_upload_rows(ledger)) == 2


def test_json_preview_validates_writes_nothing_and_yes_commits(settings, ledger):
    adapter = TypeAdapter(AnyEnvelope)
    preview = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta", "--json"])
    assert preview.exit_code == 0
    env = adapter.validate_json(preview.output)
    assert env.command == "upload.preview" and env.data.rows == 2 and not env.data.blocked
    assert not _upload_rows(ledger)
    done = runner.invoke(app, ["ingest", "upload", META, "--platform", "meta", "--json", "--yes"])
    assert done.exit_code == 0
    env = adapter.validate_json(done.output)
    assert env.command == "upload.commit" and env.data.rows_written == 2
    assert len(_upload_rows(ledger)) == 2


@pytest.mark.parametrize("flag", ["--json", "--yes"])
def test_blocked_exits_1_under_either_flag(settings, tmp_path, flag):
    export = tmp_path / "split.csv"
    export.write_text(SPLIT, encoding="utf-8")
    result = runner.invoke(app, ["ingest", "upload", str(export), "--platform", "meta", flag])
    assert result.exit_code == 1


@pytest.mark.parametrize(
    ("content", "words"),
    [
        (b"", "has no content"),
        (bytes(range(256)) * 4, "binary file"),
        (b"date,campaign_id,spend,impressions,clicks\n", "no data rows"),
    ],
)
def test_a_file_that_cannot_be_read_exits_2_with_one_error_line(settings, tmp_path, content, words):
    export = tmp_path / "bad.csv"
    export.write_bytes(content)
    result = CliRunner().invoke(app, ["ingest", "upload", str(export)])
    assert result.exit_code == 2
    lines = result.stderr.strip().splitlines()
    assert len(lines) == 1 and lines[0].startswith("error: ") and words in lines[0]
    assert "Traceback" not in result.output + result.stderr
