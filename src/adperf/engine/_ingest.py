from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.inputs import read_export
from adperf.inputs.limits import MAX_UPLOAD
from adperf.platforms import AUTO

from . import _ledger
from ._ledger import ensure_schema
from ._types import DIMENSIONS, Breakdown, Issue, IssueCode, QualityReport, Segment, Severity

if TYPE_CHECKING:
    import duckdb
    import pandas as pd

    from adperf.mapping import MappedExport, PlatformMapping


@dataclass(frozen=True)
class UploadReport:
    upload_id: str
    known_at: date
    breakdown: Breakdown
    rows: int
    matched: dict[str, str]
    quality: QualityReport


@dataclass(frozen=True)
class PreparedUpload:
    upload_id: str
    file_name: str
    raw: bytes | None
    platform: str
    known_at: date
    breakdown: Breakdown
    rows: pd.DataFrame
    matched: dict[str, str]
    ignored_headers: tuple[str, ...]
    quality: QualityReport
    detected: bool = False

    @property
    def blocked(self) -> bool:
        return self.quality.blocked


_TEXT = ("account_id", "campaign_id", "campaign_name", "ad_id", "ad_name", "currency")


def _cell_duplicates(frame: pd.DataFrame) -> pd.Series:
    import pandas as pd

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


def _read_file(file: Path) -> bytes:
    try:
        if file.stat().st_size > MAX_UPLOAD:
            raise Refusal(
                Code.file_too_large,
                f"{file.name} is larger than {MAX_UPLOAD // (1024 * 1024)} MB.",
                field="upload",
            )
        return file.read_bytes()
    except OSError as exc:
        raise Refusal(
            Code.unreadable_file,
            f"{file.name} could not be read ({exc.strerror or type(exc).__name__}).",
            field="upload",
        ) from None


def prepare_upload(
    file: Path,
    *,
    platform: str,
    known_at: date,
    currency: str | None = None,
    mapping: PlatformMapping | None = None,
    dimensions: dict[str, str] | None = None,
) -> PreparedUpload:
    from adperf.mapping import detect_platform, load_mapping, map_export

    raw = _read_file(file)
    table = read_export(raw, file.name, mapping)
    detected = platform == AUTO and mapping is None
    if detected:
        platform = detect_platform(table)

    def read(choice: str, chosen: PlatformMapping | None) -> tuple[PlatformMapping, MappedExport]:
        used = chosen or load_mapping(choice)
        if dimensions:
            used = used.with_dimensions(dimensions)
        return used, map_export(table, choice, currency=currency, mapping=used)

    try:
        mapping, mapped = read(platform, mapping)
    except Refusal as refusal:
        if not detected or platform == "generic" or refusal.code is not Code.unreadable_file:
            raise
        platform, detected = "generic", False
        mapping, mapped = read(platform, None)
    detected = detected and platform != "generic"
    if mapped.frame.empty:
        raise Refusal(
            Code.unreadable_file,
            f"{file.name} has no rows with a date adperf can read.",
            field="upload",
        )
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
    ignored = tuple(str(c) for c in mapped.unmatched.columns)
    if ignored:
        issues.append(
            Issue(
                IssueCode.UNKNOWN_HEADERS,
                Severity.INFO,
                len(ignored),
                "ignored columns: " + ", ".join(f'"{n}"' for n in ignored),
            )
        )
    prepared = _normalise(
        mapped.frame,
        platform=mapping.platform,
        breakdown=Breakdown(tuple(mapped.dimensions)),  # type: ignore[arg-type]
        known_at=known_at,
        source_file=file.name,
        matched=mapped.matched,
        parse_issues=QualityReport(tuple(issues)),
        raw=raw,
        ignored=mapped.unmatched,
    )
    return replace(prepared, detected=detected)


def _split_issue(duplicates: pd.Series, unmatched: pd.DataFrame) -> Issue:
    n = int(duplicates.sum())
    head = (
        f"{n} rows share a day and an ad with another row. "
        "The file is split by a column that was not mapped"
    )
    dup = unmatched[duplicates.to_numpy()] if len(unmatched) == len(duplicates) else unmatched[:0]
    varying = [c for c in dup.columns if dup[c].nunique() > 1]
    if varying:
        header = varying[0]
        name = header.strip().casefold().replace(" ", "_")
        if name not in DIMENSIONS:
            name = "x_" + name
        detail = (
            f'{head} ("{header}"?). Map it with --dimension {name}="{header}" and upload again.'
        )
    else:
        detail = f"{head}. Map it with --dimension name=Header and upload again."
    return Issue(IssueCode.UNMAPPED_BREAKDOWN, Severity.BLOCK, n, detail)


def _normalise(
    frame: pd.DataFrame,
    *,
    platform: str,
    breakdown: Breakdown,
    known_at: date,
    source_file: str,
    matched: dict[str, str] | None = None,
    parse_issues: QualityReport | None = None,
    raw: bytes | None = None,
    ignored: pd.DataFrame | None = None,
) -> PreparedUpload:
    import pandas as pd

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
        issues.append(_split_issue(dup, ignored if ignored is not None else pd.DataFrame()))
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
    digest = hashlib.sha256()
    digest.update(pd.util.hash_pandas_object(rows, index=False).to_numpy().tobytes())
    digest.update(f"{platform}|{breakdown.key}|{known_at.isoformat()}".encode())
    return PreparedUpload(
        upload_id=digest.hexdigest()[:16],
        file_name=source_file,
        raw=raw,
        platform=platform,
        known_at=known_at,
        breakdown=breakdown,
        rows=rows,
        matched=matched or {},
        ignored_headers=tuple(str(c) for c in ignored.columns) if ignored is not None else (),
        quality=QualityReport(tuple(issues)),
    )


def commit_upload(con: duckdb.DuckDBPyConnection, prepared: PreparedUpload) -> UploadReport:
    from adperf.config import get_settings

    ensure_schema(con)
    report = UploadReport(
        prepared.upload_id,
        prepared.known_at,
        prepared.breakdown,
        0,
        prepared.matched,
        prepared.quality,
    )
    if prepared.blocked:
        raise Refusal(
            Code.upload_blocked,
            "; ".join(i.detail for i in report.quality.issues if i.severity is Severity.BLOCK),
        )
    if prepared.raw is not None:
        archive = (
            get_settings().raw_dir / "upload_csv" / prepared.known_at.isoformat() / "originals"
        )
        archive.mkdir(parents=True, exist_ok=True)
        original = archive / f"{hashlib.sha256(prepared.raw).hexdigest()[:12]}-{prepared.file_name}"
        if not original.exists():
            original.write_bytes(prepared.raw)
    written = _ledger.append_upload(
        con,
        frame=prepared.rows.assign(upload_id=prepared.upload_id),
        breakdown=prepared.breakdown,
        known_at=prepared.known_at,
        upload_id=prepared.upload_id,
        platform=prepared.platform,
        source_file=prepared.file_name,
        matched=prepared.matched,
        quality=prepared.quality,
    )
    return replace(report, rows=written)


def is_loaded(con: duckdb.DuckDBPyConnection, upload_id: str) -> bool:
    table = con.execute(
        "SELECT count(*) FROM information_schema.tables "
        "WHERE table_schema = 'engine' AND table_name = 'uploads'"
    ).fetchone()
    if not table or not table[0]:
        return False
    row = con.execute("SELECT 1 FROM engine.uploads WHERE upload_id = ?", [upload_id]).fetchone()
    return row is not None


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
    prepared = _normalise(
        frame,
        platform=platform,
        breakdown=breakdown,
        known_at=known_at,
        source_file=source_file,
        matched=matched,
        parse_issues=parse_issues,
    )
    return commit_upload(con, prepared)
