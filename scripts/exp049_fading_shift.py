#!/usr/bin/env python3
"""EXP-049: the profile rule shifted to the last known price, fading over a day.

Pre-committed in docs/experiment-backlog.md on 2026-12-27 (pinned in
scripts/audit_registry.py PRECOMMIT_REV_BY_ID) before any shifted arm was scored
on the confirmation window. The Method is fixed there; this file executes it.

Arms
----
    R     ml.shadow.update_profile.predict_hour as shipped.
    S24   R(t0+h) + d(t0) * exp(-h/24), PRIMARY, with d(t0) = price(t0) - R(t0)
          and that R anchored at t0-24h. d undefined: S24 = R.
    S12   the same with exp(-h/12); C50: constant factor 0.5. Reported only.

Order, enforced below
---------------------
1. sha256 of the price snapshot.
2. Harness: R and S24 reproduce the discovery table (t0 2025-12-08..2026-08-21,
   its own population: blocks where every discovery arm was defined) to two
   decimals. S24 equals R wherever d is undefined, checked on a price tape with
   the anchor hour removed. Arms do not change when every price after t0 is
   removed (added here: a leak check, no effect on the scored values). These
   two run on every discovery vintage.
3. Confirmation window t0 2026-08-25..2026-12-08, read once: the run refuses to
   start if summary.json exists. Every scored block is saved in blocks.csv.

Gates (S24 against R)
---------------------
    G1  h1_24 mean MAE at least 3% lower, and DM on per-block MAE one-sided
        p < 0.05 at HAC lags 5 and 14.
    G2  h25_48 and h49_72 mean MAE at most 1.02 times R's.
    G3  mean k6 regret at or below R's on h1_24 and pooled over all blocks.
Fewer than 60 h1_24 blocks: insufficient data. All pass: candidate, adoption is
the engineer's call. G1 and G2 without G3: parked. G1 or G2 fails: rejected.

`--harness-only` stops after step 2 and never scores the confirmation window.
Host: situla.

    PYTHONPATH=. .venv/bin/python scripts/exp049_fading_shift.py --harness-only
    PYTHONPATH=. .venv/bin/python scripts/exp049_fading_shift.py
"""
import argparse
import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.shadow.evaluate_shadow import (  # noqa: E402
    PROFILE_MAX_LOOKBACK_DAYS, TZ_LOCAL, load_holiday_dates, load_price_history,
)
from ml.shadow.metrics import diebold_mariano  # noqa: E402
from ml.shadow.regret import score_block  # noqa: E402
from ml.shadow.update_profile import (  # noqa: E402
    BAND_DAYS, BLOCKS, nl_holidays, predict_hour, weekend_pool,
)

PARQUET = Path.home() / "lab/augur/data/training_history_2026-12-12.parquet"
SHA256 = "45e7292d91cd923ce4a61ca1457c5f7b6950d7b17f2058de61a23d0d7d3fb4de"
OUT = ROOT / "ml/shadow/exp049_fading_shift/summary.json"
DISCOVERY = ("2025-12-08", "2026-08-21")
CONFIRMATION = ("2026-08-25", "2026-12-08")
# docs/experiment-backlog.md EXP-049, "What is known", per block.
HARNESS = {
    "R": {"mae": (24.20, 25.36, 25.90), "regret_k6": (2.24, 2.53, 2.64)},
    "S24": {"mae": (21.76, 25.33, 25.81), "regret_k6": (2.05, 2.38, 2.60)},
}
ARMS = ("R", "S24", "S12", "C50")
FACTOR = {
    "S24": lambda h: np.exp(-h / 24),
    "S12": lambda h: np.exp(-h / 12),
    "C50": lambda h: np.full(len(h), 0.5),
}
HH = np.arange(1, 73)
HOUR_BANDS = {"h1_6": (0, 6), "h7_12": (6, 12), "h13_24": (12, 24), "h7_24": (6, 24)}
G1_MAX_RATIO, G1_MAX_P, G1_LAGS = 0.97, 0.05, (5, 14)
G2_MAX_RATIO = 1.02
MIN_H1_BLOCKS = 60
MIN_MONTH_VINTAGES = 10


def hours(n: int) -> pd.Timedelta:
    return pd.Timedelta(n, unit="h")


def get(prices: dict, ts: pd.Timestamp) -> float:
    v = prices.get(ts)
    return np.nan if v is None or pd.isna(v) else float(v)


def rule(ts, anchor, prices, hol, pool) -> float:
    v, _ = predict_hour(ts, anchor, prices, hol, pool)
    return np.nan if v is None else v


def pool_for(t0: pd.Timestamp, hol: set) -> set:
    day = t0.tz_convert(TZ_LOCAL).date()
    back = BAND_DAYS + PROFILE_MAX_LOOKBACK_DAYS + 7
    return weekend_pool(hol, day - timedelta(days=back), day + timedelta(days=4))


def build_arms(t0, prices, hol) -> tuple[dict, float]:
    """The four arms over h = 1..72, and d(t0) (NaN if undefined)."""
    pool = pool_for(t0, hol)
    r = np.array([rule(t0 + hours(int(h)), t0, prices, hol, pool) for h in HH])
    d = get(prices, t0) - rule(t0, t0 - hours(24), prices, hol, pool)
    arms = {"R": r}
    for name, factor in FACTOR.items():
        arms[name] = r.copy() if np.isnan(d) else r + d * factor(HH)
    return arms, d


def day_miss_defined(t0, prices, hol) -> bool:
    """The discovery script also needed the last day's mean miss."""
    pool = pool_for(t0, hol)
    return not any(
        np.isnan(get(prices, t0 - hours(i)) - rule(t0 - hours(i), t0 - hours(24), prices, hol, pool))
        for i in range(24))


def vintages(window) -> list[pd.Timestamp]:
    return [(day + pd.Timedelta(23, unit="h")).tz_localize(TZ_LOCAL).tz_convert("UTC")
            for day in pd.date_range(*window, freq="D")]


def score(window, prices, hol, discovery_population=False) -> pd.DataFrame:
    """One row per (vintage, block, arm)."""
    rows = []
    for t0 in vintages(window):
        arms, d = build_arms(t0, prices, hol)
        if discovery_population and (np.isnan(d) or not day_miss_defined(t0, prices, hol)):
            continue
        y = np.array([get(prices, t0 + hours(int(h))) for h in HH])
        for block, (lo, hi) in BLOCKS.items():
            s = slice(lo - 1, hi)
            if np.isnan(arms["R"][s]).any() or np.isnan(y[s]).any():
                continue
            for arm in ARMS:
                err = np.abs(y[s] - arms[arm][s])
                row = {"t0": t0, "block": block, "arm": arm, "shifted": not np.isnan(d),
                       "month": t0.tz_convert(TZ_LOCAL).strftime("%Y-%m"),
                       "mae": err.mean(), **score_block(arms[arm][s], y[s])}
                row.update({f"mae_{n}": err[a:b].mean() for n, (a, b) in HOUR_BANDS.items()})
                rows.append(row)
    return pd.DataFrame(rows)


def harness(prices, hol) -> dict:
    df = score(DISCOVERY, prices, hol, discovery_population=True)
    got = df.groupby(["arm", "block"])[["mae", "regret_k6"]].mean()
    out, ok = {}, True
    for arm, metrics in HARNESS.items():
        for metric, want in metrics.items():
            have = [round(float(got.loc[(arm, b), metric]), 2) for b in BLOCKS]
            out[f"{arm}_{metric}"] = have
            ok &= have == list(want)
    fallback_ok = leak_ok = True
    for t0 in vintages(DISCOVERY):
        no_anchor = {k: v for k, v in prices.items() if k != t0}
        arms, d = build_arms(t0, no_anchor, hol)
        fallback_ok &= bool(np.isnan(d)) and all(
            np.array_equal(arms[a], arms["R"], equal_nan=True) for a in ARMS)
        full, _ = build_arms(t0, prices, hol)
        past, _ = build_arms(t0, {k: v for k, v in prices.items() if k <= t0}, hol)
        leak_ok &= all(np.array_equal(full[a], past[a], equal_nan=True) for a in ARMS)
    out.update(reproduces_discovery=ok, undefined_shift_equals_R=fallback_ok,
               no_price_after_t0=leak_ok, **{"pass": ok and fallback_ok and leak_ok})
    return out


def table(df: pd.DataFrame) -> dict:
    cols = ["mae", "regret_k3", "regret_k6", "hit_k3", "hit_k6", "spearman"]
    out = {}
    for arm, g in df.groupby("arm"):
        out[arm] = {b: {c: round(float(x[c].mean()), 4) for c in cols} | {"n": int(len(x))}
                    for b, x in g.groupby("block")}
        out[arm]["pooled"] = {c: round(float(g[c].mean()), 4) for c in cols} | {"n": int(len(g))}
    return out


def details(df: pd.DataFrame) -> dict:
    """Reported, not gated: per block, MAE by hour band; MAE and k6 by month."""
    bands = [f"mae_{n}" for n in HOUR_BANDS]
    h1 = df[df["block"] == "h1_24"]
    by_month = {}
    for (block, month), g in df.groupby(["block", "month"]):
        m = g.groupby("arm")[["mae", "regret_k6"]].mean().round(4).to_dict("index")
        by_month.setdefault(block, {})[month] = m | {"n": int((g["arm"] == "R").sum())}
    return {"h1_24_mae_by_hours": h1.groupby("arm")[bands].mean().round(4).to_dict("index"),
            "by_month": by_month}


def gates(df: pd.DataFrame) -> dict:
    mean = df.groupby(["arm", "block"])[["mae", "regret_k6"]].mean()
    pooled = df.groupby("arm")["regret_k6"].mean()
    ratio = {b: float(mean.loc[("S24", b), "mae"] / mean.loc[("R", b), "mae"]) for b in BLOCKS}
    h1 = df[df["block"] == "h1_24"].sort_values("t0")
    wide = h1.pivot(index="t0", columns="arm", values="mae")
    dm = {}
    for lag in G1_LAGS:
        r = diebold_mariano(wide["S24"].to_numpy(), wide["R"].to_numpy(), hac_lags=lag)
        dm[f"lag{lag}"] = {"mean_diff": round(float(r.mean_diff), 4),
                           "p_one_sided": float(r.p_value_one_sided), "n": int(len(wide))}
    g1 = ratio["h1_24"] <= G1_MAX_RATIO and all(v["p_one_sided"] < G1_MAX_P for v in dm.values())
    g2 = all(ratio[b] <= G2_MAX_RATIO for b in ("h25_48", "h49_72"))
    k6_h1 = [float(mean.loc[(a, "h1_24"), "regret_k6"]) for a in ("S24", "R")]
    g3 = k6_h1[0] <= k6_h1[1] and float(pooled["S24"]) <= float(pooled["R"])

    band = h1.groupby("arm")[[f"mae_{n}" for n in HOUR_BANDS]].mean()
    months = h1.pivot_table(index="month", columns="arm", values="mae", aggfunc="mean")
    n_month = h1[h1["arm"] == "R"].groupby("month").size()
    worse = [m for m in months.index
             if n_month[m] >= MIN_MONTH_VINTAGES and months.loc[m, "S24"] > months.loc[m, "R"]]
    alternatives = {
        "1_chosen_by_luck": not g1,
        "2_only_first_night": bool(band.loc["S24", "mae_h1_6"] < band.loc["R", "mae_h1_6"]
                                   and band.loc["S24", "mae_h7_24"] >= band.loc["R", "mae_h7_24"]),
        "3_regime_dependent": g1 and len(worse) >= 2,
        "4_better_line_worse_choice": g1 and not g3,
    }
    if len(wide) < MIN_H1_BLOCKS:
        verdict = "insufficient data"
    elif not (g1 and g2):
        verdict = "rejected"
    elif not g3:
        verdict = "parked: the line improves and the advice worsens"
    else:
        verdict = "candidate for the dashboard; adoption is the engineer's call"
    return {
        "verdict": verdict, "G1": g1, "G2": g2, "G3": g3,
        "mae_ratio": {b: round(v, 4) for b, v in ratio.items()}, "dm_h1_24_mae": dm,
        "alternatives": alternatives,
        "months_worse": worse,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--harness-only", action="store_true")
    a = ap.parse_args()
    if OUT.exists() and not a.harness_only:
        raise SystemExit(f"{OUT} exists: the confirmation window is read once")
    if hashlib.sha256(PARQUET.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("price snapshot sha256 mismatch")
    history = load_price_history(PARQUET)
    if history is None:
        raise SystemExit("no usable price history")
    prices = history.to_dict()
    hol = nl_holidays(range(2024, 2028)) | (load_holiday_dates(PARQUET) or set())
    h = harness(prices, hol)
    print(json.dumps(h, indent=1))
    if not h["pass"]:
        raise SystemExit("HARNESS FAILED: stopping before the confirmation window")
    if a.harness_only:
        return 0
    df = score(CONFIRMATION, prices, hol)
    out = {"precommit": "docs/experiment-backlog.md EXP-049",
           "runner": "scripts/exp049_fading_shift.py",
           "data": {"parquet": PARQUET.name, "sha256": SHA256},
           "harness": h, "window": list(CONFIRMATION), **gates(df),
           "arms": table(df), **details(df),
           "shift_defined_only": {"arms": table(df[df["shifted"]]), **details(df[df["shifted"]])}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT.with_name("blocks.csv"), index=False, float_format="%.6f")
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
