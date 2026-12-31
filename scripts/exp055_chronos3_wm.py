#!/usr/bin/env python3
"""EXP-055: Chronos-3-small against Chronos-2, both with regional weather and market data.

Pre-committed in docs/experiment-backlog.md on 2026-12-31 (pinned in
scripts/audit_registry.py), before Chronos-3 was run on these inputs. The Method is
fixed there; this file executes it. WM and C_all are the stored forecasts of EXP-052
and EXP-053; T_WM and T_all are made here.

Modes, in order
---------------
    harness  T_all on every fifth autumn night against EXP-051's stored forecasts, and
             T_WM twice on five nights, both within 0.01 EUR/MWh. Prints no price error.
    score    T_WM on 314 nights and T_all on the 208 new ones, read once: refuses to
             start if summary.json exists or the harness has not passed.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- The 0.01 limits are on the largest absolute difference, over all three quantiles.
- T_all on the autumn nights is EXP-051's stored forecast.
- The 17 nights with a wrong weather location are those of exp053_old_weather.py.

Host: situla, in local/venv-chronos3. Forecasts go to ~/lab/augur/shadow/exp055_chronos3_wm/.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos3/bin/python -W ignore \\
        scripts/exp055_chronos3_wm.py harness|score [--workers N]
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

import exp051_chronos3_replay as e51  # noqa: E402
import exp052_factorial as e52  # noqa: E402
from exp053_old_weather import AFFECTED  # noqa: E402
from ml.shadow.lear_arms import origin_of  # noqa: E402

e47 = e52.e47
OUT, DUMP = ROOT / "ml/shadow/exp055_chronos3_wm", e47.LAB / "shadow/exp055_chronos3_wm"
NEW, AUTUMN = ("2026-01-29", "2026-08-24"), ("2026-08-25", "2026-12-08")
SPRING_DUMP = e52.DUMP.with_name("exp053_confirm") / "forecasts.parquet"
GROUPS = {"T_WM": "WM", "T_all": ""}          # Chronos-3 arm -> EXP-052's arm with the same inputs
STORED = {"WM": "WM", "": "C_all"}
BANDS = ["p10", "p50", "p90"]
G_RATIO, MAX_DIFF, HARNESS_STRIDE = 1.02, 0.01, 5


def forecast(jobs: list, inputs: e52.Inputs) -> pd.DataFrame:
    """Long frame (t0, arm, h, p10, p50, p90), h = 1..72, for (arm, t0) jobs in their order."""
    q = e51.predict([inputs.item(GROUPS[arm], t0) for arm, t0 in jobs])
    return pd.concat([pd.DataFrame({"t0": t0, "arm": arm, "h": np.arange(1, e47.STEPS),
                                    **{b: a[1:, i] for i, b in enumerate(BANDS)}})
                      for (arm, t0), a in zip(jobs, q)], ignore_index=True)


def stored_c3() -> pd.DataFrame:
    return pd.read_parquet(e51.DUMP / "forecasts_score.parquet")[["t0", "arm", "h", *BANDS]]


def stored_c2() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(p, filters=[("arm", "in", list(STORED))])
                   for p in (e52.DUMP / "forecasts_score.parquet", SPRING_DUMP)], ignore_index=True)
    return d.assign(arm=d["arm"].map(STORED))[["t0", "arm", "h", *BANDS]]


def max_diff(a: pd.DataFrame, b: pd.DataFrame) -> float:
    """Largest absolute difference over a's rows; infinite if b lacks one of them."""
    key = ["t0", "arm", "h"]
    left = a.set_index(key)[BANDS]
    d = (left - b.set_index(key)[BANDS].reindex(left.index)).abs().to_numpy()
    return float(d.max()) if np.isfinite(d).all() else float("inf")


def harness() -> dict:
    autumn, every = e47.vintages(AUTUMN)[::HARNESS_STRIDE], e47.vintages((NEW[0], AUTUMN[1]))
    five = every[::len(every) // 5][:5]
    n = len(autumn)
    jobs = [("T_all", t) for t in autumn] + 2 * [("T_WM", t) for t in five]
    df = forecast(jobs, e52.Inputs(autumn + five))
    rows = e47.STEPS - 1
    base, one, two = df[:n * rows], df[n * rows:(n + 5) * rows], df[(n + 5) * rows:]
    out = {"revision": e51.C3_REVISION, "package": e51.C3_PACKAGE, "n_T_all": n, "n_T_WM": len(five),
           "T_all_vs_stored_max_diff": round(max_diff(base, stored_c3()), 6),
           "T_WM_two_runs_max_diff": round(max_diff(one, two), 6),
           "finite": bool(np.isfinite(df[BANDS]).all().all())}
    out["pass"] = out["finite"] and max(out["T_all_vs_stored_max_diff"], out["T_WM_two_runs_max_diff"]) <= MAX_DIFF
    return out


def compare(night: pd.DataFrame, a: str, b: str) -> dict:
    """a against b on a night x arm table: ratio, 95% interval of the gain in per cent of b, test."""
    base, test = float(night[b].mean()), e47.dm(night, a, b)
    out = {"ratio": round(float(night[a].mean()) / base, 4), **test}
    for lag in e47.LAGS:
        r = e52.diebold_mariano(night[a].to_numpy(), night[b].to_numpy(), hac_lags=lag)
        half = 1.96 * abs(r.mean_diff / r.statistic) if r.statistic else float("nan")
        out[f"ci95_pct_lag{lag}"] = [round(100 * (r.mean_diff + s * half) / base, 2) for s in (-1, 1)]
    return out


def evaluate(df: pd.DataFrame) -> dict:
    """df: add_truth's frame, all four arms on all nights."""
    new_nights = set(e47.vintages(NEW))
    df = df.assign(period=np.where(df["t0"].isin(new_nights), "new", "autumn"),
                   month=df["t0"].dt.tz_convert(e47.TZ_LOCAL).dt.strftime("%Y-%m"))
    night = df.groupby(["period", "t0", "arm"])["abs"].mean().unstack()
    if night.isna().any().any():
        raise SystemExit("an arm is missing on some nights")
    new, autumn = night.loc["new"], night.loc["autumn"]
    day = df[df["period"] == "new"].groupby(["arm", "day"])["abs"].mean().unstack()
    by_day = {d: float(day.loc["T_WM", d] / day.loc["WM", d]) for d in (1, 2, 3)}
    mae = new.mean()
    main = compare(new, "T_WM", "WM")
    autumn_ratio = float(autumn["T_WM"].mean() / autumn["WM"].mean())
    lower = bool(mae["T_WM"] < mae["WM"])
    g1, g2, g3 = bool(lower and main["pass"]), max(by_day.values()) <= G_RATIO, autumn_ratio <= G_RATIO
    wrong = np.array([str(origin_of(t).date()) in AFFECTED for t in new.index])
    slices = lambda g: {"all": e52.summarise(g), **{f"day{d}": e52.summarise(x) for d, x in g.groupby("day")},  # noqa: E731
                        **{m: e52.summarise(x) for m, x in g.groupby("month")},
                        **({"above_300": e52.summarise(g[g["y"] > 300])} if (g["y"] > 300).any() else {})}
    return {
        "n_nights": {"new": len(new), "autumn": len(autumn)},
        "G1": g1, "G2": g2, "G3": g3, "G1_inconclusive": bool(lower and not main["pass"]),
        "start_live_arm": bool(lower and g2 and g3),
        "new_ratio_by_day": {f"day{d}": round(r, 4) for d, r in by_day.items()},
        "new": {"T_WM_vs_WM": main, "T_WM_vs_T_all": compare(new, "T_WM", "T_all"),
                "WM_vs_C_all": compare(new, "WM", "C_all"), "T_all_vs_C_all": compare(new, "T_all", "C_all")},
        "autumn": {"T_WM_vs_WM": compare(autumn, "T_WM", "WM"), "T_WM_vs_T_all": compare(autumn, "T_WM", "T_all"),
                   "WM_vs_C_all": compare(autumn, "WM", "C_all"), "T_all_vs_C_all": compare(autumn, "T_all", "C_all")},
        "new_without_wrong_location": {"n_left_out": int(wrong.sum()), "T_WM_vs_WM": compare(new[~wrong], "T_WM", "WM")},
        "alternatives": {
            "1_newer_model_adds_nothing": not lower,
            "2_uses_added_inputs_less_well": bool(mae["T_WM"] / mae["T_all"] > mae["WM"] / mae["C_all"]),
            "3_first_day_only": bool(by_day[1] < 1 and max(by_day[2], by_day[3]) >= 1)},
        "arms": {p: {a: slices(x) for a, x in g.groupby("arm")} for p, g in df.groupby("period")}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["harness", "score"])
    ap.add_argument("--workers", type=int, default=e51.WORKERS)
    a = ap.parse_args()
    e51.WORKERS = a.workers
    summary, passed = OUT / "summary.json", OUT / "harness.json"
    if a.mode == "score":
        if summary.exists():
            raise SystemExit(f"{summary} exists: the nights are read once")
        h = json.loads(passed.read_text()) if passed.exists() else {}
        if not h.get("pass") or (h["revision"], h["package"]) != (e51.C3_REVISION, e51.C3_PACKAGE):
            raise SystemExit("run the harness first; it has not passed on this revision and version")
    for path, want in e52.SHA256.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"sha256 mismatch: {path}")
    OUT.mkdir(parents=True, exist_ok=True)
    DUMP.mkdir(parents=True, exist_ok=True)
    if a.mode == "harness":
        result = harness()
        passed.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        return 0 if result["pass"] else 1
    new, autumn = e47.vintages(NEW), e47.vintages(AUTUMN)
    jobs = [("T_WM", t) for t in new + autumn] + [("T_all", t) for t in new]
    mine = pd.concat([forecast(jobs, e52.Inputs(new + autumn)), stored_c3()], ignore_index=True)
    mine.to_parquet(DUMP / "forecasts.parquet", index=False)
    df = pd.concat([mine, stored_c2()], ignore_index=True)
    stored = {p.name if p != SPRING_DUMP else "exp053_forecasts.parquet": hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (e52.DUMP / "forecasts_score.parquet", SPRING_DUMP)}
    result = {"precommit": "docs/experiment-backlog.md EXP-055", "runner": "scripts/exp055_chronos3_wm.py",
              "model": [e51.C3_ID, e51.C3_REVISION, e51.C3_PACKAGE],
              "data_sha256": {p.name: s for p, s in e52.SHA256.items()}, "stored_sha256": stored,
              **evaluate(e52.add_truth(df, e52.scored_prices()))}
    summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("arms", "data_sha256", "stored_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
