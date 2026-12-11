from __future__ import annotations

from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from adperf.inputs import limits
from adperf.inputs.types import (
    AsOfIn,
    CurrencyIn,
    Cursor,
    CursorIn,
    DayIn,
    DimensionsIn,
    KnownAtIn,
    Limit,
    LimitIn,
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


class ChangesCommandParams(ChangesParams):
    show: ShowIn = Show(10)


class UploadOptions(Params):
    repeated = frozenset({"dimension"})
    platform: PlatformIn = AUTO
    known_at: KnownAtIn | None = None
    currency: Annotated[CurrencyIn | None, BeforeValidator(blank_is_absent)] = None
    dimensions: DimensionsIn = Field(default={}, alias="dimension")


class PreviewQuery(UploadOptions):
    name: UploadNameIn = limits.DEFAULT_UPLOAD_NAME


class PreviewRequest(Body):
    path: str
    platform: PlatformIn = AUTO
    known_at: Annotated[KnownAtIn | None, BeforeValidator(absent_not_null)] = None
    currency: Annotated[
        CurrencyIn | None, BeforeValidator(blank_is_absent), BeforeValidator(absent_not_null)
    ] = None
    dimensions: DimensionsIn = {}
