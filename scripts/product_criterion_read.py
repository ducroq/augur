#!/usr/bin/env python3
"""The [2026-10-28] product criterion, read from the FM's nightly regret log (augur#48).

`docs/hypothesis-log.md` [2026-10-28] judges a challenger by cheap-hour k6
regret per 24-slot horizon block against the EXP-036 profile floor. It was read
once, on EXP-041's 14 live Chronos-Bolt vintages (2026-12-07): FAIL at h25_48
and h49_72, with the paired SE above the difference in both, which is the
entry's Alternative 1. The engineer extended the shadow to 28 vintages with the
bar unchanged. The 14-vintage numbers came from an inline script; this is that
computation, committed before the 28-vintage data is in.

Population (fixed before the read)
----------------------------------
Rows of `ml/shadow/fm_regret_log.jsonl` (written nightly by `ml/shadow/regret.py`
with `--model-arm fm`; its `profile_*` fields are `naive_profile_prediction`, the
floor the Method names). A vintage is a `t0_utc` date. It counts iff:
- its date is on or after FIRST_VINTAGE, EXP-041's first vintage (the three
  before it had no live CQR and were outside EXP-041's population), and
- all three blocks are logged, none `incomplete`, each with 24 slots and non-null
  `fm_regret_k6` and `profile_regret_k6`.
- its k6 values are finite numbers.
A vintage is one UTC date: two qualifying `t0_utc` on one date is an error, not
two vintages. Timestamps are parsed to UTC before the cutoff and the ordering.
The first 28 vintages by `t0` are read. The same vintages enter all three
blocks: a reading stricter than the Method's per-block "partial blocks dropped",
taken from EXP-041's 14-vintage read. Restricted to EXP-041's recorded vintage
list (`--replay-exp041`), it reproduces that row's registry numbers to their
stated precision: see the tests.

The log is append-only and committed nightly, so unlike `calibration_history`
(30 days) nothing rolls off before the read.

Statistics
----------
- Gate (the Method): PASS iff in each block mean FM k6 <= mean profile k6.
- SE (fixed 2026-12-14, before the data is in; augur#48): the standard error of
  the paired per-vintage difference FM - profile, std(ddof=1) / sqrt(n). That is
  the SE the 14-vintage read used. Alternative 1's signal is SE > |difference|
  in two or more blocks.
- Alternative 2's signal: FM fails h1_24 by under 0.5 and wins h25_48 and
  h49_72 by more than 2 (EUR/MWh, k6). A real failure; a hybrid is a new entry.
- Reported, never gated: paired DM on k6 (HAC lags 3, one-sided, FM better),
  k3 means, Spearman means.

No interim read
---------------
With fewer than 28 qualifying vintages the script prints the count and exits 0
without computing any statistic. `read()` refuses any population other than the
first 28 or EXP-041's recorded 14: scoring is private (`_score`), reached only
through `read_criterion` and `replay_exp041`, which select the cohort themselves.
`--replay-exp041` scores exactly the dates in
`ml/shadow/exp041_fm_vs_profile/summary.json`, already read on 2026-12-07.

CLI:
    .venv/bin/python scripts/product_criterion_read.py            # count, or the read at 28
    .venv/bin/python scripts/product_criterion_read.py --replay-exp041
    .venv/bin/python scripts/product_criterion_read.py --json out.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.shadow.metrics import diebold_mariano  # noqa: E402

LOG = "ml/shadow/fm_regret_log.jsonl"
EXP041_SUMMARY = "ml/shadow/exp041_fm_vs_profile/summary.json"
N_EXP041 = 14
FIRST_VINTAGE = "2026-11-11"  # EXP-041's first counted vintage
BLOCKS = ("h1_24", "h25_48", "h49_72")
N_TARGET = 28
DM_HAC_LAGS = 3
ALT2_H1_MARGIN = 0.5
ALT2_WIN_MARGIN = 2.0


def load(path: str | Path) -> list[dict]:
    rows = []
    for i, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path}:{i}: unreadable row ({e}); repair the log before reading") from e
    return rows


def utc(stamp: str) -> datetime:
    t = datetime.fromisoformat(stamp)
    if t.tzinfo is None:
        raise ValueError(f"naive timestamp {stamp!r}")
    return t.astimezone(timezone.utc)


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def qualifying(rows: list[dict], first: str = FIRST_VINTAGE) -> list[dict[str, dict]]:
    """Vintages (block -> row) with all three blocks complete, ordered by t0 (UTC)."""
    by_t0: dict[datetime, dict[str, dict]] = {}
    for r in rows:
        blocks = by_t0.setdefault(utc(r["t0_utc"]), {})
        if r["block"] in blocks and blocks[r["block"]] != r:
            raise SystemExit(f"conflicting rows for t0 {r['t0_utc']} block {r['block']}")
        blocks[r["block"]] = r

    def complete(r: dict | None) -> bool:
        return (r is not None and not r.get("incomplete") and r.get("n_slots") == 24
                and _finite(r.get("fm_regret_k6")) and _finite(r.get("profile_regret_k6")))

    out, dates = [], set()
    for t0, blocks in sorted(by_t0.items()):
        if t0.date().isoformat() < first or not all(complete(blocks.get(b)) for b in BLOCKS):
            continue
        if t0.date() in dates:
            raise SystemExit(f"two qualifying t0 on UTC date {t0.date()}: one vintage per date")
        dates.add(t0.date())
        out.append(blocks)
    return out


def exp041_vintages(vintages: list[dict[str, dict]], summary: str | Path = EXP041_SUMMARY) -> list[dict[str, dict]]:
    """Exactly EXP-041's recorded vintages; an error if any is missing."""
    want = json.loads(Path(summary).read_text())["vintages"]
    if len(want) != N_EXP041 or len(set(want)) != N_EXP041:
        raise SystemExit(f"{summary}: expected {N_EXP041} distinct vintages, got {want}")
    by_date = {utc(v[BLOCKS[0]]["t0_utc"]).date().isoformat(): v for v in vintages}
    missing = [d for d in want if d not in by_date]
    if missing:
        raise SystemExit(f"EXP-041 vintages missing from the log: {', '.join(missing)}")
    return [by_date[d] for d in want]


def count(path: str | Path = LOG) -> int:
    return len(qualifying(load(path)))


def _mean(vals: list) -> float | None:
    vals = [v for v in vals if v is not None]
    return round(float(np.mean(vals)), 4) if vals else None


def read_criterion(rows: list[dict]) -> dict | None:
    """The 28-vintage read: the first 28 qualifying vintages, or None below 28."""
    v = qualifying(rows)
    return _score(v[:N_TARGET]) if len(v) >= N_TARGET else None


def replay_exp041(rows: list[dict], summary: str | Path = EXP041_SUMMARY) -> dict:
    """EXP-041's 14 recorded vintages, read on 2026-12-07."""
    return _score(exp041_vintages(qualifying(rows), summary))


def _score(vintages: list[dict[str, dict]]) -> dict:
    """Score a selected cohort. Private: select only through read_criterion or
    replay_exp041, so no other population of the log can be scored."""
    out: dict = {"n_vintages": len(vintages),
                 "vintages": [utc(v[BLOCKS[0]]["t0_utc"]).date().isoformat() for v in vintages],
                 "blocks": {}}
    raw: dict[str, tuple[float, float]] = {}
    for b in BLOCKS:
        rs = [v[b] for v in vintages]
        fm = np.array([r["fm_regret_k6"] for r in rs], dtype=float)
        pr = np.array([r["profile_regret_k6"] for r in rs], dtype=float)
        d = fm - pr
        dm = diebold_mariano(fm, pr, hac_lags=DM_HAC_LAGS)
        se = float(d.std(ddof=1) / np.sqrt(len(d)))
        raw[b] = (float(d.mean()), se)
        out["blocks"][b] = {
            "fm_k6": round(float(fm.mean()), 4),
            "profile_k6": round(float(pr.mean()), 4),
            "diff_k6": round(float(d.mean()), 4),
            "paired_se_k6": round(se, 4),
            "pass": bool(fm.mean() <= pr.mean()),
            "dm_p_one_sided_hac3": round(float(dm.p_value_one_sided), 4),
            "fm_k3": _mean([r.get("fm_regret_k3") for r in rs]),
            "profile_k3": _mean([r.get("profile_regret_k3") for r in rs]),
            "fm_spearman": _mean([r.get("fm_spearman") for r in rs]),
            "profile_spearman": _mean([r.get("profile_spearman") for r in rs]),
        }
    bl = out["blocks"]
    failed = [b for b in BLOCKS if not bl[b]["pass"]]
    out["verdict"] = "PASS" if not failed else f"FAIL ({', '.join(failed)})"
    # Signals on unrounded values: rounding can flip a strict inequality.
    noisy = [b for b in BLOCKS if raw[b][1] > abs(raw[b][0])]
    out["alt1_signal"] = {"blocks_se_exceeds_diff": noisy, "fires": len(noisy) >= 2}
    out["alt2_signal"] = bool(
        0 < raw["h1_24"][0] < ALT2_H1_MARGIN
        and all(raw[b][0] < -ALT2_WIN_MARGIN for b in ("h25_48", "h49_72")))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", default=LOG)
    ap.add_argument("--replay-exp041", action="store_true",
                    help="score exactly EXP-041's recorded 14 vintages (read 2026-12-07)")
    ap.add_argument("--json", help="also write the read here")
    a = ap.parse_args()

    rows = load(a.log)
    res = replay_exp041(rows) if a.replay_exp041 else read_criterion(rows)
    if res is None:
        print(f"{len(qualifying(rows))} of {N_TARGET} qualifying vintages; "
              "no statistic computed (no interim read).")
        return 0
    print(f"[2026-10-28] product criterion on {res['n_vintages']} FM vintages "
          f"({res['vintages'][0]} .. {res['vintages'][-1]}): {res['verdict']}")
    print("| Block | FM k6 | Profile k6 | Diff | Paired SE | Gate | DM p (HAC 3) | FM / profile k3 | FM / profile Spearman |")
    print("|---|---|---|---|---|---|---|---|---|")
    for b, s in res["blocks"].items():
        print(f"| {b} | {s['fm_k6']:.2f} | {s['profile_k6']:.2f} | {s['diff_k6']:+.2f} | {s['paired_se_k6']:.2f} "
              f"| {'pass' if s['pass'] else 'FAIL'} | {s['dm_p_one_sided_hac3']:.3f} "
              f"| {s['fm_k3']} / {s['profile_k3']} | {s['fm_spearman']} / {s['profile_spearman']} |")
    a1 = res["alt1_signal"]
    print(f"Alternative 1 (SE > |diff| in >= 2 blocks): {'fires' if a1['fires'] else 'no'} "
          f"({', '.join(a1['blocks_se_exceeds_diff']) or 'none'})")
    print(f"Alternative 2 (h1_24 lost by < 0.5, others won by > 2): {'fires' if res['alt2_signal'] else 'no'}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
