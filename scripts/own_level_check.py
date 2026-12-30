#!/usr/bin/env python3
"""A free stand-in for power futures: can another estimate of the day's mean price fix WM's level?

    .venv/bin/python -W ignore scripts/own_level_check.py

Exploratory, on nights already read. Three stand-ins, each moves WM's day mean halfway
to its own (weight 0.5, set beforehand); WM's shape of the day stays:
  own model   ridge on the target day's regional weather (as known at tau), day type and
              the last 1, 2, 7 daily means and the last 28 days' mean; fitted each night on
              earlier target days only, at least 60, prices relative to the 28-day mean
  LEAR        E_wx of EXP-050's replay
  Chronos-3   T_all of EXP-051's replay
The hourly average of WM with LEAR or Chronos-3 is shown beside it.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402
from ml.shadow.lear_arms import HOLIDAYS, day, origin_of  # noqa: E402

e47 = e52.e47
RIDGE = 10.0


def own_level(prices: pd.Series) -> pd.DataFrame:
    """Predicted mean price per t0 (rows) and day ahead 1..3 (columns)."""
    local = prices.index.tz_convert(e47.TZ_LOCAL).tz_localize(None).normalize()
    mean = prices.groupby(local).mean()[prices.groupby(local).size() >= 23]
    t0s = e47.vintages(("2025-12-05", "2026-12-08"))
    weather = e52.by_tau(e52.WIDE, sum(e52.MEANS.values(), []), {e47.tau_of(t) for t in t0s})
    x, y, base = {}, {}, {}
    for t in t0s:
        table = weather.get(e47.tau_of(t))
        if table is None:
            continue
        w = e52.area_means(table)
        w = w.groupby(w.index.tz_convert(e47.TZ_LOCAL).tz_localize(None).normalize()).mean()
        o = origin_of(t)
        month = mean.reindex(pd.date_range(o - day(28), o - day(1))).mean()
        for k in (1, 2, 3):
            d = o + day(k - 1)
            wind = [c for c in w if "wind" in c]
            v = w.reindex([d]).iloc[0]
            free = d.dayofweek >= 5 or d.date() in HOLIDAYS
            lag = [mean.get(o - day(n), np.nan) / month - 1 for n in (1, 2, 7)]
            x[t, k] = [*v, *(v[wind] ** 2 / 10), float(free), *lag]
            y[t, k], base[t, k] = mean.get(d, np.nan) / month - 1, month
    out = pd.DataFrame(index=t0s, columns=[1, 2, 3], dtype=float)
    for k in (1, 2, 3):
        rows = [t for t in t0s if (t, k) in x]
        a, b = np.array([x[t, k] for t in rows], float), np.array([y[t, k] for t in rows], float)
        ok = np.isfinite(a).all(axis=1)
        for i, t in enumerate(rows):
            past = np.array([u <= t - pd.Timedelta(k, unit="D") for u in rows]) & ok & np.isfinite(b)
            if past.sum() < 60 or not ok[i]:
                continue
            m, s = a[past].mean(axis=0), a[past].std(axis=0) + 1e-9
            z = (a[past] - m) / s
            c = np.linalg.solve(z.T @ z + RIDGE * np.eye(z.shape[1]), z.T @ (b[past] - b[past].mean()))
            out.loc[t, k] = (b[past].mean() + (a[i] - m) / s @ c + 1) * base[t, k]
    return out


def report(name: str, d: pd.DataFrame, new: pd.Series) -> None:
    ok = new.notna().groupby(d["t0"]).transform("all")
    g, n = d[ok], new[ok]
    night = pd.DataFrame({"WM": (g["p50"] - g["y"]).abs(), "new": (n - g["y"]).abs()}).groupby(g["t0"]).mean()
    t = e47.dm(night, "new", "WM")
    print(f"{name:34} {len(night):3} nights  WM {night['WM'].mean():.2f} -> {night['new'].mean():.2f} "
          f"({100 * (night['new'].mean() / night['WM'].mean() - 1):+.1f}%)  p {t['lag5']['p']:.3f} / {t['lag14']['p']:.3f}")


def main() -> None:
    lab = e52.DUMP.parent
    d = pd.concat([f[f["arm"] == "WM"] for f in map(pd.read_parquet, (
        lab / "exp053_confirm/forecasts.parquet", e52.DUMP / "forecasts_score.parquet"))], ignore_index=True)
    prices = e52.scored_prices()
    d = e52.add_truth(d, prices)
    level = d.groupby(["t0", "day"])["p50"].transform("mean")
    own = own_level(prices).stack().rename("own")
    mean = pd.Series(own.reindex(pd.MultiIndex.from_frame(d[["t0", "day"]])).to_numpy(), index=d.index)
    true = d.groupby(["t0", "day"])["y"].transform("mean")
    k = mean.notna()
    print(f"MAE of the day mean: WM {(level - true)[k].abs().mean():.2f}, own model {(mean - true)[k].abs().mean():.2f}")
    report("own level, half", d, d["p50"] + 0.5 * (mean - level))
    lear = pd.read_parquet(lab / "exp050_lear/forecasts_replay.parquet").set_index(["t0", "h"])["E_wx"]
    c3 = pd.read_parquet(lab / "exp051_chronos3/forecasts_score.parquet")
    c3 = c3[c3["arm"] == "T_all"].set_index(["t0", "h"])["p50"]
    both = {}
    for name, s in (("LEAR", lear), ("Chronos-3", c3)):
        v = both[name] = pd.Series(s.reindex(pd.MultiIndex.from_frame(d[["t0", "h"]])).to_numpy(), index=d.index)
        lv = v.groupby([d["t0"], d["day"]]).transform("mean")
        report(f"{name} level, half", d, d["p50"] + 0.5 * (lv - level))
        report(f"{name}, hourly average", d, (d["p50"] + v) / 2)
    report("mean of WM, LEAR and Chronos-3", d, (d["p50"] + both["LEAR"] + both["Chronos-3"]) / 3)
    report("own + Chronos-3 level, a third each", d, d["p50"] + (mean + both["Chronos-3"].groupby([d["t0"], d["day"]]).transform("mean") - 2 * level) / 3)


if __name__ == "__main__":
    main()
