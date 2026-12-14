"""Tests for scripts/vintage_counts.py: what counts as a fully realised vintage."""

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "vintage_counts", Path(__file__).resolve().parents[1] / "scripts" / "vintage_counts.py")
vc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vc)


def vintage(day: str, hours: int = 72, realized=1.0, **extra) -> list[dict]:
    t0 = datetime.fromisoformat(f"{day}T22:00:00+00:00")
    return [{"eval_day": day, "t0_utc": t0.isoformat(),
             "timestamp_utc": (t0 + timedelta(hours=h + 1)).astimezone(timezone.utc).isoformat(),
             "realized": realized, **extra} for h in range(hours)]


def test_partial_and_unrealised_vintages_do_not_count():
    hist = vintage("2026-11-01") + vintage("2026-11-02", hours=48) + vintage("2026-11-03", realized=None)
    assert list(vc.realised_vintages(hist)) == ["2026-11-01"]


def test_duplicate_rows_keep_the_last_and_do_not_inflate():
    hist = vintage("2026-11-01") + vintage("2026-11-01", realized=None)
    assert vc.realised_vintages(hist) == {}


def test_t0_cutoff_and_room():
    hist = vintage("2026-10-29") + vintage("2026-10-30") + vintage("2026-10-31")
    n, room = vc.count_t0_since(hist, "2026-10-30")
    assert n == 2
    assert room == vc.MAX_HISTORY_DAYS - 2


def test_read_date_estimates():
    from datetime import date
    d = date(2026, 12, 14)
    assert vc.eta(22, 28, d, 0.5) == "earliest 12-20, likely 12-26"
    assert vc.eta(28, 28, d, 0.5) == "due now"
    assert vc.eta(26, 28, d, None) == "earliest 12-16"
    assert vc.eta("error: x", 28, d, 0.5) == "-"
    assert vc.eta(11, 28, d, 17 / 28).endswith("likely 01-11")  # float ceil must not add a day


def test_rate_counts_distinct_days_in_window():
    dates = ["2026-12-01", "2026-12-01", "2026-12-10", "2026-11-01"]  # 11-01 outside 28 days
    assert vc.rate(dates) == 2 / 28
    assert vc.rate([]) is None


def test_empty_history_has_no_room_figure():
    assert vc.count_t0_since([], "2026-10-30") == (0, None)
