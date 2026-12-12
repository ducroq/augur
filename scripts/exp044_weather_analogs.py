#!/usr/bin/env python3
"""EXP-044: choosing the five neighbour days by forecast weather vs the shipped rule.

Pre-committed in docs/experiment-backlog.md on 2026-11-16 (pinned 4b604d8),
before any analog number existed. Step 0 passed on 2026-12-12
(scripts/exp044_step0.py: every block testable). Written 2026-12-12 for
research programme R1, before any arm below was computed. The Method is fixed
there; this file executes it.

Arms (as pre-committed)
-----------------------
R              update_profile.predict_hour as shipped (holidays per t0 as
               update_profile builds them, weekend-pool fallback).
A_known        PRIMARY. Per target hour, the candidates are the rule's walk
               (three-type day match, price present, at most 56 days back from
               naive_source_timestamp) WITHOUT stopping at five; a holiday the
               rule fills by its fallback walks the same pool. Candidate j is
               Delta_j whole days before the target hour; its block is the
               target block's 24 slots shifted back by Delta_j, and it is
               eligible iff all 48 values (wind_speed_80m, solar_ghi) are
               present. Prediction: mean price of the 5 eligible candidates
               nearest the target block's vector (Euclidean on z-scored
               values, ties to the more recent); fewer than 5: undefined.
               Vectors as known at t0: ml/data/asof.py table, stamp mode.
A_overwritten  Same, vectors from the final snapshot (the newest parquet).
P_all          Mean price over all A_known-eligible candidates (at least 5).
A_price        A_known's selection with distance = Euclidean between the 24
               prices t0-23h..t0 and that window shifted back by Delta_j.

z-scoring: each variable with the mean and sd of its hourly values over the 56
days ending at t0, from the same source the arm's vectors use.

Interpretation calls the Method leaves open, fixed here before the read
-----------------------------------------------------------------------
1. A_price's eligible set is A_known's eligible set, minus candidates whose
   shifted 24-price window is incomplete (a distance needs all 24).
2. "Final snapshot" is the newest dated parquet in ~/lab/augur/data/, the
   harness the Method contrasts with (its weather columns as consolidate left
   them, forward-fill included).
3. The weather-change distance of a block is the mean over its 24 hours of
   the distance between the target vector and the mean of the shifted vectors
   of R's five sources for that hour (known at t0); blocks where any needed
   vector is incomplete are left out of that split.
4. The target block's own vector must be complete, or every analog arm is
   undefined for that block (Step 0 made this rare).
5. Prices and y: evaluate_shadow.load_price_history (ENTSO-E hours only), as
   in EXP-043 and the shipped rule.

Gates (Stage: one read over the Step 0 vintages, t0 2026-02-01..2026-12-08)
---------------------------------------------------------------------------
Population: testable blocks, blocks where R and all four arms are defined in
all 24 slots. Minimum data first: a block with fewer than 28 scored vintages
leaves the pool; if neither h25_48 nor h49_72 survives, verdict "insufficient".
G1 A_known k6 <= R in each surviving block. G2 DM (A_known vs R, blocks pooled
by t0 then block, hac_lags=5) mean diff < 0 and p < 0.10. G3 A_known pooled k6
below both P_all and A_price. G4 MAE of A_known <= 1.02 x R on common rows.

Usage
-----
    .venv/bin/python scripts/exp044_weather_analogs.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from ml.shadow.evaluate_shadow import (  # noqa: E402
    PROFILE_DAYS, PROFILE_MAX_LOOKBACK_DAYS, TZ_LOCAL, _day_type,
    load_holiday_dates, load_price_history, naive_profile_prediction, naive_source_timestamp,
)
from ml.shadow.metrics import diebold_mariano  # noqa: E402
from ml.shadow.update_profile import BAND_DAYS, nl_holidays, predict_hour, weekend_pool  # noqa: E402
from exp037_rank_metric import BLOCKS, MATERIALITY_EUR_MWH, SLOTS, score_block  # noqa: E402
from exp043_calendar_shape_level import rounded, rule_sources  # noqa: E402

LAB = Path("/home/jeroen/lab/augur")
ASOF = LAB / "data" / "asof" / "asof_stamp_2026-12-12.parquet"
OUT = REPO / "ml" / "shadow" / "exp044_weather_analogs"
FIRST_T0 = pd.Timestamp("2026-02-01 23:00", tz="UTC")
LAST_T0 = pd.Timestamp("2026-12-08 23:00", tz="UTC")   # Step 0's window
VARS = ("wind_speed_80m", "solar_ghi")
ARMS = ["R", "A_known", "A_overwritten", "P_all", "A_price"]
K = PROFILE_DAYS
MIN_VINTAGES = 28
HAC = 5


def walk_all(ts, t0, prices, holidays) -> list[pd.Timestamp]:
    """The rule's walk without stopping: every matching day with a price."""
    src = naive_source_timestamp(ts, t0)
    want = _day_type(ts, holidays)
    out = []
    for j in range(PROFILE_MAX_LOOKBACK_DAYS):
        cand = src - pd.Timedelta(days=j)
        if _day_type(cand, holidays) != want:
            continue
        v = prices.get(cand)
        if v is None or pd.isna(v):
            continue
        out.append(cand)
    return out


def candidates(ts, t0, prices, holidays, pool) -> list[pd.Timestamp]:
    """The rule's candidate days for ts, with its holiday fallback pool."""
    if naive_profile_prediction(ts, t0, prices, holidays) is not None:
        return walk_all(ts, t0, prices, holidays)
    if ts.tz_convert(TZ_LOCAL).date() in holidays:
        return walk_all(ts, t0, prices, pool)
    return walk_all(ts, t0, prices, holidays)   # fewer than 5: arms undefined


class Vectors:
    """Block vectors for one t0 from one source, z-scored per variable."""

    def __init__(self, series: dict[str, pd.Series], t0: pd.Timestamp):
        self.s = series
        lo, hi = t0 - pd.Timedelta(days=56), t0
        self.mu, self.sd = {}, {}
        for v in VARS:
            hist = series[v][(series[v].index > lo) & (series[v].index <= hi)].dropna()
            self.mu[v], self.sd[v] = float(hist.mean()), float(hist.std())
        self.cache: dict = {}

    def get(self, slots: tuple, shift_days: int) -> np.ndarray | None:
        key = (slots[0], shift_days)
        if key in self.cache:
            return self.cache[key]
        idx = pd.DatetimeIndex(slots) - pd.Timedelta(days=shift_days)
        parts = []
        for v in VARS:
            x = self.s[v].reindex(idx).to_numpy(dtype=float)
            if np.isnan(x).any() or not self.sd[v] > 0:
                self.cache[key] = None
                return None
            parts.append((x - self.mu[v]) / self.sd[v])
        out = np.concatenate(parts)
        self.cache[key] = out
        return out


def nearest(dists: list[tuple[float, int, pd.Timestamp]], k: int) -> list[pd.Timestamp] | None:
    if len(dists) < k:
        return None
    return [c for _, _, c in sorted(dists, key=lambda x: (x[0], x[1]))[:k]]


def build_rows(parquet: Path, asof_path: Path, t0s) -> tuple[pd.DataFrame, pd.DataFrame]:
    prices = load_price_history(parquet).to_dict()
    parquet_hol = load_holiday_dates(parquet) or set()
    snap = pd.read_parquet(parquet)
    snap.index = pd.DatetimeIndex(snap.index).tz_convert("UTC") if snap.index.tz else pd.DatetimeIndex(snap.index).tz_localize("UTC")
    over_series = {v: snap[v].astype(float) for v in VARS}
    asof = pd.read_parquet(asof_path, columns=["t0", "column", "target_ts_utc", "value"])
    asof = asof[asof["column"].isin(VARS)]
    by_t0 = {t: g for t, g in asof.groupby("t0", observed=True)}

    rows, wc = [], []
    for t0 in t0s:
        holidays = nl_holidays(range(t0.year - 1, t0.year + 2)) | parquet_hol
        t0_day = t0.tz_convert(TZ_LOCAL).date()
        pool = weekend_pool(holidays, t0_day - timedelta(days=BAND_DAYS + PROFILE_MAX_LOOKBACK_DAYS + 7),
                            t0_day + timedelta(days=4))
        g = by_t0.get(t0)
        known_series = {v: (g[g["column"] == v].set_index("target_ts_utc")["value"].astype(float).sort_index()
                            if g is not None else pd.Series(dtype=float)) for v in VARS}
        known = Vectors(known_series, t0)
        over = Vectors(over_series, t0)
        pwin = np.array([prices.get(t0 - pd.Timedelta(hours=i), np.nan) for i in range(23, -1, -1)])

        for lab, lo, hi in BLOCKS:
            slots = tuple(t0 + pd.Timedelta(hours=h) for h in range(lo, hi + 1))
            tk, to = known.get(slots, 0), over.get(slots, 0)
            wc_d = []
            for h, ts in zip(range(lo, hi + 1), slots):
                r_val, _ = predict_hour(ts, t0, prices, holidays, pool)
                row = {"t0": t0, "timestamp_utc": ts, "horizon_h": h, "block": lab,
                       "realized": prices.get(ts, np.nan),
                       "R": np.nan if r_val is None else r_val,
                       "A_known": np.nan, "A_overwritten": np.nan, "P_all": np.nan, "A_price": np.nan,
                       "n_eligible_known": 0}
                cands = candidates(ts, t0, prices, holidays, pool)
                deltas = [(c, int(round((ts - c) / pd.Timedelta(days=1)))) for c in cands]
                dk, do, dp, elig = [], [], [], []
                for c, d in deltas:
                    vk = known.get(slots, d)
                    if vk is not None and tk is not None:
                        dist = float(np.linalg.norm(tk - vk))
                        dk.append((dist, d, c))
                        elig.append(c)
                        pw = np.array([prices.get(t0 - pd.Timedelta(hours=i) - pd.Timedelta(days=d), np.nan)
                                       for i in range(23, -1, -1)])
                        if not (np.isnan(pw).any() or np.isnan(pwin).any()):
                            dp.append((float(np.linalg.norm(pwin - pw)), d, c))
                    vo = over.get(slots, d)
                    if vo is not None and to is not None:
                        do.append((float(np.linalg.norm(to - vo)), d, c))
                row["n_eligible_known"] = len(elig)
                for arm, ds in (("A_known", dk), ("A_overwritten", do), ("A_price", dp)):
                    sel = nearest(ds, K)
                    if sel is not None:
                        row[arm] = float(np.mean([prices[c] for c in sel]))
                if len(elig) >= K:
                    row["P_all"] = float(np.mean([prices[c] for c in elig]))
                rows.append(row)
                # Weather-change distance (reported only): target vs mean of R's five.
                rs = rule_sources(ts, t0, prices, holidays, pool, K)
                if rs is not None and tk is not None:
                    vs = [known.get(slots, int(round((ts - c) / pd.Timedelta(days=1)))) for c in rs]
                    if all(v is not None for v in vs):
                        wc_d.append(float(np.linalg.norm(tk - np.mean(vs, axis=0))))
            if len(wc_d) == SLOTS:
                wc.append({"t0": t0, "block": lab, "wc_dist": float(np.mean(wc_d))})
    return pd.DataFrame(rows), pd.DataFrame(wc)


SCORE_COLS = ["regret_k3", "hit_k3", "regret_k6", "hit_k6", "spearman", "t0", "block", "arm", "mae"]


def score(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (t0, blk), g in df.sort_values(["t0", "block", "timestamp_utc"]).groupby(["t0", "block"], sort=False):
        if len(g) != SLOTS or g[ARMS + ["realized"]].isna().any().any():
            continue
        y = g["realized"].to_numpy()
        for a in ARMS:
            s = score_block(g[a].to_numpy(), y)
            s.update(t0=t0, block=blk, arm=a, mae=float(np.abs(g[a].to_numpy() - y).mean()))
            out.append(s)
    return pd.DataFrame(out, columns=SCORE_COLS)


def step0_testable(parquet: Path) -> list[str]:
    """Step 0's testable blocks, after checking it read these exact inputs and window."""
    s0 = json.loads((REPO / "ml" / "shadow" / "exp044_step0" / "summary.json").read_text())
    if s0["snapshot"]["sha256"] != hashlib.sha256(parquet.read_bytes()).hexdigest():
        raise SystemExit("parquet differs from the one Step 0 read")
    if s0["inputs"]["stamp"][ASOF.name] != hashlib.sha256(ASOF.read_bytes()).hexdigest():
        raise SystemExit("as-of table differs from the one Step 0 read")
    if s0["window"] != [str(FIRST_T0), str(LAST_T0)]:
        raise SystemExit(f"window differs from Step 0's {s0['window']}")
    return [b for b, ok in s0["gated"]["testable"].items() if ok]


def arm_table(sc: pd.DataFrame, blocks: list[str]) -> dict:
    out = {}
    s0 = sc[sc["block"].isin(blocks)]
    for a in ARMS:
        s = s0[s0["arm"] == a]
        r = {"pooled_k6": float(s["regret_k6"].mean()), "pooled_k3": float(s["regret_k3"].mean()),
             "pooled_spearman": float(s["spearman"].mean()), "mae": float(s["mae"].mean())}
        for b in blocks:
            x = s[s["block"] == b]
            r[b] = {"k6": float(x["regret_k6"].mean()), "k3": float(x["regret_k3"].mean()),
                    "spearman": float(x["spearman"].mean()), "mae": float(x["mae"].mean()), "n": int(len(x))}
        out[a] = r
    return out


def dm(sc: pd.DataFrame, a: str, b: str, blocks: list[str]) -> dict:
    order = {lab: i for i, (lab, _, _) in enumerate(BLOCKS)}
    s = sc[sc["block"].isin(blocks)].assign(o=lambda x: x["block"].map(order))
    pa = s[s["arm"] == a].sort_values(["t0", "o"])
    pb = s[s["arm"] == b].sort_values(["t0", "o"])
    assert (pa["t0"].to_numpy() == pb["t0"].to_numpy()).all()
    assert (pa["block"].to_numpy() == pb["block"].to_numpy()).all()
    r = diebold_mariano(pa["regret_k6"].to_numpy(), pb["regret_k6"].to_numpy(), hac_lags=HAC)
    return {"mean_diff": float(r.mean_diff), "p_one_sided": float(r.p_value_one_sided), "n": int(r.n)}


def main() -> None:
    ap = argparse.ArgumentParser(description="EXP-044 scoring")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--smoke", type=int, default=0, help="first N vintages only; writes nothing gated")
    args = ap.parse_args()
    parquet = sorted((LAB / "data").glob("training_history_20??-??-??.parquet"))[-1]
    testable = step0_testable(parquet)
    if not any(b in testable for b in ("h25_48", "h49_72")):
        raise SystemExit("Step 0 found neither h25_48 nor h49_72 testable: EXP-044 stops")
    t0s = list(pd.date_range(FIRST_T0, LAST_T0, freq="D"))
    if args.smoke:
        t0s = t0s[:args.smoke]
    df, wc = build_rows(parquet, ASOF, t0s)
    undefined = {a: int(df[a].isna().sum()) for a in ARMS}
    if args.smoke:
        print("smoke rows", len(df), "undefined", undefined,
              "eligible median", float(df["n_eligible_known"].median()))
        return

    sc = score(df)
    sc = sc[sc["block"].isin(testable)]
    nv = {b: int(sc[(sc["arm"] == "R") & (sc["block"] == b)]["t0"].nunique()) for b in testable}
    surviving = [b for b in testable if nv[b] >= MIN_VINTAGES]
    summary = {"precommit": "docs/experiment-backlog.md EXP-044 (2026-11-16), pinned 4b604d8",
               "runner": "scripts/exp044_weather_analogs.py",
               "data": {"parquet": parquet.name, "parquet_sha256": hashlib.sha256(parquet.read_bytes()).hexdigest(),
                        "asof": ASOF.name, "asof_sha256": hashlib.sha256(ASOF.read_bytes()).hexdigest()},
               "window": [str(FIRST_T0), str(LAST_T0)], "undefined_rows": undefined,
               "testable_blocks_step0": testable, "scored_vintages_per_block": nv,
               "insufficient_blocks": [b for b in testable if nv[b] < MIN_VINTAGES],
               "surviving_blocks": surviving}
    if not any(b in surviving for b in ("h25_48", "h49_72")):
        summary["verdict"] = "insufficient data"
        (args.out).mkdir(parents=True, exist_ok=True)
        (args.out / "summary.json").write_text(json.dumps(rounded(summary), indent=2) + "\n")
        print(summary["verdict"], nv)
        return

    t = arm_table(sc, surviving)
    g1 = {b: t["A_known"][b]["k6"] <= t["R"][b]["k6"] for b in surviving}
    g2 = dm(sc, "A_known", "R", surviving)
    g3 = {"vs_P_all": t["A_known"]["pooled_k6"] < t["P_all"]["pooled_k6"],
          "vs_A_price": t["A_known"]["pooled_k6"] < t["A_price"]["pooled_k6"]}
    g4_ok = t["A_known"]["mae"] <= 1.02 * t["R"]["mae"]
    g4 = t["A_known"]["mae"] / t["R"]["mae"] if t["R"]["mae"] > 0 else None
    gates = {"G1_per_block": g1, "G1": all(g1.values()),
             "G2_dm": g2, "G2": g2["mean_diff"] < 0 and g2["p_one_sided"] < 0.10,
             "G3_detail": g3, "G3": all(g3.values()),
             "G4_mae_ratio": g4, "G4": g4_ok}
    gates["all_pass"] = gates["G1"] and gates["G2"] and gates["G3"] and gates["G4"]

    adv_o = t["R"]["pooled_k6"] - t["A_overwritten"]["pooled_k6"]
    adv_k = t["R"]["pooled_k6"] - t["A_known"]["pooled_k6"]
    reported = {"arms": t, "dm_overwritten_vs_R": dm(sc, "A_overwritten", "R", surviving),
                "share_of_overwritten_advantage_kept": (adv_k / adv_o) if adv_o > 0 else None,
                "pooled_advantage_A_known": adv_k, "materiality_eur_mwh": MATERIALITY_EUR_MWH}
    if len(wc):
        scored = sc[sc["arm"] == "R"][["t0", "block"]].merge(wc, on=["t0", "block"])
        scored = scored[scored["block"].isin(surviving)]
        n_common = int(len(sc[(sc["arm"] == "R") & sc["block"].isin(surviving)]))
        ranked = scored.sort_values(["wc_dist", "t0", "block"], ascending=[False, True, True])
        n_top = len(ranked) // 3
        top, rest = ranked.iloc[:n_top][["t0", "block"]], ranked.iloc[n_top:][["t0", "block"]]
        split = {"n_scored_blocks_without_distance": n_common - int(len(scored))}
        for name, keys in (("weather_change_top_third", top), ("rest", rest)):
            s = sc.merge(keys, on=["t0", "block"])
            m = {a: float(s[s["arm"] == a]["regret_k6"].mean()) for a in ARMS}
            ao, ak = m["R"] - m["A_overwritten"], m["R"] - m["A_known"]
            split[name] = {"n_blocks": int(len(keys)), "k6": m, "advantage_known": ak,
                           "advantage_overwritten": ao, "share_kept": ak / ao if ao > 0 else None}
        reported["weather_change_split"] = split
    summary.update(gates=gates, reported_not_gated=reported)
    if gates["all_pass"]:
        summary["outcome"] = "G1-G4 pass: A_known is a candidate for a live shadow arm (own entry, engineer's call)."
    elif gates["G1"] and gates["G2"]:
        summary["outcome"] = "G1 and G2 pass, G3 or G4 fails: record Alternative 3/4/5; no shadow on the weather claim."
    else:
        summary["outcome"] = "G1 or G2 fails: parked or rejected by the signal that fired."
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(rounded(summary), indent=2) + "\n")
    print("blocks", surviving, "vintages", nv)
    print("k6:", json.dumps({a: round(t[a]["pooled_k6"], 3) for a in ARMS}))
    print("gates:", json.dumps(rounded(gates, 4)))
    print(summary["outcome"])


if __name__ == "__main__":
    main()
