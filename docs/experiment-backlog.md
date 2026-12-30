# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry verbatim into `docs/hypothesis-log.md` `## Open` before the run, adding only the run date. A batch run pinned this way gets a dated entry in `docs/archive/hypothesis-log-resolved.md` once its arc closes. An id is fixed when its entry is drafted (`docs/experiment-drafts.md` holds drafts until the engineer approves them); take the next id free in the registry, the backlog files and the drafts. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

**An entry lives in exactly one of three files**, and check 5 covers all three:

- here, while it is next;
- `docs/archive/experiment-backlog-parked.md`, while it is pre-committed but not next. Parking is a move, not a decision: the Method stays fixed and pinned. To pick one up, move its section back here unedited (with any addendum, in the same order);
- `docs/archive/experiment-backlog-run.md`, once it has a registry row, also while its live arm still runs. Read it there before touching that arm.

Every move is the whole section, bytes unchanged, made with `scripts/move_backlog_section.py`; never keep a copy in two files.

**Open entries:**

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-034 fragility-conditioned bands | minutes | CPU | Parked file. Not run; parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3 (with its 2026-10-29 addendum) | GPU min–h (unverified) | b650-gpu | Parked file. Not run; license and feasibility checks first |
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Pinned, not run; it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045 |
| EXP-047 Chronos-2 with weather and calendar | minutes to an hour, then nightly | CPU, situla; then sadalsuud | Run file. Pinned. Stage 1 read 2026-12-27, passes. Stage 2 runs nightly from 2026-12-29 (`ml/shadow/update_c2.py`); read once, at 90 vintages |
| EXP-050 LEAR, the published baseline (with its 2026-12-30 addendum) | 25 s a night on one core | situla; then sadalsuud | Run file. Pinned. Offline replay read 2026-12-30: Chronos-2 16% below LEAR. The nightly step is not built; it needs its own review and go |
| EXP-051 Chronos-3-small with the same inputs | CPU, unmeasured; then nightly | situla; then sadalsuud | Run file. Pinned. Offline replay read 2026-12-29: 4% below Chronos-2, inconclusive; the start rule passes. Runs nightly from 2026-12-30 (`ml/shadow/update_c3.py`); read once, at 90 vintages |
| EXP-052 factorial screening of weather, gas, market and system inputs | 80 min, CPU | situla | Run file. Pinned. Read 2026-12-30: regional weather and market data pass, gas and system data don't |
| EXP-053 its candidate on 128 spring nights | 20 min, CPU | situla | Run file. Pinned. Read 2026-12-30: confirmed, 12% below `C_all`. A live arm needs a new entry |
