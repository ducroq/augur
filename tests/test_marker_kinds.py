"""Every [ALARM: ...] the nightly job can emit has a heartbeat kind without its numbers.

A marker whose varying part reaches the kind mails as a new episode every
morning (gate timeout 2026-09-11, EDH accepted 2026-12-04, t0 backwards found
2026-12-28). The markers are read from the scripts, so a new one is covered at once.
"""
import re
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FUNCTION = re.search(r"^marker_kinds\(\) \{\n.*?^\}\n", (SCRIPTS / "heartbeat_check.sh").read_text(),
                     re.S | re.M).group(0)
# Two nights' values. A variable not named here holds a number.
WORDS = {"T0_DATE": ("2026-12-27", "2026-12-28"), "T0_SHORT_FEEDS": ("load_forecast", "solar,wind"),
         "PRIMARY_DATASET": ("entsoe", "entsoe"), "REASON": ("report unreadable", "entsoe only 96 points"),
         "STALE_DESC": ("11h stale", "stale (slot 2026-12-26 < run slot 2026-12-27)")}


def emitted() -> list[str]:
    out = []
    for name in ("daily_update.sh", "wait_for_edh.sh"):
        for line in (SCRIPTS / name).read_text().splitlines():
            if not line.lstrip().startswith("#"):
                out += re.findall(r"\[(ALARM: [^\]]*)\]", line)
    return sorted(set(out))


def render(marker: str, night: int) -> str:
    def value(m):
        return WORDS.get(m.group(1), ("3", "14"))[night]
    return re.sub(r"\$\{(\w+)[^}]*\}", value, marker)


def kind(marker: str) -> str:
    r = subprocess.run(["bash", "-c", FUNCTION + 'marker_kinds "$1"', "_", marker],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


def test_the_emitters_are_found():
    assert len(emitted()) >= 20


@pytest.mark.parametrize("marker", emitted())
def test_the_kind_does_not_change_from_night_to_night(marker):
    first, second = render(marker, 0), render(marker, 1)
    assert "$" not in first + second
    assert kind(first) == kind(second) != ""


def test_two_markers_never_share_a_kind():
    by_kind = {}
    for m in emitted():
        by_kind.setdefault(kind(render(m, 0)), set()).add(m)
    assert {k: v for k, v in by_kind.items() if len(v) > 1} == {}
