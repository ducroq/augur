#!/usr/bin/env python3
"""Are the two keys in the password manager the right ones? Paste them; nothing is shown or stored.

    .venv/bin/python scripts/check_keys.py [encrypted EDH file]

Run it in a terminal of your own, not through an agent. It tries the pasted keys on a
real energyDataHub file: HMAC first, then decryption.
"""
import base64
import sys
from getpass import getpass
from pathlib import Path

from cryptography.exceptions import InvalidSignature

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.secure_data_handler import SecureDataHandler  # noqa: E402

DEFAULT = Path.home() / "repos/veen-systems/energydatahub/data/energy_price_forecast.json"


def decode(text: str) -> bytes | None:
    try:
        return base64.b64decode(text.strip().strip("\"'"), validate=True)
    except ValueError:
        return None


def verdict(encryption: str, hmac_key: str, blob: str) -> tuple[bool, str]:
    enc, mac = decode(encryption), decode(hmac_key)
    if not enc or not mac:
        which = "encryption" if not enc else "HMAC"
        return False, f"The {which} key is empty or not base64: check that you copied all of it."
    try:
        SecureDataHandler(enc, mac).decrypt_and_verify(blob)
    except InvalidSignature:
        return False, "The HMAC key is WRONG (or the two are swapped). The encryption key is not checked yet."
    except Exception:  # wrong padding, length or content: the signature was fine
        return False, "The HMAC key is right. The encryption key is WRONG."
    return True, "Both keys are RIGHT."


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    blob = path.read_text()
    print("Paste each key and press Enter. You won't see what you paste.")
    ok, text = verdict(getpass("Encryption key: "), getpass("HMAC key: "), blob)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
