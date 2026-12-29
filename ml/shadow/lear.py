"""LEAR: LASSO regressions with AIC-chosen penalty on median/MAD-asinh prices (EXP-050).

The model of Lago et al. (2021), written from the paper's description and checked
against its published German forecasts by `scripts/exp050_lear.py check`. This
module holds the regression only; the inputs are the caller's.

Two details come from the published software and matter for the penalty:
- `LassoLarsIC` of that time estimated the noise as the variance of the target.
  Current scikit-learn wants an OLS estimate, which doesn't exist when a window
  has fewer days than inputs (56 and 84 days).
- it chose the penalty on columns scaled to unit length, and `Lasso` then used
  that value on the unscaled columns.
"""

from __future__ import annotations

import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso, LassoLarsIC

MAX_ITER = 2500
MAD_TO_STD = 1.4826


class RobustAsinh:
    """arcsinh((x - median) / (1.4826 MAD)), per column. A constant column becomes 0."""

    def fit(self, x: np.ndarray) -> RobustAsinh:
        self.median = np.median(x, axis=0)
        mad = MAD_TO_STD * np.median(np.abs(x - self.median), axis=0)
        self.scale = np.where(mad > 0, mad, 1.0)
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        return np.arcsinh((x - self.median) / self.scale)

    def inverse(self, z: np.ndarray) -> np.ndarray:
        return np.sinh(z) * self.scale + self.median


class Standard:
    """(x - mean) / sd, per column. A constant column becomes 0."""

    def fit(self, x: np.ndarray) -> Standard:
        self.mean, sd = x.mean(axis=0), x.std(axis=0)
        self.scale = np.where(sd > 0, sd, 1.0)
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        return (x - self.mean) / self.scale


def penalty(x: np.ndarray, y: np.ndarray) -> float:
    centred = x - x.mean(axis=0)
    norm = np.sqrt((centred ** 2).sum(axis=0))
    unit = centred / np.where(norm > 0, norm, 1.0)
    noise = float(y.var())
    if noise == 0:
        return 0.0
    return float(LassoLarsIC(criterion="aic", max_iter=MAX_ITER, noise_variance=noise).fit(unit, y).alpha_)


def fit_predict(x: np.ndarray, y: np.ndarray, x_new: np.ndarray) -> float:
    """One regression on scaled inputs; y is scaled by the caller."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        model = Lasso(alpha=penalty(x, y), max_iter=MAX_ITER, precompute=True).fit(x, y)  # same fit, faster
    return float(model.predict(x_new.reshape(1, -1))[0])
