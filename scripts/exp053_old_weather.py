#!/usr/bin/env python3
"""EXP-053 without the nights whose C_all weather came from another location.

    .venv/bin/python scripts/exp053_old_weather.py

The as-of table of 2026-12-12 predates augur#55 (2026-12-29): where an EDH file lacked
Borssele (wind) or Rotterdam (sun), another Dutch place was used. AFFECTED holds the
first forecast days whose weather differs from the corrected build, found on 2026-12-30
by comparing `ml.shadow.update_lear.weather_history` with that table for all 370 days.
Only the forecast hours are compared: a context can still hold a few such hours.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402
from ml.shadow.lear_arms import origin_of  # noqa: E402

AFFECTED = """
2025-12-09 2025-12-11 2025-12-15 2025-12-20 2025-12-24 2025-12-25 2025-12-26 2026-01-11 2026-01-24
2026-01-28 2026-02-02 2026-02-05 2026-02-08 2026-02-11 2026-02-15 2026-02-18 2026-02-20 2026-02-26
2026-03-08 2026-03-22 2026-03-25 2026-03-26 2026-04-07 2026-04-09 2026-04-28 2026-05-02 2026-05-22
""".split()


def main() -> None:
    d = pd.read_parquet(e52.DUMP.with_name("exp053_confirm") / "forecasts.parquet")
    d = e52.add_truth(d, e52.scored_prices())
    night = d.groupby(["t0", "arm"])["abs"].mean().unstack()
    hit = pd.Series([str(origin_of(t).date()) in AFFECTED for t in night.index], index=night.index)
    for name, g in (("all", night), ("affected", night[hit]), ("others", night[~hit])):
        print(f"{name:8} {len(g):3} nights  C_all {g[''].mean():.2f}  WM {g['WM'].mean():.2f}  ratio {g['WM'].mean() / g[''].mean():.3f}")
    print("test on the others:", e52.e47.dm(night[~hit], "WM", ""))


if __name__ == "__main__":
    main()
