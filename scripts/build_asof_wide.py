#!/usr/bin/env python3
"""As-of table of every weather location in the EDH files (for EXP-052).

Same rules as `ml/data/asof.py --availability commit`, but one column per location:
`wind:` (80 m, offshore points, m/s), `wind10:` (10 m, land points), `ghi:` and
`temp:`. Column `t0` holds tau, as in that table. Read-only on the EDH archive.
Needs the keys, so run it on sadalsuud, from ~/local_dev/augur, with .env sourced:

    PYTHONPATH=. .venv/bin/python -W ignore scripts/build_asof_wide.py \\
        --data-dir ~/local_dev/energydatahub/data --start 2025-12-03 --end 2026-12-08 --out /path/wide.parquet

The committed runs of EXP-052 read ~/lab/augur/data/asof/asof_wide_h96_2026-12-08.parquet.
"""
import argparse
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ml.data import asof
from ml.data import consolidate as c

FEEDS = {"*_wind_forecast.json": {"wind": "wind_speed_80m"}, "*_solar_forecast.json": {"ghi": "ghi"},
         "*_weather_forecast_multi_location.json": {"temp": "temperature", "wind10": "wind_speed"}}
WORKERS = 6


def read_file(job) -> tuple[str, dict]:
    path, fields = job
    data = c._unwrap_v22_envelope(c.load_json_file(path))
    if "wind" in fields:
        data = data.get("offshore_wind") or {}
    out = {}
    for location, hours in (data.get("data", data) or {}).items():
        if not (isinstance(hours, dict) and re.search(r"_[A-Z]{2}$", location)):
            continue
        for kind, field in fields.items():
            s = {}
            for ts, row in hours.items():
                v = row.get(field) if isinstance(row, dict) else None
                v = c.resolve_weather_value(v) if isinstance(v, dict) else v
                if isinstance(v, (int, float)):
                    s[pd.Timestamp(ts).tz_convert("UTC")] = float(v)
            if s:
                out[f"{kind}:{location}"] = pd.Series(s)
    return path.name, out


def table(job) -> pd.DataFrame:
    parsed, taus, hours = job
    return asof.build_asof(parsed, taus, horizon_hours=hours).astype({"column": str, "value": "float32"})


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--start", required=True, help="date of the first tau (23:00 UTC)")
    ap.add_argument("--end", required=True)
    ap.add_argument("--horizon-hours", type=int, default=96)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    added = asof.commit_times(a.data_dir)
    jobs = [(f, fields) for pattern, fields in FEEDS.items() for f in sorted(a.data_dir.glob(pattern))
            if asof.file_stamp(f) and f.name in added]
    parsed: dict[str, list] = {}
    taus = list(pd.date_range(f"{a.start} 23:00", f"{a.end} 23:00", freq="D", tz="UTC"))
    with ProcessPoolExecutor(WORKERS) as pool:
        for name, columns in pool.map(read_file, jobs, chunksize=8):
            stamp = max(asof.file_stamp(Path(name)), added[name])
            for column, series in columns.items():
                parsed.setdefault(column, []).append((stamp, name, series))
        for files in parsed.values():
            files.sort(key=lambda x: x[:2])
        parts = list(pool.map(table, [({k: v}, taus, a.horizon_hours) for k, v in sorted(parsed.items())]))
    out = pd.concat(parts, ignore_index=True)
    if len(asof.leaks(out)):
        raise SystemExit("a value comes from a file that arrived after its tau; nothing written")
    out[["t0", "column", "target_ts_utc", "value", "source_stamp"]].to_parquet(a.out, compression="zstd", index=False)
    print(f"{len(out)} rows, {out['column'].nunique()} columns, {len(jobs)} files")


if __name__ == "__main__":
    main()
