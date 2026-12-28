"""Nightly Chronos-2 arms beside Chronos-Bolt: EXP-047 Stage 2 (augur#53).

CLI:
    python -m ml.shadow.update_c2 --data-dir ~/local_dev/energydatahub/data

Pre-commitment: `docs/experiment-backlog.md`, EXP-047, "Stage 2, live". It wins
over this file. Two arms on production's `t0`: `C` (prices only) and `C_all`
(plus weather and calendar). The dashboard reads nothing from here.

- **Inputs are Stage 1's own code**, imported from the runner, so the live and
  the offline arms can't drift apart. Context and revision are pinned: a change
  is a new arm.
- **Weather is as known at tau** (23:00 UTC on the day before t0's Dutch date),
  dated by EDH's commits. On a night when EDH publishes after tau, the prices
  are new and the weather is the previous publish. That is the pinned Method.
- **One parquet per t0, written once** in `ml/shadow/exp047_live/`: the context,
  the future inputs, both arms, and Chronos-Bolt's live forecast of the same
  night, whose own state keeps 30 days only. A rerun on the same t0 never
  replaces it. `attrs` holds the metadata, `made_at` included: a repeated t0
  archived after t0 has passed isn't live, and `vintage_counts.py` skips it.
- **`realised.csv`** collects ENTSO-E prices for good; a recorded hour stays.
- **CQR is production's**, per arm, recomputed from those files. The columns
  hold the raw sorted band; `attrs["cqr"]` holds each arm's q.

Exit codes: 0 done (or t0 already archived); 3 archived, but a weather feed
missed some of the 72 forecast hours. The feeds reach 7 to 10 days, so a gap
means a feed stopped days ago.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ml.data import asof
from ml.shadow import update_fm
from ml.shadow.evaluate_shadow import load_price_history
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
REALISED = "realised.csv"
ARMS = ("C", "C_all")
BANDS = ("p10", "p50", "p90")
ASOF_HOURS = 96  # tau is up to 23 h before t0, and the inputs run to t0 + 72 h
EXIT_WEATHER_GAP = 3
LAST_HOLIDAY_YEAR = 2027  # the runner's HOLIDAYS stop there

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


def archive_path(archive: Path, t0: pd.Timestamp) -> Path:
    return archive / f"{t0.tz_convert('UTC'):%Y-%m-%dT%H}Z.parquet"


def read_realised(archive: Path) -> pd.Series:
    path = archive / REALISED
    if not path.exists():
        return pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    frame = pd.read_csv(path)
    return pd.Series(frame["price_eur_mwh"].to_numpy(dtype=float),
                     index=pd.to_datetime(frame["timestamp_utc"], utc=True))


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


def update_realised(archive: Path, prices: pd.Series, since: pd.Timestamp) -> pd.Series:
    """Add ENTSO-E hours after `since`; an hour already recorded keeps its value."""
    old = read_realised(archive)
    new = prices[(prices.index > since) & ~prices.index.isin(old.index)]
    if new.empty:
        return old
    merged = (new if old.empty else pd.concat([old, new])).sort_index()
    frame = pd.DataFrame({"timestamp_utc": [t.isoformat() for t in merged.index],
                          "price_eur_mwh": merged.to_numpy()})
    _replace(archive / REALISED, lambda p: frame.to_csv(p, index=False))
    return merged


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


def bolt_forecast(shadow_dir: Path, t0: pd.Timestamp) -> tuple[pd.DataFrame | None, dict]:
    """Chronos-Bolt's live forecast for this t0, or None if it made none."""
    state = load_shadow_state(shadow_dir / update_fm.FM_STATE_FILENAME)
    rows = [r for r in state["pending_predictions"] if pd.Timestamp(r.get("t0_utc")) == t0]
    if len(rows) != len(HORIZONS):
        return None, {}
    d = pd.DataFrame(rows)
    ts = pd.to_datetime(d["timestamp_utc"], utc=True)
    # `p10_raw` is the model's unsorted output; sort it, as for the other arms.
    raw = np.sort(d[[f"{b}_raw" for b in BANDS]].to_numpy(dtype=float), axis=1)
    return (pd.DataFrame(raw, index=ts, columns=[f"B_{b}" for b in BANDS]),
            {"q": rows[0]["cqr_q"], "n_calib_days": rows[0]["cqr_n_calib_days"]})


def run_c2_update(
    data_dir: Path,
    parquet_path: Path = DEFAULT_PARQUET,
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    archive: Path = DEFAULT_ARCHIVE,
    forecast_fn: Forecaster | None = None,
    now: pd.Timestamp | None = None,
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
    realised = update_realised(archive, prices, first)

    out = archive_path(archive, t0)
    if out.exists():
        if read_vintage(out) is not None:
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        os.replace(out, out.with_name(out.name + ".unreadable"))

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
    bolt, bolt_cqr = bolt_forecast(shadow_dir, t0)
    if bolt is None:
        logger.warning("Chronos-Bolt made no forecast for t0=%s; this vintage can't qualify", t0)
    for band in BANDS:
        frame[f"B_{band}"] = np.nan if bolt is None else bolt[f"B_{band}"].reindex(index)

    cqr = {"B": bolt_cqr}
    for arm in ARMS:
        q, days = compute_cqr_q(cqr_history(archive, realised, arm, t0), t0.strftime("%Y-%m-%d"))
        cqr[arm] = {"q": round(q, 4), "n_calib_days": days}
    coverage = {c: int(frame.loc[future, c].notna().sum()) for c in WEATHER}
    frame = frame.reset_index(drop=True)
    frame.attrs = {
        "experiment": "EXP-047 Stage 2",
        "t0": t0.isoformat(), "tau": tau.isoformat(),
        "t0_advance_days": shadow.get("t0_advance_days"),
        "t0_held_back_hours": shadow.get("t0_held_back_hours"),
        "made_at": now.isoformat(),
        "models": {"B": [update_fm.MODEL_ID, update_fm.MODEL_REVISION], "C": [C2_ID, C2_REVISION]},
        "cqr": cqr, "weather_hours": coverage, "weather_newest_file": newest,
    }
    _replace(out, lambda p: frame.to_parquet(p, index=False, compression="zstd"))
    logger.info("Wrote %s; future weather hours %s", out, coverage)
    if min(coverage.values()) < STEPS - 1:
        logger.warning("A weather feed misses forecast hours: %s of %d", coverage, STEPS - 1)
        return EXIT_WEATHER_GAP
    return 0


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
    sys.exit(main())
