#!/usr/bin/env python3
"""EXP-051 Steps 1 and 2: Chronos-3-small on EXP-047's inputs and scored window.

Pre-committed in docs/experiment-backlog.md on 2026-12-29 (pinned in
scripts/audit_registry.py PRECOMMIT_REV_BY_ID), before any Chronos-3 model was
run on our data. The Method is fixed there; this file executes Steps 1 and 2.
Step 2 is exploratory: EXP-047 has read that window. It decides only whether the
live arm starts (T_all's pooled MAE at most 5% above C_all's).

Modes, in order
---------------
    feasibility  one T_all forecast on random numbers of the real shape: seconds
                 and peak memory. For sadalsuud; needs no data and no keys.
    harness      development window: every forecast finite, two runs within 0.01.
                 Reports no error against prices.
    score        t0 2026-08-25..12-08, once: refuses to start if summary.json
                 exists or the harness has not passed on this revision and version.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- B and C_all are EXP-047's stored forecasts, and the vintages are its 83.
- CQR replays production's per arm, as EXP-047 did, starting empty.
- The harness runs every fourth t0 of the development window, as EXP-047's `dev`.
- Detectable gain: (1.645 + 0.842) x the HAC standard error of the per-vintage
  difference with C_all, scaled from 83 to 90 vintages, as a share of C_all's MAE.

Host: situla (harness, score), in local/venv-chronos3 (requirements-chronos3.lock),
HF_HUB_OFFLINE=1. Forecasts go to ~/lab/augur/shadow/exp051_chronos3/.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos3/bin/python -W ignore \\
        scripts/exp051_chronos3_replay.py feasibility|harness|score
"""
import argparse
import hashlib
import json
import resource
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp047_chronos2_weather as e47  # noqa: E402
from ml.shadow import update_fm  # noqa: E402

C3_ID, C3_REVISION = "amazon/chronos-3-small", "970fce788f2d59b637d65c748afc6e6ee580a14c"
C3_PACKAGE = "3.0.0"
WORKERS = 10                    # about 1.2 GB each; situla has 16 threads and 29 GB
OUT = ROOT / "ml/shadow/exp051_chronos3"
DUMP = e47.LAB / "shadow/exp051_chronos3"
STORED = e47.DUMP / "forecasts_score.parquet"
STORED_VINTAGES = 83
START_RATIO, HARNESS_MAX_DIFF, TARGET, Z = 1.05, 0.01, 90, 1.645 + 0.842
_PIPE = None


def load(threads: int):
    import torch
    from chronos import Chronos3Pipeline
    if version("chronos-forecasting") != C3_PACKAGE:
        raise SystemExit(f"chronos-forecasting is {version('chronos-forecasting')}, not {C3_PACKAGE}")
    torch.set_num_threads(threads)
    return Chronos3Pipeline.from_pretrained(C3_ID, revision=C3_REVISION, device_map="cpu",
                                            dtype=torch.float32)


def forecast(pipe, item: dict) -> np.ndarray:
    """(STEPS, 3) sorted quantiles. One item per call, as the live step does."""
    q, _ = pipe.predict_quantiles([item], prediction_length=e47.STEPS, quantile_levels=e47.Q)
    a = np.asarray(q[0])
    if a.shape != (1, e47.STEPS, len(e47.Q)):
        raise ValueError(f"unexpected forecast shape {a.shape}")
    return np.sort(a[0], axis=1)


def _work(item: dict) -> np.ndarray:
    global _PIPE
    if _PIPE is None:
        _PIPE = load(1)
    return forecast(_PIPE, item)


def predict(items: list) -> np.ndarray:
    start = time.time()
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        out = np.stack(list(pool.map(_work, items, chunksize=2)))
    print(f"{len(items)} forecasts in {time.time() - start:.0f}s", flush=True)
    return out


def inputs(t0s: list) -> list:
    parquet = e47._normalize_parquet_index(pd.read_parquet(e47.PRICES))
    weather = e47.Weather()
    return [e47.chronos2_input("C_all", update_fm.build_context(parquet, t0), t0, weather) for t0 in t0s]


def feasibility() -> dict:
    rng = np.random.default_rng(0)
    names = ["is_free_day", "is_holiday", "dow_sin", "dow_cos", *e47.WEATHER]
    n = 56 * 24
    item = {"target": rng.normal(80, 40, n).astype(np.float32),
            "past_covariates": {k: rng.normal(size=n).astype(np.float32) for k in names},
            "future_covariates": {k: rng.normal(size=e47.STEPS).astype(np.float32) for k in names}}
    start = time.time()
    pipe = load(update_fm.TORCH_THREADS)
    loaded = time.time()
    q = forecast(pipe, item)
    out = {"load_s": round(loaded - start, 1), "forecast_s": round(time.time() - loaded, 1),
           "peak_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
           "threads": update_fm.TORCH_THREADS, "finite": bool(np.isfinite(q).all())}
    out["pass"] = out["finite"] and out["load_s"] + out["forecast_s"] < 600 and out["peak_gb"] < 8
    return out


def harness() -> dict:
    t0s = e47.vintages(e47.WINDOWS["dev"])[::e47.DEV_STRIDE]
    items = inputs(t0s)
    both = predict(items + items)
    a, b = both[:len(items)], both[len(items):]
    diff = float(np.nanmax(np.abs(a - b)))
    finite = bool(np.isfinite(both).all())
    return {"revision": C3_REVISION, "package": C3_PACKAGE, "n_vintages": len(t0s), "finite": finite,
            "max_abs_diff": round(diff, 6), "pass": finite and diff <= HARNESS_MAX_DIFF}


def detectable(per_vintage: pd.DataFrame) -> dict:
    """The gain over C_all that TARGET vintages show with 80% power, per lag."""
    d = (per_vintage["T_all"] - per_vintage["C_all"]).to_numpy()
    n, out = len(d), {}
    x = d - d.mean()
    for lag in e47.LAGS:
        s = x @ x / n + 2 * sum((1 - k / (lag + 1)) * (x[k:] @ x[:-k]) / n for k in range(1, lag + 1))
        out[f"lag{lag}"] = round(float(Z * np.sqrt(s / TARGET) / per_vintage["C_all"].mean()), 4)
    return out


def score() -> dict:
    stored = pd.read_parquet(STORED)
    keep = e47.population(stored)
    if len(keep) != STORED_VINTAGES:
        raise SystemExit(f"{len(keep)} stored vintages, expected {STORED_VINTAGES}")
    t0s = e47.vintages(e47.WINDOWS["score"])
    q = predict(inputs(t0s))
    if not np.isfinite(q).all():
        raise SystemExit("non-finite forecast")
    base = stored[stored["arm"] == "C_all"].sort_values(["t0", "h"])
    mine = pd.concat([pd.DataFrame({"t0": t0, "h": np.arange(1, e47.STEPS), "p10": a[1:, 0],
                                    "p50": a[1:, 1], "p90": a[1:, 2]}) for t0, a in zip(t0s, q)])
    mine = mine.merge(base[["t0", "h", "ts", "y", "week_ago", "block"]], on=["t0", "h"], validate="1:1")
    if len(mine) != len(t0s) * (e47.STEPS - 1):
        raise SystemExit("the stored rows don't cover this window")
    mine["arm"] = "T_all"
    mine.to_parquet(DUMP / "forecasts_score.parquet")

    df = pd.concat([stored[stored["arm"].isin(["B", "C", "C_all"])], mine], ignore_index=True)
    d = e47.add_cqr(df)
    d = d[d["t0"].isin(keep)]
    d = d.assign(e=(d["p50"] - d["y"]).abs())
    per_vintage = d.groupby(["t0", "arm"])["e"].mean().unstack().sort_index()
    mae, block = d.groupby("arm")["e"].mean(), d.groupby(["arm", "block"])["e"].mean()
    ratio = lambda a, b: {"pooled": round(float(mae[a] / mae[b]), 4),  # noqa: E731
                          **{k: round(float(block[a, k] / block[b, k]), 4) for k in e47.BLOCKS}}
    return {"precommit": "docs/experiment-backlog.md EXP-051 Step 2 (exploratory)",
            "runner": "scripts/exp051_chronos3_replay.py", "window": list(e47.WINDOWS["score"]),
            "model": [C3_ID, C3_REVISION, C3_PACKAGE],
            "data_sha256": {p.name: s for p, s in e47.SHA256.items()},
            "stored_sha256": hashlib.sha256(STORED.read_bytes()).hexdigest(),
            "n_vintages": len(keep), "ratio_vs_C_all": ratio("T_all", "C_all"), "ratio_vs_B": ratio("T_all", "B"),
            "tests": {"T_all_vs_C_all": e47.dm(per_vintage, "T_all", "C_all"),
                      "T_all_vs_B": e47.dm(per_vintage, "T_all", "B")},
            "share_of_vintages_better_than_C_all": round(float((per_vintage["T_all"] < per_vintage["C_all"]).mean()), 3),
            "detectable_gain_vs_C_all_at_90": detectable(per_vintage),
            "start_live_arm": bool(mae["T_all"] / mae["C_all"] <= START_RATIO), "arms": e47.tables(d)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["feasibility", "harness", "score"])
    mode = ap.parse_args().mode
    if mode == "feasibility":
        result = feasibility()
        print(json.dumps(result, indent=2))
        return 0 if result["pass"] else 1
    summary, passed = OUT / "summary.json", OUT / "harness.json"
    if mode == "score":
        if summary.exists():
            raise SystemExit(f"{summary} exists: the window is replayed once")
        h = json.loads(passed.read_text()) if passed.exists() else {}
        if not h.get("pass") or (h["revision"], h["package"]) != (C3_REVISION, C3_PACKAGE):
            raise SystemExit("run the harness first; it has not passed on this revision and version")
    for path, want in e47.SHA256.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"sha256 mismatch: {path}")
    OUT.mkdir(parents=True, exist_ok=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    result = harness() if mode == "harness" else score()
    (passed if mode == "harness" else summary).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "arms"}, indent=1))
    for arm, t in result.get("arms", {}).items():
        print(arm, t["pooled"], {b: x["mae"] for b, x in t["by_block"].items()})
    return 0 if result.get("pass", True) else 1


if __name__ == "__main__":
    sys.exit(main())
