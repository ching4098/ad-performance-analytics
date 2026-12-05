from __future__ import annotations

import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from adperf.analysis.uplift_qini import (
    NumpyLogit,
    evaluate_uplift,
    qini_area,
    qini_coefficient,
    qini_curve,
    s_learner_uplift,
    two_model_uplift,
)
from tests.conftest import FIXTURES

Y = np.array([1, 0, 1, 0, 1, 0])
T = np.array([1, 1, 0, 0, 1, 0])
SCORE = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])


def _qini_point(treated_n: int, treated_resp: int, control_n: int, control_resp: int) -> float:
    return treated_resp - (control_resp * treated_n / control_n if control_n else 0)


def test_qini_curve_hand_computed():
    x, q = qini_curve(Y, T, SCORE)
    assert x.tolist() == [0, 1, 2, 3, 4, 5, 6]
    by_hand = [
        0,
        _qini_point(1, 1, 0, 0),
        _qini_point(2, 1, 0, 0),
        _qini_point(2, 1, 1, 1),
        _qini_point(2, 1, 2, 1),
        _qini_point(3, 2, 2, 1),
        _qini_point(3, 2, 3, 1),
    ]
    assert by_hand == [0, 1, 1, -1, 0, 0.5, 1]
    assert q.tolist() == pytest.approx(by_hand)


def test_qini_coefficient_hand_computed():
    model_trapezoids = 0.5 + 1 + 0 - 0.5 + 0.25 + 0.75
    random_line = 6 * 1 / 2
    perfect_trapezoids_over_tied_groups = 2 + 6 + 1.5
    assert qini_area(Y, T, SCORE) == pytest.approx(model_trapezoids - random_line)
    assert qini_area(Y, T, SCORE) == pytest.approx(-1.0)
    perfect_area = perfect_trapezoids_over_tied_groups - random_line
    assert qini_coefficient(Y, T, SCORE) == pytest.approx(-1.0 / perfect_area)
    assert qini_coefficient(Y, T, SCORE) == pytest.approx(-1.0 / 6.5)


def test_qini_reference_points():
    assert qini_coefficient(Y, T, Y * T - Y * (1 - T)) == pytest.approx(1.0)
    all_tied = np.zeros(6)
    assert qini_coefficient(Y, T, all_tied) == pytest.approx(0.0), "all tied is the random line"


def test_numpy_logit_recovers_coefficients():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(5000, 2))
    y = (rng.random(5000) < 1 / (1 + np.exp(-(0.5 + 2 * X[:, 0] - X[:, 1])))).astype(float)
    coef = NumpyLogit(l2=1e-6).fit(X, y).coef_
    assert coef == pytest.approx([0.5, 2.0, -1.0], abs=0.15)


def _synthetic_uplift(n=4000, seed=3):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, 1))
    t = rng.integers(0, 2, n)
    p = 0.2 + t * np.where(x[:, 0] > 0, 0.3, 0.0)
    return x, (rng.random(n) < p).astype(float), t


@pytest.mark.parametrize("learner", [two_model_uplift, s_learner_uplift])
def test_learners_rank_responsive_units_first(learner):
    x, y, t = _synthetic_uplift()
    uplift = learner(x, y, t, np.array([[-2.0], [2.0]]))
    assert uplift[1] > uplift[0] + 0.1


def test_evaluate_uplift_on_fixture():
    df = pd.read_csv(FIXTURES / "uplift_hillstrom.csv")
    df["treatment"] = (df["segment"] != "No E-Mail").astype(int)
    features = ["recency", "history", "mens", "newbie", "channel", "zip_code"]
    for method in ("two_model", "s_learner"):
        r = evaluate_uplift(df, features=features, outcome_col="visit", method=method, seed=1)
        assert r.n_train + r.n_test == len(df)
        assert r.qini > 0.1, "the fixture has a real effect for recent customers"
        assert r.ate_test > 0


def test_ctr_baseline_on_fixture():
    pytest.importorskip("sklearn")
    from adperf.analysis.ctr_baseline import run_on_frame

    with zipfile.ZipFile(FIXTURES / "Avazu_x1.zip") as zf:
        frames = [
            pd.read_csv(io.BytesIO(zf.read(f"Avazu_x1/{s}.csv")), dtype=str).assign(split=s)
            for s in ("train", "valid", "test")
        ]
    df = pd.concat(frames, ignore_index=True)
    r = run_on_frame(df, split_col="split", n_features=2**12)
    assert r.n_test == 80 and r.n_train == 320
    assert r.auc > 0.6
    assert 0 < r.logloss < 1


def test_ctr_baseline_on_warehouse(settings, warehouse, make_client):
    pytest.importorskip("sklearn")
    import httpx

    from adperf.analysis.ctr_baseline import run_on_warehouse
    from adperf.build import run_build
    from adperf.sources.base import get_source

    handler = lambda r: httpx.Response(200, content=(FIXTURES / "Avazu_x1.zip").read_bytes())  # noqa: E731
    src = get_source(
        "hf_reczoo", datasets="avazu_x1", settings=settings, client=make_client(handler)
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    run_build(warehouse)
    r = run_on_warehouse(warehouse, "avazu_x1", n_features=2**12)
    assert r.n_test == 80 and r.auc > 0.6
