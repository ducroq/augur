#!/usr/bin/env python3
"""EXP-050 Step 1: does ml/shadow/lear.py reproduce the published LEAR for Germany?

Pre-committed in docs/experiment-backlog.md on 2026-12-29 (pinned in
scripts/audit_registry.py). Reads no Dutch data.

    check   Lago et al.'s settings (price lags 1, 2, 3, 7 days; both exogenous
            inputs for D, D-1, D-7; weekday dummies; windows 56, 84, 1092, 1456)
            on the first 60 days of their test period. Passes if the MAE of the
            four-window mean is within 2% of the published ensemble's.

Result 2026-12-29: passes, ratio 1.016. The windows of 1092 and 1456 days match
the published forecasts within 0.013 EUR/MWh on average. Those of 56 and 84 days,
with fewer days than inputs, don't (1.4 and 1.8), and have 7% and 11% lower MAE.
The cause isn't found; an older scikit-learn is the likely one.

Data, in ~/lab/augur/data/epf_de (not ours to republish): DE.csv from Zenodo
record 4624805, Forecasts_DE.csv from the epftoolbox repository, forecasts/.

    OMP_NUM_THREADS=1 PYTHONPATH=. .venv/bin/python scripts/exp050_lear.py check
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.shadow import lear  # noqa: E402

EPF = Path.home() / "lab/augur/data/epf_de"
SHA256 = {"DE.csv": "e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565", "Forecasts_DE.csv": "1577f8ae0851fb536e654b69608c94840a9813aa5776d04691dd5ec1a2a3ea13"}
OUT = ROOT / "ml/shadow/exp050_lear"
WINDOWS, LAGS, DAYS, MAX_GAP, WORKERS = (56, 84, 1092, 1456), (1, 2, 3, 7), 60, 0.02, 12


def german_frames():
    d = pd.read_csv(EPF / "DE.csv", index_col=0, parse_dates=True)
    cubes = [d.iloc[:, i].to_numpy().reshape(-1, 24) for i in range(3)]
    days = d.index[::24]
    if (days.hour != 0).any() or len(d) % 24:
        raise SystemExit("DE.csv isn't whole days")
    return days, cubes


def german_day(job) -> np.ndarray:
    """(windows, 24) forecasts of day index i."""
    i, days, (price, *exo) = job
    lag = np.arange(7, i + 1)
    x = np.hstack([price[lag - k] for k in LAGS] + [e[lag - k] for e in exo for k in (0, 1, 7)])
    dummies = np.eye(7)[days[lag].dayofweek]
    out = []
    for window in WINDOWS:
        n = window - 7          # the first week of a window only serves as lags
        train, y = x[-n - 1:-1], price[i - n:i]
        sx, sy = lear.RobustAsinh().fit(train), lear.RobustAsinh().fit(y)
        xs = np.hstack([sx.transform(train), dummies[-n - 1:-1]])
        new = np.hstack([sx.transform(x[-1:]), dummies[-1:]])[0]
        ys = sy.transform(y)
        out.append(sy.inverse(np.array([lear.fit_predict(xs, ys[:, h], new) for h in range(24)])))
    return np.array(out)


def check() -> dict:
    days, cubes = german_frames()
    published = pd.read_csv(EPF / "Forecasts_DE.csv", index_col=0, parse_dates=True)
    first = days.get_loc(published.index[0])
    start = time.time()
    with ProcessPoolExecutor(WORKERS) as pool:
        mine = np.stack(list(pool.map(german_day, [(i, days, cubes) for i in range(first, first + DAYS)])))
    print(f"{DAYS} days in {time.time() - start:.0f}s", flush=True)
    ref = published.iloc[:DAYS * 24]
    real = cubes[0][first:first + DAYS]
    if not np.allclose(ref["Real price"].to_numpy().reshape(-1, 24), real):
        raise SystemExit("the published prices differ from DE.csv")
    out = {"days": [str(ref.index[0].date()), str(ref.index[-1].date())], "windows": {}}
    pairs = {**{f"LEAR {w}": mine[:, k] for k, w in enumerate(WINDOWS)}, "LEAR Ensemble": mine.mean(axis=1)}
    for name, m in pairs.items():
        p = ref[name].to_numpy().reshape(-1, 24)
        a, b = np.abs(m - real).mean(), np.abs(p - real).mean()
        out["windows"][name] = {"mae": round(float(a), 4), "mae_published": round(float(b), 4),
                                "ratio": round(float(a / b), 4), "mean_abs_diff": round(float(np.abs(m - p).mean()), 4)}
    out["pass"] = abs(out["windows"]["LEAR Ensemble"]["ratio"] - 1) <= MAX_GAP
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check"])
    ap.parse_args()
    for name, want in SHA256.items():
        if hashlib.sha256((EPF / name).read_bytes()).hexdigest() != want:
            raise SystemExit(f"sha256 mismatch: {name}")
    result = check()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=1))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
