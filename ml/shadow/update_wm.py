"""Nightly Chronos-2 arm with regional weather and market data: EXP-054.

CLI:
    python -m ml.shadow.update_wm --data-dir ~/local_dev/energydatahub/data

Pre-commitment: EXP-054 in the experiment backlog. It wins over this file. One arm,
`WM`: `C_all`'s model and inputs, plus the inputs that won EXP-052. The dashboard
reads nothing from here.

- **C_all's inputs come from its own archive** of that night
  (`ml/shadow/exp047_live/<t0>Z.inputs.enc`), never built again. No archive for this
  t0 means no forecast. So the two arms differ in the added series only.
- **The added series are EXP-052's**: 8 regional means (past and future) and 5 market
  series (past only), built by the same code (`scripts/build_asof_wide.py`,
  `area_means`) and as known at tau, dated by EDH's commits. Files older than
  LOOKBACK_DAYS before tau can't hold an hour of the context, so they aren't read.
- **An EDH file that can't be read is skipped**, with a line in the log, as
  `ml/data/asof.py` does: one bad file must not stop every night it stays in range. If it
  is a feed's newest file, the night gets an input warning.
- **Two files per t0, written once**, in `ml/shadow/exp054_live/`: readable forecasts,
  and the added series encrypted (public repo, ADR-011). The format is
  `docs/output-formats.md`; changing it raises SCHEMA_VERSION.
- **CQR is production's**, from this arm's own files and EXP-047's prices.

Exit codes: 0 done, or t0 already archived; 1 nothing archived; 3 archived, but a
regional mean misses some of the 72 forecast hours; 4 archived, with something in
`attrs["input_warnings"]`. 4 wins over 3.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ml.shadow import update_c2 as c2
from ml.shadow.update_c3 import item_from_night
from ml.shadow.update_shadow import DEFAULT_SHADOW_DIR, SHADOW_STATE_FILENAME, compute_cqr_q, load_shadow_state
from scripts import build_asof_wide as wide
from scripts.exp052_factorial import M_SERIES, MEANS, area_means

logger = logging.getLogger(__name__)

DEFAULT_ARCHIVE = c2.DEFAULT_ARCHIVE.with_name("exp054_live")
# tau - 56 days is the first hour of the as-of table; a forecast reaches 10 days ahead.
LOOKBACK_DAYS = 56 + 16
WORKERS = 4
# The model sees EXP-052's names; the archive has readable ones.
MARKET = dict(zip(("price_de", "load_nl", "load_de", "wind_power_nl", "wind_power_de"), M_SERIES))
MARKET_FEEDS = ("*_energy_price_forecast.json", "*_load_forecast.json", "*_wind_forecast.json")
FORECASTS = tuple(f"WM_{band}" for band in c2.BANDS)
COLUMNS = ("timestamp_utc", "h", *FORECASTS)
INPUTS = ("timestamp_utc", "h", *MEANS, *MARKET)
SCHEMA_VERSION = 1
MW, C_DEG = {"units": "MW"}, {"units": "degC", "standard_name": "air_temperature"}
SUN = {"units": "W m-2", "standard_name": "surface_downwelling_shortwave_flux_in_air"}
COLUMN_META = {
    "timestamp_utc": {"standard_name": "time"}, "h": {"units": "h", "standard_name": "forecast_period"},
    **{c: c2.PRICE for c in (*FORECASTS, "price_de")},
    **{c: {"units": "m s-1", "standard_name": "wind_speed"} for c in ("sea_wind_south", "sea_wind_north")},
    **{c: {"units": "km h-1", "standard_name": "wind_speed"} for c in ("land_wind_west", "land_wind_east")},
    "temp_west": C_DEG, "temp_east": C_DEG, "sun_north": SUN, "sun_south": SUN,
    **{c: MW for c in ("load_nl", "load_de", "wind_power_nl", "wind_power_de")},
}
# Wide limits: outside them a unit has changed, or a feed is dead.
LIMITS = {**dict.fromkeys(("sea_wind_south", "sea_wind_north"), (0, 40)),
          **dict.fromkeys(("land_wind_west", "land_wind_east"), (0, 120)),
          **dict.fromkeys(("temp_west", "temp_east"), (-30, 45)),
          **dict.fromkeys(("sun_north", "sun_south"), (-5, 1100)),
          "price_de": (-600, 5000), "load_nl": (2000, 30000), "load_de": (20000, 110000),
          "wind_power_nl": (0, 15000), "wind_power_de": (0, 90000)}
MIN_SEA_WIND_MAX = 3       # m/s, in the forecast hours: a dead or rescaled feed stays below
MARKET_FRESH_HOURS = 72    # a market series without a value in the last hours of the context has stopped

Tables = Callable[[Path, pd.Timestamp], tuple[pd.DataFrame, pd.DataFrame, dict, list]]


def regional_tables(data_dir: Path, tau: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, dict, list]:
    """(weather points by hour, market series by hour, newest file used per feed, feeds
    whose newest file could not be used), as known at tau."""
    since = tau - pd.Timedelta(LOOKBACK_DAYS, unit="D")
    tables, newest, unused = [], {}, []

    def feed(pattern):
        return pattern.strip("*_").removesuffix(".json")
    for which, feeds in (("weather", None), ("market", MARKET_FEEDS)):
        long, info = wide.build(data_dir, which, [tau], c2.ASOF_HOURS, since=since, feeds=feeds, workers=WORKERS)
        table = long.pivot(index="target_ts_utc", columns="column", values="value")
        table = table.set_axis(pd.to_datetime(table.index, utc=True)).astype(float)
        table.columns = list(table.columns)
        tables.append(table)
        newest.update({feed(k): v for k, v in info["newest"].items()})
        unused += [feed(k) for k in info["unused"]]
    return tables[0], tables[1], newest, unused


def added_series(night: pd.DataFrame, weather: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    """The 13 added series on the night's own hours; the market only for the context."""
    index = pd.DatetimeIndex(night["timestamp_utc"])
    out = pd.DataFrame({"timestamp_utc": night["timestamp_utc"].to_numpy(), "h": night["h"].to_numpy()})
    out["timestamp_utc"] = pd.to_datetime(out["timestamp_utc"], utc=True)
    means = area_means(weather).reindex(index)
    for name in MEANS:
        out[name] = means[name].to_numpy(np.float32)
    known = market.reindex(index=index, columns=list(MARKET.values()))
    for name, series in MARKET.items():
        out[name] = known[series].to_numpy(np.float32)
        out.loc[out["h"] >= 0, name] = np.nan
    return out


def model_input(night: pd.DataFrame, added: pd.DataFrame) -> dict:
    """C_all's input plus the added series, with EXP-052's names."""
    item = item_from_night(night)
    past, future = added[added["h"] < 0], added[added["h"] >= 0]
    for name in MEANS:
        item["past_covariates"][name] = past[name].to_numpy(np.float32)
        item["future_covariates"][name] = future[name].to_numpy(np.float32)
    for name, series in MARKET.items():
        item["past_covariates"][series] = past[name].to_numpy(np.float32)
    return item


def input_warnings(added: pd.DataFrame) -> list[str]:
    """Names a limit, never a value: the text ends up in the readable file."""
    out = []
    for column, (low, high) in LIMITS.items():
        lo, hi = added[column].min(), added[column].max()
        if lo < low:
            out.append(f"{column} below {low}")
        if hi > high:
            out.append(f"{column} above {high}")
    wind = added.loc[added["h"] >= 1, "sea_wind_north"].dropna()
    if len(wind) and wind.max() < MIN_SEA_WIND_MAX:
        out.append(f"sea_wind_north never above {MIN_SEA_WIND_MAX}")
    recent = added[(added["h"] < 0) & (added["h"] >= -MARKET_FRESH_HOURS)]
    out += [f"{c} has no value in the last {MARKET_FRESH_HOURS} hours" for c in MARKET if recent[c].isna().all()]
    return out


def run_wm_update(
    data_dir: Path,
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    inputs_archive: Path = c2.DEFAULT_ARCHIVE,
    archive: Path = DEFAULT_ARCHIVE,
    forecast_fn: c2.Forecaster | None = None,
    tables_fn: Tables = regional_tables,
    now: pd.Timestamp | None = None,
) -> int:
    """One night: WM on production's t0. Returns the exit code."""
    t0 = pd.Timestamp(load_shadow_state(shadow_dir / SHADOW_STATE_FILENAME)["last_t0"])
    now = now or pd.Timestamp(datetime.now(timezone.utc))
    out = c2.archive_path(archive, t0)
    if out.exists():
        if c2.read_vintage(out) is not None:
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        c2.set_aside(out)
        if c2.inputs_path(out).exists():
            c2.set_aside(c2.inputs_path(out))
    source = c2.archive_path(inputs_archive, t0)
    if not source.exists():
        raise ValueError(f"no Chronos-2 archive for t0={t0}, so no inputs")
    night = c2.load_night(source)
    tau = pd.Timestamp(night.attrs["tau"])

    weather, market, newest, unused = tables_fn(data_dir, tau)
    added = added_series(night, weather, market)
    raw = np.asarray((forecast_fn or c2.load_c2_forecaster())([model_input(night, added)]), dtype=float)
    if raw.shape != (1, c2.STEPS, len(c2.BANDS)):
        raise ValueError(f"forecast shape {raw.shape}, expected {(1, c2.STEPS, len(c2.BANDS))}")
    if not np.isfinite(raw).all():
        raise ValueError(f"non-finite forecast for t0={t0}")

    frame = night.loc[night["h"] >= 1, ["timestamp_utc", "h"]].reset_index(drop=True)
    frame[list(FORECASTS)] = np.sort(raw[0], axis=1)[1:]  # step 0 is t0 itself
    q, days = compute_cqr_q(c2.cqr_history(archive, c2.read_realised(inputs_archive), "WM", t0),
                            t0.strftime("%Y-%m-%d"))
    warnings = input_warnings(added) + [f"the newest {f} file could not be used" for f in unused]
    past, future = added[added["h"] < 0], added[added["h"] >= 1]
    coverage = {c: int(future[c].notna().sum()) for c in MEANS}
    frame.attrs = {
        "schema_version": SCHEMA_VERSION, "experiment": "EXP-054",
        "columns": {c: COLUMN_META[c] for c in dict.fromkeys((*COLUMNS, *INPUTS))}, "interval": c2.INTERVAL,
        "t0": t0.isoformat(), "tau": tau.isoformat(), "made_at": now.isoformat(),
        "models": {"WM": [c2.C2_ID, c2.C2_REVISION]},
        "inputs_sha256": hashlib.sha256(c2.inputs_path(source).read_bytes()).hexdigest(),
        "cqr": {"WM": {"q": round(q, 4), "n_calib_days": days}},
        "weather_hours": coverage, "newest_file": newest, "input_warnings": warnings,
        "context_hours": {c: int(past[c].notna().sum()) for c in (*MEANS, *MARKET)},
    }
    archive.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    added[list(INPUTS)].to_parquet(buffer, index=False, compression="zstd")
    secret = c2.encrypt({"parquet_b64": base64.b64encode(buffer.getvalue()).decode()})
    c2._replace(c2.inputs_path(out), lambda p: p.write_text(secret))  # first: the parquet means complete
    c2._replace(out, lambda p: frame.to_parquet(p, index=False, compression="zstd"))
    logger.info("Wrote %s; future weather hours %s", out, coverage)
    if frame.attrs["input_warnings"]:
        logger.warning("Input warnings: %s", frame.attrs["input_warnings"])
        return c2.EXIT_INPUT_WARNING
    return c2.EXIT_WEATHER_GAP if min(coverage.values()) < c2.STEPS - 1 else 0


def load_added(path: Path) -> pd.DataFrame:
    """A night's 13 added series. Needs the keys in the environment."""
    return pd.read_parquet(io.BytesIO(base64.b64decode(c2.decrypt(c2.inputs_path(path))["parquet_b64"])))


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--shadow-dir", type=Path, default=DEFAULT_SHADOW_DIR)
    ap.add_argument("--inputs-archive", type=Path, default=c2.DEFAULT_ARCHIVE)
    ap.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    a = ap.parse_args()
    return run_wm_update(a.data_dir, a.shadow_dir, a.inputs_archive, a.archive)


if __name__ == "__main__":
    from ml.step_exit import exit_now
    exit_now(main)
