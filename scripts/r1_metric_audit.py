#!/usr/bin/env python3
"""R1 item B3: which per-block metric tracks cheap-hour regret? Descriptive only.

Not pre-committed and never a gate (docs/research-programme-r1.md B3). Written
2026-12-12 after EXP-044's gated read, on that experiment's population: five
arms (R, A_known, A_overwritten, P_all, A_price) on the same 24-slot blocks,
t0 2026-02-01..2026-12-08. It can only propose a gate metric for a future
entry; it cannot change any pinned one.

Questions
---------
1. Within a block, when arm X has the lower MAE / higher Spearman / amplitude
   ratio closer to 1 than arm Y, how often does X also have the lower k6 regret?
   (pairwise concordance over every block and arm pair; ties in k6 skipped)
2. Pooled over blocks and arms, the rank correlation of k6 regret with MAE,
   1 - Spearman, and |log amplitude ratio|.
Amplitude = standard deviation over the block's 24 slots (the regret log's
`realised_amplitude` is the same statistic on realised prices).

    .venv/bin/python scripts/r1_metric_audit.py
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import exp044_weather_analogs as e  # noqa: E402
from exp037_rank_metric import score_block  # noqa: E402

OUT = REPO / "ml" / "shadow" / "r1_metric_audit"


def per_block(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (t0, blk), g in df.sort_values(["t0", "block", "timestamp_utc"]).groupby(["t0", "block"], sort=False):
        if len(g) != e.SLOTS or g[e.ARMS + ["realized"]].isna().any().any():
            continue
        y = g["realized"].to_numpy()
        for a in e.ARMS:
            p = g[a].to_numpy()
            s = score_block(p, y)
            rows.append({"t0": t0, "block": blk, "arm": a, "k6": s["regret_k6"], "spearman": s["spearman"],
                         "mae": float(np.abs(p - y).mean()),
                         "amp_ratio": float(p.std() / y.std()) if y.std() > 0 else np.nan})
    return pd.DataFrame(rows)


def concordance(pb: pd.DataFrame) -> dict:
    keys = {"mae": lambda x: x["mae"], "spearman": lambda x: -x["spearman"],
            "amplitude": lambda x: abs(np.log(x["amp_ratio"]))}
    hits = {k: [0, 0] for k in keys}
    for _, g in pb.groupby(["t0", "block"]):
        recs = g.to_dict("records")
        for a, b in itertools.combinations(recs, 2):
            if a["k6"] == b["k6"]:
                continue
            better = a["k6"] < b["k6"]
            for k, f in keys.items():
                fa, fb = f(a), f(b)
                if fa == fb or np.isnan(fa) or np.isnan(fb):
                    continue
                hits[k][0] += int((fa < fb) == better)
                hits[k][1] += 1
    return {k: {"agree": v[0] / v[1] if v[1] else None, "n_pairs": v[1]} for k, v in hits.items()}


def main() -> None:
    parquet = sorted((e.LAB / "data").glob("training_history_20??-??-??.parquet"))[-1]
    t0s = list(pd.date_range(e.FIRST_T0, e.LAST_T0, freq="D"))
    df, _ = e.build_rows(parquet, e.ASOF, t0s)
    pb = per_block(df)
    r = pb.assign(one_minus_sp=1 - pb["spearman"], log_amp=np.log(pb["amp_ratio"]).abs())
    rank = r[["k6", "mae", "one_minus_sp", "log_amp"]].rank()
    out = {"population": "EXP-044 common blocks, five arms", "n_blocks": int(pb[["t0", "block"]].drop_duplicates().shape[0]),
           "within_block_concordance_with_k6": concordance(pb),
           "pooled_spearman_with_k6": {c: float(rank["k6"].corr(rank[c])) for c in ("mae", "one_minus_sp", "log_amp")},
           "mean_amp_ratio_by_arm": {a: float(pb[pb["arm"] == a]["amp_ratio"].mean()) for a in e.ARMS}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
