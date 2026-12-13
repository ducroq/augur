"""Synthetic snapshot tests for the pre-committed CQR live check."""

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location(
    "cqr_live_check", Path(__file__).resolve().parents[1] / "scripts" / "cqr_live_check.py"
)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

START = datetime(2026, 11, 7, 22, tzinfo=UTC)  # first post-fix run's t0 (ddb5019)


def vintage(t0, hours=72, realized=2):
    return [
        {
            "t0_utc": t0.isoformat(),
            "timestamp_utc": (t0 + timedelta(hours=hour)).isoformat(),
            "eval_day": t0.date().isoformat(),
            "p10": 1,
            "p50": 2,
            "p90": 3,
            "p10_raw": 1.5,
            "p50_raw": 2,
            "p90_raw": 2.5,
            "realized": realized,
        }
        for hour in range(1, hours + 1)
    ]


def test_merge_keeps_older_rows_and_uses_latest_realizations_and_q():
    t0 = START
    second = t0 + timedelta(days=1)
    old = vintage(t0, hours=2, realized=None)
    update = dict(old[0], realized=2)
    snapshots = [
        {"calibration_history": old, "last_t0": t0.isoformat(), "last_cqr_q": 0.2},
        {"calibration_history": [update], "last_t0": t0.isoformat(timespec="microseconds"),
         "last_cqr_q": 1.2},
        {"calibration_history": [update], "last_t0": second.isoformat(), "last_cqr_q": 4},
    ]

    rows, qs = check.merge_snapshots(snapshots)

    assert list(rows[t0].values()) == [update, old[1]]
    assert qs == {t0: 1.2, second: 4}


def test_selection_requires_a_post_fix_run_and_exactly_72_distinct_realised_rows():
    t0 = START
    short = vintage(t0 + timedelta(days=1), hours=71)
    unrealised = vintage(t0 + timedelta(days=2))
    unrealised[-1]["realized"] = None
    snapshots = [{"calibration_history": [
        *vintage(t0 - timedelta(seconds=1)),
        *vintage(t0),
        *short, short[-1],
        *unrealised,
        *vintage(t0 + timedelta(days=3), hours=73),
    ]}]

    rows, _ = check.merge_snapshots(snapshots)
    # Every vintage but the one a pre-fix run made (t0 - 1s) has a producing run.
    produced = {t0 + timedelta(days=d) for d in range(4)}

    assert list(check.select_vintages(rows, produced)) == [t0]


def test_vintage_without_a_post_fix_run_is_excluded_from_summary():
    """The 2026-11-06 22:00 case: realised rows, but made by the pre-fix run."""
    pre_fix = START - timedelta(days=1)
    snapshots = [{"calibration_history": vintage(pre_fix) + vintage(START),
                  "last_t0": START.isoformat(), "last_cqr_q": 26.54}]

    summary = check.summarize(*check.merge_snapshots(snapshots))

    assert summary["selected_t0s"] == [START.isoformat()]
    assert summary["missing_q"] == []


def test_fewer_than_target_reports_metrics_without_verdict(capsys):
    t0 = START
    snapshots = [{"calibration_history": vintage(t0), "last_t0": t0.isoformat(),
                  "last_cqr_q": 1}]
    summary = check.summarize(*check.merge_snapshots(snapshots))
    check.print_summary(summary)

    output = capsys.readouterr().out
    assert "selected 1/28" in output
    assert "not yet readable" in output
    assert "Position" not in output
    assert summary["verdict"] is None
    assert summary["row_count"] == 72


def test_metrics_pool_rows_and_use_inclusive_delivered_bands():
    rows = vintage(START, hours=4)
    for row, y in zip(rows, [1, 3, 0, 4]):
        row["realized"] = y

    assert check.metrics(rows) == {
        "band": 0.5, "lower": 0.75, "upper": 0.75, "median_width": 2, "row_count": 4,
    }


@pytest.mark.parametrize("band", [0.75, 0.85])
def test_verdict_accepts_inclusive_boundaries_with_two_low_q(band):
    assert check.verdict(band, [0.9] * 2 + [1] * 26) == "Position HOLDS"


def test_verdict_rejects_three_low_q_and_reports_both_failures():
    qs = [0.9] * 3 + [1] * 25
    assert "q < 1 on 3 vintages" in check.verdict(0.8, qs)
    result = check.verdict(0.74, qs)
    assert "band coverage outside" in result
    assert "q < 1 on 3 vintages" in result
    assert "Alternative 2" not in result


def test_alternative_two_requires_low_coverage_and_stable_q():
    assert "Alternative 2 signal (window lag)" in check.verdict(0.74, [1] * 28)
    assert "Alternative 2" not in check.verdict(0.86, [1] * 28)


def test_missing_q_on_first_28_vintages_withholds_verdict(capsys):
    t0s = [START + timedelta(days=day) for day in range(29)]
    snapshots = [
        {"calibration_history": vintage(t0), "last_t0": t0.isoformat(), "last_cqr_q": q}
        for t0, q in zip(reversed(t0s), [1] * 28 + [None])
    ]
    summary = check.summarize(*check.merge_snapshots(snapshots))
    check.print_summary(summary)

    assert summary["eligible_count"] == 29
    assert summary["selected_t0s"] == [t0.isoformat() for t0 in t0s[:28]]
    assert summary["missing_q"] == [t0s[0].isoformat()]
    assert summary["verdict"] is None
    assert f"Missing q for: {t0s[0].isoformat()}" in capsys.readouterr().out


def test_floor_excludes_a_pre_fix_t0_even_if_a_later_run_reports_it():
    pre_fix = START - timedelta(days=1)
    snapshots = [{"calibration_history": vintage(pre_fix),
                  "last_t0": pre_fix.isoformat(), "last_cqr_q": 0.0}]

    assert check.summarize(*check.merge_snapshots(snapshots))["selected_t0s"] == []
