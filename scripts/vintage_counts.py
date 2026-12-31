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
- [2026-11-06] CQR live check (read 2026-12-28, no longer printed): fully realised, `t0` >= 2026-11-07 22:00 UTC, set
  by the first run after the fix (4854b4e, run ddb5019). The 11-06 22:00 vintage
  came from the pre-fix run of 11-05. Target 28. Once the history has trimmed
  the first vintages, read with `scripts/cqr_live_check.py` (git snapshots).
- [2026-10-28] product criterion, re-read at 28 (read 2026-12-28, no longer printed):
  `scripts/product_criterion_read.py:count`, imported so the definition lives in
  one place. FM vintages from EXP-041's first (2026-11-11) with all three
  regret blocks complete in `ml/shadow/fm_regret_log.jsonl`. That log is
  durable, so this row has no room figure. (EXP-041's own 14-vintage count,
  read on 2026-12-07, is no longer printed.)
- [2026-11-07] pairing with production: retired 2026-12-14 (EXP-041 read it;
  last at 2d9b45d).

- EXP-047 Stage 2 (target 90): `count_exp047`, over the archive that
  `ml/shadow/update_c2.py` writes.
- EXP-051 (target 90): `count_exp051`, the EXP-047 vintages for which
  `ml/shadow/update_c3.py` also made a live forecast.
- EXP-050 (target 90): `count_exp050`, the EXP-047 vintages with a live `E_wx` forecast
  of `ml/shadow/update_lear.py`.
- EXP-054 (target 90): `count_exp054`, the same for `ml/shadow/update_wm.py`.
- EXP-056 (target 90): `count_exp056`, the EXP-054 vintages for which
  `ml/shadow/update_c3_wm.py` also made a live forecast.

Dates (2026-12-14): "earliest" assumes one new vintage per nightly run (a
backfill can clear several at once, so a read can come sooner); "likely"
divides the vintages still needed by the observed rate, the share of the last 28
days that produced a qualifying FM vintage, applied to every row (production
loses the same nights in the cases seen so far). Both are estimates for the
queue, never a gate; the count is what triggers a read.

`calibration_history` keeps the 30 newest vintage days (`MAX_HISTORY_DAYS`).
The "room" column is how many more vintage days the history can add before the
oldest counted vintage drops out; at 0, read it before the next nightly run.

CLI:
    .venv/bin/python scripts/vintage_counts.py
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import date, timedelta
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


def rate(dates: list[str], window: int = 28) -> float | None:
    """Share of the last `window` days, ending at the latest date, with a vintage."""
    if not dates:
        return None
    end = date.fromisoformat(max(dates))
    start = end - timedelta(days=window - 1)
    return sum(start <= date.fromisoformat(d) <= end for d in set(dates)) / window


def eta(n, target: int, run_day: date, r: float | None) -> str:
    if not isinstance(n, int):
        return "-"
    if n >= target:
        return "due now"
    k = target - n
    earliest = run_day + timedelta(days=k)
    if not r:
        return f"earliest {earliest:%m-%d}"
    return f"earliest {earliest:%m-%d}, likely {run_day + timedelta(days=math.ceil(round(k / r, 9))):%m-%d}"


def _pcr():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "product_criterion_read", Path(__file__).resolve().parent / "product_criterion_read.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fm_vintage_dates() -> list[str]:
    try:
        mod = _pcr()
        return [mod.utc(v[mod.BLOCKS[0]]["t0_utc"]).date().isoformat()
                for v in mod.qualifying(mod.load(mod.LOG))]
    except SystemExit:
        return []


def count_product_criterion(log: str | None = None) -> int | str:
    try:
        mod = _pcr()
        return mod.count(log) if log else mod.count()
    except SystemExit as e:  # a bad log row must not hide the other counts
        return f"error: {e}"


def exp047_vintages(archive: str | Path = "ml/shadow/exp047_live") -> list[str]:
    """File names of EXP-047 Stage 2's vintages. t0 is 23:00 in Amsterdam (a held-back t0 is
    not), the forecast was made before t0 (so live; the archive is write-once),
    B, C and C_all are finite for 72 hours, and all 72 prices are realised.
    Reads no error."""
    import pandas as pd
    archive = Path(archive)
    if not (archive / "realised_hours.csv").exists():
        return []
    known = set(pd.to_datetime(pd.read_csv(archive / "realised_hours.csv")["timestamp_utc"], utc=True))
    names = []
    for path in sorted(archive.glob("*Z.parquet")):
        try:
            d = pd.read_parquet(path)
        except Exception as e:  # one bad file must not hide the other counts
            print(f"unreadable: {path}: {e}")
            continue
        t0 = pd.Timestamp(d.attrs["t0"])
        future = d[d["h"] >= 1]
        bands = [f"{a}_{b}" for a in ("B", "C", "C_all") for b in ("p10", "p50", "p90")]
        if (t0.tz_convert("Europe/Amsterdam").hour == 23
                and pd.Timestamp(d.attrs["made_at"]) < t0 and len(future) == HOURS
                and bool(future[bands].notna().all().all())
                and set(future["timestamp_utc"]) <= known):
            names.append(path.name)
    return names


def count_exp047(archive: str | Path = "ml/shadow/exp047_live") -> int:
    return len(exp047_vintages(archive))


def live_vintages(archive: str | Path, exp047: str | Path, arm: str) -> list[str]:
    """File names of the EXP-047 vintages with a finite forecast of the arm for 72 hours,
    made before t0 from the inputs file C_all has. Reads no error."""
    import hashlib

    import pandas as pd
    names = []
    for name in exp047_vintages(exp047):
        path = Path(archive) / name
        inputs = Path(exp047) / name.replace(".parquet", ".inputs.enc")
        if not path.exists() or not inputs.exists():
            continue
        try:
            d = pd.read_parquet(path)
        except Exception as e:  # one bad file must not hide the other counts
            print(f"unreadable: {path}: {e}")
            continue
        if (pd.Timestamp(d.attrs["made_at"]) < pd.Timestamp(d.attrs["t0"]) and len(d) == HOURS
                and d.attrs["inputs_sha256"] == hashlib.sha256(inputs.read_bytes()).hexdigest()
                and bool(d[[f"{arm}_{b}" for b in ("p10", "p50", "p90")]].notna().all().all())):
            names.append(name)
    return names


def count_exp051(archive: str | Path = "ml/shadow/exp051_live",
                 exp047: str | Path = "ml/shadow/exp047_live") -> int:
    return len(live_vintages(archive, exp047, "T_all"))


def count_exp050(archive: str | Path = "ml/shadow/exp050_live",
                 exp047: str | Path = "ml/shadow/exp047_live") -> int:
    """EXP-047 vintages with a finite E_wx of 72 hours, made before t0. Reads no error."""
    import pandas as pd
    n = 0
    for name in exp047_vintages(exp047):
        path = Path(archive) / name
        if not path.exists():
            continue
        try:
            d = pd.read_parquet(path)
        except Exception as e:  # one bad file must not hide the other counts
            print(f"unreadable: {path}: {e}")
            continue
        n += (pd.Timestamp(d.attrs["made_at"]) < pd.Timestamp(d.attrs["t0"]) and len(d) == HOURS
              and bool(d["E_wx"].notna().all()))
    return n


def count_exp054(archive: str | Path = "ml/shadow/exp054_live",
                 exp047: str | Path = "ml/shadow/exp047_live") -> int:
    return len(live_vintages(archive, exp047, "WM"))


def count_exp056(archive: str | Path = "ml/shadow/exp056_live", exp054: str | Path = "ml/shadow/exp054_live",
                 exp047: str | Path = "ml/shadow/exp047_live") -> int:
    """EXP-054 vintages with a live T_WM forecast from the added inputs WM has now."""
    import hashlib

    import pandas as pd
    n = 0
    for name in set(live_vintages(archive, exp047, "T_WM")) & set(live_vintages(exp054, exp047, "WM")):
        added = Path(exp054) / name.replace(".parquet", ".inputs.enc")
        n += (added.exists() and pd.read_parquet(Path(archive) / name).attrs["added_inputs_sha256"]
              == hashlib.sha256(added.read_bytes()).hexdigest())
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--shadow-state", default="ml/models/shadow/shadow_state.json")
    ap.add_argument("--eval-log", default="ml/shadow/eval_log.jsonl")
    a = ap.parse_args()

    shadow = json.loads(Path(a.shadow_state).read_text())
    prod = shadow["calibration_history"]
    eval_days = sorted({json.loads(l)["date"] for l in Path(a.eval_log).read_text().splitlines()
                        if l.strip()})

    # (entry, count, room, target) per open read.
    rows: list[tuple] = [("EXP-047 Stage 2", count_exp047(), "archive", 90),
                         ("EXP-051", count_exp051(), "archive", 90),
                         ("EXP-050", count_exp050(), "archive", 90),
                         ("EXP-054", count_exp054(), "archive", 90),
                         ("EXP-056", count_exp056(), "archive", 90)]
    run_day = date.fromisoformat(str(shadow.get("last_run_utc") or date.today().isoformat())[:10])
    r = rate(fm_vintage_dates())
    print(f"State as of shadow run {shadow.get('last_run_utc', '?')}, last t0 {shadow.get('last_t0', '?')}")
    print(f"eval_log: {len(eval_days)} days ({eval_days[0] if eval_days else '-'} .. "
          f"{eval_days[-1] if eval_days else '-'}), h1-24 only, not vintages")
    if not rows:
        print("\nNo open read waits on a vintage count.")
        return
    print()
    print("| Entry | Fully realised vintages | Room in history | Read date (estimate) |")
    print("|---|---|---|---|")
    for name, n, rm, target in rows:
        flag = " (read before the next run)" if rm == 0 else ""
        if name.startswith("[2026-11-06]") and rm == "git":
            flag = "n/a: counted from git snapshots (scripts/cqr_live_check.py)"
        if rm == "log":
            flag = "n/a: counted from the durable regret log (scripts/product_criterion_read.py)"
        if rm == "archive":
            flag = "n/a: kept for good"
        cell = flag if rm in ("git", "log", "archive") else f"{'-' if rm is None else rm}{flag}"
        print(f"| {name} | {n} of {target} | {cell} | {eta(n, target, run_day, r)} |")
    if r:
        print(f"\nObserved rate: {r:.2f} qualifying FM vintages per day over the last 28 days, used for every row.")


if __name__ == "__main__":
    main()
