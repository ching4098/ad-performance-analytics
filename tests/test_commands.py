from __future__ import annotations

import json
import os

from typer.testing import CliRunner

from adperf.commands import app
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

    out = _run("ingest", "upload", str(FIXTURES / "meta_export.csv"), "--platform", "meta", "--yes")
    assert "spend             <- Amount spent (JPY)" in out
    assert "2 rows" in out
    out = _run("ingest", "upload", str(FIXTURES / "meta_export.csv"), "--platform", "meta", "--yes")
    assert "skipped (already loaded)" in out
    assert settings.ledger.exists()

    _run("fetch", "upload_csv", "-o", f"file={FIXTURES / 'meta_export.csv'}", "-o", "platform=meta")
    assert "2 rows" in _run("load", "upload_csv")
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


def test_analyze_uplift_command(settings, monkeypatch):
    from tests.fakes import install_fake_sklift

    install_fake_sklift(monkeypatch)
    _run("fetch", "sklift_uplift", "-o", "datasets=hillstrom")
    _run("load", "sklift_uplift")
    _run("build")
    out = _run("analyze", "uplift", "--dataset", "hillstrom", "--outcome", "visit")
    assert "Qini" in out


def test_engine_commands(settings, tmp_path):
    from tests.synthetic import day, day_exports

    for d in range(9):
        for s in day_exports(d):
            path = tmp_path / s.source_file
            s.frame.rename(columns={"device": "Screen"}).to_csv(path, index=False)
            args = ["ingest", "upload", str(path), "--known-at", day(d).isoformat(), "--yes"]
            if s.breakdown.dims:
                args += ["--dimension", "device=Screen"]
            out = _run(*args)
    assert "breakdown: device" in out and "device            <- Screen" in out

    out = _run("capabilities", "--as-of", day(3).isoformat())
    assert "no   Conversions by day 7 after delivery (early" in out
    assert "uploaded again 7 or more days after delivery" in out
    out = _run("capabilities")
    assert "yes  Conversions by day 7 after delivery (early" in out
    assert "no   Conversions by day 30 after delivery (30-day" in out
    assert "uploaded again 30 or more days after delivery" in out

    assert f"as of {day(7)}" in _run("run", "--as-of", day(7).isoformat())
    out = _run("run")
    assert f"as of {day(8)}" in out and "36 forecasts" in out and "newly logged" in out
    estimate_id = next(line.split()[0] for line in out.splitlines() if "(early forecast;" in line)
    out = _run("explain", estimate_id)
    assert "recent day(s) are still missing late conversions" in out
    assert "0 newly logged" in _run("run")

    out = _run("track-record")
    assert "delay_forecast@6[horizon=7]" in out and "age=6d" in out

    rec = next(line.split()[0] for line in _run("run").splitlines() if "favour" in line)
    assert "[approved]" in _run("recommend", "approve", rec)
    assert f"{rec}" in _run("run") and "[approved]" in _run("run")

    result = runner.invoke(app, ["explain", "nope"])
    assert result.exit_code == 1 and "no estimate matches" in result.output


def test_run_leads_with_each_campaigns_total(settings):
    import re

    from adperf import engine
    from adperf.ledger import Mode, open_ledger
    from tests.synthetic import day_exports

    ledger = open_ledger(settings, Mode.read).con
    for d in range(12):
        for s in day_exports(d):
            if not s.breakdown.dims:
                engine.ingest_rows(
                    ledger,
                    s.frame[s.frame["campaign_id"] == "c1"],
                    platform=s.platform,
                    breakdown=s.breakdown,
                    known_at=s.known_at,
                    source_file=s.source_file,
                )
    ledger.close()
    out = _run("run")
    ids = re.findall(r"^  ([0-9a-f]{8})  ", out, flags=re.M)
    text = re.sub(r"^  [0-9a-f]{8}  ", "  <id>  ", out, flags=re.M)
    if os.environ.get("ADPERF_REGOLD"):
        (FIXTURES / "golden_run_one_campaign.txt").write_text(text, encoding="utf-8")
    golden = (FIXTURES / "golden_run_one_campaign.txt").read_text(encoding="utf-8")
    assert text == golden
    assert "recent day(s) are still missing" in _run("explain", ids[0])
    assert "per conversion once late ones arrive" in _run("explain", ids[1])


def test_track_record_reports_by_stratum_and_by_size(settings):
    from adperf import engine
    from adperf.ledger import Mode, open_ledger
    from tests.synthetic import day, day_exports

    ledger = open_ledger(settings, Mode.read).con
    for d in range(17):
        for s in day_exports(d, late=2.0, late_from=8):
            engine.ingest_rows(
                ledger,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
        engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(), engine.CampaignTotal()))
    ledger.close()
    text = _run("track-record")
    golden = FIXTURES / "golden_track_record.txt"
    if os.environ.get("ADPERF_REGOLD"):
        golden.write_text(text, encoding="utf-8")
    assert text == golden.read_text(encoding="utf-8")


GOLDEN = FIXTURES / "two_horizons.txt"


def test_run_and_explain_tell_the_early_forecast_from_the_30_day_one(settings):
    from adperf import engine
    from adperf.ledger import Mode, open_ledger
    from tests.synthetic import day, slow_campaign_export

    ledger = open_ledger(settings, Mode.read).con
    for d in range(35):
        s = slow_campaign_export(d)
        engine.ingest_rows(
            ledger,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
        )
    ledger.close()
    early_only = _run("run", "--as-of", day(20).isoformat(), "--show", "2")
    both = _run("run", "--show", "2")
    ids = [line.split()[0] for line in both.splitlines() if "forecast;" in line]
    text = "\n".join([early_only, both, _run("explain", ids[0]), _run("explain", ids[2])])
    if os.environ.get("ADPERF_REGOLD"):
        GOLDEN.write_text(text, encoding="utf-8")
    assert text == GOLDEN.read_text(encoding="utf-8")


def test_recommend_decisions_print_an_envelope_with_json(settings, tmp_path):
    from tests.synthetic import day, day_exports

    for d in range(9):
        for s in day_exports(d):
            path = tmp_path / s.source_file
            s.frame.rename(columns={"device": "Screen"}).to_csv(path, index=False)
            args = ["ingest", "upload", str(path), "--known-at", day(d).isoformat(), "--yes"]
            if s.breakdown.dims:
                args += ["--dimension", "device=Screen"]
            _run(*args)
    rec = next(line.split()[0] for line in _run("run").splitlines() if "favour" in line)
    body = json.loads(_run("recommend", "reject", rec, "--json"))
    assert body["command"] == "decision"
    assert body["data"]["recommendation_id"] == rec and body["data"]["verdict"] == "rejected"
