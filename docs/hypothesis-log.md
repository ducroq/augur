# Hypothesis Log

Provisional positions whose evidence lies in the future. Tasks go to GitHub issues, designed-but-unrun experiments to `docs/experiment-backlog.md`, accepted decisions to ADRs.

- Every entry has a `Review by:`. **Method** fixes the test before the data lands; never edit it afterwards. To change the bet, open a new entry. `scripts/audit_registry.py` check 6 byte-pins pre-committed Methods: add the key to `HYPOTHESIS_PINS` in the commit after it lands. Notes and results go **after** the Method.
- Resolved entries move to `docs/archive/hypothesis-log-resolved.md`; a citation like `hypothesis-log.md [2026-09-14]` resolves there.

---

## Open

| Entry | Read it when |
|---|---|
| EXP-047 Stage 2 (`docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages: 2027-03-28 at the earliest, probably late April (first nightly run 2026-12-29). Count: `scripts/vintage_counts.py` |
| EXP-051 (`docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages, first nightly run 2026-12-30. Count: `scripts/vintage_counts.py` |
| EXP-054 (`docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages, first nightly run 2026-12-31. Count: `scripts/vintage_counts.py` |
| EXP-056 (`docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages, first night 2026-12-31. Its read comes after those of EXP-047, EXP-051 and EXP-054. Count: `scripts/vintage_counts.py` |
| EXP-050, LEAR (`docs/archive/experiment-backlog-run.md`) | 90 qualifying live vintages, first nightly run 2026-12-31. Count: `scripts/vintage_counts.py` |
| Price terms (ADR-011) | Before publishing a dataset or paper, not before mid-2027 |
| Paper or not (`docs/paper-direction.md`) | Around 2027-06-27 |

The last two are decisions, not predictions. No other entry is open. The three open until 2026-12-28 are resolved in the archive.
