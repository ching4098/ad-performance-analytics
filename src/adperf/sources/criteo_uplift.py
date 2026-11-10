"""Criteo Uplift Prediction dataset v2.1 (CC BY-NC-SA 4.0)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from adperf.sources._files import csv_to_parquet
from adperf.sources.base import Capability, Route, Source, register

URL = (
    "https://huggingface.co/datasets/criteo/criteo-uplift"
    "/resolve/main/criteo-research-uplift-v2.1.csv.gz"
)


@register
class CriteoUplift(Source):
    name = "criteo_uplift"
    licence = "CC BY-NC-SA 4.0"
    capabilities = frozenset({Capability.CONVERSION_ATTRIBUTION, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "14M users from Criteo incrementality tests: 12 features, visit, conversion."

    def __init__(self, *, url: str = URL, **kw: Any) -> None:
        super().__init__(**kw)
        self.url = url

    def fetch(self, dest_dir: Path) -> list[Path]:
        filename = self.url.rsplit("/", 1)[-1].split("?", 1)[0]
        downloaded = self.client.download(self.url, dest_dir / filename)
        return [csv_to_parquet(downloaded, dest_dir / "criteo_uplift.parquet", delim=",")]
