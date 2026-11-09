"""LAMBDA long-term ad memorability dataset from Hugging Face."""

from __future__ import annotations

from adperf.sources.base import Capability, Route, register
from adperf.sources.hf_hub import HfHubSource


@register
class LambdaMemorability(HfHubSource):
    name = "lambda_memorability"
    licence = "MIT"
    capabilities = frozenset({Capability.ATTENTION_SKIP, Capability.COMPETITIVE_CREATIVE})
    route = Route.PUBLIC_DATASET
    description = "Ad videos with recall-based memorability scores from a multi-day study."
    repo_id = "behavior-in-the-wild/LAMBDA"
    table = "lambda_memorability"
