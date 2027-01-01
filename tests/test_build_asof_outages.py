"""Tests for scripts/build_asof_outages.py. No network, no lab data."""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_asof_outages as b  # noqa: E402

FIRST = b.epoch_minutes("2026-03-01T00:00Z")


def xml(i="r", version=1, published="2026-02-28T12:00:00Z", start="2026-03-01T02:00Z", end="2026-03-01T06:00Z",
        points=((1, 100),), nominal=400, unit="u", status="", fuel="B04"):
    pts = "".join(f"<Point><position>{p}</position>\n<quantity>{q}</quantity></Point>" for p, q in points)
    return (f"<mRID>{i}</mRID><revisionNumber>{version}</revisionNumber><createdDateTime>{published}</createdDateTime>"
            + (f"<docStatus><value>{status}</value></docStatus>" if status else "") +
            f"<start>{start}</start><production_RegisteredResource.pSRType.psrType>{fuel}</x>"
            f"<production_RegisteredResource.pSRType.powerSystemResources.mRID codingScheme=\"A01\">{unit}</x>"
            f"<production_RegisteredResource.pSRType.powerSystemResources.nominalP\n unit=\"MAW\">{nominal}</x>"
            f"<Available_Period><timeInterval><start>{start}</start><end>{end}</end></timeInterval>"
            f"<resolution>PT1M</resolution>{pts}</Available_Period>")


def gas(*docs, cut="2026-02-28T18:30Z", hours=8):
    reports = {}
    for d in map(b.parse, docs):
        reports.setdefault(d["id"], []).append(d)
    return b.out_of_service(reports, b.epoch_minutes(cut), FIRST, hours)["B04"].tolist()


def test_the_unit_is_read():
    assert b.parse(xml(unit="u7"))["unit"] == "u7"


def test_a_value_holds_until_the_next_point_and_hours_are_means():
    assert gas(xml(points=((1, 100), (91, 400)))) == [0, 0, 300, 150, 0, 0, 0, 0]


def test_only_versions_published_by_the_cut_count():
    docs = xml(), xml(version=2, published="2026-02-28T18:31:00Z", points=((1, 0),))
    assert max(gas(*docs)) == 300 and max(gas(*docs, cut="2026-02-28T18:31Z")) == 400
    assert max(gas(*docs, cut="2026-02-28T11:59Z")) == 0


@pytest.mark.parametrize("status", ["A09", "A13"])
def test_a_cancelled_or_withdrawn_report_counts_until_then(status):
    docs = xml(), xml(version=2, published="2026-02-28T15:00:00Z", status=status)
    assert max(gas(*docs)) == 0 and max(gas(*docs, cut="2026-02-28T14:00Z")) == 300


def test_overlap_on_one_unit_counts_once_and_units_add_up():
    assert max(gas(xml("a"), xml("b", points=((1, 50),)))) == 350
    assert max(gas(xml("a"), xml("b", unit="v"))) == 600


def test_known_at_is_half_past_seven_in_winter_and_summer():
    assert b.known_at(pd.Timestamp("2026-01-10 23:00Z")) == pd.Timestamp("2026-01-10 18:30Z")
    assert b.known_at(pd.Timestamp("2026-07-10 23:00Z")) == pd.Timestamp("2026-07-10 17:30Z")


def test_an_unfinished_download_stops_and_withdrawals_come_from_the_list(tmp_path, monkeypatch):
    monkeypatch.setattr(b.f, "STORE", tmp_path)

    def put(path, *docs):
        path.parent.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n, d in enumerate(docs):
                z.writestr(f"{n}.xml", d)
        path.write_bytes(buf.getvalue())
    with pytest.raises(SystemExit, match="42 lists"):
        b.read_zone("NL")
    for p in b.f.periods():
        for s in b.f.STATUSES:
            put(tmp_path / f"list/NL/{p[0]:%Y-%m-%d}_{s}_00.zip")
    put(tmp_path / "list/NL/p.zip", xml(version=2, status="A13"))
    with pytest.raises(SystemExit, match="1 histories"):
        b.read_zone("NL")
    (tmp_path / "versions/NL").mkdir(parents=True)
    (tmp_path / "versions/NL/r.zip").write_bytes(b"")          # ENTSO-E's "no data"
    with pytest.raises(SystemExit, match="too many versions"):
        b.read_zone("NL")
    put(tmp_path / "versions/NL/r.zip", xml())
    assert [v["gone"] for v in b.read_zone("NL")["r"]] == [False, True]


def test_night_has_every_hour_and_no_gaps(monkeypatch):
    monkeypatch.setattr(b, "_REPORTS", {"NL": {"r": [b.parse(xml())]}})
    t = b.night(pd.Timestamp("2026-02-28 23:00Z"))
    assert len(t) == (b.BACK + b.AHEAD) * len(b.FUELS) and np.isfinite(t["value"]).all()
    assert t.loc[t["value"] > 0, "target_ts_utc"].min() == pd.Timestamp("2026-03-01 02:00Z")
