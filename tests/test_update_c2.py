"""Tests for ml/shadow/update_c2.py: the live Chronos-2 arms (EXP-047 Stage 2).

The model and the EDH files are stubbed, so these run without torch or keys.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml.data import asof
from ml.shadow import update_c2 as c2
from ml.shadow.update_fm import run_fm_update
from ml.shadow.update_shadow import SHADOW_STATE_FILENAME
from scripts import vintage_counts as vc

REPO = Path(__file__).resolve().parents[1]
T0 = pd.Timestamp("2026-12-28T22:00:00Z")   # 23:00 in Amsterdam
TAU = pd.Timestamp("2026-12-27T23:00:00Z")
DAY = pd.Timedelta(days=1)


def hours(n):
    return pd.Timedelta(n, unit="h")


def _parquet(end, days=70):
    idx = pd.date_range(end - days * DAY, end, freq="h")
    return pd.DataFrame({"price_eur_mwh": 80 + 30 * np.sin(np.arange(len(idx)) * np.pi / 12),
                         "price_is_entsoe": 1.0}, index=idx)


def _stub(items):
    """Unsorted on purpose; C is 100 + step, C_all 200 + step."""
    mid = np.arange(c2.STEPS, dtype=float)
    return np.stack([np.column_stack([k + mid + 5, k + mid, k + mid - 5]) for k in (100, 200)])


def _bolt(context, length):
    mid = np.arange(length, dtype=float)
    return np.column_stack([mid - 1, mid, mid + 1])


@pytest.fixture
def night(tmp_path, monkeypatch):
    """run(t0) plays one night; the late weather file arrives after tau."""
    def files(t0):
        idx = pd.date_range(t0 - 60 * DAY, t0 + 5 * DAY, freq="h")
        tau = c2.tau_of(t0)
        return [(tau - hours(4), "known.json", pd.Series(1.0, index=idx)),
                (tau + hours(1), "late.json", pd.Series(99.0, index=idx))]
    current = {}
    monkeypatch.setattr(asof, "commit_times", lambda d: {})
    monkeypatch.setattr(asof, "parse_files",
                        lambda d, cols, av: {c: current["files"] for c in cols})

    def run(t0, advance=1, bolt=True, end=None, weather=None):
        current["files"] = files(t0) if weather is None else weather
        path = tmp_path / "history.parquet"
        _parquet(end or t0).to_parquet(path)
        (tmp_path / SHADOW_STATE_FILENAME).write_text(
            json.dumps({"last_t0": t0.isoformat(), "t0_advance_days": advance}))
        if bolt:
            run_fm_update(path, tmp_path, tmp_path / "fm.json", _bolt)
        rc = c2.run_c2_update(tmp_path, path, tmp_path, tmp_path / "live", _stub)
        return rc, c2.archive_path(tmp_path / "live", t0)
    run.archive = tmp_path / "live"
    return run


def test_tau_is_2300_utc_on_the_day_before():
    assert c2.tau_of(T0) == TAU


def test_archives_inputs_all_arms_and_metadata(night):
    rc, path = night(T0)
    assert rc == 0
    d = pd.read_parquet(path)
    future = d[d["h"] >= 1]
    assert len(future) == 72 and future["timestamp_utc"].iloc[0] == T0 + hours(1)
    assert future["C_p50"].tolist() == [100.0 + h for h in range(1, 73)]
    assert (future["C_all_p10"] < future["C_all_p90"]).all()         # sorted
    assert future["B_p50"].tolist() == [float(h) for h in range(1, 73)]
    assert d.loc[d["h"] < 0, "context_price"].notna().all()
    assert d.loc[d["h"] >= 0, "context_price"].isna().all()          # no t0 price
    assert d.attrs["tau"] == TAU.isoformat() and d.attrs["t0_advance_days"] == 1
    assert d.attrs["models"]["C"][1] == c2.C2_REVISION


def test_weather_that_arrived_after_tau_is_not_used(night):
    d = pd.read_parquet(night(T0)[1])
    assert (d[c2.WEATHER] == 1.0).all().all()
    assert set(d.attrs["weather_newest_file"].values()) == {"known.json"}


def test_empty_weather_still_archives_but_says_so(night):
    rc, path = night(T0, weather=[])
    assert rc == c2.EXIT_NO_WEATHER and path.exists()
    assert pd.read_parquet(path)[c2.WEATHER].isna().all().all()


def test_a_rerun_never_replaces_the_first_run(night):
    before = night(T0)[1].read_bytes()
    rc, path = night(T0, advance=0, weather=[])
    assert rc == 0 and path.read_bytes() == before


def test_bad_forecast_writes_no_vintage(night, monkeypatch):
    monkeypatch.setitem(globals(), "_stub", lambda items: np.full((2, c2.STEPS, 3), np.nan))
    with pytest.raises(ValueError, match="non-finite"):
        night(T0)
    assert not list(night.archive.glob("*Z.parquet"))


def test_realised_hours_accumulate_and_keep_their_first_value(tmp_path):
    p = pd.Series(1.0, index=pd.date_range(T0, periods=4, freq="h"))
    c2.update_realised(tmp_path, p, T0)
    later = pd.Series(2.0, index=pd.date_range(T0, periods=6, freq="h"))
    out = c2.update_realised(tmp_path, later, T0)
    assert out.tolist() == [1.0, 1.0, 1.0, 2.0, 2.0]
    assert c2.read_realised(tmp_path).equals(out.rename(None))


def test_vintages_calibrate_and_count(night):
    for i in range(8):
        night(T0 + i * DAY)
    last = pd.read_parquet(c2.archive_path(night.archive, T0 + 7 * DAY)).attrs["cqr"]
    assert last["C"]["n_calib_days"] >= 3 and last["C"]["q"] != 0
    # Realised up to t0 of the last night: the first five have all 72 hours.
    assert vc.count_exp047(night.archive) == 5


def test_count_needs_bolt_and_a_first_run(night):
    night(T0, bolt=False)
    night(T0 + DAY, advance=0)
    night(T0 + 2 * DAY)
    night(T0 + 6 * DAY)
    assert vc.count_exp047(night.archive) == 1


def test_daily_job_can_stage_the_archive():
    script = (REPO / "scripts/daily_update.sh").read_text()
    for path in ("ml/shadow/exp047_live/realised.csv", "ml/shadow/exp047_live/2026-12-28T22Z.parquet"):
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 1
    assert "ml/shadow/exp047_live/*Z.parquet" in script


def test_step_is_nonfatal_and_after_the_fm_step():
    script = (REPO / "scripts/daily_update.sh").read_text()
    block = script[script.index("set +e\n\n# Parquet consolidate"):
                   script.index("# --- end shadow block")]
    assert block.index("ml.shadow.update_fm") < block.index("ml.shadow.update_c2")
    assert "timeout -k 30 900 python -m ml.shadow.update_c2" in block


@pytest.mark.parametrize("rc,want", [("0", ""), ("3", " [ALARM: Chronos-2 weather missing]"),
                                     ("124", " [ALARM: Chronos-2 arms failed exit 124]"),
                                     ("", " [ALARM: Chronos-2 arms failed exit skipped]")])
def test_marker(rc, want):
    script = (REPO / "scripts/daily_update.sh").read_text()
    block = script[script.index('C2_MARKER=""'):script.index('SMOKE_MARKER=""')]
    out = subprocess.run(["bash", "-euc", f'SHADOW_UPDATE_RC=0; C2_RC={rc}\n{block}\nprintf %s "$C2_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == want
    assert "${C2_MARKER}" in script


@pytest.mark.parametrize("fm_t0,want", [("a", ""), ("b", " [ALARM: FM forecast t0 behind shadow]"),
                                        (None, " [ALARM: FM forecast t0 behind shadow]")])
def test_fm_t0_check(tmp_path, fm_t0, want):
    data = tmp_path / "static/data"
    data.mkdir(parents=True)
    (data / "augur_forecast_shadow.json").write_text('{"metadata": {"t0": "a"}}')
    if fm_t0:
        (data / "augur_forecast_fm.json").write_text(json.dumps({"metadata": {"t0": fm_t0}}))
    script = (REPO / "scripts/daily_update.sh").read_text()
    block = script[script.index('FM_MARKER=""'):script.index('[ "${FM_REGRET_RC:-0}" -ne 0 ]')]
    out = subprocess.run(["bash", "-euc", f'AUGUR_DIR={tmp_path}; SHADOW_UPDATE_RC=0\n{block}\nprintf %s "$FM_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == want
