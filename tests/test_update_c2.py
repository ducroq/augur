"""Tests for ml/shadow/update_c2.py: the live Chronos-2 arms (EXP-047 Stage 2).

The model and the EDH files are stubbed, so these run without torch or keys.
"""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from cryptography.exceptions import InvalidSignature

from ml.data import asof, consolidate
from ml.shadow import update_c2 as c2
from ml.shadow.update_fm import run_fm_update
from ml.shadow.update_shadow import SHADOW_STATE_FILENAME
from scripts import vintage_counts as vc

REPO = Path(__file__).resolve().parents[1]
T0 = pd.Timestamp("2026-12-28T22:00:00Z")   # 23:00 in Amsterdam
TAU = pd.Timestamp("2026-12-27T23:00:00Z")
DAY = pd.Timedelta(days=1)
KNOWN = 25.0                                 # a possible wind, sun and temperature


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


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    for name in ("ENCRYPTION_KEY_B64", "HMAC_KEY_B64"):
        monkeypatch.setenv(name, base64.b64encode(name.ljust(32)[:32].encode()).decode())
    monkeypatch.setattr(consolidate, "_handler", None)


@pytest.fixture
def night(tmp_path, monkeypatch):
    """run(t0) plays one night; the late weather file arrives after tau."""
    def files(t0):
        idx = pd.date_range(t0 - 60 * DAY, t0 + 5 * DAY, freq="h")
        tau = c2.tau_of(t0)
        return [(tau - hours(4), "known.json", pd.Series(KNOWN, index=idx)),
                (tau + hours(1), "late.json", pd.Series(99.0, index=idx))]
    current = {}
    commits = {"any": TAU}
    monkeypatch.setattr(asof, "commit_times", lambda d: commits)

    def parse_files(d, cols, available):
        assert available is commits      # dated by commit, not by filename
        return {c: current["files"] for c in cols}
    monkeypatch.setattr(asof, "parse_files", parse_files)

    def run(t0, bolt=True, end=None, weather=None, now=None, held=0.0, profile_t0=None):
        current["files"] = files(t0) if weather is None else weather
        path = tmp_path / "history.parquet"
        _parquet(end or t0).to_parquet(path)
        ahead = [(t0 + hours(h)).isoformat() for h in range(1, 73)]
        (tmp_path / SHADOW_STATE_FILENAME).write_text(json.dumps({
            "last_t0": t0.isoformat(), "t0_advance_days": 1, "t0_held_back_hours": held,
            "last_cqr_q": 7.0, "last_cqr_n_calib_days": 6,
            "pending_predictions": [{"timestamp_utc": ts, "t0_utc": t0.isoformat(), "p10_raw": 9.0,
                                     "p50_raw": 5.0, "p90_raw": 8.0} for ts in ahead],
            "calibration_history": []}))
        profile = tmp_path / "profile.json"
        profile.write_text(json.dumps({
            "metadata": {"t0": (profile_t0 or t0).isoformat()},
            "forecast": dict.fromkeys(ahead, 50.0), "forecast_lower": dict.fromkeys(ahead, 40.0),
            "forecast_upper": dict.fromkeys(ahead[:70], 60.0)}))
        if bolt:
            run_fm_update(path, tmp_path, tmp_path / "fm.json", _bolt)
        rc = c2.run_c2_update(tmp_path, path, tmp_path, tmp_path / "live", _stub,
                              now=now or t0 - hours(18), profile_path=profile)
        return rc, c2.archive_path(tmp_path / "live", t0)
    run.archive = tmp_path / "live"
    return run


def test_tau_is_2300_utc_on_the_day_before():
    assert c2.tau_of(T0) == TAU


def test_archives_inputs_all_arms_and_metadata(night):
    rc, path = night(T0)
    assert rc == 0
    d = c2.load_night(path)
    future = d[d["h"] >= 1]
    assert len(future) == 72 and future["timestamp_utc"].iloc[0] == T0 + hours(1)
    assert future["C_p50"].tolist() == [100.0 + h for h in range(1, 73)]
    assert (future["C_all_p10"] < future["C_all_p90"]).all()         # sorted
    assert future["B_p50"].tolist() == [float(h) for h in range(1, 73)]
    assert d.loc[d["h"] < 0, "context_price"].notna().all()
    assert d.loc[d["h"] >= 0, "context_price"].isna().all()          # no t0 price
    assert d.attrs["tau"] == TAU.isoformat() and d.attrs["t0_held_back_hours"] == 0
    assert d.attrs["models"]["C"][1] == c2.C2_REVISION


def test_benchmarks_are_archived(night):
    d = c2.load_night(night(T0)[1])
    f = d[d["h"] >= 1]
    assert (f["R_p50"] == 50).all() and f["R_p90"].notna().sum() == 70     # holes stay holes
    assert f[["L_p10", "L_p50", "L_p90"]].iloc[0].tolist() == [5, 8, 9]    # sorted
    assert d.attrs["cqr"]["L"] == {"q": 7.0, "n_calib_days": 6}
    prices = _parquet(T0)["price_eur_mwh"]
    assert f["N_p50"].iloc[23] == prices[T0]                               # h=24 reads t0 itself
    assert f["N_p50"].iloc[71] == prices[T0]                               # h=72 too


def test_a_stale_benchmark_is_left_empty_and_the_night_is_saved(night):
    rc, path = night(T0, profile_t0=T0 - DAY)
    d = c2.load_night(path)
    assert rc == 0 and d["R_p50"].isna().all() and d["L_p50"].notna().sum() == 72


def test_weather_that_arrived_after_tau_is_not_used(night):
    d = c2.load_night(night(T0)[1])
    assert (d[c2.WEATHER] == KNOWN).all().all()
    assert set(d.attrs["weather_newest_file"].values()) == {"known.json"}


@pytest.mark.parametrize("covered", [0, 71])
def test_a_weather_gap_still_archives_but_says_so(night, covered):
    idx = pd.date_range(T0 - 60 * DAY, T0 + hours(covered), freq="h")
    rc, path = night(T0, weather=[(TAU, "short.json", pd.Series(KNOWN, index=idx))])
    assert rc == c2.EXIT_WEATHER_GAP
    assert set(pd.read_parquet(path).attrs["weather_hours"].values()) == {covered}


def test_a_run_before_tau_is_refused(night):
    with pytest.raises(ValueError, match="before tau"):
        night(T0, now=TAU - hours(1))
    assert not list(night.archive.glob("*Z.parquet"))


def test_a_truncated_archive_is_remade_and_never_blocks_later_nights(night):
    _, path = night(T0)
    path.write_bytes(b"")
    assert night(T0)[0] == 0 and len(pd.read_parquet(path)) > 0
    path.write_bytes(b"")
    assert night(T0 + DAY)[0] == 0
    assert vc.count_exp047(night.archive) == 0


def test_a_rerun_never_replaces_the_first_run(night):
    before = night(T0)[1].read_bytes()
    rc, path = night(T0, weather=[])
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


def test_count_needs_bolt_a_live_run_and_a_full_t0(night):
    night(T0, bolt=False)
    night(T0 + DAY, now=T0 + DAY + hours(6))         # repeated t0, already past
    night(T0 + 2 * DAY - hours(18), held=18.0, now=T0 + 2 * DAY - hours(18.5))  # 04:00Z
    night(T0 + 2 * DAY)                               # the only one that counts
    night(T0 + 6 * DAY)                               # not realised yet
    assert vc.count_exp047(night.archive) == 1


def test_daily_job_can_stage_the_archive():
    script = (REPO / "scripts/daily_update.sh").read_text()
    live = "ml/shadow/exp047_live/"
    for path in (live + "realised_hours.csv", live + "realised-2026-12.enc",
                 live + "2026-12-28T22Z.parquet", live + "2026-12-28T22Z.inputs.enc"):
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 1
    assert "ml/shadow/exp047_live/*Z.parquet" in script


def test_step_is_nonfatal_and_after_the_fm_step():
    script = (REPO / "scripts/daily_update.sh").read_text()
    block = script[script.index("set +e\n\n# Parquet consolidate"):
                   script.index("# --- end shadow block")]
    assert block.index("ml.shadow.update_fm") < block.index("ml.shadow.update_c2")
    assert "timeout -k 30 600 python -m ml.shadow.update_c2" in block


@pytest.mark.parametrize("rc,want", [("0", ""), ("3", " [ALARM: Chronos-2 weather incomplete]"),
                                     ("4", " [ALARM: Chronos-2 input warning]"),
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


@pytest.fixture
def good(night):
    return c2.load_night(night(T0)[1])


def _broken(frame, how):
    f = frame.copy()
    f.attrs = dict(frame.attrs)
    last = f.index[-1]
    if how == "columns differ":
        f = f.rename(columns={"C_p50": "C_median"})
    elif how == "attrs differ":
        del f.attrs["made_at"]
    elif how == "schema_version 2":
        f.attrs["schema_version"] = 2
    elif how == "column metadata":
        f.attrs["columns"] = {"h": {}}
    elif how == "not UTC":
        f["timestamp_utc"] = f["timestamp_utc"].dt.tz_localize(None)
    elif how == "h is not an integer":
        f["h"] = f["h"].astype(float)
    elif how == "temperature is not a float":
        f["temperature"] = f["temperature"].astype(str)
    elif how == "doesn't run hourly":
        f = f.drop(index=last)
    elif how == "isn't t0":
        f["timestamp_utc"] += hours(1)
    elif how == "in the context":
        f.loc[last, "context_price"] = 1.0
    elif how == "forecast at or before t0":
        f.loc[0, "C_p50"] = 1.0
    elif how == "hole in the calendar":
        f.loc[0, "is_holiday"] = np.nan
    elif how == "B is not finite":
        f.loc[last, "B_p50"] = np.nan
    elif how == "crossed":
        f.loc[last, "C_all_p10"] = 1e6
    return f


@pytest.mark.parametrize("how", [
    "columns differ", "attrs differ", "schema_version 2", "column metadata", "not UTC", "h is not an integer",
    "temperature is not a float", "doesn't run hourly", "isn't t0", "in the context",
    "forecast at or before t0", "hole in the calendar", "B is not finite", "crossed"])
def test_schema_check_refuses(good, how):
    with pytest.raises(ValueError, match=how):
        c2.check_schema(_broken(good, how))


def test_schema_check_accepts_what_was_written_and_known_gaps(good, night):
    c2.check_schema(good)
    c2.check_schema(c2.load_night(night(T0 + DAY, bolt=False, weather=[])[1]))


def test_a_frame_that_fails_the_check_is_not_saved(night, monkeypatch):
    monkeypatch.setattr(c2, "SCHEMA_VERSION", "x")
    monkeypatch.setattr(c2, "ATTRS", c2.ATTRS + ("missing",))
    with pytest.raises(ValueError, match="archive schema"):
        night(T0)
    assert not list(night.archive.glob("*Z.parquet"))


def test_hubverse_export(good, night):
    from scripts.archive_to_hubverse import MODELS, to_hubverse
    long = to_hubverse(good)
    assert set(long["model_id"]) == set(MODELS.values()) - {
        "augur-chronos_3_small_weather", "augur-chronos_3_small_regional", "augur-chronos_2_regional"}
    # 5 models x 3 values and 1 x 1, for 72 hours, less the 2 holes in R's upper band.
    assert len(long) == 16 * 72 - 2
    row = long[(long["model_id"] == "augur-chronos_2") & (long["horizon"] == 24)
               & (long["output_type_id"] == 0.5)]
    assert row["value"].tolist() == [124.0] and row["target_time"].iloc[0] == T0 + DAY
    assert (long["target_time"] - long["reference_time"] == pd.to_timedelta(long["horizon"], unit="h")).all()
    assert long.loc[long["output_type"] != "quantile", "output_type_id"].isna().all()
    keys = ["model_id", "reference_time", "horizon", "output_type", "output_type_id"]
    assert not long.duplicated(keys).any()
    no_bolt = pd.read_parquet(night(T0 + DAY, bolt=False)[1])
    assert "augur-chronos_bolt" not in set(to_hubverse(no_bolt)["model_id"])


def test_no_input_or_actual_price_is_readable(night):
    """The repo is public; prices and weather aren't ours to republish (ADR-011)."""
    for i in range(3):
        night(T0 + i * DAY)
    allowed = {"timestamp_utc", "h", *(f"{a}_{b}" for a in ("B", "C", "C_all", "R", "L") for b in c2.BANDS)}
    for path in night.archive.iterdir():
        if path.suffix == ".parquet":
            d = pd.read_parquet(path)
            assert set(d.columns) == allowed and len(d) == 72 and d["h"].min() == 1
        elif path.name == c2.REALISED_HOURS:
            assert pd.read_csv(path).columns.tolist() == ["timestamp_utc"]
        else:
            assert path.suffix == ".enc", path
            with pytest.raises(ValueError):
                json.loads(path.read_text())
    assert len(list(night.archive.glob("*.inputs.enc"))) == 3
    script = (REPO / "scripts/daily_update.sh").read_text()
    assert "git add ml/shadow/exp047_live" not in script


def test_a_tampered_input_file_is_refused(night):
    path = c2.inputs_path(night(T0)[1])
    raw = bytearray(base64.b64decode(path.read_text()))
    raw[40] ^= 1
    path.write_text(base64.b64encode(bytes(raw)).decode())
    with pytest.raises(InvalidSignature):
        c2.load_night(path.with_name(path.name.replace(".inputs.enc", ".parquet")))


def test_without_keys_nothing_is_written(night, monkeypatch):
    monkeypatch.delenv("ENCRYPTION_KEY_B64")
    with pytest.raises(RuntimeError, match="must be set"):
        night(T0)
    assert not list(night.archive.iterdir())


def test_a_past_month_keeps_its_bytes(tmp_path):
    days = pd.date_range("2026-12-31T20:00Z", periods=4, freq="h")
    c2.update_realised(tmp_path, pd.Series(1.0, index=days), days[0] - hours(1))
    before = (tmp_path / "realised-2026-12.enc").read_bytes()
    longer = pd.date_range("2026-12-31T20:00Z", periods=9, freq="h")
    assert len(c2.update_realised(tmp_path, pd.Series(1.0, index=longer), days[0] - hours(1))) == 9
    assert (tmp_path / "realised-2026-12.enc").read_bytes() == before
    assert (tmp_path / "realised-2027-01.enc").exists()


@pytest.mark.parametrize("value,word", [(25 * 3.6, "wind_speed_80m"), (298.0, "temperature"),
                                        (0.4, "solar_ghi")])
def test_a_changed_unit_alarms_and_still_archives(night, value, word):
    idx = pd.date_range(T0 - 60 * DAY, T0 + 5 * DAY, freq="h")
    rc, path = night(T0, weather=[(TAU, "x.json", pd.Series(value, index=idx))])
    assert rc == c2.EXIT_INPUT_WARNING
    warnings = pd.read_parquet(path).attrs["input_warnings"]
    assert any(word in w for w in warnings)
    limits = {str(x) for pair in c2.LIMITS.values() for x in pair} | {str(c2.MIN_SOLAR_MAX)}
    assert all(w.split()[-1] in limits for w in warnings)      # the limit, never the value


@pytest.mark.parametrize("damage", ["", "bm90IGEgcmVhbCBmaWxl" * 9])
def test_a_damaged_price_file_is_refilled_and_never_blocks_later_nights(night, damage):
    night(T0)
    night(T0 + DAY)
    before = c2.read_realised(night.archive)
    path = next(night.archive.glob("realised-*.enc"))
    path.write_text(damage)
    rc, out = night(T0 + 2 * DAY)
    assert rc == c2.EXIT_INPUT_WARNING and "unreadable" in pd.read_parquet(out).attrs["input_warnings"][0]
    assert before.index.isin(c2.read_realised(night.archive).index).all()
    assert night(T0 + 3 * DAY)[0] == 0


def test_normal_inputs_give_no_warning(good):
    assert good.attrs["input_warnings"] == []
