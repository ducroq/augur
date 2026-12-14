"""Tests for scripts/product_criterion_read.py (augur#48).

The real log is read only on EXP-041's recorded 14 vintages, scored on 2026-12-07.
Any other population of the real log before the 28-vintage read is an interim look.
"""

import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pcr", ROOT / "scripts" / "product_criterion_read.py")
pcr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pcr)


def row(day, block, fm=5.0, prof=6.0, n_slots=24, **extra):
    return {"date": day, "t0_utc": f"{day}T22:00:00+00:00", "block": block, "n_slots": n_slots,
            "fm_regret_k6": fm, "profile_regret_k6": prof, "fm_regret_k3": fm, "profile_regret_k3": prof,
            "fm_spearman": 0.8, "profile_spearman": 0.8, **extra}


def vintage(day, **kw):
    return [row(day, b, **kw) for b in pcr.BLOCKS]


def test_population_needs_all_three_complete_blocks_from_the_first_vintage():
    rows = (vintage("2026-11-10")                                   # before EXP-041's first
            + vintage("2026-11-11")                                 # counts
            + vintage("2026-11-12")[:2]                             # h49_72 not logged yet
            + vintage("2026-11-13")[:2] + [row("2026-11-13", "h49_72", n_slots=18, incomplete=True,
                                               fm=None, prof=None)]
            + vintage("2026-11-14", fm=None)                        # null FM regret
            + vintage("2026-11-15"))                                # counts
    got = [v["h1_24"]["date"] for v in pcr.qualifying(rows)]
    assert got == ["2026-11-11", "2026-11-15"]


def days(n, start="2026-11-11"):
    d0 = date.fromisoformat(start)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


def test_gate_and_alternative_signals():
    rows = []
    for i, day in enumerate(days(28)):
        rows += [row(day, "h1_24", fm=6.3 + 0.01 * (i % 3), prof=6.0),     # loses h1_24 by ~0.3
                 row(day, "h25_48", fm=4.0, prof=7.0 + 0.1 * (i % 3)),     # wins by ~3.1
                 row(day, "h49_72", fm=4.0, prof=7.0 + 0.1 * (i % 3))]
    res = pcr.read_criterion(rows)
    assert res["verdict"] == "FAIL (h1_24)"
    assert res["alt2_signal"] is True
    assert res["alt1_signal"]["fires"] is False


def test_read_scores_only_the_first_28():
    rows = [r for d in days(27) for r in vintage(d)]
    assert pcr.read_criterion(rows) is None
    rows += [r for d in days(2, "2026-12-08") for r in vintage(d)]
    res = pcr.read_criterion(rows)
    assert res["n_vintages"] == 28 and res["vintages"] == days(28)
    assert not hasattr(pcr, "read")  # no public scorer that takes an arbitrary cohort


def test_replay_needs_14_distinct_manifest_dates(tmp_path):
    rows = [r for d in days(14) for r in vintage(d)]
    good, dup = tmp_path / "good.json", tmp_path / "dup.json"
    good.write_text(json.dumps({"vintages": days(14)}))
    dup.write_text(json.dumps({"vintages": [days(1)[0]] * 14}))
    assert pcr.replay_exp041(rows, good)["vintages"] == days(14)
    with pytest.raises(SystemExit, match="14 distinct"):
        pcr.replay_exp041(rows, dup)


def test_boolean_regret_does_not_count():
    assert pcr.qualifying(vintage("2026-11-11", fm=True)) == []


def test_counter_survives_a_bad_log(tmp_path):
    spec = importlib.util.spec_from_file_location("vc", ROOT / "scripts" / "vintage_counts.py")
    vc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vc)
    log = tmp_path / "log.jsonl"
    rows = vintage("2026-11-11") + [row("2026-11-11", "h1_24", fm=None)]
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert vc.count_product_criterion(str(log)).startswith("error: conflicting rows")


def test_alt_signals_use_unrounded_values():
    # SE above |diff| only below the 4th decimal: rounding both to 0 would hide it
    rows = []
    for i, d in enumerate(days(28)):
        bump = {0: 0.0002, 1: -0.0001}.get(i, 0.0)
        rows += vintage(d, fm=6.0 + bump, prof=6.0)
    assert pcr.read_criterion(rows)["alt1_signal"]["fires"] is True


def test_one_vintage_per_utc_date_and_utc_cutoff():
    rows = vintage("2026-11-11") + [dict(r, t0_utc="2026-11-11T23:00:00+00:00") for r in vintage("2026-11-11")]
    with pytest.raises(SystemExit, match="one vintage per date"):
        pcr.qualifying(rows)
    early = [dict(r, t0_utc="2026-11-11T00:30:00+01:00") for r in vintage("2026-11-10")]  # 11-10 UTC
    assert pcr.qualifying(early) == []


def test_nan_regret_does_not_count_and_conflicts_raise():
    assert pcr.qualifying(vintage("2026-11-11", fm=float("nan"))) == []
    rows = vintage("2026-11-11") + [row("2026-11-11", "h1_24", fm=None)]
    with pytest.raises(SystemExit, match="conflicting rows"):
        pcr.qualifying(rows)


def test_torn_line_fails_loudly(tmp_path):
    log = tmp_path / "log.jsonl"
    log.write_text(json.dumps(row("2026-11-11", "h1_24")) + "\n" + '{"t0_utc":' + "\n")
    with pytest.raises(SystemExit, match=":2: unreadable row"):
        pcr.load(log)


def test_below_target_prints_count_only(tmp_path, capsys, monkeypatch):
    log = tmp_path / "log.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in vintage("2026-11-11")) + "\n")
    monkeypatch.setattr("sys.argv", ["x", "--log", str(log)])
    assert pcr.main() == 0
    assert capsys.readouterr().out.startswith("1 of 28 qualifying vintages; no statistic computed")


def test_reproduces_exp041_registry_numbers():
    reg = next(json.loads(l) for l in (ROOT / "experiments" / "registry.jsonl").read_text().splitlines()
               if l.strip() and json.loads(l)["id"] == "EXP-041")
    m = reg["metrics"]
    res = pcr.replay_exp041(pcr.load(ROOT / pcr.LOG), ROOT / pcr.EXP041_SUMMARY)
    exp041 = json.loads((ROOT / "ml/shadow/exp041_fm_vs_profile/summary.json").read_text())["vintages"]
    assert res["vintages"] == exp041
    assert res["verdict"] == "FAIL (h25_48, h49_72)" and m["product_criterion"] == res["verdict"]
    for b, s in res["blocks"].items():
        assert [s["fm_k6"], s["profile_k6"]] == pytest.approx(m["k6_regret_fm_vs_profile"][b], abs=0.005)
        assert s["paired_se_k6"] == pytest.approx(m["k6_paired_diff_se"][b], abs=0.005)
        assert s["dm_p_one_sided_hac3"] == pytest.approx(m["k6_dm_p_one_sided_hac3"][b], abs=0.0005)
        assert [s["fm_k3"], s["profile_k3"]] == pytest.approx(m["k3_regret_fm_vs_profile"][b], abs=0.005)
    assert res["alt1_signal"]["fires"] is True
