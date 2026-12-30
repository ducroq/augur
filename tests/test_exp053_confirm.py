"""Tests for scripts/exp053_confirm.py: the placebo's inputs and the gates."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import exp052_factorial as e52  # noqa: E402
import exp053_confirm as x  # noqa: E402

T0S = x.e47.vintages(x.NIGHTS)


def test_nights():
    assert len(T0S) == 128


def test_placebo_shifts_only_the_added_series():
    t0 = T0S[60]
    idx = pd.date_range(t0 - pd.Timedelta(days=60), t0 + pd.Timedelta(days=4), freq="h")
    ramp = np.arange(len(idx), dtype=float)
    inp = x.Inputs.__new__(x.Inputs)
    inp.prices = pd.DataFrame({"price_eur_mwh": ramp}, index=idx)
    tau = x.e47.tau_of(t0)
    inp.wide = {tau: pd.DataFrame({n: ramp for n in e52.MEANS}, index=idx)}
    inp.market = {tau: pd.DataFrame({n: ramp for n in e52.M_SERIES}, index=idx)}
    inp.base = x.e47.Weather.__new__(x.e47.Weather)
    inp.base.asof = {tau: pd.DataFrame({n: ramp for n in x.e47.WEATHER}, index=idx)}
    base, real, fake = (inp.item(a, t0) for a in ("", x.X, x.PLACEBO))
    assert set(real["past_covariates"]) == set(fake["past_covariates"])
    assert set(real["past_covariates"]) - set(base["past_covariates"]) == {*e52.MEANS, *e52.M_SERIES}
    assert set(real["future_covariates"]) - set(base["future_covariates"]) == set(e52.MEANS)
    for side in ("past_covariates", "future_covariates"):
        for n, v in real[side].items():
            gap = 0 if n in base[side] else 168
            d = v - fake[side][n]
            assert np.nanmax(np.abs(d - gap)) == 0, n
    np.testing.assert_array_equal(real["target"], fake["target"])


@pytest.mark.parametrize("gain,g1,luck", [(6, True, False), (-6, False, True)])
def test_gates(gain, g1, luck):
    rng = np.random.default_rng(0)
    prices = pd.Series(rng.uniform(20, 200, 24 * 140), index=pd.date_range(T0S[0], periods=24 * 140, freq="h"))
    frames = []
    for arm, size in {"": 30, x.X: 30 - gain, x.PLACEBO: 31, "B": 40}.items():
        for t in T0S:
            p = prices.reindex(t + pd.to_timedelta(np.arange(1, 73), unit="h")).to_numpy() + size + rng.normal(0, 2, 72)
            frames.append(pd.DataFrame({"t0": t, "arm": arm, "h": np.arange(1, 73), "p10": p - 9, "p50": p, "p90": p + 9}))
    r = x.evaluate(e52.add_truth(pd.concat(frames, ignore_index=True), prices))
    assert (r["G1"], r["G2"], r["alternatives"]["1_chosen_by_luck"]) == (g1, g1, luck)
    assert r["n_nights"] == 128 and not r["inconclusive"] and "C_all" in r["arms"]
