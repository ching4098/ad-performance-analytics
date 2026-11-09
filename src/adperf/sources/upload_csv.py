"""User-provided ad platform exports, mapped to the unified delivery schema."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Any

from adperf.mapping import MappedExport, load_mapping, map_export
from adperf.sources.base import Capability, Route, Source, SourceError, register, safe_part


@register
class UploadCsv(Source):
    name = "upload_csv"
    licence = "Your own data"
    capabilities = frozenset(
        {
            Capability.DELIVERY_COST,
            Capability.CONVERSION_ATTRIBUTION,
            Capability.ATTENTION_SKIP,
        }
    )
    route = Route.UPLOAD
    description = "Google Ads / Meta / TikTok / Amazon CSV exports -> raw.upload_delivery."

    def __init__(
        self,
        *,
        file: str | None = None,
        platform: str = "generic",
        currency: str | None = None,
        mapping: str | None = None,
        **kw: Any,
    ) -> None:
        super().__init__(**kw)
        self.file = Path(file) if file else None
        self.platform = platform
        self.currency = currency
        self.mapping = load_mapping(platform, Path(mapping) if mapping else None)
        self.last_result: MappedExport | None = None

    def fetch(self, dest_dir: Path) -> list[Path]:
        """Copy the original export into the landing dir and write the mapped Parquet next to it."""
        if self.file is None or not self.file.is_file():
            raise SourceError("upload_csv needs an existing file (-o file=<path>)")
        raw = self.file.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()[:12]
        dest_dir.mkdir(parents=True, exist_ok=True)
        original = dest_dir / "originals" / f"{digest}-{self.file.name}"
        original.parent.mkdir(exist_ok=True)
        if not original.exists():
            shutil.copyfile(self.file, original)

        result = map_export(raw, self.platform, currency=self.currency, mapping=self.mapping)
        if result.frame.empty:
            raise SourceError(f"{self.file.name}: no dated rows after mapping")
        self.last_result = result
        part = safe_part(f"{self.mapping.platform}-{self.file.stem}-{digest}")
        target = dest_dir / f"upload_delivery__{part}.parquet"
        result.frame.to_parquet(target, index=False)
        return [target]
