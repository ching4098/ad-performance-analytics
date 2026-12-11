from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pytest

from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.inputs import limits
from adperf.inputs.params import (
    ChangesParams,
    DecisionRequest,
    EventsParams,
    HomeParams,
    PreviewQuery,
    PreviewRequest,
    RouteIdParams,
    RunParams,
)
from adperf.inputs.types import check_window, parse_body, parse_query

TODAY = date(2026, 12, 9)


def refused(model, values, code: Code, field: str) -> Refusal:
    with pytest.raises(Refusal) as caught:
        parse_query(model, values, today=TODAY)
    assert caught.value.code is code
    assert caught.value.field == field
    return caught.value


@pytest.mark.parametrize(
    "raw", ["20260302", "2026-W10-1", "2026-02-31", "2026-3-2", " 2026-03-02", "1999-12-31", ""]
)
def test_a_day_must_be_written_year_month_day_and_be_real(raw):
    refused(ChangesParams, {"as_of": raw}, Code.bad_day, "as_of")
    refused(ChangesParams, {"since": raw}, Code.bad_day, "since")


def test_a_day_up_to_tomorrow_is_accepted_and_a_later_one_is_not():
    assert parse_query(ChangesParams, {"as_of": "2026-12-10"}, today=TODAY).as_of == date(
        2026, 12, 10
    )
    refused(ChangesParams, {"as_of": "2026-12-11"}, Code.future_day, "as_of")


def test_since_may_be_after_today_here_because_only_the_window_rule_judges_it():
    assert parse_query(ChangesParams, {"since": "2027-01-01"}, today=TODAY).since == date(
        2027, 1, 1
    )


def test_a_blank_query_value_is_not_an_absent_one():
    refused(RunParams, {"as_of": ""}, Code.bad_day, "as_of")


@pytest.mark.parametrize("raw", ["+1", " 1", "1_0", "٣", "1.5", "1e1", "abc", ""])
def test_a_number_is_plain_ascii_digits(raw):
    refused(RunParams, {"show": raw}, Code.bad_number, "show")


@pytest.mark.parametrize(
    ("model", "field", "raw"),
    [
        (RunParams, "show", "-1"),
        (RunParams, "show", "1001"),
        (HomeParams, "limit", "0"),
        (HomeParams, "limit", "1001"),
        (HomeParams, "offset", "-1"),
        (HomeParams, "offset", "10000001"),
        (EventsParams, "after", str(2**53 + 1)),
        (EventsParams, "after", "9" * 400),
        (RunParams, "show", "9" * 4400),
        (HomeParams, "offset", "-" + "9" * 4400),
    ],
)
def test_a_number_outside_its_range_is_out_of_range(model, field, raw):
    refused(model, {field: raw}, Code.out_of_range, field)


def test_the_edges_of_each_range_are_accepted():
    assert parse_query(RunParams, {"show": "0"}, today=TODAY).show == 0
    assert parse_query(RunParams, {"show": "1000"}, today=TODAY).show == 1000
    assert parse_query(HomeParams, {"limit": "1", "offset": "10000000"}, today=TODAY).offset == (
        10_000_000
    )
    assert parse_query(EventsParams, {"after": str(2**53)}, today=TODAY).after == 2**53


def test_defaults_apply_when_a_value_is_absent():
    params = parse_query(HomeParams, {}, today=TODAY)
    assert (params.as_of, params.limit, params.offset) == (None, 50, 0)


@pytest.mark.parametrize("raw", ["nan", "inf", "-1", "1e400", "abc", "", " 1", "+1"])
def test_seconds_are_a_plain_non_negative_number(raw):
    refused(EventsParams, {"wait": raw}, Code.bad_number, "wait")


def test_seconds_above_the_longest_wait_are_capped_not_refused():
    assert parse_query(EventsParams, {"wait": "500"}, today=TODAY).wait == limits.LONGEST_WAIT
    assert parse_query(EventsParams, {"wait": "2.5"}, today=TODAY).wait == 2.5


@pytest.mark.parametrize("raw", ["", ".", "..", "a b", "a/b", "é", "a" * 129])
def test_a_route_id_is_refused_when_it_cannot_sit_in_a_path(raw):
    refused(RouteIdParams, {"id": raw}, Code.bad_id, "id")


def test_a_route_id_keeps_the_characters_a_platform_uses():
    assert parse_query(RouteIdParams, {"id": "a-b_c.d:e~f9"}, today=TODAY).id == "a-b_c.d:e~f9"
    assert parse_query(RouteIdParams, {"id": "a" * 128}, today=TODAY).id == "a" * 128


def body(**fields) -> bytes:
    return json.dumps({"id": "abc-1", "verdict": "approved", **fields}).encode()


def refused_body(raw: bytes, code: Code, field: str) -> None:
    with pytest.raises(Refusal) as caught:
        parse_body(DecisionRequest, raw, today=TODAY)
    assert (caught.value.code, caught.value.field) == (code, field)


def test_a_note_of_500_characters_with_a_line_feed_is_accepted():
    assert parse_body(DecisionRequest, body(note="é" * 499 + "\n"), today=TODAY).note


@pytest.mark.parametrize("note", ["x" * 501, "tab\there", "nul\u0000here", "del\u007fhere"])
def test_a_note_that_is_too_long_or_holds_a_control_character_is_refused(note):
    refused_body(body(note=note), Code.bad_text, "note")


def test_a_blank_note_is_absent():
    assert parse_body(DecisionRequest, body(note="  \n "), today=TODAY).note is None


def test_a_decision_refuses_a_bad_id_verdict_day_and_shape():
    refused_body(body(id="a b"), Code.bad_id, "id")
    refused_body(body(verdict="maybe"), Code.bad_choice, "verdict")
    refused_body(body(as_of="2099-01-01"), Code.future_day, "as_of")
    refused_body(body(extra=1), Code.bad_body, "extra")
    refused_body(b"nope", Code.bad_body, "")
    refused_body(b'{"verdict": "approved"}', Code.bad_body, "id")


@pytest.mark.parametrize("field", ["note", "as_of"])
def test_a_decision_field_sent_as_null_is_refused_because_the_schema_has_no_null(field):
    refused_body(body(**{field: None}), Code.bad_body, field)


def test_a_window_whose_start_is_after_the_day_answered_is_refused_before_any_work():
    with pytest.raises(Refusal) as caught:
        check_window(date(2026, 3, 2), date(2026, 3, 3), lambda: date(2026, 4, 1))
    assert caught.value.code is Code.since_after_answer
    assert caught.value.field == "since"
    assert "2026-03-02" in str(caught.value)


def test_a_window_without_an_as_of_is_judged_against_the_latest_upload_day():
    check_window(None, date(2026, 4, 1), lambda: date(2026, 4, 1))
    with pytest.raises(Refusal):
        check_window(None, date(2026, 4, 2), lambda: date(2026, 4, 1))


def test_the_latest_upload_day_is_not_read_when_the_window_needs_none():
    def never() -> date:
        raise AssertionError("read the ledger")

    check_window(date(2026, 3, 2), date(2026, 3, 1), never)
    check_window(None, None, never)


def test_a_blank_optional_upload_field_means_the_default():
    query = parse_query(
        PreviewQuery,
        {"platform": "", "currency": "", "name": "", "known_at": "2026-03-02"},
        today=TODAY,
    )
    assert (query.platform, query.currency, query.name) == ("auto", None, "upload.csv")
    assert (
        parse_body(PreviewRequest, b'{"path": "x", "currency": " "}', today=TODAY).currency is None
    )


def test_a_currency_is_three_capitals_after_upper_casing():
    assert parse_query(PreviewQuery, {"currency": "usd"}, today=TODAY).currency == "USD"
    for raw in ("US", "USDD", "U5D", "€€€"):
        refused(PreviewQuery, {"currency": raw}, Code.bad_text, "currency")


@pytest.mark.parametrize("raw", ["u\u017fd", "\u0131dr", "US\u0110"])
def test_a_currency_with_a_letter_outside_ascii_is_refused_not_folded_into_a_code(raw):
    refused(PreviewQuery, {"currency": raw}, Code.bad_text, "currency")
    with pytest.raises(Refusal):
        parse_body(PreviewRequest, json.dumps({"path": "x", "currency": raw}).encode(), today=TODAY)


def test_a_platform_is_auto_or_a_known_key():
    assert parse_query(PreviewQuery, {"platform": "meta"}, today=TODAY).platform == "meta"
    refused(PreviewQuery, {"platform": "myspace"}, Code.bad_choice, "platform")


def test_a_dimension_is_name_equals_header():
    got = parse_query(PreviewQuery, {"dimension": ["device=Device", " age = Age "]}, today=TODAY)
    assert got.dimensions == {"device": "Device", "age": "Age"}
    for raw in (["bad"], ["=x"], ["device="], ["device=a=b"]):
        refused(PreviewQuery, {"dimension": raw}, Code.bad_text, "dimension")


def test_a_dimension_named_twice_is_refused_not_overwritten():
    refusal = refused(
        PreviewQuery,
        {"dimension": ["device=Device", " device=Platform"]},
        Code.bad_text,
        "dimension",
    )
    assert "'device'" in str(refusal)
    with pytest.raises(Refusal) as caught:
        parse_body(
            PreviewRequest,
            b'{"path": "x", "dimensions": {"device": "Device", " device": "Platform"}}',
            today=TODAY,
        )
    assert caught.value.field == "dimensions"


@pytest.mark.parametrize("field", ["known_at", "currency"])
def test_a_preview_field_sent_as_null_is_refused_because_the_schema_has_no_null(field):
    with pytest.raises(Refusal) as caught:
        parse_body(PreviewRequest, json.dumps({"path": "x", field: None}).encode(), today=TODAY)
    assert (caught.value.code, caught.value.field) == (Code.bad_body, field)


def test_a_dimension_name_and_header_hold_the_schema_limits():
    longest = "n" * limits.DIMENSION_NAME_LIMIT
    widest = "H" * limits.DIMENSION_HEADER_LIMIT
    got = parse_query(PreviewQuery, {"dimension": [f"{longest}={widest}"]}, today=TODAY)
    assert got.dimensions == {longest: widest}
    for raw in (
        f"{longest}n=Device",
        "device name=Device",
        "devicé=Device",
        f"device={widest}H",
        "device=Dev\x07ice",
        "device=\x1cDevice",
        "device=Device\x1f",
        "device=Device\x85",
        "device\x1f=Device",
        "device=　",
    ):
        refused(PreviewQuery, {"dimension": [raw]}, Code.bad_text, "dimension")


SCHEMA = Path(__file__).resolve().parents[1] / "docs" / "contract" / "v1.schema.json"
CORPUS = Path(__file__).resolve().parent / "fixtures" / "text_corpus.json"


def committed_defs() -> dict[str, dict[str, object]]:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))["$defs"]


def corpus() -> list[str]:
    found = json.loads(CORPUS.read_text(encoding="utf-8"))
    repeated = found["repeated"]
    return [
        *found["texts"],
        *(unit * count for unit in repeated["chars"] for count in repeated["counts"]),
    ]


def schema_accepts(definition: dict[str, object], text: str) -> bool:
    low = definition.get("minLength", 0)
    high = definition.get("maxLength", len(text))
    assert isinstance(low, int) and isinstance(high, int)
    pattern = definition["pattern"]
    assert isinstance(pattern, str)
    return low <= len(text) <= high and re.fullmatch(pattern, text) is not None


def test_the_committed_schema_holds_the_limits_the_inputs_export():
    defs = committed_defs()
    assert defs["Day"]["pattern"] == limits.DAY_PATTERN
    assert defs["Day"]["formatMinimum"] == limits.EARLIEST_DAY.isoformat() == "2000-01-01"
    assert (defs["Limit"]["minimum"], defs["Limit"]["maximum"]) == (
        limits.LIMIT_MIN,
        limits.LIMIT_MAX,
    )
    assert (defs["Offset"]["minimum"], defs["Offset"]["maximum"]) == (0, limits.OFFSET_MAX)
    assert defs["RouteId"]["maxLength"] == limits.ROUTE_ID_LIMIT
    assert defs["RouteId"]["pattern"] == limits.ROUTE_ID_PATTERN
    assert defs["RecommendationId"]["maxLength"] == limits.RECOMMENDATION_ID_LIMIT
    assert defs["UploadId"]["pattern"] == limits.UPLOAD_ID_PATTERN
    assert defs["Note"]["maxLength"] == limits.NOTE_LIMIT
    assert defs["Note"]["pattern"] == limits.NOTE_PATTERN
    assert defs["Currency"]["pattern"] == limits.CURRENCY_PATTERN
    assert defs["DimensionName"]["maxLength"] == limits.DIMENSION_NAME_LIMIT
    assert defs["DimensionName"]["pattern"] == limits.DIMENSION_NAME_PATTERN
    assert defs["DimensionHeader"]["maxLength"] == limits.DIMENSION_HEADER_LIMIT
    assert defs["DimensionHeader"]["pattern"] == limits.DIMENSION_HEADER_PATTERN
    assert defs["LocalFile"]["maxBytes"] == limits.MAX_UPLOAD


def preview_takes(dimensions: dict[str, str]) -> bool:
    raw = json.dumps({"path": "x", "dimensions": dimensions}).encode()
    try:
        parse_body(PreviewRequest, raw, today=TODAY)
    except Refusal as caught:
        assert (caught.code, caught.field) == (Code.bad_text, "dimensions")
        return False
    return True


@pytest.mark.parametrize("text", corpus())
def test_a_preview_takes_the_breakdown_names_and_headers_the_committed_schema_takes(text):
    defs = committed_defs()
    assert preview_takes({text: "Device"}) == schema_accepts(defs["DimensionName"], text)
    assert preview_takes({"device": text}) == schema_accepts(defs["DimensionHeader"], text)
