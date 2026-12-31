#!/usr/bin/env python3
"""Fetch every version of ENTSO-E's plant outage reports (augur#57).

    python3 scripts/fetch_entsoe_outages.py list --zones NL BE DE_LU
    python3 scripts/fetch_entsoe_outages.py count
    python3 scripts/fetch_entsoe_outages.py versions --zones DE_LU --fuels B02 B03 B04 B05 B06 B14

list      asks per zone and per 4 weeks for the reports (documentType A80, generation units)
          that overlap it, active, cancelled and withdrawn. ENTSO-E then gives the last
          version of each.
count     prints reports and versions per zone, from what is on disk. No requests.
versions  asks by id for all versions of each report whose last version is not 1.
          A version whose own period lies outside the requested one is left out, and a
          period of more than a year is refused, so it asks for 180 days on both sides
          of the report's start. `count` shows how many histories are incomplete.
          --fuels keeps only reports of those types (B02 lignite, B03 coal gas, B04 gas,
          B05 hard coal, B06 oil, B14 nuclear; B10 and B12 are hydro).

Each response is kept as it came in ~/lab/augur/data/entsoe_outages/, written once, so a
stopped run goes on where it was. A failed request is reported and left for the next run
(exit 1). After GIVE_UP failures in a row the rest is skipped. Read-only. The key is energyDataHub's: requests start at most once per
--interval seconds, and none starts from 19:00 to 08:00 Dutch time, when its nightly
collection may run. The key is never printed: it is part of the URL, so errors are
reported by type and status only. A normal answer takes 5 to 20 seconds, and HTTP 599 is
a passing error of ENTSO-E's gateway: rerun.

Standard library only.
"""
import argparse
import configparser
import io
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://web-api.tp.entsoe.eu/api"
SECRETS = Path.home() / "repos/veen-systems/energydatahub/secrets.ini"
STORE = Path.home() / "lab/augur/data/entsoe_outages"
ZONES = {"NL": "10YNL----------L", "BE": "10YBE----------2", "DE_LU": "10Y1001A1001A82H",
         "DK_1": "10YDK-1--------W", "NO_2": "10YNO-2--------T", "GB": "10YGB----------A"}
SPAN = (datetime(2025, 12, 1), datetime(2026, 12, 13))     # the 314 nights with their 56 days of context
STATUSES = ("A05", "A09", "A13")                           # active, cancelled, withdrawn
PAGE, MAX_PAGES, WORKERS = 200, 24, 4
GIVE_UP, AROUND = 20, timedelta(days=180)
NO_DATA = "No matching data found"
_lock, _next = threading.Lock(), [0.0]


class Refused(Exception):
    """A request that gave no usable answer. Never holds the URL."""


def load_key() -> str:
    c = configparser.ConfigParser(interpolation=None)
    c.read(SECRETS)
    for s in c.sections():
        for k, v in c[s].items():
            if "entsoe" in (s + k).lower():
                return v
    raise SystemExit(f"no ENTSO-E key in {SECRETS}")


def wait_turn(interval: float) -> None:
    with _lock:
        now = time.monotonic()
        start = max(now, _next[0])
        _next[0] = start + interval
    time.sleep(start - now)
    hour = datetime.now(ZoneInfo("Europe/Amsterdam")).hour
    if hour >= 19 or hour < 8:
        raise Refused("quiet hours")


def request(params: dict, key: str, interval: float) -> bytes:
    """A zip, or b'' when ENTSO-E has nothing. Three tries."""
    url = f"{API}?{urllib.parse.urlencode({**params, 'securityToken': key})}"
    why = ""
    for attempt in range(3):
        wait_turn(interval)
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                body = r.read()
            if body[:2] == b"PK":
                return body
            if NO_DATA.encode() in body:
                return b""
            raise Refused(f"answer: {reason(body)}")
        except urllib.error.HTTPError as e:
            body = e.read()
            if NO_DATA.encode() in body:
                return b""
            why = f"HTTP {e.code}"
            if 400 <= e.code < 500 and e.code != 429:      # asking again gives the same answer
                raise Refused(f"{why}: {reason(body)}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            why = type(e).__name__
        time.sleep(5 * (attempt + 1))
    raise Refused(why)


def documents(body: bytes) -> list[str]:
    if not body:
        return []
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        return [z.read(n).decode("utf-8") for n in z.namelist()]


def tag(name: str, xml: str) -> str | None:
    m = re.search(rf"<{name}>([^<]*)<", xml)
    return m[1] if m else None


def reason(body: bytes) -> str:
    text = body.decode("utf-8", "replace")
    return (tag("text", text) or "no reason given")[:200]


def save(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(body)
    tmp.replace(path)


def stamp(d: datetime) -> str:
    return d.strftime("%Y%m%d%H%M")


def periods() -> list[tuple[datetime, datetime]]:
    out, d = [], SPAN[0]
    while d < SPAN[1]:
        out.append((d, min(d + timedelta(days=28), SPAN[1])))
        d += timedelta(days=28)
    return out


def list_period(zone, status, period, key, interval) -> None:
    for page in range(MAX_PAGES + 1):
        path = STORE / "list" / zone / f"{period[0]:%Y-%m-%d}_{status}_{page:02}.zip"
        if path.exists():
            body = path.read_bytes()
        else:
            body = request({"documentType": "A80", "BiddingZone_Domain": ZONES[zone], "docStatus": status,
                            "periodStart": stamp(period[0]), "periodEnd": stamp(period[1]), "offset": page * PAGE},
                           key, interval)
            save(path, body)
        if len(documents(body)) < PAGE:
            return
    raise Refused(f"more than {MAX_PAGES} pages")


def listed(zone: str, fuels: list[str] | None = None) -> dict[str, tuple[int, datetime]]:
    """id -> number and start of its last version."""
    out: dict[str, tuple[int, datetime]] = {}
    for path in sorted((STORE / "list" / zone).glob("*.zip")):
        for xml in documents(path.read_bytes()):
            if fuels and tag(r"production_RegisteredResource\.pSRType\.psrType", xml) not in fuels:
                continue
            i, start = tag("mRID", xml), datetime.strptime(tag("start", xml), "%Y-%m-%dT%H:%MZ")
            out[i] = max(out.get(i, (0, start)), (int(tag("revisionNumber", xml)), start))
    return out


def version_path(zone: str, report: str) -> Path:
    return STORE / "versions" / zone / f"{report}.zip"     # ENTSO-E's ids are url-safe base64


def fetch_versions(zone, report, start, key, interval) -> None:
    if not re.fullmatch(r"[\w-]+", report):
        raise Refused("odd id")
    body = request({"documentType": "A80", "BiddingZone_Domain": ZONES[zone], "mRID": report,
                    "periodStart": stamp(start - AROUND), "periodEnd": stamp(start + AROUND)}, key, interval)
    save(version_path(zone, report), body)


def run(jobs: dict, what: str) -> int:
    """jobs: label -> callable. Reports progress and failures; 0 if all succeeded."""
    start, failed, done, row = time.monotonic(), {}, 0, 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for label, future in [(k, pool.submit(f)) for k, f in jobs.items()]:
            try:
                future.result()
                row = 0
            except Refused as e:
                failed[label] = str(e)
                row += 1
            done += 1
            if row >= GIVE_UP:
                pool.shutdown(wait=False, cancel_futures=True)
                print(f"stopped after {row} failures in a row; the last: {failed[label]}")
                return 1
            if done % 100 == 0:
                print(f"{done}/{len(jobs)} {what}, {len(failed)} failed, {time.monotonic() - start:.0f}s", flush=True)
    print(f"{len(jobs)} {what} in {time.monotonic() - start:.0f}s, {len(failed)} failed: {dict(list(failed.items())[:10])}")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["list", "count", "versions"])
    ap.add_argument("--zones", nargs="+", choices=list(ZONES), default=list(ZONES))
    ap.add_argument("--fuels", nargs="+", help="psrType codes; default all")
    ap.add_argument("--interval", type=float, default=0.7, help="seconds between requests")
    a = ap.parse_args()
    if a.mode == "count":
        for z in a.zones:
            r = {i: n for i, (n, _) in listed(z, a.fuels).items()}
            more = [i for i, n in r.items() if n > 1]
            got = {i: len(documents(version_path(z, i).read_bytes())) for i in more if version_path(z, i).exists()}
            print(f"{z}: {len(r)} reports, {sum(r.values())} versions, {len(more)} with more than one, "
                  f"{len(got)} of those fetched, {sum(n < r[i] for i, n in got.items())} incomplete")
        return 0
    key = load_key()
    if a.mode == "list":
        jobs = {f"{z} {w[0]:%Y-%m-%d} {s}": (lambda z=z, w=w, s=s: list_period(z, s, w, key, a.interval))
                for z in a.zones for w in periods() for s in STATUSES}
    else:
        jobs = {f"{z} {i}": (lambda z=z, i=i, s=s: fetch_versions(z, i, s, key, a.interval))
                for z in a.zones for i, (n, s) in listed(z, a.fuels).items() if n > 1 and not version_path(z, i).exists()}
    return run(jobs, "requests" if a.mode == "versions" else "periods")


if __name__ == "__main__":
    sys.exit(main())
