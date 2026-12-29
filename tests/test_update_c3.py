"""Tests for ml/shadow/update_c3.py: the live Chronos-3 arm (EXP-051). Model stubbed."""

import subprocess

import numpy as np
import pandas as pd
import pytest

from ml.shadow import update_c2 as c2
from ml.shadow import update_c3 as c3
from scripts import vintage_counts as vc
from tests import test_update_c2 as t2
from tests.test_output_formats import undocumented
from tests.test_update_c2 import DAY, REPO, T0, hours, keys, night  # noqa: F401 - fixtures


def stub(item):
    mid = np.arange(c2.STEPS, dtype=float)
    return np.column_stack([mid + 5, mid, mid - 5])          # unsorted on purpose


@pytest.fixture
def arm(night, tmp_path):  # noqa: F811
    def run(t0=T0, fn=stub, now=None):
        rc = c3.run_c3_update(tmp_path, night.archive, tmp_path / "c3", fn, now or t0 - hours(17))
        return rc, c2.archive_path(tmp_path / "c3", t0)
    run.archive = tmp_path / "c3"
    return run


def test_the_input_is_exactly_what_c_all_got(night, arm, monkeypatch):  # noqa: F811
    given, got = {}, {}
    real = t2._stub
    monkeypatch.setattr(t2, "_stub", lambda items: given.update(C_all=items[1]) or real(items))
    night(T0)
    arm(fn=lambda item: got.update(item) or stub(item))
    want = given["C_all"]
    np.testing.assert_array_equal(got["target"], want["target"])
    for part in ("past_covariates", "future_covariates"):
        assert set(got[part]) == set(want[part])
        for name, values in want[part].items():
            np.testing.assert_array_equal(got[part][name], values)
            assert got[part][name].dtype == values.dtype


def test_archives_forecasts_only(night, arm):  # noqa: F811
    night(T0)
    rc, path = arm()
    d = pd.read_parquet(path)
    assert rc == 0 and tuple(d.columns) == c3.COLUMNS and d["h"].tolist() == list(range(1, 73))
    assert d["timestamp_utc"].iloc[0] == T0 + hours(1)
    assert d.iloc[0][list(c3.FORECASTS)].tolist() == [-4.0, 1.0, 6.0]     # sorted, step 0 dropped
    assert d.attrs["models"]["T_all"][1] == c3.C3_REVISION
    assert not undocumented(d.attrs)


def test_a_rerun_never_replaces_the_first_run(night, arm):  # noqa: F811
    night(T0)
    before = arm()[1].read_bytes()
    assert arm(fn=lambda item: stub(item) + 1)[1].read_bytes() == before


def test_no_inputs_or_a_bad_forecast_writes_nothing(night, arm):  # noqa: F811
    night(T0)
    c2.archive_path(night.archive, T0).rename(night.archive / "away")
    with pytest.raises(ValueError, match="no Chronos-2 archive"):
        arm()
    (night.archive / "away").rename(c2.archive_path(night.archive, T0))
    with pytest.raises(ValueError, match="non-finite"):
        arm(fn=lambda item: np.full((c2.STEPS, 3), np.nan))
    assert not list(arm.archive.glob("*"))


def test_calibration_and_count(night, arm):  # noqa: F811
    for i in range(8):
        night(T0 + i * DAY)
        if i != 1:                                            # one lost night
            arm(T0 + i * DAY, now=T0 + DAY * i + hours(1) if i == 2 else None)   # one made too late
    cqr = pd.read_parquet(c2.archive_path(arm.archive, T0 + 7 * DAY)).attrs["cqr"]["T_all"]
    assert cqr["n_calib_days"] >= 3 and cqr["q"] != 0
    assert vc.count_exp047(night.archive) == 5
    assert vc.count_exp051(arm.archive, night.archive) == 3


SCRIPT = (REPO / "scripts/daily_update.sh").read_text()


def test_step_is_nonfatal_stageable_and_after_chronos_2():
    block = SCRIPT[SCRIPT.index("set +e\n\n# Parquet consolidate"):SCRIPT.index("# --- end shadow block")]
    assert block.index("-m ml.shadow.update_c2") < block.index("-m ml.shadow.update_c3")
    path = "ml/shadow/exp051_live/2026-12-29T22Z.parquet"
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 1


@pytest.mark.parametrize("c2_rc,c3_rc,want", [
    ("0", "0", ""), ("3", "0", ""), ("4", "1", " [ALARM: Chronos-3 arm failed exit 1]"),
    ("0", "127", " [ALARM: Chronos-3 arm failed exit 127]"), ("0", "", " [ALARM: Chronos-3 arm failed exit skipped]"),
    ("1", "", ""), ("", "", "")])
def test_marker(c2_rc, c3_rc, want):
    block = SCRIPT[SCRIPT.index('C3_MARKER=""'):SCRIPT.index('SMOKE_MARKER=""')]
    out = subprocess.run(["bash", "-euc", f'C2_RC={c2_rc}; C3_RC={c3_rc}\n{block}\nprintf %s "$C3_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == want
    assert "${C3_MARKER}" in SCRIPT
