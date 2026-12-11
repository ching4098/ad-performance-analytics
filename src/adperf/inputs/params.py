from __future__ import annotations

from typing import Any

from pydantic import Field

from adperf.engine import IssueCode
from adperf.inputs.models import (
    AsOfParams,
    Body,
    CampaignParams,
    ChangesCommandParams,
    ChangesParams,
    DecisionRequest,
    EventsParams,
    HomeParams,
    NoParams,
    Params,
    PreviewQuery,
    PreviewRequest,
    RecommendationsParams,
    RouteIdParams,
    RunParams,
    UploadOptions,
)
from adperf.inputs.types import (
    CurrencyIn,
    DayIn,
    DimensionHeaderIn,
    DimensionNameIn,
    LimitIn,
    LocalFileIn,
    NoteIn,
    OffsetIn,
    RecommendationIdIn,
    RouteIdIn,
    UploadIdIn,
)

__all__ = [
    "SCHEMA_MODELS",
    "SCHEMA_TYPES",
    "AsOfParams",
    "Body",
    "CampaignParams",
    "ChangesCommandParams",
    "ChangesParams",
    "CommitRequest",
    "DecisionRequest",
    "EventsParams",
    "HomeParams",
    "NoParams",
    "Params",
    "PreviewQuery",
    "PreviewRequest",
    "RecommendationsParams",
    "RouteIdParams",
    "RunParams",
    "UploadOptions",
]


class CommitRequest(Body):
    upload_id: UploadIdIn
    accepted: list[IssueCode] = Field(default_factory=list)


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
