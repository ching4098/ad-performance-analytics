from __future__ import annotations

from typer.testing import CliRunner

from adperf.cli import app
from tests.conftest import FIXTURES

runner = CliRunner()


def _run(*args: str):
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def test_end_to_end_upload_build_query(settings):
    out = _run("init")
    assert "warehouse" in out
    assert settings.warehouse.exists()

    out = _run("sources", "list")
    assert "upload_csv" in out and "CC BY-NC-SA 4.0" in out

    out = _run("ingest", "upload", str(FIXTURES / "meta_export.csv"), "--platform", "meta")
    assert "spend             <- Amount spent (JPY)" in out
    assert "2 rows" in out
    out = _run("ingest", "upload", str(FIXTURES / "meta_export.csv"), "--platform", "meta")
    assert "skipped (already loaded)" in out

    out = _run("build")
    assert "ok       marts/fct_ad_delivery_daily.sql" in out

    out = _run(
        "query", "SELECT currency, sum(spend) AS spend FROM marts.fct_ad_delivery_daily GROUP BY 1"
    )
    assert "JPY" in out and "85678" in out


def test_fetch_and_load_options(settings):
    _run(
        "fetch",
        "upload_csv",
        "-o",
        f"file={FIXTURES / 'tiktok_export.csv'}",
        "-o",
        "platform=tiktok",
    )
    out = _run("load", "upload_csv")
    assert "raw.upload_delivery" in out and "1 rows" in out


def test_errors_are_reported_cleanly(settings):
    result = runner.invoke(app, ["fetch", "nope"])
    assert result.exit_code == 1 and "unknown source" in result.output
    result = runner.invoke(app, ["load", "kuairec"])
    assert result.exit_code == 1 and "nothing landed" in result.output
    result = runner.invoke(app, ["query", "SELECT * FROM missing_table"])
    assert result.exit_code == 1


def test_analyze_uplift_cli(settings, monkeypatch):
    from tests.fakes import install_fake_sklift

    install_fake_sklift(monkeypatch)
    _run("fetch", "sklift_uplift", "-o", "datasets=hillstrom")
    _run("load", "sklift_uplift")
    _run("build")
    out = _run("analyze", "uplift", "--dataset", "hillstrom", "--outcome", "visit")
    assert "Qini" in out
