from __future__ import annotations

from adperf import engine
from tests.synthetic import day, day_exports


def _ingest_with_uneven_spend(ledger, d: int) -> None:
    for s in day_exports(d):
        frame = s.frame.copy()
        step = (frame["date"].map(lambda t: t.toordinal()) * 7 + frame["clicks"] // 100) % 11
        frame["spend"] = frame["spend"] * (1 + 0.0137 * step) + 0.1 * step
        engine.ingest_rows(
            ledger,
            frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
        )


def _remembered_actuals(ledger) -> list[tuple]:
    return ledger.execute(
        "SELECT estimate_id, actual FROM engine.score_memo ORDER BY ALL"
    ).fetchall()


def _reorder_delivery_rows(ledger) -> None:
    ledger.execute(
        "CREATE TEMP TABLE shuffled AS SELECT * FROM raw.upload_delivery ORDER BY random()"
    )
    ledger.execute("DELETE FROM raw.upload_delivery")
    ledger.execute("INSERT INTO raw.upload_delivery SELECT * FROM shuffled")
    ledger.execute("DROP TABLE shuffled")


def test_a_remembered_score_does_not_depend_on_the_order_rows_are_stored_in(ledger):
    for d in range(26):
        _ingest_with_uneven_spend(ledger, d)
        engine.run(ledger, as_of=day(d))
    engine.track_record(ledger, as_of=day(25))
    first = _remembered_actuals(ledger)
    assert len(first) > 100

    _reorder_delivery_rows(ledger)
    ledger.execute("DELETE FROM engine.score_memo")
    engine.track_record(ledger, as_of=day(25))

    assert _remembered_actuals(ledger) == first
