"""Nightly LEAR arms, the standard published baseline: EXP-050 Step 3.

CLI:
    OMP_NUM_THREADS=1 python -m ml.shadow.update_lear --data-dir ~/local_dev/energydatahub/data

Pre-commitment: EXP-050 and its addendum in `docs/archive/experiment-backlog-run.md`.
They win over this file. Two arms, `E_px` (prices, calendar) and `E_wx` (plus weather),
on production's `t0`. The models are `lear_arms.py`, shared with the replay. The
dashboard reads nothing from here.

- **Everything is built again every night**: 504 regressions, and the weather as known
  at each training day's own tau, dated by EDH's commits. No state to go wrong.
- **Prices**: the nightly training file, and the SMARD file for the time before it and for
  its holes. SMARD's prices aren't ours to republish, so that file is outside git and its
  checksum is fixed here. Without it the step fails.
- **One readable file per t0, written once**, in `ml/shadow/exp050_live/`. Point forecasts
  only: LEAR has no band. Format: `docs/output-formats.md`.
- **A forecast that needs an unknown input isn't made**: its hours are empty, and the
  night doesn't count.
- **Too little weather history stops the step**: LEAR still fits on a handful of days, and
  then gives nonsense. That happens if EDH's git history is cut or old files don't parse.

Exit codes: 0 done, or t0 already archived; 1 nothing archived; 3 archived with hours
missing. In spring three nights have only 71 hours inside their three days (addendum,
point 6); that is no fault and gives 0.
"""

from __future__ import annotations

import argparse
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ml.data import asof
from ml.shadow import lear_arms
from ml.shadow import update_c2 as c2
from ml.shadow.evaluate_shadow import TZ_LOCAL
from ml.shadow.update_shadow import (DEFAULT_PARQUET, DEFAULT_SHADOW_DIR, SHADOW_STATE_FILENAME,
                                     _normalize_parquet_index, load_shadow_state)

logger = logging.getLogger(__name__)

DEFAULT_ARCHIVE = c2.DEFAULT_ARCHIVE.with_name("exp050_live")
DEFAULT_SMARD = Path(__file__).resolve().parents[2] / "local/smard/nl_day_ahead_2026-12-30.parquet"
SMARD_SHA256 = "5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be"
FIRST_ORIGIN = pd.Timestamp("2025-12-04")   # EDH's weather as issued starts here
MIN_WEATHER_SHARE = 0.8   # of the training days; 92% on 2026-12-30
ARMS = tuple(lear_arms.WINDOWS)
COLUMNS = ("timestamp_utc", "h", *ARMS)
COLUMN_META = {"timestamp_utc": {"standard_name": "time"}, "h": {"units": "h", "standard_name": "forecast_period"},
               **{a: c2.PRICE for a in ARMS}}
SCHEMA_VERSION = 1


def older_prices(path: Path) -> pd.Series:
    if hashlib.sha256(path.read_bytes()).hexdigest() != SMARD_SHA256:
        raise ValueError(f"{path} isn't the SMARD file that EXP-050 fixes")
    return pd.read_parquet(path)["price_eur_mwh"]


def t0_of(origin: pd.Timestamp) -> pd.Timestamp:
    return origin.tz_localize(TZ_LOCAL).tz_convert("UTC") - pd.Timedelta(1, unit="h")


def weather_history(data_dir: Path, last: pd.Timestamp) -> tuple[dict[pd.Timestamp, np.ndarray], dict]:
    """(each origin's weather for its three days, as known at that origin's own tau;
    the newest file per column at the last tau)."""
    parsed = asof.parse_files(data_dir, list(lear_arms.WEATHER), asof.commit_times(data_dir))
    origins = pd.date_range(max(FIRST_ORIGIN, last - lear_arms.day(728)), last, freq="D")
    taus = {origin: c2.tau_of(t0_of(origin)) for origin in origins}
    long = asof.build_asof(parsed, list(taus.values()), history_days=0, horizon_hours=c2.ASOF_HOURS)
    if len(asof.leaks(long)):
        raise ValueError("as-of table uses a file that arrived after its tau")
    tables = {tau: g.pivot(index="target_ts_utc", columns="column", values="value")
              for tau, g in long.groupby("t0")}
    weather = {}
    for origin, tau in taus.items():
        if tau in tables:
            weather[origin] = lear_arms.weather_days(tables[tau].reindex(columns=list(lear_arms.WEATHER)), origin)
        else:
            weather[origin] = np.full((len(lear_arms.LEADS), 24 * len(lear_arms.WEATHER)), np.nan)
    newest = {c: next((name for stamp, name, _ in reversed(files) if stamp <= taus[last]), None)
              for c, files in parsed.items()}
    return weather, newest


def run_lear_update(
    data_dir: Path,
    parquet_path: Path = DEFAULT_PARQUET,
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    archive: Path = DEFAULT_ARCHIVE,
    smard: Path = DEFAULT_SMARD,
    now: pd.Timestamp | None = None,
) -> int:
    """One night: both arms on production's t0. Returns the exit code."""
    t0 = pd.Timestamp(load_shadow_state(shadow_dir / SHADOW_STATE_FILENAME)["last_t0"])
    now = now or pd.Timestamp(datetime.now(timezone.utc))
    out = c2.archive_path(archive, t0)
    if out.exists():
        if c2.read_vintage(out) is not None:
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        c2.set_aside(out)
    origin, tau = lear_arms.origin_of(t0), c2.tau_of(t0)
    if now < tau:
        raise ValueError(f"run before tau ({tau}): the weather isn't final, and an archive is")
    if (origin + lear_arms.day(3)).year > c2.LAST_HOLIDAY_YEAR:
        raise ValueError("HOLIDAYS end in 2027; extend them before this t0")

    ours = _normalize_parquet_index(pd.read_parquet(parquet_path))["price_eur_mwh"]
    prices = lear_arms.day_cube(lear_arms.merge_prices(ours, older_prices(smard)))
    weather, newest = weather_history(data_dir, origin)
    complete = sum(bool(np.isfinite(w).all()) for w in weather.values())
    if complete < MIN_WEATHER_SHARE * len(weather):
        raise ValueError(f"complete weather on only {complete} of {len(weather)} days: check EDH's files and git history")
    frame = lear_arms.forecast_72h(t0, prices, weather)[list(COLUMNS)]
    frame.attrs = {
        "schema_version": SCHEMA_VERSION, "experiment": "EXP-050", "columns": COLUMN_META, "interval": c2.INTERVAL,
        "t0": t0.isoformat(), "tau": tau.isoformat(), "made_at": now.isoformat(),
        "models": {a: ["LEAR", f"mean over windows of {', '.join(map(str, w))} days"]
                   for a, w in lear_arms.WINDOWS.items()},
        "older_prices_sha256": SMARD_SHA256, "weather_days": complete,
        "weather_newest_file": newest,
    }
    archive.mkdir(parents=True, exist_ok=True)
    c2._replace(out, lambda p: frame.to_parquet(p, index=False, compression="zstd"))
    inside = (frame["timestamp_utc"].dt.tz_convert(TZ_LOCAL).dt.tz_localize(None) < origin + lear_arms.day(3)).to_numpy()
    hours = {a: int(np.isfinite(frame.loc[inside, a]).sum()) for a in ARMS}
    logger.info("Wrote %s; hours %s of %d, %d days of complete weather", out, hours, inside.sum(), complete)
    if min(hours.values()) < inside.sum():
        logger.warning("Hours without a forecast: %s of %d", hours, inside.sum())
        return c2.EXIT_WEATHER_GAP
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--parquet", type=Path, default=DEFAULT_PARQUET)
    ap.add_argument("--shadow-dir", type=Path, default=DEFAULT_SHADOW_DIR)
    ap.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    ap.add_argument("--smard", type=Path, default=DEFAULT_SMARD)
    a = ap.parse_args()
    return run_lear_update(a.data_dir, a.parquet, a.shadow_dir, a.archive, a.smard)


if __name__ == "__main__":
    from ml.step_exit import exit_now
    exit_now(main)
