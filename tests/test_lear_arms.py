"""Tests for ml/shadow/lear_arms.py (EXP-050's inputs, windows and leads)."""
import numpy as np
import pandas as pd
import pytest

from ml.shadow import lear, lear_arms as la

TZ = "Europe/Amsterdam"


def hourly(start, end, fn=None):
    ts = pd.date_range(pd.Timestamp(start, tz=TZ), pd.Timestamp(end, tz=TZ), freq="h", inclusive="left").tz_convert("UTC")
    values = np.arange(len(ts), dtype=float) if fn is None else fn(ts.tz_convert(TZ))
    return pd.Series(values, index=ts)


def test_day_cube_on_both_clock_changes():
    spring = la.day_cube(hourly("2026-03-29", "2026-03-30"))
    assert spring.iloc[0, :5].tolist() == [0, 1, 1.5, 2, 3]
    autumn = la.day_cube(hourly("2026-10-25", "2026-10-26"))
    assert autumn.iloc[0, :5].tolist() == [0, 1, 2.5, 4, 5]


def test_day_cube_keeps_an_ordinary_gap():
    s = hourly("2026-05-01", "2026-05-03").drop(pd.Timestamp("2026-05-01 02:00", tz=TZ).tz_convert("UTC"))
    cube = la.day_cube(s)
    assert np.isnan(cube.iloc[0, 2]) and cube.isna().sum().sum() == 1


def test_merge_prefers_our_price_and_fills_holes():
    older = hourly("2026-05-01", "2026-05-02")
    ours = older.iloc[2:] + 100
    ours.iloc[3] = np.nan
    got = la.merge_prices(ours, older)
    assert got.iloc[:2].tolist() == [0, 1] and got.iloc[5] == 5 and got.iloc[6] == 106


def test_origin_must_start_a_dutch_day():
    assert la.origin_of(pd.Timestamp("2026-12-30T22:00Z")) == pd.Timestamp("2026-12-31")
    with pytest.raises(ValueError):
        la.origin_of(pd.Timestamp("2026-12-30T21:00Z"))


@pytest.fixture
def seen(monkeypatch):
    """Replace the regression; record its inputs."""
    calls = []
    monkeypatch.setattr(lear, "fit_predict", lambda x, y, new: calls.append((x, y, new)) or 0.0)
    return calls


def noisy(ix):
    return np.random.default_rng(0).normal(50, 20, len(ix))


def test_no_price_from_the_origin_on_is_read(seen):
    origin = pd.Timestamp("2026-06-10")
    cube = la.day_cube(hourly("2026-01-01", "2026-07-01", noisy))
    a = la.forecast_days(origin, cube, None, (56,))
    first = [tuple(np.concatenate([np.ravel(v) for v in c])) for c in seen]
    seen.clear()
    cube.loc[origin:] = 1e6
    b = la.forecast_days(origin, cube, None, (56,))
    assert first == [tuple(np.concatenate([np.ravel(v) for v in c])) for c in seen]
    np.testing.assert_array_equal(a, b)


def test_row_counts_and_inputs_per_lead(seen):
    cube = la.day_cube(hourly("2026-01-01", "2026-07-01", noisy))
    la.forecast_days(pd.Timestamp("2026-06-10"), cube, None, (56,))
    assert [c[0].shape for c in seen[::24]] == [(49, 105), (48, 105), (47, 105)]


def test_targets_line_up_with_their_lead(monkeypatch):
    """With a price that depends only on the date, the target of the last row is D-1 for every lead."""
    ys = []
    monkeypatch.setattr(lear, "fit_predict", lambda x, y, new: ys.append(y) or 0.0)
    monkeypatch.setattr(lear.RobustAsinh, "transform", lambda self, x: x)
    monkeypatch.setattr(lear.RobustAsinh, "inverse", lambda self, x: x)
    cube = la.day_cube(hourly("2026-01-01", "2026-07-01", lambda ix: ix.dayofyear.to_numpy(float)))
    origin = pd.Timestamp("2026-06-10")
    la.forecast_days(origin, cube, None, (56,))
    assert [y[-1] for y in ys[::24]] == [origin.dayofyear - 1] * 3
    assert [y[0] for y in ys[::24]] == [origin.dayofyear - 49 + k for k in la.LEADS]


def test_missing_inputs(seen):
    origin = pd.Timestamp("2026-06-10")
    cube = la.day_cube(hourly("2026-01-01", "2026-07-01", noisy))
    hole = cube.copy()
    hole.loc[origin - la.day(20), 5] = np.nan
    assert np.isfinite(la.forecast_days(origin, hole, None, (56,))).all()
    # the day itself as a target, and the four rows that have it as a lag
    assert seen[0][0].shape[0] == 49 - 5
    hole.loc[origin - la.day(7), 5] = np.nan
    assert np.isnan(la.forecast_days(origin, hole, None, (56,))).all()


def test_weather_is_the_rows_own_and_a_gap_stops_the_forecast(seen):
    origin = pd.Timestamp("2026-06-10")
    cube = la.day_cube(hourly("2026-01-01", "2026-07-01", noisy))
    rng = np.random.default_rng(1)
    wx = {origin - la.day(i): rng.normal(size=(3, 72)) for i in range(30)}
    assert np.isfinite(la.forecast_days(origin, cube, wx, (56,))).all()
    assert [c[0].shape for c in seen[::24]] == [(29, 177), (28, 177), (27, 177)]
    wx[origin][1, 0] = np.nan
    out = la.forecast_days(origin, cube, wx, (56,))
    assert np.isnan(out[0, 1]).all() and np.isfinite(out[0, [0, 2]]).all()


@pytest.mark.parametrize("t0,finite", [("2026-10-23T21:00Z", 72), ("2026-03-27T22:00Z", 71), ("2026-06-09T21:00Z", 72)])
def test_72_hours_over_clock_changes(monkeypatch, t0, finite):
    t0 = pd.Timestamp(t0)
    days = np.arange(72, dtype=float).reshape(1, 3, 24)
    monkeypatch.setattr(la, "forecast_days", lambda *a: days)
    f = la.forecast_72h(t0, None, {})
    assert np.isfinite(f["E_px"]).sum() == finite
    local = f["timestamp_utc"].dt.tz_convert(TZ)
    lead = (local.dt.tz_localize(None).dt.normalize() - la.origin_of(t0)).dt.days
    ok = lead < 3
    assert (f["E_px"][ok] == (lead * 24 + local.dt.hour)[ok]).all()
