# Hypothesis Log

Provisional positions whose evidence lies in the future. Tasks go to GitHub issues, designed-but-unrun experiments to `docs/experiment-backlog.md`, accepted decisions to ADRs.

- Every entry has a `Review by:`. **Method** fixes the test before the data lands; never edit it afterwards. To change the bet, open a new entry. `scripts/audit_registry.py` check 6 byte-pins pre-committed Methods: add the key to `HYPOTHESIS_PINS` in the commit after it lands. Notes and results go **after** the Method.
- Resolved entries move to `docs/archive/hypothesis-log-resolved.md`; a citation like `hypothesis-log.md [2026-09-14]` resolves there.

---

## Open

| Entry | Read it when |
|---|---|
| EXP-047 Stage 2 (`docs/experiment-backlog.md`) | 90 qualifying live vintages, about four months after `C` and `C_all` start running nightly. Not started. Add its row to `scripts/vintage_counts.py` on the day it starts |

No other entry is open. The three open until 2026-12-28 are resolved in the archive.
