#!/usr/bin/env python3
"""EXP-056's planning numbers: Chronos-3 with WM's inputs (T_WM) on the 314 nights of EXP-055.

    .venv/bin/python scripts/exp056_power.py

Against WM and against Chronos-Bolt (B): the gain in every 90-night window, and the gain
that 90 nights show with 80% power (one-sided 5%). B is stored for 128 spring nights
(EXP-053) and 106 autumn ones (EXP-047). Written before any live T_WM forecast; the entry
quotes the output. Needs the forecasts under lab/shadow/ (`scripts/link_lab.sh`).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402
import exp055_chronos3_wm as e55  # noqa: E402
from ml.shadow.metrics import diebold_mariano  # noqa: E402

NIGHTS = 90
KEEP = ["t0", "arm", "h", *e55.BANDS]


def main() -> None:
    bolt = pd.concat([pd.read_parquet(e55.SPRING_DUMP), pd.read_parquet(e52.e47.DUMP / "forecasts_score.parquet")])
    d = pd.concat([pd.read_parquet(e55.DUMP / "forecasts.parquet")[KEEP], e55.stored_c2(), bolt[bolt["arm"] == "B"][KEEP]])
    prices = e52.scored_prices()
    y = (d["t0"] + pd.to_timedelta(d["h"], unit="h")).map(prices)
    night = (d["p50"] - y).abs().groupby([d["t0"], d["arm"]]).mean().unstack().sort_index()
    for other in ("WM", "B"):
        n = night[["T_WM", other]].dropna()
        w = n.rolling(NIGHTS).mean().dropna()
        gain = 100 * (1 - w["T_WM"] / w[other])
        print(f"against {other}: {len(n)} nights, gain {100 * (1 - n['T_WM'].mean() / n[other].mean()):.1f}%; "
              f"in {len(gain)} windows of {NIGHTS}: {gain.min():.1f}% to {gain.max():.1f}%, "
              f"at least 3% in {100 * (gain >= 3).mean():.0f}% of them")
        diff = (n[other] - n["T_WM"]).mean()
        for lag in e52.e47.LAGS:
            stat = diebold_mariano(n[other].to_numpy(), n["T_WM"].to_numpy(), hac_lags=lag).statistic
            se = abs(diff / stat) * np.sqrt(len(n) / NIGHTS)
            print(f"  lag {lag}: 80% power at a gain of {100 * 2.49 * se / n[other].mean():.1f}%")


if __name__ == "__main__":
    main()
