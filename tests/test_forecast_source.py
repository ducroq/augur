"""The dashboard shows Chronos-Bolt and falls back to the profile rule (ADR-010)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "static/js/modules/forecast-source.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs node")

T0, EARLIER = "2026-12-27T22:00:00+00:00", "2026-12-26T22:00:00+00:00"


def fc(t0=T0, hours=72, price=100.0, **meta):
    return {"metadata": {"t0": t0, **meta}, "forecast": {f"h{i}": price for i in range(hours)}}


def rule(**kw):
    return fc(display_name="Average of the last 5 similar days", **kw)


def pick(chronos, profile):
    """Import as a data: URL, so Node reads the browser module as ESM."""
    code = (
        "import {readFileSync} from 'node:fs';"
        "const [path, c, p] = process.argv.slice(1);"
        "const src = readFileSync(path).toString('base64');"
        "const m = await import('data:text/javascript;base64,' + src);"
        "console.log(JSON.stringify(m.pickForecast(JSON.parse(c), JSON.parse(p))));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code, str(MODULE),
                          json.dumps(chronos), json.dumps(profile)],
                         capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout)


@pytest.mark.parametrize("profile", [rule(), rule(t0=EARLIER), None])
def test_chronos_is_shown_when_complete_and_current(profile):
    got = pick(fc(), profile)
    assert got["forecast"]["metadata"]["display_name"] == "Chronos-Bolt model"
    assert "Chronos-Bolt" in got["note"]


@pytest.mark.parametrize("chronos", [
    None,
    fc(t0=EARLIER),       # the FM step failed: last night's file is still there
    fc(hours=71),
    fc(price=None),
    {"metadata": {}, "forecast": fc()["forecast"]},
])
def test_the_rule_is_shown_otherwise(chronos):
    got = pick(chronos, rule())
    assert got["forecast"]["metadata"]["display_name"].startswith("Average")
    assert "similar days" in got["note"]


def test_no_forecast_at_all():
    assert pick(None, None) == {"forecast": None, "note": None}


def test_the_committed_files_can_be_picked():
    data = ROOT / "static/data"
    chronos, profile = (json.loads((data / f"augur_forecast_{n}.json").read_text())
                        for n in ("fm", "profile"))
    assert pick(chronos, profile)["forecast"]["forecast"]
