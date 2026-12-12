#!/usr/bin/env python3
"""EXP-043 post-hoc read, NOT pre-committed and never gated.

Written 2026-12-12 AFTER the gated read (scripts/exp043_calendar_shape_level.py).
The Method scores only blocks where all four arms are defined; SL5 needs 24
complete hours around each source, so near price holes it decides which
blocks the N7_dt-vs-R gates see. This rereads N7_dt vs R on the blocks where
only those two arms (and y) are complete, with the same scoring and DM.
Output: ml/shadow/exp043_calendar_shape_level/posthoc_two_arm.json
"""

import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import exp043_calendar_shape_level as e  # noqa: E402

PARQUET = Path("/home/jeroen/lab/augur/data/training_history_2026-12-12.parquet")
WINDOWS = {"stage_a": ("2025-12-08", "2026-08-21"), "stage_b": ("2026-08-25", "2026-12-08")}


def main() -> None:
    out = {}
    for name, (a, b) in WINDOWS.items():
        t0s = list(pd.date_range(f"{a} 23:00", f"{b} 23:00", freq="D", tz="UTC"))
        sc, rows = e.score_common(e.build_rows(PARQUET, t0s), ["R", "N7_dt"])
        sm = e.summarise(sc, rows, ["R", "N7_dt"])
        pick = lambda arm: {k: round(sm[arm][k]["k6"] if isinstance(sm[arm][k], dict) else sm[arm][k], 3)  # noqa: E731
                            for k in ("pooled_k6", "h1_24", "h25_48", "h49_72", "mae_rows")}
        dm = e.dm_pooled(sc, "N7_dt", "R")
        out[name] = {"n_blocks": sm["n_blocks"], "n_vintages": sm["n_vintages"],
                     "R": pick("R"), "N7_dt": pick("N7_dt"),
                     "dm": {k: round(v, 4) if isinstance(v, float) else v for k, v in dm.items()}}
    (e.OUT / "posthoc_two_arm.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
