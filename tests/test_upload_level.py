from __future__ import annotations

from datetime import date, timedelta

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.contract.types import Code
from adperf.engine import Issue, IssueCode, PreviewLevel, Severity, level_of
from adperf.errors import Refusal
from adperf.platforms import AUTO
from tests.conftest import FIXTURES

runner = CliRunner()
META = FIXTURES / "meta_export.csv"
KNOWN = date(2026, 3, 2)
TODAY = date(2026, 3, 2)

HEADER = "Day,Campaign name,Impressions,Link clicks,Amount spent,Currency\n"


def _csv(tmp_path, rows: list[str], name: str = "export.csv"):
    path = tmp_path / name
    path.write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def _prepare(path, platform: str = "meta"):
    return engine.prepare_upload(path, platform=platform, known_at=KNOWN, today=TODAY)


def _codes(prepared) -> dict[str, Issue]:
    return {i.code.value: i for i in prepared.quality.issues}


def test_the_level_is_the_worst_severity_of_the_issues():
    def issue(severity: Severity) -> Issue:
        return Issue(IssueCode.UNKNOWN_HEADERS, severity, 1, "x")

    assert level_of([]) is PreviewLevel.OK
    assert level_of([issue(Severity.INFO)]) is PreviewLevel.OK
    assert level_of([issue(Severity.INFO), issue(Severity.WARN)]) is PreviewLevel.WARN
    assert level_of([issue(Severity.WARN), issue(Severity.BLOCK)]) is PreviewLevel.BLOCK


def test_a_clean_export_is_ok_and_an_export_with_a_warning_is_warn(tmp_path):
    clean = _prepare(META)
    assert clean.level is PreviewLevel.OK
    bad = _csv(tmp_path, ["2026-03-01,Spring,1000,50,10,JPY", "2026-03-02,Spring,1000,x,10,JPY"])
    assert _prepare(bad).level is PreviewLevel.WARN


def test_a_forced_platform_that_drops_the_spend_and_click_columns_is_blocked_and_names_the_match():
    prepared = _prepare(META, "google_ads")
    lost = _codes(prepared)["measure_lost"]
    assert prepared.level is PreviewLevel.BLOCK
    assert lost.severity is Severity.BLOCK and lost.overridable
    assert "Meta matches" in lost.detail and '"Amount spent (JPY)" (spend)' in lost.detail
    view = engine.upload_preview_view(prepared, already_loaded=False).data
    assert view.level == "block" and view.blocked
    assert [i.overridable for i in view.quality if i.code == "measure_lost"] == [True]


def test_the_detected_platform_loses_no_measure():
    prepared = _prepare(META, AUTO)
    assert "measure_lost" not in _codes(prepared)
    assert prepared.platform == "meta"


def test_a_lossy_upload_is_refused_until_its_code_is_accepted(ledger):
    prepared = _prepare(META, "google_ads")
    with pytest.raises(Refusal) as refused:
        engine.commit_upload(ledger, prepared, today=prepared.known_at)
    assert refused.value.code is Code.upload_blocked and "measure_lost" in str(refused.value)
    with pytest.raises(Refusal):
        engine.commit_upload(ledger, prepared, [IssueCode.MIXED_CURRENCY], today=prepared.known_at)
    report = engine.commit_upload(
        ledger, prepared, [IssueCode.MEASURE_LOST], today=prepared.known_at
    )
    assert report.rows == 2
    stored = ledger.execute("SELECT quality FROM engine.uploads").fetchone()[0]
    kept = {i.code: i for i in engine.QualityReport.from_json(stored).issues}
    assert kept[IssueCode.MEASURE_LOST].accepted


def test_negative_spend_and_mixed_currency_block_but_can_be_accepted(tmp_path):
    refund = _prepare(_csv(tmp_path, ["2026-03-01,Spring,1000,50,-10,JPY"]))
    issue = _codes(refund)["negative_spend"]
    assert refund.level is PreviewLevel.BLOCK and issue.overridable
    assert not refund.blocking([IssueCode.NEGATIVE_SPEND])
    mixed = _prepare(
        _csv(tmp_path, ["2026-03-01,Spring,1000,50,10,JPY", "2026-03-01,Other,1000,50,10,USD"])
    )
    assert _codes(mixed)["mixed_currency"].overridable and mixed.level is PreviewLevel.BLOCK


def test_rows_dated_after_tomorrow_are_blocked_and_cannot_be_accepted(tmp_path):
    soon = (TODAY + timedelta(days=1)).isoformat()
    later = (TODAY + timedelta(days=2)).isoformat()
    assert _prepare(_csv(tmp_path, [f"{soon},Spring,1000,50,10,JPY"])).level is PreviewLevel.OK
    prepared = _prepare(_csv(tmp_path, [f"{later},Spring,1000,50,10,JPY"], "late.csv"))
    issue = _codes(prepared)["future_rows"]
    assert prepared.level is PreviewLevel.BLOCK and not issue.overridable
    assert prepared.blocking([IssueCode.FUTURE_ROWS]) == (issue,)


def test_a_second_upload_of_the_same_days_on_the_same_known_day_warns(ledger, tmp_path):
    first = _prepare(META, "google_ads")
    engine.commit_upload(ledger, first, [IssueCode.MEASURE_LOST], today=first.known_at)
    second = engine.note_overlap(ledger, _prepare(META, AUTO))
    issue = _codes(second)["overlaps_upload"]
    assert issue.severity is Severity.WARN and issue.count == 1
    assert second.level is PreviewLevel.WARN
    assert engine.note_overlap(ledger, first) is first


def test_the_script_command_needs_accept_and_yes_does_not_imply_it(settings, ledger):
    refused = runner.invoke(
        app, ["ingest", "upload", str(META), "--platform", "google_ads", "--yes"]
    )
    assert refused.exit_code == 1 and "measure_lost" in refused.output
    assert ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone()[0] == 0
    unknown = runner.invoke(
        app, ["ingest", "upload", str(META), "--platform", "google_ads", "--accept", "bogus"]
    )
    assert unknown.exit_code == 2
    hard = runner.invoke(
        app,
        ["ingest", "upload", str(META), "--platform", "google_ads", "--accept", "future_rows"],
    )
    assert hard.exit_code == 2
    written = runner.invoke(
        app,
        [
            "ingest",
            "upload",
            str(META),
            "--platform",
            "google_ads",
            "--accept",
            "measure_lost",
            "--yes",
        ],
    )
    assert written.exit_code == 0, written.output
    assert ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone()[0] == 2
