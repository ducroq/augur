"""Nightly Chronos-2 arms beside Chronos-Bolt: EXP-047 Stage 2 (augur#53).

CLI:
    python -m ml.shadow.update_c2 --data-dir ~/local_dev/energydatahub/data

Pre-commitment: `docs/archive/experiment-backlog-run.md`, EXP-047, "Stage 2, live". It wins
over this file. Two arms on production's `t0`: `C` (prices only) and `C_all`
(plus weather and calendar). The dashboard reads nothing from here.

- **Inputs are Stage 1's own code**, imported from the runner, so the live and
  the offline arms can't drift apart. Context and revision are pinned: a change
  is a new arm.
- **Weather is as known at tau** (23:00 UTC on the day before t0's Dutch date),
  dated by EDH's commits. On a night when EDH publishes after tau, the prices
  are new and the weather is the previous publish. That is the pinned Method.
- **Two files per t0, written once** in `ml/shadow/exp047_live/`. The parquet
  holds the forecasts: both arms, and Chronos-Bolt's of the same night, whose
  own state keeps 30 days only. The `.inputs.enc` holds what they read. This
  repo is public and the inputs aren't ours to republish, so they and the
  realised prices are encrypted, as EDH does it. A rerun on the same t0 never
  replaces them. `attrs` holds the metadata, `made_at` included: a repeated t0
  archived after t0 has passed isn't live, and `vintage_counts.py` skips it.
- **The benchmarks of the same night go in too**: `R` (the profile rule), `L`
  (LightGBM) and `N` (same hour, last known day). They are no part of the
  EXP-047 read. One that is missing leaves its columns empty, with a warning.
- **`realised-<month>.enc`** collects ENTSO-E prices for good; a recorded hour
  stays. `realised_hours.csv` lists only which hours are known.
- **The format is `docs/output-formats.md`**, checked by `check_schema` before
  a file is written. Any change to it raises SCHEMA_VERSION and that page.
- **CQR is production's**, per arm, recomputed from those files. The columns
  hold the raw sorted band; `attrs["cqr"]` holds each arm's q.

Exit codes: 0 done (or t0 already archived); 3 archived, but a weather feed
missed some of the 72 forecast hours. The feeds reach 7 to 10 days, so a gap
means a feed stopped days ago; 4 archived, with something in
`attrs["input_warnings"]`: an input outside LIMITS, usually a changed unit, or a
price file that had to be refilled. 4 wins over 3.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from cryptography.exceptions import InvalidSignature

from ml.data import asof, consolidate
from ml.shadow import update_fm
from ml.shadow.evaluate_shadow import load_price_history, naive_source_timestamp
from ml.shadow.update_shadow import (
    DEFAULT_PARQUET,
    DEFAULT_SHADOW_DIR,
    HORIZONS,
    MAX_HISTORY_DAYS,
    SHADOW_STATE_FILENAME,
    _normalize_parquet_index,
    compute_cqr_q,
    load_shadow_state,
)
from scripts.exp047_chronos2_weather import (
    C2_ID,
    C2_REVISION,
    STEPS,
    WEATHER,
    Q,
    Weather,
    chronos2_input,
    tau_of,
)

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_ARCHIVE = _REPO_ROOT / "ml" / "shadow" / "exp047_live"
DEFAULT_PROFILE = _REPO_ROOT / "static" / "data" / "augur_forecast_profile.json"
REALISED_HOURS = "realised_hours.csv"
ARMS = ("C", "C_all")
BANDS = ("p10", "p50", "p90")
ASOF_HOURS = 96  # tau is up to 23 h before t0, and the inputs run to t0 + 72 h
EXIT_WEATHER_GAP = 3
EXIT_INPUT_WARNING = 4
# Wide limits: on about 370 past nights none was crossed. They catch a changed
# unit (km/h, K, kW) or a dead feed, not a poor forecast. The sun's 72-hour
# maximum was never below 73 W/m2.
LIMITS = {"wind_speed_80m": (0, 40), "solar_ghi": (-5, 1100), "temperature": (-25, 45),
          "context_price": (-600, 6000)}
MIN_SOLAR_MAX = 20
LAST_HOLIDAY_YEAR = 2027  # the runner's HOLIDAYS stop there

SCHEMA_VERSION = 1
CALENDAR = ("is_free_day", "is_holiday", "dow_sin", "dow_cos")
FORECASTS = tuple(f"{arm}_{band}" for arm in ("C", "C_all", "B") for band in BANDS)
BENCHMARKS = (*(f"{arm}_{band}" for arm in ("R", "L") for band in BANDS), "N_p50")
COLUMNS = ("timestamp_utc", "h", "context_price", *CALENDAR, *WEATHER, *FORECASTS, *BENCHMARKS)
# Units as CF writes them, with the CF standard name where one fits (ADR-011).
PRICE = {"units": "EUR MWh-1"}
COLUMN_META = {
    "timestamp_utc": {"standard_name": "time"},
    "h": {"units": "h", "standard_name": "forecast_period"},
    "context_price": PRICE,
    **{c: {"units": "1"} for c in CALENDAR},
    "wind_speed_80m": {"units": "m s-1", "standard_name": "wind_speed"},
    "solar_ghi": {"units": "W m-2", "standard_name": "surface_downwelling_shortwave_flux_in_air"},
    "temperature": {"units": "degC", "standard_name": "air_temperature"},
    **{c: PRICE for c in (*FORECASTS, *BENCHMARKS)},
}
INTERVAL = {"label": "beginning", "length": "PT1H"}  # a timestamp marks the start of its hour
PUBLIC = ("timestamp_utc", "h", *FORECASTS, *(c for c in BENCHMARKS if c != "N_p50"))
INPUTS = ("timestamp_utc", "h", *(c for c in COLUMNS if c not in PUBLIC))  # N is a past price
ATTRS = ("schema_version", "columns", "interval", "experiment", "t0", "tau", "t0_advance_days", "t0_held_back_hours",
         "made_at", "models", "benchmarks", "cqr", "weather_hours", "weather_newest_file",
         "input_warnings")

# list of chronos-2 inputs -> (n, STEPS, 3) quantiles
Forecaster = Callable[[list], np.ndarray]


class LiveWeather(Weather):
    """The runner's reader over one night's as-of table instead of its files."""

    def __init__(self, tau: pd.Timestamp, table: pd.DataFrame):
        self.asof = {tau: table}


def load_c2_forecaster() -> Forecaster:
    import torch
    from chronos import BaseChronosPipeline

    torch.set_num_threads(update_fm.TORCH_THREADS)
    pipeline = BaseChronosPipeline.from_pretrained(
        C2_ID, revision=C2_REVISION, device_map="cpu", torch_dtype=torch.float32)

    def forecast(items: list) -> np.ndarray:
        # One call per arm: a batch would mix items with and without covariates.
        out = []
        for item in items:
            q, _mean = pipeline.predict_quantiles(
                [item], prediction_length=STEPS, quantile_levels=Q)
            out.append(np.asarray(q[0])[0])
        return np.stack(out)

    return forecast


def weather_asof(data_dir: Path, tau: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    """(hour x column table as known at tau, newest source file per column)."""
    parsed = asof.parse_files(data_dir, WEATHER, asof.commit_times(data_dir))
    long = asof.build_asof(parsed, [tau], horizon_hours=ASOF_HOURS)
    if len(asof.leaks(long)):
        raise ValueError(f"as-of table uses a file that arrived after {tau}")
    table = long.pivot(index="target_ts_utc", columns="column", values="value")
    table.columns = list(table.columns)
    newest = {c: next((n for stamp, n, _ in reversed(parsed[c]) if stamp <= tau), None)
              for c in WEATHER}
    return table, newest


def check_schema(frame: pd.DataFrame) -> None:
    """Raise ValueError unless `frame` is a valid version-1 archive (docs/output-formats.md).

    Missing weather and a missing Chronos-Bolt forecast are valid: both happen,
    and the reader handles them.
    """
    bad = []
    if set(frame.columns) != set(COLUMNS):
        raise ValueError(f"archive schema: columns differ: {set(frame.columns) ^ set(COLUMNS)}")
    if set(frame.attrs) != set(ATTRS):
        raise ValueError(f"archive schema: attrs differ: {set(frame.attrs) ^ set(ATTRS)}")
    if frame.attrs["schema_version"] != SCHEMA_VERSION:
        bad.append(f"schema_version {frame.attrs['schema_version']}")
    if set(frame.attrs["columns"]) != set(COLUMNS):
        bad.append("column metadata doesn't match the columns")
    if str(getattr(frame["timestamp_utc"].dtype, "tz", None)) != "UTC":
        bad.append("timestamp_utc is not UTC")
    if frame["h"].dtype.kind != "i":
        bad.append("h is not an integer")
    bad += [f"{c} is not a float" for c in COLUMNS[2:] if frame[c].dtype.kind != "f"]
    if bad:
        raise ValueError(f"archive schema: {'; '.join(bad)}")
    h = frame["h"]
    t0 = pd.Timestamp(frame.attrs["t0"])
    if h.iloc[-1] != STEPS - 1 or not (h.diff().dropna() == 1).all():
        bad.append(f"h doesn't run hourly to {STEPS - 1}")
    if not (frame["timestamp_utc"] == t0 + pd.to_timedelta(h, unit="h")).all():
        bad.append("timestamp_utc isn't t0 + h")
    future, past = frame[h >= 1], frame[h < 1]
    if frame.loc[h >= 0, "context_price"].notna().any():
        bad.append("a price at or after t0 in the context")
    if past[[*FORECASTS, *BENCHMARKS]].notna().any().any():
        bad.append("a forecast at or before t0")
    if frame[list(CALENDAR)].isna().any().any():
        bad.append("a hole in the calendar")
    for arm in ("C", "C_all", "B"):
        q = future[[f"{arm}_{b}" for b in BANDS]].to_numpy()
        if arm == "B" and np.isnan(q).all():
            continue
        if not np.isfinite(q).all():
            bad.append(f"{arm} is not finite for {STEPS - 1} hours")
        elif (np.diff(q, axis=1) < 0).any():
            bad.append(f"{arm} has crossed quantiles")
    if bad:
        raise ValueError(f"archive schema: {'; '.join(bad)}")


def archive_path(archive: Path, t0: pd.Timestamp) -> Path:
    return archive / f"{t0.tz_convert('UTC'):%Y-%m-%dT%H}Z.parquet"


def inputs_path(path: Path) -> Path:
    return path.with_name(path.name.removesuffix(".parquet") + ".inputs.enc")


def encrypt(data) -> str:
    return consolidate._get_handler().encrypt_and_sign(data)


def decrypt(path: Path):
    """HMAC is verified before decryption."""
    return consolidate._get_handler().decrypt_and_verify(path.read_text())


def load_night(path: Path) -> pd.DataFrame:
    """A night's forecasts and inputs in one frame. Needs the keys in the environment."""
    public = pd.read_parquet(path)
    raw = base64.b64decode(decrypt(inputs_path(path))["parquet_b64"])
    frame = pd.read_parquet(io.BytesIO(raw)).merge(public, on=["timestamp_utc", "h"], how="left")
    frame = frame[list(COLUMNS)]
    frame.attrs = public.attrs
    return frame


def save_night(path: Path, frame: pd.DataFrame) -> None:
    """Inputs first: the public parquet's existence means the night is complete."""
    buffer = io.BytesIO()
    frame[list(INPUTS)].to_parquet(buffer, index=False, compression="zstd")
    secret = encrypt({"parquet_b64": base64.b64encode(buffer.getvalue()).decode()})
    _replace(inputs_path(path), lambda p: p.write_text(secret))
    public = frame.loc[frame["h"] >= 1, list(PUBLIC)].reset_index(drop=True)
    public.attrs = frame.attrs
    _replace(path, lambda p: public.to_parquet(p, index=False, compression="zstd"))


def set_aside(path: Path) -> None:
    os.replace(path, path.with_name(path.name + ".unreadable"))


def read_realised(archive: Path, warnings: list[str] | None = None) -> pd.Series:
    """Recorded prices. With `warnings`, a file that can't be read is named there and
    set aside, so it is refilled and can't stop every later night. No keys raises."""
    consolidate._get_handler()
    prices: dict[str, float] = {}
    for path in sorted(archive.glob("realised-*.enc")):
        try:
            prices.update(decrypt(path))
        except (InvalidSignature, ValueError):
            if warnings is None:
                raise
            logger.warning("Unreadable %s: set aside, and refilled from tonight's prices", path)
            warnings.append(f"{path.name} was unreadable and is refilled")
            set_aside(path)
    return pd.Series(list(prices.values()), dtype=float,
                     index=pd.to_datetime(list(prices), utc=True)).sort_index()


def _replace(path: Path, write: Callable[[Path], None]) -> None:
    tmp = path.with_name(path.name + ".tmp")  # *.tmp is gitignored
    write(tmp)
    with open(tmp, "rb") as f:  # sadalsuud resets uncleanly (augur#40)
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_vintage(path: Path) -> pd.DataFrame | None:
    """An archived night, or None (logged) if the file can't be read."""
    try:
        return pd.read_parquet(path)
    except Exception as exc:  # noqa: BLE001 - one bad file must not stop every later night
        logger.warning("Unreadable archive file %s: %s", path, exc)
        return None


def update_realised(archive: Path, prices: pd.Series, since: pd.Timestamp,
                    warnings: list[str] | None = None) -> pd.Series:
    """Add ENTSO-E hours after `since`; an hour already recorded keeps its value."""
    old = read_realised(archive, warnings)
    new = prices[(prices.index > since) & ~prices.index.isin(old.index)]
    if new.empty:
        return old
    merged = (new if old.empty else pd.concat([old, new])).sort_index()
    for month in sorted(set(new.index.strftime("%Y-%m"))):  # untouched months keep their bytes
        rows = merged[merged.index.strftime("%Y-%m") == month]
        secret = encrypt({t.isoformat(): float(v) for t, v in rows.items()})
        _replace(archive / f"realised-{month}.enc", lambda p: p.write_text(secret))
    hours = pd.DataFrame({"timestamp_utc": [t.isoformat() for t in merged.index]})
    _replace(archive / REALISED_HOURS, lambda p: hours.to_csv(p, index=False))
    return merged


def range_warnings(frame: pd.DataFrame) -> list[str]:
    """Inputs that look like a changed unit or a dead feed.

    The text ends up in the readable file, so it names the limit, never a value.
    """
    out = []
    for column, (low, high) in LIMITS.items():
        lo, hi = frame[column].min(), frame[column].max()
        if lo < low:
            out.append(f"{column} below {low}")
        if hi > high:
            out.append(f"{column} above {high}")
        if lo < low or hi > high:
            logger.warning("%s runs from %.1f to %.1f", column, lo, hi)
    sun = frame.loc[frame["h"] >= 1, "solar_ghi"].dropna()
    if len(sun) == STEPS - 1 and sun.max() < MIN_SOLAR_MAX:
        out.append(f"solar_ghi never above {MIN_SOLAR_MAX}")
    return out


def cqr_history(archive: Path, realised: pd.Series, arm: str, t0: pd.Timestamp) -> list[dict]:
    """Calibration rows of the newest archived vintages before t0, as update_fm keeps them."""
    files = [p for p in sorted(archive.glob("*Z.parquet")) if p < archive_path(archive, t0)]
    rows = []
    for path in files[-MAX_HISTORY_DAYS:]:
        d = read_vintage(path)
        if d is None:
            continue
        d = d[d["h"] >= 1].assign(realized=lambda x: x["timestamp_utc"].map(realised))
        for r in d.dropna(subset=["realized"]).itertuples():
            band = {b: float(getattr(r, f"{arm}_{b}")) for b in BANDS}
            rows.append({"timestamp_utc": r.timestamp_utc.isoformat(), "eval_day": path.name[:10],
                         "realized": float(r.realized), **band,
                         **{f"{b}_raw": v for b, v in band.items()}})
    return rows


def state_forecast(state: dict, arm: str, t0: pd.Timestamp) -> pd.DataFrame | None:
    """A state file's live forecast for this t0, sorted and without CQR, or None."""
    rows = [r for r in state["pending_predictions"] if pd.Timestamp(r.get("t0_utc")) == t0]
    if len(rows) != len(HORIZONS):
        return None
    d = pd.DataFrame(rows)
    ts = pd.to_datetime(d["timestamp_utc"], utc=True)
    # `p10_raw` is the model's unsorted output; sort it, as for the other arms.
    raw = np.sort(d[[f"{b}_raw" for b in BANDS]].to_numpy(dtype=float), axis=1)
    return pd.DataFrame(raw, index=ts, columns=[f"{arm}_{b}" for b in BANDS])


def benchmarks(shadow: dict, profile_path: Path, prices: pd.Series, t0: pd.Timestamp,
               index: pd.DatetimeIndex) -> pd.DataFrame:
    """R, L and N on `index`. A failing one stays empty: it must not cost the night."""
    out = pd.DataFrame(np.nan, index=index, columns=list(BENCHMARKS))
    future = index[index > t0]

    def profile():
        payload = json.loads(profile_path.read_text())
        if pd.Timestamp(payload["metadata"]["t0"]) != t0:
            raise ValueError(f"the profile file is for t0={payload['metadata']['t0']}")
        for band, key in zip(BANDS, ("forecast_lower", "forecast", "forecast_upper")):
            s = pd.Series(payload[key], dtype=float)
            s.index = pd.to_datetime(s.index, utc=True)
            out.loc[future, f"R_{band}"] = s.reindex(future).to_numpy()

    def lightgbm():
        d = state_forecast(shadow, "L", t0)
        if d is None:
            raise ValueError("no LightGBM forecast for this t0")
        out.loc[future, list(d.columns)] = d.reindex(future).to_numpy()

    def naive():
        source = [naive_source_timestamp(ts, t0) for ts in future]
        out.loc[future, "N_p50"] = prices.reindex(source).to_numpy()

    for fill in (profile, lightgbm, naive):
        try:
            fill()
        except Exception as exc:  # noqa: BLE001 - see the docstring
            logger.warning("Benchmark %s left empty: %s", fill.__name__, exc)
    return out


def run_c2_update(
    data_dir: Path,
    parquet_path: Path = DEFAULT_PARQUET,
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    archive: Path = DEFAULT_ARCHIVE,
    forecast_fn: Forecaster | None = None,
    now: pd.Timestamp | None = None,
    profile_path: Path = DEFAULT_PROFILE,
) -> int:
    """One night: realised prices, then both arms on production's t0. Returns the exit code."""
    shadow = load_shadow_state(shadow_dir / SHADOW_STATE_FILENAME)
    if shadow.get("last_t0") is None:
        raise ValueError("production shadow state has no last_t0; run update_shadow first")
    t0 = pd.Timestamp(shadow["last_t0"])
    tau = tau_of(t0)
    now = now or pd.Timestamp(datetime.now(timezone.utc))
    if now < tau:
        raise ValueError(f"run before tau ({tau}): the weather isn't final, and an archive is")
    if (t0 + pd.Timedelta(4, unit="D")).year > LAST_HOLIDAY_YEAR:
        raise ValueError("the runner's HOLIDAYS end in 2027; extend them before this t0")
    archive.mkdir(parents=True, exist_ok=True)

    prices = load_price_history(parquet_path)
    if prices is None:
        raise ValueError(f"no usable prices in {parquet_path}")
    vintages = sorted(archive.glob("*Z.parquet"))
    first = pd.Timestamp(vintages[0].name[:13] + ":00", tz="UTC") if vintages else t0
    file_warnings: list[str] = []
    realised = update_realised(archive, prices, first, file_warnings)

    out = archive_path(archive, t0)
    if out.exists():
        if read_vintage(out) is not None:
            if not inputs_path(out).exists():
                logger.warning("%s has no inputs file; restore it from git", out)
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        set_aside(out)
        if inputs_path(out).exists():
            set_aside(inputs_path(out))

    context = update_fm.build_context(_normalize_parquet_index(pd.read_parquet(parquet_path)), t0)
    table, newest = weather_asof(data_dir, tau)
    weather = LiveWeather(tau, table)
    items = {arm: chronos2_input(arm, context, t0, weather) for arm in ARMS}
    raw = np.asarray((forecast_fn or load_c2_forecaster())(list(items.values())), dtype=float)
    if raw.shape != (len(ARMS), STEPS, len(BANDS)):
        raise ValueError(f"forecast shape {raw.shape}, expected {(len(ARMS), STEPS, len(BANDS))}")
    if not np.isfinite(raw).all():
        raise ValueError(f"non-finite forecast for t0={t0}")

    index = pd.date_range(context.index[0], t0 + pd.Timedelta(STEPS - 1, unit="h"), freq="h")
    frame = pd.DataFrame({"timestamp_utc": index}, index=index)
    frame["h"] = ((index - t0) / pd.Timedelta(1, unit="h")).astype(int)
    frame["context_price"] = context.reindex(index)
    full = items["C_all"]
    for name, past in full["past_covariates"].items():
        frame[name] = np.concatenate([past, full["future_covariates"][name]])
    future = frame["h"] >= 1  # step 0 is t0 itself, whose price production knows
    for arm, q in zip(ARMS, np.sort(raw, axis=2)):
        for i, band in enumerate(BANDS):
            frame.loc[future, f"{arm}_{band}"] = q[1:, i]
    fm_state = load_shadow_state(shadow_dir / update_fm.FM_STATE_FILENAME)
    bolt = state_forecast(fm_state, "B", t0)
    if bolt is None:
        logger.warning("Chronos-Bolt made no forecast for t0=%s; this vintage can't qualify", t0)
    for band in BANDS:
        frame[f"B_{band}"] = np.nan if bolt is None else bolt[f"B_{band}"].reindex(index)
    frame[list(BENCHMARKS)] = benchmarks(shadow, profile_path, prices, t0, index)

    # Both states hold the q of their last run, which is this t0's when a forecast exists.
    cqr = {}
    for arm, state in (("B", fm_state), ("L", shadow)):
        if frame.loc[future, f"{arm}_p50"].notna().any():
            cqr[arm] = {"q": state["last_cqr_q"], "n_calib_days": state["last_cqr_n_calib_days"]}
    for arm in ARMS:
        q, days = compute_cqr_q(cqr_history(archive, realised, arm, t0), t0.strftime("%Y-%m-%d"))
        cqr[arm] = {"q": round(q, 4), "n_calib_days": days}
    coverage = {c: int(frame.loc[future, c].notna().sum()) for c in WEATHER}
    frame = frame.reset_index(drop=True)
    frame.attrs = {
        "schema_version": SCHEMA_VERSION, "columns": COLUMN_META, "interval": INTERVAL,
        "experiment": "EXP-047 Stage 2",
        "t0": t0.isoformat(), "tau": tau.isoformat(),
        "t0_advance_days": shadow.get("t0_advance_days"),
        "t0_held_back_hours": shadow.get("t0_held_back_hours"),
        "made_at": now.isoformat(),
        "models": {"B": [update_fm.MODEL_ID, update_fm.MODEL_REVISION], "C": [C2_ID, C2_REVISION]},
        "benchmarks": {"R": "day-type profile rule (ADR-009), band included", "L": "LightGBM (ADR-006)",
                       "N": "same hour, last day known at t0"},
        "cqr": cqr, "weather_hours": coverage, "weather_newest_file": newest,
        "input_warnings": file_warnings + range_warnings(frame),
    }
    check_schema(frame)
    save_night(out, frame)
    logger.info("Wrote %s; future weather hours %s", out, coverage)
    if min(coverage.values()) < STEPS - 1:
        logger.warning("A weather feed misses forecast hours: %s of %d", coverage, STEPS - 1)
    if frame.attrs["input_warnings"]:
        logger.warning("Input warnings: %s", frame.attrs["input_warnings"])
        return EXIT_INPUT_WARNING
    return EXIT_WEATHER_GAP if min(coverage.values()) < STEPS - 1 else 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--parquet", type=Path, default=DEFAULT_PARQUET)
    ap.add_argument("--shadow-dir", type=Path, default=DEFAULT_SHADOW_DIR)
    ap.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    a = ap.parse_args()
    return run_c2_update(a.data_dir, a.parquet, a.shadow_dir, a.archive)


if __name__ == "__main__":
    from ml.step_exit import exit_now
    exit_now(main)
