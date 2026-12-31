#!/usr/bin/env python3
"""EXP-056's check before the first night: the nightly step against EXP-055's forecasts.

For three past nights it writes the archives of EXP-047 and EXP-054 to a temporary folder,
from the tables EXP-055 used, runs `ml.shadow.update_c3_wm` on them with the real model, and
compares the forecast with the stored one. Passes at a largest difference of 0.01 EUR/MWh.
Reads no price error. It uses throwaway keys, never the real ones.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos3/bin/python -W ignore scripts/exp056_check.py
"""
import base64
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp052_factorial as e52  # noqa: E402
import exp055_chronos3_wm as e55  # noqa: E402
from ml.shadow import update_c2 as c2, update_c3 as c3, update_c3_wm as step, update_wm as wm  # noqa: E402
from ml.shadow.update_shadow import SHADOW_STATE_FILENAME  # noqa: E402

DAYS = ("2026-03-16", "2026-07-15", "2026-11-16")
MAX_DIFF = 0.01


def base_night(inputs: e52.Inputs, t0: pd.Timestamp) -> pd.DataFrame:
    """C_all's input as the Chronos-2 step stores it, with empty forecasts."""
    item = inputs.item("", t0)
    n = len(item["target"])
    frame = pd.DataFrame({"timestamp_utc": pd.date_range(t0 - n * pd.Timedelta(1, unit="h"), periods=n + c2.STEPS, freq="h")})
    frame["h"] = np.arange(-n, c2.STEPS)
    frame["context_price"] = np.concatenate([item["target"], np.full(c2.STEPS, np.nan)])
    for name, past in item["past_covariates"].items():
        frame[name] = np.concatenate([past, item["future_covariates"][name]])
    frame = frame.reindex(columns=list(c2.COLUMNS))
    frame.attrs = {"tau": c2.tau_of(t0).isoformat(), "t0": t0.isoformat()}
    return frame


def main() -> int:
    for name in ("ENCRYPTION_KEY_B64", "HMAC_KEY_B64"):
        os.environ[name] = base64.b64encode(os.urandom(32)).decode()
    stored = pd.read_parquet(e55.DUMP / "forecasts.parquet")
    stored = stored[stored["arm"] == "T_WM"]
    t0s = [t for d in DAYS for t in e52.e47.vintages((d, d))]
    inputs = e52.Inputs(t0s)
    points = e52.by_tau(e52.WIDE, sum(e52.MEANS.values(), []), {c2.tau_of(t) for t in t0s})
    model, worst = c3.load_c3_forecaster(), 0.0
    for t0 in t0s:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "c2").mkdir()
            (tmp / SHADOW_STATE_FILENAME).write_text(json.dumps({"last_t0": t0.isoformat()}))
            c2.save_night(c2.archive_path(tmp / "c2", t0), base_night(inputs, t0))
            wm.run_wm_update(tmp, tmp, tmp / "c2", tmp / "wm", lambda items: np.zeros((1, c2.STEPS, 3)),
                             lambda d, tau: (points[tau], inputs.market[tau], {}, []))
            step.run_c3_wm_update(tmp, tmp / "c2", tmp / "wm", tmp / "out", model)
            got = pd.read_parquet(c2.archive_path(tmp / "out", t0))
        want = stored[stored["t0"] == t0].sort_values("h")
        diff = float(np.abs(got[list(step.FORECASTS)].to_numpy() - want[e55.BANDS].to_numpy()).max())
        print(f"{t0}: {len(got)} hours, largest difference {diff:.6f} EUR/MWh", flush=True)
        worst = max(worst, diff if len(got) == len(want) == 72 and np.isfinite(diff) else np.inf)
    print("PASS" if worst <= MAX_DIFF else "FAIL")
    return 0 if worst <= MAX_DIFF else 1


if __name__ == "__main__":
    sys.exit(main())
