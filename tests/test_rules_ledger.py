from __future__ import annotations

import pytest

from adperf import engine
from tests.synthetic import day, ingest_day


def test_a_verdict_outside_approved_or_rejected_is_refused(con):
    ingest_day(con, 0)
    con.execute("DROP TABLE engine.decisions")
    con.execute(
        "CREATE TABLE engine.decisions (recommendation_id VARCHAR PRIMARY KEY, verdict VARCHAR,"
        " action VARCHAR, basis VARCHAR[], note VARCHAR, decided_at TIMESTAMP)"
    )
    con.execute("INSERT INTO engine.decisions VALUES ('r1', 'maybe', 'a', [], NULL, NULL)")
    with pytest.raises(ValueError, match="'maybe' for r1"):
        engine.run(con, as_of=day(0))
