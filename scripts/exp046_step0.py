#!/usr/bin/env python3
"""EXP-046 Step 0: driver coverage at production's information time.

Draft: docs/experiment-backlog.md EXP-046, "Step 0, feasibility, before any price
is scored". Run 2026-12-12 as a feasibility pre-check while the entry was still
a draft (not pinned): it reads no outcome, only weather and whether each source
price exists. The pinned Step 0 reruns this script unchanged.

For each t0 (23:00 UTC daily, 2026-02-01..2026-12-08) and block, a vintage is
covered iff, as known at tau = t0 - 24h (the as-of table's row for t0 = tau),
both drivers (wind_speed_80m, solar_ghi) are present for all 24 target hours
and for every source hour of R (rule_sources, k = 5). A vintage where R has no
sources is counted as not covered and reported separately. A block is testable
iff its share is at least 0.90.

Inputs: the 96-hour commit-availability as-of table and the price parquet; the
sha256 of each is recorded. Host: situla, CPU, minutes.

    .venv/bin/python scripts/exp046_step0.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from ml.shadow.evaluate_shadow import (  # noqa: E402
    PROFILE_DAYS, PROFILE_MAX_LOOKBACK_DAYS, TZ_LOCAL, load_holiday_dates, load_price_history,
)
from ml.shadow.update_profile import BAND_DAYS, nl_holidays, weekend_pool  # noqa: E402
from exp037_rank_metric import BLOCKS  # noqa: E402
from exp043_calendar_shape_level import rule_sources  # noqa: E402

LAB = Path("/home/jeroen/lab/augur")
PARQUET = LAB / "data" / "training_history_2026-12-12.parquet"
PARQUET_SHA = "45e7292d91cd923ce4a61ca1457c5f7b6950d7b17f2058de61a23d0d7d3fb4de"
ASOF = LAB / "data" / "asof" / "asof_commit_h96_2026-12-12.parquet"
OUT = REPO / "ml" / "shadow" / "exp046_step0"
FIRST_T0 = pd.Timestamp("2026-02-01 23:00", tz="UTC")
LAST_T0 = pd.Timestamp("2026-12-08 23:00", tz="UTC")
LAG = pd.Timedelta(hours=24)
VARS = ("wind_speed_80m", "solar_ghi")
THRESHOLD = 0.90


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    if sha256(PARQUET) != PARQUET_SHA:
        raise SystemExit(f"{PARQUET} does not match its pinned sha256")
    manifest = json.loads(ASOF.with_suffix(".manifest.json").read_text())
    if manifest.get("availability") != "commit" or manifest.get("horizon_hours") != 96:
        raise SystemExit(f"{ASOF}: manifest names another rule: {manifest.get('availability')}, "
                         f"{manifest.get('horizon_hours')}")
    if manifest["sha256"].get(ASOF.name) != sha256(ASOF):
        raise SystemExit(f"{ASOF} does not match its manifest")

    prices = load_price_history(PARQUET).to_dict()
    parquet_hol = load_holiday_dates(PARQUET) or set()
    asof = pd.read_parquet(ASOF, columns=["t0", "column", "target_ts_utc"])
    asof = asof[asof["column"].isin(VARS)]
    present = {t: {v: set(g.loc[g["column"] == v, "target_ts_utc"]) for v in VARS}
               for t, g in asof.groupby("t0", observed=True)}

    t0s = list(pd.date_range(FIRST_T0, LAST_T0, freq="D"))
    counts = {lab: {"covered": 0, "n": 0, "r_undefined": 0, "tau_missing": 0} for lab, _, _ in BLOCKS}
    for t0 in t0s:
        tau = t0 - LAG
        have = present.get(tau)
        holidays = nl_holidays(range(t0.year - 1, t0.year + 2)) | parquet_hol
        t0_day = t0.tz_convert(TZ_LOCAL).date()
        pool = weekend_pool(holidays, t0_day - timedelta(days=BAND_DAYS + PROFILE_MAX_LOOKBACK_DAYS + 7),
                            t0_day + timedelta(days=4))
        for lab, lo, hi in BLOCKS:
            c = counts[lab]
            c["n"] += 1
            if have is None:
                c["tau_missing"] += 1
                continue
            ok, r_undef = True, False
            for h in range(lo, hi + 1):
                ts = t0 + pd.Timedelta(hours=h)
                srcs = rule_sources(ts, t0, prices, holidays, pool, PROFILE_DAYS)
                if srcs is None:
                    ok, r_undef = False, True
                    break
                if not all(x in have[v] for v in VARS for x in (ts, *srcs)):
                    ok = False
                    break
            c["covered"] += ok
            c["r_undefined"] += r_undef
    blocks = {lab: dict(c, share=c["covered"] / c["n"] if c["n"] else None) for lab, c in counts.items()}
    summary = {
        "draft": "docs/experiment-drafts.md EXP-046 Step 0 (feasibility pre-check before the pin)",
        "runner": "scripts/exp046_step0.py",
        "inputs": {PARQUET.name: PARQUET_SHA, ASOF.name: manifest["sha256"][ASOF.name],
                   "asof_manifest": {k: manifest.get(k) for k in
                                     ("commit", "availability", "horizon_hours", "history_days",
                                      "t0_first", "t0_last", "n_t0", "parse_failures")}},
        "window": [str(FIRST_T0), str(LAST_T0)], "information_lag_h": 24, "threshold": THRESHOLD,
        "blocks": blocks,
        "testable": {lab: (b["share"] or 0) >= THRESHOLD for lab, b in blocks.items()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"blocks": blocks, "testable": summary["testable"]}, indent=2))


if __name__ == "__main__":
    main()
