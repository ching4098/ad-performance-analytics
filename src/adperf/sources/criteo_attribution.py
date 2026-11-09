"""Criteo Attribution Modeling for Bidding dataset (CC BY-NC-SA 4.0)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from adperf.sources._files import csv_to_parquet, extract_members, gunzip
from adperf.sources.base import Capability, Route, Source, SourceError, register

# Criteo's own go.criteo.net link returned 404 in Nov 2026; the Hugging Face mirror is
# the same TSV, gzipped. Pass -o url=... to use a zip from elsewhere.
URL = (
    "https://huggingface.co/datasets/criteo/criteo-attribution-dataset"
    "/resolve/main/criteo_attribution_dataset.tsv.gz"
)


@register
class CriteoAttribution(Source):
    name = "criteo_attribution"
    licence = "CC BY-NC-SA 4.0"
    capabilities = frozenset({Capability.CONVERSION_ATTRIBUTION, Capability.DELIVERY_COST})
    route = Route.PUBLIC_DATASET
    description = "30 days of Criteo impressions with clicks, cost, conversions and attribution."

    def __init__(self, *, url: str = URL, **kw: Any) -> None:
        super().__init__(**kw)
        self.url = url

    def fetch(self, dest_dir: Path) -> list[Path]:
        target = dest_dir / "criteo_attribution.parquet"
        filename = self.url.rsplit("/", 1)[-1].split("?", 1)[0]
        downloaded = self.client.download(self.url, dest_dir / filename)
        if downloaded.name.endswith(".tsv.gz"):
            return [csv_to_parquet(downloaded, target, delim="\t")]
        scratch = dest_dir / "_extract"
        try:
            members = extract_members(downloaded, scratch, (".tsv", ".tsv.gz"))
            if not members:
                raise SourceError(f"{downloaded.name} contains no TSV file")
            tsv = members[0]
            if tsv.suffix == ".gz":
                tsv = gunzip(tsv)
            return [csv_to_parquet(tsv, target, delim="\t")]
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
