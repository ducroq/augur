#!/usr/bin/env python3
"""EXP-044 Step 0: do known-at-t0 weather forecasts reach the 25-72h blocks?

Pre-committed in docs/experiment-backlog.md on 2026-11-16 (pinned 4b604d8),
before any analog number existed. Written 2026-12-12 for research programme R1
(items A2 and A3, docs/research-programme-r1.md), before the as-of table it
reads was opened. Step 0 reads no price outcome; it decides whether EXP-044 can
run at all.

Gated (the Method, verbatim in substance)
-----------------------------------------
For every t0 (23:00 UTC daily) from 2026-02-01 to the last t0 whose 72 hours
are realised in the newest parquet snapshot, take the known-at-t0 values
(ml/data/asof.py, --availability stamp: EXP-044's filename definition). Per
block (h1_24, h25_48, h49_72), report the share of vintages whose 24 slots all
have BOTH wind_speed_80m and solar_ghi. A block is testable iff that share is
at least 0.90. If neither h25_48 nor h49_72 is testable, EXP-044 stops here:
record the horizons the files do reach, and score nothing.

Reported, not gated
-------------------
- the same per-block share for every other covariate the builder produces,
  under both availability modes (stamp, commit), and the reach: per vintage,
  the last lead hour up to which every slot is present;
- A3, the optimism of the old harness: per block, the mean absolute gap between
  the known-at-t0 value and the overwritten (consolidate-style) value of the
  same hour, and its ratio to the variable's standard deviation.

Usage
-----
    .venv/bin/python scripts/exp044_step0.py --asof-dir ~/lab/augur/data/asof
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from ml.shadow.evaluate_shadow import load_price_history  # noqa: E402

LAB = Path("/home/jeroen/lab/augur")
OUT = REPO / "ml" / "shadow" / "exp044_step0"
FIRST_T0 = pd.Timestamp("2026-02-01 23:00", tz="UTC")
GATED_VARS = ("wind_speed_80m", "solar_ghi")
BLOCKS = (("h1_24", 1, 24), ("h25_48", 25, 48), ("h49_72", 49, 72))
TESTABLE_SHARE = 0.90


def newest_snapshot() -> Path:
    return sorted((LAB / "data").glob("training_history_20??-??-??.parquet"))[-1]


def last_realised_t0(parquet: Path) -> pd.Timestamp:
    last = load_price_history(parquet).index.max()
    t0 = last.floor("D") + pd.Timedelta(hours=23)
    while t0 + pd.Timedelta(hours=72) > last:
        t0 -= pd.Timedelta(days=1)
    return t0


def presence(asof: pd.DataFrame, t0s: list, cols: list[str]) -> pd.DataFrame:
    """Boolean frame indexed by (t0, lead 1..72): every col in `cols` present."""
    fut = asof[(asof["target_ts_utc"] > asof["t0"]) & asof["column"].isin(cols)]
    fut = fut.assign(lead=((fut["target_ts_utc"] - fut["t0"]) / pd.Timedelta(hours=1)).astype(int))
    n = fut.groupby(["t0", "lead"], observed=True)["column"].nunique()
    full = pd.MultiIndex.from_product([t0s, range(1, 73)], names=["t0", "lead"])
    return (n.reindex(full, fill_value=0) == len(cols)).rename("ok").reset_index()


def block_shares(p: pd.DataFrame) -> dict:
    out = {}
    for lab, lo, hi in BLOCKS:
        b = p[(p["lead"] >= lo) & (p["lead"] <= hi)]
        per_t0 = b.groupby("t0")["ok"].all()
        out[lab] = {"share": float(per_t0.mean()), "n_vintages": int(len(per_t0)),
                    "n_complete": int(per_t0.sum())}
    return out


def reach(p: pd.DataFrame) -> dict:
    """Per vintage, the last lead L such that leads 1..L are all present."""
    def last_full(g):
        ok = g.sort_values("lead")["ok"].to_numpy()
        return int(np.argmin(ok)) if not ok.all() else 72
    r = p.groupby("t0").apply(last_full, include_groups=False)
    return {"median": float(r.median()), "p10": float(r.quantile(0.10)),
            "p90": float(r.quantile(0.90)), "min": int(r.min()), "max": int(r.max())}


def optimism(asof: pd.DataFrame, final: pd.DataFrame, t0s: list, col: str) -> dict:
    a = asof[(asof["column"] == col) & (asof["target_ts_utc"] > asof["t0"]) & asof["t0"].isin(t0s)]
    f = final[final["column"] == col][["target_ts_utc", "value"]].rename(columns={"value": "final"})
    m = a.merge(f, on="target_ts_utc", how="inner")
    m["lead"] = ((m["target_ts_utc"] - m["t0"]) / pd.Timedelta(hours=1)).astype(int)
    sd = float(f["final"].std())
    out = {"sd_final": sd}
    for lab, lo, hi in BLOCKS:
        b = m[(m["lead"] >= lo) & (m["lead"] <= hi)]
        gap = float((b["value"] - b["final"]).abs().mean()) if len(b) else None
        out[lab] = {"mean_abs_gap": gap, "gap_over_sd": None if gap is None or not sd else gap / sd,
                    "share_identical": float((b["value"] == b["final"]).mean()) if len(b) else None,
                    "n": int(len(b))}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="EXP-044 Step 0")
    ap.add_argument("--asof-dir", type=Path, default=LAB / "data" / "asof")
    ap.add_argument("--tag", default="2026-12-12")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    parquet = newest_snapshot()
    t_last = last_realised_t0(parquet)
    t0s = list(pd.date_range(FIRST_T0, t_last, freq="D"))
    summary = {"precommit": "docs/experiment-backlog.md EXP-044 Step 0 (2026-11-16), pinned 4b604d8",
               "runner": "scripts/exp044_step0.py",
               "snapshot": {"parquet": parquet.name,
                            "sha256": hashlib.sha256(parquet.read_bytes()).hexdigest()},
               "window": [str(FIRST_T0), str(t_last)], "n_t0": len(t0s), "inputs": {}}

    tables = {}
    for mode in ("stamp", "commit"):
        a_path = args.asof_dir / f"asof_{mode}_{args.tag}.parquet"
        f_path = args.asof_dir / f"final_asof_{mode}_{args.tag}.parquet"
        tables[mode] = (pd.read_parquet(a_path), pd.read_parquet(f_path))
        summary["inputs"][mode] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (a_path, f_path)}
        missing = sorted(set(t0s) - set(tables[mode][0]["t0"].unique()))
        summary["inputs"][mode]["t0_missing_from_table"] = len(missing)

    # Gated: stamp mode, both weather variables together.
    asof_s, final_s = tables["stamp"]
    p = presence(asof_s, t0s, list(GATED_VARS))
    shares = block_shares(p)
    testable = {lab: shares[lab]["share"] >= TESTABLE_SHARE for lab, _, _ in BLOCKS}
    summary["gated"] = {"variables": list(GATED_VARS), "availability": "stamp",
                        "blocks": shares, "testable": testable, "reach_both": reach(p),
                        "exp044_continues": testable["h25_48"] or testable["h49_72"]}

    # Reported, not gated.
    desc = {}
    for mode, (a, f) in tables.items():
        cols = sorted(a["column"].astype(str).unique())
        desc[mode] = {}
        for c in cols:
            pc = presence(a, t0s, [c])
            desc[mode][c] = {"blocks": {k: v["share"] for k, v in block_shares(pc).items()},
                             "reach": reach(pc), "optimism": optimism(a, f, t0s, c)}
    summary["reported_not_gated"] = desc
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    print("gated:", json.dumps({k: round(v["share"], 3) for k, v in shares.items()}),
          "testable:", testable, "continues:", summary["gated"]["exp044_continues"])
    for mode in desc:
        for c, d in desc[mode].items():
            print(f"{mode:6} {c:24} " + " ".join(f"{k}={v:.2f}" for k, v in d["blocks"].items())
                  + f"  reach med={d['reach']['median']:.0f}"
                  + "  gap/sd " + " ".join(
                      f"{lab}={d['optimism'][lab]['gap_over_sd']:.2f}" if d['optimism'][lab]['gap_over_sd'] is not None
                      else f"{lab}=na" for lab, _, _ in BLOCKS))


if __name__ == "__main__":
    main()
