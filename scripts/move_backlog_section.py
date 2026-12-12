#!/usr/bin/env python3
"""Move one `## EXP-NNN` section, with its addenda, between the three backlog files.

An entry lives in exactly one of `docs/experiment-backlog.md`,
`docs/archive/experiment-backlog-parked.md` and
`docs/archive/experiment-backlog-run.md`. Every move is the whole section, and
any `## Addendum YYYY-MM-DD to EXP-NNN` moves with it in the same order (see the
backlog's preamble). On 2026-12-12 a hand-scripted move truncated the run archive
before reading it (`open(p, 'w').write(open(p).read() ...)`), and the registry
audit caught it.

This script reads every file before writing any, preserves line endings, and
checks two things before writing:
- with `audit_registry.method_sections`, that the moved bodies are identical and
  no other section in either file changed;
- that the text outside sections (preamble, tables, other headings) is unchanged.
If either check fails it writes nothing and exits 1. It refuses an entry whose
addenda do not follow it directly.

The backlog's "Open entries" table is not touched: edit its row by hand.

    .venv/bin/python scripts/move_backlog_section.py EXP-045 --to run
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_registry import (  # noqa: E402
    BACKLOG, BACKLOG_ARCHIVE, BACKLOG_PARKED, _section_key, method_sections,
)

HOMES = {"backlog": BACKLOG, "parked": BACKLOG_PARKED, "run": BACKLOG_ARCHIVE}
SEP = "\n\n---\n\n"


def _strip_sep(text: str) -> str:
    text = text.rstrip()
    while text.endswith("---"):
        text = text[: -len("---")].rstrip()
    return text


def headings(text: str) -> list[tuple[int, int, str | None]]:
    """(start, end, key) of every `## ` section, in order; end is the next start or EOF."""
    starts = [m.start() for m in re.finditer(r"(?m)^## ", text)]
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        head = text[s + 3:].split("\n", 1)[0].strip()
        out.append((s, e, _section_key(head)))
    return out


def skeleton(text: str) -> list[str]:
    """Text outside keyed sections, normalised for separators."""
    hs = headings(text)
    parts = [_strip_sep(text[: hs[0][0]] if hs else text)]
    parts += [_strip_sep(text[s:e]) for s, e, k in hs if k is None]
    return parts


def cut(text: str, exp_id: str) -> tuple[str, list[str]]:
    """Return (text without the entry and its addenda, [entry body, addendum bodies...])."""
    hs = headings(text)
    idx = [i for i, (_, _, k) in enumerate(hs)
           if k == exp_id or (k or "").startswith(exp_id + "/addendum-")]
    if not idx or hs[idx[0]][2] != exp_id:
        raise KeyError(exp_id)
    if idx != list(range(idx[0], idx[0] + len(idx))):
        raise SystemExit(f"{exp_id}: an addendum does not follow its entry directly; move by hand")
    first, last = hs[idx[0]][0], hs[idx[-1]][1]
    bodies = [_strip_sep(text[s:e]) for s, e, _ in (hs[i] for i in idx)]
    before, after = text[:first].rstrip(), text[last:]
    if after:
        rest = before + "\n\n" + after
    else:
        rest = _strip_sep(before) + "\n"
    return rest, bodies


def append(text: str, bodies: list[str]) -> str:
    return text.rstrip() + "".join(SEP + b for b in bodies) + "\n"


def _read(p: Path) -> str:
    with open(p, newline="") as f:
        return f.read()


def _write(p: Path, text: str) -> None:
    with open(p, "w", newline="") as f:
        f.write(text)


def move(root: Path, exp_id: str, to: str) -> str:
    texts = {k: _read(root / p) for k, p in HOMES.items()}
    if any("\r" in t for t in texts.values()):
        raise SystemExit("a backlog file has CR line endings; refusing")
    found = [k for k, t in texts.items() if exp_id in method_sections(t)]
    if len(found) != 1:
        raise SystemExit(f"{exp_id} is in {found or 'no file'}; expected exactly one")
    src = found[0]
    if src == to:
        raise SystemExit(f"{exp_id} is already in {HOMES[to]}")
    before = {k: method_sections(t) for k, t in texts.items()}
    moving = [k for k in before[src] if k == exp_id or k.startswith(exp_id + "/addendum-")]
    new_src, bodies = cut(texts[src], exp_id)
    new_dst = append(texts[to], bodies)
    want_src = {k: v for k, v in before[src].items() if k not in moving}
    want_dst = dict(before[to], **{k: before[src][k] for k in moving})
    if (method_sections(new_src) != want_src or method_sections(new_dst) != want_dst
            or skeleton(new_src) != skeleton(texts[src])
            or skeleton(new_dst) != skeleton(texts[to])):
        raise SystemExit("section check failed; nothing written")
    try:
        _write(root / HOMES[src], new_src)
        _write(root / HOMES[to], new_dst)
    except Exception:
        _write(root / HOMES[src], texts[src])
        _write(root / HOMES[to], texts[to])
        raise
    return src


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("exp_id")
    ap.add_argument("--to", required=True, choices=sorted(HOMES))
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    a = ap.parse_args()
    src = move(a.root, a.exp_id, a.to)
    print(f"moved {a.exp_id}: {HOMES[src]} -> {HOMES[a.to]}; run scripts/audit_registry.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
