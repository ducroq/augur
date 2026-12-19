#!/usr/bin/env python3
"""How good are the price fallbacks, and what did the nightly job store for a day?

Regenerates the fallback numbers in docs/model-progress-log.md 2026-12-19 and in
ml/data/consolidate.py (MAE and bias of elspot and epex against ENTSO-E's hourly
mean; files with sub-hourly stamps). For --day it reads the stored parquet, not a
rebuild, and prints each source's own mean beside it. Read-only. Needs the EDH archive and its
keys, so run it on sadalsuud, from ~/local_dev/augur, with .env sourced:

    set -a; . ./.env; set +a
    PYTHONPATH=. .venv/bin/python scripts/price_source_check.py --data-dir ~/local_dev/energydatahub/data --day 2026-12-19
"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from ml.data import consolidate as c


def load_sources(files):
    """{source: hourly mean Series}, {source: files with a stamp off the hour}."""
    prices = {k: {} for k in c.WHOLESALE_SOURCES}
    sub = dict.fromkeys(c.WHOLESALE_SOURCES, 0)
    for f in files:
        data = c._unwrap_v22_envelope(c.load_json_file(f))
        for k in c.WHOLESALE_SOURCES:
            merged, _ = c._merge_wholesale({k: data.get(k)})
            sub[k] += any(ts.minute for ts in merged)
            prices[k].update(merged)
    return {k: hourly(v) for k, v in prices.items()}, sub


def hourly(prices):
    s = pd.Series(prices, dtype=float)
    s.index = pd.DatetimeIndex(s.index, tz="UTC") if s.empty else s.index
    return s.sort_index().resample("h").mean()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--day", action="append", default=[], type=date.fromisoformat,
                    help="Dutch delivery day (YYYY-MM-DD), repeatable")
    ap.add_argument("--parquet", type=Path, default=c.OUTPUT_DEFAULT)
    args = ap.parse_args()

    files = c.glob_sorted(args.data_dir, "*_energy_price_forecast.json")
    if not files:
        raise SystemExit(f"CANNOT CHECK: no price files in {args.data_dir}")
    src, sub = load_sources(files)
    print(f"{len(files)} files; files with sub-hourly stamps: {sub}")
    for k in ("elspot", "epex"):
        x = pd.concat([src[k], src["entsoe"]], axis=1, keys=["s", "e"]).dropna()
        d = x.s - x.e
        print(f"{k}: n={len(x)} bias {d.mean():+.2f} MAE {d.abs().mean():.2f} EUR/MWh against ENTSO-E")

    if args.day:
        df = pd.read_parquet(args.parquet)

        def mean(s, day):
            hit = s[s.index.tz_convert("Europe/Amsterdam").date == day].dropna()
            return f"{hit.mean():.2f} ({len(hit)}h)" if len(hit) else "none"

        for day in args.day:
            print(f"{day}: stored {mean(df['price_eur_mwh'], day)}, "
                  f"ENTSO-E share {mean(df['price_is_entsoe'], day)} | sources: "
                  + ", ".join(f"{k} {mean(src[k], day)}" for k in src))


if __name__ == "__main__":
    main()
