"""Nightly Chronos-3 arm with regional weather and market data: EXP-056.

CLI (in the Chronos-3 environment, requirements-chronos3.lock):
    local/venv-chronos3/bin/python -m ml.shadow.update_c3_wm

Pre-commitment: EXP-056 in the experiment backlog. It wins over this file. One arm,
`T_WM`: `T_all`'s model on `WM`'s inputs. The dashboard reads nothing from here.

- **Inputs are WM's by construction**: `C_all`'s from that night's
  `ml/shadow/exp047_live/<t0>Z.inputs.enc` and the added series from
  `ml/shadow/exp054_live/<t0>Z.inputs.enc`, never built again. If either night is
  missing, or `WM` read another version of the first file, there is no forecast.
- **One readable file per t0, written once**, in `ml/shadow/exp056_live/`. It holds
  forecasts only (public repo, ADR-011). `attrs` has the checksum of both inputs files;
  `vintage_counts.py` skips a night where one has changed since.
- **CQR is production's**, from this arm's own files and EXP-047's prices. The columns
  hold the raw sorted band; `attrs["cqr"]` holds q.
- **The format is `docs/output-formats.md`.** Changing it raises SCHEMA_VERSION.

Exit codes: 0 done, or t0 already archived; 1 nothing archived. Gaps and odd values in
the inputs are reported by the regional step.
"""

from __future__ import annotations

import argparse
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ml.shadow import update_c2 as c2
from ml.shadow import update_c3 as c3
from ml.shadow import update_wm as wm
from ml.shadow.update_shadow import DEFAULT_SHADOW_DIR, SHADOW_STATE_FILENAME, compute_cqr_q, load_shadow_state

logger = logging.getLogger(__name__)

DEFAULT_ARCHIVE = c2.DEFAULT_ARCHIVE.with_name("exp056_live")
FORECASTS = tuple(f"T_WM_{band}" for band in c2.BANDS)
COLUMNS = ("timestamp_utc", "h", *FORECASTS)
SCHEMA_VERSION = 1


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_c3_wm_update(
    shadow_dir: Path = DEFAULT_SHADOW_DIR,
    inputs_archive: Path = c2.DEFAULT_ARCHIVE,
    wm_archive: Path = wm.DEFAULT_ARCHIVE,
    archive: Path = DEFAULT_ARCHIVE,
    forecast_fn: c3.Forecaster | None = None,
    now: pd.Timestamp | None = None,
) -> int:
    """One night: T_WM on production's t0, from the inputs WM had."""
    t0 = pd.Timestamp(load_shadow_state(shadow_dir / SHADOW_STATE_FILENAME)["last_t0"])
    now = now or pd.Timestamp(datetime.now(timezone.utc))
    out = c2.archive_path(archive, t0)
    if out.exists():
        if c2.read_vintage(out) is not None:
            logger.info("t0=%s is already archived; the first run stands", t0)
            return 0
        c2.set_aside(out)
    base, regional = c2.archive_path(inputs_archive, t0), c2.archive_path(wm_archive, t0)
    for path, arm in ((base, "Chronos-2"), (regional, "regional")):
        if not path.exists():
            raise ValueError(f"no {arm} archive for t0={t0}, so no inputs")
    base_sha, added_sha = sha256(c2.inputs_path(base)), sha256(c2.inputs_path(regional))
    if pd.read_parquet(regional).attrs["inputs_sha256"] != base_sha:
        raise ValueError(f"WM read another version of the Chronos-2 inputs for t0={t0}")
    night, added = c2.load_night(base), wm.load_added(regional)
    if not added[["timestamp_utc", "h"]].equals(night[["timestamp_utc", "h"]]):
        raise ValueError(f"the two inputs files of t0={t0} hold different hours")

    raw = np.asarray((forecast_fn or c3.load_c3_forecaster())(wm.model_input(night, added)), dtype=float)
    if raw.shape != (c2.STEPS, len(c2.BANDS)):
        raise ValueError(f"forecast shape {raw.shape}, expected {(c2.STEPS, len(c2.BANDS))}")
    if not np.isfinite(raw).all():
        raise ValueError(f"non-finite forecast for t0={t0}")

    frame = night.loc[night["h"] >= 1, ["timestamp_utc", "h"]].reset_index(drop=True)
    frame[list(FORECASTS)] = np.sort(raw, axis=1)[1:]  # step 0 is t0 itself
    q, days = compute_cqr_q(c2.cqr_history(archive, c2.read_realised(inputs_archive), "T_WM", t0),
                            t0.strftime("%Y-%m-%d"))
    frame.attrs = {
        "schema_version": SCHEMA_VERSION, "experiment": "EXP-056",
        "columns": {c: c2.COLUMN_META.get(c, c2.PRICE) for c in COLUMNS}, "interval": c2.INTERVAL,
        "t0": t0.isoformat(), "tau": night.attrs["tau"], "made_at": now.isoformat(),
        "models": {"T_WM": [c3.C3_ID, c3.C3_REVISION, f"chronos-forecasting {c3.C3_PACKAGE}"]},
        "inputs_sha256": base_sha, "added_inputs_sha256": added_sha,
        "cqr": {"T_WM": {"q": round(q, 4), "n_calib_days": days}},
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
    ap.add_argument("--wm-archive", type=Path, default=wm.DEFAULT_ARCHIVE)
    ap.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    a = ap.parse_args()
    return run_c3_wm_update(a.shadow_dir, a.inputs_archive, a.wm_archive, a.archive)


if __name__ == "__main__":
    from ml.step_exit import exit_now
    exit_now(main)
