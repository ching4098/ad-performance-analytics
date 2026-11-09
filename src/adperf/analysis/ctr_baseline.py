"""Logistic-regression CTR baseline with the hashing trick (needs `adperf[models]`).

Every feature becomes a "field=value" token, hashed into a fixed-width sparse vector.
That is the standard Avazu/Criteo baseline; AUC around 0.72-0.76 on Avazu is typical.
"""

from __future__ import annotations

import importlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from adperf.sources.base import SourceError

LABEL_CANDIDATES = ("label", "click", "clk")


@dataclass(frozen=True)
class CtrBaselineResult:
    auc: float
    logloss: float
    base_rate: float
    n_train: int
    n_test: int
    n_features: int


def _sklearn() -> tuple[Any, Any, Any]:
    try:
        fe = importlib.import_module("sklearn.feature_extraction")
        lm = importlib.import_module("sklearn.linear_model")
        metrics = importlib.import_module("sklearn.metrics")
    except ImportError as exc:
        raise SourceError(
            "the CTR baseline needs scikit-learn: pip install 'adperf[models]'"
        ) from exc
    return fe, lm, metrics


def frame_tokens(df: pd.DataFrame, exclude: Iterable[str]) -> list[list[str]]:
    cols = [c for c in df.columns if c not in set(exclude) and not c.startswith("_")]
    values = df[cols].astype(str).to_numpy()
    return [[f"{c}={v}" for c, v in zip(cols, row, strict=True)] for row in values]


def map_tokens(features: Iterable[Mapping[str, Any]]) -> list[list[str]]:
    return [[f"{k}={v}" for k, v in m.items()] for m in features]


def fit_evaluate(
    tokens: list[list[str]],
    y: np.ndarray,
    test_mask: np.ndarray,
    *,
    n_features: int = 2**20,
    C: float = 1.0,
) -> CtrBaselineResult:
    fe, lm, metrics = _sklearn()
    hasher = fe.FeatureHasher(n_features=n_features, input_type="string", alternate_sign=False)
    X = hasher.transform(tokens).tocsr()
    train = ~test_mask
    if len(np.unique(y[train])) < 2 or len(np.unique(y[test_mask])) < 2:
        raise ValueError("train and test splits both need clicks and non-clicks")
    model = lm.LogisticRegression(C=C, max_iter=1000)
    model.fit(X[train], y[train])
    p = model.predict_proba(X[test_mask])[:, 1]
    return CtrBaselineResult(
        auc=float(metrics.roc_auc_score(y[test_mask], p)),
        logloss=float(metrics.log_loss(y[test_mask], p)),
        base_rate=float(y[test_mask].mean()),
        n_train=int(train.sum()),
        n_test=int(test_mask.sum()),
        n_features=n_features,
    )


def _test_mask(splits: pd.Series | None, n: int, test_size: float, seed: int) -> np.ndarray:
    if splits is not None:
        s = splits.astype(str).str.lower()
        for name in ("test", "valid"):
            mask = (s == name).to_numpy()
            if mask.any() and not mask.all():
                return mask
    return np.random.default_rng(seed).random(n) < test_size


def run_on_frame(
    df: pd.DataFrame,
    *,
    label_col: str | None = None,
    split_col: str | None = None,
    test_size: float = 0.2,
    seed: int = 0,
    **kw: Any,
) -> CtrBaselineResult:
    """Baseline on a flat frame (one column per field), e.g. an Avazu CSV."""
    label_col = label_col or next((c for c in LABEL_CANDIDATES if c in df.columns), None)
    if label_col is None:
        raise ValueError(f"no label column; expected one of {LABEL_CANDIDATES}")
    y = df[label_col].astype(int).to_numpy()
    exclude = {label_col, *([split_col] if split_col else [])}
    mask = _test_mask(df[split_col] if split_col else None, len(df), test_size, seed)
    return fit_evaluate(frame_tokens(df, exclude), y, mask, **kw)


def run_on_warehouse(
    con: duckdb.DuckDBPyConnection,
    dataset: str,
    *,
    limit: int = 500_000,
    test_size: float = 0.2,
    seed: int = 0,
    **kw: Any,
) -> CtrBaselineResult:
    """Baseline on `marts.fct_ctr_events` rows for one dataset (a reservoir sample)."""
    # USING SAMPLE applies before WHERE, so filter in a subquery first.
    rows = con.execute(
        "SELECT label, split, features FROM ("
        "  SELECT * FROM marts.fct_ctr_events WHERE dataset = ?"
        f") USING SAMPLE reservoir({int(limit)} ROWS) REPEATABLE ({int(seed)})",
        [dataset],
    ).fetchall()
    if not rows:
        raise ValueError(f"no rows for dataset {dataset!r}; run `adperf build` first")
    labels = np.array([r[0] for r in rows], dtype=int)
    splits = pd.Series([r[1] for r in rows])
    mask = _test_mask(splits, len(rows), test_size, seed)
    return fit_evaluate(map_tokens(r[2] for r in rows), labels, mask, **kw)
