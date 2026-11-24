"""Shared Hugging Face dataset download logic, over plain HTTPS.

Two routes:
- "parquet": ask the datasets-server for its Parquet conversion of every config/split
  (https://datasets-server.huggingface.co/parquet?dataset=<id>). Large datasets can be
  converted only partially; the API says so with `partial: true` and we warn.
- "tree": list the repo files (https://huggingface.co/api/datasets/<id>/tree/main) and
  download the original CSV/TSV/Parquet files through the `resolve/main` route.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import quote

from adperf.sources._files import csv_to_parquet
from adperf.sources.base import Source, SourceError, safe_part

log = logging.getLogger(__name__)

DATASETS_SERVER = "https://datasets-server.huggingface.co/parquet"
HUB = "https://huggingface.co"
TABULAR = (".csv", ".tsv", ".parquet")


def hf_headers(token: str | None) -> dict[str, str] | None:
    return {"Authorization": f"Bearer {token}"} if token else None


class HfHubSource(Source):
    """Base class: subclasses set `repo_id` and `table`."""

    repo_id: str
    table: str

    def __init__(self, *, route: str = "parquet", configs: str = "", **kw: Any) -> None:
        super().__init__(**kw)
        if route not in ("parquet", "tree"):
            raise SourceError("route must be 'parquet' or 'tree'")
        # The option keeps its name, `-o route=tree`; the attribute does not, because
        # `route` on a Source is the class's Route (what kind of source it is).
        self.layout = route
        self.configs = {c.strip() for c in configs.split(",") if c.strip()}

    @property
    def _headers(self) -> dict[str, str] | None:
        return hf_headers(self.settings.hf_token)

    def fetch(self, dest_dir: Path) -> list[Path]:
        dest_dir.mkdir(parents=True, exist_ok=True)
        if self.layout == "parquet":
            files = self._fetch_parquet(dest_dir)
            if files:
                return files
            log.warning("datasets-server has no Parquet for %s; using repo files", self.repo_id)
        return self._fetch_tree(dest_dir)

    def _fetch_parquet(self, dest_dir: Path) -> list[Path]:
        meta = self.client.get(
            DATASETS_SERVER, params={"dataset": self.repo_id}, headers=self._headers
        ).json()
        if meta.get("partial"):
            log.warning("%s: datasets-server conversion is partial; try route=tree", self.repo_id)
        out: list[Path] = []
        for item in meta.get("parquet_files", []):
            if self.configs and item["config"] not in self.configs:
                continue
            part = safe_part(f"{item['config']}-{item['split']}-{Path(item['filename']).stem}")
            target = dest_dir / f"{self.table}__{part}.parquet"
            out.append(self.client.download(item["url"], target, headers=self._headers))
        return out

    def _fetch_tree(self, dest_dir: Path) -> list[Path]:
        url = f"{HUB}/api/datasets/{self.repo_id}/tree/main"
        entries = self.client.get(url, params={"recursive": "true"}, headers=self._headers).json()
        paths = [
            e["path"]
            for e in entries
            if e.get("type") == "file" and e["path"].lower().endswith(TABULAR)
        ]
        if self.configs:
            paths = [p for p in paths if any(c in p for c in self.configs)]
        if not paths:
            raise SourceError(f"no tabular files found in {self.repo_id}")
        out: list[Path] = []
        scratch = dest_dir / "_original"
        try:
            for path in sorted(paths):
                remote = f"{HUB}/datasets/{self.repo_id}/resolve/main/{quote(path)}"
                part = safe_part(Path(path).with_suffix("").as_posix())
                target = dest_dir / f"{self.table}__{part}.parquet"
                if path.lower().endswith(".parquet"):
                    out.append(self.client.download(remote, target, headers=self._headers))
                    continue
                local = self.client.download(
                    remote, scratch / Path(path).name, headers=self._headers
                )
                delim = "\t" if path.lower().endswith(".tsv") else None
                out.append(csv_to_parquet(local, target, delim=delim))
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        return out
