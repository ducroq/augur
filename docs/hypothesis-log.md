# Hypothesis Log

Provisional positions whose evidence lies in the future. Tasks go to GitHub issues, designed-but-unrun experiments to `docs/experiment-backlog.md`, accepted decisions to ADRs.

- Every entry has a `Review by:`. **Method** fixes the test before the data lands; never edit it afterwards. To change the bet, open a new entry. `scripts/audit_registry.py` check 6 byte-pins pre-committed Methods: add the key to `HYPOTHESIS_PINS` in the commit after it lands. Notes and results go **after** the Method.
- Resolved entries move to `docs/archive/hypothesis-log-resolved.md`; a citation like `hypothesis-log.md [2026-09-14]` resolves there.

---

## Open

| Entry | Read it when |
|---|---|
| Live arms EXP-047 Stage 2, EXP-050 (LEAR), EXP-051, EXP-054, EXP-056 (Methods: `docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages each. `scripts/vintage_counts.py` prints the counts and the read dates; don't copy them here. Order: EXP-047, then EXP-051, then EXP-054, then EXP-056 |
| Main comparison for a paper (`docs/paper-direction.md`) | March 2027, before the first of those reads. The engineer's choice |
| Price terms (ADR-011) | Before publishing a dataset or paper, not before mid-2027 |
| Paper or not (`docs/paper-direction.md`) | Around 2027-06-27 |

The last three are decisions, not predictions. No other entry is open. EXP-057 (plant outages, 2027-01-01) was pinned through the backlog and closed the same day: rejected.
