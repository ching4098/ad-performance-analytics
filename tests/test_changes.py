"""Change detection on a synthetic fixture. These check behaviour only; no analytical number
in docs/findings/2026-11-change-detection.md comes from them."""

from __future__ import annotations

import os
import re

from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.warehouse import connect
from tests.conftest import FIXTURES
from tests.synthetic import day, ingest_day

#: c1's mobile conversions fall to 60% from day 21: c1's total drops by about a quarter.
STEP = ("c1", "mobile", 21, 0.6)


def _ingest(con, days, step=STEP) -> None:
    for d in days:
        ingest_day(con, d, step=step)


def _by_campaign(report: engine.ChangeReport) -> dict[str, engine.Change]:
    return {c.estimate.finding.subject.entity.key: c for c in report.campaigns}


def test_a_shift_is_called_real_and_traced_to_its_segment_and_steady_ones_are_not(con):
    _ingest(con, range(28))
    report = engine.changes(con, as_of=day(27))
    calls = {k: c.call for k, c in _by_campaign(report).items()}
    assert calls == {"c1": "shift", "c2": "steady", "c3": "steady", "c4": "steady"}
    c1 = _by_campaign(report)["c1"]
    assert c1.estimate.value.point < 0.85 * next(
        float(s.values["prev"])
        for s in c1.estimate.finding.evidence.steps
        if s.code == "change.total"
    )
    assert "A real shift" in c1.headline
    assert any("came mostly from device mobile" in p for p in c1.path)
    assert report.drivers and report.drivers[0][0] == "C1"
    assert report.campaigns[0] is c1  # real shifts first


def test_a_young_week_is_read_once_late_conversions_arrive_not_as_a_drop(con):
    """As of the window's last day a third of its conversions are still to come. The
    seen-so-far count would read as a drop for every campaign."""
    _ingest(con, range(21), step=None)
    report = engine.changes(con, as_of=day(20))
    for change in report.campaigns:
        steps = {s.code: s.values for s in change.estimate.finding.evidence.steps}
        total = steps["change.total"]
        assert float(total["seen"]) < 0.85 * float(total["prev"])
        assert change.call == "steady", change.headline
    assert report.still_to_arrive > 0
    assert "still to arrive" in report.summary[1]


def test_without_a_learned_delay_a_young_window_is_too_early(con):
    _ingest(con, range(7), step=None)
    report = engine.changes(con, as_of=day(6), since=day(4))
    assert report.campaigns
    assert {c.call for c in report.campaigns} == {"too_early"}
    assert "Too early to tell" in report.campaigns[0].headline


def test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(con):
    _ingest(con, range(35))
    for d in range(14, 21):
        engine.changes(con, as_of=day(d))
    again = engine.changes(con, as_of=day(20))
    assert engine.run(con, as_of=day(20), analyses=(engine.ChangeDetection(),)).newly_logged == 0
    rows = [r for r in engine.track_record(con, as_of=day(34)) if r.analysis.name == "change"]
    assert rows and {r.stratum for r in rows} <= {"shift", "steady", "too_early"}
    assert all("before" in r.median_ape_baselines for r in rows)
    text = engine.explain(con, again.campaigns[0].estimate.estimate_id).text
    assert "Conversions by day 7 after delivery" in text and "normal variation" in text


def test_changes_cli_golden(settings):
    """Golden text. Regenerate with ADPERF_REGOLD=1 after a deliberate wording change."""
    con = connect(settings=settings)
    _ingest(con, range(28))
    con.close()
    runner = CliRunner()
    week = runner.invoke(app, ["changes"])
    since = runner.invoke(app, ["changes", "--since", day(24).isoformat(), "--show", "1"])
    assert week.exit_code == 0 and since.exit_code == 0, week.output + since.output
    text = re.sub(r"^  [0-9a-f]{8}  ", "  <id>  ", week.output + "\n" + since.output, flags=re.M)
    golden = FIXTURES / "golden_changes.txt"
    if os.environ.get("ADPERF_REGOLD"):
        golden.write_text(text, encoding="utf-8")
    assert text == golden.read_text(encoding="utf-8")
