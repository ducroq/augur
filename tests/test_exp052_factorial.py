"""Tests for scripts/exp052_factorial.py: input timing, effects and the selection rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import exp052_factorial as x  # noqa: E402


def utc(s):
    return pd.Timestamp(s, tz="Europe/Amsterdam").tz_convert("UTC")


def test_sixteen_arms_and_the_series_counts():
    assert len(set(x.ARMS)) == 16 and x.ARMS[0] == "" and x.ARMS[-1] == "WGMS"
    assert (len(x.MEANS), len(x.M_SERIES), len(x.S_SERIES)) == (8, 5, 13)
    assert len(set(sum(x.MEANS.values(), []))) == 28


def test_a_batch_holds_one_arm_and_nothing_is_lost():
    got = x.batches(list(range(5)), ["", "W"])
    assert all(len({a for a, _ in b}) == 1 for b in got)
    assert sum(got, []) == [(a, t) for a in ("", "W") for t in range(5)]


def test_gas_counts_from_the_day_after_its_close():
    closes = pd.Series([10.0, 20.0, np.nan], index=[utc("2026-07-03"), utc("2026-07-06"), utc("2026-07-07")])
    hours = pd.DatetimeIndex([utc(h) for h in ("2026-07-03 23:00", "2026-07-04 00:00", "2026-07-06 23:00",
                                               "2026-07-07 00:00", "2026-07-09 12:00")])
    got = x.gas_by_hour(closes, hours)
    assert np.isnan(got[0]) and got[1:].tolist() == [10, 10, 20, 20]
    assert np.isnan(x.gas_by_hour(closes.iloc[2:], hours)).all()


def test_a_mean_is_missing_when_a_point_is():
    t = pd.DataFrame({c: [1.0, 3.0] for c in sum(x.MEANS.values(), [])})
    t.loc[1, "ghi:Munich_DE"] = np.nan
    m = x.area_means(t)
    assert m["sun_north"].tolist() == [1, 3] and m["sun_south"][0] == 1 and np.isnan(m["sun_south"][1])
    assert x.area_means(t.drop(columns="wind:Gemini_NL"))["sea_wind_north"].isna().all()


def test_effects_recover_a_known_model():
    rng = np.random.default_rng(0)
    night = rng.normal(40, 15, 50)
    table = pd.DataFrame({a: night - 4 * ("W" in a) + 1 * ("G" in a) - 2 * ("W" in a and "G" in a) for a in x.ARMS})
    table += rng.normal(0, 1e-6, table.shape)
    assert x.effect(table, "W")["eur"] == pytest.approx(-5, abs=1e-3)      # -4, and -2 in half the pairs
    assert x.effect(table, "G")["eur"] == pytest.approx(0, abs=1e-3)
    assert x.effect(table, "WG")["eur"] == pytest.approx(-1, abs=1e-3)     # half of -2
    assert x.effect(table, "M")["eur"] == pytest.approx(0, abs=1e-3)
    assert x.effect(table, "W")["pct"] == pytest.approx(100 * -5 / table[[a for a in x.ARMS if "W" not in a]].to_numpy().mean(), abs=1e-2)


def rule(mae, **pct):
    full = {f: {"summer": 0.0, "autumn": 0.0} for f in x.FACTORS}
    full.update({f: dict(zip(("summer", "autumn"), v)) for f, v in pct.items()})
    return x.candidate(pd.Series({a: mae.get(a, 40.0) for a in x.ARMS}), full)


def test_selection_rule():
    assert rule({}, W=(-3, -0.9))["candidate"] is None                      # one period falls short
    assert rule({"WG": 38}, W=(-3, -2), G=(-1, -1))["candidate"] == "WG"
    assert rule({"WG": 38, "WS": 30}, W=(-3, -2), G=(-1, -1))["candidate"] == "WG"   # S did not pass
    assert rule({"WG": 38, "W": 37.7}, W=(-3, -2), G=(-1, -1))["candidate"] == "WG"  # less than 1% better
    got = rule({"WG": 38, "W": 37}, W=(-3, -2), G=(-1, -1))
    assert got["candidate"] == "W" and got["swapped_from"] == "WG"
    assert rule({"": 38, "W": 39}, W=(-3, -2))["candidate"] is None         # C_all itself is better


def test_evaluate_end_to_end_picks_the_planted_factor():
    t0s = x.e47.vintages(("2026-06-06", "2026-12-08"))
    rng = np.random.default_rng(1)
    prices = pd.Series(rng.uniform(20, 400, 24 * 200), index=pd.date_range(t0s[0], periods=24 * 200, freq="h"))
    frames = []
    for a in x.ARMS:
        size = 30 - 6 * ("G" in a)
        for t in t0s:
            y = prices.reindex(t + pd.to_timedelta(np.arange(1, 73), unit="h")).to_numpy()
            p = y + size + rng.normal(0, 1, 72)
            frames.append(pd.DataFrame({"t0": t, "arm": a, "h": np.arange(1, 73), "p10": p - 20, "p50": p, "p90": p + 20}))
    r = x.evaluate(x.add_truth(pd.concat(frames, ignore_index=True), prices))
    assert r["n_nights"] == {"summer": 80, "autumn": 106, "all": 186}
    assert r["candidate"] == "G" and r["main_effects"]["G"]["autumn"]["pct"] == pytest.approx(-20, abs=0.5)
    assert not r["alternatives"]["3_level_not_in_fuel"] and r["alternatives"]["4_depends_on_season"] == []
    assert r["arms"]["C_all"]["all"]["bias"] == pytest.approx(30, abs=0.5)
