from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Any, NewType

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    ValidationError,
    ValidationInfo,
)
from pydantic.json_schema import JsonValue
from pydantic_core import PydanticCustomError

from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.inputs import limits
from adperf.platforms import AUTO, PLATFORMS

WHOLE_NUMBER = re.compile(r"-?[0-9]+")
SECONDS = re.compile(r"[0-9]+(\.[0-9]+)?")
DAY = re.compile(limits.DAY_PATTERN)
ROUTE_ID = re.compile(limits.ROUTE_ID_PATTERN)
RECOMMENDATION_ID = re.compile(limits.RECOMMENDATION_ID_PATTERN)
UPLOAD_ID = re.compile(limits.UPLOAD_ID_PATTERN)
NOTE = re.compile(limits.NOTE_PATTERN)
CURRENCY = re.compile(limits.CURRENCY_PATTERN)
DIMENSION_NAME = re.compile(limits.DIMENSION_NAME_PATTERN)
DIMENSION_HEADER = re.compile(limits.DIMENSION_HEADER_PATTERN)
SHOWN = 40
BUILTIN_CODES = {"literal_error": Code.bad_choice}


def _shown(raw: object) -> str:
    text = raw if isinstance(raw, str) else repr(raw)
    return repr(text if len(text) <= SHOWN else text[:SHOWN] + "...")


def _bad(code: Code, detail: str) -> PydanticCustomError:
    return PydanticCustomError(code.value, "{detail}", {"detail": detail})


def _day(raw: object) -> date:
    if isinstance(raw, date) and not isinstance(raw, datetime):
        value: date | None = raw
    elif isinstance(raw, str) and DAY.fullmatch(raw):
        try:
            value = date.fromisoformat(raw)
        except ValueError:
            value = None
    else:
        value = None
    if value is None or value < limits.EARLIEST_DAY:
        raise _bad(
            Code.bad_day,
            f"must be a real day written like 2026-03-02, on or after "
            f"{limits.EARLIEST_DAY.isoformat()} (got {_shown(raw)}).",
        )
    return value


def _not_future(value: date, info: ValidationInfo) -> date:
    assert info.context is not None
    latest = info.context["today"] + limits.FUTURE_SLACK
    if value > latest:
        raise _bad(Code.future_day, f"must not be after {latest.isoformat()} (got {value}).")
    return value


def _whole(low: int, high: int) -> Callable[[object], int]:
    def check(raw: object) -> int:
        if isinstance(raw, int) and not isinstance(raw, bool):
            value = raw
        elif isinstance(raw, str) and WHOLE_NUMBER.fullmatch(raw):
            value = int(raw) if len(raw) <= limits.WHOLE_NUMBER_DIGITS else high + 1
        else:
            raise _bad(Code.bad_number, f"must be a whole number (got {_shown(raw)}).")
        if not low <= value <= high:
            raise _bad(Code.out_of_range, f"must be between {low} and {high} (got {_shown(raw)}).")
        return value

    return check


def _seconds(raw: object) -> float:
    if isinstance(raw, str) and SECONDS.fullmatch(raw):
        return min(float(raw), limits.LONGEST_WAIT)
    raise _bad(
        Code.bad_number,
        f"must be a number of seconds, 0 or more, written like 2.5 (got {_shown(raw)}).",
    )


def _text(code: Code, pattern: re.Pattern[str], maximum: int, rule: str) -> Callable[[object], str]:
    def check(raw: object) -> str:
        if not isinstance(raw, str) or len(raw) > maximum or not pattern.fullmatch(raw):
            raise _bad(code, f"{rule} (got {_shown(raw)}).")
        return raw

    return check


def _currency(raw: object) -> str:
    return _text(Code.bad_text, CURRENCY, 3, "must be three capital letters")(
        raw.upper() if isinstance(raw, str) and raw.isascii() else raw
    )


def _limits(**schema: JsonValue) -> Any:
    return Field(json_schema_extra=schema)


Day = NewType("Day", date)
AsOf = NewType("AsOf", date)
KnownAt = NewType("KnownAt", date)
Limit = NewType("Limit", int)
Offset = NewType("Offset", int)
Show = NewType("Show", int)
Cursor = NewType("Cursor", int)
Seconds = NewType("Seconds", float)
RouteId = NewType("RouteId", str)
RecommendationId = NewType("RecommendationId", str)
UploadId = NewType("UploadId", str)
Note = NewType("Note", str)
Currency = NewType("Currency", str)

DAY_SCHEMA = _limits(pattern=limits.DAY_PATTERN, formatMinimum=limits.EARLIEST_DAY.isoformat())

DayIn = Annotated[Day, BeforeValidator(_day), DAY_SCHEMA]
AsOfIn = Annotated[AsOf, BeforeValidator(_day), AfterValidator(_not_future), DAY_SCHEMA]
KnownAtIn = Annotated[KnownAt, BeforeValidator(_day), AfterValidator(_not_future), DAY_SCHEMA]
LimitIn = Annotated[
    Limit,
    BeforeValidator(_whole(limits.LIMIT_MIN, limits.LIMIT_MAX)),
    _limits(minimum=limits.LIMIT_MIN, maximum=limits.LIMIT_MAX),
]
OffsetIn = Annotated[
    Offset,
    BeforeValidator(_whole(0, limits.OFFSET_MAX)),
    _limits(minimum=0, maximum=limits.OFFSET_MAX),
]
ShowIn = Annotated[
    Show,
    BeforeValidator(_whole(0, limits.SHOW_MAX)),
    _limits(minimum=0, maximum=limits.SHOW_MAX),
]
CursorIn = Annotated[
    Cursor,
    BeforeValidator(_whole(0, limits.CURSOR_MAX)),
    _limits(minimum=0, maximum=limits.CURSOR_MAX),
]
SecondsIn = Annotated[Seconds, BeforeValidator(_seconds), _limits(minimum=0)]
RouteIdIn = Annotated[
    RouteId,
    BeforeValidator(
        _text(
            Code.bad_id,
            ROUTE_ID,
            limits.ROUTE_ID_LIMIT,
            "must be 1 to 128 letters, digits or - _ . : ~, and not only dots",
        )
    ),
    _limits(minLength=1, maxLength=limits.ROUTE_ID_LIMIT, pattern=limits.ROUTE_ID_PATTERN),
]
RecommendationIdIn = Annotated[
    RecommendationId,
    BeforeValidator(
        _text(
            Code.bad_id,
            RECOMMENDATION_ID,
            limits.RECOMMENDATION_ID_LIMIT,
            "must be 1 to 64 letters, digits or dashes",
        )
    ),
    _limits(
        minLength=1,
        maxLength=limits.RECOMMENDATION_ID_LIMIT,
        pattern=limits.RECOMMENDATION_ID_PATTERN,
    ),
]
UploadIdIn = Annotated[
    UploadId,
    BeforeValidator(
        _text(
            Code.bad_id,
            UPLOAD_ID,
            limits.UPLOAD_ID_LENGTH,
            "must be 16 lowercase hexadecimal characters",
        )
    ),
    _limits(
        minLength=limits.UPLOAD_ID_LENGTH,
        maxLength=limits.UPLOAD_ID_LENGTH,
        pattern=limits.UPLOAD_ID_PATTERN,
    ),
]
NoteIn = Annotated[
    Note,
    BeforeValidator(
        _text(
            Code.bad_text,
            NOTE,
            limits.NOTE_LIMIT,
            "must be at most 500 characters with no control character except a line feed",
        )
    ),
    _limits(maxLength=limits.NOTE_LIMIT, pattern=limits.NOTE_PATTERN),
]
CurrencyIn = Annotated[
    Currency,
    BeforeValidator(_currency),
    _limits(minLength=3, maxLength=3, pattern=limits.CURRENCY_PATTERN),
]


def _platform(raw: object) -> str:
    if raw == "":
        return AUTO
    if raw in (AUTO, *PLATFORMS):
        return str(raw)
    raise _bad(
        Code.bad_choice, f"must be auto or one of {', '.join(PLATFORMS)} (got {_shown(raw)})."
    )


_dimension_name = _text(
    Code.bad_text,
    DIMENSION_NAME,
    limits.DIMENSION_NAME_LIMIT,
    "must name a breakdown with 1 to 40 letters, digits or underscores",
)
_dimension_header = _text(
    Code.bad_text,
    DIMENSION_HEADER,
    limits.DIMENSION_HEADER_LIMIT,
    "must name a column header of 1 to 200 characters, not all blank, with no control character",
)


WRITTEN_PADDING = " \t"


def _dimension_pairs(raw: object) -> list[tuple[object, object]]:
    if isinstance(raw, dict):
        return list(raw.items())
    if isinstance(raw, list):
        return [
            (key.strip(WRITTEN_PADDING), value.strip(WRITTEN_PADDING))
            for key, _, value in (str(item).partition("=") for item in raw)
        ]
    raise _bad(Code.bad_text, f"must be written name=Header (got {_shown(raw)}).")


def _dimensions(raw: object) -> dict[str, str]:
    parsed: dict[str, str] = {}
    written = isinstance(raw, list)
    for key, value in _dimension_pairs(raw):
        if (
            not isinstance(key, str)
            or not isinstance(value, str)
            or not key
            or not value
            or (written and "=" in value)
        ):
            raise _bad(
                Code.bad_text,
                f"must be written name=Header, with a name and a header (got {_shown(raw)}).",
            )
        name = _dimension_name(key)
        if name in parsed:
            raise _bad(
                Code.bad_text,
                f"names {name!r} more than once; give each name once (got {_shown(raw)}).",
            )
        parsed[name] = _dimension_header(value)
    return parsed


def blank_is_absent(raw: object) -> object:
    return None if isinstance(raw, str) and not raw.strip() else raw


def absent_not_null(raw: object) -> object:
    if raw is None:
        raise _bad(Code.bad_body, "must be left out rather than sent as null.")
    return raw


def _upload_name(raw: object) -> object:
    return limits.DEFAULT_UPLOAD_NAME if raw == "" else raw


UploadNameIn = Annotated[str, BeforeValidator(_upload_name)]
PlatformIn = Annotated[str, BeforeValidator(_platform), _limits(enum=[AUTO, *PLATFORMS])]
DimensionsIn = Annotated[dict[str, str], BeforeValidator(_dimensions)]
DimensionNameIn = Annotated[
    str,
    BeforeValidator(_dimension_name),
    _limits(
        minLength=1,
        maxLength=limits.DIMENSION_NAME_LIMIT,
        pattern=limits.DIMENSION_NAME_PATTERN,
    ),
]
DimensionHeaderIn = Annotated[
    str,
    BeforeValidator(_dimension_header),
    _limits(
        minLength=1,
        maxLength=limits.DIMENSION_HEADER_LIMIT,
        pattern=limits.DIMENSION_HEADER_PATTERN,
    ),
]
LocalFileIn = Annotated[str, _limits(contentMediaType="text/csv", maxBytes=limits.MAX_UPLOAD)]


def refusal(exc: ValidationError) -> Refusal:
    first = exc.errors()[0]
    field = ".".join(str(part) for part in first["loc"])
    try:
        code = Code(first["type"])
    except ValueError:
        code = BUILTIN_CODES.get(first["type"], Code.bad_body)
    detail = f"{field} {first['msg']}" if field else first["msg"]
    return Refusal(code, detail, field=field)


def parse_query[M: BaseModel](model: type[M], values: dict[str, Any], *, today: date) -> M:
    try:
        return model.model_validate(values, context={"today": today})
    except ValidationError as exc:
        raise refusal(exc) from None


def parse_body[M: BaseModel](model: type[M], raw: bytes, *, today: date) -> M:
    try:
        return model.model_validate_json(raw, context={"today": today})
    except ValidationError as exc:
        raise refusal(exc) from None


def check_window(as_of: date | None, since: date | None, latest: Callable[[], date]) -> None:
    if since is None:
        return
    answered = as_of or latest()
    if since > answered:
        raise Refusal(
            Code.since_after_answer,
            f"since {since} is after the day answered, {answered}.",
            field="since",
        )
