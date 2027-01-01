"""Tests for scripts/exp057_outages.py: the outage series, the placebo and the gates."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import exp057_outages as x  # noqa: E402

NIGHTS = x.e47.vintages(x.NIGHTS)
FUELS = ["a", "b", "c", "d", "e", "f"]


def table(nights, value):
    """value(night number, zone number) + hours from t0 / 1000, in the first fuel only."""
    frames = []
    for t in nights:
        tau = x.e47.tau_of(t)
        ts = pd.date_range(tau - pd.Timedelta("1344h"), periods=1440, freq="h")
        for z, zone in enumerate(x.ZONES):
            for fuel in FUELS:
                v = value(NIGHTS.index(t), z) + (ts - t) / pd.Timedelta("1000h") if fuel == "a" else 0.0
                frames.append(pd.DataFrame({"t0": tau, "column": f"out:{zone}/{fuel}", "target_ts_utc": ts, "value": v}))
    return pd.concat(frames, ignore_index=True)


@pytest.fixture
def inputs():
    i = object.__new__(x.Inputs)
    i.nights = NIGHTS
    i.out = x.zone_totals(table([NIGHTS[0], NIGHTS[157], NIGHTS[200], NIGHTS[43]], lambda n, z: 1000 * n + 100 * z))
    return i


def test_314_nights_and_a_missing_fuel_stops():
    assert len(NIGHTS) == 314 == 2 * x.SHIFT
    with pytest.raises(SystemExit):
        x.zone_totals(table([NIGHTS[0]], lambda n, z: 0).query("column != 'out:BE/f'"))


@pytest.mark.parametrize("night,other", [(0, 157), (200, 43)])
def test_placebo_is_the_other_night_at_the_same_distance(inputs, night, other):
    t0 = NIGHTS[night]
    for index in (pd.date_range(t0, periods=x.e47.STEPS, freq="h"), pd.date_range(end=t0 - pd.Timedelta("1h"), periods=1344, freq="h")):
        own, placebo = inputs.outages(t0, index, False), inputs.outages(t0, index, True)
        assert np.allclose(placebo.to_numpy() - own.to_numpy(), 1000 * (other - night))
        assert own["BE"].iloc[0] - own["NL"].iloc[0] == pytest.approx(100)


def test_items_get_the_series_past_and_future(inputs, monkeypatch):
    monkeypatch.setattr(x.e52.Inputs, "item", lambda self, arm, t0: {
        "target": np.zeros(1344), "past_covariates": {"w": 0}, "future_covariates": {"w": 0}, "arm": arm})
    for arm, n in (("T_WM", 1), ("WM", 1), ("WMO", 4), ("T_WMO", 4), ("T_WMO_placebo", 4)):
        item = inputs.item(arm, NIGHTS[0])
        assert item["arm"] == "WM" and len(item["past_covariates"]) == len(item["future_covariates"]) == n
    assert len(item["past_covariates"]["out_NL"]) == 1344 and len(item["future_covariates"]["out_NL"]) == x.e47.STEPS
    assert item["future_covariates"]["out_NL"][0] == 157000


def frame(size: dict, noise: float = 0.5) -> pd.DataFrame:
    """Every forecast too high by size[arm], or by size[arm][day], plus a nightly deviation."""
    rng, h = np.random.default_rng(0), np.arange(1, 73)
    prices = pd.Series(rng.uniform(20, 320, 24 * 330), index=pd.date_range(NIGHTS[0], periods=24 * 330, freq="h"))
    frames = []
    for arm, s in size.items():
        for t, e in zip(NIGHTS, rng.normal(0, noise, len(NIGHTS))):
            p = prices.reindex(t + pd.to_timedelta(h, unit="h")).to_numpy() + np.repeat(s, 72 // np.size(s)) + e
            frames.append(pd.DataFrame({"t0": t, "arm": arm, "h": h, "p10": p - 9, "p50": p, "p90": p + 9}))
    return x.e52.add_truth(pd.concat(frames, ignore_index=True), prices)


BASE = {"T_WM": 30, "T_WMO": 28, "T_WMO_placebo": 31, "WM": 32, "WMO": 31}


@pytest.mark.parametrize("change,noise,g1,g2,g3,live", [
    ({}, .5, True, True, True, True),
    ({"T_WMO": 32}, .5, False, False, False, False),
    ({"T_WMO": [24, 27, 33]}, .5, True, False, True, False),
    ({"T_WMO_placebo": 27}, .5, True, True, False, False),
    ({"T_WMO": 29.4, "T_WMO_placebo": 50}, 9, False, True, True, True),       # inconclusive, 2% lower
    ({"T_WMO": 30.3, "T_WMO_placebo": 50}, 9, False, True, True, False),      # inconclusive, under 1%
])
def test_gates(change, noise, g1, g2, g3, live):
    r = x.evaluate(frame({**BASE, **change}, noise))
    assert (r["G1"], r["G2"], r["G3"], r["live_arm_once_EDH_has_outages"]) == (g1, g2, g3, live), r["gain_pct"]


def test_alternatives():
    assert not any(x.evaluate(frame(BASE))["alternatives"].values())
    assert list(x.evaluate(frame({**BASE, "T_WMO": 32, "WMO": 33}))["alternatives"].values()) == [True, True, True, False]
    assert x.evaluate(frame({**BASE, "WMO": 33}))["alternatives"]["4_only_chronos3"]


def test_a_missing_arm_stops():
    with pytest.raises(SystemExit):
        x.evaluate(frame({k: v for k, v in BASE.items() if k != "WMO"}))
