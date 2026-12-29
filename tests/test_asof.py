"""ml/data/asof.py: values known at t0 come only from files stamped at or before t0."""

import json

import pandas as pd
import pytest

from ml.data import asof

T0 = pd.Timestamp("2026-03-10 23:00", tz="UTC")


def _wind(path, values: dict):
    """A plaintext EDH v2.2 wind file; consolidate's loader reads plain JSON first."""
    data = {"metadata": {}, "data": {"offshore_wind": {"data": {"Borssele_NL": {
        ts: {"wind_speed_80m": v} for ts, v in values.items()}}}}}
    path.write_text(json.dumps(data))


def _build(tmp_path, t0s=(T0,)):
    parsed = asof.parse_files(tmp_path, ["wind_speed_80m"])
    return asof.build_asof(parsed, list(t0s))


def _value(df, ts, t0=T0):
    row = df[(df["t0"] == t0) & (df["target_ts_utc"] == pd.Timestamp(ts))]
    return None if row.empty else float(row["value"].iloc[0])


def test_file_stamp_is_utc_and_unstamped_files_have_none():
    assert asof.file_stamp("261211_183240_wind_forecast.json") == pd.Timestamp("2026-12-11 18:32:40", tz="UTC")
    assert asof.file_stamp("wind_forecast.json") is None
    assert asof.file_stamp("261399_000000_wind_forecast.json") is None  # month 13


def test_a_file_one_minute_after_t0_is_not_used(tmp_path):
    target = "2026-03-11T12:00:00+00:00"
    _wind(tmp_path / "260310_120000_wind_forecast.json", {target: 5.0})
    _wind(tmp_path / "260310_230100_wind_forecast.json", {target: 99.0})  # issued 23:01
    df = _build(tmp_path)
    assert _value(df, target) == 5.0
    assert asof.leaks(df).empty


def test_a_file_stamped_exactly_at_t0_is_used(tmp_path):
    target = "2026-03-11T12:00:00+00:00"
    _wind(tmp_path / "260310_120000_wind_forecast.json", {target: 5.0})
    _wind(tmp_path / "260310_230000_wind_forecast.json", {target: 7.0})
    assert _value(_build(tmp_path), target) == 7.0


def test_unstamped_latest_copy_is_ignored(tmp_path):
    target = "2026-03-11T12:00:00+00:00"
    _wind(tmp_path / "260310_120000_wind_forecast.json", {target: 5.0})
    only_unstamped = "2026-03-11T13:00:00+00:00"
    _wind(tmp_path / "wind_forecast.json", {target: 99.0, only_unstamped: 99.0})
    _wind(tmp_path / "latest_wind_forecast.json", {only_unstamped: 98.0})  # matches the glob
    df = _build(tmp_path)
    assert _value(df, target) == 5.0
    assert _value(df, only_unstamped) is None


def test_later_file_overwrites_earlier_and_older_hours_survive(tmp_path):
    _wind(tmp_path / "260309_183000_wind_forecast.json",
          {"2026-03-10T06:00:00+00:00": 1.0, "2026-03-11T06:00:00+00:00": 2.0})
    _wind(tmp_path / "260310_183000_wind_forecast.json", {"2026-03-11T06:00:00+00:00": 3.0})
    df = _build(tmp_path)
    assert _value(df, "2026-03-10T06:00:00+00:00") == 1.0   # only the first file had it
    assert _value(df, "2026-03-11T06:00:00+00:00") == 3.0   # the later file wins
    src = df[df["target_ts_utc"] == pd.Timestamp("2026-03-11T06:00:00+00:00")]["source_file"].iloc[0]
    assert src == "260310_183000_wind_forecast.json"


def test_each_t0_sees_only_its_own_past(tmp_path):
    target = "2026-03-12T06:00:00+00:00"
    _wind(tmp_path / "260310_183000_wind_forecast.json", {target: 4.0})
    _wind(tmp_path / "260311_183000_wind_forecast.json", {target: 8.0})
    t1 = T0 + pd.Timedelta(days=1)
    df = _build(tmp_path, (T0, t1))
    assert _value(df, target, T0) == 4.0
    assert _value(df, target, t1) == 8.0


def test_sub_hourly_values_average_into_the_hour_and_nothing_is_filled(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {
        "2026-03-11T06:00:00+00:00": 2.0, "2026-03-11T06:30:00+00:00": 4.0,
        "2026-03-11T08:00:00+00:00": 6.0})
    df = _build(tmp_path)
    assert _value(df, "2026-03-11T06:00:00+00:00") == 3.0
    assert _value(df, "2026-03-11T07:00:00+00:00") is None


def test_window_bounds(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {
        "2026-03-13T23:00:00+00:00": 1.0,   # t0 + 72h: in
        "2026-03-14T00:00:00+00:00": 2.0,   # t0 + 73h: out
        "2026-01-13T23:00:00+00:00": 3.0,   # t0 - 56d: out
        "2026-01-14T00:00:00+00:00": 4.0})  # t0 - 56d + 1h: in
    df = _build(tmp_path)
    assert _value(df, "2026-03-13T23:00:00+00:00") == 1.0
    assert _value(df, "2026-03-14T00:00:00+00:00") is None
    assert _value(df, "2026-01-13T23:00:00+00:00") is None
    assert _value(df, "2026-01-14T00:00:00+00:00") == 4.0


def test_leaks_flags_a_seeded_future_source():
    df = pd.DataFrame({"t0": [T0, T0], "target_ts_utc": [T0, T0],
                       "source_stamp": [T0, T0 + pd.Timedelta(minutes=1)]})
    assert len(asof.leaks(df)) == 1


def test_final_values_apply_every_file(tmp_path):
    target = "2026-03-11T12:00:00+00:00"
    _wind(tmp_path / "260310_120000_wind_forecast.json", {target: 5.0})
    _wind(tmp_path / "260310_230100_wind_forecast.json", {target: 99.0})
    final = asof.final_values(asof.parse_files(tmp_path, ["wind_speed_80m"]))
    assert float(final.loc[final["target_ts_utc"] == pd.Timestamp(target), "value"].iloc[0]) == 99.0


def test_wide_has_lead_hours(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {"2026-03-11T05:00:00+00:00": 1.0})
    w = asof.wide(_build(tmp_path))
    assert w["lead_h"].tolist() == [6]
    assert w["wind_speed_80m"].tolist() == [1.0]


@pytest.mark.parametrize("col", list(asof.COVARIATES))
def test_every_covariate_has_a_pattern_and_parser(col):
    pattern, parser = asof.COVARIATES[col]
    assert pattern.startswith("*_") and callable(parser)


def test_availability_dates_a_backfilled_file_by_its_commit(tmp_path):
    """A `_235959_` backfill for 03-09, committed 03-11, is not known at 03-10 23:00."""
    target = "2026-03-09T12:00:00+00:00"
    _wind(tmp_path / "260309_183000_wind_forecast.json", {target: 1.0})
    _wind(tmp_path / "260309_235959_wind_forecast.json", {target: 2.0})
    stamp_only = asof.build_asof(asof.parse_files(tmp_path, ["wind_speed_80m"]), [T0])
    assert _value(stamp_only, target) == 2.0           # EXP-044's literal definition admits it
    avail = {"260309_183000_wind_forecast.json": pd.Timestamp("2026-03-09 18:31", tz="UTC"),
             "260309_235959_wind_forecast.json": pd.Timestamp("2026-03-11 08:00", tz="UTC")}
    df = asof.build_asof(asof.parse_files(tmp_path, ["wind_speed_80m"], avail), [T0])
    assert _value(df, target) == 1.0
    assert asof.leaks(df).empty


def test_availability_skips_a_file_never_committed(tmp_path):
    target = "2026-03-11T12:00:00+00:00"
    _wind(tmp_path / "260310_120000_wind_forecast.json", {target: 5.0})
    df = asof.build_asof(asof.parse_files(tmp_path, ["wind_speed_80m"], {}), [T0])
    assert _value(df, target) is None


def test_commit_times_reads_the_first_add(tmp_path):
    import subprocess
    run = lambda *a, **k: subprocess.run(["git", "-C", str(tmp_path), *a], check=True,  # noqa: E731
                                         capture_output=True, **k)
    run("init", "-q")
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin"}
    f = tmp_path / "260310_120000_wind_forecast.json"
    f.write_text("{}")
    run("add", f.name)
    run("commit", "-qm", "a", env={**env, "GIT_COMMITTER_DATE": "2026-03-10T12:05:00+00:00"})
    f.write_text('{"x": 1}')
    run("commit", "-qam", "b", env={**env, "GIT_COMMITTER_DATE": "2026-03-12T00:00:00+00:00"})
    assert asof.commit_times(tmp_path) == {f.name: pd.Timestamp("2026-03-10 12:05", tz="UTC")}


def test_nan_values_are_not_rows(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {"2026-03-11T06:00:00+00:00": float("nan")})
    assert _value(_build(tmp_path), "2026-03-11T06:00:00+00:00") is None


def test_off_hour_t0_is_refused(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {"2026-03-11T06:00:00+00:00": 1.0})
    with pytest.raises(ValueError):
        _build(tmp_path, (T0 + pd.Timedelta(minutes=30),))


def test_wide_keeps_a_column_whose_files_all_failed(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {"2026-03-11T05:00:00+00:00": 1.0})
    w = asof.wide(_build(tmp_path), ["wind_speed_80m", "solar_ghi"])
    assert "solar_ghi" in w.columns and w["solar_ghi"].isna().all()


def test_a_longer_horizon_reaches_further_and_no_further(tmp_path):
    _wind(tmp_path / "260310_120000_wind_forecast.json", {
        "2026-03-14T23:00:00+00:00": 1.0,   # t0 + 96h: in at 96
        "2026-03-15T00:00:00+00:00": 2.0})  # t0 + 97h: out
    parsed = asof.parse_files(tmp_path, ["wind_speed_80m"])
    df = asof.build_asof(parsed, [T0], horizon_hours=96)
    assert _value(df, "2026-03-14T23:00:00+00:00") == 1.0
    assert _value(df, "2026-03-15T00:00:00+00:00") is None
    assert _value(asof.build_asof(parsed, [T0]), "2026-03-14T23:00:00+00:00") is None


def test_cli_horizon_reaches_the_table_and_the_manifest(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    _wind(data / "260310_120000_wind_forecast.json", {"2026-03-14T22:00:00+00:00": 5.0})
    out = tmp_path / "out" / "asof_test.parquet"
    asof.main(["--data-dir", str(data), "--start", "2026-03-10", "--end", "2026-03-10",
               "--out", str(out), "--columns", "wind_speed_80m", "--horizon-hours", "96"])
    df = pd.read_parquet(out)
    assert _value(df, "2026-03-14T22:00:00+00:00") == 5.0   # lead 95h
    manifest = json.loads(out.with_suffix(".manifest.json").read_text())
    assert manifest["horizon_hours"] == 96 and manifest["history_days"] == asof.HISTORY_DAYS


def test_a_96h_build_equals_the_72h_build_on_shared_hours(tmp_path):
    """Values and provenance on leads up to 72 do not depend on the horizon."""
    base = pd.Timestamp("2026-03-09T00:00:00+00:00")
    _wind(tmp_path / "260309_060000_wind_forecast.json",
          {(base + pd.Timedelta(hours=h)).isoformat(): float(h) for h in range(0, 140)})
    _wind(tmp_path / "260310_180000_wind_forecast.json",
          {(base + pd.Timedelta(hours=h)).isoformat(): 1000.0 + h for h in range(40, 140, 3)})
    parsed = asof.parse_files(tmp_path, ["wind_speed_80m"])
    a72 = asof.build_asof(parsed, [T0])
    a96 = asof.build_asof(parsed, [T0], horizon_hours=96)
    shared = a96[a96["target_ts_utc"] <= T0 + pd.Timedelta(hours=72)].reset_index(drop=True)
    assert len(shared) == len(a72) and len(a96) > len(a72)
    assert (a72["target_ts_utc"] > T0).sum() == 72
    pd.testing.assert_frame_equal(shared, a72.reset_index(drop=True), check_categorical=False)


def test_a_file_without_the_pinned_location_leaves_the_earlier_value(tmp_path):
    """augur#55: a neighbour's wind must not replace the pinned location's forecast."""
    ts = "2026-12-29T00:00:00+00:00"
    for name, place, value in (("261227_183000", "Borssele_NL", 8.0), ("261228_183000", "Gemini_NL", 15.0)):
        data = {"metadata": {}, "data": {"offshore_wind": {"data": {place: {ts: {"wind_speed_80m": value}}}}}}
        (tmp_path / f"{name}_wind_forecast.json").write_text(json.dumps(data))
    t0 = pd.Timestamp("2026-12-28 23:00", tz="UTC")
    table = asof.build_asof(asof.parse_files(tmp_path, ["wind_speed_80m"]), [t0])
    assert table["value"].tolist() == [8.0]
    assert table["source_file"].tolist() == ["261227_183000_wind_forecast.json"]
