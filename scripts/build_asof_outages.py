#!/usr/bin/env python3
"""Plant capacity out of service as known on past evenings, per zone and fuel (augur#57).

    python3 scripts/build_asof_outages.py --out PATH [--zones NL BE DE_LU] [--workers N]

Reads what scripts/fetch_entsoe_outages.py stored (`list/` and `versions/` together: a
request by id leaves out withdrawals) and writes one parquet in the layout of
asof_market: t0 (holds tau), column `out:<zone>/<fuel>`, target_ts_utc, value in MW.
Every tau from --start to --end, 56 days back to 96 hours ahead.

- Known: the newest version of each report published by 19:30 Dutch time on the evening
  of tau, when energyDataHub collects. Past hours use the same knowledge.
- A cancelled (A09) or withdrawn (A13) version takes the report away.
- MW out = nominal power minus available power. Reports that overlap on one unit count
  once, with the largest of them.
- An hour's value is its mean over the minutes.
- No report means 0. ENTSO-E asks for reports from 100 MW per unit.

Stops if a list or a history was never fetched, or if more than MAX_GAPS of a zone's
versions are missing (ENTSO-E returns a few histories empty or in part), so an unfinished
download can't pass for a quiet night. Prints the gaps. Read-only on the store. No keys.
"""
import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_entsoe_outages as f  # noqa: E402

FUELS = {"B02": "lignite", "B03": "coal_gas", "B04": "gas", "B05": "hard_coal", "B06": "oil", "B14": "nuclear"}
FUEL = r"production_RegisteredResource\.pSRType\.psrType"
UNIT = re.compile(r"<production_RegisteredResource\.pSRType\.powerSystemResources\.mRID[^>]*>([^<]+)<")
GONE = {"A09", "A13"}
BACK, AHEAD = 56 * 24, 96
MAX_GAPS = 0.01
COLLECTED = pd.Timedelta("19h30min")
TZ = "Europe/Amsterdam"


def epoch_minutes(s: str) -> int:
    return int(pd.Timestamp(s).timestamp() // 60)


def parse(xml: str) -> dict:
    """One version. `steps`: (from, to, MW out), minutes since 1970."""
    nominal = float(re.search(r'nominalP\s+unit="MAW">([^<]+)<', xml)[1])
    steps = []
    for period in re.findall(r"<Available_Period>(.*?)</Available_Period>", xml, re.S):
        if f.tag("resolution", period) != "PT1M":
            raise ValueError("resolution is not one minute")
        start, end = epoch_minutes(f.tag("start", period)), epoch_minutes(f.tag("end", period))
        points = sorted((int(p), float(q)) for p, q in
                        re.findall(r"<position>(\d+)</position>\s*<quantity>([^<]+)</quantity>", period))
        edges = [start + p - 1 for p, _ in points] + [end]       # A03: a value holds until the next point
        steps += [(a, b, max(nominal - q, 0.0)) for a, b, (_, q) in zip(edges, edges[1:], points)]
    return {"id": f.tag("mRID", xml), "version": int(f.tag("revisionNumber", xml)),
            "published": epoch_minutes(f.tag("createdDateTime", xml)), "gone": f.tag("value", xml) in GONE,
            "fuel": f.tag(FUEL, xml), "unit": UNIT.search(xml)[1], "steps": steps}


def read_zone(zone: str) -> dict:
    """report id -> its versions, oldest first. Stops if too much is missing."""
    unlisted = [f"{p[0]:%Y-%m-%d}_{s}" for p in f.periods() for s in f.STATUSES
                if not (f.STORE / "list" / zone / f"{p[0]:%Y-%m-%d}_{s}_00.zip").exists()]
    if unlisted:
        raise SystemExit(f"{zone}: {len(unlisted)} lists not fetched yet, e.g. {unlisted[0]}")
    reports: dict = {}
    for path in [*(f.STORE / "list" / zone).glob("*.zip"), *(f.STORE / "versions" / zone).glob("*.zip")]:
        for xml in f.documents(path.read_bytes()):
            key = f.tag("mRID", xml), int(f.tag("revisionNumber", xml))
            if f.tag(FUEL, xml) in FUELS and key[1] not in reports.get(key[0], {}):
                reports.setdefault(key[0], {})[key[1]] = parse(xml)
    missing = [i for i, v in reports.items() if max(v) > 1 and not f.version_path(zone, i).exists()]
    if missing:
        raise SystemExit(f"{zone}: {len(missing)} histories not fetched yet, e.g. {missing[0]}")
    gaps, total = {i: max(v) - len(v) for i, v in reports.items() if len(v) < max(v)}, sum(map(max, reports.values()))
    print(f"{zone}: {sum(gaps.values())} of {total} versions missing, in {len(gaps)} reports", flush=True)
    if sum(gaps.values()) > MAX_GAPS * total:
        raise SystemExit(f"{zone}: too many versions missing, e.g. of {next(iter(gaps))}")
    return {i: [v[n] for n in sorted(v)] for i, v in reports.items()}


def known_at(tau: pd.Timestamp) -> pd.Timestamp:
    """19:30 Dutch time on the evening before the Dutch date in which tau falls."""
    day = tau.tz_convert(TZ).tz_localize(None).normalize() - pd.Timedelta("1D")
    return (day + COLLECTED).tz_localize(TZ).tz_convert("UTC")


def out_of_service(reports: dict, cut: int, first: int, hours: int) -> dict:
    """fuel -> MW out per hour from `first`, from versions published by `cut` (both in minutes)."""
    units: dict = {}
    for versions in reports.values():
        known = [v for v in versions if v["published"] <= cut]
        if not known or known[-1]["gone"]:
            continue
        v, line = known[-1], None
        for a, b, mw in v["steps"]:
            a, b = max(a - first, 0), min(b - first, hours * 60)
            if a < b and mw > 0:
                line = np.zeros(hours * 60, np.float32) if line is None else line
                line[a:b] = mw
        if line is not None:
            key = v["fuel"], v["unit"]
            units[key] = np.maximum(units[key], line) if key in units else line
    out = {fuel: np.zeros(hours, np.float32) for fuel in FUELS}
    for (fuel, _), line in units.items():
        out[fuel] += line.reshape(hours, 60).mean(axis=1)
    return out


_REPORTS: dict = {}


def _load(reports: dict) -> None:
    _REPORTS.update(reports)


def night(tau: pd.Timestamp) -> pd.DataFrame:
    first, hours = tau - pd.Timedelta(f"{BACK}h"), BACK + AHEAD
    index, cut = pd.date_range(first, periods=hours, freq="h"), int(known_at(tau).timestamp() // 60)
    return pd.concat([pd.DataFrame({"t0": tau, "column": f"out:{zone}/{FUELS[fuel]}", "target_ts_utc": index, "value": mw})
                      for zone, reports in _REPORTS.items()
                      for fuel, mw in out_of_service(reports, cut, int(first.timestamp() // 60), hours).items()],
                     ignore_index=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zones", nargs="+", choices=list(f.ZONES), default=["NL", "BE", "DE_LU"])
    ap.add_argument("--start", default="2026-01-27", help="date of the first tau (23:00 UTC)")
    ap.add_argument("--end", default="2026-12-08")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    with ProcessPoolExecutor(min(a.workers, len(a.zones))) as pool:
        reports = dict(zip(a.zones, pool.map(read_zone, a.zones)))
    taus = list(pd.date_range(f"{a.start} 23:00", f"{a.end} 23:00", freq="D", tz="UTC"))
    with ProcessPoolExecutor(a.workers, initializer=_load, initargs=(reports,)) as pool:
        out = pd.concat(pool.map(night, taus, chunksize=8), ignore_index=True)
    out.to_parquet(a.out, compression="zstd", index=False)
    print(f"{len(out)} rows, {len(taus)} nights, reports {({z: len(r) for z, r in reports.items()})}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
