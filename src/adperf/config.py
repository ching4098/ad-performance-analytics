from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from adperf import __version__


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ADPERF_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    data_dir: Path = Path("data")
    warehouse_path: Path | None = None
    ledger_path: Path | None = None
    service_dir: Path | None = None
    service_idle_seconds: float = Field(600.0, gt=0)
    service_origins: list[str] = Field(default_factory=list)
    contact: str = "unset@example.invalid"
    user_agent: str | None = None
    rate_limit_per_sec: float = Field(1.0, gt=0)
    rate_limit_burst: int = Field(1, ge=1)
    http_timeout: float = 60.0
    max_retries: int = Field(4, ge=0)
    backoff_base: float = 1.0
    backoff_max: float = 60.0
    cache_ttl_hours: float = 24.0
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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
