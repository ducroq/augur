"""As-of covariate table: what the EDH files said about each hour, as known at each t0.

`consolidate.py` keeps the LATEST value per timestamp across every file, so a
backtest on its parquet sees forecasts issued after the forecast it claims to
make (EXP-028a Alternative 4 measured the optimism at 1.84). This module builds
the same columns with the same parsers, but stops reading at each `t0`:

    a value is "known at t0" iff it comes from an EDH file whose filename stamp
    is at or before t0; later files overwrite earlier ones, as in consolidate.

That is EXP-044's definition (docs/experiment-backlog.md, pre-committed
2026-11-16), and research programme R1 item A1 (docs/research-programme-r1.md).

Stamps. EDH names its files `YYMMDD_HHMMSS_<dataset>.json`. The stamp carries
no zone and is read as UTC: the conservative reading, since a local stamp would
be one or two hours EARLIER in UTC, so reading it as UTC can only drop a file
that was in fact available, never admit one that was not. Files without a stamp
(`wind_forecast.json`, the "latest" copies) are skipped: they have no issue time.

Availability. A filename stamp is not always an issue time: EDH's backfill
(energydatahub scripts/backfill_missed_run.py) writes `<yymmdd>_235959_<feed>`
files for a missed run, collected a day or more later; 18 such files existed on
2026-12-12 (ned_production among them). `--availability commit` therefore dates
each file by max(stamp, the commit that added it to EDH's git history), i.e.
when it reached consumers, and drops files with no commit. The default,
`stamp`, is EXP-044's literal definition; its two variables (wind, GHI) are
never backfilled.

Hours. Like consolidate, values are bucketed to the hour that starts at their
timestamp and averaged. Unlike consolidate, nothing is forward-filled: a slot
the files did not cover stays absent, which is what a coverage count needs.

Output (long): t0, target_ts_utc, column, value, source_stamp, source_file.
`final_values` gives the overwritten (consolidate-style) value per hour, so the
optimism of the old harness can be measured against the same parsers.

Runs where the keys are (sadalsuud since 2026-12-11; engineer's choice
2026-12-12). Only the derived parquet leaves that host.

Usage:
    python -m ml.data.asof --data-dir ~/local_dev/energydatahub/data \\
        --start 2025-12-01 --end 2026-12-08 --out /path/asof_2026-12-12.parquet
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import subprocess
from pathlib import Path

import pandas as pd

from ml.data import consolidate as cons

logger = logging.getLogger(__name__)

STAMP_RE = re.compile(r"^(\d{6})_(\d{6})_")
HISTORY_DAYS = 56          # the rule's own lookback
HORIZON_HOURS = 72

# Covariate columns, with consolidate's own file patterns and parsers. The
# target (price) and the calendar are deliberately absent: neither is a
# forecast whose vintage matters.
COVARIATES: dict[str, tuple[str, object]] = {
    "wind_speed_80m": ("*_wind_forecast.json", cons.parse_wind_file),
    "solar_ghi": ("*_solar_forecast.json", cons.parse_solar_file),
    "temperature": ("*_weather_forecast_multi_location.json", cons.parse_weather_file),
    "load_forecast": ("*_load_forecast.json", cons.parse_load_file),
    "wind_gen_forecast_mw": ("*_wind_forecast.json", cons.parse_wind_generation_file),
    "solar_gen_forecast_mw": ("*_ned_production.json", cons.parse_solar_generation_file),
    "gas_ttf_eur_mwh": ("*_market_proxies.json", cons.parse_gas_price_file),
}


def file_stamp(path: Path) -> pd.Timestamp | None:
    """The UTC issue time in an EDH filename, or None for an unstamped file."""
    m = STAMP_RE.match(Path(path).name)
    if not m:
        return None
    try:
        return pd.Timestamp(pd.to_datetime(m.group(1) + m.group(2), format="%y%m%d%H%M%S"), tz="UTC")
    except ValueError:
        return None


def commit_times(data_dir: Path) -> dict[str, pd.Timestamp]:
    """Filename -> UTC time of the first commit that added it, from EDH's git log."""
    log = subprocess.run(
        ["git", "-C", str(data_dir), "log", "--diff-filter=A", "--format=@%cI", "--name-only", "--", "."],
        capture_output=True, text=True, check=True).stdout
    out: dict[str, pd.Timestamp] = {}
    when = None
    for line in log.splitlines():
        if line.startswith("@"):
            when = pd.Timestamp(line[1:]).tz_convert("UTC")
        elif line.strip() and when is not None:
            name = Path(line.strip()).name
            # git log runs newest first; the last seen add is the first one.
            out[name] = when
    return out


PARSE_FAILURES: dict[str, int] = {}


def parse_files(data_dir: Path, columns: list[str],
                available: dict[str, pd.Timestamp] | None = None,
                ) -> dict[str, list[tuple[pd.Timestamp, str, pd.Series]]]:
    """Every stamped file of each column, parsed once, in availability order.

    With `available` (filename -> time it reached consumers), a file counts
    from max(stamp, that time), and a file absent from it is skipped. A file
    whose parser raises is logged, counted in PARSE_FAILURES and skipped, as
    in consolidate.
    """
    out: dict[str, list] = {}
    cache: dict[tuple[str, str], pd.Series] = {}
    for col in columns:
        pattern, parser = COVARIATES[col]
        files = []
        for f in sorted(Path(data_dir).glob(pattern)):
            stamp = file_stamp(f)
            if stamp is None:
                continue
            if available is not None:
                if f.name not in available:
                    continue
                stamp = max(stamp, available[f.name])
            key = (f.name, col)
            if key not in cache:
                try:
                    cache[key] = parser(f)
                except Exception as e:  # noqa: BLE001 - consolidate's own policy
                    logger.warning("  failed to parse %s for %s: %s", f.name, col, e)
                    PARSE_FAILURES[col] = PARSE_FAILURES.get(col, 0) + 1
                    continue
            files.append((stamp, f.name, cache[key]))
        files.sort(key=lambda x: (x[0], x[1]))
        out[col] = files
        logger.info("%s: %d stamped files", col, len(files))
    return out


def _hourly(combined: dict, lo: pd.Timestamp, hi: pd.Timestamp) -> pd.DataFrame:
    """Hour-bucketed mean of the combined values in [lo, hi), with the newest source."""
    rows = [(ts, v, st, nm) for ts, (v, st, nm) in combined.items() if lo <= ts < hi]
    if not rows:
        return pd.DataFrame(columns=["target_ts_utc", "value", "source_stamp", "source_file"])
    d = pd.DataFrame(rows, columns=["ts", "value", "source_stamp", "source_file"])
    d["target_ts_utc"] = pd.DatetimeIndex(d["ts"]).floor("h")
    d = d.sort_values(["target_ts_utc", "source_stamp", "source_file"])
    g = d.groupby("target_ts_utc", sort=True)
    return pd.DataFrame({"value": g["value"].mean(),
                         "source_stamp": g["source_stamp"].max(),
                         "source_file": g["source_file"].last()}).reset_index()


def build_asof(parsed: dict, t0s: list[pd.Timestamp],
               history_days: int = HISTORY_DAYS, horizon_hours: int = HORIZON_HOURS) -> pd.DataFrame:
    """Long as-of table for every t0, over (t0 - history_days, t0 + horizon_hours]."""
    t0s = sorted(t0s)
    if any(t != t.floor("h") for t in t0s):
        raise ValueError("every t0 must fall on the hour (the window is in whole hours)")
    frames = []
    for col, files in parsed.items():
        combined: dict = {}
        i = 0
        for t0 in t0s:
            while i < len(files) and files[i][0] <= t0:
                stamp, name, series = files[i]
                for ts, v in series.items():
                    if pd.notna(v):
                        combined[pd.Timestamp(ts)] = (float(v), stamp, name)  # later overwrites
                i += 1
            lo = t0 - pd.Timedelta(days=history_days) + pd.Timedelta(hours=1)
            hi = t0 + pd.Timedelta(hours=horizon_hours + 1)
            h = _hourly(combined, lo, hi)
            if len(h):
                h.insert(0, "column", col)
                h.insert(0, "t0", t0)
                frames.append(h)
    if not frames:
        return pd.DataFrame(columns=["t0", "column", "target_ts_utc", "value", "source_stamp", "source_file"])
    out = pd.concat(frames, ignore_index=True)
    out["column"] = out["column"].astype("category")
    out["source_file"] = out["source_file"].astype("category")
    return out


def final_values(parsed: dict) -> pd.DataFrame:
    """Every file applied (consolidate's overwrite, without its forward-fill)."""
    frames = []
    for col, files in parsed.items():
        combined: dict = {}
        for stamp, name, series in files:
            for ts, v in series.items():
                if pd.notna(v):
                    combined[pd.Timestamp(ts)] = (float(v), stamp, name)
        if combined:
            h = _hourly(combined, pd.Timestamp.min.tz_localize("UTC"), pd.Timestamp.max.tz_localize("UTC"))
            h.insert(0, "column", col)
            frames.append(h)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def leaks(asof: pd.DataFrame) -> pd.DataFrame:
    """Rows whose source was issued after their t0. Must be empty."""
    return asof[asof["source_stamp"] > asof["t0"]]


def wide(asof: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    """One row per (t0, target hour), one column per covariate, plus lead hours.

    Pass `columns` so a covariate whose every file failed still appears (all NaN)
    instead of silently vanishing.
    """
    w = asof.pivot_table(index=["t0", "target_ts_utc"], columns="column", values="value",
                         aggfunc="first", observed=True).reset_index()
    w.columns.name = None
    for c in columns or []:
        if c not in w.columns:
            w[c] = float("nan")
    w["lead_h"] = ((w["target_ts_utc"] - w["t0"]) / pd.Timedelta(hours=1)).astype(int)
    return w


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="Build the as-of covariate table")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--start", required=True, help="first t0 date (t0 = 23:00 UTC)")
    ap.add_argument("--end", required=True, help="last t0 date")
    ap.add_argument("--out", type=Path, required=True, help="as-of parquet; final_ and .manifest.json beside it")
    ap.add_argument("--columns", nargs="*", default=list(COVARIATES))
    ap.add_argument("--availability", choices=["stamp", "commit"], default="stamp",
                    help="stamp: EXP-044's filename definition; commit: max(stamp, first commit)")
    ap.add_argument("--horizon-hours", type=int, default=HORIZON_HOURS,
                    help="forward window after each t0 (EXP-046 reads t0-24h up to t0+72h: 96)")
    args = ap.parse_args(argv)
    if args.horizon_hours < 1:
        raise SystemExit("--horizon-hours must be at least 1")

    t0s = list(pd.date_range(f"{args.start} 23:00", f"{args.end} 23:00", freq="D", tz="UTC"))
    available = commit_times(args.data_dir) if args.availability == "commit" else None
    parsed = parse_files(args.data_dir, args.columns, available)
    asof = build_asof(parsed, t0s, horizon_hours=args.horizon_hours)
    bad = leaks(asof)
    if len(bad):
        raise SystemExit(f"{len(bad)} rows use a file issued after their t0; nothing written")
    final = final_values(parsed)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    final_path = args.out.with_name("final_" + args.out.name)
    asof.to_parquet(args.out)
    final.to_parquet(final_path)
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                                text=True, check=True, cwd=Path(__file__).parent).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
    manifest = {
        "builder": "ml/data/asof.py", "commit": commit,
        "t0_first": str(t0s[0]), "t0_last": str(t0s[-1]), "n_t0": len(t0s),
        "availability": args.availability,
        "history_days": HISTORY_DAYS, "horizon_hours": args.horizon_hours,
        "files_per_column": {c: len(v) for c, v in parsed.items()},
        "parse_failures": dict(PARSE_FAILURES),
        "rows": int(len(asof)), "leaks": 0,
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.out, final_path)},
    }
    args.out.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    logger.info("wrote %s (%d rows), %s", args.out, len(asof), final_path)


if __name__ == "__main__":
    main()
