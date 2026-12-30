"""Tests for ml/shadow/update_wm.py: the live regional arm (EXP-054). Model and EDH files stubbed."""

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml.data import asof, consolidate
from ml.shadow import update_c2 as c2
from ml.shadow import update_wm as wm
from scripts import build_asof_wide as wide
from scripts import exp052_factorial as e52
from scripts import vintage_counts as vc
from tests.test_output_formats import undocumented
from tests.test_update_c2 import DAY, T0, TAU, hours, keys, night  # noqa: F401 - fixtures
from tests.test_update_c3 import SCRIPT, run_block

POINTS = sum(e52.MEANS.values(), [])
OK = {"wind": 8.0, "wind10": 20.0, "temp": 5.0, "ghi": 100.0}
MARKET_OK = dict(zip(e52.M_SERIES, (90.0, 12000.0, 55000.0, 2000.0, 20000.0)))


def stub(items):
    assert len(items) == 1
    mid = np.arange(c2.STEPS, dtype=float)
    return np.column_stack([mid + 5, mid, mid - 5])[None]    # unsorted on purpose


def tables(t0, weather=None, market=None, unused=()):
    index = pd.date_range(t0 - 58 * DAY, t0 + 4 * DAY, freq="h")
    noise = np.random.default_rng(0).normal(0, 0.5, (len(index), len(POINTS) + 5))
    w = pd.DataFrame({p: OK[p.split(":")[0]] + noise[:, i] for i, p in enumerate(POINTS)}, index=index)
    m = pd.DataFrame({s: v + noise[:, -1 - i] for i, (s, v) in enumerate(MARKET_OK.items())}, index=index)
    return (weather or (lambda x: x))(w), (market or (lambda x: x))(m), {"load_forecast": "x.json"}, list(unused)


@pytest.fixture
def arm(night, tmp_path):  # noqa: F811
    def run(t0=T0, fn=stub, now=None, **change):
        seen = []
        rc = wm.run_wm_update(tmp_path, tmp_path, night.archive, tmp_path / "wm", fn,
                              lambda d, tau: seen.append(tau) or tables(t0, **change), now or t0 - hours(17))
        assert all(tau == c2.tau_of(t0) for tau in seen)
        return rc, c2.archive_path(tmp_path / "wm", t0)
    run.archive = tmp_path / "wm"
    return run


def test_the_input_is_what_exp052_gave_the_model(night, arm):  # noqa: F811
    """Same names, order, values and types as the runner that chose and confirmed WM."""
    night(T0)
    got = {}
    arm(fn=lambda items: got.update(items[0]) or stub(items))
    stored = c2.load_night(c2.archive_path(night.archive, T0))
    base = stored.set_index("timestamp_utc")
    w, m, *_ = tables(T0)
    runner = e52.Inputs.__new__(e52.Inputs)
    runner.prices = base[["context_price"]].rename(columns={"context_price": "price_eur_mwh"})
    runner.base = e52.e47.Weather.__new__(e52.e47.Weather)
    runner.base.asof = {TAU: base[list(c2.WEATHER)]}
    runner.wide, runner.market = {TAU: e52.area_means(w)}, {TAU: m}
    want = runner.item("WM", T0)
    np.testing.assert_array_equal(got["target"], want["target"])
    for part in ("past_covariates", "future_covariates"):
        assert set(got[part]) == set(want[part])
        for name, values in want[part].items():
            np.testing.assert_array_equal(got[part][name], values, err_msg=name)
            assert got[part][name].dtype == values.dtype == np.float32
    assert len(got["past_covariates"]) == 7 + 13 and len(got["future_covariates"]) == 7 + 8


def test_archives_readable_forecasts_and_encrypted_inputs(night, arm):  # noqa: F811
    night(T0)
    rc, path = arm()
    d = pd.read_parquet(path)
    assert rc == 0 and tuple(d.columns) == wm.COLUMNS and d["h"].tolist() == list(range(1, 73))
    assert d["timestamp_utc"].iloc[0] == T0 + hours(1)
    assert d.iloc[0][list(wm.FORECASTS)].tolist() == [-4.0, 1.0, 6.0]      # sorted, step 0 dropped
    assert d.attrs["input_warnings"] == [] and set(d.attrs["weather_hours"].values()) == {72}
    assert set(d.attrs["context_hours"].values()) == {1343}
    assert not undocumented(d.attrs)
    added = wm.load_added(path)
    assert tuple(added.columns) == wm.INPUTS and added["h"].iloc[-1] == 72
    assert added.loc[added["h"] >= 0, list(wm.MARKET)].isna().all().all()  # nothing of the market from t0 on
    assert added.loc[added["h"] < 0, list(wm.MARKET)].notna().all().all()
    assert set(d.attrs["columns"]) == {*wm.COLUMNS, *wm.INPUTS}
    assert b"PAR1" not in c2.inputs_path(path).read_bytes()


def test_a_rerun_never_replaces_the_first_run(night, arm):  # noqa: F811
    night(T0)
    path = arm()[1]
    before = path.read_bytes(), c2.inputs_path(path).read_bytes()
    assert arm(fn=lambda items: stub(items) + 1)[0] == 0
    assert (path.read_bytes(), c2.inputs_path(path).read_bytes()) == before


def test_no_inputs_or_a_bad_forecast_writes_nothing(night, arm):  # noqa: F811
    night(T0)
    c2.archive_path(night.archive, T0).rename(night.archive / "away")
    with pytest.raises(ValueError, match="no Chronos-2 archive"):
        arm()
    (night.archive / "away").rename(c2.archive_path(night.archive, T0))
    with pytest.raises(ValueError, match="non-finite"):
        arm(fn=lambda items: np.full((1, c2.STEPS, 3), np.nan))
    assert not list(arm.archive.glob("*"))


def test_exit_codes_for_gaps_and_odd_values(night, arm):  # noqa: F811
    night(T0)

    def cut(w):
        w.loc[T0 + hours(60):, "ghi:Munich_DE"] = np.nan
        return w

    def kmh(w):
        w.loc[T0 - hours(300):T0 - hours(280)] *= 2.0      # one windy day, 16 m/s
        return w * 3.6

    def stop(m):
        m.loc[T0 - hours(80):, e52.M_SERIES[1]] = np.nan
        return m
    for change, rc, warning in (({"weather": cut}, 3, []),
                                ({"weather": kmh}, 4, None),
                                ({"weather": lambda w: w * 0.1}, 4, ["sea_wind_north never above 3"]),
                                ({"market": lambda m: m / 1000}, 4, None),
                                ({"unused": ["wind_forecast"]}, 4, ["the newest wind_forecast file could not be used"]),
                                ({"weather": cut, "market": stop}, 4, ["load_nl has no value in the last 72 hours"])):
        got, path = arm(**change)
        found = pd.read_parquet(path).attrs["input_warnings"]
        assert got == rc and (found == warning if warning is not None else found), (rc, found)
        path.unlink()


def test_calibration_and_count(night, arm):  # noqa: F811
    for i in range(8):
        night(T0 + i * DAY)
        if i != 1:
            arm(T0 + i * DAY, now=T0 + DAY * i + hours(1) if i == 2 else None)
    cqr = pd.read_parquet(c2.archive_path(arm.archive, T0 + 7 * DAY)).attrs["cqr"]["WM"]
    assert cqr["n_calib_days"] >= 3 and cqr["q"] != 0
    assert vc.count_exp054(arm.archive, night.archive) == 3


def test_build_skips_old_late_and_unreadable_files(tmp_path, monkeypatch):
    """`since` and one bad file change nothing for the hours that count."""
    def write(stamp, value):
        path = tmp_path / f"{stamp}_load_forecast.json"
        ts = pd.date_range("2026-12-26", periods=48, freq="h", tz="Europe/Amsterdam")
        path.write_text(json.dumps({"data": {"NL": {t.isoformat(): {"load_forecast": value} for t in ts}}}))
        return path.name
    names = [write("260801_190000", 1.0), write("261226_190000", 2.0), write("261227_190000", 3.0),
             write("261228_190000", 4.0)]
    (tmp_path / "261227_200000_load_forecast.json").write_text("not json")
    names.append("261227_200000_load_forecast.json")
    monkeypatch.setattr(asof, "commit_times", lambda d: {n: asof.file_stamp(Path(n)) for n in names})
    monkeypatch.setattr(consolidate, "load_json_file", lambda p: json.loads(Path(p).read_text()))
    monkeypatch.setattr(wide, "ProcessPoolExecutor", InProcess)
    feed = "*_load_forecast.json"
    out, info = wide.build(tmp_path, "market", [TAU], since=TAU - 72 * DAY, feeds=(feed,))
    assert set(out["column"]) == {"load:NL/load_forecast"} and set(out["value"]) == {3.0}
    assert info == {"newest": {feed: names[2]}, "failed": [names[4]], "unused": [feed]}
    (tmp_path / names[4]).unlink()                                         # an old bad file is no news
    (tmp_path / names[1]).write_text("not json")
    info = wide.build(tmp_path, "market", [TAU], since=TAU - 72 * DAY, feeds=(feed,))[1]
    assert info["failed"] == [names[1]] and info["unused"] == []


def test_no_readable_file_at_all_still_archives_the_night(night, tmp_path, monkeypatch):  # noqa: F811
    night(T0)
    monkeypatch.setattr(wide, "ProcessPoolExecutor", InProcess)
    rc = wm.run_wm_update(tmp_path / "none", tmp_path, night.archive, tmp_path / "wm", stub, now=T0 - hours(17))
    d = pd.read_parquet(c2.archive_path(tmp_path / "wm", T0))
    assert rc == 4 and set(d.attrs["weather_hours"].values()) == {0} and len(d.attrs["input_warnings"]) == 5


class InProcess:
    def __init__(self, workers):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def map(self, fn, jobs, chunksize=1):
        return map(fn, jobs)


@pytest.mark.parametrize("c2_rc,runs", [("0", True), ("3", True), ("4", True), ("1", False)])
def test_the_step_runs_after_the_chronos2_step_under_a_limit(tmp_path, c2_rc, runs):
    before = (f'AUGUR_DIR={tmp_path}; DATAHUB_DIR=/edh; C2_RC={c2_rc}\n'
              'python() { echo "arm $* offline=$HF_HUB_OFFLINE"; return 5; }\n'
              'timeout() { echo "limit $1 $2 $3"; shift 3; "$@"; }\n')
    out = run_block(tmp_path, 'case "$C2_RC" in 0|3|4)', "\n        esac", before).stdout
    assert ("arm -m ml.shadow.update_wm --data-dir /edh/data offline=1" in out) is runs
    assert (out.count("limit -k 30 300") == 2) is runs and ("regional arm exit 5" in out) is runs


def test_both_files_are_staged_and_nothing_else(tmp_path):
    live = tmp_path / "ml/shadow/exp054_live"
    live.mkdir(parents=True)
    for name in ("a_Z.parquet", "a_Z.inputs.enc", "b_Z.parquet.unreadable", "x.tmp"):
        (live / name).write_text("x")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    run_block(tmp_path, "for WM_FILE in", "\ndone")
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=tmp_path, capture_output=True, text=True)
    assert [Path(p).name for p in staged.stdout.split()] == ["a_Z.inputs.enc", "a_Z.parquet"]


@pytest.mark.parametrize("c2_rc,wm_rc,marker", [
    ("0", "0", ""), ("3", "3", " [ALARM: regional weather incomplete]"), ("0", "4", " [ALARM: regional input warning]"),
    ("4", "124", " [ALARM: regional arm failed exit 124]"), ("0", "", " [ALARM: regional arm failed exit skipped]"),
    ("1", "", "")])
def test_the_alarm(c2_rc, wm_rc, marker):
    block = SCRIPT[SCRIPT.index('WM_MARKER=""'):SCRIPT.index('SMOKE_MARKER=""')]
    out = subprocess.run(["bash", "-euc", f'C2_RC={c2_rc}; WM_RC={wm_rc}\n{block}\nprintf %s "$WM_MARKER"'],
                         capture_output=True, text=True, check=True)
    assert out.stdout == marker and "${WM_MARKER}" in SCRIPT
