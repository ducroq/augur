"""The cache fallback in decrypt_data_cached.py is for failed downloads only.

A file that arrives but can't be read used to be replaced by the cached one and
reported as success, so a reader too old for the format served old data unseen.
"""
import base64
import gzip
import json
import os

import cryptography.exceptions
import pytest

import decrypt_data_cached as ddc
from utils.secure_data_handler import SecureDataHandler

NAME = "energy_price_forecast.json"
OLD, NEW = {"data": "old"}, {"data": "new"}


@pytest.fixture
def handler():
    return SecureDataHandler(os.urandom(32), os.urandom(32))


@pytest.fixture
def cached(tmp_path, monkeypatch):
    monkeypatch.setattr(ddc, "OUTPUT_DIR", str(tmp_path))
    path = tmp_path / NAME
    path.write_text(json.dumps(OLD))
    return path


def serve(monkeypatch, body):
    def fetch(url, **kwargs):
        if isinstance(body, Exception):
            raise body
        return body
    monkeypatch.setattr(ddc, "fetch_with_retry", fetch)


def unreadable(handler):
    """Validly signed, but not JSON after decryption: a format this reader doesn't know."""
    class Raw(SecureDataHandler):
        def _pad(self, data):
            return super()._pad(b"\x28\xb5\x2f\xfd" + gzip.compress(data))
    return Raw(handler.encryption_key, handler.hmac_key).encrypt_and_sign(NEW)


@pytest.mark.parametrize("compress", [False, True])
def test_a_readable_file_replaces_the_cached_one(handler, cached, monkeypatch, compress):
    serve(monkeypatch, handler.encrypt_and_sign(NEW, compress=compress))
    assert ddc.decrypt_single_file(handler, NAME, force_refresh=True) is True
    assert json.loads(cached.read_text()) == NEW


def test_a_downloaded_but_unreadable_file_is_a_failure_despite_the_cache(handler, cached, monkeypatch):
    serve(monkeypatch, unreadable(handler))
    assert ddc.decrypt_single_file(handler, NAME, force_refresh=True) is False
    # Nothing old left for the site build, or for a later run without --force.
    assert not cached.exists()
    assert ddc.decrypt_single_file(handler, NAME) is False


def test_an_unreadable_price_file_fails_the_whole_run(handler, cached, monkeypatch):
    monkeypatch.setenv("ENCRYPTION_KEY_B64", base64.b64encode(handler.encryption_key).decode())
    monkeypatch.setenv("HMAC_KEY_B64", base64.b64encode(handler.hmac_key).decode())
    serve(monkeypatch, unreadable(handler))
    assert ddc.fetch_and_decrypt_all_data(force_refresh=True) is False


def test_a_failed_download_still_falls_back_to_the_cache(handler, cached, monkeypatch):
    serve(monkeypatch, OSError("network down"))
    assert ddc.decrypt_single_file(handler, NAME, force_refresh=True) is True
    assert json.loads(cached.read_text()) == OLD


def test_a_bad_signature_still_raises(handler, cached, monkeypatch):
    other = SecureDataHandler(os.urandom(32), os.urandom(32))
    serve(monkeypatch, other.encrypt_and_sign(NEW))
    with pytest.raises(cryptography.exceptions.InvalidSignature):
        ddc.decrypt_single_file(handler, NAME, force_refresh=True)
