from __future__ import annotations

import pytest

from adperf import engine
from adperf.contract.types import ReasonCode

SAMPLE: dict[engine.Reason, dict[str, float | int | str]] = {
    engine.Reason.NO_CUT: {"breakdown": "device"},
    engine.Reason.MISSING_COLUMN: {"columns": "clicks, impressions"},
    engine.Reason.NEEDS_SEGMENT: {},
    engine.Reason.TOO_FEW_SEGMENTS: {"have": 1, "need": 2},
    engine.Reason.TOO_FEW_EVENTS: {"column": "clicks", "have": 40.0, "need": 100.0},
    engine.Reason.TOO_FEW_DAYS: {"have": 9, "need": 14},
    engine.Reason.SINGLE_UPLOAD: {"horizon": 7, "min_conversions": 200.0, "after": "2026-02-07"},
    engine.Reason.NEEDS_RESTATED_HISTORY: {
        "horizon": 30,
        "min_conversions": 200.0,
        "after": "2026-03-02",
    },
    engine.Reason.METRIC_SUBSTITUTED: {"chosen": "cvr"},
    engine.Reason.NO_UPLOADS: {},
    engine.Reason.ALL_RETRACTED: {},
}


def test_every_reason_has_a_sample():
    assert set(SAMPLE) == set(engine.Reason)


@pytest.mark.parametrize("reason", list(engine.Reason))
def test_every_reason_has_a_sentence_under_its_own_code(reason):
    say, steps = engine.say.unmet(engine.Unmet(reason, SAMPLE[reason]))
    assert say.code == f"unmet.{reason.value}"
    assert say.text.endswith(".")
    for step in steps:
        assert step.command.startswith("adperf ingest upload FILE")


def test_the_reason_codes_on_the_wire_are_the_engines():
    from typing import get_args

    assert set(get_args(ReasonCode)) == {r.value for r in engine.Reason}


def test_waiting_for_a_later_upload_names_the_date_to_upload_on():
    _, steps = engine.say.unmet(
        engine.Unmet(
            engine.Reason.NEEDS_RESTATED_HISTORY, SAMPLE[engine.Reason.NEEDS_RESTATED_HISTORY]
        )
    )
    assert [s.command for s in steps] == ["adperf ingest upload FILE --known-at 2026-03-02"]
