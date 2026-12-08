from __future__ import annotations

from adperf import engine
from tests.synthetic import day, day_exports


def _ingest_without_segment_conversions(ledger, days: int) -> None:
    for d in range(days):
        for s in day_exports(d):
            frame = s.frame if not s.breakdown.dims else s.frame.drop(columns=["conversions"])
            engine.ingest_rows(
                ledger,
                frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


def test_a_segment_cut_without_conversions_is_missing_the_column_not_short_of_events(ledger):
    _ingest_without_segment_conversions(ledger, 20)
    caps = engine.capabilities_view(ledger, as_of=day(19)).data.capabilities
    rate = next(c for c in caps if "conversion rate" in c.title and c.scope.breakdown == "device")
    texts = [r.say.text for r in rate.availability.reasons]
    assert "The export broken down by device has no conversions column." in texts
    assert not any("conversions so far" in t for t in texts)
