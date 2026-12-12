#!/usr/bin/env python3
"""EXP-043: finer calendar, more days, or a shape/level split vs the shipped rule.

Pre-committed in docs/experiment-backlog.md on 2026-11-16 (pinned 4b604d8 in
scripts/audit_registry.py PRECOMMIT_REV_BY_ID), before any challenger arm was
computed. Written 2026-12-12 for research programme R1
(docs/research-programme-r1.md), before the read. The Method is fixed there;
this file only executes it.

Arms (exactly as pre-committed)
-------------------------------
    R        ml.shadow.update_profile.predict_hour as shipped: 5 matching days
             of three types (weekday / weekend / NL holiday), weekend-pool
             fallback for a holiday it cannot fill. Holidays as update_profile
             builds them.
    N7_dt    R with k = 7, fallback pool unchanged.
    N5_dt5   k = 5 under the five-type calendar dt5 (Europe/Amsterdam date):
             Monday; Tue-Thu; Friday; Saturday; Sunday or NL holiday.
    SL5      mean over F of [p(x) - c(x)] + mean over G of c(x), F = N5_dt5's
             sources, G = R's sources, c(x) = mean price over x-23h..x (all 24).

Every challenger walks back as naive_profile_prediction does: same start
(naive_source_timestamp), whole days, at most 56, keeps a candidate iff its
type matches the target hour's and its price is present, stops at k. Fewer
than k: undefined, dropped, never filled.

Order of reading, enforced below
--------------------------------
1. Harness check: this runner's walk rebuilds EXP-036's strict N5_dt on
   EXP-036's tape, row set and holiday set; its MAE must be 24.3465 to four
   decimals, or the run stops before any challenger is computed.
2. Stage A (t0 2025-12-08..2026-08-21): pooled k6 regret of all four arms on
   the blocks where all four are defined. No challenger below R: stop, the
   rule stands, Stage B is never computed. Otherwise select the simplest
   (N7_dt, N5_dt5, SL5) within 1% of the best challenger, among those below R.
3. Stage B (t0 2026-08-25..last t0 with all 72 hours in the snapshot), the
   selected arm C against R, read once: G1 k6 regret <= R in every block;
   G2 DM (blocks pooled by t0 then block, hac_lags=5) mean diff < 0 and
   one-sided p < 0.10; G3 MAE of C <= 1.02 x MAE of R on the common rows.

Data: price_eur_mwh from the newest parquet snapshot in ~/lab/augur/data/
(or --parquet), loaded with evaluate_shadow.load_price_history, which keeps
only ENTSO-E hours: the same series the shipped rule reads. Name and sha256
are recorded in the summary.

Usage
-----
    .venv/bin/python scripts/exp043_calendar_shape_level.py --harness-only
    .venv/bin/python scripts/exp043_calendar_shape_level.py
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
    PROFILE_DAYS,
    PROFILE_MAX_LOOKBACK_DAYS,
    TZ_LOCAL,
    _day_type,
    load_holiday_dates,
    load_price_history,
    naive_source_timestamp,
)
from ml.shadow.metrics import diebold_mariano  # noqa: E402
from ml.shadow.update_profile import (  # noqa: E402
    BAND_DAYS,
    HORIZON_HOURS,
    nl_holidays,
    predict_hour,
    weekend_pool,
)
from exp037_rank_metric import BLOCKS, MATERIALITY_EUR_MWH, SLOTS, score_block  # noqa: E402

LAB_DATA = Path("/home/jeroen/lab/augur/data")
OUT = REPO / "ml" / "shadow" / "exp043_calendar_shape_level"
HARNESS_TARGET_MAE = 24.3465
STAGE_A = ("2025-12-08", "2026-08-21")
STAGE_B_START = "2026-08-25"
ARMS = ["R", "N7_dt", "N5_dt5", "SL5"]
CHALLENGERS = ["N7_dt", "N5_dt5", "SL5"]        # also the simplicity order
SIMPLICITY_BAND = 0.01
DM_HAC_LAGS = 5
G2_MAX_P = 0.10
G3_MAX_MAE_RATIO = 1.02


# --- calendars and the walk --------------------------------------------------

def dt5_type(ts: pd.Timestamp, holidays: set) -> int:
    """0 Monday, 1 Tue-Thu, 2 Friday, 3 Saturday, 4 Sunday or NL holiday."""
    local = ts.tz_convert(TZ_LOCAL)
    if local.date() in holidays:
        return 4
    wd = local.weekday()
    return {0: 0, 1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 4}[wd]


def dt3_type(ts: pd.Timestamp, holidays: set) -> int:
    return _day_type(ts, holidays)


def walk_sources(ts, t0, prices, holidays, type_fn, k) -> list | None:
    """The k sources the profile walk keeps for `ts`, or None if fewer exist.

    Mirrors naive_profile_prediction: start at naive_source_timestamp, step
    whole days back, at most PROFILE_MAX_LOOKBACK_DAYS candidates, keep iff
    the type matches the target's and a price is present.
    """
    src = naive_source_timestamp(ts, t0)
    want = type_fn(ts, holidays)
    kept = []
    for j in range(PROFILE_MAX_LOOKBACK_DAYS):
        cand = src - pd.Timedelta(days=j)
        if type_fn(cand, holidays) != want:
            continue
        v = prices.get(cand)
        if v is None or pd.isna(v):
            continue
        kept.append(cand)
        if len(kept) == k:
            return kept
    return None


def rule_sources(ts, t0, prices, holidays, pool, k) -> list | None:
    """Three-type walk with update_profile.predict_hour's holiday fallback."""
    s = walk_sources(ts, t0, prices, holidays, dt3_type, k)
    if s is not None:
        return s
    if ts.tz_convert(TZ_LOCAL).date() not in holidays:
        return None
    return walk_sources(ts, t0, prices, pool, dt3_type, k)


def day_mean(x: pd.Timestamp, prices: dict) -> float | None:
    """c(x): mean price over x-23h..x, all 24 hours required."""
    vals = [prices.get(x - pd.Timedelta(hours=i)) for i in range(24)]
    if any(v is None or pd.isna(v) for v in vals):
        return None
    return float(np.mean(vals))


# --- harness check -------------------------------------------------------------

def harness_check() -> dict:
    """Rebuild EXP-036's strict N5_dt with this runner's walk; compare its MAE."""
    import exp036_profile_floor as e36

    price = pd.read_parquet(e36.CONTEXTS).set_index(["t0", "timestamp_utc"])["price"]
    lgbm = pd.read_parquet(e36.LGBM_PREDS)
    fm = pd.read_parquet(e36.FM_PREDS)
    hol = e36.holiday_dates()

    # EXP-036's own row set: its grid, its arms, its candidate intersection.
    grid = (lgbm[lgbm["variant"] == "full"][["t0", "timestamp_utc", "horizon_h", "realized"]]
            .drop_duplicates(["t0", "timestamp_utc"]).reset_index(drop=True))
    d = e36.build_baselines(grid, price, hol)
    for name, c in {"lgbm_full": lgbm[lgbm["variant"] == "full"],
                    "lgbm_drop_rolling": lgbm[lgbm["variant"] == "drop_rolling"],
                    "chronos_bolt_base": fm[fm["variant"] == "chronos_bolt_base"]}.items():
        c = c[["t0", "timestamp_utc", "p50"]].drop_duplicates(["t0", "timestamp_utc"])
        d = d.merge(c.rename(columns={"p50": f"{name}__p50"}), on=["t0", "timestamp_utc"], how="left")
    need = e36.ARMS + ["realized", "lgbm_full__p50", "lgbm_drop_rolling__p50", "chronos_bolt_base__p50"]
    d = d.dropna(subset=need).reset_index(drop=True)

    # This runner's walk on the same tape: prices known in each t0's context only.
    tapes = {t0: g.droplevel(0).to_dict() for t0, g in price.groupby(level=0)}
    mine = []
    for t0, ts in zip(d["t0"], d["timestamp_utc"]):
        s = walk_sources(ts, t0, tapes[t0], hol, dt3_type, PROFILE_DAYS)
        mine.append(np.nan if s is None else float(np.mean([tapes[t0][x] for x in s])))
    mine = np.asarray(mine)
    n_undef = int(np.isnan(mine).sum())
    mae = float(np.abs(mine - d["realized"].to_numpy()).mean()) if n_undef == 0 else None
    return {"n_rows": int(len(d)), "n_undefined": n_undef,
            "mae": None if mae is None else round(mae, 4),
            "target": HARNESS_TARGET_MAE,
            "max_abs_diff_vs_exp036_N5_dt": float(np.nanmax(np.abs(mine - d["N5_dt"].to_numpy()))),
            "pass": mae is not None and round(mae, 4) == HARNESS_TARGET_MAE}


# --- build all arms on the snapshot --------------------------------------------

def newest_snapshot() -> Path:
    snaps = sorted(LAB_DATA.glob("training_history_20??-??-??.parquet"))
    if not snaps:
        raise SystemExit(f"no dated parquet snapshot in {LAB_DATA}")
    return snaps[-1]


def build_rows(parquet: Path, t0s: list[pd.Timestamp]) -> pd.DataFrame:
    history = load_price_history(parquet)
    if history is None:
        raise SystemExit(f"no usable price history in {parquet}")
    prices = history.to_dict()
    parquet_hol = load_holiday_dates(parquet) or set()
    rows = []
    for t0 in t0s:
        # As update_profile.run_profile_update builds them, per t0.
        holidays = nl_holidays(range(t0.year - 1, t0.year + 2)) | parquet_hol
        t0_day = t0.tz_convert(TZ_LOCAL).date()
        pool = weekend_pool(holidays,
                            t0_day - timedelta(days=BAND_DAYS + PROFILE_MAX_LOOKBACK_DAYS + 7),
                            t0_day + timedelta(days=4))
        for h in range(1, HORIZON_HOURS + 1):
            ts = t0 + pd.Timedelta(hours=h)
            r_val, _ = predict_hour(ts, t0, prices, holidays, pool)
            g = rule_sources(ts, t0, prices, holidays, pool, PROFILE_DAYS)
            n7 = rule_sources(ts, t0, prices, holidays, pool, 7)
            f = walk_sources(ts, t0, prices, holidays, dt5_type, PROFILE_DAYS)
            row = {"t0": t0, "timestamp_utc": ts, "horizon_h": h,
                   "realized": prices.get(ts, np.nan),
                   "R": np.nan if r_val is None else r_val,
                   "N7_dt": np.nan if n7 is None else float(np.mean([prices[x] for x in n7])),
                   "N5_dt5": np.nan if f is None else float(np.mean([prices[x] for x in f])),
                   "SL5": np.nan}
            # The source list must reproduce the shipped value exactly.
            if (g is None) != (r_val is None):
                raise SystemExit(f"rule_sources and predict_hour disagree on definedness at {ts} t0={t0}")
            if g is not None and r_val is not None:
                gm = float(np.mean([prices[x] for x in g]))
                if abs(gm - r_val) > 1e-9:
                    raise SystemExit(f"rule_sources disagrees with predict_hour at {ts} t0={t0}")
            if f is not None and g is not None:
                cf = [day_mean(x, prices) for x in f]
                cg = [day_mean(x, prices) for x in g]
                if all(c is not None for c in cf + cg):
                    row["SL5"] = (float(np.mean([prices[x] - c for x, c in zip(f, cf)]))
                                  + float(np.mean(cg)))
            rows.append(row)
    return pd.DataFrame(rows)


def block_label(h: int) -> str:
    for lab, lo, hi in BLOCKS:
        if lo <= h <= hi:
            return lab
    return ""


def score_common(df: pd.DataFrame, arms: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per-(t0, block) scores for every arm, on blocks where all arms and y are full."""
    d = df.copy()
    d["block"] = d["horizon_h"].map(block_label)
    d = d.sort_values(["t0", "block", "timestamp_utc"])
    kept, out = [], []
    for (t0, blk), g in d.groupby(["t0", "block"], sort=False):
        if len(g) != SLOTS or g[arms + ["realized"]].isna().any().any():
            continue
        kept.append(g)
        y = g["realized"].to_numpy()
        for a in arms:
            s = score_block(g[a].to_numpy(), y)
            s.update(t0=t0, block=blk, arm=a, mae=float(np.abs(g[a].to_numpy() - y).mean()))
            out.append(s)
    rows = pd.concat(kept) if kept else d.iloc[0:0]
    return pd.DataFrame(out), rows


def undefined_counts(df: pd.DataFrame) -> dict:
    return {a: int(df[a].isna().sum()) for a in ARMS}


def summarise(scores: pd.DataFrame, rows: pd.DataFrame, arms: list[str]) -> dict:
    out = {"n_blocks": int(len(scores) // len(arms)),
           "n_vintages": int(scores["t0"].nunique()) if len(scores) else 0}
    for a in arms:
        s = scores[scores["arm"] == a]
        r = {"pooled_k6": float(s["regret_k6"].mean()),
             "pooled_k3": float(s["regret_k3"].mean()),
             "pooled_spearman": float(s["spearman"].mean()),
             "mae_rows": float(np.abs(rows[a] - rows["realized"]).mean())}
        for lab, _, _ in BLOCKS:
            b = s[s["block"] == lab]
            r[lab] = {"k6": float(b["regret_k6"].mean()),
                      "k3": float(b["regret_k3"].mean()),
                      "hit_k6": float(b["hit_k6"].mean()),
                      "spearman": float(b["spearman"].mean()),
                      "mae": float(b["mae"].mean()), "n": int(len(b))}
        out[a] = r
    return out


def dm_pooled(scores: pd.DataFrame, a: str, b: str, block: str | None = None) -> dict:
    s = scores if block is None else scores[scores["block"] == block]
    order = {lab: i for i, (lab, _, _) in enumerate(BLOCKS)}
    pa = s[s["arm"] == a].assign(o=lambda x: x["block"].map(order)).sort_values(["t0", "o"])
    pb = s[s["arm"] == b].assign(o=lambda x: x["block"].map(order)).sort_values(["t0", "o"])
    assert (pa["t0"].to_numpy() == pb["t0"].to_numpy()).all()
    assert (pa["block"].to_numpy() == pb["block"].to_numpy()).all()
    r = diebold_mariano(pa["regret_k6"].to_numpy(), pb["regret_k6"].to_numpy(), hac_lags=DM_HAC_LAGS)
    return {"mean_diff": float(r.mean_diff), "p_one_sided": float(r.p_value_one_sided),
            "n": int(r.n), "hac_lags": int(r.hac_lags)}


def rounded(x, nd: int = 6):
    """Round floats for the summary only; every comparison uses raw values."""
    if isinstance(x, float):
        return round(x, nd)
    if isinstance(x, dict):
        return {k: rounded(v, nd) for k, v in x.items()}
    if isinstance(x, list):
        return [rounded(v, nd) for v in x]
    return x


def write_summary(path: Path, summary: dict) -> None:
    path.write_text(json.dumps(rounded(summary), indent=2) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="EXP-043")
    ap.add_argument("--parquet", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--harness-only", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    summary = {"precommit": "docs/experiment-backlog.md EXP-043 (2026-11-16), pinned 4b604d8",
               "runner": "scripts/exp043_calendar_shape_level.py"}
    harness = harness_check()
    summary["harness"] = harness
    print("harness:", json.dumps(harness))
    if not harness["pass"] or args.harness_only:
        write_summary(args.out / "summary.json", summary)
        sys.exit(0 if harness["pass"] else 1)

    parquet = args.parquet or newest_snapshot()
    summary["data"] = {"parquet": parquet.name,
                       "sha256": hashlib.sha256(parquet.read_bytes()).hexdigest(),
                       "series": "evaluate_shadow.load_price_history (ENTSO-E hours only)"}

    # Stage A.
    a_t0 = list(pd.date_range(f"{STAGE_A[0]} 23:00", f"{STAGE_A[1]} 23:00", freq="D", tz="UTC"))
    a_df = build_rows(parquet, a_t0)
    a_scores, a_rows = score_common(a_df, ARMS)
    stage_a = summarise(a_scores, a_rows, ARMS)
    stage_a["window"] = list(STAGE_A)
    stage_a["undefined_rows"] = undefined_counts(a_df)
    r_k6 = stage_a["R"]["pooled_k6"]
    below = [c for c in CHALLENGERS if stage_a[c]["pooled_k6"] < r_k6]
    selected = None
    if below:
        best = min(stage_a[c]["pooled_k6"] for c in below)
        selected = next(c for c in CHALLENGERS if c in below
                        and stage_a[c]["pooled_k6"] <= best * (1 + SIMPLICITY_BAND))
    stage_a["challengers_below_R"] = below
    stage_a["selected"] = selected
    summary["stage_a"] = stage_a
    print("stage A:", json.dumps({a: stage_a[a]["pooled_k6"] for a in ARMS}), "selected:", selected)

    if selected is None:
        summary["outcome"] = "No challenger below R on Stage A: the rule stands; Stage B not computed."
        write_summary(args.out / "summary.json", summary)
        print(summary["outcome"])
        return

    # Stage B: the last t0 whose 72 target hours are all inside the snapshot.
    history = load_price_history(parquet)
    present = set(history.index)
    last_t0 = history.index.max().floor("D") + pd.Timedelta(hours=23)
    while not all(last_t0 + pd.Timedelta(hours=h) in present for h in range(1, HORIZON_HOURS + 1)):
        last_t0 -= pd.Timedelta(days=1)
    b_t0 = list(pd.date_range(pd.Timestamp(f"{STAGE_B_START} 23:00", tz=last_t0.tz), last_t0, freq="D"))
    b_df = build_rows(parquet, b_t0)
    b_scores, b_rows = score_common(b_df, ARMS)
    stage_b = summarise(b_scores, b_rows, ARMS)
    stage_b["window"] = [STAGE_B_START, str(last_t0.date())]
    stage_b["undefined_rows"] = undefined_counts(b_df)

    c = selected
    g1 = {lab: stage_b[c][lab]["k6"] <= stage_b["R"][lab]["k6"] for lab, _, _ in BLOCKS}
    dm = dm_pooled(b_scores, c, "R")
    g3_ratio = stage_b[c]["mae_rows"] / stage_b["R"]["mae_rows"]
    gates = {"G1_per_block": g1, "G1": all(g1.values()),
             "G2_dm": dm, "G2": dm["mean_diff"] < 0 and dm["p_one_sided"] < G2_MAX_P,
             "G3_mae_ratio": g3_ratio, "G3": g3_ratio <= G3_MAX_MAE_RATIO}
    gates["all_pass"] = gates["G1"] and gates["G2"] and gates["G3"]
    stage_b["gates"] = gates
    stage_b["reported_not_gated"] = {
        "dm_per_block": {lab: dm_pooled(b_scores, c, "R", lab) for lab, _, _ in BLOCKS},
        "pooled_k6_advantage": stage_b["R"]["pooled_k6"] - stage_b[c]["pooled_k6"],
        "materiality_eur_mwh": MATERIALITY_EUR_MWH,
    }
    summary["stage_b"] = stage_b
    summary["outcome"] = (f"{c} passes G1-G3: candidate to replace the shipped rule (ADR-009 amendment, "
                          "engineer's call; not before EXP-041 is read)."
                          if gates["all_pass"] else f"{c} fails a gate: the rule stands.")
    write_summary(args.out / "summary.json", summary)
    print("stage B gates:", json.dumps(gates))
    print(summary["outcome"])


if __name__ == "__main__":
    main()
