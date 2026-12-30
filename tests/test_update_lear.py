"""Tests for ml/shadow/update_lear.py: the live LEAR arms (EXP-050). Regressions and EDH files stubbed."""
import hashlib
import json
import subprocess

import numpy as np
import pandas as pd
import pytest

from ml.data import asof
from ml.shadow import lear, lear_arms
from ml.shadow import update_c2 as c2
from ml.shadow import update_lear as ul
from ml.shadow.update_shadow import SHADOW_STATE_FILENAME
from scripts import vintage_counts as vc
from tests.test_output_formats import undocumented
from tests.test_update_c2 import DAY, T0, hours, keys, night  # noqa: F401 - fixtures
from tests.test_update_c3 import SCRIPT, run_block

FIRST = pd.Timestamp("2025-12-01", tz="UTC")


def prices(end, start="2024-06-01"):
    ix = pd.date_range(pd.Timestamp(start, tz="UTC"), end, freq="h")
    return pd.Series(80 + np.random.default_rng(1).normal(0, 20, len(ix)), index=ix)


@pytest.fixture
def arm(tmp_path, monkeypatch):
    smard = tmp_path / "smard.parquet"
    prices(T0 - 100 * DAY).to_frame("price_eur_mwh").to_parquet(smard)
    monkeypatch.setattr(ul, "SMARD_SHA256", hashlib.sha256(smard.read_bytes()).hexdigest())
    monkeypatch.setattr(lear, "fit_predict", lambda x, y, new: float(new[:3].mean()))
    monkeypatch.setattr(asof, "commit_times", lambda d: {})

    def run(t0=T0, now=None, files=None, price_end=None):
        ix = pd.date_range(FIRST, t0 + 5 * DAY, freq="h")
        rng = np.random.default_rng(2)
        default = [(FIRST, "a.json", pd.Series(rng.normal(5, 1, len(ix)), index=ix))]
        monkeypatch.setattr(asof, "parse_files", lambda d, cols, available: dict.fromkeys(cols, files or default))
        path = tmp_path / "history.parquet"
        prices(price_end or t0, "2025-09-28").to_frame("price_eur_mwh").to_parquet(path)
        (tmp_path / SHADOW_STATE_FILENAME).write_text(json.dumps({"last_t0": t0.isoformat()}))
        rc = ul.run_lear_update(tmp_path, path, tmp_path, tmp_path / "lear", smard, now or t0 - hours(17))
        return rc, c2.archive_path(tmp_path / "lear", t0)
    run.archive, run.smard = tmp_path / "lear", smard
    return run


def test_archives_both_arms(arm):
    rc, path = arm()
    d = pd.read_parquet(path)
    assert rc == 0 and tuple(d.columns) == ul.COLUMNS and d["h"].tolist() == list(range(1, 73))
    assert d["timestamp_utc"].iloc[0] == T0 + hours(1) and np.isfinite(d[list(ul.ARMS)]).all().all()
    assert d.attrs["weather_days"] == len(pd.date_range(ul.FIRST_ORIGIN, "2026-12-29"))
    assert not undocumented(d.attrs)


def test_weather_is_what_was_known_at_each_origins_own_tau(monkeypatch):
    origin = pd.Timestamp("2026-06-10")
    tau = c2.tau_of(ul.t0_of(origin))
    ix = pd.date_range("2026-05-01", "2026-06-20", freq="h", tz="UTC")
    files = [(tau - 30 * DAY, "old", pd.Series(1.0, index=ix)), (tau, "on time", pd.Series(2.0, index=ix)),
             (tau + hours(1), "late", pd.Series(3.0, index=ix))]
    monkeypatch.setattr(asof, "commit_times", lambda d: {})
    monkeypatch.setattr(asof, "parse_files", lambda d, cols, available: dict.fromkeys(cols, files))
    got, newest = ul.weather_history(None, origin + lear_arms.day(1))
    assert set(newest.values()) == {"late"}
    assert set(ul.weather_history(None, origin)[1].values()) == {"on time"}
    assert (got[origin - lear_arms.day(1)] == 1).all() and (got[origin] == 2).all()
    assert (got[origin + lear_arms.day(1)] == 3).all() and got[origin].shape == (3, 72)


def test_a_rerun_never_replaces_the_first_run(arm):
    before = arm()[1].read_bytes()
    assert arm(now=T0 - hours(10)) == (0, c2.archive_path(arm.archive, T0))
    assert arm()[1].read_bytes() == before


def test_missing_inputs_leave_hours_empty(arm):
    ix = pd.date_range(FIRST, T0 + hours(40), freq="h")            # weather stops in day 2
    rc, path = arm(files=[(FIRST, "a.json", pd.Series(np.arange(len(ix), dtype=float), index=ix))])
    d = pd.read_parquet(path)
    assert rc == 3 and d["E_px"].notna().all() and d["E_wx"].notna().sum() == 24
    path.unlink()
    rc, path = arm(price_end=T0 - hours(3))                        # last day's prices incomplete
    assert rc == 3 and pd.read_parquet(path)[list(ul.ARMS)].isna().all().all()


def test_too_little_weather_history_stops_the_step(arm):
    ix = pd.date_range(FIRST, T0 + 5 * DAY, freq="h")
    late = [(T0 - 40 * DAY, "a.json", pd.Series(np.arange(len(ix), dtype=float), index=ix))]   # as after a shallow clone
    with pytest.raises(ValueError, match="complete weather on only"):
        arm(files=late)
    assert not list(arm.archive.glob("*"))


def test_the_short_spring_night_is_no_fault(arm):
    t0 = pd.Timestamp("2026-03-27T22:00Z")
    rc, path = arm(t0)
    assert rc == 0 and pd.read_parquet(path)["E_wx"].notna().sum() == 71


def test_refuses_another_price_file_and_an_early_run(arm):
    with pytest.raises(ValueError, match="before tau"):
        arm(now=T0 - hours(40))
    arm.smard.write_bytes(arm.smard.read_bytes() + b"x")
    with pytest.raises(ValueError, match="SMARD"):
        arm()
    assert not list(arm.archive.glob("*"))


def test_count(night, tmp_path):  # noqa: F811
    (tmp_path / "lear").mkdir()
    for i in range(8):
        t0 = T0 + i * DAY
        night(t0)
        d = pd.DataFrame({"h": range(1, 73), "E_px": np.nan, "E_wx": 1.0})
        if i == 2:
            d.loc[5, "E_wx"] = np.nan
        d.attrs = {"t0": t0.isoformat(), "made_at": (t0 + hours(1 if i == 3 else -17)).isoformat()}
        if i != 1:                                            # one lost, one with a hole, one too late
            d.to_parquet(c2.archive_path(tmp_path / "lear", t0))
    assert vc.count_exp047(night.archive) == 5
    assert vc.count_exp050(tmp_path / "lear", night.archive) == 2


@pytest.mark.parametrize("shadow_rc,rc,marker", [
    ("0", "0", ""), ("0", "3", " [ALARM: LEAR forecast incomplete]"), ("0", "", " [ALARM: LEAR arms failed exit skipped]"),
    ("0", "124", " [ALARM: LEAR arms failed exit 124]"), ("1", "", "")])
def test_the_alarm(shadow_rc, rc, marker):
    block = SCRIPT[SCRIPT.index('LEAR_MARKER=""'):SCRIPT.index('SMOKE_MARKER=""')]
    out = subprocess.run(["bash", "-euc", f'SHADOW_UPDATE_RC={shadow_rc}; LEAR_RC={rc}\n{block}\nprintf %s "$LEAR_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == marker and "${LEAR_MARKER}" in SCRIPT


def test_the_step_runs_under_a_limit_whatever_chronos2_did(tmp_path):
    before = ('DATAHUB_DIR=/edh; C2_RC=1\npython() { echo "arm $* threads=$OMP_NUM_THREADS"; return 5; }\n'
              'timeout() { echo "limit $1 $2 $3"; shift 3; "$@"; }\n')
    out = run_block(tmp_path, 'echo "Running LEAR arms', "\n        fi", before).stdout
    assert "arm -m ml.shadow.update_lear --data-dir /edh/data threads=1" in out
    assert "limit -k 30 300" in out and "LEAR arms exit 5" in out


def test_the_forecasts_are_staged_and_nothing_else(tmp_path):
    live = tmp_path / "ml/shadow/exp050_live"
    live.mkdir(parents=True)
    for name in ("a_Z.parquet", "b_Z.parquet.unreadable", "x.tmp"):
        (live / name).write_text("x")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    run_block(tmp_path, "for LEAR_FILE in", "\ndone")
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=tmp_path, capture_output=True, text=True)
    assert staged.stdout.split() == ["ml/shadow/exp050_live/a_Z.parquet"]
