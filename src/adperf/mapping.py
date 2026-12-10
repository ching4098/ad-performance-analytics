from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.platforms import PLATFORMS as PLATFORMS

if TYPE_CHECKING:
    import pandas as pd

    from adperf.inputs import Table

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


class PlatformMapping(BaseModel):
    platform: str
    columns: dict[str, list[str]]
    dimensions: dict[str, list[str]] = Field(default_factory=dict)
    default_currency: str | None = None
    percent_of_views: list[str] = Field(default_factory=list)
    date_formats: list[str] = Field(default_factory=lambda: list(DEFAULT_DATE_FORMATS))

    def model_post_init(self, _: Any) -> None:
        from adperf.engine import Breakdown

        unknown = set(self.columns) - set(UNIFIED_COLUMNS)
        if unknown:
            raise ValueError(f"unknown target columns {sorted(unknown)}")
        Breakdown.parse("+".join(self.dimensions))

    def with_dimensions(self, extra: dict[str, str]) -> PlatformMapping:
        dims = {k: list(v) for k, v in self.dimensions.items()}
        for raw_name, header in extra.items():
            name = raw_name.strip().casefold()
            dims[name] = [header, *(a for a in dims.get(name, []) if a != header)]
        try:
            return PlatformMapping(**{**self.model_dump(), "dimensions": dims})
        except ValidationError as exc:
            raise Refusal(Code.bad_text, _first_error(exc), field="dimensions") from None


def normalise_header(text: str) -> tuple[str, str | None]:
    text = unicodedata.normalize("NFKC", str(text)).strip().strip('"')
    currency = None
    m = _CURRENCY_SUFFIX.match(text)
    if m:
        text, currency = m.group(1), m.group(2).upper()
    return re.sub(r"\s+", " ", text).casefold(), currency


def _read_yaml(name: str) -> dict[str, Any]:
    ref = resources.files("adperf.mappings") / f"{name}.yaml"
    return yaml.safe_load(ref.read_text(encoding="utf-8"))


def _first_error(exc: ValidationError) -> str:
    first = exc.errors()[0]
    where = ".".join(str(part) for part in first["loc"])
    message = str(first["msg"]).removeprefix("Value error, ")
    return f"{where}: {message}." if where else f"{message}."


def _mapping_from_file(path: Path) -> PlatformMapping:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise Refusal(
            Code.unreadable_file,
            f"The mapping file {path.name} could not be read as YAML ({type(exc).__name__}).",
            field="mapping",
        ) from None
    if not isinstance(data, dict):
        raise Refusal(
            Code.unreadable_file,
            f"The mapping file {path.name} must hold a YAML mapping with a platform and columns.",
            field="mapping",
        )
    try:
        return PlatformMapping(**data)
    except ValidationError as exc:
        raise Refusal(
            Code.unreadable_file,
            f"The mapping file {path.name} is not a valid mapping: {_first_error(exc)}",
            field="mapping",
        ) from None
    except TypeError:
        raise Refusal(
            Code.unreadable_file,
            f"The mapping file {path.name} is not a valid mapping.",
            field="mapping",
        ) from None


def load_mapping(platform: str, path: Path | None = None) -> PlatformMapping:
    if path is not None:
        return _mapping_from_file(path)
    if platform not in PLATFORMS:
        raise Refusal(
            Code.bad_choice,
            f"{platform!r} is not a platform adperf knows. Choose from {', '.join(PLATFORMS)}.",
            field="platform",
        )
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


HEADER_SCAN = 15


def _header_keys(platform: str) -> set[str]:
    data = _read_yaml(platform)
    groups = (*data["columns"].values(), *data.get("dimensions", {}).values())
    return {normalise_header(alias)[0] for group in groups for alias in group}


def _specific_headers(platform: str) -> set[str]:
    return _header_keys(platform) - _header_keys("generic")


def detect_platform(table: Table) -> str:
    cells = {normalise_header(c)[0] for row in table.rows[:HEADER_SCAN] for c in row}
    scores = {p: len(_specific_headers(p) & cells) for p in PLATFORMS if p != "generic"}
    best = max(scores.values())
    leaders = [p for p, n in scores.items() if n == best]
    return leaders[0] if best > 0 and len(leaders) == 1 else "generic"


@dataclass
class HeaderMatch:
    row_index: int
    columns: dict[str, int]
    currencies: dict[str, str] = field(default_factory=dict)
    dimensions: dict[str, int] = field(default_factory=dict)


def match_header(rows: list[list[str]], mapping: PlatformMapping, scan: int = 15) -> HeaderMatch:
    target_and_preference: dict[str, tuple[str, int]] = {}
    for target, aliases in mapping.columns.items():
        for preference, alias in enumerate(aliases):
            target_and_preference.setdefault(normalise_header(alias)[0], (target, preference))
    best: HeaderMatch | None = None
    for i, row in enumerate(rows[:scan]):
        chosen: dict[str, tuple[int, int, str | None]] = {}
        for j, cell in enumerate(row):
            key, currency = normalise_header(cell)
            if key not in target_and_preference:
                continue
            target, preference = target_and_preference[key]
            if target not in chosen or preference < chosen[target][0]:
                chosen[target] = (preference, j, currency)
        cols = {t: j for t, (_, j, _) in chosen.items()}
        currencies = {t: c for t, (_, _, c) in chosen.items() if c}
        if len(cols) >= 2 and (best is None or len(cols) > len(best.columns)):
            best = HeaderMatch(i, cols, currencies)
    if best is None:
        raise Refusal(
            Code.unreadable_file,
            f"No header row with at least two known columns was found in the first {scan} rows "
            f"for the {mapping.platform} mapping. Check the file is an ad platform export, "
            "or map its headers with a mapping file.",
            field="upload",
        )
    if "date" not in best.columns:
        raise Refusal(
            Code.unreadable_file,
            "The export has no recognisable date column. Export it with a daily breakdown.",
            field="upload",
        )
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


MEASURE_TARGETS = ("impressions", "clicks", "spend", "conversions")


@dataclass(frozen=True)
class Coverage:
    platform: str
    measures: dict[str, str]
    matched: int
    total: int


def measure_coverage(table: Table, chosen: set[str]) -> Coverage | None:
    best: Coverage | None = None
    best_key = (0, 0)
    for platform in PLATFORMS[:-1]:
        try:
            header = match_header(table.rows, load_mapping(platform))
        except Refusal:
            continue
        head = table.rows[header.row_index]
        measures = {t: head[j] for t, j in header.columns.items() if t in MEASURE_TARGETS}
        found = Coverage(
            platform,
            measures,
            len({*header.columns.values(), *header.dimensions.values()}),
            sum(1 for cell in head if cell.strip()),
        )
        key = (len(measures.keys() - chosen), found.matched)
        if key > best_key:
            best, best_key = found, key
    return best if best_key[0] else None


def has_known_headers(rows: list[list[str]], mapping: PlatformMapping | None = None) -> bool:
    try:
        match_header(rows, mapping or load_mapping("generic"))
    except Refusal:
        return False
    return True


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
    import pandas as pd

    text = values.map(lambda v: unicodedata.normalize("NFKC", str(v)).strip())
    out = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    for fmt in formats:
        missing = out.isna()
        if not missing.any():
            break
        out[missing] = _parse_each(text[missing], fmt)
    return out.dt.date


def _parse_each(text: pd.Series, fmt: str) -> pd.Series:
    import pandas as pd

    def one(value: str) -> pd.Timestamp:
        try:
            return pd.to_datetime(value, format=fmt, errors="coerce")
        except pd.errors.OutOfBoundsDatetime:
            return pd.NaT

    try:
        parsed = pd.to_datetime(text, format=fmt, errors="coerce")
    except pd.errors.OutOfBoundsDatetime:
        return pd.Series([one(v) for v in text], index=text.index, dtype="datetime64[ns]")
    inside = (parsed >= pd.Timestamp.min.ceil("s")) & (parsed <= pd.Timestamp.max.floor("s"))
    return parsed.where(inside).astype("datetime64[ns]")


def normalise_value(value: object) -> str:
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def _empty_frame() -> pd.DataFrame:
    import pandas as pd

    return pd.DataFrame()


@dataclass
class MappedExport:
    frame: pd.DataFrame
    matched: dict[str, str]
    dropped_rows: int
    dimensions: tuple[str, ...] = ()
    unparsed: dict[str, tuple[int, str]] = field(default_factory=dict)
    unmatched: pd.DataFrame = field(default_factory=_empty_frame)


def map_export(
    table: Table,
    platform: str,
    *,
    currency: str | None = None,
    mapping: PlatformMapping | None = None,
) -> MappedExport:
    import pandas as pd

    mapping = mapping or load_mapping(platform)
    rows = table.rows
    header = match_header(rows, mapping)
    body = [r for r in rows[header.row_index + 1 :] if any(c.strip() for c in r)]
    if not body:
        raise Refusal(
            Code.empty_file,
            "The export has a header row and no data rows.",
            field="upload",
        )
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
            blank = frame[col].map(lambda v: normalise_value(v) in NULL_TOKENS).astype(bool)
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
