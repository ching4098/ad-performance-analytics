"""Data in: files and frames are checked here and appended to the ledger."""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from . import _ledger
from ._ledger import ensure_schema
from ._types import DIMENSIONS, Breakdown, Issue, IssueCode, QualityReport, Segment, Severity

if TYPE_CHECKING:
    import duckdb

    from adperf.mapping import PlatformMapping


@dataclass(frozen=True)
class UploadReport:
    upload_id: str
    known_at: date
    breakdown: Breakdown
    rows: int  # 0 when the identical upload was already loaded
    matched: dict[str, str]
    quality: QualityReport


class UploadBlocked(ValueError):
    """The file was refused and nothing was written. `.report` says why."""

    def __init__(self, report: UploadReport, duplicates: pd.Series | None = None) -> None:
        super().__init__(
            "; ".join(i.detail for i in report.quality.issues if i.severity is Severity.BLOCK)
        )
        self.report = report
        self.duplicates = duplicates


_TEXT = ("account_id", "campaign_id", "campaign_name", "ad_id", "ad_name", "currency")


def _cell_duplicates(frame: pd.DataFrame) -> pd.Series:
    key = pd.DataFrame(
        {
            "date": frame["date"],
            "account": frame["account_id"].fillna(""),
            "campaign": frame["campaign_id"].fillna(frame["campaign_name"]).fillna(""),
            "ad": frame["ad_id"].fillna(frame["ad_name"]).fillna(""),
            "segment": frame["segment"],
        }
    )
    return key.duplicated(keep=False)


def ingest_export(
    con: duckdb.DuckDBPyConnection,
    file: Path,
    *,
    platform: str,
    known_at: date,
    currency: str | None = None,
    mapping: PlatformMapping | None = None,
    dimensions: dict[str, str] | None = None,
) -> UploadReport:
    """Boundary for files: decode and map, archive the original, then `ingest_rows`.

    `dimensions` maps a dimension name to the header that holds it (`--dimension`).
    """
    from adperf.config import get_settings
    from adperf.mapping import load_mapping, map_export

    mapping = mapping or load_mapping(platform)
    if dimensions:
        mapping = mapping.with_dimensions(dimensions)
    raw = file.read_bytes()
    archive = get_settings().raw_dir / "upload_csv" / known_at.isoformat() / "originals"
    archive.mkdir(parents=True, exist_ok=True)
    original = archive / f"{hashlib.sha256(raw).hexdigest()[:12]}-{file.name}"
    if not original.exists():
        shutil.copyfile(file, original)

    mapped = map_export(raw, platform, currency=currency, mapping=mapping)
    if mapped.frame.empty:
        raise ValueError(f"{file.name}: no dated rows after mapping")
    issues = [
        Issue(
            IssueCode.UNPARSED_NUMBERS,
            Severity.WARN,
            n,
            f'{n} cell(s) in "{header}" were not numbers, e.g. "{example}"',
        )
        for header, (n, example) in mapped.unparsed.items()
    ]
    if mapped.dropped_rows:
        issues.append(
            Issue(
                IssueCode.DROPPED_ROWS,
                Severity.INFO,
                mapped.dropped_rows,
                f"{mapped.dropped_rows} total or undated row(s) were dropped",
            )
        )
    if not mapped.unmatched.empty:
        names = list(mapped.unmatched.columns)
        issues.append(
            Issue(
                IssueCode.UNKNOWN_HEADERS,
                Severity.INFO,
                len(names),
                "ignored columns: " + ", ".join(f'"{n}"' for n in names),
            )
        )
    breakdown = Breakdown(tuple(mapped.dimensions))  # type: ignore[arg-type]
    try:
        return ingest_rows(
            con,
            mapped.frame,
            platform=mapping.platform,
            breakdown=breakdown,
            known_at=known_at,
            source_file=file.name,
            matched=mapped.matched,
            parse_issues=QualityReport(tuple(issues)),
        )
    except UploadBlocked as blocked:
        if blocked.duplicates is None or mapped.unmatched.empty:
            raise
        raise _name_the_split(blocked, mapped.unmatched) from None


def _name_the_split(blocked: UploadBlocked, unmatched: pd.DataFrame) -> UploadBlocked:
    """Guess which unmapped column splits the colliding rows, and say how to map it."""
    if blocked.duplicates is None:
        return blocked
    dup = unmatched[blocked.duplicates.to_numpy()]
    varying = [c for c in dup.columns if dup[c].nunique() > 1]
    if not varying:
        return blocked
    header = varying[0]
    name = header.strip().casefold().replace(" ", "_")
    if name not in DIMENSIONS:
        name = "x_" + name
    issues = tuple(
        replace(
            i,
            detail=i.detail.replace(
                "The file is split by a column that was not mapped.",
                f'The file is split by a column that was not mapped ("{header}"?). '
                f'Map it with --dimension {name}="{header}" and upload again.',
            ),
        )
        for i in blocked.report.quality.issues
    )
    report = replace(blocked.report, quality=QualityReport(issues))
    return UploadBlocked(report, blocked.duplicates)


def ingest_rows(
    con: duckdb.DuckDBPyConnection,
    frame: pd.DataFrame,
    *,
    platform: str,
    breakdown: Breakdown,
    known_at: date,
    source_file: str,
    matched: dict[str, str] | None = None,
    parse_issues: QualityReport | None = None,
) -> UploadReport:
    """The one way rows enter the ledger. `ingest_export` and `replay` both end here.

    `frame` has the delivery columns it knows (missing ones are empty) and one column per
    dimension of `breakdown`. Raises UploadBlocked if two rows share a cell key.
    """
    ensure_schema(con)
    missing = [d for d in breakdown.dims if d not in frame.columns]
    if missing or "date" not in frame.columns:
        raise ValueError(f"rows need a date column and the breakdown columns {missing}")
    rows = pd.DataFrame(index=frame.index)
    for col, _, role in _ledger.DELIVERY_SCHEMA:
        if col in frame.columns:
            rows[col] = frame[col]
        elif role == "measure":
            rows[col] = float("nan")
        else:
            rows[col] = None
    rows["date"] = pd.to_datetime(rows["date"]).dt.date
    for col in _TEXT:
        rows[col] = rows[col].map(lambda v: None if pd.isna(v) else str(v)).astype(object)
    for col in _ledger.MEASURES:
        rows[col] = pd.to_numeric(rows[col], errors="coerce").astype("float64")
    rows["platform"] = platform
    rows["breakdown"] = breakdown.key
    values = frame[list(breakdown.dims)].astype(str) if breakdown.dims else None
    rows["segment"] = (
        [Segment(breakdown, tuple(v)).key for v in values.itertuples(index=False)]
        if values is not None
        else ""
    )
    rows["known_at"] = known_at
    rows = rows.reset_index(drop=True)

    issues = list(parse_issues.issues if parse_issues else ())
    dup = _cell_duplicates(rows)
    if dup.any():
        issues.append(
            Issue(
                IssueCode.UNMAPPED_BREAKDOWN,
                Severity.BLOCK,
                int(dup.sum()),
                f"{int(dup.sum())} rows share a day and an ad with another row. The file is split "
                "by a column that was not mapped. Map it with --dimension name=Header and "
                "upload again.",
            )
        )
    bad = (rows["clicks"] > rows["impressions"]) | (rows[list(_ledger.MEASURES)] < 0).any(axis=1)
    if bad.any():
        issues.append(
            Issue(
                IssueCode.IMPOSSIBLE_COUNTS,
                Severity.WARN,
                int(bad.sum()),
                f"{int(bad.sum())} row(s) have more clicks than impressions or a "
                f"negative count, e.g. {rows[bad].iloc[0]['date']}",
            )
        )
    currencies = rows["currency"].dropna().unique()
    if len(currencies) > 1:
        issues.append(
            Issue(
                IssueCode.MIXED_CURRENCY,
                Severity.WARN,
                len(currencies),
                "rows are in several currencies: " + ", ".join(sorted(currencies)),
            )
        )
    quality = QualityReport(tuple(issues))

    digest = hashlib.sha256()
    digest.update(pd.util.hash_pandas_object(rows, index=False).to_numpy().tobytes())
    digest.update(f"{platform}|{breakdown.key}|{known_at.isoformat()}".encode())
    upload_id = digest.hexdigest()[:16]
    report = UploadReport(upload_id, known_at, breakdown, 0, matched or {}, quality)
    if quality.blocked:
        raise UploadBlocked(report, dup)
    rows["upload_id"] = upload_id
    written = _ledger.append_upload(
        con,
        frame=rows,
        breakdown=breakdown,
        known_at=known_at,
        upload_id=upload_id,
        platform=platform,
        source_file=source_file,
        matched=matched or {},
        quality=quality,
    )
    return replace(report, rows=written)
