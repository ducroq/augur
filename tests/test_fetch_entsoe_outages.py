"""Tests for scripts/fetch_entsoe_outages.py. No network."""
import io
import sys
import urllib.error
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_entsoe_outages as f  # noqa: E402


def zipped(reports):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, (i, v) in enumerate(reports):
            z.writestr(f"{n}.xml", f"<mRID>{i}</mRID><revisionNumber>{v}</revisionNumber>")
    return b.getvalue()


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(f, "STORE", tmp_path)
    monkeypatch.setattr(f, "wait_turn", lambda interval: None)
    monkeypatch.setattr(f.time, "sleep", lambda s: None)
    return tmp_path


def test_periods_cover_the_span_without_gaps():
    p = f.periods()
    assert (p[0][0], p[-1][1]) == f.SPAN and all(a[1] == b[0] for a, b in zip(p, p[1:]))


def test_listing_follows_the_pages_and_keeps_the_last_version(store, monkeypatch):
    pages = {0: zipped([(f"r{n}", 1) for n in range(f.PAGE)]), f.PAGE: zipped([("r0", 3), ("x", 2)])}
    asked = []
    monkeypatch.setattr(f, "request", lambda q, key, i: asked.append(q["offset"]) or pages[q["offset"]])
    for _ in range(2):                                    # the second time reads the disk
        f.list_period("NL", "A05", f.periods()[0], "k", 0)
    r = f.listed("NL")
    assert asked == [0, f.PAGE] and len(r) == f.PAGE + 1 and (r["r0"], r["x"], r["r1"]) == (3, 2, 1)


def test_a_failure_never_shows_the_key(store, monkeypatch, capsys):
    def fail(url, timeout):
        raise urllib.error.HTTPError(url, 599, "gateway", {}, io.BytesIO(b"busy"))
    monkeypatch.setattr(f.urllib.request, "urlopen", fail)
    assert f.run({"NL a": lambda: f.fetch_versions("NL", "a", "SECRET", 0)}, "requests") == 1
    out = capsys.readouterr().out
    assert "HTTP 599" in out and "SECRET" not in out and not f.version_path("NL", "a").exists()
