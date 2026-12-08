from __future__ import annotations

import json
from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from adperf.contract import schema
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnalysisRef,
    AvailableGroup,
    Envelope,
    Estimated,
    ForecastClaim,
    NextStep,
    Range,
    RankedClaim,
    Reason,
    Reminder,
    RunPayload,
    Say,
    SegmentRef,
    Subject,
    UnavailableGroup,
)

SUBJECT = Subject(
    platform="criteo", account_key="", level="campaign", key="10341182", name="10341182"
)
TOTAL = SegmentRef(breakdown="", values=[])
RANGE = Range(point=4302.38, lo=3910.06, hi=4734.05, level=0.8)
RANKING = AnalysisRef(name="segment_ranking", version=4, params="metric=ctr,window=28")
DELAY = AnalysisRef(name="delay_forecast", version=2, params="horizon=30")


def _estimated(value: Range = RANGE) -> Estimated:
    return Estimated(
        state="estimated",
        estimate_id="81d116939795175c",
        value=value,
        so_far=2801.0,
        resolves_on=date(2026, 2, 7),
        flags=["immature", "uncalibrated"],
        say=Say(code="headline.total.conversions", text="about 4,302 conversions by day 7"),
    )


def _envelope() -> Envelope[RunPayload]:
    total = ForecastClaim(
        kind="forecast", subject=SUBJECT, metric="conversions", segment=TOTAL, number=_estimated()
    )
    ranked = RankedClaim(
        kind="ranked",
        subject=SUBJECT,
        metric="ctr",
        segment=SegmentRef(breakdown="x_cat6", values=["other"]),
        estimate_id="094f7540f026daeb",
        rank=1,
        value=Range(point=0.478, lo=0.44, hi=0.51, level=0.8),
        flags=[],
        say=Say(code="rank.first", text="x_cat6 other ranks first"),
    )
    return Envelope[RunPayload](
        contract=CONTRACT_VERSION,
        command="run",
        as_of=date(2026, 1, 31),
        data=RunPayload(
            quality=[],
            totals=[total],
            groups=[
                AvailableGroup(
                    kind="available",
                    what="answers",
                    analysis=RANKING,
                    title="Best segment",
                    count=1,
                    claims=[ranked],
                ),
                UnavailableGroup(
                    kind="unavailable",
                    analysis=DELAY,
                    title="Conversions by day 30",
                    reasons=[
                        Reason(
                            code="needs_restated_history",
                            say=Say(
                                code="unmet.needs_restated_history", text="Needs the dates again."
                            ),
                            next_steps=[
                                NextStep(
                                    label="Upload the same dates again after 2026-03-02",
                                    command="adperf upload FILE --known-at 2026-03-02",
                                )
                            ],
                            reminders=[
                                Reminder(
                                    on=date(2026, 3, 2),
                                    say=Say(
                                        code="remind.needs_restated_history",
                                        text="Upload those dates again.",
                                    ),
                                )
                            ],
                        )
                    ],
                ),
            ],
            recommendations=[],
            newly_logged=1,
        ),
    )


def _null_paths(node: Any, path: str = "") -> list[str]:
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            where = f"{path}/{key}"
            if key == "type" and (value == "null" or (isinstance(value, list) and "null" in value)):
                found.append(where)
            if key == "const" and value is None:
                found.append(where)
            found += _null_paths(value, where)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            found += _null_paths(value, f"{path}[{i}]")
    return found


def test_committed_schema_matches_the_types():
    assert schema.SCHEMA_PATH.read_text(encoding="utf-8") == schema.render()


def test_schema_has_no_null_anywhere():
    assert _null_paths(schema.generate()) == []


def test_a_nan_range_is_rejected():
    with pytest.raises(ValidationError):
        _estimated(Range(point=float("nan"), lo=1.0, hi=2.0, level=0.8))


def test_a_missing_or_stray_key_is_rejected():
    wire = _envelope().model_dump_json()
    with pytest.raises(ValidationError):
        Envelope[RunPayload].model_validate_json(wire[:-1] + ',"extra":1}')
    data = json.loads(wire)
    data["data"]["newly_logged"] = None
    with pytest.raises(ValidationError):
        Envelope[RunPayload].model_validate_json(json.dumps(data))
    del data["data"]["newly_logged"]
    with pytest.raises(ValidationError):
        Envelope[RunPayload].model_validate_json(json.dumps(data))


def test_an_envelope_survives_a_round_trip_through_json():
    envelope = _envelope()
    assert Envelope[RunPayload].model_validate_json(envelope.model_dump_json()) == envelope


def test_a_writer_still_rejects_a_field_the_contract_does_not_define():
    from adperf.contract.types import Job

    raw = '{"id":"j1","kind":"decide","state":"queued","say":{"code":"a","text":"b"},"later":1}'

    with pytest.raises(ValidationError):
        Job.model_validate_json(raw)
