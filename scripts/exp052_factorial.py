#!/usr/bin/env python3
"""EXP-052: a 2^4 factorial screening of extra inputs for Chronos-2.

Pre-committed in docs/archive/experiment-backlog-run.md on 2026-12-30 (pinned in
scripts/audit_registry.py) before any model was run on these inputs. The Method is
fixed there; this file executes it. Factors: W regional weather, G gas, M market,
S system. The arm with all of them off is EXP-047's C_all.

Modes, in order
---------------
    harness  The all-off arm against EXP-047's stored C_all on its 83 vintages (mean
             absolute difference at most 0.5 EUR/MWh), and all 16 arms finite on five
             nights. Prints no error.
    score    All arms on the 186 nights, read once: refuses to start if summary.json
             exists or the harness has not passed.

Choices the Method leaves to the runner, fixed before the read
--------------------------------------------------------------
- W is a known-future input: past and future hours, like C_all's own weather.
- A night's error is the mean over its 72 hours; pooled MAE is the mean over nights,
  the same thing because every night has 72 scored hours.
- "Day means" are the means of h1-24, h25-48 and h49-72, as in the entry's point 1.
- An interaction is (mean of the arms whose two signs multiply to +) minus (the rest),
  which equals half the difference between the two conditional effects.
- Percentages of interactions are relative to the mean MAE of all 16 arms.

Host: situla, in local/venv-chronos, HF_HUB_OFFLINE=1. Forecasts go to
~/lab/augur/shadow/exp052_factorial/.

    HF_HUB_OFFLINE=1 PYTHONPATH=.:scripts local/venv-chronos/bin/python -W ignore \\
        scripts/exp052_factorial.py harness|score
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import exp047_chronos2_weather as e47  # noqa: E402
from ml.shadow import update_fm  # noqa: E402
from ml.shadow.metrics import diebold_mariano, per_observation_quantile_score  # noqa: E402

DATA = e47.LAB / "data"
WIDE, MARKET = (DATA / f"asof/asof_{x}_h96_2026-12-08.parquet" for x in ("wide", "market"))
SMARD = DATA / "smard/nl_day_ahead_2026-12-30.parquet"
SHA256 = {e47.PRICES: e47.SHA256[e47.PRICES], e47.ASOF: e47.SHA256[e47.ASOF],
          WIDE: "a2a4ed70740d9d2cb155098728054bb1ee50e7a28a8523254a9350f7db637ea6",
          MARKET: "3de6f5aac2fa804e2a67f27a0bf14df013b2b85109ffa6903b6807a5037048d4",
          SMARD: "5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be"}
OUT, DUMP = ROOT / "ml/shadow/exp052_factorial", e47.LAB / "shadow/exp052_factorial"

FACTORS = "WGMS"
ARMS = ["".join(c) for n in range(5) for c in combinations(FACTORS, n)]    # "" is C_all
PERIODS = {"summer": ("2026-06-06", "2026-08-24"), "autumn": ("2026-08-25", "2026-12-08")}
WEST, EAST = ("Arnhem_NL", "IJmuiden_NL", "Brussels_BE"), ("Hamburg_DE", "Munich_DE", "Esbjerg_DK")
MEANS = {
    "sea_wind_south": [f"wind:{x}" for x in ("Borssele_NL", "HollandseKust_NL", "IJmuidenVer_NL", "NorthSeaBE_BE")],
    "sea_wind_north": [f"wind:{x}" for x in ("Gemini_NL", "BorkumRiffgrund_DE", "HelgolandCluster_DE",
                                             "HornsRev_DK", "DoggerBank_UK")],
    "land_wind_west": [f"wind10:{x}" for x in WEST], "land_wind_east": [f"wind10:{x}" for x in EAST],
    "temp_west": [f"temp:{x}" for x in WEST], "temp_east": [f"temp:{x}" for x in EAST],
    "sun_north": [f"ghi:{x}" for x in ("Rotterdam_NL", "Eindhoven_NL", "Lelystad_NL", "Groningen_NL", "Antwerp_BE")],
    "sun_south": ["ghi:Munich_DE", "ghi:Stuttgart_DE"]}
GAS = "gas:TTF"
M_SERIES = ["price:DE_LU", "load:NL/load_forecast", "load:DE_LU/load_forecast",
            "windmw:entsoe_wind_generation/data/NL/wind_total", "windmw:entsoe_wind_generation/data/DE_LU/wind_total"]
S_SERIES = ["mix:NL/fossil_gas_actual", "mix:NL/fossil_hard_coal_actual", "mix:NL/nuclear_actual",
            "mix:DE_LU/fossil_gas_actual", "mix:DE_LU/fossil_hard_coal_actual", "mix:BE/fossil_gas_actual",
            "mix:FR/nuclear_actual", "mix:FR/nuclear_availability",
            *(f"flow:flows/NL_{x}_net" for x in ("BE", "DE", "DK", "GB")), "imbalance:imbalance_price"]
WORKERS = 12
PASS_PCT, SWAP_PCT, HARNESS_MAX_DIFF = -1.0, 1.0, 0.5


# --- inputs ------------------------------------------------------------------

def by_tau(path: Path, columns: list[str], taus: set) -> dict:
    t = pd.read_parquet(path, columns=["t0", "column", "target_ts_utc", "value"],
                        filters=[("column", "in", columns), ("t0", "in", sorted(taus))])
    return {k: g.pivot(index="target_ts_utc", columns="column", values="value") for k, g in t.groupby("t0")}


def area_means(table: pd.DataFrame) -> pd.DataFrame:
    """The 8 regional means. NaN when one of the points is missing."""
    return pd.DataFrame({k: table.reindex(columns=v).mean(axis=1, skipna=False) for k, v in MEANS.items()})


def gas_by_hour(closes: pd.Series, index: pd.DatetimeIndex) -> np.ndarray:
    """The last close dated before each hour's own Dutch date."""
    closes = closes.dropna()
    if closes.empty:
        return np.full(len(index), np.nan)
    dates = closes.index.tz_convert(e47.TZ_LOCAL).tz_localize(None).normalize()
    today = index.tz_convert(e47.TZ_LOCAL).tz_localize(None).normalize()
    k = np.searchsorted(dates.to_numpy(), today.to_numpy(), side="left") - 1
    return np.where(k >= 0, closes.to_numpy()[np.maximum(k, 0)], np.nan)


class Inputs:
    def __init__(self, t0s):
        taus = {e47.tau_of(t) for t in t0s}
        self.base = e47.Weather()
        self.wide = {k: area_means(v) for k, v in by_tau(WIDE, sum(MEANS.values(), []), taus).items()}
        self.market = by_tau(MARKET, [GAS, *M_SERIES, *S_SERIES], taus)
        self.prices = e47._normalize_parquet_index(pd.read_parquet(e47.PRICES))

    def item(self, arm: str, t0) -> dict:
        """C_all's input plus the arm's groups."""
        context = update_fm.build_context(self.prices, t0)
        item = e47.chronos2_input("C_all", context, t0, self.base)
        past, tau = context.index, e47.tau_of(t0)
        future = pd.date_range(t0, periods=e47.STEPS, freq="h")
        pc, fc = item["past_covariates"], item["future_covariates"]
        if "W" in arm:
            for name in MEANS:
                pc[name], fc[name] = (self.wide[tau][name].reindex(i).to_numpy(np.float32) for i in (past, future))
        table = self.market[tau]
        if "G" in arm:
            closes = table[GAS] if GAS in table else pd.Series(dtype=float, index=table.index[:0])
            pc["gas"] = gas_by_hour(closes, past).astype(np.float32)
        for letter, names in (("M", M_SERIES), ("S", S_SERIES)):
            if letter in arm:
                known = table.reindex(index=past, columns=names)
                pc.update({n: known[n].to_numpy(np.float32) for n in names})
        return item


def batches(t0s, arms) -> list[list]:
    """(arm, t0) pairs, one arm per batch: Chronos-2 wants the same inputs for a whole batch."""
    return [[(a, t) for t in t0s[i:i + e47.CHUNK]] for a in arms for i in range(0, len(t0s), e47.CHUNK)]


def forecast(t0s, arms, inputs: Inputs) -> pd.DataFrame:
    """Long frame (t0, arm, h, p10, p50, p90), h = 1..72."""
    chunks = batches(t0s, arms)
    frames, start = [], time.time()
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        jobs = (("C", [inputs.item(a, t) for a, t in chunk]) for chunk in chunks)
        for n, (chunk, q) in enumerate(zip(chunks, pool.map(e47._work, jobs)), 1):
            for (arm, t0), a in zip(chunk, np.sort(q, axis=2)[:, 1:, :]):
                frames.append(pd.DataFrame({"t0": t0, "arm": arm, "h": np.arange(1, e47.STEPS),
                                            "p10": a[:, 0], "p50": a[:, 1], "p90": a[:, 2]}))
            if n % 50 == 0:
                print(f"{n}/{len(chunks)} chunks, {time.time() - start:.0f}s", flush=True)
    return pd.concat(frames, ignore_index=True)


# --- scoring -----------------------------------------------------------------

def scored_prices() -> pd.Series:
    """ENTSO-E, and SMARD where our file has no ENTSO-E price."""
    return e47.load_price_history(e47.PRICES).combine_first(pd.read_parquet(SMARD)["price_eur_mwh"])


def add_truth(df: pd.DataFrame, prices: pd.Series) -> pd.DataFrame:
    df = df.assign(ts=df["t0"] + pd.to_timedelta(df["h"], unit="h"), day=(df["h"] - 1) // 24 + 1)
    df["y"] = df["ts"].map(prices)
    if df[["y", "p10", "p50", "p90"]].isna().any().any():
        raise SystemExit("a price or a forecast is missing")
    df["err"] = df["p50"] - df["y"]
    df["abs"] = df["err"].abs()
    df["level"] = df.groupby(["t0", "arm", "day"])["err"].transform("mean")
    df["shape_abs"], df["level_abs"] = (df["err"] - df["level"]).abs(), df["level"].abs()
    df["qs"] = per_observation_quantile_score(df["y"].to_numpy(), df[["p10", "p50", "p90"]].to_numpy(), np.array(e47.Q))
    return df


def signs(term: str, arms) -> np.ndarray:
    """+1 / -1 per arm: the product of the term's factor levels."""
    return np.array([np.prod([1 if f in a else -1 for f in term]) for a in arms])


def effect(per_night: pd.DataFrame, term: str) -> dict:
    """The term's effect on a night x arm table, in EUR/MWh and per cent, with its spread over nights."""
    s = signs(term, per_night.columns)
    on, off = per_night.loc[:, s > 0].mean(axis=1), per_night.loc[:, s < 0].mean(axis=1)
    diff = float((on - off).mean())
    base = float(off.mean()) if len(term) == 1 else float(per_night.to_numpy().mean())
    out = {"eur": round(diff, 3), "pct": round(100 * diff / base, 3)}
    for lag in e47.LAGS:
        stat = diebold_mariano(on.to_numpy(), off.to_numpy(), hac_lags=lag).statistic
        half = 1.96 * abs(diff / stat) if stat else float("nan")
        out[f"ci95_pct_lag{lag}"] = [round(100 * (diff - half) / base, 2), round(100 * (diff + half) / base, 2)]
    return out


def candidate(mae: pd.Series, by_period: dict[str, dict]) -> dict:
    """The entry's selection rule. mae: arm -> MAE over all nights; by_period: factor -> period -> per cent."""
    passing = "".join(f for f in FACTORS if all(p <= PASS_PCT for p in by_period[f].values()))
    out = {"passing": passing, "candidate": passing or None}
    smaller = [a for a in ARMS if set(a) < set(passing)]
    if smaller:
        best = min(smaller, key=lambda a: mae[a])
        if mae[best] < mae[passing] * (1 - SWAP_PCT / 100):
            out["candidate"], out["swapped_from"] = best or None, passing
    return out


def summarise(g: pd.DataFrame) -> dict:
    return {k: round(float(v), 3) for k, v in {
        "mae": g["abs"].mean(), "bias": g["err"].mean(), "level_mae": g["level_abs"].mean(),
        "shape_mae": g["shape_abs"].mean(), "quantile_score": g["qs"].mean(),
        "cov_lower": (g["y"] >= g["p10"]).mean(), "cov_upper": (g["y"] <= g["p90"]).mean()}.items()}


def name(arm: str) -> str:
    return arm or "C_all"


def evaluate(df: pd.DataFrame) -> dict:
    night = {c: df.groupby(["t0", "arm"])[c].mean().unstack()[ARMS] for c in ("abs", "level_abs", "shape_abs", "qs")}
    last_summer = e47.vintages(PERIODS["summer"])[-1]
    part = {"summer": night["abs"][night["abs"].index <= last_summer], "autumn": night["abs"][night["abs"].index > last_summer]}
    main = {f: {p: effect(x, f) for p, x in {**part, "all": night["abs"]}.items()} for f in FACTORS}
    pairs = ["".join(c) for c in combinations(FACTORS, 2)]
    higher = {t: effect(night["abs"], t) for n in (3, 4) for t in ("".join(c) for c in combinations(FACTORS, n))}
    mae = night["abs"].mean()
    chosen = candidate(mae, {f: {p: main[f][p]["pct"] for p in PERIODS} for f in FACTORS})
    g_level = effect(night["level_abs"], "G")
    df = df.assign(period=np.where(df["t0"] <= last_summer, "summer", "autumn"))
    by_level = {"above_300": df[df["y"] > 300], "below_50": df[df["y"] < 50]}
    side = {}
    for label, g in {**by_level, **{f"day{d}": df[df["day"] == d] for d in (1, 2, 3)}}.items():
        m = g.groupby("arm")["abs"].mean()[ARMS]
        side[label] = {f: round(100 * float(m[signs(f, ARMS) > 0].mean() / m[signs(f, ARMS) < 0].mean() - 1), 2) for f in FACTORS}
    return {
        "n_nights": {**{p: len(x) for p, x in part.items()}, "all": len(night["abs"])},
        **chosen,
        "mae_all_nights": {name(a): round(float(v), 3) for a, v in mae.sort_values().items()},
        "main_effects": main,
        "interactions": {t: effect(night["abs"], t) for t in pairs},
        "largest_higher_order": max(({"term": t, **v} for t, v in higher.items()), key=lambda x: abs(x["eur"])),
        "alternatives": {
            "1_c_all_has_enough": chosen["passing"] == "",
            "2_more_inputs_more_noise": bool(mae["WGMS"] > mae[""]),
            "3_level_not_in_fuel": bool(g_level["eur"] >= 0),
            "4_depends_on_season": [f for f in FACTORS if min(main[f][p]["pct"] for p in PERIODS) <= PASS_PCT
                                    and max(main[f][p]["pct"] for p in PERIODS) > 0]},
        "effects_on": {"level_mae": {f: effect(night["level_abs"], f) for f in FACTORS},
                       "shape_mae": {f: effect(night["shape_abs"], f) for f in FACTORS},
                       "quantile_score": {f: effect(night["qs"], f) for f in FACTORS}, "mae_pct": side},
        "arms": {name(a): {"all": summarise(g), **{p: summarise(x) for p, x in g.groupby("period")},
                           **{f"day{d}": summarise(x) for d, x in g.groupby("day")},
                           **{k: summarise(x[x["arm"] == a]) for k, x in by_level.items()}}
                 for a, g in df.groupby("arm")}}


def harness() -> dict:
    stored = pd.read_parquet(e47.DUMP / "forecasts_score.parquet")
    keep = e47.population(stored)
    five = keep[::len(keep) // 5][:5]
    inputs = Inputs(keep)
    base, rest = forecast(keep, [""], inputs), forecast(five, ARMS[1:], inputs)
    old = stored[stored["arm"] == "C_all"].set_index(["t0", "h"])["p50"]
    diff = (base.set_index(["t0", "h"])["p50"] - old).dropna().abs()
    out = {"revision": e47.C2_REVISION, "n_hours": len(diff), "mean_abs_diff": round(float(diff.mean()), 6),
           "max_abs_diff": round(float(diff.max()), 6), "finite": bool(np.isfinite(rest[["p10", "p50", "p90"]]).all().all()),
           "arms_checked": rest["arm"].nunique() + 1}
    p50 = rest.pivot(index=["t0", "h"], columns="arm", values="p50")
    out["every_arm_differs"] = bool(all((p50[a] - p50[b]).abs().max() > 0 for a, b in combinations(p50.columns, 2)))
    out["pass"] = bool(out["n_hours"] == len(keep) * 72 and out["mean_abs_diff"] <= HARNESS_MAX_DIFF
                       and out["finite"] and out["every_arm_differs"])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["harness", "score"])
    mode = ap.parse_args().mode
    summary, passed = OUT / "summary.json", OUT / "harness.json"
    if mode == "score":
        if summary.exists():
            raise SystemExit(f"{summary} exists: the nights are read once")
        h = json.loads(passed.read_text()) if passed.exists() else {}
        if not h.get("pass") or h["revision"] != e47.C2_REVISION:
            raise SystemExit("run the harness first; it has not passed on this revision")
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
    t0s = e47.vintages((PERIODS["summer"][0], PERIODS["autumn"][1]))
    df = forecast(t0s, ARMS, Inputs(t0s))
    df.to_parquet(DUMP / "forecasts_score.parquet", index=False)
    result = {"precommit": "docs/experiment-backlog.md EXP-052", "runner": "scripts/exp052_factorial.py",
              "model": [e47.C2_ID, e47.C2_REVISION], "data_sha256": {p.name: s for p, s in SHA256.items()},
              **evaluate(add_truth(df, scored_prices()))}
    summary.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("arms", "data_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
