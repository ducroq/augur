"""Count the vintages each open hypothesis-log trigger waits on.

`docs/hypothesis-log.md` used to carry hand counts in its `## Open` trigger table,
and they drifted: the 2026-11-06 count of "7 clean vintages" was eval-log days
(h1-24 only), while the Methods need fully realised 72-hour vintages, which
numbered 6. This prints the counts from committed state instead. It counts
vintages only and never computes a gate, so running it is not an interim read.

Print-only, with no committed render and no `--check`: the state changes every
night, so a committed render would be stale by the next daily commit.

Definitions (each from its entry's Method):
- fully realised: 72 unique `timestamp_utc` with a non-null `realized`, after
  keeping the last row per (`eval_day`, `timestamp_utc`). `eval_day` labels the
  vintage, one per `t0`.
- [2026-11-06] CQR live check: fully realised, `t0` >= 2026-11-07 22:00 UTC, set
  by the first run after the fix (4854b4e, run ddb5019). The 11-06 22:00 vintage
  came from the pre-fix run of 11-05. Target 28. Once the history has trimmed
  the first vintages, read with `scripts/cqr_live_check.py` (git snapshots).
- [2026-10-28] product criterion, re-read at 28 (augur#48):
  `scripts/product_criterion_read.py:count`, imported so the definition lives in
  one place. FM vintages from EXP-041's first (2026-11-11) with all three
  regret blocks complete in `ml/shadow/fm_regret_log.jsonl`. That log is
  durable, so this row has no room figure. (EXP-041's own 14-vintage count,
  read on 2026-12-07, is no longer printed.)
- [2026-11-07] pairing with production, still printed: the population that
  entry defined, now used only for EXP-041's reported LightGBM comparison.

`calibration_history` keeps the 30 newest vintage days (`MAX_HISTORY_DAYS`).
The "room" column is how many more vintage days the history can add before the
oldest counted vintage drops out; at 0, read it before the next nightly run.

CLI:
    .venv/bin/python scripts/vintage_counts.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MAX_HISTORY_DAYS = 30  # mirrors ml/shadow/update_shadow.py
HOURS = 72


def realised_vintages(history: list[dict]) -> dict[str, dict[str, dict]]:
    """eval_day -> {timestamp_utc: row} for vintages with all 72 hours realised."""
    by_day: dict[str, dict[str, dict]] = {}
    for row in history:  # last row per key wins
        by_day.setdefault(row["eval_day"], {})[row["timestamp_utc"]] = row
    return {
        day: rows for day, rows in by_day.items()
        if len(rows) == HOURS and all(r.get("realized") is not None for r in rows.values())
    }


def room(history: list[dict], oldest_day: str | None) -> int | None:
    if oldest_day is None:
        return None
    days = {r["eval_day"] for r in history}
    return MAX_HISTORY_DAYS - sum(d >= oldest_day for d in days)


def count_t0_since(history: list[dict], t0_min: str) -> tuple[int, int | None]:
    full = realised_vintages(history)
    days = sorted(d for d, rows in full.items()
                  if next(iter(rows.values()))["t0_utc"] >= t0_min)
    return len(days), room(history, days[0] if days else None)


def count_cqr(prod_history: list[dict]) -> tuple[int, int | str | None]:
    """The CQR check from git snapshots (scripts/cqr_live_check.py), since the
    history has trimmed its first vintages; falls back to the history alone."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "cqr_live_check", Path(__file__).resolve().parent / "cqr_live_check.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        commits = mod.snapshot_commits("HEAD")
        rows, qs = mod.merge_snapshots(mod.read_snapshot(c) for c in commits)
        return len(mod.select_vintages(rows, set(qs))), "git"
    except Exception:
        return count_t0_since(prod_history, "2026-11-07T22:00")


def count_fm_paired(fm_history: list[dict], prod_history: list[dict]) -> tuple[int, int | None]:
    fm, prod = realised_vintages(fm_history), realised_vintages(prod_history)
    days = sorted(
        d for d, rows in fm.items()
        if d in prod and set(rows) == set(prod[d])
        and all((r.get("cqr_n_calib_days") or 0) >= 3 for r in rows.values())
    )
    return len(days), room(fm_history, days[0] if days else None)


def count_product_criterion(log: str | None = None) -> int | str:
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "product_criterion_read", Path(__file__).resolve().parent / "product_criterion_read.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    try:
        return mod.count(log) if log else mod.count()
    except SystemExit as e:  # a bad log row must not hide the other counts
        return f"error: {e}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--shadow-state", default="ml/models/shadow/shadow_state.json")
    ap.add_argument("--fm-state", default="ml/models/shadow/fm_state.json")
    ap.add_argument("--eval-log", default="ml/shadow/eval_log.jsonl")
    a = ap.parse_args()

    shadow = json.loads(Path(a.shadow_state).read_text())
    prod = shadow["calibration_history"]
    fm_path = Path(a.fm_state)
    fm = json.loads(fm_path.read_text())["calibration_history"] if fm_path.exists() else []
    eval_days = sorted({json.loads(l)["date"] for l in Path(a.eval_log).read_text().splitlines()
                        if l.strip()})

    rows = [
        ("[2026-11-06] CQR live check", *count_cqr(prod), 28),
        ("[2026-11-07] FM paired with LightGBM (reported only)", *count_fm_paired(fm, prod), 14),
    ]
    rows.append(("[2026-10-28] product criterion (augur#48)", count_product_criterion(), "log", 28))
    print(f"State as of shadow run {shadow.get('last_run_utc', '?')}, last t0 {shadow.get('last_t0', '?')}")
    print(f"eval_log: {len(eval_days)} days ({eval_days[0] if eval_days else '-'} .. "
          f"{eval_days[-1] if eval_days else '-'}), h1-24 only, not vintages")
    print()
    print("| Entry | Fully realised vintages | Room in history |")
    print("|---|---|---|")
    for name, n, rm, target in rows:
        flag = " (read before the next run)" if rm == 0 else ""
        if name.startswith("[2026-11-06]") and rm == "git":
            flag = "n/a: counted from git snapshots (scripts/cqr_live_check.py)"
        if rm == "log":
            flag = "n/a: counted from the durable regret log (scripts/product_criterion_read.py)"
        cell = flag if rm in ("git", "log") else f"{'-' if rm is None else rm}{flag}"
        print(f"| {name} | {n} of {target} | {cell} |")


if __name__ == "__main__":
    main()
