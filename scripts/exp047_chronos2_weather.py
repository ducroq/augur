#!/usr/bin/env python3
"""EXP-047 Stage 1: Chronos-2 with as-of weather and the calendar vs Chronos-Bolt.

Pre-committed in docs/experiment-backlog.md on 2026-12-27 (pinned in
scripts/audit_registry.py PRECOMMIT_REV_BY_ID), before Chronos-2 was run on any
t0 after 2026-08-21. The Method is fixed there; this file executes Stage 1,
which is exploratory. It decides only whether the live arms start.

Arms: B (Chronos-Bolt), C (Chronos-2, prices only), C_cal, C_wx, C_all (PRIMARY),
C_placebo (future weather from 168 h earlier), C_late (overwritten weather), R.
B, C, C_all and C_placebo define the population; the others never drop a vintage.

Gates (C_all). MAE pooled over all scored hours; DM on each vintage's mean
absolute error, one-sided p < 0.05 at HAC lags 5 and 14.
    G1  at least 5% below B, and the test passes against B.
    G2  per block at most 2% above B.
    G3  below C, and the test passes against C.
Fewer than 60 vintages: insufficient data. The live arms start unless C_all's
MAE is more than 5% above B's.

Modes, in order
---------------
    harness  EXP-028's own t0 and context: B and C against the stored EXP-021 and
             EXP-028 forecasts, mean absolute difference at most 0.5 EUR/MWh.
    dev      every fourth t0 of 2026-06-06..08-21, this runner's inputs. Decides nothing.
    holidays the spring 2026 holiday tables, to holidays.json. Not gated.
    score    t0 2026-08-25..12-08, read once: refuses to start if summary.json
             exists or the harness has not passed on this file's model revisions.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- Chronos-2 revision 29ec3766, the one EXP-028 ran. The Method dates the weights
  2026-06-05; that was a README edit. model.safetensors has had one sha256 since
  2025-10-30, so contamination of either window is ruled out by date.
- C_late reads the overwritten values for context hours as well as future ones.
- The band is the sorted p10/p90; the point forecast is the sorted median.
- CQR replays production's compute_cqr_q per arm over the scored window, from
  hours at or before t0. It starts empty at the first vintage.
- R has no band, so it gets no quantile score and no coverage.
- Holiday tables: vintages t0 2026-03-31..05-24, scored on the hours whose Dutch
  date is a holiday from 2026-04-03 to 2026-05-25.

Host: situla, in local/venv-chronos (requirements.lock), HF_HUB_OFFLINE=1. Forecasts go to
~/lab/augur/shadow/exp047_chronos2_weather/.

    PYTHONPATH=.:scripts local/venv-chronos/bin/python -W ignore \\
        scripts/exp047_chronos2_weather.py harness|dev|holidays|score
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from ml.shadow import update_fm  # noqa: E402
from ml.shadow.evaluate_shadow import TZ_LOCAL, load_price_history  # noqa: E402
from ml.shadow.metrics import diebold_mariano, per_observation_quantile_score  # noqa: E402
from ml.shadow.update_profile import BLOCKS, nl_holidays, predict_hour, weekend_pool  # noqa: E402
from ml.shadow.update_shadow import _normalize_parquet_index, compute_cqr_q  # noqa: E402

LAB = Path.home() / "lab/augur"
PRICES = LAB / "data/training_history_2026-12-12.parquet"
ASOF = LAB / "data/asof/asof_commit_h96_2026-12-12.parquet"
FINAL = LAB / "data/asof/final_asof_commit_h96_2026-12-12.parquet"
SHA256 = {
    PRICES: "45e7292d91cd923ce4a61ca1457c5f7b6950d7b17f2058de61a23d0d7d3fb4de",
    ASOF: "cabced385698375959cb769e5a9b19478f3562ed4d1e84bb7042bb5e72c5095d",
    FINAL: "fdc54108c0a874526f1cc6e7480fca8d7425329ee579c5956749abd1c8f05ad4",
}
OUT = ROOT / "ml/shadow/exp047_chronos2_weather"
DUMP = LAB / "shadow/exp047_chronos2_weather"
C2_ID, C2_REVISION = "amazon/chronos-2", "29ec3766d36d6f73f0696f85560a422f50e8498c"
MODELS = {"B": (update_fm.MODEL_ID, update_fm.MODEL_REVISION), "C": (C2_ID, C2_REVISION)}
WORKERS, CHUNK = 8, 4
DEV_STRIDE = 4                  # the development window decides nothing
Q = [0.1, 0.5, 0.9]
STEPS = 73                      # t0 .. t0+72h, since the context ends at t0-1h
WEATHER = ["wind_speed_80m", "solar_ghi", "temperature"]
WINDOWS = {"dev": ("2026-06-06", "2026-08-21"), "score": ("2026-08-25", "2026-12-08"),
           "holidays": ("2026-03-31", "2026-05-24")}
HOLIDAY_SPAN = ("2026-04-03", "2026-05-25")
CORE = ["B", "C", "C_all", "C_placebo"]
EXTRA = ["C_cal", "C_wx", "C_late", "R"]
HOLIDAYS = nl_holidays(range(2025, 2028))
MIN_VINTAGES, G1_RATIO, G2_RATIO, MAX_P, LAGS = 60, 0.95, 1.02, 0.05, (5, 14)
START_RATIO, HARNESS_MAX_DIFF, MIN_CALIB_DAYS = 1.05, 0.5, 3


def hours(n: int) -> pd.Timedelta:
    return pd.Timedelta(n, unit="h")


# --- inputs ------------------------------------------------------------------

def vintages(window) -> list[pd.Timestamp]:
    return [(d + hours(23)).tz_localize(TZ_LOCAL).tz_convert("UTC") for d in pd.date_range(*window)]


def tau_of(t0: pd.Timestamp) -> pd.Timestamp:
    """23:00 UTC on the day before t0's Dutch date."""
    day = t0.tz_convert(TZ_LOCAL).normalize().tz_localize(None)
    return (day - hours(1)).tz_localize("UTC")


def calendar(index: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    local = index.tz_convert(TZ_LOCAL)
    holiday = np.array([d in HOLIDAYS for d in local.date])
    angle = 2 * np.pi * local.weekday.to_numpy() / 7
    return {"is_free_day": (holiday | (local.weekday.to_numpy() >= 5)).astype(np.float32),
            "is_holiday": holiday.astype(np.float32),
            "dow_sin": np.sin(angle).astype(np.float32),
            "dow_cos": np.cos(angle).astype(np.float32)}


class Weather:
    """Weather by hour, as known at tau, or as finally overwritten."""

    def __init__(self):
        asof = pd.read_parquet(ASOF, filters=[("column", "in", WEATHER)])
        self.asof = {k: g.pivot(index="target_ts_utc", columns="column", values="value")
                     for k, g in asof.groupby("t0")}
        final = pd.read_parquet(FINAL, filters=[("column", "in", WEATHER)])
        self.final = final.pivot(index="target_ts_utc", columns="column", values="value")

    def at(self, table, index) -> dict[str, np.ndarray]:
        frame = table.reindex(index=index, columns=WEATHER)
        return {c: frame[c].to_numpy(dtype=np.float32) for c in WEATHER}


def chronos2_input(arm, context: pd.Series, t0, weather: Weather) -> dict:
    past = context.index
    future = pd.date_range(t0, periods=STEPS, freq="h")
    assert past[-1] == t0 - hours(1)
    pc, fc = {}, {}
    if arm in ("C_cal", "C_all", "C_placebo", "C_late"):
        pc.update(calendar(past))
        fc.update(calendar(future))
    if arm in ("C_wx", "C_all", "C_placebo", "C_late"):
        table = weather.final if arm == "C_late" else weather.asof[tau_of(t0)]
        pc.update(weather.at(table, past))
        shift = hours(168) if arm == "C_placebo" else hours(0)
        fc.update(weather.at(table, future - shift))
    item = {"target": context.to_numpy(dtype=np.float32)}
    if pc:
        item.update(past_covariates=pc, future_covariates=fc)
    return item


# --- models ------------------------------------------------------------------

_PIPES: dict = {}


def _work(job) -> np.ndarray:
    """One chunk in a worker process: (chunk, STEPS, 3) quantiles."""
    import torch
    from chronos import BaseChronosPipeline
    model, items = job
    if model not in _PIPES:
        torch.set_num_threads(1)
        _PIPES[model] = BaseChronosPipeline.from_pretrained(
            MODELS[model][0], revision=MODELS[model][1], device_map="cpu", torch_dtype=torch.float32)
    if model == "B":
        items = [torch.tensor(x) for x in items]
    q, _ = _PIPES[model].predict_quantiles(items, prediction_length=STEPS, quantile_levels=Q)
    # Chronos-2 returns (n_variates, steps, quantiles) per item, Bolt (steps, quantiles).
    return np.stack([a[0] if a.ndim == 3 else a for a in (np.asarray(x) for x in q)])


def predict(runs: dict[str, tuple[str, list]]) -> dict[str, np.ndarray]:
    """arm -> (n, STEPS, 3), over WORKERS single-thread processes: threads scale badly here."""
    jobs, owner = [], []
    for arm, (model, items) in runs.items():
        for i in range(0, len(items), CHUNK):
            jobs.append((model, items[i:i + CHUNK]))
            owner.append(arm)
    start = time.time()
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(_work, jobs))
    print(f"{sum(len(j[1]) for j in jobs)} forecasts in {time.time() - start:.0f}s", flush=True)
    return {arm: np.concatenate([p for p, o in zip(parts, owner) if o == arm]) for arm in runs}


def forecast_window(window, arms, stride=1) -> pd.DataFrame:
    """Long frame (t0, h, arm, p10, p50, p90) for h = 1..72."""
    parquet = _normalize_parquet_index(pd.read_parquet(PRICES))
    scored = load_price_history(PRICES).to_dict()
    t0s = vintages(window)[::stride]
    contexts = [update_fm.build_context(parquet, t0) for t0 in t0s]
    weather = Weather()
    frames = []

    def add(arm, q):
        srt = np.sort(q, axis=2)[:, 1:, :]          # drop step 0 (t0 itself)
        for t0, a in zip(t0s, srt):
            frames.append(pd.DataFrame({"t0": t0, "h": np.arange(1, STEPS), "arm": arm,
                                        "p10": a[:, 0], "p50": a[:, 1], "p90": a[:, 2]}))

    runs = {}
    for arm in arms:
        if arm == "B":
            runs[arm] = ("B", [c.to_numpy(dtype=np.float32) for c in contexts])
        elif arm != "R":
            runs[arm] = ("C", [chronos2_input(arm, c, t0, weather) for c, t0 in zip(contexts, t0s)])
    for arm, q in predict(runs).items():
        add(arm, q)
    if "R" in arms:
        for t0 in t0s:
            day = t0.tz_convert(TZ_LOCAL).date()
            pool = weekend_pool(HOLIDAYS, day - pd.Timedelta(days=95), day + pd.Timedelta(days=4))
            p = [predict_hour(t0 + hours(h), t0, scored, HOLIDAYS, pool)[0] for h in range(1, STEPS)]
            frames.append(pd.DataFrame({"t0": t0, "h": np.arange(1, STEPS), "arm": "R",
                                        "p50": np.array(p, dtype=float)}))
    df = pd.concat(frames, ignore_index=True)
    df["ts"] = df["t0"] + pd.to_timedelta(df["h"], unit="h")
    df["y"] = df["ts"].map(scored)
    df["week_ago"] = (df["ts"] - hours(168)).map(scored)
    df["block"] = pd.cut(df["h"], [0, 24, 48, 72], labels=list(BLOCKS)).astype(str)
    return df


# --- scoring -----------------------------------------------------------------

def population(df: pd.DataFrame) -> list:
    core = df[df["arm"].isin(CORE)]
    ok = core["y"].notna() & np.isfinite(core["p50"]) & np.isfinite(core["p10"]) & np.isfinite(core["p90"])
    n = ok.groupby(core["t0"]).sum()
    return list(n.index[n == len(CORE) * (STEPS - 1)])


def add_cqr(df: pd.DataFrame) -> pd.DataFrame:
    """Production's CQR replayed per arm, from hours at or before each t0."""
    parts = []
    for _, g in df[df["p10"].notna()].groupby("arm"):
        rows = g.rename(columns={"y": "realized"}).copy()
        rows["eval_day"] = rows["t0"].dt.strftime("%Y-%m-%d")
        rows["timestamp_utc"] = rows["ts"].map(lambda x: x.isoformat())
        for c in ("p10", "p50", "p90"):
            rows[f"{c}_raw"] = rows[c]
        for t0, v in rows.groupby("t0"):
            past = rows[(rows["t0"] < t0) & (rows["ts"] <= t0) & (rows["ts"] > t0 - pd.Timedelta(days=30))]
            q, days = compute_cqr_q(past.to_dict("records"), t0.strftime("%Y-%m-%d"))
            parts.append(pd.DataFrame({"arm": v["arm"], "t0": t0, "h": v["h"],
                                       "cqr_q": q, "cqr_days": days}))
    return df.merge(pd.concat(parts), on=["arm", "t0", "h"], how="left")


def dm(errors: pd.DataFrame, a: str, b: str) -> dict:
    out = {}
    for lag in LAGS:
        r = diebold_mariano(errors[a].to_numpy(), errors[b].to_numpy(), hac_lags=lag)
        out[f"lag{lag}"] = {"mean_diff": round(float(r.mean_diff), 4), "p": float(r.p_value_one_sided)}
    out["pass"] = all(v["p"] < MAX_P for v in list(out.values()))   # p < 0.05 implies a lower mean
    return out


def summarise(g: pd.DataFrame) -> dict:
    err = g["p50"] - g["y"]
    known = g["week_ago"].notna()
    naive = (g["week_ago"] - g["y"]).abs()[known].mean()
    out = {"n_hours": int(err.notna().sum()), "mae": err.abs().mean(), "bias": err.mean(),
           "rel_mae_week_ago": err.abs()[known].mean() / naive}
    if g["p10"].notna().all():
        out["quantile_score"] = per_observation_quantile_score(
            g["y"].to_numpy(), g[["p10", "p50", "p90"]].to_numpy(), np.array(Q)).mean()
        out["cov_lower"] = (g["y"] >= g["p10"]).mean()
        out["cov_upper"] = (g["y"] <= g["p90"]).mean()
        c = g[g["cqr_days"] >= MIN_CALIB_DAYS] if "cqr_days" in g else g.iloc[:0]
        if len(c):
            out["cqr_cov_lower"] = (c["y"] >= c["p10"] - c["cqr_q"]).mean()
            out["cqr_cov_upper"] = (c["y"] <= c["p90"] + c["cqr_q"]).mean()
            out["cqr_n_hours"] = int(len(c))
    return {k: round(float(v), 4) if k[:2] != "n_" else v for k, v in out.items()}


def tables(df: pd.DataFrame) -> dict:
    df = df.assign(month=df["t0"].dt.tz_convert(TZ_LOCAL).dt.strftime("%Y-%m"))
    out = {}
    for arm, g in df.groupby("arm"):
        out[arm] = {"pooled": summarise(g),
                    "by_block": {b: summarise(x) for b, x in g.groupby("block")},
                    "by_month": {m: summarise(x) for m, x in g.groupby("month")}}
    return out


def evaluate(df: pd.DataFrame) -> dict:
    keep = population(df)
    d = add_cqr(df)
    d = d[d["t0"].isin(keep)]
    abs_err = d.assign(e=(d["p50"] - d["y"]).abs())
    per_vintage = abs_err.groupby(["t0", "arm"])["e"].mean().unstack().sort_index()
    mae = abs_err.groupby("arm")["e"].mean()
    block = abs_err.groupby(["arm", "block"])["e"].mean()
    vs_b, vs_c = dm(per_vintage, "C_all", "B"), dm(per_vintage, "C_all", "C")
    ratio = {b: float(block["C_all", b] / block["B", b]) for b in BLOCKS}
    pooled_ratio = float(mae["C_all"] / mae["B"])
    g1 = bool(pooled_ratio <= G1_RATIO and vs_b["pass"])
    g2 = all(r <= G2_RATIO for r in ratio.values())
    g3 = bool(mae["C_all"] < mae["C"] and vs_c["pass"])
    late = dm(per_vintage.dropna(subset=["C_late"]), "C_late", "B")
    late_g1 = bool(mae["C_late"] / mae["B"] <= G1_RATIO and late["pass"])
    enough = len(keep) >= MIN_VINTAGES
    return {
        "n_vintages": len(keep), "enough_data": enough,
        "G1": g1, "G2": g2, "G3": g3, "ratio_vs_B": round(pooled_ratio, 4),
        "ratio_vs_B_by_block": {b: round(r, 4) for b, r in ratio.items()},
        "ratio_vs_C": round(float(mae["C_all"] / mae["C"]), 4),
        "inconclusive": {"G1": bool(not g1 and mae["C_all"] < mae["B"]),
                         "G3": bool(not g3 and mae["C_all"] < mae["C"])},
        "tests": {"C_all_vs_B": vs_b, "C_all_vs_C": vs_c,
                  "C_all_vs_C_placebo": dm(per_vintage, "C_all", "C_placebo"),
                  "C_vs_B": dm(per_vintage, "C", "B"), "C_late_vs_B": late},
        "alternatives": {
            "1_model_not_inputs": g1 and not g3,
            "2_season_not_weather": bool(mae["C_all"] >= mae["C_placebo"]),
            "3_needs_late_weather": late_g1 and not g1,
            "4_first_day_only": bool(ratio["h1_24"] < 1 and max(ratio["h25_48"], ratio["h49_72"]) >= 1)},
        "start_live_arms": bool(pooled_ratio <= START_RATIO),
        "arms": tables(d),
    }


def holiday_table() -> dict:
    df = forecast_window(WINDOWS["holidays"], ["B", "C", "C_all"])
    df.to_parquet(DUMP / "forecasts_holidays.parquet")
    df = add_cqr(df)
    day = df["ts"].dt.tz_convert(TZ_LOCAL).dt.date
    lo, hi = (pd.Timestamp(x).date() for x in HOLIDAY_SPAN)
    df = df[[d in HOLIDAYS and lo <= d <= hi for d in day] & df["y"].notna()]
    return {"note": "Not gated. The Method marks these as before the weights date (2026-06-05); the weights "
                    "file itself dates from 2025-10-30. Temperature is missing from mid-May.",
            "span": list(HOLIDAY_SPAN), "arms": tables(df)}


# --- harness -----------------------------------------------------------------

def harness() -> dict:
    import exp028_chronos2_covariates as e28
    old = LAB / "shadow"
    stored_c = pd.read_parquet(old / "exp028_chronos2/c2_predictions.parquet")
    stored_c = stored_c[stored_c["variant"] == "c2_univariate"].set_index(["t0", "horizon_h"])["p50"]
    stored_b = pd.read_parquet(old / "exp021_foundation_aligned/fm_predictions.parquet")
    stored_b = stored_b.set_index(["t0", "horizon_h"])["p50"]
    t0s = sorted(stored_c.index.get_level_values(0).unique())
    ctx = pd.read_parquet(old / "exp021_foundation_aligned/contexts.parquet")
    ctx = {t0: g.sort_values("pos")["price"].to_numpy(dtype=np.float32) for t0, g in ctx.groupby("t0")}

    fundamentals = LAB / "data/training_history_fundamentals.parquet"
    features, prices = e28.load_frame_ext(fundamentals, e28.required_columns(list(e28.CTL_VARIANTS)))
    px = pd.read_parquet(fundamentals).tz_convert("UTC").sort_index()
    items = [e28.build_inputs(features, prices, px, t0, [], [], 1)[0] for t0 in t0s]

    out = {"n_vintages": len(t0s), "revisions": {"B": update_fm.MODEL_REVISION, "C": C2_REVISION}}
    got = predict({"B": ("B", [ctx[t] for t in t0s]), "C": ("C", items)})
    for arm, stored in (("B", stored_b), ("C", stored_c)):
        p50 = np.sort(got[arm], axis=2)[:, 1:, 1]
        mine = pd.DataFrame(p50, index=pd.Index(t0s, name="t0"), columns=range(1, STEPS)).stack()
        diff = (mine.reindex(stored.index) - stored).dropna().abs()
        out[arm] = {"n_hours": int(len(diff)), "mean_abs_diff": round(float(diff.mean()), 4),
                    "max_abs_diff": round(float(diff.max()), 4)}
    out["pass"] = all(out[a]["mean_abs_diff"] <= HARNESS_MAX_DIFF and out[a]["n_hours"] > 0 for a in got)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["harness", "dev", "holidays", "score"])
    mode = ap.parse_args().mode
    summary, passed = OUT / "summary.json", OUT / "harness.json"
    if mode == "score":
        if summary.exists():
            raise SystemExit(f"{summary} exists: the scored window is read once")
        h = json.loads(passed.read_text()) if passed.exists() else {}
        if not h.get("pass") or h["revisions"] != {"B": update_fm.MODEL_REVISION, "C": C2_REVISION}:
            raise SystemExit("run the harness first; it has not passed on these revisions")
    for path, want in SHA256.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"sha256 mismatch: {path}")
    OUT.mkdir(parents=True, exist_ok=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    if mode == "harness":
        result = harness()
        passed.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        return 0 if result["pass"] else 1
    if mode == "holidays":
        result = holiday_table()
        (OUT / "holidays.json").write_text(json.dumps(result, indent=2) + "\n")
        for arm, t in result["arms"].items():
            print(arm, t["pooled"], {b: x["mae"] for b, x in t["by_block"].items()})
        return 0
    df = forecast_window(WINDOWS[mode], CORE + EXTRA, DEV_STRIDE if mode == "dev" else 1)
    df.to_parquet(DUMP / f"forecasts_{mode}.parquet")
    result = {"precommit": "docs/experiment-backlog.md EXP-047 Stage 1",
              "runner": "scripts/exp047_chronos2_weather.py", "window": list(WINDOWS[mode]),
              "models": {"B": update_fm.MODEL_REVISION, "C": C2_REVISION},
              "data_sha256": {p.name: s for p, s in SHA256.items()}, **evaluate(df)}
    if mode == "score":
        summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "arms"}, indent=1))
    for arm, t in result["arms"].items():
        print(arm, t["pooled"], {b: x["mae"] for b, x in t["by_block"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
