"""Teads "Machine Learning Dataset #1": watch time on 3M outstream video-ad impressions.

Teads hands the file out through a form on engineering.teads.com, so it cannot be fetched
automatically. Download it yourself, either Teads' `dataset.csv.gz` or the Kaggle copy
(`archive.zip` holding `ad_df.csv`) from
https://www.kaggle.com/datasets/karnikakapoor/video-ads-engagement-dataset/data
and point this source at it:

    adperf fetch teads_watchtime -o file=path/to/archive.zip
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from adperf.sources._files import csv_to_parquet, extract_members
from adperf.sources.base import Capability, Route, Source, SourceError, register


@register
class TeadsWatchtime(Source):
    name = "teads_watchtime"
    licence = "CC0 1.0 per Teads; the Kaggle copy's terms are its uploader's"
    capabilities = frozenset({Capability.ATTENTION_SKIP, Capability.AUDIENCE_SEGMENTATION})
    route = Route.UPLOAD
    description = "Seconds played on 3M Teads video-ad impressions (Jan 2018), with context."

    def __init__(self, *, file: str = "", **kw: Any) -> None:
        super().__init__(**kw)
        self.file = Path(file).expanduser() if file else None

    def fetch(self, dest_dir: Path) -> list[Path]:
        if self.file is None:
            raise SourceError("pass -o file=<path to archive.zip, dataset.csv.gz or .csv>")
        if not self.file.is_file():
            raise SourceError(f"no such file: {self.file}")
        dest_dir.mkdir(parents=True, exist_ok=True)
        target = dest_dir / "teads_watchtime.parquet"
        if self.file.suffix.lower() != ".zip":
            return [csv_to_parquet(self.file, target, delim=",")]
        scratch = dest_dir / "_extract"
        try:
            members = extract_members(self.file, scratch, (".csv", ".csv.gz"))
            if len(members) != 1:
                raise SourceError(f"expected one CSV in {self.file.name}, found {len(members)}")
            return [csv_to_parquet(members[0], target, delim=",")]
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
