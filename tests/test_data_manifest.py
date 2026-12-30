"""scripts/data_manifest.py and the registry audit's provenance check."""
import json

import pytest

from scripts import audit_registry as audit
from scripts import data_manifest as dm


@pytest.fixture
def lab(tmp_path):
    for name in ("data/a.parquet", "shadow/exp/b.parquet"):
        (tmp_path / "lab" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "lab" / name).write_text(name)
    return tmp_path / "lab"


def test_new_changed_and_missing_files_fail_and_a_checksum_is_never_replaced(lab, tmp_path):
    m = tmp_path / "m.json"

    def run(*args):
        return dm.main(list(args), lab, m)
    assert run() == 1 and not m.exists()                 # new files, not recorded
    assert run("--add") == 0 and run() == 0
    before = m.read_text()
    (lab / "data/a.parquet").write_text("changed")
    assert run() == 1 and run("--add") == 1 and m.read_text() == before
    (lab / "data/a.parquet").unlink()
    assert run() == 1
    assert dm.main([], tmp_path / "none", m) == 2


@pytest.mark.parametrize("row,ok", [
    ({"id": "EXP-030", "commits": ["6e51032"]}, True),       # rebased, mapped
    ({"id": "EXP-030", "commits": []}, True),                # old rows only warn
    ({"id": "EXP-030", "commits": ["abc1234"]}, False),
    ({"id": "EXP-060", "commits": ["5550d26"], "artifacts": ["with.json"]}, True),
    ({"id": "EXP-060", "commits": ["5550d26"], "artifacts": ["without.json"]}, False),
    ({"id": "EXP-060", "commits": [], "artifacts": ["with.json"]}, False)])
def test_provenance(row, ok, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "with.json").write_text(json.dumps({"data_sha256": {}}))
    (tmp_path / "without.json").write_text("{}")
    fails = []
    monkeypatch.setitem(audit.NUMBER_SOURCES, "EXP-060", ["with.json"])
    audit.check_provenance([row], {"5550d26" + "0" * 33}, fails)
    assert (not fails) is ok, fails


def test_a_new_row_without_number_sources_fails(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "with.json").write_text(json.dumps({"data_sha256": {}}))
    fails = []
    audit.check_provenance([{"id": "EXP-061", "commits": ["5550d26"], "artifacts": ["with.json"]}], {"5550d26"}, fails)
    assert len(fails) == 1 and "NUMBER_SOURCES" in fails[0]


def test_numbers_inside_lists_are_checked():
    row = {"metrics": {"mae": 1.5, "by_day": [2, 3.5], "ok": True, "name": "x", "none": None}}
    assert audit.metric_numbers(row) == [("mae", 1.5), ("by_day", 2), ("by_day", 3.5)]
