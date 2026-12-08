from __future__ import annotations

from pathlib import Path
from typing import Any

from adperf.duck import open_duckdb
from adperf.sources._files import md5_of
from adperf.sources.base import Capability, Route, Source, SourceError, register
from adperf.sqlsafe import quote_ident, quote_literal

ROOT_URL = "https://api.osf.io/v2/nodes/jd64p/files/osfstorage/"
DATASETS_FOLDER = "upworthy-archive-datasets"
SETS = ("exploratory", "holdout", "undeployed", "confirmatory")
DEFAULT_SETS = ("exploratory", "holdout")
PEER_REVIEWED_ONLY = "confirmatory"
RENAMED = {"column00": "package_index", "_id": "package_id"}
COLUMNS = (
    "package_index",
    "package_id",
    "created_at",
    "updated_at",
    "clickability_test_id",
    "excerpt",
    "headline",
    "lede",
    "slug",
    "eyecatcher_id",
    "impressions",
    "clicks",
    "significance",
    "first_place",
    "winner",
    "share_text",
    "square",
    "test_week",
)


def packages_to_parquet(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    reader = (
        f"read_csv({quote_literal(str(src))}, header = true, sample_size = -1, all_varchar = true)"
    )
    con = open_duckdb()
    try:
        present = {
            RENAMED.get(r[0], r[0]): r[0]
            for r in con.execute(f"DESCRIBE SELECT * FROM {reader}").fetchall()
        }
        if "clickability_test_id" not in present:
            raise SourceError(
                f"{src.name} has no clickability_test_id column; has {sorted(present)}"
            )
        select = ", ".join(
            f"{quote_ident(present[c])} AS {quote_ident(c)}"
            if c in present
            else f"NULL::VARCHAR AS {quote_ident(c)}"
            for c in COLUMNS
        )
        con.execute(
            f"COPY (SELECT {select} FROM {reader}) "
            f"TO {quote_literal(str(dest))} (FORMAT parquet, COMPRESSION zstd)"
        )
    finally:
        con.close()
    return dest


def _truthy(value: str | bool) -> bool:
    return value if isinstance(value, bool) else value.strip().lower() in ("1", "true", "yes")


@register
class Upworthy(Source):
    name = "upworthy"
    licence = (
        "CC BY 4.0 (cite: Matias, Munger, Le Quere, Ebersole 2021, doi:10.1038/s41597-021-00934-7)"
    )
    capabilities = frozenset({Capability.COMPETITIVE_CREATIVE})
    route = Route.PUBLIC_API
    description = (
        "Upworthy Research Archive: randomised headline and image A/B tests on upworthy.com, "
        "impressions and clicks per package, 2013-2015 (editorial, not paid ads)."
    )

    def __init__(
        self,
        *,
        sets: str = ",".join(DEFAULT_SETS),
        confirmatory: str | bool = False,
        **kw: Any,
    ) -> None:
        super().__init__(**kw)
        self.sets = [s.strip().lower() for s in sets.split(",") if s.strip()]
        unknown = set(self.sets) - set(SETS)
        if unknown or not self.sets:
            raise SourceError(f"unknown Upworthy sets {sorted(unknown)}; use {list(SETS)}")
        if PEER_REVIEWED_ONLY in self.sets and not _truthy(confirmatory):
            raise SourceError(
                "the confirmatory set is meant for researchers whose analysis plans were peer "
                "reviewed; pass -o confirmatory=true as well to fetch it"
            )

    def _list(self, url: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        next_url: str | None = url
        while next_url:
            page = self.client.get(next_url).json()
            out.extend(page.get("data", []))
            next_url = (page.get("links") or {}).get("next")
        return out

    def _dataset_files(self) -> dict[str, dict[str, Any]]:
        folders = [
            e
            for e in self._list(ROOT_URL)
            if e["attributes"]["kind"] == "folder" and e["attributes"]["name"] == DATASETS_FOLDER
        ]
        if not folders:
            raise SourceError(f"OSF node jd64p has no {DATASETS_FOLDER!r} folder")
        listing = self._list(folders[0]["relationships"]["files"]["links"]["related"]["href"])
        found: dict[str, dict[str, Any]] = {}
        for entry in listing:
            name = entry["attributes"]["name"]
            for s in SETS:
                if name.startswith(f"upworthy-archive-{s}-packages") and name.endswith(".csv"):
                    found[s] = entry
        return found

    def fetch(self, dest_dir: Path) -> list[Path]:
        files = self._dataset_files()
        missing = [s for s in self.sets if s not in files]
        if missing:
            raise SourceError(f"OSF listing lacks the {missing} set(s); has {sorted(files)}")
        out: list[Path] = []
        for s in self.sets:
            csv = self._download_verified(files[s], dest_dir / f"upworthy_{s}.csv")
            target = dest_dir / f"upworthy_packages__{s}.parquet"
            out.append(packages_to_parquet(csv, target))
        return out

    def _download_verified(self, entry: dict[str, Any], dest: Path) -> Path:
        attrs = entry["attributes"]
        size = attrs.get("size")
        want_md5 = ((attrs.get("extra") or {}).get("hashes") or {}).get("md5")
        if size is None:
            raise SourceError(f"{attrs['name']}: OSF listing gives no size to check against")
        path = self.client.download(entry["links"]["download"], dest)
        got_size = path.stat().st_size
        got_md5 = md5_of(path) if want_md5 else None
        if got_size != size or got_md5 != want_md5:
            path.unlink(missing_ok=True)
            raise SourceError(
                f"{dest.name}: {got_size} bytes / MD5 {got_md5} does not match OSF's "
                f"{size} bytes / MD5 {want_md5}; the file was removed"
            )
        return path
