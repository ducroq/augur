"""Tests for scripts/exp055_chronos3_wm.py: the nights, the comparison with stored forecasts and the gates."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import exp055_chronos3_wm as x  # noqa: E402

NEW, AUTUMN = x.e47.vintages(x.NEW), x.e47.vintages(x.AUTUMN)


def test_nights():
    assert (len(NEW), len(AUTUMN)) == (208, 106)
    assert not set(NEW) & set(AUTUMN)


def test_max_diff_sees_a_change_and_a_missing_row():
    a = pd.DataFrame({"t0": NEW[0], "arm": "T_all", "h": [1, 2], "p10": 1.0, "p50": 2.0, "p90": 3.0})
    b = a.assign(p90=[3.0, 3.5])
    assert x.max_diff(a, a) == 0 and x.max_diff(a, b) == 0.5
    assert x.max_diff(a, a[:1]) == float("inf")


def frame(size: dict) -> pd.DataFrame:
    """Every forecast too high by size[arm], or size[arm][period] or [period][day], plus noise."""
    rng = np.random.default_rng(0)
    prices = pd.Series(rng.uniform(20, 200, 24 * 330), index=pd.date_range(NEW[0], periods=24 * 330, freq="h"))
    h = np.arange(1, 73)
    frames = []
    for arm, s in size.items():
        for period, nights in (("new", NEW), ("autumn", AUTUMN)):
            v = s[period] if isinstance(s, dict) else s
            v = np.repeat(v, 24) if isinstance(v, list) else v
            for t in nights:
                p = prices.reindex(t + pd.to_timedelta(h, unit="h")).to_numpy() + v + rng.normal(0, 2, 72)
                frames.append(pd.DataFrame({"t0": t, "arm": arm, "h": h, "p10": p - 9, "p50": p, "p90": p + 9}))
    return x.e52.add_truth(pd.concat(frames, ignore_index=True), prices)


@pytest.mark.parametrize("t_wm,g1,g2,g3,start", [
    (27, True, True, True, True),
    (33, False, False, False, False),
    ({"new": 27, "autumn": 33}, True, True, False, False),
    ({"new": [20, 25, 33], "autumn": 27}, True, False, True, False),
])
def test_gates(t_wm, g1, g2, g3, start):
    r = x.evaluate(frame({"T_WM": t_wm, "WM": 30, "T_all": 34, "C_all": 35}))
    assert (r["G1"], r["G2"], r["G3"], r["start_live_arm"]) == (g1, g2, g3, start)
    assert r["alternatives"]["1_newer_model_adds_nothing"] is (t_wm == 33)
    assert r["alternatives"]["3_first_day_only"] is (start is False and g1 and g3)
    assert r["new_without_wrong_location"]["n_left_out"] == 17
    assert r["n_nights"] == {"new": 208, "autumn": 106}


def test_a_missing_arm_stops_the_read():
    d = frame({"T_WM": 27, "WM": 30, "T_all": 34, "C_all": 35})
    with pytest.raises(SystemExit):
        x.evaluate(d[~((d["arm"] == "T_all") & (d["t0"] == NEW[3]))])
