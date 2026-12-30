#!/usr/bin/env python3
"""As-of tables of the wider EDH inputs (for EXP-052 and EXP-053).

Same rules as `ml/data/asof.py --availability commit`. Column `t0` holds tau, as in
that table. `--set weather`: one column per location, `wind:` (80 m, offshore points,
m/s), `wind10:` (10 m, land points), `ghi:` and `temp:`. `--set market`: the feeds in
MARKET, one column per series; a daily gas close is stored at its own date, 00:00
Dutch time, and the reader decides from when it counts. Read-only on the EDH archive.
Needs the keys, so run it on sadalsuud, from ~/local_dev/augur, with .env sourced:

    PYTHONPATH=. .venv/bin/python -W ignore scripts/build_asof_wide.py \\
        --data-dir ~/local_dev/energydatahub/data --start 2025-12-03 --end 2026-12-08 --out /path/wide.parquet

`ml/shadow/update_wm.py` uses `build` every night (EXP-054). The experiments read ~/lab/augur/data/asof/asof_{wide,market}_h96_2026-12-08.parquet.
"""
import argparse
import logging
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ml.data import asof
from ml.data import consolidate as c

FEEDS = {"*_wind_forecast.json": {"wind": "wind_speed_80m"}, "*_solar_forecast.json": {"ghi": "ghi"},
         "*_weather_forecast_multi_location.json": {"temp": "temperature", "wind10": "wind_speed"}}
logger = logging.getLogger(__name__)

# file pattern -> {column prefix: regex on the path of a series inside `data`}
MARKET = {
    "*_market_proxies.json": {"gas": r"^gas_ttf/history$"},
    "*_market_history.json": {"gas": r"^gas_ttf/data$"},
    "*_energy_price_forecast.json": {"price": r"^entsoe_de/data$"},
    "*_load_forecast.json": {"load": r"^(NL|DE_LU)/load_forecast$"},
    "*_wind_forecast.json": {"windmw": r"^entsoe_wind_generation/data/(NL|DE_LU)/wind_total$"},
    "*_generation_mix.json": {"mix": r"^(NL|DE_LU|BE)/(fossil_gas|fossil_hard_coal|nuclear)_actual$"},
    "*_generation_forecast.json": {"mix": r"^FR/nuclear_(actual|availability)$"},
    "*_cross_border_flows.json": {"flow": r"^flows/NL_.*net"},
    "*_grid_imbalance.json": {"imbalance": r"^imbalance_price$"},
}
STAMP = re.compile(r"^\d{4}-\d\d-\d\d")
ONE_COLUMN = {"gas": "gas:TTF", "price": "price:DE_LU"}  # one series, whatever its path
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


def series_in(node, path=""):
    """(path, {timestamp: number}) for every series under node, fields of a row included."""
    if not isinstance(node, dict):
        return
    stamps = [k for k in node if STAMP.match(k)]
    if not stamps:
        for key, child in node.items():
            if key != "metadata":
                yield from series_in(child, f"{path}/{key}".strip("/"))
        return
    rows = {k: node[k] if isinstance(node[k], dict) else {"": node[k]} for k in stamps}
    for field in {f for row in rows.values() for f in row}:
        yield f"{path}/{field}".strip("/"), {k: row.get(field) for k, row in rows.items()}


def read_market_file(job) -> tuple[str, dict]:
    path, wanted = job
    data = c.load_json_file(path)
    out = {}
    for name, values in series_in(data.get("data", data)):
        for kind, pattern in wanted.items():
            if not re.search(pattern, name):
                continue
            s = {}
            for ts, v in values.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    ts = pd.Timestamp(ts)
                    ts = ts.tz_localize("Europe/Amsterdam") if ts.tz is None else ts
                    s[ts.tz_convert("UTC")] = float(v)
            if s:
                out[ONE_COLUMN.get(kind, f"{kind}:{name}")] = pd.Series(s)
    return path.name, out


def table(job) -> pd.DataFrame:
    parsed, taus, hours = job
    return asof.build_asof(parsed, taus, horizon_hours=hours).astype({"column": str, "value": "float32"})


def _tolerant(job):
    """(name, columns, error): a file that can't be read is skipped, as in ml/data/asof.py."""
    reader, path, wanted = job
    try:
        return *reader((path, wanted)), None
    except Exception as e:  # noqa: BLE001
        return path.name, {}, f"{type(e).__name__}: {e}"


def build(data_dir: Path, which: str, taus: list, horizon_hours: int = 96, since: pd.Timestamp | None = None,
          feeds: tuple | None = None, workers: int = WORKERS) -> tuple[pd.DataFrame, dict]:
    """(as-of table, info). `since` skips files stamped before it; `feeds` keeps only those
    patterns. info: `newest`, the newest file used per feed at the last tau; `unused`, the
    feeds whose newest file could not be used; `failed`, every file that didn't parse."""
    patterns, reader = (FEEDS, read_file) if which == "weather" else (MARKET, read_market_file)
    added = asof.commit_times(data_dir)
    jobs, seen, newest, failed = [], {}, {}, []
    for pattern, wanted in patterns.items():
        if feeds is not None and pattern not in feeds:
            continue
        for f in sorted(data_dir.glob(pattern)):
            stamp = asof.file_stamp(f)
            if stamp is None or f.name not in added or (since is not None and stamp < since):
                continue
            jobs.append((reader, f, wanted))
            if max(stamp, added[f.name]) <= max(taus):
                seen.setdefault(pattern, []).append(f.name)
    parsed: dict[str, list] = {}
    with ProcessPoolExecutor(workers) as pool:
        for name, columns, error in pool.map(_tolerant, jobs, chunksize=8):
            if error:
                logger.warning("failed to parse %s: %s", name, error)
                failed.append(name)
            if columns:
                newest.update({p: name for p, names in seen.items() if name in names})
            stamp = max(asof.file_stamp(Path(name)), added[name])
            for column, series in columns.items():
                parsed.setdefault(column, []).append((stamp, name, series))
        for files in parsed.values():
            files.sort(key=lambda x: x[:2])
        parts = list(pool.map(table, [({k: v}, taus, horizon_hours) for k, v in sorted(parsed.items())]))
    info = {"newest": newest, "failed": failed,
            "unused": [p for p, names in seen.items() if newest.get(p) != names[-1]]}
    if not parts:
        return pd.DataFrame(columns=["t0", "column", "target_ts_utc", "value", "source_stamp"]), info
    out = pd.concat(parts, ignore_index=True)
    if len(asof.leaks(out)):
        raise ValueError("a value comes from a file that arrived after its tau")
    return out, info


def main():
    logging.basicConfig(level=logging.WARNING)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--start", required=True, help="date of the first tau (23:00 UTC)")
    ap.add_argument("--end", required=True)
    ap.add_argument("--set", choices=["weather", "market"], default="weather")
    ap.add_argument("--horizon-hours", type=int, default=96)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    taus = list(pd.date_range(f"{a.start} 23:00", f"{a.end} 23:00", freq="D", tz="UTC"))
    out, info = build(a.data_dir, a.set, taus, a.horizon_hours)
    if info["failed"] or out.empty:  # an experiment's table must be complete
        raise SystemExit(f"nothing written: {len(out)} rows, unreadable files {info['failed']}")
    out[["t0", "column", "target_ts_utc", "value", "source_stamp"]].to_parquet(a.out, compression="zstd", index=False)
    print(f"{len(out)} rows, {out['column'].nunique()} columns")


if __name__ == "__main__":
    main()
