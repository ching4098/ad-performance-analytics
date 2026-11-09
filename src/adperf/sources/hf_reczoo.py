"""Reczoo CTR benchmark splits (Avazu_x1, TaobaoAd_x1) from Hugging Face."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from adperf.sources._files import csv_to_parquet, extract_members
from adperf.sources.base import Capability, Route, Source, SourceError, register, safe_part
from adperf.sources.hf_hub import hf_headers

HF_URL = "https://huggingface.co/datasets/reczoo/{id}/resolve/main/{id}.zip"
DATASETS = {"avazu_x1": "Avazu_x1", "taobaoad_x1": "TaobaoAd_x1"}


@register
class HfReczoo(Source):
    name = "hf_reczoo"
    licence = "Research use; Avazu (Kaggle competition data), Taobao Ad (Alibaba Tianchi)"
    capabilities = frozenset({Capability.DELIVERY_COST, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "CTR prediction benchmarks: train/valid/test CSVs inside one zip per dataset."

    def __init__(self, *, datasets: str = "avazu_x1,taobaoad_x1", **kw: Any) -> None:
        super().__init__(**kw)
        self.datasets = [d.strip().lower() for d in datasets.split(",") if d.strip()]
        unknown = set(self.datasets) - DATASETS.keys()
        if unknown:
            raise SourceError(f"unknown reczoo datasets {sorted(unknown)}; use {sorted(DATASETS)}")

    def fetch(self, dest_dir: Path) -> list[Path]:
        out: list[Path] = []
        for key in self.datasets:
            ds_id = DATASETS[key]
            archive = self.client.download(
                HF_URL.format(id=ds_id),
                dest_dir / f"{ds_id}.zip",
                headers=hf_headers(self.settings.hf_token),
            )
            scratch = dest_dir / f"_extract_{key}"
            try:
                csvs = extract_members(archive, scratch, (".csv",))
                if not csvs:
                    raise SourceError(f"{archive.name} contains no CSV files")
                for csv in csvs:
                    target = dest_dir / f"reczoo_{key}__{safe_part(csv.stem)}.parquet"
                    # Features are categorical IDs: keep them as text, cast the label in staging.
                    out.append(csv_to_parquet(csv, target, all_varchar=True))
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        return out
