from __future__ import annotations

import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from adperf import __version__
from adperf.contract.types import Code
from adperf.errors import Refusal

PREFIX = "ADPERF_"
ORIGIN = r"^[A-Za-z][A-Za-z0-9+.-]*://[^\s/*?#]+$"
ONE_LINE = r"^[^\x00-\x1f\x7f]*$"
WINDOWS_BAD_CHARACTERS = '<>"|?*'
WINDOWS_RESERVED = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{n}" for n in range(1, 10)),
        *(f"LPT{n}" for n in range(1, 10)),
    }
)
FIELD_RULES = {
    "service_idle_seconds": "a number of seconds above 0",
    "service_origins": 'a JSON list of origins such as ["http://localhost:1420"]',
    "contact": "one line of text",
    "user_agent": "one line of text",
    "rate_limit_per_sec": "a number above 0",
    "rate_limit_burst": "a whole number, 1 or more",
    "http_timeout": "a number of seconds above 0",
    "max_retries": "a whole number, 0 or more",
    "backoff_base": "a number of seconds, 0 or more",
    "backoff_max": "a number of seconds, not below ADPERF_BACKOFF_BASE",
    "cache_ttl_hours": "a number of hours, 0 or more",
}
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NotNegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Origin = Annotated[str, Field(pattern=ORIGIN)]
OneLine = Annotated[str, Field(pattern=ONE_LINE)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ADPERF_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    data_dir: Path = Path("data")
    warehouse_path: Path | None = None
    ledger_path: Path | None = None
    service_dir: Path | None = None
    service_idle_seconds: Positive = 600.0
    service_origins: list[Origin] = Field(default_factory=list)
    contact: OneLine = "unset@example.invalid"
    user_agent: OneLine | None = None
    rate_limit_per_sec: Positive = 1.0
    rate_limit_burst: int = Field(1, ge=1)
    http_timeout: Positive = 60.0
    max_retries: int = Field(4, ge=0)
    backoff_base: NotNegative = 1.0
    backoff_max: NotNegative = 60.0
    cache_ttl_hours: NotNegative = 24.0
    hf_token: str | None = None
    gcp_project: str | None = None

    @model_validator(mode="after")
    def _derive(self) -> Settings:
        if self.warehouse_path is None:
            self.warehouse_path = self.data_dir / "warehouse.duckdb"
        if self.ledger_path is None:
            self.ledger_path = self.data_dir / "ledger.duckdb"
        if not self.user_agent:
            self.user_agent = (
                f"adperf/{__version__} (personal non-commercial research; contact: {self.contact})"
            )
        return self

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def warehouse(self) -> Path:
        assert self.warehouse_path is not None
        return self.warehouse_path

    @property
    def ledger(self) -> Path:
        assert self.ledger_path is not None
        return self.ledger_path

    def landing_dir(self, source: str, day: date | None = None) -> Path:
        return self.raw_dir / source / (day or date.today()).isoformat()


def _field_of(error: dict[str, object]) -> str:
    where = error.get("loc")
    if isinstance(where, tuple) and where and isinstance(where[0], str):
        return where[0]
    return ""


def _fields_named(exc: ValueError) -> list[str]:
    if isinstance(exc, ValidationError):
        return list(dict.fromkeys(_field_of(dict(e)) for e in exc.errors()))
    found = re.search(r'field "(\w+)"', str(exc))
    return [found.group(1)] if found else [""]


def _rule_line(field: str) -> str:
    if field == "backoff_max":
        return f"{PREFIX}BACKOFF_MAX must be {FIELD_RULES[field]}."
    if field in FIELD_RULES:
        return f"{PREFIX}{field.upper()} must be {FIELD_RULES[field]}."
    if field:
        return f"{PREFIX}{field.upper()} has a value adperf cannot use."
    return "The settings file .env could not be read as text with `NAME=value` lines."


def _path_problem(path: Path, *, folder: bool) -> str | None:
    if os.name == "nt":
        text = str(path).removeprefix(path.anchor)
        if any(c in text for c in WINDOWS_BAD_CHARACTERS):
            return "has a character Windows does not allow in names"
        for part in path.parts[1:] if path.anchor else path.parts:
            if part.upper().split(".")[0] in WINDOWS_RESERVED:
                return "is a name Windows reserves"
            if part != part.rstrip(" ."):
                return "has a name that ends in a space or a dot"
    for place in (path, *path.parents):
        if not place.exists():
            continue
        if place != path and not place.is_dir():
            return f"is under {place}, which is a file"
        if place == path and folder != place.is_dir():
            return "is a file" if folder else "is a folder"
        return None
    return None


def _problems(settings: Settings) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if settings.backoff_max < settings.backoff_base:
        found.append(("backoff_max", _rule_line("backoff_max")))
    derived = {
        "warehouse_path": settings.data_dir / "warehouse.duckdb",
        "ledger_path": settings.data_dir / "ledger.duckdb",
    }
    wanted = {"data_dir": True, "warehouse_path": False, "ledger_path": False, "service_dir": True}
    for name, folder in wanted.items():
        value = getattr(settings, name)
        if value is None or value == derived.get(name):
            continue
        problem = _path_problem(Path(value), folder=folder)
        if problem:
            kind = "folder" if folder else "file"
            found.append(
                (
                    name,
                    f"{PREFIX}{name.upper()} must be a {kind} path adperf can use, "
                    f"but {value} {problem}.",
                )
            )
    return found


def load_settings() -> Settings:
    try:
        settings = Settings()
    except ValueError as exc:
        fields = _fields_named(exc)
        raise Refusal(
            Code.config_invalid,
            "\n".join(_rule_line(field) for field in fields),
            field=fields[0],
        ) from None
    problems = _problems(settings)
    if problems:
        raise Refusal(
            Code.config_invalid, "\n".join(line for _, line in problems), field=problems[0][0]
        )
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
