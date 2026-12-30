"""docs/output-formats.md names every field the nightly outputs carry."""

import json
import re
from pathlib import Path

import pytest

from ml.shadow import update_c2 as c2
from ml.shadow import update_c3 as c3
from ml.shadow import update_lear
from ml.shadow import update_wm as wm

REPO = Path(__file__).resolve().parents[1]
NAMED = set(re.findall(r"`([^`\s]+)`", (REPO / "docs/output-formats.md").read_text()))


def undocumented(fields):
    arms = r"^(lightgbm|fm|naive|profile)_(regret_k3|regret_k6|hit_k6|spearman)$"
    return {f for f in fields if f not in NAMED and re.sub(arms, r"<arm>_\2", f) not in NAMED}


def test_archive_columns_and_attrs():
    assert not undocumented([*c2.COLUMNS, *c2.ATTRS])
    page = (REPO / "docs/output-formats.md").read_text()
    assert f"| `schema_version` | {c2.SCHEMA_VERSION} |" in page


def test_chronos3_columns():
    assert not undocumented(c3.COLUMNS)


def test_lear_columns():
    assert not undocumented(update_lear.COLUMNS)


def test_regional_arm_columns():
    assert not undocumented([*wm.COLUMNS, *wm.INPUTS])


@pytest.mark.parametrize("name", ["fm", "profile", "shadow"])
def test_forecast_files(name):
    payload = json.loads((REPO / f"static/data/augur_forecast_{name}.json").read_text())
    assert not undocumented([*payload, *payload["metadata"]])


@pytest.mark.parametrize("name", ["eval_log", "regret_log", "fm_regret_log"])
def test_score_logs(name):
    rows = (REPO / f"ml/shadow/{name}.jsonl").read_text().splitlines()
    assert not undocumented({k for r in rows if r.strip() for k in json.loads(r)})


def test_an_unknown_field_is_caught():
    assert undocumented(["lightgbm_mae", "brand_new"]) == {"brand_new"}
