#!/usr/bin/env python3
"""How much of an arm's error is the price level, how much the shape of the day.

    .venv/bin/python scripts/error_split.py

EXP-047's 83 scored vintages: MAE as it is, with every 24-hour block's mean corrected,
and with every block's shape corrected; and the share of hours above 300 EUR/MWh.
EXP-052's entry quotes these for C_all. Needs lab/shadow/ (`scripts/link_lab.sh`).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402


def main() -> None:
    d = pd.read_parquet(e52.DUMP.with_name("exp047_chronos2_weather") / "forecasts_score.parquet")
    d = d[d["h"].between(1, 72) & d["arm"].isin(["B", "C", "C_all"])]
    prices = e52.e47.load_price_history(e52.e47.PRICES)
    complete = d["t0"].add(pd.to_timedelta(d["h"], unit="h")).map(prices).notna().groupby(d["t0"]).transform("all")
    d = e52.add_truth(d[complete], prices)
    for arm, g in d.groupby("arm"):
        high = g[g["y"] > 300]
        print(f"{arm:6} {g['t0'].nunique()} vintages  MAE {g['abs'].mean():.1f}  level corrected {g['shape_abs'].mean():.1f}  "
              f"shape corrected {g['level_abs'].mean():.1f}  above 300: {100 * len(high) / len(g):.0f}% of hours, "
              f"{100 * high['abs'].sum() / g['abs'].sum():.0f}% of the error, bias {high['err'].mean():.0f}")


if __name__ == "__main__":
    main()
