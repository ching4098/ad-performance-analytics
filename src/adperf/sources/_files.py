from __future__ import annotations

import gzip
import hashlib
import shutil
import zipfile
from pathlib import Path

from adperf.duck import open_duckdb


def _lit(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def md5_of(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_members(archive: Path, dest: Path, suffixes: tuple[str, ...]) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = Path(info.filename).name
            if info.is_dir() or name.startswith(".") or not name.lower().endswith(suffixes):
                continue
            target = dest / name
            with zf.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            out.append(target)
    return sorted(out)


def gunzip(path: Path) -> Path:
    target = path.with_suffix("")
    with gzip.open(path, "rb") as src, target.open("wb") as dst:
        shutil.copyfileobj(src, dst)
    return target


def csv_to_parquet(
    src: Path, dest: Path, *, delim: str | None = None, all_varchar: bool = False
) -> Path:
    opts = ["header = true", "sample_size = -1"]
    if delim is not None:
        opts.append(f"delim = {_lit(delim)}")
    if all_varchar:
        opts.append("all_varchar = true")
    dest.parent.mkdir(parents=True, exist_ok=True)
    con = open_duckdb()
    try:
        con.execute(
            f"COPY (SELECT * FROM read_csv({_lit(str(src))}, {', '.join(opts)})) "
            f"TO {_lit(str(dest))} (FORMAT parquet, COMPRESSION zstd)"
        )
    finally:
        con.close()
    return dest
