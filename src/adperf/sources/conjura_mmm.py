"""Conjura multi-region marketing-mix (MMM) dataset on Figshare (CC BY 4.0).

Daily spend, clicks and impressions per paid channel (Google, Meta, TikTok) and purchases
per brand and territory, for about 100 anonymised eCommerce brands, 2019-07-21 to
2024-06-02. The record does not name the system that collected the numbers.

Files come through Figshare's public API, pinned to a version, and each download is
checked against the MD5 and size Figshare computed. The data dictionary lands beside the
Parquet file. Cite as: Anderson, Anthony (2024). Multi-Region Marketing Mix Modelling (MMM)
Dataset for Several eCommerce Brands. figshare. Dataset.
https://doi.org/10.6084/m9.figshare.25314841.v3
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from adperf.sources._files import csv_to_parquet
from adperf.sources.base import Capability, Route, Source, SourceError, register

ARTICLE_URL = "https://api.figshare.com/v2/articles/25314841/versions/{version}"
DATA_FILE = "conjura_mmm_data.csv"
DICTIONARY_FILE = "conjura_mmm_data_dictionary.xlsx"


def md5_of(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


@register
class ConjuraMmm(Source):
    name = "conjura_mmm"
    licence = "CC BY 4.0 (cite: Anderson 2024, doi:10.6084/m9.figshare.25314841)"
    capabilities = frozenset({Capability.DELIVERY_COST})
    route = Route.PUBLIC_API
    description = (
        "Daily spend, clicks, impressions by paid channel and purchases for ~100 eCommerce "
        "brands by territory, 2019-2024 (collection system not named)."
    )

    def __init__(self, *, version: str = "3", **kw: Any) -> None:
        super().__init__(**kw)
        if not version.isdigit():
            raise SourceError(f"version must be a Figshare version number, got {version!r}")
        self.version = version

    def fetch(self, dest_dir: Path) -> list[Path]:
        article = self.client.get(ARTICLE_URL.format(version=self.version)).json()
        files = {f["name"]: f for f in article.get("files", [])}
        missing = {DATA_FILE, DICTIONARY_FILE} - files.keys()
        if missing:
            raise SourceError(f"Figshare record lacks {sorted(missing)}; has {sorted(files)}")
        for name in (DICTIONARY_FILE, DATA_FILE):
            self._download_verified(files[name], dest_dir / name)
        return [csv_to_parquet(dest_dir / DATA_FILE, dest_dir / "conjura_mmm.parquet", delim=",")]

    def _download_verified(self, meta: dict[str, Any], dest: Path) -> Path:
        path = self.client.download(meta["download_url"], dest)
        want, size = meta.get("computed_md5") or meta.get("supplied_md5"), meta.get("size")
        got = md5_of(path)
        if got != want or (size is not None and path.stat().st_size != size):
            path.unlink(missing_ok=True)
            raise SourceError(
                f"{dest.name}: MD5 {got} / {path.stat().st_size if path.exists() else 0} bytes "
                f"does not match Figshare's {want} / {size} bytes; the file was removed"
            )
        return path
