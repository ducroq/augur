"""scripts/check_keys.py names the wrong key, with made-up keys."""
import base64
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
from check_keys import verdict  # noqa: E402
from utils.secure_data_handler import SecureDataHandler  # noqa: E402

ENC, MAC, OTHER = b"e" * 32, b"m" * 32, b"x" * 32
BLOB = SecureDataHandler(ENC, MAC).encrypt_and_sign({"a": 1})


def b64(k):
    return base64.b64encode(k).decode()


@pytest.mark.parametrize("enc,mac,ok,word", [
    (b64(ENC), b64(MAC), True, "Both"),
    (f" {b64(ENC)}\n", f'"{b64(MAC)}"', True, "Both"),
    (b64(OTHER), b64(MAC), False, "encryption key is WRONG"),
    (b64(ENC), b64(OTHER), False, "HMAC key is WRONG"),
    (b64(MAC), b64(ENC), False, "HMAC key is WRONG"),
    ("", b64(MAC), False, "encryption key is empty"),
    (b64(ENC), "not base64!", False, "HMAC key is empty"),
])
def test_verdict(enc, mac, ok, word):
    got, text = verdict(enc, mac, BLOB)
    assert got is ok and word in text
