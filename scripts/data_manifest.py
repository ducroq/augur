#!/usr/bin/env python3
"""Checksums of the data that lives outside git (`lab/`, see its README).

    .venv/bin/python scripts/data_manifest.py            # check: exit 1 on a changed or missing file
    .venv/bin/python scripts/data_manifest.py --add      # also record new files

`experiments/data-manifest.json` maps each file to its sha256 and size. Results rest on
these files, and git doesn't see them change. A recorded checksum is never replaced:
changed data gets a new file name. Names and checksums only, so it can be public.
ENTSO-E's raw outage reports (thousands of small files) are left out: the table built from
them is recorded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "experiments/data-manifest.json"
DIRS = ("data", "models", "shadow")
SKIP = "data/entsoe_outages/"


def scan(lab: Path) -> dict[str, dict]:
    files = sorted(p for d in DIRS for p in (lab / d).rglob("*")
                   if p.is_file() and not p.relative_to(lab).as_posix().startswith(SKIP))
    out = {}
    for p in files:
        with open(p, "rb") as f:
            out[str(p.relative_to(lab))] = {"sha256": hashlib.file_digest(f, "sha256").hexdigest(),
                                            "bytes": p.stat().st_size}
    return out


def compare(recorded: dict, found: dict) -> tuple[list, list, list]:
    """(changed, missing, new) file names."""
    return (sorted(k for k in recorded if k in found and found[k] != recorded[k]),
            sorted(set(recorded) - set(found)), sorted(set(found) - set(recorded)))


def main(argv=None, lab: Path = REPO / "lab", manifest: Path = MANIFEST) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--add", action="store_true", help="record new files")
    a = ap.parse_args(argv)
    if not lab.exists():
        print("lab/ is not on this machine: nothing checked")
        return 2
    recorded = json.loads(manifest.read_text()) if manifest.exists() else {}
    found = scan(lab)
    changed, missing, new = compare(recorded, found)
    for label, names in (("CHANGED", changed), ("MISSING", missing), ("NEW", new)):
        for name in names:
            print(f"{label}  {name}")
    if a.add and new:
        recorded.update({k: found[k] for k in new})
        manifest.write_text(json.dumps(recorded, indent=1, sort_keys=True) + "\n")
    print(f"{len(recorded)} files recorded, {len(changed)} changed, {len(missing)} missing, "
          f"{len(new)} new{' and added' if a.add and new else ''}")
    return 1 if changed or missing or (new and not a.add) else 0


if __name__ == "__main__":
    raise SystemExit(main())
