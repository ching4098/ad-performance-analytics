"""Map ad-platform CSV exports onto the unified daily delivery schema.

Column mappings live in `adperf/mappings/<platform>.yaml`. Headers are compared after
NFKC normalisation, case folding and whitespace collapsing, and a trailing currency code
such as "(JPY)" is stripped from the header and kept as the row currency.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from pydantic import BaseModel, Field

PLATFORMS = ("google_ads", "meta", "tiktok", "amazon", "generic")

UNIFIED_COLUMNS = (
    "date",
    "platform",
    "account_id",
    "campaign_id",
    "campaign_name",
    "ad_id",
    "ad_name",
    "impressions",
    "clicks",
    "spend",
    "currency",
    "conversions",
    "conversion_value",
    "video_views",
    "video_p25",
    "video_p50",
    "video_p75",
    "video_p100",
)
TEXT_COLUMNS = ("account_id", "campaign_id", "campaign_name", "ad_id", "ad_name", "currency")
NUMERIC_COLUMNS = tuple(c for c in UNIFIED_COLUMNS if c not in (*TEXT_COLUMNS, "date", "platform"))
DEFAULT_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    "%Y%m%d",
    "%Y年%m月%d日",
    "%Y-%m-%d %H:%M:%S",
    "%b %d, %Y",
    "%a, %b %d, %Y",
    "%d %b %Y",
    "%m/%d/%Y",
)
NULL_TOKENS = {"", "-", "--", "—", "n/a", "na", "null", "none", " --"}
TOTAL_PREFIXES = ("total", "合計", "総計", "summary")
_CURRENCY_SUFFIX = re.compile(r"^(.*?)\s*\(\s*([A-Za-z]{3})\s*\)\s*$")
_NUMBER_JUNK = re.compile(r"[,\s¥$€£₩]")


class MappingError(ValueError):
    pass


class PlatformMapping(BaseModel):
    platform: str
    columns: dict[str, list[str]]
    #: segment dimension (adperf.engine.DIMENSIONS, or an x_ name) -> header aliases
    dimensions: dict[str, list[str]] = Field(default_factory=dict)
    default_currency: str | None = None
    percent_of_views: list[str] = Field(default_factory=list)
    date_formats: list[str] = Field(default_factory=lambda: list(DEFAULT_DATE_FORMATS))

    def model_post_init(self, _: Any) -> None:
        from adperf.engine import Breakdown

        unknown = set(self.columns) - set(UNIFIED_COLUMNS)
        if unknown:
            raise MappingError(f"{self.platform}: unknown target columns {sorted(unknown)}")
        try:
            Breakdown.parse("+".join(self.dimensions))
        except ValueError as exc:
            raise MappingError(f"{self.platform}: {exc}") from exc

    def with_dimensions(self, extra: dict[str, str]) -> PlatformMapping:
        """A copy where each `name=Header` alias comes first for its dimension."""
        dims = {k: list(v) for k, v in self.dimensions.items()}
        for raw_name, header in extra.items():
            name = raw_name.strip().casefold()
            dims[name] = [header, *(a for a in dims.get(name, []) if a != header)]
        return PlatformMapping(**{**self.model_dump(), "dimensions": dims})


def normalise_header(text: str) -> tuple[str, str | None]:
    """Return (normalised header, currency code if the header carried one)."""
    text = unicodedata.normalize("NFKC", str(text)).strip().strip('"')
    currency = None
    m = _CURRENCY_SUFFIX.match(text)
    if m:
        text, currency = m.group(1), m.group(2).upper()
    return re.sub(r"\s+", " ", text).casefold(), currency


def _read_yaml(name: str) -> dict[str, Any]:
    ref = resources.files("adperf.mappings") / f"{name}.yaml"
    return yaml.safe_load(ref.read_text(encoding="utf-8"))


def load_mapping(platform: str, path: Path | None = None) -> PlatformMapping:
    """Load a built-in mapping, or a custom YAML file if `path` is given.

    "generic" merges its own aliases (the unified column names) with every platform's.
    """
    if path is not None:
        return PlatformMapping(**yaml.safe_load(path.read_text(encoding="utf-8")))
    if platform not in PLATFORMS:
        raise MappingError(f"unknown platform {platform!r}; choose from {PLATFORMS}")
    data = _read_yaml(platform)
    if platform == "generic":
        merged: dict[str, list[str]] = {k: list(v) for k, v in data["columns"].items()}
        for other in PLATFORMS[:-1]:
            for target, aliases in _read_yaml(other)["columns"].items():
                merged.setdefault(target, []).extend(a for a in aliases if a not in merged[target])
        data["columns"] = merged
        dims: dict[str, list[str]] = {k: list(v) for k, v in data.get("dimensions", {}).items()}
        for other in PLATFORMS[:-1]:
            for dim, aliases in _read_yaml(other).get("dimensions", {}).items():
                dims.setdefault(dim, []).extend(a for a in aliases if a not in dims[dim])
        data["dimensions"] = dims
    return PlatformMapping(**data)


def _decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for encoding in ("utf-8-sig", "cp932"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def _rows(text: str) -> list[list[str]]:
    sample = "\n".join(text.splitlines()[:20])
    delim = "\t" if sample.count("\t") > sample.count(",") else ","
    return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]


@dataclass
class HeaderMatch:
    row_index: int
    columns: dict[str, int]  # unified column -> source column index
    currencies: dict[str, str] = field(default_factory=dict)  # unified column -> currency
    dimensions: dict[str, int] = field(default_factory=dict)  # dimension -> column index


def match_header(rows: list[list[str]], mapping: PlatformMapping, scan: int = 15) -> HeaderMatch:
    """Find the header row (exports often start with report titles) and map its columns."""
    # alias -> (target, rank); a lower rank wins when several columns match one target,
    # e.g. Meta's "Day" beats "Reporting starts" and "Link clicks" beats "Clicks (all)".
    lookup: dict[str, tuple[str, int]] = {}
    for target, aliases in mapping.columns.items():
        for rank, alias in enumerate(aliases):
            lookup.setdefault(normalise_header(alias)[0], (target, rank))
    best: HeaderMatch | None = None
    for i, row in enumerate(rows[:scan]):
        chosen: dict[str, tuple[int, int, str | None]] = {}  # target -> (rank, index, currency)
        for j, cell in enumerate(row):
            key, currency = normalise_header(cell)
            if key not in lookup:
                continue
            target, rank = lookup[key]
            if target not in chosen or rank < chosen[target][0]:
                chosen[target] = (rank, j, currency)
        cols = {t: j for t, (_, j, _) in chosen.items()}
        currencies = {t: c for t, (_, _, c) in chosen.items() if c}
        if len(cols) >= 2 and (best is None or len(cols) > len(best.columns)):
            best = HeaderMatch(i, cols, currencies)
    if best is None:
        raise MappingError(f"no header row matched the {mapping.platform} mapping")
    if "date" not in best.columns:
        raise MappingError("export has no recognisable date column; export with a daily breakdown")
    taken = set(best.columns.values())
    for dim, aliases in mapping.dimensions.items():
        wanted = [normalise_header(a)[0] for a in aliases]
        cells = [normalise_header(c)[0] for c in rows[best.row_index]]
        for alias in wanted:
            hit = next((j for j, c in enumerate(cells) if c == alias and j not in taken), None)
            if hit is not None:
                best.dimensions[dim] = hit
                taken.add(hit)
                break
    return best


def parse_number(value: object) -> float | None:
    text = unicodedata.normalize("NFKC", str(value)).strip()
    if text.casefold() in NULL_TOKENS:
        return None
    text = _NUMBER_JUNK.sub("", text).rstrip("%")
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    try:
        return float(text)
    except ValueError:
        return None


def parse_dates(values: pd.Series, formats: list[str]) -> pd.Series:
    text = values.map(lambda v: unicodedata.normalize("NFKC", str(v)).strip())
    out = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    for fmt in formats:
        missing = out.isna()
        if not missing.any():
            break
        out[missing] = pd.to_datetime(text[missing], format=fmt, errors="coerce")
    return out.dt.date


def normalise_value(value: object) -> str:
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


@dataclass
class MappedExport:
    frame: pd.DataFrame  # UNIFIED_COLUMNS, then one column per matched dimension
    matched: dict[str, str]  # unified column or dimension -> original header
    dropped_rows: int  # total/summary rows and rows without a parseable date
    dimensions: tuple[str, ...] = ()
    unparsed: dict[str, tuple[int, str]] = field(default_factory=dict)  # col -> (n, example)
    unmatched: pd.DataFrame = field(default_factory=pd.DataFrame)  # other columns, by header


def map_export(
    raw: bytes,
    platform: str,
    *,
    currency: str | None = None,
    mapping: PlatformMapping | None = None,
) -> MappedExport:
    """Turn a platform export (bytes) into a frame with exactly UNIFIED_COLUMNS."""
    mapping = mapping or load_mapping(platform)
    rows = _rows(_decode(raw))
    header = match_header(rows, mapping)
    body = [r for r in rows[header.row_index + 1 :] if any(c.strip() for c in r)]
    width = max(header.columns.values()) + 1
    body = [r + [""] * (width - len(r)) for r in body]

    frame = pd.DataFrame({t: [r[j] for r in body] for t, j in header.columns.items()})
    head = rows[header.row_index]
    used = {*header.columns.values(), *header.dimensions.values()}
    others = {
        head[j]: [r[j] if j < len(r) else "" for r in body]
        for j in range(len(head))
        if j not in used and head[j].strip()
    }
    dims = {d: [normalise_value(r[j]) for r in body] for d, j in header.dimensions.items()}
    first_cells = pd.Series([unicodedata.normalize("NFKC", r[0]).strip().casefold() for r in body])
    is_total = first_cells.str.startswith(TOTAL_PREFIXES) if len(body) else first_cells
    keep = ~is_total.to_numpy()
    frame = frame[keep].reset_index(drop=True)
    others_frame = pd.DataFrame(others).loc[keep].reset_index(drop=True) if others else None

    out = pd.DataFrame(index=frame.index)
    out["date"] = parse_dates(frame["date"], mapping.date_formats)
    out["platform"] = mapping.platform
    for col in TEXT_COLUMNS:
        if col in frame:
            cleaned = frame[col].map(lambda v: unicodedata.normalize("NFKC", v).strip())
            out[col] = cleaned.where(~cleaned.str.casefold().isin(NULL_TOKENS), None)
        else:
            out[col] = None
    unparsed: dict[str, tuple[int, str]] = {}
    for col in NUMERIC_COLUMNS:
        out[col] = frame[col].map(parse_number).astype("float64") if col in frame else float("nan")
        if col in frame:
            blank = frame[col].map(lambda v: normalise_value(v) in NULL_TOKENS)
            bad = out[col].isna() & ~blank
            if bad.any():
                unparsed[col] = (int(bad.sum()), str(frame[col][bad].iloc[0]))
    if "video_views" in frame:
        for col in mapping.percent_of_views:
            out[col] = (out[col] / 100.0 * out["video_views"]).round()

    header_currency = header.currencies.get("spend") or header.currencies.get("conversion_value")
    fallback = header_currency or currency or mapping.default_currency
    if fallback:
        out["currency"] = out["currency"].fillna(fallback)
    out["currency"] = out["currency"].map(lambda c: c.upper() if isinstance(c, str) else c)

    for dim, values in dims.items():
        out[dim] = pd.Series(values)[keep].reset_index(drop=True)
    dated = out["date"].notna().to_numpy()
    out = out[dated].reset_index(drop=True)
    matched = {t: head[j] for t, j in header.columns.items()}
    matched.update({d: head[j] for d, j in header.dimensions.items()})
    dim_names = tuple(sorted(dims))
    return MappedExport(
        out[[*UNIFIED_COLUMNS, *dim_names]],
        matched,
        len(body) - len(out),
        dim_names,
        {head[header.columns[c]]: v for c, v in unparsed.items()},
        others_frame[dated].reset_index(drop=True) if others_frame is not None else pd.DataFrame(),
    )
