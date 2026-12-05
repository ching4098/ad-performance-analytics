from __future__ import annotations

import pytest

from adperf import engine
from tests.synthetic import day, ingest_day


def test_a_verdict_outside_approved_or_rejected_is_refused(ledger):
    ingest_day(ledger, 0)
    ledger.execute("DROP TABLE engine.decisions")
    ledger.execute(
        "CREATE TABLE engine.decisions (recommendation_id VARCHAR PRIMARY KEY, verdict VARCHAR,"
        " action VARCHAR, basis VARCHAR[], note VARCHAR, decided_at TIMESTAMP)"
    )
    ledger.execute("INSERT INTO engine.decisions VALUES ('r1', 'maybe', 'a', [], NULL, NULL)")
    with pytest.raises(ValueError, match="'maybe' for r1"):
        engine.run(ledger, as_of=day(0))
