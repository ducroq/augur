"""Tests for ml/shadow/update_c3_wm.py: the live combined arm (EXP-056). Model and EDH files stubbed."""

import subprocess

import numpy as np
import pandas as pd
import pytest

from ml.shadow import update_c2 as c2
from ml.shadow import update_c3 as c3
from ml.shadow import update_c3_wm as step
from ml.shadow import update_wm as wm
from scripts import vintage_counts as vc
from tests.test_output_formats import undocumented
from tests.test_update_c2 import DAY, REPO, T0, hours, keys, night  # noqa: F401 - fixtures
from tests.test_update_c3 import SCRIPT, run_block, stub
from tests.test_update_wm import stub as wm_stub, tables


@pytest.fixture
def both(night, tmp_path):  # noqa: F811
    """run(t0) plays the Chronos-2 and the regional step; returns what WM's model got."""
    def run(t0=T0):
        got = {}
        night(t0)
        wm.run_wm_update(tmp_path, tmp_path, night.archive, tmp_path / "wm",
                         lambda items: got.update(items[0]) or wm_stub(items), lambda d, tau: tables(t0), t0 - hours(17))
        return got
    run.base, run.archive = night.archive, tmp_path / "wm"
    return run


@pytest.fixture
def arm(both, tmp_path):
    def run(t0=T0, fn=stub, now=None):
        rc = step.run_c3_wm_update(tmp_path, both.base, both.archive, tmp_path / "c3wm", fn, now or t0 - hours(17))
        return rc, c2.archive_path(tmp_path / "c3wm", t0)
    run.archive = tmp_path / "c3wm"
    return run


def test_the_input_is_exactly_what_wm_got(both, arm):
    want, got = both(), {}
    arm(fn=lambda item: got.update(item) or stub(item))
    np.testing.assert_array_equal(got["target"], want["target"])
    for part in ("past_covariates", "future_covariates"):
        assert list(got[part]) == list(want[part])
        for name, values in want[part].items():
            np.testing.assert_array_equal(got[part][name], values, err_msg=name)
            assert got[part][name].dtype == values.dtype


def test_archives_forecasts_only_and_never_twice(both, arm):
    both()
    rc, path = arm()
    d = pd.read_parquet(path)
    assert rc == 0 and tuple(d.columns) == step.COLUMNS and d["h"].tolist() == list(range(1, 73))
    assert d["timestamp_utc"].iloc[0] == T0 + hours(1)
    assert d.iloc[0][list(step.FORECASTS)].tolist() == [-4.0, 1.0, 6.0]    # sorted, step 0 dropped
    assert d.attrs["models"]["T_WM"][1] == c3.C3_REVISION
    assert not undocumented(d.attrs) and not undocumented(d.columns)
    before = path.read_bytes()
    assert arm(fn=lambda item: stub(item) + 1)[0] == 0 and path.read_bytes() == before


def test_missing_or_changed_inputs_and_a_bad_forecast_write_nothing(both, arm):
    both()
    with pytest.raises(ValueError, match="non-finite"):
        arm(fn=lambda item: np.full((c2.STEPS, 3), np.nan))
    for archive, match in ((both.archive, "no regional archive"), (both.base, "no Chronos-2 archive")):
        path = c2.archive_path(archive, T0)
        path.rename(archive / "away")
        with pytest.raises(ValueError, match=match):
            arm()
        (archive / "away").rename(path)
    inputs = c2.inputs_path(c2.archive_path(both.base, T0))
    inputs.write_text(inputs.read_text() + "\n")
    with pytest.raises(ValueError, match="another version"):
        arm()
    assert not list(arm.archive.glob("*"))


def test_calibration_and_count(both, arm):
    for i in range(8):
        both(T0 + i * DAY)
        if i != 1:                                            # one lost night
            arm(T0 + i * DAY, now=T0 + DAY * i + hours(1) if i == 2 else None)   # one made too late
    cqr = pd.read_parquet(c2.archive_path(arm.archive, T0 + 7 * DAY)).attrs["cqr"]["T_WM"]
    assert cqr["n_calib_days"] >= 3 and cqr["q"] != 0

    def count():
        return vc.count_exp056(arm.archive, both.archive, both.base)
    assert vc.count_exp054(both.archive, both.base) == 5 and count() == 3
    c2.inputs_path(c2.archive_path(both.archive, T0)).write_text("rebuilt")
    assert count() == 2
    c2.archive_path(both.archive, T0 + 3 * DAY).unlink()      # no WM vintage, so none here
    assert count() == 1


@pytest.mark.parametrize("wm_rc,runs", [("0", True), ("3", True), ("4", True), ("1", False), ("124", False)])
def test_the_step_runs_after_the_regional_one_in_its_own_environment(tmp_path, wm_rc, runs):
    python = tmp_path / "local/venv-chronos3/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/bash\necho "arm $* offline=$HF_HUB_OFFLINE"\nexit 5\n')
    python.chmod(0o755)
    before = (f'AUGUR_DIR={tmp_path}; C2_RC=0; DATAHUB_DIR=/edh\npython() {{ return {wm_rc}; }}\n'
              'timeout() { echo "limit $1 $2 $3"; shift 3; "$@"; }\n')
    out = run_block(tmp_path, 'case "$C2_RC" in 0|3|4)', "\n        esac", before).stdout
    assert ("arm -m ml.shadow.update_c3_wm offline=1" in out) is runs
    assert out.count("limit -k 30 300") == 2 + runs and ("combined arm exit 5" in out) is runs


def test_only_the_forecasts_are_staged(tmp_path):
    live = tmp_path / "ml/shadow/exp056_live"
    live.mkdir(parents=True)
    for name in ("a_Z.parquet", "b_Z.parquet.unreadable", "x.tmp"):
        (live / name).write_text("x")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    run_block(tmp_path, "for C3_WM_FILE in", "\ndone")
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=tmp_path, capture_output=True, text=True)
    assert staged.stdout.split() == ["ml/shadow/exp056_live/a_Z.parquet"]
    ignored = subprocess.run(["git", "check-ignore", "-q", "ml/shadow/exp056_live/2027-01-01T22Z.parquet"], cwd=REPO)
    assert ignored.returncode == 1


@pytest.mark.parametrize("wm_rc,rc,want", [
    ("0", "0", ""), ("3", "0", ""), ("4", "1", " [ALARM: combined arm failed exit 1]"),
    ("0", "", " [ALARM: combined arm failed exit skipped]"), ("1", "", ""), ("", "", "")])
def test_the_alarm(wm_rc, rc, want):
    block = SCRIPT[SCRIPT.index('C3_WM_MARKER=""'):SCRIPT.index('# EXP-050. A skipped')]
    out = subprocess.run(["bash", "-euc", f'WM_RC={wm_rc}; C3_WM_RC={rc}\n{block}\nprintf %s "$C3_WM_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == want and "${C3_WM_MARKER}" in SCRIPT


def test_converts_to_the_common_layout(both, arm):
    from scripts.archive_to_hubverse import to_hubverse
    both()
    rows = to_hubverse(pd.read_parquet(arm()[1]))
    assert len(rows) == 3 * 72 and set(rows["model_id"]) == {"augur-chronos_3_small_regional"}
    regional = to_hubverse(pd.read_parquet(c2.archive_path(both.archive, T0)))
    assert len(regional) == 3 * 72 and set(regional["model_id"]) == {"augur-chronos_2_regional"}
