"""Tests for the market feeds in scripts/build_asof_wide.py (EXP-052's inputs)."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_asof_wide as b  # noqa: E402


def read(tmp_path, data, pattern):
    path = tmp_path / "261229_193000_x.json"
    path.write_text(json.dumps({"metadata": {"2026-01-01": 1}, "data": data}))
    return b.read_market_file((path, b.MARKET[pattern]))[1]


def test_reads_rows_plain_values_and_only_the_wanted_series(tmp_path, monkeypatch):
    monkeypatch.setattr(b.c, "load_json_file", lambda p: json.loads(Path(p).read_text()))
    ts = "2026-07-01T00:00:00+02:00"
    mix = read(tmp_path, {"NL": {ts: {"fossil_gas_actual": 5, "solar_actual": 1}},
                          "FR": {ts: {"fossil_gas_actual": 9}}}, "*_generation_mix.json")
    assert list(mix) == ["mix:NL/fossil_gas_actual"]
    assert mix["mix:NL/fossil_gas_actual"].to_dict() == {pd.Timestamp("2026-06-30T22:00Z"): 5.0}
    price = read(tmp_path, {"entsoe": {"data": {ts: 1.0}}, "entsoe_de": {"data": {ts: 2.0}}},
                 "*_energy_price_forecast.json")
    assert {k: v.tolist() for k, v in price.items()} == {"price:DE_LU": [2.0]}


def test_gas_from_both_feeds_is_one_column_at_dutch_midnight(tmp_path, monkeypatch):
    monkeypatch.setattr(b.c, "load_json_file", lambda p: json.loads(Path(p).read_text()))
    row = {"2026-12-28": 40.5, "2026-12-29": None}
    for pattern, key in (("*_market_proxies.json", "history"), ("*_market_history.json", "data")):
        got = read(tmp_path, {"gas_ttf": {key: row}, "carbon": {key: row}}, pattern)
        assert list(got) == ["gas:TTF"]
        assert got["gas:TTF"].to_dict() == {pd.Timestamp("2026-12-27T23:00Z"): 40.5}
