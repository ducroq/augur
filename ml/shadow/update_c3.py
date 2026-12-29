"""Nightly Chronos-3 arm beside the Chronos-2 arms: EXP-051 Step 3.

CLI (in its own environment, requirements-chronos3.lock):
    local/venv-chronos3/bin/python -m ml.shadow.update_c3

Pre-commitment: `docs/experiment-backlog.md`, EXP-051. It wins over this file.
One arm, `T_all`: Chronos-3-small on production's `t0`. The dashboard reads
nothing from here.

- **Inputs are C_all's by construction**: they are read from that night's
  `ml/shadow/exp047_live/<t0>Z.inputs.enc`, never built again. No archive for
  this t0 means no forecast.
- **Its own environment**, because EXP-047 fixes what the nightly job's arms
  run on. A run on another package version is refused.
- **One readable file per t0, written once**, in `ml/shadow/exp051_live/`. It
  holds forecasts only (public repo, ADR-011). `attrs["made_at"]` shows whether
  the forecast was live; `vintage_counts.py` skips one made at or after t0, and
  one whose `inputs_sha256` isn't the inputs file C_all has now (a rebuilt night).
- **CQR is production's**, from this arm's own files and EXP-047's prices. The
  columns hold the raw sorted band; `attrs["cqr"]` holds q.
- **The format is `docs/output-formats.md`.** Changing it raises SCHEMA_VERSION.

Exit codes: 0 done, or t0 already archived; 1 nothing archived.
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ml.shadow import update_c2 as c2
from ml.shadow import update_fm
from ml.shadow.update_shadow import DEFAULT_SHADOW_DIR, SHADOW_STATE_FILENAME, compute_cqr_q, load_shadow_state

logger = logging.getLogger(__name__)

# Pinned by EXP-051: a change is a new arm.
C3_ID, C3_REVISION = "amazon/chronos-3-small", "970fce788f2d59b637d65c748afc6e6ee580a14c"
C3_PACKAGE = "3.0.0"
DEFAULT_ARCHIVE = c2.DEFAULT_ARCHIVE.with_name("exp051_live")
COVARIATES = (*c2.CALENDAR, *c2.WEATHER)
FORECASTS = tuple(f"T_all_{band}" for band in c2.BANDS)
COLUMNS = ("timestamp_utc", "h", *FORECASTS)
SCHEMA_VERSION = 1

# one Chronos input -> (STEPS, 3) quantiles
Forecaster = Callable[[dict], np.ndarray]


def load_c3_forecaster() -> Forecaster:
    if version("chronos-forecasting") != C3_PACKAGE:
        raise ValueError(f"chronos-forecasting is {version('chronos-forecasting')}, EXP-051 fixes {C3_PACKAGE}")
    import torch
    from chronos import Chronos3Pipeline

    torch.set_num_threads(update_fm.TORCH_THREADS)
    pipeline = Chronos3Pipeline.from_pretrained(
        C3_ID, revision=C3_REVISION, device_map="cpu", dtype=torch.float32)

    def forecast(item: dict) -> np.ndarray:
        q, _mean = pipeline.predict_quantiles([item], prediction_length=c2.STEPS, quantile_levels=c2.Q)
        return np.asarray(q[0])[0]

    return forecast


def item_from_night(night: pd.DataFrame) -> dict:
    """C_all's model input, rebuilt from its archived columns."""
    past, future = night[night["h"] < 0], night[night["h"] >= 0]
    if len(future) != c2.STEPS or past.empty:
        raise ValueError(f"the archived inputs have {len(past)} past and {len(future)} future hours")

    def values(frame, column):
        return frame[column].to_numpy(dtype=np.float32)

    return {"target": values(past, "context_price"),
            "past_covariates": {c: values(past, c) for c in COVARIATES},
            "future_covariates": {c: values(future, c) for c in COVARIATES}}


def run_c3_update(
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    inputs_archive: Path = c2.DEFAULT_ARCHIVE,
    archive: Path = DEFAULT_ARCHIVE,
    forecast_fn: Forecaster | None = None,
    now: pd.Timestamp | None = None,
) -> int:
    """One night: T_all on production's t0, from the Chronos-2 archive's inputs."""
    t0 = pd.Timestamp(load_shadow_state(shadow_dir / SHADOW_STATE_FILENAME)["last_t0"])
    now = now or pd.Timestamp(datetime.now(timezone.utc))
    out = c2.archive_path(archive, t0)
    if out.exists():
        if c2.read_vintage(out) is not None:
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        c2.set_aside(out)
    source = c2.archive_path(inputs_archive, t0)
    if not source.exists():
        raise ValueError(f"no Chronos-2 archive for t0={t0}, so no inputs")
    night = c2.load_night(source)

    raw = np.asarray((forecast_fn or load_c3_forecaster())(item_from_night(night)), dtype=float)
    if raw.shape != (c2.STEPS, len(c2.BANDS)):
        raise ValueError(f"forecast shape {raw.shape}, expected {(c2.STEPS, len(c2.BANDS))}")
    if not np.isfinite(raw).all():
        raise ValueError(f"non-finite forecast for t0={t0}")

    frame = night.loc[night["h"] >= 1, ["timestamp_utc", "h"]].reset_index(drop=True)
    frame[list(FORECASTS)] = np.sort(raw, axis=1)[1:]  # step 0 is t0 itself
    q, days = compute_cqr_q(c2.cqr_history(archive, c2.read_realised(inputs_archive), "T_all", t0),
                            t0.strftime("%Y-%m-%d"))
    frame.attrs = {
        "schema_version": SCHEMA_VERSION, "experiment": "EXP-051",
        "columns": {c: c2.COLUMN_META.get(c, c2.PRICE) for c in COLUMNS}, "interval": c2.INTERVAL,
        "t0": t0.isoformat(), "tau": night.attrs["tau"], "made_at": now.isoformat(),
        "models": {"T_all": [C3_ID, C3_REVISION, f"chronos-forecasting {C3_PACKAGE}"]},
        "inputs_sha256": hashlib.sha256(c2.inputs_path(source).read_bytes()).hexdigest(),
        "cqr": {"T_all": {"q": round(q, 4), "n_calib_days": days}},
    }
    archive.mkdir(parents=True, exist_ok=True)
    c2._replace(out, lambda p: frame.to_parquet(p, index=False, compression="zstd"))
    logger.info("Wrote %s", out)
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--shadow-dir", type=Path, default=DEFAULT_SHADOW_DIR)
    ap.add_argument("--inputs-archive", type=Path, default=c2.DEFAULT_ARCHIVE)
    ap.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    a = ap.parse_args()
    return run_c3_update(a.shadow_dir, a.inputs_archive, a.archive)


def exit_now(run: Callable[[], int]) -> None:
    """Run, then leave without Python's own shutdown.

    On sadalsuud 2 of 72 runs finished their work and then hung while Python
    shut down, with its library threads waiting on each other (2026-12-29). In
    the nightly job that is a 10-minute delay and a false alarm. The archive is
    already synced to disk by then.
    """
    try:
        rc = run()
    except Exception:  # noqa: BLE001 - reported, and the exit code says so
        logger.exception("Chronos-3 arm failed")
        rc = 1
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(rc)


if __name__ == "__main__":
    exit_now(main)
