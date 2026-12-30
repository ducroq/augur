#!/usr/bin/env python3
"""EXP-050 Steps 1 and 2: the check against published forecasts, and the Dutch replay.

Pre-committed in docs/archive/experiment-backlog-run.md on 2026-12-29, with an addendum of
2026-12-30 (both pinned in scripts/audit_registry.py).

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

    replay  E_px and E_wx on EXP-047's 83 scored vintages, against its stored
            forecasts. Exploratory: that window has been read before. Refuses to
            run once replay.json exists. Forecasts go to ~/lab/augur/shadow/exp050_lear/.
    time    One night of both arms, timed. Prints no forecast and no error.

    OMP_NUM_THREADS=1 PYTHONPATH=.:scripts .venv/bin/python scripts/exp050_lear.py check|replay|time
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
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp047_chronos2_weather as e47  # noqa: E402
from ml.shadow import lear, lear_arms  # noqa: E402
from ml.shadow.update_profile import BLOCKS  # noqa: E402

EPF = Path.home() / "lab/augur/data/epf_de"
SHA256 = {"DE.csv": "e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565", "Forecasts_DE.csv": "1577f8ae0851fb536e654b69608c94840a9813aa5776d04691dd5ec1a2a3ea13"}
OUT = ROOT / "ml/shadow/exp050_lear"
SMARD = Path.home() / "lab/augur/data/smard/nl_day_ahead_2026-12-30.parquet"
SMARD_SHA256 = "5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be"
DUMP = Path.home() / "lab/augur/shadow/exp050_lear"
ARMS = ("E_px", "E_wx")
WINDOWS, LAGS, DAYS, MAX_GAP, WORKERS = (56, 84, 1092, 1456), (1, 2, 3, 7), 60, 0.02, 12
REPLAY_WORKERS = 8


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


def verify(path: Path, want: str) -> None:
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"sha256 mismatch: {path.name}")


def dutch_inputs() -> tuple[pd.DataFrame, dict]:
    """Prices by day, and each origin's weather as known at its own tau."""
    verify(SMARD, SMARD_SHA256)
    for path in (e47.PRICES, e47.ASOF):
        verify(path, e47.SHA256[path])
    ours = e47._normalize_parquet_index(pd.read_parquet(e47.PRICES))["price_eur_mwh"]
    prices = lear_arms.day_cube(lear_arms.merge_prices(ours, pd.read_parquet(SMARD)["price_eur_mwh"]))
    tables, weather = e47.Weather().asof, {}
    for t0 in e47.vintages(("2025-12-02", e47.WINDOWS["score"][1])):
        table = tables.get(e47.tau_of(t0))
        if table is not None:
            origin = lear_arms.origin_of(t0)
            weather[origin] = lear_arms.weather_days(table.reindex(columns=list(lear_arms.WEATHER)), origin)
    return prices, weather


def _night(job) -> pd.DataFrame:
    return lear_arms.forecast_72h(*job).assign(t0=job[0])


def pooled(d: pd.DataFrame, arms) -> dict:
    d = d.assign(month=d["t0"].dt.tz_convert(e47.TZ_LOCAL).dt.strftime("%Y-%m"))

    def row(g):
        naive = (g["week_ago"] - g["y"]).abs()
        known = naive.notna()
        return {a: {"mae": round(float((g[a] - g["y"]).abs().mean()), 3), "bias": round(float((g[a] - g["y"]).mean()), 3),
                    "rel_mae_week_ago": round(float((g[a] - g["y"]).abs()[known].mean() / naive[known].mean()), 4)}
                for a in arms}
    return {"pooled": row(d), "by_block": {b: row(g) for b, g in d.groupby("block")},
            "by_month": {m: {"n_vintages": int(g["t0"].nunique()), **row(g)} for m, g in d.groupby("month")}}


def replay() -> dict:
    stored = pd.read_parquet(e47.DUMP / "forecasts_score.parquet")
    keep = e47.population(stored)
    prices, weather = dutch_inputs()
    start = time.time()
    with ProcessPoolExecutor(REPLAY_WORKERS) as pool:
        lears = pd.concat(pool.map(_night, [(t0, prices, weather) for t0 in keep]), ignore_index=True)
    print(f"{len(keep)} nights in {time.time() - start:.0f}s", flush=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    lears.to_parquet(DUMP / "forecasts_replay.parquet", index=False)

    others = ["C_all", "C", "B", "R"]
    wide = stored[stored["arm"].isin(others)].pivot(index=["t0", "h"], columns="arm", values="p50")
    facts = stored[stored["arm"] == "C_all"].set_index(["t0", "h"])[["y", "week_ago", "block"]]
    d = facts.join(wide).join(lears.set_index(["t0", "h"])[list(ARMS)], how="inner").reset_index()
    arms = [*others, *ARMS]
    full = d.groupby("t0")[arms].apply(lambda g: bool(np.isfinite(g.to_numpy()).all() and len(g) == lear_arms.STEPS))
    common = d[d["t0"].isin(full.index[full])]
    per_vintage = common[arms].sub(common["y"], axis=0).abs().groupby(common["t0"]).mean().sort_index()
    result = {"n_vintages": int(full.sum()), "n_vintages_exp047": len(keep),
              "dropped": [str(t) for t in full.index[~full]], **pooled(common, arms)}
    p, b = result["pooled"], result["by_block"]
    result["C_all_over"] = {a: {"pooled": round(p["C_all"]["mae"] / p[a]["mae"], 4),
                                **{k: round(b[k]["C_all"]["mae"] / b[k][a]["mae"], 4) for k in BLOCKS}} for a in ARMS}
    result["tests"] = {f"{x}_vs_{y}": e47.dm(per_vintage, x, y) for x, y in
                       [("C_all", "E_wx"), ("C_all", "E_px"), ("E_wx", "B"), ("E_px", "B"), ("E_wx", "E_px"), ("E_wx", "R")]}
    whole = d[["E_px", "C_all", "B", "y"]].dropna()
    result["E_px_on_its_own_vintages"] = {"n_vintages": int(d.groupby("t0")["E_px"].apply(lambda s: s.notna().all()).sum()),
                                          **{a: round(float((whole[a] - whole["y"]).abs().mean()), 3) for a in ("E_px", "C_all", "B")}}
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "replay", "time"])
    mode = ap.parse_args().mode
    if mode == "time":
        prices, weather = dutch_inputs()
        start = time.time()
        f = _night((e47.vintages(("2026-12-07", "2026-12-07"))[0], prices, weather))
        print(f"one night: {time.time() - start:.1f}s, finite hours {f[list(ARMS)].notna().sum().to_dict()}")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "replay":
        if (OUT / "replay.json").exists():
            raise SystemExit("replay.json exists: the replay runs once")
        result = replay()
        (OUT / "replay.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=1))
        return 0
    for name, want in SHA256.items():
        verify(EPF / name, want)
    result = check()
    (OUT / "check.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=1))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
