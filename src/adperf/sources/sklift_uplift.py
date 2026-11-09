"""Uplift datasets (Hillstrom, Lenta, X5 RetailHero, MegaFon) via scikit-uplift's fetchers."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

import pandas as pd

from adperf.sources.base import Capability, Route, Source, SourceError, register

DATASETS = ("hillstrom", "lenta", "x5", "megafon")


def _sklift_datasets() -> Any:
    try:
        return importlib.import_module("sklift.datasets")
    except ImportError as exc:
        raise SourceError(
            "sklift_uplift needs scikit-uplift: pip install 'adperf[models]'"
        ) from exc


def _write(df: pd.DataFrame, path: Path) -> Path:
    df.to_parquet(path, index=False)
    return path


@register
class SkliftUplift(Source):
    name = "sklift_uplift"
    licence = "Per dataset: Hillstrom (MineThatData), Lenta/X5/MegaFon (competition data)"
    capabilities = frozenset({Capability.CONVERSION_ATTRIBUTION, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "Randomised treatment/control datasets for uplift (incrementality) modelling."

    def __init__(
        self, *, datasets: str = ",".join(DATASETS), x5_purchases: str = "false", **kw: Any
    ) -> None:
        super().__init__(**kw)
        self.datasets = [d.strip().lower() for d in datasets.split(",") if d.strip()]
        unknown = set(self.datasets) - set(DATASETS)
        if unknown:
            raise SourceError(f"unknown uplift datasets {sorted(unknown)}; use {list(DATASETS)}")
        self.x5_purchases = x5_purchases.lower() in ("1", "true", "yes")

    def fetch(self, dest_dir: Path) -> list[Path]:
        ds = _sklift_datasets()
        dest_dir.mkdir(parents=True, exist_ok=True)
        # sklift keeps its own download cache; share it across dated landings.
        home = str(self.settings.cache_dir / "sklift")
        out: list[Path] = []
        for key in self.datasets:
            out.extend(getattr(self, f"_fetch_{key}")(ds, home, dest_dir))
        return out

    @staticmethod
    def _frame(bunch: Any, target_cols: list[str] | None = None) -> pd.DataFrame:
        df = bunch.data.copy()
        target = bunch.target
        if isinstance(target, pd.DataFrame):
            for col in target.columns:
                df[col] = target[col].to_numpy()
        else:
            df[target_cols[0] if target_cols else bunch.target_name] = target.to_numpy()
        df[bunch.treatment_name] = bunch.treatment.to_numpy()
        df.insert(0, "row_id", range(len(df)))
        return df

    def _fetch_hillstrom(self, ds: Any, home: str, dest: Path) -> list[Path]:
        bunch = ds.fetch_hillstrom(target_col="all", data_home=home)
        return [_write(self._frame(bunch), dest / "uplift_hillstrom.parquet")]

    def _fetch_lenta(self, ds: Any, home: str, dest: Path) -> list[Path]:
        bunch = ds.fetch_lenta(data_home=home)
        return [_write(self._frame(bunch), dest / "uplift_lenta.parquet")]

    def _fetch_megafon(self, ds: Any, home: str, dest: Path) -> list[Path]:
        bunch = ds.fetch_megafon(data_home=home)
        return [_write(self._frame(bunch), dest / "uplift_megafon.parquet")]

    def _fetch_x5(self, ds: Any, home: str, dest: Path) -> list[Path]:
        # fetch_x5 always downloads purchases (several GB); we only land it on request.
        bunch = ds.fetch_x5(data_home=home)
        train = bunch.data.train.copy()
        train["target"] = bunch.target.to_numpy()
        train["treatment_flg"] = bunch.treatment.to_numpy()
        out = [
            _write(train, dest / "uplift_x5_train.parquet"),
            _write(bunch.data.clients, dest / "uplift_x5_clients.parquet"),
        ]
        if self.x5_purchases:
            out.append(_write(bunch.data.purchases, dest / "uplift_x5_purchases.parquet"))
        return out
