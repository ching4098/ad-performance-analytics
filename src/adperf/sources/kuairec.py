"""KuaiRec short-video watch logs (watch_ratio, play_duration) from Hugging Face."""

from __future__ import annotations

from adperf.sources.base import Capability, Route, register
from adperf.sources.hf_hub import HfHubSource


@register
class KuaiRec(HfHubSource):
    name = "kuairec"
    licence = "CC BY-SA 4.0 (KuaiRec authors); mirror valeriol29/KuaiRec"
    capabilities = frozenset({Capability.ATTENTION_SKIP, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "Kuaishou user-video matrix with play_duration and watch_ratio per view."
    repo_id = "valeriol29/KuaiRec"
    table = "kuairec"
