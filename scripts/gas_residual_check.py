#!/usr/bin/env python3
"""Does the gas price still explain WM's error? Exploratory, on nights already read.

    .venv/bin/python -W ignore scripts/gas_residual_check.py

The nights of EXP-052 and EXP-053 with a stored gas price, 306 of 314. Per night and day ahead: WM's mean error (forecast
minus price), against the change of the TTF close known at tau over 7 and 28 days and
against its level relative to the mean of the context. Then a correction fitted on
earlier nights only (at least 60, targets all known), and what it does to the MAE.
A control uses WM's own day-1 error of the night before instead of gas.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import exp052_factorial as e52  # noqa: E402


def main() -> None:
    files = (e52.DUMP / "forecasts_score.parquet", e52.DUMP.with_name("exp053_confirm") / "forecasts.parquet")
    d = pd.concat([f[f["arm"] == "WM"] for f in map(pd.read_parquet, files)], ignore_index=True)
    d = e52.add_truth(d, e52.scored_prices())
    t0s = sorted(d["t0"].unique())
    gas = e52.by_tau(e52.MARKET, [e52.GAS], {e52.e47.tau_of(t) for t in t0s})
    t0s = [t for t in t0s if e52.e47.tau_of(t) in gas]   # gas is stored from 2026-02-05
    d = d[d["t0"].isin(t0s)]
    x = {}
    for t in t0s:
        s = gas[e52.e47.tau_of(t)][e52.GAS].dropna()
        s = s[s.index <= e52.e47.tau_of(t)]
        last = s.iloc[-1]
        ago = {n: s[s.index <= s.index[-1] - pd.Timedelta(n, unit="D")] for n in (7, 28)}
        x[t] = {"change_7d": last - ago[7].iloc[-1] if len(ago[7]) else np.nan,
                "change_28d": last - ago[28].iloc[-1] if len(ago[28]) else np.nan, "vs_context": last - s.mean()}
    x = pd.DataFrame(x).T
    err = d.groupby(["t0", "day"])["err"].mean().unstack()
    x["last_error"] = err[1].shift(1)   # day 1 of the night before ends at t0
    print("nights", len(x), "| gas EUR/MWh, days with a change", int((x["change_7d"] != 0).sum()))
    print("correlation with WM's mean error per day ahead:")
    print(pd.DataFrame({c: {f"day{k}": err[k].corr(x[c]) for k in (1, 2, 3)} for c in x}).round(2).to_string())
    for c in x:
        old, new = [], []
        for i, t in enumerate(t0s):
            past = [u for u in t0s[:i] if u <= t - pd.Timedelta(3, unit="D") and np.isfinite(x.loc[u, c])]
            if len(past) < 60 or not np.isfinite(x.loc[t, c]):
                continue
            g = d[d["t0"] == t]
            shift = np.zeros(len(g))
            for k in (1, 2, 3):
                b, a = np.polyfit(x.loc[past, c].astype(float), err.loc[past, k], 1)
                shift[(g["day"] == k).to_numpy()] = a + b * x.loc[t, c]
            old.append(g["abs"].mean())
            new.append((g["err"] - shift).abs().mean())
        print(f"{c:11} {len(old)} nights  MAE {np.mean(old):.2f} -> {np.mean(new):.2f}  ({100 * (np.mean(new) / np.mean(old) - 1):+.1f}%)")


if __name__ == "__main__":
    main()
