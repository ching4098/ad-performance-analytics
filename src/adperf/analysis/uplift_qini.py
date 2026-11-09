"""Uplift modelling baselines and Qini evaluation, in plain numpy.

Learners:
- two-model (T-learner): separate outcome models for treated and control, uplift = p1 - p0;
- S-learner: one model on [X, t, X*t], uplift = f(X, 1) - f(X, 0).

The default base model is an L2-regularised logistic regression (binary outcomes) or ridge
regression (continuous outcomes) fitted here with Newton steps, so nothing beyond numpy
is required. Pass `model_factory` to use any estimator with fit/predict(_proba).

Qini curve: rank units by predicted uplift, and at each cutoff k compute
    Q(k) = Y_t(k) - Y_c(k) * N_t(k) / N_c(k)
where Y and N are cumulative outcome sums and counts in the treated (t) and control (c)
groups. Units with tied scores enter together. The Qini coefficient is the area between
the model's curve and the straight random-targeting line, divided by the same area for
the perfect ordering (as scikit-uplift's `qini_auc_score` with negative_effect=True).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import numpy as np
import pandas as pd

Array = np.ndarray


def _trapezoid(x: Array, y: Array) -> float:
    return float(np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]) / 2.0))


def qini_curve(y: Array, t: Array, score: Array) -> tuple[Array, Array]:
    """Points (n targeted, Qini value) of the Qini curve, starting at (0, 0)."""
    y, t, score = (np.asarray(a, dtype=float) for a in (y, t, score))
    if not (len(y) == len(t) == len(score)):
        raise ValueError("y, t and score must have the same length")
    order = np.argsort(-score, kind="mergesort")
    y, t, score = y[order], t[order], score[order]
    cut = np.r_[np.where(np.diff(score))[0], len(score) - 1]
    n_t = np.cumsum(t)[cut]
    n_c = (cut + 1) - n_t
    y_t = np.cumsum(y * t)[cut]
    y_c = np.cumsum(y * (1 - t))[cut]
    ratio = np.divide(n_t, n_c, out=np.zeros_like(n_t), where=n_c > 0)
    q = y_t - y_c * ratio
    return np.r_[0.0, cut + 1.0], np.r_[0.0, q]


def qini_area(y: Array, t: Array, score: Array) -> float:
    """Area between the Qini curve and the random-targeting line."""
    x, q = qini_curve(y, t, score)
    return _trapezoid(x, q) - x[-1] * q[-1] / 2.0


def perfect_score(y: Array, t: Array) -> Array:
    """Ordering for the optimum curve: treated responders first, control responders last."""
    y, t = np.asarray(y, dtype=float), np.asarray(t, dtype=float)
    return y * t - y * (1 - t)


def qini_coefficient(y: Array, t: Array, score: Array) -> float:
    """Normalised Qini: 1 for the perfect ordering, 0 for random targeting."""
    best = qini_area(y, t, perfect_score(y, t))
    if best == 0:
        return 0.0
    return qini_area(y, t, score) / best


class Model(Protocol):
    def fit(self, X: Array, y: Array) -> Any: ...


class NumpyLogit:
    """L2-regularised logistic regression fitted by Newton-Raphson (IRLS)."""

    def __init__(self, l2: float = 1.0, max_iter: int = 50, tol: float = 1e-8) -> None:
        self.l2, self.max_iter, self.tol = l2, max_iter, tol
        self.coef_: Array | None = None

    def fit(self, X: Array, y: Array) -> NumpyLogit:
        Xb = np.c_[np.ones(len(X)), X]
        w = np.zeros(Xb.shape[1])
        penalty = self.l2 * np.eye(Xb.shape[1])
        penalty[0, 0] = 0.0  # no penalty on the intercept
        for _ in range(self.max_iter):
            p = 1.0 / (1.0 + np.exp(-np.clip(Xb @ w, -35, 35)))
            grad = Xb.T @ (p - y) + penalty @ w
            hess = (Xb * (p * (1 - p))[:, None]).T @ Xb + penalty
            step = np.linalg.solve(hess + 1e-9 * np.eye(len(w)), grad)
            w -= step
            if np.max(np.abs(step)) < self.tol:
                break
        self.coef_ = w
        return self

    def predict_proba(self, X: Array) -> Array:
        assert self.coef_ is not None, "fit first"
        p = 1.0 / (1.0 + np.exp(-np.clip(np.c_[np.ones(len(X)), X] @ self.coef_, -35, 35)))
        return np.c_[1 - p, p]


class NumpyRidge:
    """Ridge regression (closed form) for continuous outcomes such as spend."""

    def __init__(self, l2: float = 1.0) -> None:
        self.l2 = l2
        self.coef_: Array | None = None

    def fit(self, X: Array, y: Array) -> NumpyRidge:
        Xb = np.c_[np.ones(len(X)), X]
        penalty = self.l2 * np.eye(Xb.shape[1])
        penalty[0, 0] = 0.0
        self.coef_ = np.linalg.solve(Xb.T @ Xb + penalty, Xb.T @ y)
        return self

    def predict(self, X: Array) -> Array:
        assert self.coef_ is not None, "fit first"
        return np.c_[np.ones(len(X)), X] @ self.coef_


def _is_binary(y: Array) -> bool:
    return bool(np.isin(np.unique(y), [0, 1]).all())


def _default_factory(y: Array) -> Callable[[], Model]:
    return NumpyLogit if _is_binary(y) else NumpyRidge


def _predict(model: Any, X: Array) -> Array:
    if hasattr(model, "predict_proba"):
        return np.asarray(model.predict_proba(X))[:, 1]
    return np.asarray(model.predict(X))


def two_model_uplift(
    X: Array, y: Array, t: Array, X_eval: Array, model_factory: Callable[[], Model] | None = None
) -> Array:
    factory = model_factory or _default_factory(y)
    treated, control = t == 1, t == 0
    m1 = factory().fit(X[treated], y[treated])
    m0 = factory().fit(X[control], y[control])
    return _predict(m1, X_eval) - _predict(m0, X_eval)


def s_learner_uplift(
    X: Array, y: Array, t: Array, X_eval: Array, model_factory: Callable[[], Model] | None = None
) -> Array:
    factory = model_factory or _default_factory(y)

    def design(features: Array, treat: Array) -> Array:
        return np.c_[features, treat, features * treat[:, None]]

    model = factory().fit(design(X, t.astype(float)), y)
    ones, zeros = np.ones(len(X_eval)), np.zeros(len(X_eval))
    return _predict(model, design(X_eval, ones)) - _predict(model, design(X_eval, zeros))


def design_matrix(df: pd.DataFrame, features: list[str], max_levels: int = 50) -> Array:
    """One-hot encode text columns (dropping ones with > max_levels values), standardise all."""
    keep = [
        c
        for c in features
        if pd.api.types.is_numeric_dtype(df[c]) or df[c].nunique(dropna=True) <= max_levels
    ]
    frame = pd.get_dummies(df[keep], drop_first=True, dtype=float).astype(float)
    frame = frame.fillna(frame.mean())
    std = frame.std(ddof=0).replace(0, 1.0)
    return ((frame - frame.mean()) / std).to_numpy()


@dataclass(frozen=True)
class UpliftResult:
    method: str
    qini: float
    qini_area: float
    n_train: int
    n_test: int
    ate_test: float  # observed treated-minus-control mean outcome on the test split


def evaluate_uplift(
    df: pd.DataFrame,
    *,
    features: list[str],
    treatment_col: str = "treatment",
    outcome_col: str = "outcome",
    method: Literal["two_model", "s_learner"] = "two_model",
    test_frac: float = 0.3,
    seed: int = 0,
    model_factory: Callable[[], Model] | None = None,
) -> UpliftResult:
    X = design_matrix(df, features)
    y = df[outcome_col].to_numpy(dtype=float)
    t = df[treatment_col].to_numpy(dtype=int)
    rng = np.random.default_rng(seed)
    test = rng.random(len(df)) < test_frac
    learner = two_model_uplift if method == "two_model" else s_learner_uplift
    score = learner(X[~test], y[~test], t[~test], X[test], model_factory)
    y_te, t_te = y[test], t[test]
    ate = float(y_te[t_te == 1].mean() - y_te[t_te == 0].mean())
    return UpliftResult(
        method=method,
        qini=qini_coefficient(y_te, t_te, score),
        qini_area=qini_area(y_te, t_te, score),
        n_train=int((~test).sum()),
        n_test=int(test.sum()),
        ate_test=ate,
    )


ID_COLUMNS = ("dataset", "unit_id", "treatment_arm", "treatment")


def load_uplift_frame(
    con: Any, dataset: str, outcome: str, *, limit: int = 200_000, seed: int = 0
) -> tuple[pd.DataFrame, list[str]]:
    """Read `staging.stg_uplift_<dataset>` and return (frame, feature columns)."""
    if not dataset.isidentifier():
        raise ValueError(f"bad dataset name {dataset!r}")
    outcomes = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT outcome_name FROM marts.fct_uplift WHERE dataset = ?", [dataset]
        ).fetchall()
    ]
    if outcome not in outcomes:
        raise ValueError(f"{dataset} outcomes are {outcomes}; got {outcome!r}")
    df = con.execute(
        f"SELECT * FROM staging.stg_uplift_{dataset} "
        f"USING SAMPLE reservoir({int(limit)} ROWS) REPEATABLE ({int(seed)})"
    ).df()
    features = [
        c for c in df.columns if c not in (*ID_COLUMNS, *outcomes) and not c.startswith("_")
    ]
    return df, features
