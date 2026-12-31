"""Convert the Chronos archive to the Hubverse long layout (ADR-011).

One row per forecast value: model_id, reference_time (t0), horizon, target_time,
target, output_type, output_type_id, value. That is what Hubverse's
`collect_hub()` returns, with times in place of its dates. Quantiles are the
archive's, so without CQR, except `R`, whose band is final. `R_p50` is a mean
and `N_p50` a single price (only in a frame from `load_night`: it is input data): both are point forecasts without an output_type_id.

CLI:
    .venv/bin/python scripts/archive_to_hubverse.py --out forecasts.parquet
    ... --archive ml/shadow/exp051_live --out chronos3.parquet
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

MODELS = {"B": "augur-chronos_bolt", "C": "augur-chronos_2", "C_all": "augur-chronos_2_weather",
          "T_all": "augur-chronos_3_small_weather", "T_WM": "augur-chronos_3_small_regional",
          "WM": "augur-chronos_2_regional",
          "R": "augur-day_type_profile", "L": "augur-lightgbm", "N": "augur-last_known_day"}
LEVELS = {"p10": 0.1, "p50": 0.5, "p90": 0.9}
POINT = {"R_p50": "mean", "N_p50": "median"}
KEYS = ["model_id", "reference_time", "horizon", "target_time", "target",
        "output_type", "output_type_id", "value"]


def to_hubverse(frame: pd.DataFrame) -> pd.DataFrame:
    """One archived night as long rows. Empty forecasts give no rows."""
    future = frame[frame["h"] >= 1]
    parts = []
    for arm, model in MODELS.items():
        for band, level in LEVELS.items():
            column = f"{arm}_{band}"
            if column not in future:
                continue
            parts.append(pd.DataFrame({
                "model_id": model, "reference_time": pd.Timestamp(frame.attrs["t0"]),
                "horizon": future["h"], "target_time": future["timestamp_utc"],
                "target": "NL day-ahead price, EUR/MWh",
                "output_type": POINT.get(column, "quantile"),
                "output_type_id": float("nan") if column in POINT else level,
                "value": future[column]}))
    return pd.concat(parts, ignore_index=True).dropna(subset=["value"])[KEYS]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive", type=Path, default=Path("ml/shadow/exp047_live"))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    files = sorted(a.archive.glob("*Z.parquet"))
    if not files:
        raise SystemExit(f"no archived nights in {a.archive}")
    out = pd.concat([to_hubverse(pd.read_parquet(f)) for f in files], ignore_index=True)
    out.to_parquet(a.out, index=False)
    print(f"{len(files)} nights, {len(out)} rows: {a.out}")


if __name__ == "__main__":
    main()
