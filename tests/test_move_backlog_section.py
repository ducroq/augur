"""scripts/move_backlog_section.py: a move keeps every section's bytes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import move_backlog_section as mbs  # noqa: E402
from audit_registry import method_sections  # noqa: E402

PRE = "# Backlog\n\nPreamble.\n\n| Entry | Status |\n|---|---|\n| x | y |\n"
A = "## EXP-901 — first\n\nBody one.\n\n- **Method.** fixed."
B = "## EXP-902 — second\n\nBody two."
C = "## EXP-903 — third\n\nBody three."


def make(tmp_path, backlog, parked, run):
    for key, text in (("backlog", backlog), ("parked", parked), ("run", run)):
        p = tmp_path / mbs.HOMES[key]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


def sections(root):
    return {k: method_sections((root / p).read_text()) for k, p in mbs.HOMES.items()}


@pytest.mark.parametrize("which", ["EXP-901", "EXP-902", "EXP-903"])
def test_move_keeps_every_body(tmp_path, which):
    root = make(tmp_path,
                PRE + "\n---\n\n" + A + "\n\n---\n\n" + B + "\n\n---\n\n" + C + "\n",
                "# Parked\n\nIntro.\n",
                "# Run\n\nIntro.\n\n---\n\n## EXP-800 — old\n\nOld body.\n")
    before = sections(root)
    mbs.move(root, which, "run")
    after = sections(root)
    assert after["run"][which] == before["backlog"][which]
    assert after["run"]["EXP-800"] == before["run"]["EXP-800"]
    assert which not in after["backlog"]
    for k, v in before["backlog"].items():
        if k != which:
            assert after["backlog"][k] == v
    text = (root / mbs.HOMES["backlog"]).read_text()
    assert text.startswith(PRE.rstrip())
    assert "---\n\n---" not in text and not text.rstrip().endswith("---")


def test_refuses_an_entry_in_two_files(tmp_path):
    root = make(tmp_path, PRE + "\n---\n\n" + A + "\n", "# P\n\n---\n\n" + A + "\n", "# R\n")
    with pytest.raises(SystemExit):
        mbs.move(root, "EXP-901", "run")


def test_refuses_a_missing_entry(tmp_path):
    root = make(tmp_path, PRE, "# P\n", "# R\n")
    with pytest.raises(SystemExit):
        mbs.move(root, "EXP-999", "run")


def test_a_corrupting_cut_writes_nothing(tmp_path, monkeypatch):
    """Seeded defect: a cut that drops a neighbour's text must be refused."""
    root = make(tmp_path, PRE + "\n---\n\n" + A + "\n\n---\n\n" + B + "\n", "# P\n", "# R\n")
    snapshot = {k: (root / p).read_text() for k, p in mbs.HOMES.items()}
    real = mbs.cut
    monkeypatch.setattr(mbs, "cut", lambda t, e: (real(t, e)[0].replace("Body two.", ""), real(t, e)[1]))
    with pytest.raises(SystemExit):
        mbs.move(root, "EXP-901", "run")
    assert {k: (root / p).read_text() for k, p in mbs.HOMES.items()} == snapshot


ADD = "## Addendum 2026-10-29 to EXP-902 — fixes\n\nAddendum body."


def test_addendum_moves_with_its_entry(tmp_path):
    root = make(tmp_path,
                PRE + "\n---\n\n" + A + "\n",
                "# P\n\nIntro.\n\n---\n\n" + B + "\n\n---\n\n" + ADD + "\n\n---\n\n" + C + "\n",
                "# R\n")
    before = sections(root)
    mbs.move(root, "EXP-902", "backlog")
    after = sections(root)
    key = "EXP-902/addendum-2026-10-29"
    assert after["backlog"]["EXP-902"] == before["parked"]["EXP-902"]
    assert after["backlog"][key] == before["parked"][key]
    assert key not in after["parked"] and after["parked"]["EXP-903"] == before["parked"]["EXP-903"]
    text = (root / mbs.HOMES["backlog"]).read_text()
    assert text.index("## EXP-902") < text.index("## Addendum")


def test_a_cut_that_loses_the_preamble_writes_nothing(tmp_path, monkeypatch):
    """Seeded defect: text outside sections (the table) must survive a move."""
    root = make(tmp_path, PRE + "\n---\n\n" + A + "\n\n---\n\n" + B + "\n", "# P\n", "# R\n")
    snapshot = {k: (root / p).read_text() for k, p in mbs.HOMES.items()}
    real = mbs.cut
    monkeypatch.setattr(mbs, "cut", lambda t, e: (real(t, e)[0].replace("| x | y |", ""), real(t, e)[1]))
    with pytest.raises(SystemExit):
        mbs.move(root, "EXP-901", "run")
    assert {k: (root / p).read_text() for k, p in mbs.HOMES.items()} == snapshot
