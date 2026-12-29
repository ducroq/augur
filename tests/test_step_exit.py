"""Nightly steps leave without Python's shutdown, and under a time limit (ml/step_exit.py)."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
LINES = [line for line in (REPO / "scripts/daily_update.sh").read_text().splitlines()
         if not line.lstrip().startswith("#")]
STEPS = sorted({m for line in LINES for m in re.findall(r"-m (ml\.[\w.]+)", line)})


@pytest.mark.parametrize("body,rc,err", [
    ("return 0", 0, ""), ("return None", 0, ""), ("return 3", 3, ""),
    ("raise ValueError('no inputs here')", 1, "ValueError: no inputs here"),
    ("raise SystemExit('refused')", 1, "refused"), ("raise SystemExit(2)", 2, ""), ("raise SystemExit", 0, "")])
def test_exit_code_and_output_survive_a_stuck_thread(body, rc, err):
    code = ("import threading\nfrom ml.step_exit import exit_now\n"
            "threading.Thread(target=threading.Event().wait).start()\n"   # never ends
            f"def run():\n    print('written')\n    {body}\nexit_now(run)")
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=60)
    assert (out.returncode, out.stdout) == (rc, "written\n")
    assert err in out.stderr and bool(out.stderr) is bool(err)


def test_the_steps_are_found():
    assert len(STEPS) == 9


@pytest.mark.parametrize("module", STEPS)
def test_every_step_leaves_through_exit_now(module):
    source = (REPO / (module.replace(".", "/") + ".py")).read_text()
    assert source.endswith('if __name__ == "__main__":\n    from ml.step_exit import exit_now\n    exit_now(main)\n')


def test_every_step_and_the_probes_have_a_time_limit():
    runs = [line for line in LINES if re.search(r"python\"? -m (ml|pytest)|LGBMRegressor", line)]
    assert len(runs) == 12
    assert not [line for line in runs if not re.search(r"timeout -k 30 \d+ ", line)]


def test_help_still_works_for_every_step():
    for module in STEPS:
        out = subprocess.run([sys.executable, "-m", module, "--help"], cwd=REPO, capture_output=True, text=True)
        assert out.returncode == 0 and "usage:" in out.stdout, module
