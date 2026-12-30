"""EXP-050's two LEAR arms: the inputs, windows and leads around `lear.py`.

Pre-commitment: `docs/archive/experiment-backlog-run.md`, EXP-050 and its addendum of
2026-12-30. It wins over this file. The replay (`scripts/exp050_lear.py`) and the
nightly step share this code, so the two can't drift apart.

An *origin* is the first forecast day of a row: the Dutch date that starts at
t0 + 1h. A row for lead k has the prices of the days before its origin, and the
target, calendar and weather of origin + k. Dates are naive midnights.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.shadow import lear
from ml.shadow.evaluate_shadow import TZ_LOCAL
from ml.shadow.update_profile import nl_holidays

LAGS, LEADS = (1, 2, 3, 7), (0, 1, 2)
WEATHER = ("wind_speed_80m", "solar_ghi", "temperature")
WINDOWS = {"E_px": (56, 84, 364, 728), "E_wx": (56, 84, 728)}  # 728: weather starts later and shortens it
STEPS = 72
HOLIDAYS = nl_holidays(range(2024, 2028))


def day(n: int) -> pd.Timedelta:
    return pd.Timedelta(n, unit="D")


def origin_of(t0: pd.Timestamp) -> pd.Timestamp:
    first = (t0 + pd.Timedelta(1, unit="h")).tz_convert(TZ_LOCAL)
    if first.hour != 0:
        raise ValueError(f"t0={t0} isn't the last hour of a Dutch day")
    return first.tz_localize(None)


def day_cube(hourly: pd.Series) -> pd.DataFrame:
    """Dutch date x hour 0..23. A doubled hour is averaged; the hour that doesn't
    exist in spring takes the mean of its neighbours. Any other gap stays NaN."""
    local = hourly.index.tz_convert(TZ_LOCAL)
    dates = local.tz_localize(None).normalize()
    cube = hourly.groupby([dates, local.hour]).mean().unstack()
    cube = cube.reindex(index=pd.date_range(dates.min(), dates.max(), freq="D"), columns=range(24))
    for d in cube.index:
        start = d.tz_localize(TZ_LOCAL)
        if (d + day(1)).tz_localize(TZ_LOCAL) - start == pd.Timedelta(23, unit="h"):
            cube.loc[d, 2] = (cube.loc[d, 1] + cube.loc[d, 3]) / 2
    return cube


def merge_prices(ours: pd.Series, older: pd.Series) -> pd.Series:
    """Our prices, with `older` before them and in their holes."""
    return ours.dropna().combine_first(older)


def weather_days(table: pd.DataFrame, origin: pd.Timestamp) -> np.ndarray:
    """(leads, 72) weather for the origin's three target dates, NaN where unknown."""
    dates = [origin + day(k) for k in LEADS]
    cubes = [day_cube(table[c]).reindex(dates).to_numpy() for c in WEATHER]
    return np.hstack(cubes)


def calendar(dates: pd.DatetimeIndex) -> np.ndarray:
    holiday = np.array([d.date() in HOLIDAYS for d in dates])
    return np.column_stack([np.eye(7)[dates.dayofweek], holiday | (dates.dayofweek >= 5), holiday]).astype(float)


def forecast_days(origin: pd.Timestamp, prices: pd.DataFrame,
                  weather: dict[pd.Timestamp, np.ndarray] | None, windows) -> np.ndarray:
    """(windows, leads, 24) prices. NaN where an input of the forecast is missing."""
    out = np.full((len(windows), len(LEADS), 24), np.nan)
    known = prices[prices.index < origin]          # nothing from the origin on is readable below
    for w, window in enumerate(windows):
        for k in LEADS:
            rows = pd.date_range(origin - day(window - max(LAGS)), origin - day(1 + k), freq="D").append(
                pd.DatetimeIndex([origin]))
            px = np.hstack([known.reindex(rows - day(lag)).to_numpy() for lag in LAGS])
            other = calendar(rows + day(k))
            if weather is not None:
                unknown = np.full((len(LEADS), 24 * len(WEATHER)), np.nan)
                other = np.hstack([other, np.array([weather.get(o, unknown)[k] for o in rows])])
            y = known.reindex(rows[:-1] + day(k)).to_numpy()
            complete = np.isfinite(px).all(axis=1) & np.isfinite(other).all(axis=1)
            train = complete[:-1] & np.isfinite(y).all(axis=1)
            if not complete[-1] or train.sum() < 2:
                continue
            fit = np.flatnonzero(train)
            sp, so = lear.RobustAsinh().fit(px[fit]), lear.Standard().fit(other[fit])
            sy = lear.RobustAsinh().fit(y[fit])
            x, z = np.hstack([sp.transform(px), so.transform(other)]), sy.transform(y[fit])
            out[w, k] = sy.inverse(np.array([lear.fit_predict(x[fit], z[:, h], x[-1]) for h in range(24)]))
    return out


def forecast_72h(t0: pd.Timestamp, prices: pd.DataFrame,
                 weather: dict[pd.Timestamp, np.ndarray]) -> pd.DataFrame:
    """One night: h = 1..72 with E_px and E_wx, each the mean of its windows."""
    origin = origin_of(t0)
    ts = pd.date_range(t0 + pd.Timedelta(1, unit="h"), periods=STEPS, freq="h")
    local = ts.tz_convert(TZ_LOCAL)
    lead = (local.tz_localize(None).normalize() - origin).days
    frame = pd.DataFrame({"timestamp_utc": ts, "h": np.arange(1, STEPS + 1)})
    for arm, windows in WINDOWS.items():
        days = forecast_days(origin, prices, weather if arm == "E_wx" else None, windows).mean(axis=0)
        inside = lead < len(LEADS)
        frame[arm] = np.where(inside, days[np.minimum(lead, len(LEADS) - 1), local.hour], np.nan)
    return frame
