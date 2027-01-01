#!/usr/bin/env python3
"""EXP-057: does knowing which plants are out of service lower the price error?

Pre-committed in docs/experiment-backlog.md on 2027-01-01 (pinned in
scripts/audit_registry.py), before any model was run on outage data. The Method is
fixed there; this file executes it. T_WM and WM are the stored forecasts of EXP-052,
EXP-053 and EXP-055.

Steps, in order
---------------
    harness c3, harness c2     The stored arm again on every fifteenth night, within 0.01
                               EUR/MWh, and the new arms on five. Prints no price error.
    forecast c3, forecast c2   The new arms on all 314 nights. Needs that model's harness.
                               Prints no price error.
    score                      Read once: refuses to start if summary.json exists.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- The 0.01 limits are on the largest absolute difference, over all three quantiles.
- A zone's total is the sum over its six fuels in the table.
- The gain of an inconclusive G1 is that of the pooled MAE, in per cent of T_WM's.

Host: situla. c3 runs in local/venv-chronos3, c2 and score in local/venv-chronos.
Forecasts go to ~/lab/augur/shadow/exp057_outages/.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos3/bin/python -W ignore \\
        scripts/exp057_outages.py harness c3
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp055_chronos3_wm as e55  # noqa: E402

e47, e51, e52 = e55.e47, e55.e51, e55.e52
OUT, DUMP = ROOT / "ml/shadow/exp057_outages", e47.LAB / "shadow/exp057_outages"
OUTAGES = e52.DATA / "asof/asof_outages_h96_2026-12-08.parquet"
OUTAGES_SHA256 = "0786d09e8a8fbecb506aea41d8d55cc2d18867fb2298c669f8bba90fa21e0b54"
ZONES, FUELS = ("NL", "BE", "DE_LU"), 6
NIGHTS, SHIFT = (e55.NEW[0], e55.AUTUMN[1]), 157
ARMS = {"c3": ["T_WMO", "T_WMO_placebo"], "c2": ["WMO"]}
STORED = {"c3": "T_WM", "c2": "WM"}
REVISION = {"c3": e51.C3_REVISION, "c2": e47.C2_REVISION}
MAX_DIFF, MAX_DAY, MIN_GAIN_PCT, HARNESS_STRIDE = 0.01, 1.02, 1.0, 15


def zone_totals(table: pd.DataFrame) -> dict:
    """tau -> hours x zones, MW out of service."""
    table = table.assign(zone=table["column"].str.extract(r"^out:(\w+)/", expand=False))
    if (table.groupby("zone")["column"].nunique().reindex(ZONES) != FUELS).any():
        raise SystemExit("the outage table lacks a zone or a fuel")
    total = table.groupby(["t0", "zone", "target_ts_utc"])["value"].sum().unstack("zone")[list(ZONES)]
    return {tau: g.droplevel("t0") for tau, g in total.groupby(level="t0")}


class Inputs(e52.Inputs):
    def __init__(self, t0s):
        super().__init__(t0s)
        self.nights = e47.vintages(NIGHTS)
        self.out = zone_totals(pd.read_parquet(OUTAGES))

    def outages(self, t0, index: pd.DatetimeIndex, placebo: bool) -> pd.DataFrame:
        """O at `index`. Placebo: of the night SHIFT further on, at the same distance to its t0."""
        source = self.nights[(self.nights.index(t0) + SHIFT) % len(self.nights)] if placebo else t0
        o = self.out[e47.tau_of(source)].reindex(index + (source - t0))
        if o.isna().any().any():
            raise ValueError(f"no outage data for some hours of {t0}")
        return o

    def item(self, arm: str, t0) -> dict:
        item = super().item("WM", t0)
        if "WMO" in arm:
            context = pd.date_range(end=t0 - pd.Timedelta("1h"), periods=len(item["target"]), freq="h")
            future = pd.date_range(t0, periods=e47.STEPS, freq="h")
            for key, index in (("past_covariates", context), ("future_covariates", future)):
                o = self.outages(t0, index, "placebo" in arm)
                item[key].update({f"out_{z}": o[z].to_numpy(np.float32) for z in ZONES})
        return item


def forecast(model: str, arms: list, t0s: list, inputs: Inputs) -> pd.DataFrame:
    """Long frame (t0, arm, h, p10, p50, p90), h = 1..72."""
    if model == "c2":
        return e52.forecast(t0s, arms, inputs)
    jobs = [(arm, t0) for arm in arms for t0 in t0s]
    q = e51.predict([inputs.item(arm, t0) for arm, t0 in jobs])
    return pd.concat([pd.DataFrame({"t0": t0, "arm": arm, "h": np.arange(1, e47.STEPS),
                                    **{b: a[1:, i] for i, b in enumerate(e55.BANDS)}})
                      for (arm, t0), a in zip(jobs, q)], ignore_index=True)


def stored(arm: str) -> pd.DataFrame:
    d = pd.read_parquet(e55.DUMP / "forecasts.parquet") if arm == "T_WM" else e55.stored_c2()
    return d.loc[d["arm"] == arm, ["t0", "arm", "h", *e55.BANDS]]


def harness(model: str) -> dict:
    every = e47.vintages(NIGHTS)
    nights, five = every[::HARNESS_STRIDE], every[::len(every) // 5][:5]
    inputs, old, primary = Inputs(sorted({*nights, *five})), STORED[model], ARMS[model][0]
    again = forecast(model, [old], nights, inputs)
    new = forecast(model, ARMS[model], five, inputs)
    out = {"revision": REVISION[model], "n_stored_again": len(nights), "n_new": len(five),
           "stored_max_diff": round(e55.max_diff(again, stored(old)), 6),
           "finite": bool(np.isfinite(new[e55.BANDS]).all().all()),
           "outages_change_the_forecast": e55.max_diff(new[new["arm"] == primary].assign(arm=old), stored(old)) > 0}
    if model == "c3":
        out["two_runs_max_diff"] = round(e55.max_diff(forecast(model, [primary], five, inputs), new), 6)
    out["pass"] = (out["finite"] and out["outages_change_the_forecast"]
                   and max(out["stored_max_diff"], out.get("two_runs_max_diff", 0)) <= MAX_DIFF)
    return out


def evaluate(df: pd.DataFrame) -> dict:
    """df: add_truth's frame, all five arms on all nights."""
    night = df.groupby(["t0", "arm"])["abs"].mean().unstack()
    if night.isna().any().any() or night.shape[1] != 5:
        raise SystemExit("an arm is missing on some nights")
    df = df.assign(month=df["t0"].dt.tz_convert(e47.TZ_LOCAL).dt.strftime("%Y-%m"),
                   period=np.where(df["t0"].isin(set(e47.vintages(e55.NEW))), "before_0825", "from_0825"))
    day, high = df.groupby(["arm", "day"])["abs"].mean().unstack(), df[df["y"] > 300].groupby("arm")["abs"].mean()
    mae = night.mean()
    main, content = e55.compare(night, "T_WMO", "T_WM"), e55.compare(night, "T_WMO", "T_WMO_placebo")
    by_day = {f"day{d}": float(day.loc["T_WMO", d] / day.loc["T_WM", d]) for d in (1, 2, 3)}
    lower, gain = bool(mae["T_WMO"] < mae["T_WM"]), float(100 * (1 - mae["T_WMO"] / mae["T_WM"]))
    g1, g2 = bool(lower and main["pass"]), max(by_day.values()) <= MAX_DAY
    g3 = bool(mae["T_WMO"] < mae["T_WMO_placebo"] and content["pass"])
    early = night.index.isin(e47.vintages(e55.NEW))
    return {
        "n_nights": len(night), "G1": g1, "G2": g2, "G3": g3, "G1_inconclusive": bool(lower and not main["pass"]),
        "gain_pct": round(gain, 2), "live_arm_once_EDH_has_outages": bool((g1 or (lower and gain >= MIN_GAIN_PCT)) and g2 and g3),
        "ratio_by_day": {k: round(v, 4) for k, v in by_day.items()},
        "T_WMO_vs_T_WM": main, "T_WMO_vs_placebo": content,
        "placebo_vs_T_WM": e55.compare(night, "T_WMO_placebo", "T_WM"), "WMO_vs_WM": e55.compare(night, "WMO", "WM"),
        "T_WMO_vs_T_WM_before_0825": e55.compare(night[early], "T_WMO", "T_WM"),
        "T_WMO_vs_T_WM_from_0825": e55.compare(night[~early], "T_WMO", "T_WM"),
        "above_300": {"n_hours": int((df["y"] > 300).sum() // 5), "mae": {k: round(float(v), 2) for k, v in high.items()}},
        "alternatives": {"1_price_history_says_it": not lower,
                         "2_any_series_would_do": not mae["T_WMO"] < mae["T_WMO_placebo"],
                         "3_no_help_above_300": not high["T_WMO"] < high["T_WM"],
                         "4_only_chronos3": bool(lower and not mae["WMO"] < mae["WM"])},
        "arms": {a: {"all": e52.summarise(g), **{f"day{d}": e52.summarise(x) for d, x in g.groupby("day")},
                     **{m: e52.summarise(x) for c in ("period", "month") for m, x in g.groupby(c)},
                     "above_300": e52.summarise(g[g["y"] > 300])} for a, g in df.groupby("arm")}}


def check_data() -> dict:
    want = {**e52.SHA256, OUTAGES: OUTAGES_SHA256}
    for path, sha in want.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise SystemExit(f"sha256 mismatch: {path}")
    return {p.name: s for p, s in want.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["harness", "forecast", "score"])
    ap.add_argument("model", nargs="?", choices=list(ARMS))
    ap.add_argument("--workers", type=int, default=e51.WORKERS, help="c3 only; about 1.2 GB each")
    a = ap.parse_args()
    e51.WORKERS = a.workers
    if (a.mode == "score") == bool(a.model):
        ap.error("harness and forecast need a model, score takes none")
    summary, files = OUT / "summary.json", {m: DUMP / f"forecasts_{m}.parquet" for m in ARMS}
    if summary.exists():
        raise SystemExit(f"{summary} exists: the nights are read once")
    data = check_data()
    OUT.mkdir(parents=True, exist_ok=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    if a.mode == "harness":
        result = {**harness(a.model), "outages_sha256": OUTAGES_SHA256}
        (OUT / f"harness_{a.model}.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        return 0 if result["pass"] else 1
    for m in [a.model] if a.model else ARMS:
        path = OUT / f"harness_{m}.json"
        h = json.loads(path.read_text()) if path.exists() else {}
        if not h.get("pass") or (h["revision"], h["outages_sha256"]) != (REVISION[m], OUTAGES_SHA256):
            raise SystemExit(f"run harness {m} first; it has not passed on this revision and table")
    if a.mode == "forecast":
        if files[a.model].exists():
            raise SystemExit(f"{files[a.model]} exists")
        t0s = e47.vintages(NIGHTS)
        forecast(a.model, ARMS[a.model], t0s, Inputs(t0s)).to_parquet(files[a.model], index=False)
        return 0
    df = pd.concat([*map(pd.read_parquet, files.values()), *map(stored, STORED.values())], ignore_index=True)
    sources = [*files.values(), e55.DUMP / "forecasts.parquet", e52.DUMP / "forecasts_score.parquet", e55.SPRING_DUMP]
    result = {"precommit": "docs/experiment-backlog.md EXP-057", "runner": "scripts/exp057_outages.py",
              "models": [[e51.C3_ID, e51.C3_REVISION, e51.C3_PACKAGE], [e47.C2_ID, e47.C2_REVISION]], "data_sha256": data,
              "forecasts_sha256": {f"{p.parent.name}/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              **evaluate(e52.add_truth(df, e52.scored_prices()))}
    summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("arms", "data_sha256", "forecasts_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
