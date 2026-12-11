from __future__ import annotations

from typing import Annotated, Any, ClassVar, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from adperf.engine import IssueCode
from adperf.inputs import limits
from adperf.inputs.types import (
    AsOfIn,
    CurrencyIn,
    Cursor,
    CursorIn,
    DayIn,
    DimensionHeaderIn,
    DimensionNameIn,
    DimensionsIn,
    KnownAtIn,
    Limit,
    LimitIn,
    LocalFileIn,
    NoteIn,
    Offset,
    OffsetIn,
    PlatformIn,
    RecommendationIdIn,
    RouteIdIn,
    Seconds,
    SecondsIn,
    Show,
    ShowIn,
    UploadIdIn,
    UploadNameIn,
    absent_not_null,
    blank_is_absent,
)
from adperf.platforms import AUTO


class Params(BaseModel):
    model_config = ConfigDict(frozen=True)
    repeated: ClassVar[frozenset[str]] = frozenset()


class Body(Params):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NoParams(Params):
    pass


class AsOfParams(Params):
    as_of: AsOfIn | None = None


class RunParams(AsOfParams):
    show: ShowIn = Show(10)


class RecommendationsParams(AsOfParams):
    limit: LimitIn = Limit(5)


class ChangesParams(AsOfParams):
    since: DayIn | None = None


class HomeParams(AsOfParams):
    limit: LimitIn = Limit(50)
    offset: OffsetIn = Offset(0)


class RouteIdParams(Params):
    id: RouteIdIn


class CampaignParams(AsOfParams, RouteIdParams):
    pass


class EventsParams(Params):
    after: CursorIn = Cursor(0)
    wait: SecondsIn = Seconds(0.0)


class DecisionRequest(Body):
    id: RecommendationIdIn
    verdict: Literal["pending", "approved", "rejected"]
    note: Annotated[
        NoteIn | None, BeforeValidator(blank_is_absent), BeforeValidator(absent_not_null)
    ] = None
    as_of: Annotated[AsOfIn | None, BeforeValidator(absent_not_null)] = None


class CommitRequest(Body):
    upload_id: UploadIdIn
    accepted: list[IssueCode] = Field(default_factory=list)


class PreviewRequest(Body):
    path: str
    platform: PlatformIn = AUTO
    known_at: Annotated[KnownAtIn | None, BeforeValidator(absent_not_null)] = None
    currency: Annotated[
        CurrencyIn | None, BeforeValidator(blank_is_absent), BeforeValidator(absent_not_null)
    ] = None
    dimensions: DimensionsIn = {}


class PreviewQuery(Params):
    repeated = frozenset({"dimension"})
    name: UploadNameIn = limits.DEFAULT_UPLOAD_NAME
    platform: PlatformIn = AUTO
    known_at: KnownAtIn | None = None
    currency: Annotated[CurrencyIn | None, BeforeValidator(blank_is_absent)] = None
    dimensions: DimensionsIn = Field(default={}, alias="dimension")


SCHEMA_MODELS = (ChangesParams, DecisionRequest)
SCHEMA_TYPES: dict[str, Any] = {
    "Day": DayIn,
    "Limit": LimitIn,
    "Offset": OffsetIn,
    "RouteId": RouteIdIn,
    "RecommendationId": RecommendationIdIn,
    "UploadId": UploadIdIn,
    "Note": NoteIn,
    "Currency": CurrencyIn,
    "DimensionName": DimensionNameIn,
    "DimensionHeader": DimensionHeaderIn,
    "LocalFile": LocalFileIn,
}
