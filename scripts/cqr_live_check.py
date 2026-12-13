"""CQR live check, pre-committed in docs/hypothesis-log.md [2026-11-06]. Runs on situla.

Rebuilds the vintages from every committed shadow_state.json after the fix
(4854b4e), because calibration_history keeps only 30 vintage days and has
trimmed the first ones. The population is the vintages a post-fix run produced
(a snapshot's last_t0), fully realised over all 72 hours; the first 28 by t0
are read. "The first vintage is the first run after deploy": that run
(ddb5019) set t0 2026-11-07 22:00 UTC. The 2026-11-06 22:00 vintage came from
the pre-fix run of 2026-11-05 (q = 0.0) and is excluded.

Coverage is pooled over rows on the delivered p10/p90. The Position holds iff
band coverage is within 0.75-0.85 and q < 1 on at most 2 of the 28 vintages.
"""

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = "ml/models/shadow/shadow_state.json"
BASE = "4854b4e"
FIRST_POST_FIX_T0 = datetime(2026, 11, 7, 22, tzinfo=UTC)  # run ddb5019; floor, belt and braces
TARGET = 28
HORIZONS = 72


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def snapshot_commits(rev):
    return git("log", "--reverse", "--format=%H", f"{BASE}..{rev}", "--", STATE_PATH).splitlines()


def read_snapshot(commit):
    return json.loads(git("show", f"{commit}:{STATE_PATH}"))


def utc(value):
    return datetime.fromisoformat(value).astimezone(UTC)


def merge_snapshots(snapshots):
    """Merge oldest to newest, retaining the latest row and q for each key."""
    rows_by_vintage = {}
    q_by_t0 = {}
    for state in snapshots:
        for row in state.get("calibration_history", []):
            t0 = utc(row["t0_utc"])
            rows_by_vintage.setdefault(t0, {})[utc(row["timestamp_utc"])] = row
        if state.get("last_t0") is not None:
            q_by_t0[utc(state["last_t0"])] = state.get("last_cqr_q")
    return rows_by_vintage, q_by_t0


def select_vintages(rows_by_vintage, produced_t0s):
    """Fully realised vintages that a post-fix run produced (t0 in produced_t0s)."""
    return {
        t0: list(rows.values())
        for t0, rows in sorted(rows_by_vintage.items())
        if t0 in produced_t0s
        and t0 >= FIRST_POST_FIX_T0
        and len(rows) == HORIZONS
        and all(row["realized"] is not None for row in rows.values())
    }


def metrics(rows):
    if not rows:
        return dict(band=None, lower=None, upper=None, median_width=None, row_count=0)
    lower = [row["realized"] >= row["p10"] for row in rows]
    upper = [row["realized"] <= row["p90"] for row in rows]
    return {
        "band": sum(lo and hi for lo, hi in zip(lower, upper)) / len(rows),
        "lower": sum(lower) / len(rows),
        "upper": sum(upper) / len(rows),
        "median_width": median(row["p90"] - row["p10"] for row in rows),
        "row_count": len(rows),
    }


def verdict(band, qs):
    if len(qs) < TARGET or None in qs:
        return None

    low_q = sum(q < 1 for q in qs)
    failures = []
    if not 0.75 <= band <= 0.85:
        failures.append("band coverage outside [0.75, 0.85]")
    if low_q > 2:
        failures.append(f"q < 1 on {low_q} vintages (maximum 2)")
    if not failures:
        return "Position HOLDS"
    result = "Position FAILS: " + ", ".join(failures)
    if band < 0.75 and low_q <= 2:
        result += "\nAlternative 2 signal (window lag)"
    return result


def summarize(rows_by_vintage, q_by_t0):
    eligible = select_vintages(rows_by_vintage, set(q_by_t0))
    selected = list(eligible.items())[:TARGET]
    vintages = [
        {"t0": t0.isoformat(), "coverage": metrics(rows)["band"], "q": q_by_t0.get(t0)}
        for t0, rows in selected
    ]
    qs = [entry["q"] for entry in vintages]
    scores = metrics([row for _, rows in selected for row in rows])
    return {
        **scores,
        "eligible_count": len(eligible),
        "selected_t0s": [entry["t0"] for entry in vintages],
        "vintages": vintages,
        "q_below_one_count": sum(q is not None and q < 1 for q in qs),
        "missing_q": [entry["t0"] for entry in vintages if entry["q"] is None],
        "verdict": verdict(scores["band"], qs),
    }


def print_summary(summary):
    print(f"Fully realised vintages: {summary['eligible_count']} (selected {len(summary['vintages'])}/{TARGET})")
    print(f"Rows: {summary['row_count']}")
    if summary["row_count"]:
        print(f"Coverage: band={summary['band']:.4f} lower={summary['lower']:.4f} upper={summary['upper']:.4f}")
        print(f"Median width: {summary['median_width']:.4f}")
        print(f"q < 1: {summary['q_below_one_count']}")
        print(f"{'t0':25}  {'coverage':>8}  q")
        for entry in summary["vintages"]:
            q = entry["q"]
            q_label = "missing" if q is None else str(q)
            print(f"{entry['t0']:25}  {entry['coverage']:8.4f}  {q_label}")
    if summary["missing_q"]:
        print("Missing q for: " + ", ".join(summary["missing_q"]))
    if summary["eligible_count"] < TARGET:
        print("not yet readable")
    elif summary["missing_q"]:
        print("Verdict withheld because q is missing")
    else:
        print(summary["verdict"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rev", default="HEAD")
    parser.add_argument("--json", type=Path, metavar="PATH")
    args = parser.parse_args()
    rev = git("rev-parse", "--verify", "--end-of-options", f"{args.rev}^{{commit}}").strip()
    commits = snapshot_commits(rev)
    summary = summarize(*merge_snapshots(read_snapshot(commit) for commit in commits))
    summary["snapshot_commit_range"] = {
        "base_exclusive": BASE,
        "rev": rev,
        "first": commits[0] if commits else None,
        "last": commits[-1] if commits else None,
        "count": len(commits),
    }
    print_summary(summary)
    if args.json is not None:
        args.json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
