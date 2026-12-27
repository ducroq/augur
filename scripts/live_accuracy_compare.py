#!/usr/bin/env python3
"""Price error of every live forecaster on the same vintages. Descriptive, no gate.

Written 2026-12-27, when the engineer made price accuracy the criterion. Arms:
R (dashboard rule), S24 (EXP-049's fading shift), FM (Chronos-Bolt live p50),
LGBM (live p50), and two equal-weight means. FM and LGBM forecasts are the ones
made on the night, read from every committed state; R and S24 are rebuilt at the
same t0 from prices at or before it. Prices: the 2026-12-12 snapshot, extended
with the `realized` values in the same states. A block counts iff all 24 hours
exist for every arm. Prints tables, writes nothing. No k6 regret is computed:
augur#48's 28-vintage read is separate.

    PYTHONPATH=. .venv/bin/python -W ignore scripts/live_accuracy_compare.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp049_fading_shift as e  # noqa: E402

SINCE = "2026-11-06"


def live(arm: str) -> pd.DataFrame:
    path = f"ml/models/shadow/{arm}.json"
    commits = subprocess.check_output(["git", "log", f"--since={SINCE}", "--reverse", "--format=%h",
                                       "--", path], text=True).split()
    rows = {}
    for c in commits:
        shown = subprocess.run(["git", "show", f"{c}:{path}"], capture_output=True, text=True)
        if shown.returncode == 0:
            for r in json.loads(shown.stdout).get("calibration_history", []):
                if r.get("t0_utc") and r["t0_utc"] >= SINCE:
                    rows[(r["t0_utc"], r["timestamp_utc"])] = (r["p50"], r["realized"])
    df = pd.DataFrame([(*k, *v) for k, v in rows.items()], columns=["t0", "ts", "p50", "y"])
    df["t0"], df["ts"] = pd.to_datetime(df["t0"]), pd.to_datetime(df["ts"])
    return df.dropna().set_index(["t0", "ts"])


def main() -> int:
    fm, lg = live("fm_state"), live("shadow_state")
    prices = e.load_price_history(e.PARQUET).to_dict()
    for d in (fm, lg):
        for (_, ts), y in d["y"].items():
            prices.setdefault(ts, y)
    hol = e.nl_holidays(range(2024, 2028)) | (e.load_holiday_dates(e.PARQUET) or set())
    rows = []
    for t0 in sorted(set(fm.index.get_level_values(0)) & set(lg.index.get_level_values(0))):
        arms, d = e.build_arms(t0, prices, hol)
        ts = [t0 + e.hours(int(h)) for h in e.HH]
        y = np.array([e.get(prices, t) for t in ts])
        f = fm.loc[t0]["p50"].reindex(ts).to_numpy()
        g = lg.loc[t0]["p50"].reindex(ts).to_numpy()
        p = {"R": arms["R"], "S24": arms["S24"], "LGBM": g, "FM": f,
             "FM+S24": (f + arms["S24"]) / 2, "FM+LGBM": (f + g) / 2}
        for b, (lo, hi) in e.BLOCKS.items():
            s = slice(lo - 1, hi)
            if np.isnan(y[s]).any() or any(np.isnan(v[s]).any() for v in p.values()):
                continue
            rows.append({"t0": t0, "block": b, **{k: np.abs(v[s] - y[s]).mean() for k, v in p.items()}})
    df = pd.DataFrame(rows)
    arms = [c for c in df if c not in ("t0", "block")]
    print(f"vintages {df['t0'].min():%Y-%m-%d}..{df['t0'].max():%Y-%m-%d}")
    out = df.groupby("block")[arms].mean()
    out.loc["pooled"] = df[arms].mean()
    out["n"] = [*df.groupby("block").size(), len(df)]
    print(out.round(1).to_string())
    for a, b in (("FM", "S24"), ("FM", "R"), ("FM", "LGBM"), ("FM+S24", "FM"), ("FM+LGBM", "FM")):
        x = {}
        for block, g in df.groupby("block"):
            r = e.diebold_mariano(g[a].to_numpy(), g[b].to_numpy(), hac_lags=5)
            x[block] = f"{r.mean_diff:+.1f} (p {r.p_value_one_sided:.3f}, wins {(g[a] < g[b]).mean():.0%})"
        print(f"{a} minus {b}:", x)
    print(df.groupby(df["t0"].dt.strftime("%Y-%m"))[arms].mean().round(1).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
