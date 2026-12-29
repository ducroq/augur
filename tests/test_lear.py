"""Tests for ml/shadow/lear.py (EXP-050)."""
import numpy as np
import pytest

from ml.shadow import lear


@pytest.mark.parametrize("scaler", [lear.RobustAsinh])
def test_robust_asinh_round_trips_and_uses_mad(scaler):
    x = np.array([[1.0, 5.0], [2.0, 5.0], [4.0, 5.0], [100.0, 5.0], [-3.0, 5.0]])
    s = scaler().fit(x)
    assert s.median.tolist() == [2.0, 5.0] and s.scale.tolist() == [2 * 1.4826, 1.0]
    np.testing.assert_allclose(s.inverse(s.transform(x)), x)
    assert (s.transform(x)[:, 1] == 0).all()


def test_standard_handles_a_constant_column():
    x = np.array([[1.0, 3.0], [3.0, 3.0]])
    assert lear.Standard().fit(x).transform(x).tolist() == [[-1.0, 0.0], [1.0, 0.0]]


@pytest.mark.parametrize("n", [49, 400])            # fewer and more days than inputs
def test_recovers_a_sparse_signal(n):
    rng = np.random.default_rng(1)
    x = rng.normal(size=(n + 200, 105))
    y = 2 * x[:, 3] - x[:, 40] + 0.1 * rng.normal(size=n + 200)
    got = np.array([lear.fit_predict(x[:n], y[:n], row) for row in x[n:n + 20]])
    assert np.abs(got - y[n:n + 20]).mean() < 0.5 * np.abs(y[n:n + 20]).mean()


def test_a_constant_target_is_returned():
    x = np.random.default_rng(0).normal(size=(30, 5))
    assert lear.fit_predict(x, np.zeros(30), x[0]) == 0
