"""Source interface and registry.

A source fetches files into a dated landing directory and loads them into `raw.*`.
Landed Parquet files follow `<table>[__<part>].parquet`; the default `load` appends
each file to `raw.<table>` and records `<part>` in a `_part` column.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections.abc import Iterable
from enum import Enum
from pathlib import Path
from typing import ClassVar, TypeVar

import duckdb

from adperf.config import Settings, get_settings
from adperf.http import PoliteClient
from adperf.warehouse import LoadResult, load_parquet


class Capability(str, Enum):
    DELIVERY_COST = "delivery_cost"
    CONVERSION_ATTRIBUTION = "conversion_attribution"
    ATTENTION_SKIP = "attention_skip"
    AUDIENCE_SEGMENTATION = "audience_segmentation"
    REWARDED_GAMES = "rewarded_games"
    COMPETITIVE_CREATIVE = "competitive_creative"


class Route(str, Enum):
    PUBLIC_DATASET = "public_dataset"
    PUBLIC_API = "public_api"
    SCRAPE = "scrape"
    UPLOAD = "upload"
    SELF_GENERATED = "self_generated"


class SourceError(RuntimeError):
    """Raised for missing optional dependencies, bad options or unexpected payloads."""


class Source(ABC):
    name: ClassVar[str]
    licence: ClassVar[str]
    capabilities: ClassVar[frozenset[Capability]]
    route: ClassVar[Route]
    description: ClassVar[str]

    def __init__(self, *, settings: Settings | None = None, client: PoliteClient | None = None):
        self.settings = settings or get_settings()
        self._client = client

    @property
    def client(self) -> PoliteClient:
        if self._client is None:
            self._client = PoliteClient(self.settings)
        return self._client

    @abstractmethod
    def fetch(self, dest_dir: Path) -> list[Path]:
        """Download or produce files into `dest_dir`; return the Parquet files to load."""

    def load(self, con: duckdb.DuckDBPyConnection, files: Iterable[Path]) -> list[LoadResult]:
        return [self._load_one(con, f) for f in files if f.suffix == ".parquet"]

    def _load_one(self, con: duckdb.DuckDBPyConnection, path: Path) -> LoadResult:
        table, _, part = path.stem.partition("__")
        extra = {"_part": part} if part else None
        return load_parquet(con, source=self.name, table=f"raw.{table}", path=path, extra=extra)

    def landed_files(self, raw_root: Path | None = None) -> list[Path]:
        root = (raw_root or self.settings.raw_dir) / self.name
        return sorted(root.glob("*/*.parquet"))


def safe_part(text: str) -> str:
    """Make a string safe for use in a landed file name."""
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-").lower() or "part"


REGISTRY: dict[str, type[Source]] = {}
S = TypeVar("S", bound=type[Source])


def register(cls: S) -> S:
    if cls.name in REGISTRY:
        raise ValueError(f"duplicate source name: {cls.name}")
    REGISTRY[cls.name] = cls
    return cls


def get_source(name: str, **options: object) -> Source:
    from adperf import sources  # noqa: F401  (imports every source module)

    try:
        cls = REGISTRY[name]
    except KeyError:
        known = ", ".join(sorted(REGISTRY))
        raise SourceError(f"unknown source {name!r}; known: {known}") from None
    try:
        return cls(**options)  # type: ignore[arg-type]
    except TypeError as exc:
        raise SourceError(f"bad options for {name}: {exc}") from exc


def all_sources() -> list[type[Source]]:
    from adperf import sources  # noqa: F401

    return [REGISTRY[k] for k in sorted(REGISTRY)]
