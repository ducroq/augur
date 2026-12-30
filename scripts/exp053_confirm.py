#!/usr/bin/env python3
"""EXP-053: EXP-052's candidate, WM, against C_all on 128 spring nights.

Pre-committed in docs/archive/experiment-backlog-run.md on 2026-12-30, before EXP-052 was run
(pinned in scripts/audit_registry.py). The candidate comes from
ml/shadow/exp052_factorial/summary.json. Read once: refuses to start if summary.json exists.

Before anything is scored, C_all must reproduce the forecasts EXP-047 stored for its
holiday tables (t0 2026-03-31..05-24) within 0.5 EUR/MWh.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- X_placebo reads each added series 168 hours earlier, in the context and in the
  forecast hours, from the same as-of table. That table goes back 56 days, so the
  placebo's added series lack about the first week of the context.
- Chronos-Bolt (B) is forecast with EXP-047's own code. Prices, scoring and the split
  into level and shape are EXP-052's.

Host: situla, in local/venv-chronos. Forecasts go to ~/lab/augur/shadow/exp053_confirm/.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos/bin/python -W ignore scripts/exp053_confirm.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp047_chronos2_weather as e47  # noqa: E402
import exp052_factorial as e52  # noqa: E402

OUT, DUMP = ROOT / "ml/shadow/exp053_confirm", e47.LAB / "shadow/exp053_confirm"
NIGHTS, X, PLACEBO = ("2026-01-29", "2026-06-05"), "WM", "X_placebo"
WEEK, G2_RATIO, MAX_DIFF = e47.hours(168), 1.02, 0.5


class Inputs(e52.Inputs):
    def item(self, arm: str, t0) -> dict:
        if arm != PLACEBO:
            return super().item(arm, t0)
        item = super().item(X, t0)
        future = pd.date_range(t0, periods=e47.STEPS, freq="h")
        past = pd.date_range(end=t0 - e47.hours(1), periods=len(item["target"]), freq="h")
        tau = e47.tau_of(t0)
        for n in e52.MEANS:
            series = self.wide[tau][n]
            item["past_covariates"][n] = series.reindex(past - WEEK).to_numpy(np.float32)
            item["future_covariates"][n] = series.reindex(future - WEEK).to_numpy(np.float32)
        market = self.market[tau].reindex(index=past - WEEK, columns=e52.M_SERIES)
        item["past_covariates"].update({n: market[n].to_numpy(np.float32) for n in e52.M_SERIES})
        return item


def evaluate(df: pd.DataFrame) -> dict:
    night = df.groupby(["t0", "arm"])["abs"].mean().unstack()
    mae = night.mean()
    day = df.groupby(["arm", "day"])["abs"].mean().unstack()
    ratio = {f"day{d}": round(float(day.loc[X, d] / day.loc["", d]), 4) for d in (1, 2, 3)}
    test = e47.dm(night, X, "")
    lower = bool(mae[X] < mae[""])
    df = df.assign(month=df["t0"].dt.tz_convert(e47.TZ_LOCAL).dt.strftime("%Y-%m"))
    names = {"": "C_all"}
    return {
        "n_nights": len(night), "candidate": X,
        "G1": bool(lower and test["pass"]), "G2": all(r <= G2_RATIO for r in ratio.values()),
        "inconclusive": bool(lower and not test["pass"]),
        "ratio_vs_C_all": round(float(mae[X] / mae[""]), 4), "ratio_vs_C_all_by_day": ratio,
        "ratio_vs_B": round(float(mae[X] / mae["B"]), 4),
        "tests": {"X_vs_C_all": test, "X_vs_X_placebo": e47.dm(night, X, PLACEBO), "X_vs_B": e47.dm(night, X, "B"),
                  "C_all_vs_B": e47.dm(night, "", "B"), "X_placebo_vs_C_all": e47.dm(night, PLACEBO, "")},
        "alternatives": {"1_chosen_by_luck": not lower, "2_any_series_would_do": bool(mae[X] >= mae[PLACEBO]),
                         "3_first_day_only": bool(ratio["day1"] < 1 and max(ratio["day2"], ratio["day3"]) >= 1)},
        "arms": {names.get(a, a): {"all": e52.summarise(g), **{f"day{d}": e52.summarise(x) for d, x in g.groupby("day")},
                                   **{m: e52.summarise(x) for m, x in g.groupby("month")},
                                   **{k: e52.summarise(x) for k, x in (("above_300", g[g["y"] > 300]), ("below_50", g[g["y"] < 50]))
                                      if len(x)}}
                 for a, g in df.groupby("arm")}}


def main() -> int:
    summary = OUT / "summary.json"
    if summary.exists():
        raise SystemExit(f"{summary} exists: the nights are read once")
    if json.loads((e52.OUT / "summary.json").read_text())["candidate"] != X:
        raise SystemExit("EXP-052 chose another candidate")
    for path, want in e52.SHA256.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"sha256 mismatch: {path}")
    t0s = e47.vintages(NIGHTS)
    prices = e52.scored_prices()
    df = e52.forecast(t0s, ["", X, PLACEBO], Inputs(t0s))
    old = pd.read_parquet(e47.DUMP / "forecasts_holidays.parquet")
    old = old[old["arm"] == "C_all"].set_index(["t0", "h"])["p50"]
    diff = (df[df["arm"] == ""].set_index(["t0", "h"])["p50"] - old).dropna().abs()
    check = {"n_hours": len(diff), "mean_abs_diff": round(float(diff.mean()), 6)}
    print("C_all against EXP-047's stored forecasts:", check, flush=True)
    if len(diff) != len(old) or diff.mean() > MAX_DIFF:
        raise SystemExit("C_all does not reproduce EXP-047; nothing scored")
    bolt = e47.forecast_window(NIGHTS, ["B"])[["t0", "arm", "h", "p10", "p50", "p90"]]
    df = pd.concat([df, bolt], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    df.to_parquet(DUMP / "forecasts.parquet", index=False)
    result = {"precommit": "docs/experiment-backlog.md EXP-053", "runner": "scripts/exp053_confirm.py",
              "harness": check, "data_sha256": {p.name: s for p, s in e52.SHA256.items()},
              **evaluate(e52.add_truth(df, prices))}
    summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("arms", "data_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
