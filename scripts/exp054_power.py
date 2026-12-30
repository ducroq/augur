#!/usr/bin/env python3
"""EXP-054's planning numbers: WM against C_all on the 314 nights of EXP-052 and EXP-053.

    .venv/bin/python scripts/exp054_power.py

Prints the gain in every 90-night window, the gain per month, and the gain that 90
nights show with 80% power (one-sided 5%). Written before any live WM forecast; the
entry quotes the output. Needs the forecasts under lab/shadow/ (`scripts/link_lab.sh`).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402
from ml.shadow.metrics import diebold_mariano  # noqa: E402

NIGHTS = 90


def main() -> None:
    files = (e52.DUMP / "forecasts_score.parquet", e52.DUMP.with_name("exp053_confirm") / "forecasts.parquet")
    d = pd.concat([f[f["arm"].isin(["", "WM"])] for f in map(pd.read_parquet, files)])
    d = e52.add_truth(d, e52.scored_prices())
    night = (d["p50"] - d["y"]).abs().groupby([d["t0"], d["arm"]]).mean().unstack().sort_index()
    windows = night.rolling(NIGHTS).mean().dropna()
    gain = 100 * (1 - windows["WM"] / windows[""])
    print(f"{len(night)} nights; gain over C_all in {len(gain)} windows: {gain.min():.1f}% to {gain.max():.1f}%")
    month = night.groupby(night.index.strftime("%Y-%m")).mean()
    print((100 * (1 - month["WM"] / month[""])).round(1).to_string())
    diff = (night[""] - night["WM"]).mean()
    for lag in e52.e47.LAGS:
        stat = diebold_mariano(night[""].to_numpy(), night["WM"].to_numpy(), hac_lags=lag).statistic
        se = abs(diff / stat) * np.sqrt(len(night) / NIGHTS)
        print(f"lag {lag}: 80% power at a gain of {100 * 2.49 * se / night[''].mean():.1f}%")


if __name__ == "__main__":
    main()
