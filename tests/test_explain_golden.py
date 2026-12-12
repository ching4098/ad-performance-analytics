from __future__ import annotations

import os
from datetime import date, timedelta

from adperf import engine
from tests.conftest import FIXTURES, explain_text
from tests.synthetic import CellScale, day, ingest_day, ingest_seasonal_history
from tests.test_segment_ranking import LAST, _upload


def _kind(e: engine.Estimate) -> tuple:
    f = e.finding
    return (
        e.analysis.name,
        f.metric.name,
        e.is_prediction,
        bool(f.subject.segment.values),
        tuple(sorted(x.value for x in f.flags)),
        next((str(x.values["call"]) for x in f.evidence.steps if x.code == "change.call"), ""),
        bool(e.calibration.n_scored),
    )


def _one_of_each_kind(estimates) -> dict[tuple, engine.Estimate]:
    seen: dict[tuple, engine.Estimate] = {}
    for e in estimates:
        seen.setdefault(_kind(e), e)
    return seen


def _scenarios(con_factory):
    ledger = con_factory()
    for d in range(40):
        ingest_day(ledger, d, late=0.0)
        final = engine.run(ledger, as_of=day(d))
    yield "final-numbers", ledger, final.estimates

    ledger = con_factory()
    for d in range(28):
        ingest_day(ledger, d, step=CellScale("c1", "mobile", 21, 0.6))
        if d >= 14:
            report = engine.run(ledger, as_of=day(d))
    changes = engine.changes(ledger, as_of=day(27))
    yield "late-conversions", ledger, [*report.estimates, *(c.estimate for c in changes.campaigns)]

    ledger = con_factory()
    for d in range(7):
        ingest_day(ledger, d)
    young = engine.changes(ledger, as_of=day(6), since=day(4))
    yield "too-early", ledger, [c.estimate for c in young.campaigns]

    ledger = con_factory()
    _upload(ledger)
    cost = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    yield "thin-cost", ledger, cost.estimates

    dec_1 = date(2025, 12, 1)
    ledger = con_factory()
    ingest_seasonal_history(
        ledger,
        first=date(2024, 9, 1),
        as_of=dec_1,
        dip_from=dec_1 - timedelta(days=364) + timedelta(days=1),
    )
    season = engine.run(ledger, as_of=dec_1, analyses=(engine.ChangeDetection(),))
    yield "season-precedent", ledger, season.estimates

    ledger = con_factory()
    ingest_seasonal_history(ledger, first=date(2025, 9, 1), as_of=dec_1, dip_from=None)
    bare = engine.run(ledger, as_of=dec_1, analyses=(engine.ChangeDetection(),))
    yield "season-without-precedent", ledger, bare.estimates


def test_every_kind_of_explanation_reads_as_it_always_has(settings, tmp_path, monkeypatch):
    from adperf.config import get_settings
    from adperf.ledger import Mode, open_ledger

    opened = []

    def fresh():
        monkeypatch.setenv("ADPERF_DATA_DIR", str(tmp_path / f"data{len(opened)}"))
        get_settings.cache_clear()
        ledger = open_ledger(get_settings(), Mode.read).con
        opened.append(ledger)
        return ledger

    blocks = []
    for name, ledger, estimates in _scenarios(fresh):
        for kind, e in sorted(_one_of_each_kind(estimates).items(), key=lambda kv: str(kv[0])):
            blocks.append(f"=== {name} {kind}\n{explain_text(ledger, e.estimate_id)}\n")
    for ledger in opened:
        ledger.close()
    text = "\n".join(blocks)
    if os.environ.get("ADPERF_REGOLD"):
        (FIXTURES / "golden_explain.txt").write_text(text, encoding="utf-8", newline="\n")
    assert text == (FIXTURES / "golden_explain.txt").read_text(encoding="utf-8")
